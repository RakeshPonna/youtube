"""
FastAPI Backend — YouTube Automation Dashboard API
Serves real-time pipeline data and WebSocket stream
"""
import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from starlette.websockets import WebSocketState
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

load_dotenv()
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent.parent / "data"

app = FastAPI(
    title="Zeal_into_myworld — YouTube Automation API",
    description="AI-powered YouTube automation system dashboard",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── WebSocket Manager ────────────────────────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)
        logger.info(f"WebSocket client connected. Total: {len(self.active)}")

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)
        logger.info(f"WebSocket client disconnected. Total: {len(self.active)}")

    async def broadcast(self, data: dict):
        message = json.dumps(data, default=str)
        dead = []
        for ws in self.active:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


async def ws_broadcast(data: dict):
    """Broadcast function injected into orchestrator."""
    await manager.broadcast(data)


# ─── Startup ──────────────────────────────────────────────────────────────────

_orchestrator_task = None


@app.on_event("startup")
async def startup():
    global _orchestrator_task
    # Start orchestrator in background
    from agents.orchestrator import start_orchestrator
    _orchestrator_task = asyncio.create_task(
        start_orchestrator(manual_trigger=False, ws_broadcast=ws_broadcast)
    )
    logger.info("✅ Orchestrator agent started in background")


# ─── WebSocket Endpoint ───────────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Send current state immediately on connect
        from agents.orchestrator import get_pipeline_state
        state = get_pipeline_state()
        await websocket.send_text(json.dumps({"type": "state_sync", "data": state}, default=str))

        while True:
            try:
                # Wait for client message or disconnect; send keepalive ping on timeout
                await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
            except asyncio.TimeoutError:
                if (
                    websocket.client_state != WebSocketState.CONNECTED
                    or websocket.application_state != WebSocketState.CONNECTED
                ):
                    break
                await websocket.send_text(json.dumps({"type": "ping"}))
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        manager.disconnect(websocket)


# ─── REST API Routes ──────────────────────────────────────────────────────────

@app.get("/api/status")
async def get_status():
    """Get current pipeline status and progress."""
    from agents.orchestrator import get_pipeline_state
    return get_pipeline_state()


@app.post("/api/trigger")
async def trigger_pipeline(background_tasks: BackgroundTasks):
    """Manually trigger the pipeline (for testing)."""
    from agents.orchestrator import run_full_pipeline, pipeline_state
    if pipeline_state.get("status") == "running":
        return {
            "message": "Pipeline is already running",
            "status": "running",
            "already_running": True,
        }
    pipeline_state["status"] = "running"
    background_tasks.add_task(run_full_pipeline)
    return {
        "message": "Pipeline triggered",
        "status": "running",
        "already_running": False,
        "started_at": datetime.utcnow().isoformat(),
    }


@app.get("/api/config")
async def get_config():
    """Get channel configuration."""
    config_file = Path(__file__).parent.parent.parent / "config" / "channel_config.json"
    return json.loads(config_file.read_text())


@app.get("/api/topics")
async def get_topics(date: str | None = None):
    """Get selected topics for a given date (default: today)."""
    if not date:
        from zoneinfo import ZoneInfo
        date = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    topics_file = DATA_DIR / "daily_topics" / f"{date}.json"
    if not topics_file.exists():
        return {"date": date, "topics": [], "message": "No topics for this date yet"}
    return json.loads(topics_file.read_text())


@app.get("/api/scripts")
async def get_scripts(date: str | None = None):
    """Get all scripts for a given date."""
    if not date:
        from zoneinfo import ZoneInfo
        date = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    scripts_dir = DATA_DIR / "scripts"
    scripts = []
    for f in sorted(scripts_dir.glob(f"video_*_{date}.json")):
        scripts.append(json.loads(f.read_text()))
    return {"date": date, "scripts": scripts, "count": len(scripts)}


@app.get("/api/videos")
async def get_videos():
    """Get all published/scheduled videos with status."""
    from tools.youtube_api import get_all_uploaded_videos
    videos = get_all_uploaded_videos()
    return {"videos": videos, "count": len(videos)}


@app.get("/api/analytics")
async def get_analytics():
    """Get channel and video analytics."""
    from tools.analytics_tools import generate_daily_report
    return generate_daily_report()


@app.get("/api/analytics/top")
async def get_top_videos(limit: int = 10):
    """Get top performing videos."""
    from tools.analytics_tools import get_top_performing_videos
    return {"top_videos": get_top_performing_videos(limit)}


@app.get("/api/logs")
async def get_logs():
    """Get recent automation logs."""
    from agents.orchestrator import get_pipeline_state
    state = get_pipeline_state()
    return {"logs": state.get("log", [])[-100:]}


