"""Download pipeline stage using yt-dlp"""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import sys
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.sqlite import get_db
from database.models import Video, VideoStatus, Job, JobStatus
from app_config import get_config

logger = logging.getLogger(__name__)


def get_yt_dlp_path() -> str:
    """Get the full path to yt-dlp executable."""
    # First check if yt-dlp is in PATH
    yt_dlp_path = shutil.which("yt-dlp")
    if yt_dlp_path:
        return yt_dlp_path
    
    # Check common Python Scripts directory locations
    # Get the Python installation directory from sys.executable
    python_dir = Path(sys.executable).parent
    python_scripts = python_dir / "Scripts" / "yt-dlp.exe"
    if python_scripts.exists():
        return str(python_scripts)
    
    # Check if we're in a virtual environment or conda
    # Check the parent directory of the Python executable (could be venv/bin or similar)
    python_parent = python_dir.parent
    venv_scripts = python_parent / "Scripts" / "yt-dlp.exe"
    if venv_scripts.exists():
        return str(venv_scripts)
    
    # Check common Python installation locations on Windows
    common_locations = [
        Path(sys.prefix) / "Scripts" / "yt-dlp.exe",
        Path(sys.base_prefix) / "Scripts" / "yt-dlp.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Python" / "pythoncore-3.14-64" / "Scripts" / "yt-dlp.exe",
        Path(os.environ.get("APPDATA", "")) / "Python" / "Scripts" / "yt-dlp.exe",
        Path(os.environ.get("USERPROFILE", "")) / "AppData" / "Local" / "Python" / "pythoncore-3.14-64" / "Scripts" / "yt-dlp.exe",
    ]
    
    for loc in common_locations:
        if loc.exists():
            return str(loc)
    
    # Fallback to just "yt-dlp" and let the system handle it
    return "yt-dlp"


async def download_video(
    video_id: str,
    job_id: int,
    url: str,
    platform: str = "youtube",
    title: str | None = None,
) -> Path:
    """
    Download video using yt-dlp.
    
    Process:
    1. Create download directory
    2. Run yt-dlp with format selection (prefer H.264)
    3. Extract metadata
    4. Update video record
    5. Return path to downloaded file
    """
    config = get_config()
    
    downloads_dir = Path(config.data_dir) / "downloads"
    downloads_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = downloads_dir / f"{video_id}.mp4"
    
    async with get_db() as db:
        # Get or create video record
        result = await db.execute(select(Video).where(Video.video_id == video_id))
        video = result.scalar_one_or_none()
        
        if not video:
            video = Video(
                video_id=video_id,
                source_url=url,
                platform=platform,
                title=title or "Unknown",
                status=VideoStatus.DOWNLOADING,
            )
            db.add(video)
        else:
            video.status = VideoStatus.DOWNLOADING
            video.source_url = url
            video.platform = platform
            if title:
                video.title = title
        
        await db.commit()
        
        # Update job
        job_result = await db.execute(select(Job).where(Job.id == job_id))
        job = job_result.scalar_one_or_none()
        if job:
            job.current_stage = "downloading"
            job.progress = 5
            await db.commit()
    
    try:
        # Get full path to yt-dlp
        yt_dlp_path = get_yt_dlp_path()
        
        # Build yt-dlp command
        cmd = [
            yt_dlp_path,
            "--no-playlist",
            "--format", "bestvideo[ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "--merge-output-format", "mp4",
            "--output", str(output_path),
            "--write-info-json",
            "--write-thumbnail",
            "--no-warnings",
            url,
        ]
        
        logger.info(f"Downloading video: {url} (using {yt_dlp_path})")
        
        # Run yt-dlp
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
            error = stderr.decode('utf-8', errors='replace') if stderr else "Unknown error"
            raise RuntimeError(f"yt-dlp failed: {error}")
        
        # Find the actual output file (yt-dlp might change extension)
        downloaded_files = list(downloads_dir.glob(f"{video_id}.*"))
        video_files = [f for f in downloaded_files if f.suffix in [".mp4", ".mkv", ".webm", ".mov"]]
        
        if not video_files:
            raise RuntimeError("No video file found after download")
        
        actual_path = video_files[0]
        
        # Rename to standard .mp4 if needed
        if actual_path.suffix != ".mp4":
            new_path = actual_path.with_suffix(".mp4")
            actual_path.rename(new_path)
            actual_path = new_path
        
        # Extract metadata from info.json
        info_json = downloads_dir / f"{video_id}.info.json"
        metadata = {}
        if info_json.exists():
            import json
            with open(info_json, "r", encoding="utf-8") as f:
                metadata = json.load(f)
            
            # Update video with metadata
            async with get_db() as db:
                result = await db.execute(select(Video).where(Video.video_id == video_id))
                video = result.scalar_one_or_none()
                if video:
                    video.title = metadata.get("title", video.title)
                    video.channel_name = metadata.get("uploader") or metadata.get("channel")
                    video.duration_sec = metadata.get("duration")
                    video.file_path = str(actual_path)
                    video.file_size = actual_path.stat().st_size
                    video.status = VideoStatus.DOWNLOADED
                    await db.commit()
        else:
            # Update with basic info
            async with get_db() as db:
                result = await db.execute(select(Video).where(Video.video_id == video_id))
                video = result.scalar_one_or_none()
                if video:
                    video.file_path = str(actual_path)
                    video.file_size = actual_path.stat().st_size
                    video.status = VideoStatus.DOWNLOADED
                    await db.commit()
        
        # Update job progress
        if job:
            async with get_db() as db:
                job_result = await db.execute(select(Job).where(Job.id == job_id))
                job = job_result.scalar_one_or_none()
                if job:
                    job.progress = 100
                    job.current_stage = "downloaded"
                    await db.commit()
        
        logger.info(f"Downloaded video to {actual_path}")
        return actual_path
        
    except Exception as e:
        logger.error(f"Download failed for {video_id}: {e}", exc_info=True)
        
        # Update video status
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
        
        # Clean up partial download
        output_path.unlink(missing_ok=True)
        
        raise


async def download_local_file(
    video_id: str,
    job_id: int,
    file_path: str,
) -> Path:
    """Handle local file import (copy to downloads dir)."""
    config = get_config()
    
    downloads_dir = Path(config.data_dir) / "downloads"
    downloads_dir.mkdir(parents=True, exist_ok=True)
    
    source = Path(file_path)
    if not source.exists():
        raise FileNotFoundError(f"Source file not found: {file_path}")
    
    # Copy to downloads directory
    dest = downloads_dir / f"{video_id}{source.suffix}"
    import shutil
    shutil.copy2(source, dest)
    
    # Convert to mp4 if needed
    if dest.suffix.lower() != ".mp4":
        from utils.ffmpeg import convert_to_h264
        mp4_path = dest.with_suffix(".mp4")
        await convert_to_h264(dest, mp4_path)
        dest.unlink()
        dest = mp4_path
    
    # Update video record
    async with get_db() as db:
        result = await db.execute(select(Video).where(Video.video_id == video_id))
        video = result.scalar_one_or_none()
        if video:
            video.file_path = str(dest)
            video.file_size = dest.stat().st_size
            video.status = VideoStatus.DOWNLOADED
            video.platform = "local"
            await db.commit()
    
    if job:
        async with get_db() as db:
            job_result = await db.execute(select(Job).where(Job.id == job_id))
            job = job_result.scalar_one_or_none()
            if job:
                job.progress = 100
                job.current_stage = "downloaded"
                await db.commit()
    
    logger.info(f"Imported local file to {dest}")
    return dest


import asyncio