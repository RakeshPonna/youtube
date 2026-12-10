"""
Analytics Tools — Mock analytics with realistic data simulation
Tracks channel and video performance, identifies top performers
"""
import json
import logging
import os
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

ANALYTICS_FILE = Path(__file__).parent.parent / "data" / "analytics_history.json"


def _load_analytics() -> dict:
    if ANALYTICS_FILE.exists():
        return json.loads(ANALYTICS_FILE.read_text())
    return {"daily_reports": [], "video_stats": {}, "top_performers": []}


def _save_analytics(data: dict):
    ANALYTICS_FILE.parent.mkdir(parents=True, exist_ok=True)
    ANALYTICS_FILE.write_text(json.dumps(data, indent=2))


def update_video_analytics(video_id: str, analytics: dict) -> dict:
    """
    Store or update analytics for a specific video.
    AGY Tool: Call this after fetching analytics to persist data.
    """
    data = _load_analytics()
    data["video_stats"][video_id] = {
        **analytics,
        "updated_at": datetime.utcnow().isoformat(),
    }
    _save_analytics(data)
    logger.info(f"Analytics updated for video {video_id}")
    return data["video_stats"][video_id]


def get_top_performing_videos(limit: int = 10) -> list[dict]:
    """
    Get top performing videos ranked by view count.
    AGY Tool: Use to identify best content topics for future videos.
    """
    from tools.youtube_api import get_all_uploaded_videos, get_video_analytics

    videos = get_all_uploaded_videos()
    results = []
    for video in videos:
        vid_id = video["video_id"]
        analytics = get_video_analytics(vid_id)
        results.append({
            "video_id": vid_id,
            "title": video["title"],
            "views_7d": analytics.get("views_7d", 0),
            "ctr": analytics.get("ctr", 0),
            "avg_view_duration": analytics.get("avg_view_duration_seconds", 0),
            "subscribers_gained": analytics.get("subscribers_gained", 0),
            "published_at": video.get("uploaded_at", ""),
            "youtube_url": video.get("youtube_url", ""),
        })

    results.sort(key=lambda x: x["views_7d"], reverse=True)
    logger.info(f"Retrieved {len(results[:limit])} top performing videos")
    return results[:limit]


def generate_daily_report() -> dict:
    """
    Generate a comprehensive daily analytics report.
    AGY Tool: Call this to get a summary of today's channel performance.
    """
    from tools.youtube_api import get_channel_analytics, get_all_uploaded_videos

    channel = get_channel_analytics()
    top_videos = get_top_performing_videos(5)

    # Generate trend insights
    insights = _generate_insights(top_videos)

    report = {
        "report_date": datetime.utcnow().strftime("%Y-%m-%d"),
        "channel_overview": channel,
        "top_videos": top_videos,
        "insights": insights,
        "recommendations": _generate_recommendations(top_videos, insights),
        "generated_at": datetime.utcnow().isoformat(),
    }

    data = _load_analytics()
    data["daily_reports"].append(report)
    data["daily_reports"] = data["daily_reports"][-30:]  # Keep last 30 days
    _save_analytics(data)

    return report


def _generate_insights(top_videos: list[dict]) -> list[str]:
    """Generate AI-driven insights from video performance data."""
    insights = []
    if not top_videos:
        return ["Not enough data yet — keep publishing!"]

    avg_ctr = sum(v["ctr"] for v in top_videos) / len(top_videos)
    best_video = top_videos[0] if top_videos else None

    if avg_ctr > 6.0:
        insights.append(f"Excellent CTR of {avg_ctr:.1f}% — thumbnails are performing well!")
    elif avg_ctr < 4.0:
        insights.append(f"CTR of {avg_ctr:.1f}% is below target — A/B test new thumbnails")

    if best_video:
        insights.append(
            f"Best performer: '{best_video['title']}' with {best_video['views_7d']:,} views"
        )

    avg_duration = sum(v["avg_view_duration"] for v in top_videos) / len(top_videos)
    if avg_duration > 360:
        insights.append("Strong viewer retention — content length is optimal")
    elif avg_duration < 180:
        insights.append("Low retention — add more hooks and pattern interrupts every 60 seconds")

    return insights


def _generate_recommendations(top_videos: list[dict], insights: list[str]) -> list[str]:
    """Generate actionable recommendations based on performance data."""
    recs = [
        "Post at 9:00 AM consistently for maximum algorithm reach",
        "Include trending keywords in first 3 words of title",
        "Add chapter markers to increase watch time",
        "Reply to comments within first 24 hours to boost engagement",
    ]
    if top_videos:
        best = top_videos[0]
        recs.append(f"Create follow-up content based on '{best['title']}' — it's your top performer")
    return recs


def get_analytics_history(days: int = 7) -> list[dict]:
    """Get historical daily analytics reports."""
    data = _load_analytics()
    reports = data.get("daily_reports", [])
    cutoff = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
    return [r for r in reports if r.get("report_date", "") >= cutoff]
