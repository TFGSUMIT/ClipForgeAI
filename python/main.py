"""ClipForge AI - FastAPI Backend Entry Point"""
from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app_config import get_config, load_config
from database.sqlite import init_db, close_db
from api.routes import health, jobs, videos, clips, settings, export
from api.websocket import router as ws_router
from utils.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    config = load_config()
    setup_logging(config.log_level)
    
    logger = logging.getLogger(__name__)
    logger.info("Starting ClipForge AI backend...")
    
    # Initialize database
    await init_db(config.data_dir)
    logger.info("Database initialized")
    
    # Ensure data directories exist
    data_dir = Path(config.data_dir)
    (data_dir / "downloads").mkdir(parents=True, exist_ok=True)
    (data_dir / "transcripts").mkdir(parents=True, exist_ok=True)
    (data_dir / "clips").mkdir(parents=True, exist_ok=True)
    (data_dir / "exports").mkdir(parents=True, exist_ok=True)
    (data_dir / "logs").mkdir(parents=True, exist_ok=True)
    
    yield
    
    # Shutdown
    logger.info("Shutting down ClipForge AI backend...")
    await close_db()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    config = get_config()
    
    app = FastAPI(
        title="ClipForge AI",
        description="AI-powered video clipping backend",
        version="0.1.0",
        lifespan=lifespan,
    )
    
    # CORS for Tauri frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:1420", "tauri://localhost", "https://tauri.localhost"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include routers
    app.include_router(health.router, prefix="/api", tags=["health"])
    app.include_router(jobs.router, prefix="/api", tags=["jobs"])
    app.include_router(videos.router, prefix="/api", tags=["videos"])
    app.include_router(clips.router, prefix="/api", tags=["clips"])
    app.include_router(settings.router, prefix="/api", tags=["settings"])
    app.include_router(export.router, prefix="/api", tags=["export"])
    app.include_router(ws_router, tags=["websocket"])
    
    # Static files for exports
    exports_dir = Path(config.data_dir) / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/exports", StaticFiles(directory=str(exports_dir)), name="exports")
    
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    config = get_config()
    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        reload=False,
        log_level=config.log_level.lower(),
    )