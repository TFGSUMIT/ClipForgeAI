"""Settings management endpoints"""
from __future__ import annotations

import logging
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app_config import get_config, save_config
from database.sqlite import get_db_session

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsResponse(BaseModel):
    app: Dict[str, Any]
    video: Dict[str, Any]
    tracking: Dict[str, Any]
    transcription: Dict[str, Any]
    ai: Dict[str, Any]
    scoring: Dict[str, Any]
    clips: Dict[str, Any]
    queue: Dict[str, Any]
    publish: Dict[str, Any]
    editor: Dict[str, Any]


class SettingsUpdate(BaseModel):
    app: Dict[str, Any] | None = None
    video: Dict[str, Any] | None = None
    tracking: Dict[str, Any] | None = None
    transcription: Dict[str, Any] | None = None
    ai: Dict[str, Any] | None = None
    scoring: Dict[str, Any] | None = None
    clips: Dict[str, Any] | None = None
    queue: Dict[str, Any] | None = None
    publish: Dict[str, Any] | None = None
    editor: Dict[str, Any] | None = None


@router.get("", response_model=SettingsResponse)
async def get_settings() -> SettingsResponse:
    """Get current settings."""
    config = get_config()
    return SettingsResponse(**config.to_toml_dict())


@router.patch("", response_model=SettingsResponse)
async def update_settings(
    settings_update: SettingsUpdate,
    db: AsyncSession = Depends(get_db_session),
) -> SettingsResponse:
    """Update settings."""
    config = get_config()
    
    # Update only provided sections
    update_data = settings_update.model_dump(exclude_unset=True)
    
    for section, values in update_data.items():
        if hasattr(config, section) and values:
            section_obj = getattr(config, section)
            for key, value in values.items():
                if hasattr(section_obj, key):
                    setattr(section_obj, key, value)
    
    # Save to config file
    save_config(config)
    
    logger.info(f"Updated settings sections: {list(update_data.keys())}")
    return SettingsResponse(**config.to_toml_dict())


@router.post("/test-ffmpeg")
async def test_ffmpeg() -> Dict[str, Any]:
    """Test FFmpeg installation."""
    import subprocess
    
    config = get_config()
    ffmpeg_path = config.video.ffmpeg_path or "ffmpeg"
    
    try:
        result = subprocess.run(
            [ffmpeg_path, "-version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        
        if result.returncode == 0:
            first_line = result.stdout.split('\n')[0]
            version = first_line.split()[2] if len(first_line.split()) > 2 else "unknown"
            return {
                "success": True,
                "version": version,
                "path": ffmpeg_path,
            }
        else:
            return {
                "success": False,
                "error": result.stderr,
                "path": ffmpeg_path,
            }
    except FileNotFoundError:
        return {
            "success": False,
            "error": "FFmpeg not found in PATH",
            "path": ffmpeg_path,
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": "FFmpeg check timed out",
            "path": ffmpeg_path,
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "path": ffmpeg_path,
        }


@router.post("/test-api-key")
async def test_api_key(provider: str) -> Dict[str, Any]:
    """Test an API key for a cloud provider."""
    import os
    
    env_vars = {
        "openrouter": "OPENROUTER_API_KEY",
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "google": "GOOGLE_API_KEY",
        "groq": "GROQ_API_KEY",
        "elevenlabs": "ELEVENLABS_API_KEY",
    }
    
    env_var = env_vars.get(provider.lower())
    if not env_var:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {provider}")
    
    api_key = os.getenv(env_var)
    if not api_key:
        return {
            "success": False,
            "error": f"API key not configured (set {env_var})",
        }
    
    # Try to validate the key with a simple API call
    try:
        if provider.lower() == "openrouter":
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://openrouter.ai/api/v1/models",
                    headers={"Authorization": f"Bearer {api_key}"},
                    timeout=10,
                )
                if response.status_code == 200:
                    return {"success": True}
                else:
                    return {"success": False, "error": f"API returned {response.status_code}"}
        
        elif provider.lower() == "openai":
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.openai.com/v1/models",
                    headers={"Authorization": f"Bearer {api_key}"},
                    timeout=10,
                )
                if response.status_code == 200:
                    return {"success": True}
                else:
                    return {"success": False, "error": f"API returned {response.status_code}"}
        
        # For other providers, just check if key exists
        return {"success": True}
        
    except Exception as e:
        return {"success": False, "error": str(e)}