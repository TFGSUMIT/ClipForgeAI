"""WebSocket endpoints for real-time progress updates"""
from __future__ import annotations

import json
import logging
from typing import Dict, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter()


class ProgressEvent(BaseModel):
    job_id: int
    stage: str
    progress: float  # 0-1
    message: str
    clip: int | None = None
    total_clips: int | None = None


class ConnectionManager:
    """Manage WebSocket connections for progress broadcasting."""
    
    def __init__(self):
        # job_id -> set of WebSocket connections
        self.active_connections: Dict[int, Set[WebSocket]] = {}
        # Global connections for all jobs
        self.global_connections: Set[WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, job_id: int | None = None):
        await websocket.accept()
        if job_id is not None:
            if job_id not in self.active_connections:
                self.active_connections[job_id] = set()
            self.active_connections[job_id].add(websocket)
        else:
            self.global_connections.add(websocket)
        logger.info(f"WebSocket connected for job {job_id or 'global'}")
    
    def disconnect(self, websocket: WebSocket, job_id: int | None = None):
        if job_id is not None and job_id in self.active_connections:
            self.active_connections[job_id].discard(websocket)
            if not self.active_connections[job_id]:
                del self.active_connections[job_id]
        else:
            self.global_connections.discard(websocket)
        logger.info(f"WebSocket disconnected for job {job_id or 'global'}")
    
    async def broadcast_to_job(self, job_id: int, event: ProgressEvent):
        """Broadcast event to all connections watching a specific job."""
        if job_id in self.active_connections:
            dead_connections = set()
            message = event.model_dump_json()
            for ws in self.active_connections[job_id]:
                try:
                    await ws.send_text(message)
                except Exception:
                    dead_connections.add(ws)
            
            # Clean up dead connections
            for ws in dead_connections:
                self.active_connections[job_id].discard(ws)
    
    async def broadcast_global(self, event: ProgressEvent):
        """Broadcast event to all global connections."""
        dead_connections = set()
        message = event.model_dump_json()
        for ws in self.global_connections:
            try:
                await ws.send_text(message)
            except Exception:
                dead_connections.add(ws)
        
        for ws in dead_connections:
            self.global_connections.discard(ws)


manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    job: int | None = Query(None, alias="job"),
):
    """WebSocket endpoint for real-time progress updates.
    
    Connect with: ws://localhost:8765/ws?job=123
    Or without job parameter for global updates.
    """
    await manager.connect(websocket, job)
    
    try:
        while True:
            # Keep connection alive, handle incoming messages if needed
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                # Handle client messages (e.g., ping/pong, subscribe to different job)
                if msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
                elif msg.get("type") == "subscribe" and "job_id" in msg:
                    # Re-subscribe to different job
                    new_job_id = msg["job_id"]
                    manager.disconnect(websocket, job)
                    await manager.connect(websocket, new_job_id)
                    job = new_job_id
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket, job)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket, job)


async def broadcast_progress(event: ProgressEvent):
    """Broadcast progress event to relevant connections."""
    await manager.broadcast_to_job(event.job_id, event)
    await manager.broadcast_global(event)