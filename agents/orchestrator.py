"""
Master Orchestrator Agent — Google Antigravity SDK 2.0
Schedules and coordinates the full daily YouTube automation pipeline.
Runs at 7:00 AM daily, completing all phases by 9:00 AM.
"""
import asyncio
import json
import logging
import os
import sys
from datetime import datetime, time
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent.parent))

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv

from agents.research_agent import run_research_agent
from agents.script_agent import generate_all_scripts
from agents.voiceover_agent import generate_all_voiceovers
from agents.visual_agent import generate_all_visuals
from agents.thumbnail_agent import generate_all_thumbnails
from agents.editor_agent import edit_all_videos
from agents.publish_agent import publish_all_videos

load_dotenv()
logger = logging.getLogger(__name__)

IST = ZoneInfo("Asia/Kolkata")
DATA_DIR = Path(__file__).parent.parent / "data"

# Global pipeline state for broadcasting to dashboard WebSocket
pipeline_state: dict[str, Any] = {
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
}

# WebSocket broadcaster (injected by dashboard server)
_ws_broadcast_fn = None

PIPELINE_PHASES = [
    ("research",    "7:00 AM — AI News Research",    "run_research"),
    ("scripting",   "7:30 AM — Script Generation",    "run_scripts"),
    ("voiceover",   "7:45 AM — Voiceover Audio",      "run_voiceover"),
    ("visuals",     "8:00 AM — Visual Generation",    "run_visuals"),
    ("thumbnails",  "8:10 AM — Thumbnail Design",     "run_thumbnails"),
    ("editing",     "8:20 AM — Video Rendering",      "run_editing"),
    ("publishing",  "9:00 AM — YouTube Upload",       "run_publish"),
]


def _log(message: str, level: str = "INFO"):
    """Log to both Python logger and pipeline state for dashboard."""
    timestamp = datetime.now(IST).strftime("%H:%M:%S")
    log_entry = {"timestamp": timestamp, "level": level, "message": message}
    pipeline_state["log"].append(log_entry)
    # Keep only last 500 log entries
    if len(pipeline_state["log"]) > 500:
        pipeline_state["log"] = pipeline_state["log"][-500:]

    if level == "ERROR":
        logger.error(message)
    elif level == "WARNING":
        logger.warning(message)
    else:
        logger.info(message)

    # Broadcast to WebSocket if available
    if _ws_broadcast_fn:
        asyncio.create_task(_ws_broadcast_fn({"type": "log", "data": log_entry}))


def _update_phase(phase: str, status: str):
    """Update phase status and broadcast to dashboard."""
    pipeline_state["phases"][phase] = status
    pipeline_state["current_phase"] = phase if status == "running" else pipeline_state["current_phase"]

    # Calculate overall progress
    phase_order = list(pipeline_state["phases"].keys())
    completed = sum(1 for p in pipeline_state["phases"].values() if p == "completed")
    pipeline_state["progress"] = int((completed / len(phase_order)) * 100)

    if _ws_broadcast_fn:
        asyncio.create_task(_ws_broadcast_fn({
            "type": "phase_update",
            "data": {"phase": phase, "status": status, "progress": pipeline_state["progress"]}
        }))


