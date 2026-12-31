"""Local background worker for ClipForge AI (no Redis/Celery required)"""
from __future__ import annotations

import asyncio
import logging
import signal
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.sqlite import init_db, get_session_factory, close_db
from database.models import Job, Video, Clip, JobStatus, JobType, VideoStatus, ClipStatus
from app_config import load_config
from pipeline.stages.download import download_video, download_local_file
from pipeline.stages.transcribe import transcribe_video

logger = logging.getLogger(__name__)


class LocalWorker:
    """Simple local worker that processes jobs from the database."""
    
    def __init__(self, poll_interval: float = 2.0):
        self.poll_interval = poll_interval
        self.running = False
        self.current_job: Optional[Job] = None
        self._shutdown_event = asyncio.Event()
    
    async def start(self):
        """Start the worker."""
        self.running = True
        logger.info("Local worker started")
        
        # Set up signal handlers (not available on Windows)
        try:
            loop = asyncio.get_running_loop()
            for sig in (signal.SIGTERM, signal.SIGINT):
                loop.add_signal_handler(sig, self._shutdown)
        except NotImplementedError:
            # Windows doesn't support add_signal_handler
            logger.debug("Signal handlers not available on this platform")
        
        while self.running and not self._shutdown_event.is_set():
            try:
                await self._process_next_job()
            except Exception as e:
                logger.error(f"Error in worker loop: {e}", exc_info=True)
            
            # Wait before polling again
            try:
                await asyncio.wait_for(self._shutdown_event.wait(), timeout=self.poll_interval)
            except asyncio.TimeoutError:
                pass  # Normal timeout, continue loop
        
        logger.info("Local worker stopped")
    
    def _shutdown(self):
        """Signal shutdown."""
        logger.info("Shutdown signal received")
        self.running = False
        self._shutdown_event.set()
    
    async def _process_next_job(self):
        """Find and process the next queued job."""
        factory = get_session_factory()
        if not factory:
            return
        
        async with factory() as db:
            # Find next queued job
            result = await db.execute(
                select(Job)
                .where(Job.status == JobStatus.QUEUED)
                .order_by(Job.created_at)
                .limit(1)
            )
            job = result.scalar_one_or_none()
            
            if not job:
                return  # No jobs to process
            
            # Claim the job
            job.status = JobStatus.RUNNING
            job.progress = 0
            job.current_stage = "starting"
            job.updated_at = datetime.utcnow()
            await db.commit()
            await db.refresh(job)
            
            self.current_job = job
            logger.info(f"Processing job {job.id} (type: {job.type})")
        
        # Process outside of transaction
        try:
            await self._execute_job(job)
        except Exception as e:
            error_msg = str(e) if not isinstance(e, UnicodeDecodeError) else f"Encoding error: {e.reason}"
            logger.error(f"Job {job.id} failed: {error_msg}", exc_info=True)
            await self._mark_job_failed(job, error_msg)
        finally:
            self.current_job = None
    
    async def _execute_job(self, job: Job):
        """Execute a job based on its type."""
        if job.type == JobType.PROCESS:
            await self._process_video_job(job)
        elif job.type == JobType.RENDER:
            await self._render_clip_job(job)
        elif job.type == JobType.EXPORT:
            await self._export_job(job)
        else:
            raise ValueError(f"Unknown job type: {job.type}")
    
    async def _process_video_job(self, job: Job):
        """Process a video (download, transcribe, analyze, render)."""
        video_id = job.video_id
        if not video_id:
            raise ValueError("No video_id in job")
        
        payload = job.payload
        url = payload.get("url")
        file_path = payload.get("file")
        source_type = payload.get("source_type", "url")
        language = payload.get("language")
        prompt = payload.get("prompt")
        
        factory = get_session_factory()
        
        # Stage 1: Download
        job.current_stage = "downloading"
        job.progress = 5
        await self._update_job(job)
        
        try:
            if source_type == "local" and file_path:
                await download_local_file(video_id, job.id, file_path)
            elif url:
                await download_video(video_id, job.id, url, payload.get("platform", "youtube"), payload.get("title"))
            else:
                raise ValueError("No URL or file provided for download")
        except Exception as e:
            # Safely extract error message to avoid UnicodeDecodeError issues
            error_msg = str(e) if not isinstance(e, UnicodeDecodeError) else f"Encoding error: {e.reason}"
            logger.error(f"Download failed: {error_msg}")
            raise RuntimeError(error_msg) from e
        
        # Stage 2: Transcribe
        job.current_stage = "transcribing"
        job.progress = 20
        await self._update_job(job)
        
        try:
            transcript = await transcribe_video(video_id, job.id, language, prompt)
            logger.info(f"Transcription complete for {video_id}: {len(transcript.segments)} segments")
        except Exception as e:
            error_msg = str(e) if not isinstance(e, UnicodeDecodeError) else f"Encoding error: {e.reason}"
            logger.error(f"Transcription failed: {error_msg}")
            raise RuntimeError(error_msg) from e
        
        # Stage 3: Analyze (generate clips)
        job.current_stage = "analyzing"
        job.progress = 50
        await self._update_job(job)
        
        try:
            clips_created = await self._analyze_and_create_clips(video_id, job.id, transcript)
            logger.info(f"Created {clips_created} clip candidates for {video_id}")
        except Exception as e:
            error_msg = str(e) if not isinstance(e, UnicodeDecodeError) else f"Encoding error: {e.reason}"
            logger.error(f"Analysis failed: {error_msg}")
            raise RuntimeError(error_msg) from e
        
        # Stage 4: Render (placeholder - just mark clips as candidates)
        job.current_stage = "rendering"
        job.progress = 70
        await self._update_job(job)
        
        # For now, clips are just candidates - rendering happens on demand
        async with factory() as db:
            video_result = await db.execute(select(Video).where(Video.video_id == video_id))
            video = video_result.scalar_one_or_none()
            if video:
                video.status = VideoStatus.ANALYZED
                await db.commit()
        
        # Stage 5: Finalize
        job.current_stage = "finalizing"
        job.progress = 90
        await self._update_job(job)
        
        await asyncio.sleep(0.5)
        
        # Mark job complete
        async with factory() as db:
            video_result = await db.execute(select(Video).where(Video.video_id == video_id))
            video = video_result.scalar_one_or_none()
            if video:
                video.status = VideoStatus.DONE
                await db.commit()
            
            job_result = await db.execute(select(Job).where(Job.id == job.id))
            job_obj = job_result.scalar_one_or_none()
            if job_obj:
                job_obj.status = JobStatus.DONE
                job_obj.progress = 100
                job_obj.current_stage = "completed"
                job_obj.updated_at = datetime.utcnow()
                await db.commit()
        
        logger.info(f"Completed video processing job {job.id}")
    
    async def _analyze_and_create_clips(
        self,
        video_id: str,
        job_id: int,
        transcript,
    ) -> int:
        """Analyze transcript and create clip candidates using LLM."""
        from ai.llm import get_llm_provider
        from database.sqlite import get_db
        import json
        
        config = load_config()
        
        # Get clip generation settings
        min_score = config.scoring.min_score
        max_clips = config.scoring.max_clips_per_video or 10
        target_duration = payload.get("duration", 45) if (payload := job.payload) else 45
        focus = payload.get("focus") if (payload := job.payload) else None
        
        # Prepare transcript chunks for LLM
        # Split transcript into ~5 minute chunks with overlap
        chunk_size = 300  # 5 minutes
        overlap = 45      # 45 seconds
        
        segments = transcript.segments
        chunks = []
        current_chunk = []
        current_start = 0
        
        for seg in segments:
            current_chunk.append(seg)
            if seg.end - current_start >= chunk_size:
                chunks.append({
                    "start": current_start,
                    "end": seg.end,
                    "text": " ".join(s.text for s in current_chunk),
                    "segments": current_chunk,
                })
                # Start next chunk with overlap
                overlap_segments = [s for s in current_chunk if s.end > seg.end - overlap]
                current_chunk = overlap_segments
                current_start = overlap_segments[0].start if overlap_segments else seg.end
        
        # Add remaining
        if current_chunk:
            chunks.append({
                "start": current_start,
                "end": current_chunk[-1].end,
                "text": " ".join(s.text for s in current_chunk),
                "segments": current_chunk,
            })
        
        logger.info(f"Analyzing {len(chunks)} transcript chunks for {video_id}")
        
        # Get LLM provider
        try:
            llm = get_llm_provider()
        except Exception as e:
            logger.warning(f"LLM provider not available: {e}")
            # Create mock clips as fallback
            return await self._create_mock_clips(video_id)
        
        all_candidates = []
        
        for i, chunk in enumerate(chunks):
            # Update progress
            job.current_stage = f"analyzing (chunk {i+1}/{len(chunks)})"
            job.progress = 50 + int((i / len(chunks)) * 30)
            await self._update_job(job)
            
            # Score chunk with LLM
            candidates = await self._score_chunk_with_llm(llm, chunk, target_duration, focus)
            all_candidates.extend(candidates)
        
        # Sort by score, deduplicate, limit
        all_candidates.sort(key=lambda x: x["score"], reverse=True)
        
        # Simple deduplication by time overlap
        final_candidates = []
        for cand in all_candidates:
            overlap = False
            for existing in final_candidates:
                # Check if overlap > 40%
                overlap_start = max(cand["start"], existing["start"])
                overlap_end = min(cand["end"], existing["end"])
                if overlap_start < overlap_end:
                    overlap_duration = overlap_end - overlap_start
                    cand_duration = cand["end"] - cand["start"]
                    if overlap_duration / cand_duration > 0.4:
                        overlap = True
                        break
            if not overlap:
                final_candidates.append(cand)
            if len(final_candidates) >= max_clips:
                break
        
        # Filter by minimum score
        final_candidates = [c for c in final_candidates if c["score"] >= min_score]
        
        # Save clips to database
        async with get_db() as db:
            for i, cand in enumerate(final_candidates):
                clip = Clip(
                    video_id=video_id,
                    start_sec=cand["start"],
                    end_sec=cand["end"],
                    score=cand["score"],
                    hook=cand.get("hook", ""),
                    description=cand.get("description", ""),
                    category=cand.get("category", "highlight"),
                    reason=cand.get("reason", ""),
                    subscores=cand.get("subscores"),
                    status=ClipStatus.CANDIDATE,
                )
                db.add(clip)
            
            await db.commit()
        
        return len(final_candidates)
    
    async def _score_chunk_with_llm(
        self,
        llm,
        chunk: dict,
        target_duration: int,
        focus: str | None,
    ) -> list[dict]:
        """Score a transcript chunk using LLM."""
        prompt = f"""Analyze this transcript chunk and identify the best {target_duration}-second clips for viral short-form content.

TRANSCRIPT (from {chunk['start']:.1f}s to {chunk['end']:.1f}s):
{chunk['text']}

{f"FOCUS: {focus}" if focus else ""}

TASK: Find 1-3 clip candidates in this chunk. For each candidate, provide:
- start: start time in seconds (relative to video start)
- end: end time in seconds (relative to video start) 
- score: 0-100 viral potential score
- hook: the opening hook (first 5-10 words)
- description: brief description
- category: one of [highlight, educational, funny, storytelling, controversial, insight]
- reason: why this clip would perform well
- subscores: {{"text": 0-100, "visual": 0-100, "reaction": 0-100, "audio": 0-100, "engagement": 0-100}}

Rules:
- Clips must be {config.scoring.min_duration}-{config.scoring.max_duration} seconds
- Prefer clips with strong hooks, emotional moments, or valuable insights
- Avoid clips starting/ending mid-sentence
- {f"Prioritize: {focus}" if focus else ""}

OUTPUT: JSON array of candidates."""
        
        schema = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "start": {"type": "number"},
                    "end": {"type": "number"},
                    "score": {"type": "integer", "minimum": 0, "maximum": 100},
                    "hook": {"type": "string"},
                    "description": {"type": "string"},
                    "category": {"type": "string"},
                    "reason": {"type": "string"},
                    "subscores": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "integer"},
                            "visual": {"type": "integer"},
                            "reaction": {"type": "integer"},
                            "audio": {"type": "integer"},
                            "engagement": {"type": "integer"},
                        },
                    },
                },
                "required": ["start", "end", "score", "hook", "description", "category", "reason"],
            },
        }
        
        try:
            result = await llm.generate_json(prompt, schema, temperature=0.3)
            return result
        except Exception as e:
            logger.warning(f"LLM scoring failed: {e}")
            return []
    
    async def _create_mock_clips(self, video_id: str) -> int:
        """Create mock clips when LLM is unavailable."""
        from database.sqlite import get_db
        
        async with get_db() as db:
            for i in range(3):
                clip = Clip(
                    video_id=video_id,
                    start_sec=i * 60.0,
                    end_sec=(i + 1) * 60.0,
                    score=80 - i * 10,
                    hook=f"Mock hook {i+1}",
                    description=f"Mock description {i+1}",
                    category="highlight",
                    reason=f"Mock reason {i+1}",
                    status=ClipStatus.CANDIDATE,
                )
                db.add(clip)
            
            await db.commit()
        
        return 3
    
    async def _render_clip_job(self, job: Job):
        """Render a single clip."""
        clip_id = job.clip_id
        if not clip_id:
            raise ValueError("No clip_id in job")
        
        # TODO: Implement actual clip rendering with FFmpeg
        # For now, just mark as rendered
        factory = get_session_factory()
        async with factory() as db:
            job_result = await db.execute(select(Job).where(Job.id == job.id))
            job_obj = job_result.scalar_one_or_none()
            if job_obj:
                job_obj.status = JobStatus.DONE
                job_obj.progress = 100
                job_obj.current_stage = "completed"
                job_obj.updated_at = datetime.utcnow()
                await db.commit()
            
            # Update clip status
            clip_result = await db.execute(select(Clip).where(Clip.id == clip_id))
            clip = clip_result.scalar_one_or_none()
            if clip:
                clip.status = ClipStatus.RENDERED
                await db.commit()
        
        logger.info(f"Completed clip rendering job {job.id}")
    
    async def _export_job(self, job: Job):
        """Export clips."""
        # TODO: Implement actual export
        factory = get_session_factory()
        async with factory() as db:
            job_result = await db.execute(select(Job).where(Job.id == job.id))
            job_obj = job_result.scalar_one_or_none()
            if job_obj:
                job_obj.status = JobStatus.DONE
                job_obj.progress = 100
                job_obj.current_stage = "completed"
                job_obj.updated_at = datetime.utcnow()
                await db.commit()
        
        logger.info(f"Completed export job {job.id}")
    
    async def _update_job(self, job: Job):
        """Update job progress in database."""
        factory = get_session_factory()
        async with factory() as db:
            result = await db.execute(select(Job).where(Job.id == job.id))
            job_obj = result.scalar_one_or_none()
            if job_obj:
                job_obj.progress = job.progress
                job_obj.current_stage = job.current_stage
                job_obj.updated_at = datetime.utcnow()
                await db.commit()
    
    async def _mark_job_failed(self, job: Job, error: str):
        """Mark job as failed."""
        factory = get_session_factory()
        async with factory() as db:
            result = await db.execute(select(Job).where(Job.id == job.id))
            job_obj = result.scalar_one_or_none()
            if job_obj:
                job_obj.status = JobStatus.FAILED
                job_obj.error_msg = error
                job_obj.updated_at = datetime.utcnow()
                await db.commit()


async def main():
    """Main entry point for the worker."""
    config = load_config()
    
    worker = LocalWorker(poll_interval=2.0)
    await worker.start()


if __name__ == "__main__":
    # Initialize database
    config = load_config()
    asyncio.run(init_db(config.data_dir))
    
    try:
        asyncio.run(main())
    finally:
        asyncio.run(close_db())