"""
YouTube API Tools — Mock + Real implementation
Supports MOCK mode (default) and real YouTube Data API v3
Set YOUTUBE_MODE=REAL in .env to enable real uploads
"""
import json
import logging
import os
import random
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

YOUTUBE_MODE = os.getenv("YOUTUBE_MODE", "MOCK")
MOCK_DATA_FILE = Path(__file__).parent.parent / "data" / "mock_youtube_data.json"


# ─── Mock YouTube API ──────────────────────────────────────────────────────────

def _load_mock_data() -> dict:
    if MOCK_DATA_FILE.exists():
        return json.loads(MOCK_DATA_FILE.read_text())
    return {"videos": [], "channel": {
        "subscribers": 0, "total_views": 0, "video_count": 0
    }}


def _save_mock_data(data: dict):
    MOCK_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    MOCK_DATA_FILE.write_text(json.dumps(data, indent=2))


def upload_video(
    video_path: str,
    title: str,
    description: str,
    tags: list[str],
    thumbnail_path: str | None = None,
    category_id: str = "28",
    publish_at: str | None = None,
    privacy_status: str = "public",
) -> dict:
    """
    Upload a video to YouTube (or mock upload in MOCK mode).
    Returns video metadata including video_id.
    AGY Tool: Use to publish a rendered video to YouTube.

    Args:
        video_path: Path to the MP4 video file
        title: Video title (under 100 chars)
        description: Full video description with timestamps and links
        tags: List of keyword tags
        thumbnail_path: Optional custom thumbnail image path
        category_id: YouTube category (28 = Science & Technology)
        publish_at: ISO 8601 datetime to schedule publish (None = immediate)
        privacy_status: 'public', 'private', or 'unlisted'
    """
    if YOUTUBE_MODE == "MOCK":
        return _mock_upload_video(
            video_path, title, description, tags,
            thumbnail_path, category_id, publish_at, privacy_status
        )
    return _real_upload_video(
        video_path, title, description, tags,
        thumbnail_path, category_id, publish_at, privacy_status
    )


def _mock_upload_video(
    video_path, title, description, tags,
    thumbnail_path, category_id, publish_at, privacy_status
) -> dict:
    """Simulate a YouTube upload with realistic mock response."""
    video_id = f"mock_{int(time.time())}_{random.randint(1000, 9999)}"
    publish_time = publish_at or datetime.now(timezone.utc).isoformat()

    video_record = {
        "video_id": video_id,
        "title": title,
        "description": description,
        "tags": tags,
        "thumbnail_path": thumbnail_path,
        "video_path": video_path,
        "category_id": category_id,
        "publish_at": publish_time,
        "privacy_status": privacy_status,
        "status": "scheduled" if publish_at else "published",
        "youtube_url": f"https://youtube.com/watch?v={video_id}",
        "uploaded_at": datetime.utcnow().isoformat(),
        "analytics": {
            "views_24h": 0, "views_7d": 0, "views_28d": 0,
            "watch_time_minutes": 0, "avg_view_duration": 0,
            "ctr": 0.0, "impressions": 0, "likes": 0,
            "comments": 0, "shares": 0, "subscribers_gained": 0,
        }
    }

    data = _load_mock_data()
    data["videos"].append(video_record)
    data["channel"]["video_count"] = len(data["videos"])
    _save_mock_data(data)

    logger.info(f"[MOCK] Video uploaded successfully: {video_id} — '{title}'")
    logger.info(f"[MOCK] YouTube URL: {video_record['youtube_url']}")
    return video_record


def _real_upload_video(
    video_path, title, description, tags,
    thumbnail_path, category_id, publish_at, privacy_status
) -> dict:
    """Real YouTube Data API v3 upload."""
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from google.oauth2.credentials import Credentials

    creds = Credentials(
        token=None,
        refresh_token=os.getenv("YOUTUBE_REFRESH_TOKEN"),
        client_id=os.getenv("YOUTUBE_CLIENT_ID"),
        client_secret=os.getenv("YOUTUBE_CLIENT_SECRET"),
        token_uri="https://oauth2.googleapis.com/token",
    )
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags[:500],
            "categoryId": category_id,
            "defaultLanguage": "en",
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        }
    }
    if publish_at:
        body["status"]["publishAt"] = publish_at
        body["status"]["privacyStatus"] = "private"  # Required for scheduling

    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(
        part="snippet,status", body=body, media_body=media
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            logger.info(f"Upload progress: {int(status.progress() * 100)}%")

    video_id = response.get("id")
    if thumbnail_path:
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(thumbnail_path)
        ).execute()

    return {
        "video_id": video_id,
        "youtube_url": f"https://youtube.com/watch?v={video_id}",
        "title": title,
        "status": "scheduled" if publish_at else "published",
        "uploaded_at": datetime.utcnow().isoformat(),
    }