@app.get("/api/pipeline/history")
async def get_pipeline_history(days: int = 7):
    """Get pipeline run history for the last N days."""
    states_dir = DATA_DIR / "pipeline_states"
    history = []
    if states_dir.exists():
        for f in sorted(states_dir.glob("*.json"), reverse=True)[:days]:
            state = json.loads(f.read_text())
            history.append({
                "date": f.stem,
                "status": state.get("status"),
                "videos_count": len(state.get("videos", [])),
                "progress": state.get("progress", 0),
            })
    return {"history": history}


@app.get("/api/videos/{video_id}/analytics")
async def get_video_analytics(video_id: str):
    """Get analytics for a specific video."""
    from tools.youtube_api import get_video_analytics
    return get_video_analytics(video_id)


@app.get("/api/schedule")
async def get_schedule():
    """Get today's automation schedule with status."""
    from agents.orchestrator import get_pipeline_state
    state = get_pipeline_state()
    from zoneinfo import ZoneInfo
    now = datetime.now(ZoneInfo("Asia/Kolkata"))

    schedule = [
        {"time": "7:00 AM", "phase": "research", "label": "AI News Research"},
        {"time": "7:30 AM", "phase": "scripting", "label": "Script Generation"},
        {"time": "7:45 AM", "phase": "voiceover", "label": "Voiceover Audio"},
        {"time": "8:00 AM", "phase": "visuals", "label": "Visual Generation"},
        {"time": "8:10 AM", "phase": "thumbnails", "label": "Thumbnail Design"},
        {"time": "8:20 AM", "phase": "editing", "label": "Video Rendering"},
        {"time": "9:00 AM", "phase": "publishing", "label": "YouTube Upload"},
    ]

    phases = state.get("phases", {})
    for item in schedule:
        item["status"] = phases.get(item["phase"], "pending")

    return {
        "date": now.strftime("%Y-%m-%d"),
        "current_time": now.strftime("%H:%M"),
        "pipeline_status": state.get("status", "idle"),
        "schedule": schedule,
    }


@app.post("/api/pipeline/approve")
async def approve_pipeline():
    """Manually approve and publish the paused pipeline videos."""
    from agents.orchestrator import approve_and_publish_pipeline
    success = await approve_and_publish_pipeline()
    if not success:
        raise HTTPException(status_code=400, detail="Failed to publish pipeline. Make sure it is in paused status.")
    return {"message": "Pipeline approved and publishing started."}


@app.post("/api/pipeline/reset")
async def reset_pipeline():
    """Clear all generated pipeline data and reset the orchestrator state."""
    import shutil
    from agents.orchestrator import pipeline_state
    
    # Clear local directories in DATA_DIR
    dirs_to_clean = ["audio", "daily_topics", "pipeline_states", "scripts", "thumbnails", "videos", "visuals"]
    for d in dirs_to_clean:
        dir_path = DATA_DIR / d
        if dir_path.exists():
            for item in dir_path.iterdir():
                try:
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()
                except Exception as e:
                    logger.error(f"Error cleaning {item}: {e}")
    
    # Reset mock youtube data if exists
    mock_file = DATA_DIR / "mock_youtube_data.json"
    if mock_file.exists():
        try:
            mock_file.write_text(json.dumps({"videos": [], "channel": {
                "subscribers": 0, "total_views": 0, "video_count": 0
            }}, indent=2))
        except Exception as e:
            logger.error(f"Error resetting mock_youtube_data.json: {e}")
            
    # Reset in-memory pipeline state
    pipeline_state.update({
        "status": "idle",
        "current_phase": None,
        "progress": 0,
        "today_date": None,
        "phases": {
            "research": "pending",
            "scripting": "pending",
            "voiceover": "pending",
            "visuals": "pending",
            "thumbnails": "pending",
            "editing": "pending",
            "publishing": "pending",
        },
        "videos": [],
        "log": [],
    })
    
    # Broadcast to websockets
    if manager.active:
        await manager.broadcast({"type": "state_sync", "data": pipeline_state})
        
    return {"message": "Pipeline data cleared successfully and state reset."}


@app.post("/api/config/auto_publish")
async def set_auto_publish(data: dict):
    """Enable or disable auto-publish to YouTube."""
    auto_publish = data.get("auto_publish", False)
    config_file = Path(__file__).parent.parent.parent / "config" / "channel_config.json"
    if not config_file.exists():
        raise HTTPException(status_code=404, detail="Configuration file not found")
        
    try:
        config = json.loads(config_file.read_text())
        if "youtube" not in config:
            config["youtube"] = {}
        config["youtube"]["auto_publish_to_youtube"] = auto_publish
        config_file.write_text(json.dumps(config, indent=2))
        return {"auto_publish_to_youtube": auto_publish}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving config: {str(e)}")


# ─── Static file serving for thumbnails/videos ───────────────────────────────