async def run_full_pipeline(date_str: str | None = None):
    """
    Run the complete daily YouTube automation pipeline.
    Phases: Research → Script → Voiceover → Visuals → Thumbnails → Edit → Publish
    """
    if date_str is None:
        date_str = datetime.now(IST).strftime("%Y-%m-%d")

    _log(f"🚀 Starting daily pipeline for {date_str}")
    pipeline_state.update({
        "status": "running",
        "today_date": date_str,
        "progress": 0,
        "videos": [],
        "phases": {k: "pending" for k in pipeline_state["phases"]},
    })

    try:
        # ── Phase 1: Research ──────────────────────────────────────────────
        _update_phase("research", "running")
        _log("🔍 Phase 1: Researching AI/Tech news...")
        topics = await run_research_agent(date_str)
        _log(f"✅ Research complete — {len(topics)} topics selected")
        for t in topics:
            _log(f"   #{t.get('rank', '?')}: {t.get('title', 'Unknown')}")
        _update_phase("research", "completed")

        if not topics:
            _log("❌ No topics found — aborting pipeline", "ERROR")
            pipeline_state["status"] = "failed"
            return

        # ── Phase 2: Script Generation ─────────────────────────────────────
        _update_phase("scripting", "running")
        _log("📝 Phase 2: Generating video scripts...")
        scripts = await generate_all_scripts(topics, date_str)
        _log(f"✅ Scripts generated: {len(scripts)} videos")
        _update_phase("scripting", "completed")

        # ── Phase 3: Voiceover ─────────────────────────────────────────────
        _update_phase("voiceover", "running")
        _log("🎙️ Phase 3: Generating voiceover audio (gTTS)...")
        scripts = await generate_all_voiceovers(scripts)
        _log(f"✅ Voiceovers generated")
        _update_phase("voiceover", "completed")

        # ── Phase 4: Visuals ───────────────────────────────────────────────
        _update_phase("visuals", "running")
        _log("🎨 Phase 4: Generating video visuals...")
        scripts = await generate_all_visuals(scripts)
        _log(f"✅ Visuals generated")
        _update_phase("visuals", "completed")

        # ── Phase 5: Thumbnails ────────────────────────────────────────────
        _update_phase("thumbnails", "running")
        _log("🖼️ Phase 5: Designing thumbnails (A/B variants)...")
        scripts = await generate_all_thumbnails(scripts)
        _log(f"✅ Thumbnails generated")
        _update_phase("thumbnails", "completed")

        # ── Phase 6: Video Editing ─────────────────────────────────────────
        _update_phase("editing", "running")
        _log("🎬 Phase 6: Rendering final videos...")
        scripts = await edit_all_videos(scripts)
        _log(f"✅ Videos rendered")
        _update_phase("editing", "completed")

        # Check if auto-publish is enabled
        channel_config_path = Path(__file__).parent.parent / "config" / "channel_config.json"
        channel_config = json.loads(channel_config_path.read_text())
        auto_publish = channel_config.get("youtube", {}).get("auto_publish_to_youtube", False)

        if not auto_publish:
            _update_phase("publishing", "paused")
            _log("⏸️  Auto-publish is disabled. Pipeline paused. Waiting for manual approval and publish.")
            pipeline_state["status"] = "paused"
            pipeline_state["videos"] = [
                {
                    "video_id": s.get("video_id"),
                    "title": s.get("title"),
                    "youtube_url": s.get("youtube_url"),
                    "youtube_video_id": s.get("youtube_video_id"),
                    "thumbnail_path": s.get("thumbnail_path"),
                    "thumbnail_variant_b": s.get("thumbnail_variant_b"),
                    "audio_path": s.get("audio_path"),
                    "final_video_path": s.get("final_video_path"),
                    "publish_status": s.get("publish_status", "pending_approval"),
                    "duration_seconds": s.get("audio_duration_seconds", 0),
                    "tags": s.get("tags", []),
                    "sections": s.get("sections", {}),
                    "chapter_timestamps": s.get("chapter_timestamps", []),
                }
                for s in scripts
            ]
            _save_pipeline_state(date_str)
            if _ws_broadcast_fn:
                asyncio.create_task(_ws_broadcast_fn({
                    "type": "state_sync",
                    "data": pipeline_state
                }))
            return

        # ── Phase 7: Publish ───────────────────────────────────────────────
        _update_phase("publishing", "running")
        _log("📤 Phase 7: Uploading to YouTube...")
        scripts = await publish_all_videos(scripts, date_str)

        for s in scripts:
            _log(f"   ✅ Published: {s.get('title')} → {s.get('youtube_url', 'N/A')}")

        _update_phase("publishing", "completed")

        # ── Save complete pipeline run ─────────────────────────────────────
        pipeline_state["status"] = "completed"
        pipeline_state["videos"] = [
            {
                "video_id": s.get("video_id"),
                "title": s.get("title"),
                "youtube_url": s.get("youtube_url"),
                "youtube_video_id": s.get("youtube_video_id"),
                "thumbnail_path": s.get("thumbnail_path"),
                "thumbnail_variant_b": s.get("thumbnail_variant_b"),
                "audio_path": s.get("audio_path"),
                "final_video_path": s.get("final_video_path"),
                "publish_status": s.get("publish_status"),
                "duration_seconds": s.get("audio_duration_seconds", 0),
                "tags": s.get("tags", []),
                "sections": s.get("sections", {}),
                "chapter_timestamps": s.get("chapter_timestamps", []),
            }
            for s in scripts
        ]
        pipeline_state["progress"] = 100

        _save_pipeline_state(date_str)
        _log(f"🎉 Pipeline complete! {len(scripts)} videos published for {date_str}")

        if _ws_broadcast_fn:
            asyncio.create_task(_ws_broadcast_fn({
                "type": "pipeline_complete",
                "data": {"date": date_str, "video_count": len(scripts)}
            }))

    except Exception as e:
        _log(f"❌ Pipeline failed: {str(e)}", "ERROR")
        logger.exception("Pipeline exception:")
        pipeline_state["status"] = "failed"
        _save_pipeline_state(date_str)

        if _ws_broadcast_fn:
            asyncio.create_task(_ws_broadcast_fn({
                "type": "pipeline_error",
                "data": {"error": str(e)}
            }))


