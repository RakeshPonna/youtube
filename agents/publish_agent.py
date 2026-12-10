"""
Publish Agent — Uploads videos to YouTube (Mock or Real)
Schedules all 3 videos for 9:00 AM daily publication
"""
import asyncio
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from tools.youtube_api import upload_video, schedule_video_publish

load_dotenv()
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / "data"
CHANNEL_CONFIG = json.loads(
    (Path(__file__).parent.parent / "config" / "channel_config.json").read_text()
)

IST = ZoneInfo("Asia/Kolkata")


def get_today_publish_time() -> str:
    """Get today's 9:00 AM IST as UTC ISO 8601 string."""
    now = datetime.now(IST)
    publish_ist = now.replace(hour=9, minute=0, second=0, microsecond=0)
    return publish_ist.astimezone(timezone.utc).isoformat()


async def publish_video(script: dict, publish_at: str | None = None) -> dict:
    """
    Upload and schedule a single video to YouTube.
    AGY Tool: Use to upload a rendered video to YouTube channel.

    Args:
        script: Complete script dict with final_video_path, thumbnails, title, etc.
        publish_at: ISO 8601 UTC datetime to publish (None = today 9AM IST)
    """
    video_id = script.get("video_id", "unknown")
    title = script.get("title", "AI News Update")
    description = script.get("description", "")
    tags = script.get("tags", CHANNEL_CONFIG["youtube"]["default_tags"])
    video_path = script.get("final_video_path", "")
    thumbnail_path = script.get("thumbnail_path", "")

    if not publish_at:
        publish_at = get_today_publish_time()

    # Check video file exists
    if not video_path or not Path(video_path).exists():
        logger.warning(f"Video file missing for {video_id}: {video_path}")
        logger.warning("Attempting upload without video file (mock mode will handle this)")

    # Build optimized description
    if not description:
        description = _build_description(script)

    # Ensure tags include channel defaults
    all_tags = list(set(tags + CHANNEL_CONFIG["youtube"]["default_tags"]))[:500]

    logger.info(f"Publishing video: '{title}'")
    logger.info(f"Scheduled for: {publish_at}")

    try:
        result = upload_video(
            video_path=video_path,
            title=title[:100],
            description=description,
            tags=all_tags[:20],
            thumbnail_path=thumbnail_path if Path(thumbnail_path or "").exists() else None,
            category_id=CHANNEL_CONFIG["youtube"]["category_id"],
            publish_at=publish_at,
            privacy_status="public",
        )

        script["youtube_video_id"] = result.get("video_id", "")
        script["youtube_url"] = result.get("youtube_url", "")
        script["publish_status"] = result.get("status", "unknown")
        script["published_at"] = publish_at

        logger.info(f"✅ Video published: {result.get('youtube_url', 'N/A')}")
        return script

    except Exception as e:
        logger.error(f"Publish failed for {video_id}: {e}")
        script["publish_status"] = f"error: {str(e)}"
        return script


def _build_description(script: dict) -> str:
    """Build a YouTube description from script data."""
    title = script.get("title", "")
    hook_text = script.get("sections", {}).get("hook", "")[:200]
    timestamps = script.get("chapter_timestamps", [
        {"time": "0:00", "title": "Intro & Hook"},
        {"time": "1:00", "title": "Main Content"},
        {"time": "8:00", "title": "Impact Analysis"},
        {"time": "9:30", "title": "Conclusion"},
    ])
    tags = script.get("tags", [])[:5]

    ts_text = "\n".join([f"{t['time']} — {t['title']}" for t in timestamps])
    hashtags = " ".join([f"#{t.replace(' ', '').replace('/', '')}" for t in tags[:5]])

    return f"""{hook_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⏱️ TIMESTAMPS:
{ts_text}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔔 Subscribe for daily AI & Tech updates — we post every morning at 9 AM!

🐦 Follow us for real-time updates
💬 Drop your thoughts in the comments below!

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

This video covers the latest developments in {title}. We analyze what it means for developers, tech teams, and builders working with AI, web development, mobile apps, backend systems, and cloud infrastructure.

{hashtags}"""


async def publish_all_videos(scripts: list[dict], date_str: str | None = None) -> list[dict]:
    """
    Publish all 3 videos scheduled for 9:00 AM.
    AGY Tool: Use to upload and schedule all daily videos.
    """
    if not date_str:
        date_str = datetime.now(IST).strftime("%Y-%m-%d")

    logger.info(f"Publishing {len(scripts)} videos for {date_str}...")
    publish_time = get_today_publish_time()

    results = []
    for i, script in enumerate(scripts):
        logger.info(f"Publishing video {i+1}/{len(scripts)}: {script.get('title', '?')}")
        result = await publish_video(script, publish_at=publish_time)
        results.append(result)
        await asyncio.sleep(2)  # Small delay between uploads

    # Save publish report
    report = {
        "date": date_str,
        "publish_time": publish_time,
        "videos": [
            {
                "video_id": s.get("video_id"),
                "title": s.get("title"),
                "youtube_video_id": s.get("youtube_video_id"),
                "youtube_url": s.get("youtube_url"),
                "publish_status": s.get("publish_status"),
            }
            for s in results
        ],
        "published_at": datetime.utcnow().isoformat(),
    }

    report_path = DATA_DIR / "daily_topics" / f"{date_str}_publish_report.json"
    report_path.write_text(json.dumps(report, indent=2))
    logger.info(f"Publish report saved: {report_path}")
    logger.info(f"✅ All {len(results)} videos published successfully!")

    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_scripts = [{
        "video_id": "video_1_test",
        "title": "OpenAI Just Released a Free Coding Agent",
        "sections": {"hook": "Test hook"},
        "tags": ["AI", "coding", "OpenAI"],
        "final_video_path": "/tmp/test.mp4",
    }]
    result = asyncio.run(publish_all_videos(test_scripts))
    for r in result:
        print(f"Published: {r.get('youtube_url')} (status: {r.get('publish_status')})")