def resolve_paths(video_id: str) -> dict:
    """Resolve video, thumbnail, and audio paths for a given video_id."""
    paths = {
        "video": None,
        "audio": None,
        "thumbnail_A": None,
        "thumbnail_B": None,
    }
    
    # Try looking in mock_youtube_data.json first
    mock_file = DATA_DIR / "mock_youtube_data.json"
    local_id = video_id
    
    if mock_file.exists():
        try:
            data = json.loads(mock_file.read_text())
            for video in data.get("videos", []):
                if video.get("video_id") == video_id:
                    video_path = video.get("video_path")
                    if video_path:
                        paths["video"] = Path(video_path)
                        filename = Path(video_path).name
                        if "_final.mp4" in filename:
                            local_id = filename.replace("_final.mp4", "")
                    
                    thumb_path = video.get("thumbnail_path")
                    if thumb_path:
                        paths["thumbnail_A"] = Path(thumb_path)
                        paths["thumbnail_B"] = Path(thumb_path.replace("_thumb_A_", "_thumb_B_"))
                    break
        except Exception as e:
            logger.error(f"Error reading mock_youtube_data.json: {e}")
            
    # Try searching pipeline states
    states_dir = DATA_DIR / "pipeline_states"
    if states_dir.exists():
        for state_file in states_dir.glob("*.json"):
            try:
                state_data = json.loads(state_file.read_text())
                for v in state_data.get("videos", []):
                    if v.get("video_id") == local_id or v.get("youtube_video_id") == video_id:
                        if not paths["video"] and v.get("final_video_path"):
                            paths["video"] = Path(v["final_video_path"])
                        if not paths["thumbnail_A"] and v.get("thumbnail_path"):
                            paths["thumbnail_A"] = Path(v["thumbnail_path"])
                        if not paths["thumbnail_B"] and v.get("thumbnail_variant_b"):
                            paths["thumbnail_B"] = Path(v["thumbnail_variant_b"])
                        if v.get("audio_path"):
                            paths["audio"] = Path(v["audio_path"])
                        break
            except Exception as e:
                logger.error(f"Error reading pipeline state {state_file.name}: {e}")
                
    # Fallback/Direct lookups using local_id
    if not paths["video"]:
        paths["video"] = DATA_DIR / "videos" / f"{local_id}_final.mp4"
    if not paths["audio"]:
        paths["audio"] = DATA_DIR / "audio" / f"{local_id}_voiceover.mp3"
    if not paths["thumbnail_A"]:
        paths["thumbnail_A"] = DATA_DIR / "thumbnails" / local_id / f"{local_id}_thumb_A_text.png"
    if not paths["thumbnail_B"]:
        paths["thumbnail_B"] = DATA_DIR / "thumbnails" / local_id / f"{local_id}_thumb_B_text.png"
        
    return paths


@app.get("/api/media/thumbnail/{video_id}")
async def get_thumbnail(video_id: str, variant: str = "A"):
    """Serve thumbnail image for a video."""
    paths = resolve_paths(video_id)
    path = paths["thumbnail_A"] if variant == "A" else paths["thumbnail_B"]
    if path and path.exists():
        return FileResponse(str(path), media_type="image/png")
    
    # Fallback candidate search
    thumb_dir = DATA_DIR / "thumbnails" / video_id
    candidates = [
        thumb_dir / f"{video_id}_thumb_{variant}_text.png",
        thumb_dir / f"{video_id}_thumb_{variant}.png",
    ]
    for p in candidates:
        if p.exists():
            return FileResponse(str(p), media_type="image/png")
            
    raise HTTPException(status_code=404, detail="Thumbnail not found")


@app.get("/api/media/audio/{video_id}")
async def get_audio(video_id: str):
    """Serve audio preview for a video."""
    paths = resolve_paths(video_id)
    path = paths["audio"]
    if path and path.exists():
        return FileResponse(str(path), media_type="audio/mpeg")
        
    # Fallback to direct path
    audio_path = DATA_DIR / "audio" / f"{video_id}_voiceover.mp3"
    if audio_path.exists():
        return FileResponse(str(audio_path), media_type="audio/mpeg")
        
    raise HTTPException(status_code=404, detail="Audio not found")


@app.get("/api/media/video/{video_id}")
async def get_video(video_id: str):
    """Serve video file for a video."""
    paths = resolve_paths(video_id)
    path = paths["video"]
    if path and path.exists():
        return FileResponse(str(path), media_type="video/mp4")
        
    # Fallback to direct path
    video_path = DATA_DIR / "videos" / f"{video_id}_final.mp4"
    if video_path.exists():
        return FileResponse(str(video_path), media_type="video/mp4")
        
    raise HTTPException(status_code=404, detail="Video file not found")


if __name__ == "__main__":
    import uvicorn
    logging.basicConfig(level=logging.INFO)
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