def _save_pipeline_state(date_str: str):
    """Persist pipeline state to disk for dashboard history."""
    state_dir = DATA_DIR / "pipeline_states"
    state_dir.mkdir(parents=True, exist_ok=True)
    state_file = state_dir / f"{date_str}.json"
    state_file.write_text(json.dumps(pipeline_state, indent=2, default=str))


def _load_pipeline_state(date_str: str | None = None) -> dict:
    """Load persisted pipeline state for a given date."""
    if not date_str:
        date_str = datetime.now(IST).strftime("%Y-%m-%d")
    state_file = DATA_DIR / "pipeline_states" / f"{date_str}.json"
    if state_file.exists():
        return json.loads(state_file.read_text())
    return pipeline_state.copy()


# ─── APScheduler Daily Trigger ────────────────────────────────────────────────
# No Google Antigravity SDK dependency - only APScheduler daily cron trigger.

async def start_orchestrator(manual_trigger: bool = False, ws_broadcast=None):
    """
    Start the orchestrator scheduler with scheduled daily trigger.
    
    Args:
        manual_trigger: If True, run pipeline immediately (for testing)
        ws_broadcast: Async function to broadcast updates to WebSocket clients
    """
    global _ws_broadcast_fn
    _ws_broadcast_fn = ws_broadcast

    # Load today's state if available
    today_str = datetime.now(IST).strftime("%Y-%m-%d")
    saved_state = _load_pipeline_state(today_str)
    if saved_state.get("status") not in ["idle", None]:
        if saved_state.get("status") == "running":
            # Previous process exited while running; don't leave state stuck
            saved_state["status"] = "failed"
        pipeline_state.update(saved_state)
        _log(f"Restored pipeline state from {today_str}: {pipeline_state['status']}")

    if manual_trigger:
        logger.info("Manual trigger — running pipeline immediately")
        await run_full_pipeline()
        return

    # Initialize AsyncIOScheduler
    scheduler = AsyncIOScheduler()
    
    # Trigger run_full_pipeline everyday at 7:00 AM IST
    trigger = CronTrigger(hour=7, minute=0, timezone=IST)
    scheduler.add_job(run_full_pipeline, trigger=trigger, id="daily_pipeline")
    scheduler.start()

    logger.info("🤖 Orchestrator scheduler started — waiting for 7:00 AM IST daily trigger")
    logger.info(f"Current time: {datetime.now(IST).strftime('%Y-%m-%d %H:%M:%S')} IST")
    _log("Orchestrator active and monitoring schedule via APScheduler")

    # Keep running
    while True:
        await asyncio.sleep(3600)


