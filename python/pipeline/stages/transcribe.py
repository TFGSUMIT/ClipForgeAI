"""Transcription pipeline stage"""
from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.sqlite import get_db
from database.models import Video, VideoStatus, Job, JobStatus
from utils.ffmpeg import (
    extract_audio,
    get_video_duration,
    split_audio,
    create_ass_captions,
)
from ai.transcription import (
    transcribe_with_fallback,
    Transcript,
)
from app_config import get_config

logger = logging.getLogger(__name__)


async def transcribe_video(
    video_id: str,
    job_id: int,
    language: str | None = None,
    prompt: str | None = None,
) -> Transcript:
    """
    Transcribe a video's audio to text with timestamps.
    
    Process:
    1. Extract audio from video
    2. Split into chunks if needed
    3. Transcribe each chunk
    4. Merge results preserving timestamps
    5. Save transcript to cache
    6. Update video status
    """
    config = get_config()
    
    async with get_db() as db:
        # Get video record
        result = await db.execute(select(Video).where(Video.video_id == video_id))
        video = result.scalar_one_or_none()
        
        if not video:
            raise ValueError(f"Video {video_id} not found")
        
        if not video.file_path or not Path(video.file_path).exists():
            raise ValueError(f"Video file not found: {video.file_path}")
        
        # Update status
        video.status = VideoStatus.TRANSCRIBING
        await db.commit()
        
        # Update job progress
        job_result = await db.execute(select(Job).where(Job.id == job_id))
        job = job_result.scalar_one_or_none()
        if job:
            job.current_stage = "transcribing"
            job.progress = 10
            await db.commit()
    
    video_path = Path(video.file_path)
    transcripts_dir = Path(config.data_dir) / "transcripts"
    transcripts_dir.mkdir(parents=True, exist_ok=True)
    
    transcript_path = transcripts_dir / f"{video_id}.json"
    
    try:
        # Check for cached transcript
        if transcript_path.exists():
            logger.info(f"Loading cached transcript for {video_id}")
            import json
            with open(transcript_path, "r") as f:
                cached = json.load(f)
            transcript = Transcript.from_dict(cached)
            
            # Update video with transcript info
            async with get_db() as db:
                result = await db.execute(select(Video).where(Video.video_id == video_id))
                video = result.scalar_one_or_none()
                if video:
                    video.status = VideoStatus.TRANSCRIBED
                    video.duration_sec = transcript.duration
                    await db.commit()
            
            return transcript
        
        # Extract audio
        logger.info(f"Extracting audio from {video_path}")
        audio_path = video_path.with_suffix(".mp3")
        await extract_audio(
            video_path,
            audio_path,
            sample_rate=16000,
            channels=1,
            format="mp3",
        )
        
        if job:
            async with get_db() as db:
                job_result = await db.execute(select(Job).where(Job.id == job_id))
                job = job_result.scalar_one_or_none()
                if job:
                    job.progress = 30
                    await db.commit()
        
        # Check audio duration and split if needed
        duration = await get_video_duration(video_path)
        max_chunk_duration = 600  # 10 minutes
        
        transcript: Optional[Transcript] = None
        
        if duration > max_chunk_duration:
            # Split audio into chunks
            logger.info(f"Video duration {duration}s > {max_chunk_duration}s, splitting into chunks")
            chunks = await split_audio(audio_path, chunk_duration=max_chunk_duration)
            
            all_segments = []
            time_offset = 0.0
            
            for i, chunk_path in enumerate(chunks):
                logger.info(f"Transcribing chunk {i+1}/{len(chunks)}")
                
                chunk_transcript = await transcribe_with_fallback(
                    chunk_path,
                    language=language,
                    prompt=prompt,
                )
                
                # Adjust timestamps
                for seg in chunk_transcript.segments:
                    seg.start += time_offset
                    seg.end += time_offset
                    seg.id = len(all_segments)
                    all_segments.append(seg)
                
                time_offset += max_chunk_duration
                
                # Update progress
                if job:
                    progress = 30 + int((i + 1) / len(chunks) * 50)
                    async with get_db() as db:
                        job_result = await db.execute(select(Job).where(Job.id == job_id))
                        job = job_result.scalar_one_or_none()
                        if job:
                            job.progress = progress
                            await db.commit()
                
                # Clean up chunk
                chunk_path.unlink(missing_ok=True)
            
            # Merge segments
            transcript = Transcript(
                video_id=video_id,
                language=chunk_transcript.language,
                duration=duration,
                segments=all_segments,
            )
        else:
            # Transcribe directly
            logger.info("Transcribing audio (single chunk)")
            transcript = await transcribe_with_fallback(
                audio_path,
                language=language,
                prompt=prompt,
            )
        
        if job:
            async with get_db() as db:
                job_result = await db.execute(select(Job).where(Job.id == job_id))
                job = job_result.scalar_one_or_none()
                if job:
                    job.progress = 80
                    await db.commit()
        
        # Save transcript cache
        with open(transcript_path, "w") as f:
            import json
            json.dump(transcript.to_dict(), f, indent=2)
        
        logger.info(f"Saved transcript to {transcript_path}")
        
        # Update video record
        async with get_db() as db:
            result = await db.execute(select(Video).where(Video.video_id == video_id))
            video = result.scalar_one_or_none()
            if video:
                video.status = VideoStatus.TRANSCRIBED
                video.duration_sec = transcript.duration
                await db.commit()
        
        if job:
            async with get_db() as db:
                job_result = await db.execute(select(Job).where(Job.id == job_id))
                job = job_result.scalar_one_or_none()
                if job:
                    job.progress = 100
                    job.current_stage = "transcribed"
                    await db.commit()
        
        # Clean up audio file
        audio_path.unlink(missing_ok=True)
        
        return transcript
        
    except Exception as e:
        logger.error(f"Transcription failed for {video_id}: {e}", exc_info=True)
        
        # Update video status to failed
        async with get_db() as db:
            result = await db.execute(select(Video).where(Video.video_id == video_id))
            video = result.scalar_one_or_none()
            if video:
                video.status = VideoStatus.FAILED
                video.error_msg = str(e)
                await db.commit()
            
            if job:
                job_result = await db.execute(select(Job).where(Job.id == job_id))
                job = job_result.scalar_one_or_none()
                if job:
                    job.status = JobStatus.FAILED
                    job.error_msg = str(e)
                    await db.commit()
        
        # Clean up on failure
        audio_path = video_path.with_suffix(".mp3")
        audio_path.unlink(missing_ok=True)
        
        raise


async def get_cached_transcript(video_id: str) -> Optional[Transcript]:
    """Get cached transcript if it exists."""
    config = get_config()
    transcript_path = Path(config.data_dir) / "transcripts" / f"{video_id}.json"
    
    if transcript_path.exists():
        try:
            import json
            with open(transcript_path, "r") as f:
                data = json.load(f)
            return Transcript.from_dict(data)
        except Exception as e:
            logger.warning(f"Failed to load cached transcript: {e}")
    
    return None