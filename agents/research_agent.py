"""
Research Agent — AI news research using OpenRouter LLM
No Gemini/AGY required — only OPENROUTER_API_KEY
"""
import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from tools.web_scraper import gather_all_news
from tools.openrouter_client import json_completion, chat_completion

load_dotenv()
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / "data"
CHANNEL_CONFIG = json.loads(
    (Path(__file__).parent.parent / "config" / "channel_config.json").read_text()
)

RESEARCH_SYSTEM = """You are an expert AI YouTube content strategist for "Zeal_into_myworld" channel.

Channel Focus: General Tech + AI — Web apps, Mobile apps, Backend, Cloud, AI tools, AI coding
Target Audience: Developers, tech entrepreneurs, startup founders

For each topic you select, evaluate:
- YouTube search volume potential (can people search this RIGHT NOW?)
- Viral potential (will this get clicks and shares?)
- Freshness (is this breaking news or recent?)
- Educational value (fills 8-10 min video?)
- Thumbnail potential (visually compelling?)
- Monetization safety (advertiser-friendly?)

Output exactly 3 topics as valid JSON."""


async def run_research_agent(date_str: str | None = None) -> list[dict]:
    """
    Research latest AI/tech news and select top 3 YouTube-viable topics.
    Uses OpenRouter LLM for analysis — no Gemini API needed.
    """
    if date_str is None:
        date_str = datetime.utcnow().strftime("%Y-%m-%d")

    logger.info(f"Starting research for {date_str}...")

    # Step 1: Gather raw news
    logger.info("Gathering news from all sources...")
    news = gather_all_news()

    # Build news summary for LLM
    summaries = []
    for a in news.get("rss_articles", [])[:12]:
        summaries.append(f"[{a['source']}] {a['title']}")
    for p in news.get("reddit_posts", [])[:6]:
        summaries.append(f"[reddit/{p['source']}] {p['title']} ({p.get('score', 0)} upvotes)")
    for v in news.get("youtube_trending", [])[:4]:
        summaries.append(f"[youtube] {v['title']}")
    for ph in news.get("product_hunt", [])[:3]:
        summaries.append(f"[producthunt] {ph['title']} — {ph.get('summary', '')[:60]}")

    news_text = "\n".join(summaries) if summaries else "No news gathered — use general AI knowledge for today's top topics."

    # Step 2: LLM selects top 3 topics
    prompt = f"""Today is {date_str}. Here are the latest AI and tech news headlines:

{news_text}

Select the TOP 3 most YouTube-viral topics for "Zeal_into_myworld" channel.
Focus on: AI coding tools, web development, mobile apps, backend/cloud AI, open-source models.

Return a JSON object with this EXACT structure:
{{
  "selected_topics": [
    {{
      "rank": 1,
      "title": "YouTube title under 60 chars with hook",
      "topic_summary": "2-3 sentence explanation of what this video covers",
      "why_selected": "Specific reason this ranks #1 today (viral, trending, search volume)",
      "search_keywords": ["keyword1", "keyword2", "keyword3"],
      "viral_score": 88,
      "freshness_score": 92,
      "sources": [],
      "estimated_duration_minutes": 10,
      "thumbnail_concept": "Bold visual concept + shocking element for thumbnail"
    }},
    {{
      "rank": 2,
      "title": "Second video title",
      "topic_summary": "Summary for video 2",
      "why_selected": "Reason for rank 2",
      "search_keywords": ["kw1", "kw2"],
      "viral_score": 82,
      "freshness_score": 85,
      "sources": [],
      "estimated_duration_minutes": 10,
      "thumbnail_concept": "Thumbnail concept for video 2"
    }},
    {{
      "rank": 3,
      "title": "Third video title",
      "topic_summary": "Summary for video 3",
      "why_selected": "Reason for rank 3",
      "search_keywords": ["kw1", "kw2"],
      "viral_score": 78,
      "freshness_score": 80,
      "sources": [],
      "estimated_duration_minutes": 9,
      "thumbnail_concept": "Thumbnail concept for video 3"
    }}
  ]
}}"""

    logger.info("Analyzing news with OpenRouter LLM...")
    result = await json_completion(prompt, system=RESEARCH_SYSTEM)
    topics = result.get("selected_topics", [])

    if not topics:
        logger.warning("LLM returned empty topics — using fallback")
        topics = _fallback_topics(date_str)

    # Save results
    _save_topics(topics[:3], date_str)
    logger.info(f"Research complete: {len(topics)} topics selected")
    for t in topics[:3]:
        logger.info(f"  #{t.get('rank')}: {t.get('title')} (viral={t.get('viral_score')})")

    return topics[:3]


def _fallback_topics(date_str: str) -> list[dict]:
    """Generic fallback topics when news scraping + LLM both fail."""
    return [
        {
            "rank": 1,
            "title": "AI Agents Are Replacing Developers in 2025",
            "topic_summary": "The rise of autonomous AI coding agents is changing how software gets built. We break down the top 5 tools every developer must know.",
            "why_selected": "High search volume topic with strong viral potential",
            "search_keywords": ["AI coding agents", "AI developer tools", "replace developers"],
            "viral_score": 85, "freshness_score": 80, "sources": [],
            "estimated_duration_minutes": 10,
            "thumbnail_concept": "Robot hands coding with shocked developer face — red background",
        },
        {
            "rank": 2,
            "title": "5 Free AI Tools That Changed Everything This Week",
            "topic_summary": "A roundup of the most impactful new free AI tools launched this week across coding, design, and productivity.",
            "why_selected": "Weekly roundup format always gets high search volume",
            "search_keywords": ["free AI tools", "best AI tools 2025", "new AI tools"],
            "viral_score": 80, "freshness_score": 90, "sources": [],
            "estimated_duration_minutes": 9,
            "thumbnail_concept": "5 glowing app icons on dark background — 'FREE' in bold yellow",
        },
        {
            "rank": 3,
            "title": "Open Source AI Model Beats GPT-4 for Free",
            "topic_summary": "A new open-source model has emerged that outperforms GPT-4 on coding benchmarks — and you can run it locally for free.",
            "why_selected": "Open source AI is a top trending topic with developer audience appeal",
            "search_keywords": ["open source AI", "free GPT-4 alternative", "local AI model"],
            "viral_score": 78, "freshness_score": 85, "sources": [],
            "estimated_duration_minutes": 10,
            "thumbnail_concept": "Open padlock glowing next to GPT-4 logo with 'BEATS IT FREE' text",
        },
    ]


def _save_topics(topics: list[dict], date_str: str):
    output_dir = DATA_DIR / "daily_topics"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{date_str}.json"
    output_file.write_text(json.dumps({
        "date": date_str,
        "topics": topics,
        "generated_at": datetime.utcnow().isoformat(),
    }, indent=2))
    logger.info(f"Topics saved: {output_file}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    topics = asyncio.run(run_research_agent())
    print(f"\n✅ Top 3 Topics:")
    for t in topics:
        print(f"  #{t['rank']}: {t['title']} (viral: {t.get('viral_score', '?')})")
