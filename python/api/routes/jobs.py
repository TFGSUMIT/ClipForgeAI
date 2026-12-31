"""Job management endpoints"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.sqlite import get_db_session
from database.models import Job, Video, JobStatus, JobType, VideoStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobCreate(BaseModel):
    type: JobType
    payload: dict


class JobResponse(BaseModel):
    id: int
    type: JobType
    payload: dict
    status: JobStatus
    video_id: Optional[str] = None
    clip_id: Optional[int] = None
    progress: int
    current_stage: Optional[str] = None
    error_msg: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    jobs: List[JobResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=JobListResponse)
async def list_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[JobStatus] = None,
    type: Optional[JobType] = None,
    db: AsyncSession = Depends(get_db_session),
) -> JobListResponse:
    """List jobs with pagination and filtering."""
    query = select(Job).order_by(desc(Job.created_at))
    count_query = select(func.count(Job.id))
    
    if status:
        query = query.where(Job.status == status)
        count_query = count_query.where(Job.status == status)
    
    if type:
        query = query.where(Job.type == type)
        count_query = count_query.where(Job.type == type)
    
    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    jobs = result.scalars().all()
    
    return JobListResponse(
        jobs=[JobResponse.model_validate(job) for job in jobs],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=JobResponse, status_code=201)
async def create_job(
    job_data: JobCreate,
    db: AsyncSession = Depends(get_db_session),
) -> JobResponse:
    """Create a new job."""
    # Validate URL or file path for process_video jobs
    if job_data.type == JobType.PROCESS:
        payload = job_data.payload
        if not payload.get("url") and not payload.get("file"):
            raise HTTPException(status_code=400, detail="Either url or file must be provided")
    
    job = Job(
        type=job_data.type,
        payload=job_data.payload,
        status=JobStatus.QUEUED,
    )
    
    # If processing a video, extract video_id from payload
    if job_data.type == JobType.PROCESS:
        payload = job_data.payload
        if payload.get("url"):
            # Generate a video_id from URL (simple hash)
            job.video_id = str(uuid.uuid5(uuid.NAMESPACE_URL, payload["url"]))[:16]
        elif payload.get("file"):
            job.video_id = str(uuid.uuid5(uuid.NAMESPACE_URL, payload["file"]))[:16]
    
    db.add(job)
    await db.commit()
    await db.refresh(job)
    
    # If it's a process job, also create or update a video record
    if job_data.type == JobType.PROCESS and job.video_id:
        payload = job_data.payload
        
        # Check if video already exists
        existing_video_result = await db.execute(select(Video).where(Video.video_id == job.video_id))
        existing_video = existing_video_result.scalar_one_or_none()
        
        if existing_video:
            # Update existing video
            existing_video.source_url = payload.get("url", "")
            existing_video.platform = "local" if payload.get("file") else "youtube"
            existing_video.title = payload.get("title", "Untitled")
            existing_video.status = VideoStatus.QUEUED
            existing_video.error_msg = None
            await db.commit()
            await db.refresh(existing_video)
        else:
            # Create new video record
            video = Video(
                video_id=job.video_id,
                source_url=payload.get("url", ""),
                platform="local" if payload.get("file") else "youtube",
                title=payload.get("title", "Untitled"),
                status=VideoStatus.QUEUED,
            )
            db.add(video)
            await db.commit()
    
    logger.info(f"Created job {job.id} of type {job.type}")
    return JobResponse.model_validate(job)


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> JobResponse:
    """Get a specific job by ID."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobResponse.model_validate(job)


@router.post("/{job_id}/cancel")
async def cancel_job(
    job_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    """Cancel a queued or running job."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status not in [JobStatus.QUEUED, JobStatus.RUNNING]:
        raise HTTPException(status_code=400, detail=f"Cannot cancel job with status {job.status}")
    
    job.status = JobStatus.CANCELLED
    job.updated_at = datetime.utcnow()
    await db.commit()
    
    logger.info(f"Cancelled job {job_id}")
    return {"message": "Job cancelled"}


@router.post("/{job_id}/retry")
async def retry_job(
    job_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> JobResponse:
    """Retry a failed or cancelled job."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status not in [JobStatus.FAILED, JobStatus.CANCELLED]:
        raise HTTPException(status_code=400, detail=f"Cannot retry job with status {job.status}")
    
    # Reset job status
    job.status = JobStatus.QUEUED
    job.progress = 0
    job.current_stage = None
    job.error_msg = None
    job.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(job)
    
    logger.info(f"Retried job {job_id}")
    return JobResponse.model_validate(job)


@router.delete("/{job_id}")
async def delete_job(
    job_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    """Delete a job (only if not running)."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status == JobStatus.RUNNING:
        raise HTTPException(status_code=400, detail="Cannot delete running job")
    
    await db.delete(job)
    await db.commit()
    
    logger.info(f"Deleted job {job_id}")
    return {"message": "Job deleted"}


@router.post("/cancel")
async def cancel_all_jobs(db: AsyncSession = Depends(get_db_session)) -> dict:
    """Cancel all running jobs."""
    result = await db.execute(
        select(Job).where(Job.status.in_([JobStatus.QUEUED, JobStatus.RUNNING]))
    )
    jobs = result.scalars().all()
    
    for job in jobs:
        job.status = JobStatus.CANCELLED
        job.updated_at = datetime.utcnow()
    
    await db.commit()
    
    logger.info(f"Cancelled {len(jobs)} jobs")
    return {"message": f"Cancelled {len(jobs)} jobs"}