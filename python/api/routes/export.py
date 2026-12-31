"""Export management endpoints"""
from __future__ import annotations

import logging
import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from app_config import get_config
from database.sqlite import get_db_session
from database.models import ExportRecord, Clip

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/exports", tags=["export"])


class ExportResponse(BaseModel):
    id: int
    clip_id: int
    clip_title: str
    video_title: str
    preset: str
    file_path: str
    file_size: int
    status: str
    progress: int
    error_msg: Optional[str] = None
    created_at: datetime
    duration: float
    
    class Config:
        from_attributes = True


class ExportListResponse(BaseModel):
    exports: List[ExportResponse]
    total: int
    page: int
    page_size: int


@router.get("", response_model=ExportListResponse)
async def list_exports(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session),
) -> ExportListResponse:
    """List exports with pagination and filtering."""
    query = (
        select(ExportRecord, Clip.title, Clip.video_id)
        .join(Clip, ExportRecord.clip_id == Clip.id)
        .order_by(desc(ExportRecord.created_at))
    )
    count_query = select(func.count(ExportRecord.id))
    
    if status:
        query = query.where(ExportRecord.status == status)
        count_query = count_query.where(ExportRecord.status == status)
    
    # Get total count
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination
    query = query.offset((page - 1) * page_size).limit(page_size)
    
    result = await db.execute(query)
    exports = result.all()
    
    # Get video titles
    export_responses = []
    for export, clip_title, video_id in exports:
        # Try to get video title
        video_result = await db.execute(
            select(Clip.video_id).where(Clip.id == export.clip_id)
        )
        video_id = video_result.scalar()
        
        video_title = video_id
        if video_id:
            from database.models import Video
            video_result = await db.execute(
                select(Video.title).where(Video.video_id == video_id)
            )
            video_title = video_result.scalar() or video_id
        
        export_responses.append(ExportResponse(
            id=export.id,
            clip_id=export.clip_id,
            clip_title=clip_title,
            video_title=video_title,
            preset=export.preset,
            file_path=export.file_path,
            file_size=export.file_size,
            status=export.status,
            progress=export.progress,
            error_msg=export.error_msg,
            created_at=export.created_at,
            duration=0.0,  # TODO: get from clip
        ))
    
    return ExportListResponse(
        exports=export_responses,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/{export_id}/retry")
async def retry_export(
    export_id: int,
    db: AsyncSession = Depends(get_db_session),
) -> ExportResponse:
    """Retry a failed export."""
    result = await db.execute(select(ExportRecord).where(ExportRecord.id == export_id))
    export = result.scalar_one_or_none()
    
    if not export:
        raise HTTPException(status_code=404, detail="Export not found")
    
    if export.status != "failed":
        raise HTTPException(status_code=400, detail="Can only retry failed exports")
    
    export.status = "exporting"
    export.progress = 0
    export.error_msg = None
    
    await db.commit()
    await db.refresh(export)
    
    # TODO: Trigger actual export via worker
    
    logger.info(f"Retrying export {export_id}")
    return ExportResponse.model_validate(export)


@router.delete("/{export_id}")
async def delete_export(
    export_id: int,
    delete_file: bool = False,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    """Delete an export record (and optionally the file)."""
    result = await db.execute(select(ExportRecord).where(ExportRecord.id == export_id))
    export = result.scalar_one_or_none()
    
    if not export:
        raise HTTPException(status_code=404, detail="Export not found")
    
    if delete_file and export.file_path:
        try:
            file_path = Path(export.file_path)
            if file_path.exists():
                file_path.unlink()
        except Exception as e:
            logger.warning(f"Failed to delete export file: {e}")
    
    await db.delete(export)
    await db.commit()
    
    logger.info(f"Deleted export {export_id}")
    return {"message": "Export deleted"}


@router.post("/open-folder")
async def open_export_folder(file_path: str) -> dict:
    """Open the folder containing an exported file."""
    import subprocess
    import sys
    
    path = Path(file_path).parent
    
    if not path.exists():
        raise HTTPException(status_code=404, detail="Folder not found")
    
    try:
        if sys.platform == "win32":
            subprocess.run(["explorer", str(path)], check=True)
        elif sys.platform == "darwin":
            subprocess.run(["open", str(path)], check=True)
        else:
            subprocess.run(["xdg-open", str(path)], check=True)
        
        return {"message": "Folder opened"}
    except Exception as e:
        logger.error(f"Failed to open folder: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to open folder: {e}")


@router.post("/batch")
async def batch_export(
    clip_ids: List[int],
    preset: str = "youtube_shorts",
    output_dir: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session),
) -> dict:
    """Export multiple clips."""
    config = get_config()
    
    # Determine output directory
    if output_dir:
        export_dir = Path(output_dir)
    else:
        export_dir = Path(config.data_dir) / "exports"
    
    export_dir.mkdir(parents=True, exist_ok=True)
    
    # Get clips
    clips_result = await db.execute(select(Clip).where(Clip.id.in_(clip_ids)))
    clips = clips_result.scalars().all()
    
    if not clips:
        raise HTTPException(status_code=404, detail="No clips found")
    
    exports_created = []
    
    for clip in clips:
        if not clip.file_path or not Path(clip.file_path).exists():
            logger.warning(f"Clip {clip.id} has no rendered file, skipping")
            continue
        
        # Generate output filename
        safe_title = "".join(c for c in clip.title if c.isalnum() or c in " -_").strip()
        output_filename = f"{safe_title}_{clip.id}.mp4"
        output_path = export_dir / output_filename
        
        # Copy file (in real implementation, this would re-encode with preset)
        try:
            shutil.copy2(clip.file_path, output_path)
            file_size = output_path.stat().st_size
            
            export_record = ExportRecord(
                clip_id=clip.id,
                preset=preset,
                file_path=str(output_path),
                file_size=file_size,
                status="completed",
                progress=100,
            )
            db.add(export_record)
            exports_created.append(export_record)
        except Exception as e:
            logger.error(f"Failed to export clip {clip.id}: {e}")
            export_record = ExportRecord(
                clip_id=clip.id,
                preset=preset,
                file_path=str(output_path),
                file_size=0,
                status="failed",
                progress=0,
                error_msg=str(e),
            )
            db.add(export_record)
    
    await db.commit()
    
    logger.info(f"Batch exported {len(exports_created)} clips")
    return {
        "message": f"Exported {len(exports_created)} clips",
        "exports": [ExportResponse.model_validate(e) for e in exports_created],
    }