def get_video_analytics(video_id: str) -> dict:
    """
    Get analytics for a specific video.
    AGY Tool: Use to retrieve performance metrics for a video.
    """
    if YOUTUBE_MODE == "MOCK":
        return _mock_get_analytics(video_id)
    return _real_get_analytics(video_id)


def _mock_get_analytics(video_id: str) -> dict:
    """Generate realistic mock analytics that evolve over time."""
    data = _load_mock_data()
    for video in data["videos"]:
        if video["video_id"] == video_id:
            # Simulate analytics growth
            days_old = max(0, (
                datetime.utcnow() - datetime.fromisoformat(video["uploaded_at"])
            ).days)
            base_views = random.randint(100, 800) * (days_old + 1)
            analytics = {
                "video_id": video_id,
                "title": video["title"],
                "views_24h": random.randint(200, 1500),
                "views_7d": base_views,
                "views_28d": base_views * random.randint(2, 4),
                "watch_time_minutes": base_views * random.uniform(4, 8),
                "avg_view_duration_seconds": random.randint(240, 480),
                "ctr": round(random.uniform(3.5, 9.2), 2),
                "impressions": base_views * random.randint(8, 20),
                "likes": int(base_views * random.uniform(0.03, 0.08)),
                "comments": int(base_views * random.uniform(0.005, 0.02)),
                "shares": int(base_views * random.uniform(0.01, 0.03)),
                "subscribers_gained": int(base_views * random.uniform(0.001, 0.005)),
                "top_traffic_sources": [
                    {"type": "YouTube Search", "percentage": random.randint(35, 55)},
                    {"type": "Browse Features", "percentage": random.randint(20, 35)},
                    {"type": "External", "percentage": random.randint(5, 15)},
                ],
            }
            # Update stored analytics
            video["analytics"] = analytics
            _save_mock_data(data)
            return analytics
    return {"error": f"Video not found: {video_id}"}


def _real_get_analytics(video_id: str) -> dict:
    """Real YouTube Analytics API call."""
    # Real implementation goes here when credentials are set
    return {"error": "Real YouTube API not configured yet"}


def get_channel_analytics() -> dict:
    """
    Get overall channel analytics.
    AGY Tool: Use to retrieve channel-level performance metrics.
    """
    if YOUTUBE_MODE == "MOCK":
        data = _load_mock_data()
        videos = data.get("videos", [])
        total_views = sum(v.get("analytics", {}).get("views_7d", 0) for v in videos)
        return {
            "channel_name": os.getenv("CHANNEL_NAME", "Zeal_into_myworld"),
            "subscriber_count": random.randint(500, 5000),
            "total_views": total_views,
            "video_count": len(videos),
            "recent_videos": [
                {
                    "video_id": v["video_id"],
                    "title": v["title"],
                    "views_7d": v.get("analytics", {}).get("views_7d", 0),
                    "ctr": v.get("analytics", {}).get("ctr", 0),
                    "published_at": v.get("uploaded_at"),
                }
                for v in sorted(videos, key=lambda x: x.get("uploaded_at", ""), reverse=True)[:10]
            ],
        }
    return {}


def get_all_uploaded_videos() -> list[dict]:
    """Get all uploaded video records."""
    data = _load_mock_data()
    return data.get("videos", [])


def schedule_video_publish(video_id: str, publish_at: str) -> dict:
    """
    Schedule a video for publishing at a specific time.
    AGY Tool: Use to schedule videos for 9:00 AM publishing.
    """
    logger.info(f"[{'MOCK' if YOUTUBE_MODE == 'MOCK' else 'REAL'}] Scheduling video {video_id} for {publish_at}")
    if YOUTUBE_MODE == "MOCK":
        data = _load_mock_data()
        for video in data["videos"]:
            if video["video_id"] == video_id:
                video["publish_at"] = publish_at
                video["status"] = "scheduled"
                _save_mock_data(data)
                return {"success": True, "video_id": video_id, "publish_at": publish_at}
    return {"success": False, "error": "Video not found"}