def get_pipeline_state() -> dict:
    """Get current pipeline state for dashboard API."""
    return pipeline_state


async def approve_and_publish_pipeline(date_str: str | None = None) -> bool:
    """Manually approve and publish the generated videos for a given date."""
    global _ws_broadcast_fn
    if date_str is None:
        date_str = pipeline_state.get("today_date") or datetime.now(IST).strftime("%Y-%m-%d")

    # Load today's pipeline state
    state = _load_pipeline_state(date_str)
    
    # We must have completed editing, and the publishing phase should be paused/pending
    if state.get("status") not in ["paused"] and state.get("phases", {}).get("editing") != "completed":
        logger.warning(f"Pipeline status is {state.get('status')}. Cannot publish.")
        return False

    # Update state to running/publishing
    pipeline_state.update(state)
    _update_phase("publishing", "running")
    pipeline_state["status"] = "running"
    _log("📤 Manual Approval Received: Uploading videos to YouTube...")
    _save_pipeline_state(date_str)

    # Reconstruct scripts from videos
    scripts = []
    for v in pipeline_state["videos"]:
        scripts.append({
            "video_id": v["video_id"],
            "title": v["title"],
            "youtube_url": v["youtube_url"],
            "youtube_video_id": v["youtube_video_id"],
            "thumbnail_path": v["thumbnail_path"],
            "thumbnail_variant_b": v["thumbnail_variant_b"],
            "audio_path": v["audio_path"],
            "final_video_path": v["final_video_path"],
            "tags": v["tags"],
            "sections": v["sections"],
            "chapter_timestamps": v["chapter_timestamps"],
        })

    try:
        # Run Phase 7 Publish
        published_scripts = await publish_all_videos(scripts, date_str)

        for s in published_scripts:
            _log(f"   ✅ Published: {s.get('title')} → {s.get('youtube_url', 'N/A')}")

        _update_phase("publishing", "completed")
        pipeline_state["status"] = "completed"
        pipeline_state["videos"] = [
            {
                "video_id": s.get("video_id"),
                "title": s.get("title"),
                "youtube_url": s.get("youtube_url"),
                "youtube_video_id": s.get("youtube_video_id"),
                "thumbnail_path": s.get("thumbnail_path"),
                "thumbnail_variant_b": s.get("thumbnail_variant_b"),
                "audio_path": s.get("audio_path"),
                "final_video_path": s.get("final_video_path"),
                "publish_status": s.get("publish_status"),
                "duration_seconds": s.get("duration_seconds", 0),
                "tags": s.get("tags", []),
                "sections": s.get("sections", {}),
                "chapter_timestamps": s.get("chapter_timestamps", []),
            }
            for s in published_scripts
        ]
        pipeline_state["progress"] = 100
        _save_pipeline_state(date_str)
        _log(f"🎉 Pipeline complete! {len(published_scripts)} videos published for {date_str}")

        if _ws_broadcast_fn:
            asyncio.create_task(_ws_broadcast_fn({
                "type": "state_sync",
                "data": pipeline_state
            }))
        return True

    except Exception as e:
        _log(f"❌ Publishing failed: {str(e)}", "ERROR")
        pipeline_state["status"] = "failed"
        _save_pipeline_state(date_str)
        if _ws_broadcast_fn:
            asyncio.create_task(_ws_broadcast_fn({
                "type": "state_sync",
                "data": pipeline_state
            }))
        return False


if __name__ == "__main__":
    import argparse
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    parser = argparse.ArgumentParser(description="YouTube Automation Orchestrator")
    parser.add_argument("--run-now", action="store_true", help="Run pipeline immediately")
    args = parser.parse_args()

    asyncio.run(start_orchestrator(manual_trigger=args.run_now))
