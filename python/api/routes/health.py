"""Health check endpoints"""
from __future__ import annotations

import logging
import subprocess
import sys
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app_config import get_config
from database.sqlite import get_db_session
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


class FFmpegInfo(BaseModel):
    available: bool
    version: Optional[str] = None
    error: Optional[str] = None


class CloudAIInfo(BaseModel):
    configured: bool
    provider: Optional[str] = None


class HealthResponse(BaseModel):
    backend: str
    database: str
    ffmpeg: FFmpegInfo
    cloud_ai: CloudAIInfo


def check_ffmpeg() -> FFmpegInfo:
    """Check if FFmpeg is available and get version."""
    ffmpeg_path = get_config().video.ffmpeg_path or "ffmpeg"
    
    try:
        result = subprocess.run(
            [ffmpeg_path, "-version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            # Parse version from first line
            first_line = result.stdout.split('\n')[0]
            version = first_line.split()[2] if len(first_line.split()) > 2 else "unknown"
            return FFmpegInfo(available=True, version=version)
        else:
            return FFmpegInfo(available=False, error=result.stderr)
    except FileNotFoundError:
        return FFmpegInfo(available=False, error="FFmpeg not found in PATH")
    except subprocess.TimeoutExpired:
        return FFmpegInfo(available=False, error="FFmpeg check timed out")
    except Exception as e:
        return FFmpegInfo(available=False, error=str(e))


def check_cloud_ai() -> CloudAIInfo:
    """Check if cloud AI providers are configured."""
    import os
    
    config = get_config()
    
    # Check for API keys in environment
    providers = {
        "openrouter": os.getenv("OPENROUTER_API_KEY"),
        "openai": os.getenv("OPENAI_API_KEY"),
        "anthropic": os.getenv("ANTHROPIC_API_KEY"),
        "google": os.getenv("GOOGLE_API_KEY"),
        "groq": os.getenv("GROQ_API_KEY"),
        "elevenlabs": os.getenv("ELEVENLABS_API_KEY"),
    }
    
    configured_providers = [k for k, v in providers.items() if v]
    
    if configured_providers:
        return CloudAIInfo(
            configured=True,
            provider=", ".join(configured_providers)
        )
    return CloudAIInfo(configured=False)


@router.get("", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db_session)) -> HealthResponse:
    """Health check endpoint."""
    # Check database
    db_status = "disconnected"
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
    
    return HealthResponse(
        backend="online",
        database=db_status,
        ffmpeg=check_ffmpeg(),
        cloud_ai=check_cloud_ai(),
    )


@router.get("/version")
async def version() -> dict:
    """Get version info."""
    return {
        "version": "0.1.0",
        "name": "ClipForge AI",
        "python_version": sys.version,
    }