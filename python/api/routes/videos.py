"""Video management endpoints"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.sqlite import get_db_session
from database.models import Video, VideoStatus, Clip, ClipStatus, Job, JobStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/videos", tags=["videos"])


class ClipResponse(BaseModel):
    id: int
    video_id: str
    start_sec: float
    end_sec: float
    score: int
    hook: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    reason: Optional[str] = None
    subscores: Optional[dict] = None
    file_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    render_opts: Optional[dict] = None
    status: ClipStatus
    exported_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ClipListResponse(BaseModel):
    clips: List[ClipResponse]
    total: int
    page: int
    page_size: int


class VideoResponse(BaseModel):
    video_id: str
    source_url: str
    platform: str
    title: Optional[str] = None
    channel_name: Optional[str] = None
    duration_sec: Optional[float] = None
    status: VideoStatus
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    fps: Optional[float] = None
    error_msg: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class VideoListResponse(BaseModel):
    videos: List[VideoResponse]
    total: int
    page: int
    page_size: int


class GenerateClipsRequest(BaseModel):
    duration: int = 45
    min_score: int = 60
    focus: Optional[str] = None


class GenerateClipsResponse(BaseModel):
    message: str
    job_id: int


@router.get("", response_model=VideoListResponse)
async def list_videos(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[VideoStatus] = None,
    platform: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session),
) -> VideoListResponse:
    """List videos with pagination and filtering."""
    query = select(Video).order_by(desc(Video.created_at))
    count_query = select(func.count(Video.video_id))
    
    if status:
        query = query.where(Video.status == status)
        count_query = count_query.where(Video.status == status)
    
    if platform:
        query = query.where(Video.platform == platform)
        count_query = count_query.where(Video.platform == platform)
    
    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    videos = result.scalars().all()
    
    return VideoListResponse(
        videos=[VideoResponse.model_validate(v) for v in videos],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(
    video_id: str,
    db: AsyncSession = Depends(get_db_session),
) -> VideoResponse:
    """Get a specific video by ID."""
    result = await db.execute(select(Video).where(Video.video_id == video_id))
    video = result.scalar_one_or_none()
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    return VideoResponse.model_validate(video)


@router.delete("/{video_id}")
async def delete_video(
    video_id: str,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    """Delete a video and all associated clips."""
    result = await db.execute(select(Video).where(Video.video_id == video_id))
    video = result.scalar_one_or_none()
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    await db.delete(video)
    await db.commit()
    
    logger.info(f"Deleted video {video_id}")
    return {"message": "Video deleted"}


@router.patch("/{video_id}/status")
async def update_video_status(
    video_id: str,
    status: VideoStatus,
    error_msg: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session),
) -> VideoResponse:
    """Update video status."""
    result = await db.execute(select(Video).where(Video.video_id == video_id))
    video = result.scalar_one_or_none()
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    video.status = status
    if error_msg:
        video.error_msg = error_msg
    video.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(video)
    
    logger.info(f"Updated video {video_id} status to {status}")
    return VideoResponse.model_validate(video)


@router.post("/{video_id}/generate-clips", response_model=GenerateClipsResponse)
async def generate_clips(
    video_id: str,
    request: GenerateClipsRequest,
    db: AsyncSession = Depends(get_db_session),
) -> GenerateClipsResponse:
    """Generate clip candidates from transcribed video."""
    result = await db.execute(select(Video).where(Video.video_id == video_id))
    video = result.scalar_one_or_none()
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    if video.status != VideoStatus.DONE and video.status != VideoStatus.TRANSCRIBED:
        raise HTTPException(status_code=400, detail=f"Video must be transcribed first (current status: {video.status})")
    
    # Create analysis job
    job = Job(
        type="generate_clips",
        payload={
            "video_id": video_id,
            "duration": request.duration,
            "min_score": request.min_score,
            "focus": request.focus,
        },
        status=JobStatus.QUEUED,
        video_id=video_id,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    
    logger.info(f"Created clip generation job {job.id} for video {video_id}")
    return GenerateClipsResponse(message="Clip generation started", job_id=job.id)


@router.get("/{video_id}/transcript")
async def get_transcript(
    video_id: str,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    """Get transcript for a video."""
    from pipeline.stages.transcribe import get_cached_transcript
    
    result = await db.execute(select(Video).where(Video.video_id == video_id))
    video = result.scalar_one_or_none()
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    transcript = await get_cached_transcript(video_id)
    
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript not found")
    
    return transcript.to_dict()


@router.get("/{video_id}/clips", response_model=ClipListResponse)
async def list_video_clips(
    video_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[ClipStatus] = None,
    min_score: Optional[int] = None,
    db: AsyncSession = Depends(get_db_session),
) -> ClipListResponse:
    """List clips for a specific video."""
    result = await db.execute(select(Video).where(Video.video_id == video_id))
    video = result.scalar_one_or_none()
    
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    query = select(Clip).where(Clip.video_id == video_id).order_by(desc(Clip.score))
    count_query = select(func.count(Clip.id)).where(Clip.video_id == video_id)
    
    if status:
        query = query.where(Clip.status == status)
        count_query = count_query.where(Clip.status == status)
    
    if min_score is not None:
        query = query.where(Clip.score >= min_score)
        count_query = count_query.where(Clip.score >= min_score)
    
    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    clips = result.scalars().all()
    
    return ClipListResponse(
        clips=[ClipResponse.model_validate(c) for c in clips],
        total=total,
        page=page,
        page_size=page_size,
    )