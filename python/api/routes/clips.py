"""Clip management endpoints"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.sqlite import get_db_session
from database.models import Clip, ClipStatus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/clips", tags=["clips"])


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


class ClipUpdate(BaseModel):
    title: Optional[str] = None
    start_sec: Optional[float] = None
    end_sec: Optional[float] = None
    description: Optional[str] = None
    category: Optional[str] = None


class ClipListResponse(BaseModel):
    clips: List[ClipResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=ClipListResponse)
async def list_clips(
    video_id: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[ClipStatus] = None,
    min_score: Optional[int] = None,
    db: AsyncSession = Depends(get_db_session),
) -> ClipListResponse:
    """List clips with pagination and filtering."""
    query = select(Clip).order_by(desc(Clip.score))
    count_query = select(func.count(Clip.id))
    
    if video_id:
        query = query.where(Clip.video_id == video_id)
        count_query = count_query.where(Clip.video_id == video_id)
    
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


@router.get("/{clip_id}", response_model=ClipResponse)
async def get_clip(
    clip_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> ClipResponse:
    """Get a specific clip by ID."""
    result = await db.execute(select(Clip).where(Clip.id == clip_id))
    clip = result.scalar_one_or_none()
    
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    
    return ClipResponse.model_validate(clip)


@router.get("/review/pending", response_model=List[ClipResponse])
async def get_clips_for_review(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db_session),
) -> List[ClipResponse]:
    """Get clips pending review."""
    query = (
        select(Clip)
        .where(Clip.status.in_([ClipStatus.CANDIDATE, ClipStatus.RENDERED]))
        .order_by(desc(Clip.score))
        .limit(limit)
    )
    
    result = await db.execute(query)
    clips = result.scalars().all()
    
    return [ClipResponse.model_validate(c) for c in clips]


@router.post("/{clip_id}/approve")
async def approve_clip(
    clip_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> ClipResponse:
    """Approve a clip for export."""
    result = await db.execute(select(Clip).where(Clip.id == clip_id))
    clip = result.scalar_one_or_none()
    
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    
    if clip.status not in [ClipStatus.CANDIDATE, ClipStatus.RENDERED]:
        raise HTTPException(status_code=400, detail=f"Cannot approve clip with status {clip.status}")
    
    clip.status = ClipStatus.APPROVED
    clip.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(clip)
    
    logger.info(f"Approved clip {clip_id}")
    return ClipResponse.model_validate(clip)


@router.post("/{clip_id}/reject")
async def reject_clip(
    clip_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> ClipResponse:
    """Reject a clip."""
    result = await db.execute(select(Clip).where(Clip.id == clip_id))
    clip = result.scalar_one_or_none()
    
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    
    clip.status = ClipStatus.REJECTED
    clip.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(clip)
    
    logger.info(f"Rejected clip {clip_id}")
    return ClipResponse.model_validate(clip)


@router.patch("/{clip_id}", response_model=ClipResponse)
async def update_clip(
    clip_id: int,
    clip_data: ClipUpdate,
    db: AsyncSession = Depends(get_db_session),
) -> ClipResponse:
    """Update clip metadata."""
    result = await db.execute(select(Clip).where(Clip.id == clip_id))
    clip = result.scalar_one_or_none()
    
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    
    update_data = clip_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(clip, field, value)
    
    clip.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(clip)
    
    logger.info(f"Updated clip {clip_id}")
    return ClipResponse.model_validate(clip)


@router.post("/{clip_id}/render")
async def render_clip(
    clip_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> ClipResponse:
    """Trigger clip rendering."""
    result = await db.execute(select(Clip).where(Clip.id == clip_id))
    clip = result.scalar_one_or_none()
    
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    
    if clip.status == ClipStatus.RENDERING:
        raise HTTPException(status_code=400, detail="Clip is already rendering")
    
    clip.status = ClipStatus.RENDERING
    clip.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(clip)
    
    # TODO: Actually trigger rendering via worker
    # For now, just update status
    
    logger.info(f"Started rendering clip {clip_id}")
    return ClipResponse.model_validate(clip)


@router.delete("/{clip_id}")
async def delete_clip(
    clip_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    """Delete a clip."""
    result = await db.execute(select(Clip).where(Clip.id == clip_id))
    clip = result.scalar_one_or_none()
    
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    
    await db.delete(clip)
    await db.commit()
    
    logger.info(f"Deleted clip {clip_id}")
    return {"message": "Clip deleted"}