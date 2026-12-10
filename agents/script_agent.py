"""
Script Agent — Generates full YouTube video scripts from selected topics
Uses OpenRouter free LLM for high-quality, retention-optimized scripts
"""
import asyncio
import json
import logging
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from tools.openrouter_client import chat_completion, json_completion

load_dotenv()
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / "data"
CHANNEL_CONFIG = json.loads(
    (Path(__file__).parent.parent / "config" / "channel_config.json").read_text()
)

SCRIPT_SYSTEM_PROMPT = """You are a professional YouTube scriptwriter for "Zeal_into_myworld" — a tech + AI news channel.

Your scripts are conversational, fast-paced, and retention-optimized for the YouTube algorithm.

WRITING RULES:
- Use short sentences (max 15 words each)
- Start with a pattern-interrupt hook — bold claim or shocking statistic
- Use "you" framing throughout (viewer-focused)
- Add a natural pause signal [PAUSE] at key moments
- Avoid jargon unless immediately explained
- Create curiosity gaps — don't reveal everything at once
- Write like you're talking to a friend, not presenting a report
- End every section with forward momentum ("But here's what nobody is talking about...")

TARGET LENGTH: ~1500-1800 words (fills 8-10 minute video at normal TTS pace)

CHANNEL IDENTITY: We cover AI tools, coding, web/mobile development, backend, cloud tech"""


def save_script_tool(video_id: str, script_data: dict, date_str: str) -> str:
    """
    Save a generated video script to disk.
    Args:
        video_id: Unique identifier for this video (e.g., 'video_1_2024-01-15')
        script_data: Full script dict with all sections
        date_str: Date string YYYY-MM-DD
    Returns: Path to saved script file
    """
    scripts_dir = DATA_DIR / "scripts"
    scripts_dir.mkdir(parents=True, exist_ok=True)
    output_file = scripts_dir / f"{video_id}.json"
    output_file.write_text(json.dumps(script_data, indent=2))
    logger.info(f"Script saved: {output_file}")
    return str(output_file)


async def generate_script_for_topic(topic: dict, video_id: str, date_str: str) -> dict:
    """
    Generate a complete YouTube script for a single topic.
    Returns structured script with all sections.
    """
    title = topic.get("title", "AI News Update")
    summary = topic.get("topic_summary", "")
    keywords = topic.get("search_keywords", [])

    prompt = f"""Write a complete YouTube video script for "Zeal_into_myworld" channel.

VIDEO TOPIC: {title}
TOPIC SUMMARY: {summary}
TARGET KEYWORDS: {', '.join(keywords)}
DATE: {date_str}

Write the script in this EXACT JSON structure:
{{
  "video_id": "{video_id}",
  "title": "{title}",
  "date": "{date_str}",
  "total_word_count": 0,
  "sections": {{
    "hook": "0:00-0:30 — Pattern interrupt opening. Bold claim. Don't reveal the answer yet. Make them NEED to keep watching.",
    "intro": "0:30-1:00 — Brief welcome to Zeal_into_myworld. Quick context. Subscribe prompt. Preview what they'll learn.",
    "main_content": "1:00-8:00 — Deep dive: what happened, why it matters, real-world implications, who is affected, demonstrations, comparisons. Include [PAUSE] markers at natural breaks.",
    "impact_analysis": "8:00-9:30 — What changes for developers/users, opportunities created, risks to watch, community reactions.",
    "outro": "9:30-10:00 — Quick recap of 3 key points. Like/Subscribe/Comment CTA. Tease next video. Ask a comment question."
  }},
  "chapter_timestamps": [
    {{"time": "0:00", "title": "Hook"}},
    {{"time": "0:30", "title": "Intro"}},
    {{"time": "1:00", "title": "Main Content"}},
    {{"time": "8:00", "title": "Impact Analysis"}},
    {{"time": "9:30", "title": "Outro"}}
  ],
  "description": "Full YouTube description with hook text, timestamps, relevant links, and 3-5 hashtags",
  "tags": ["tag1", "tag2", "tag3"],
  "thumbnail_text": "Bold 6-word thumbnail headline"
}}

Write the actual script content for each section. Make it compelling, conversational, and 1500-1800 words total."""

    try:
        data = await json_completion(prompt, system=SCRIPT_SYSTEM_PROMPT)

        # Validate and fill missing fields
        if "sections" not in data:
            data["sections"] = {}

        # Ensure all sections have content
        required_sections = ["hook", "intro", "main_content", "impact_analysis", "outro"]
        for section in required_sections:
            if section not in data["sections"] or not data["sections"][section]:
                data["sections"][section] = await _generate_section(title, section, summary)

        # Add metadata
        data["video_id"] = video_id
        data["title"] = data.get("title", title)
        data["date"] = date_str
        data["topic"] = topic

        # Calculate word count
        full_text = " ".join(data["sections"].values())
        data["total_word_count"] = len(full_text.split())

        # Generate tags if missing
        if not data.get("tags"):
            data["tags"] = _generate_tags(title, keywords)

        # Generate description if missing
        if not data.get("description"):
            data["description"] = _generate_description(data)

        logger.info(f"Script generated for '{title}' ({data['total_word_count']} words)")
        return data

    except Exception as e:
        logger.error(f"Script generation failed: {e}")
        return _create_fallback_script(video_id, topic, date_str)


async def _generate_section(title: str, section: str, summary: str) -> str:
    """Generate a single script section as fallback."""
    section_prompts = {
        "hook": f"Write a 30-second YouTube hook for a video about: {title}. Start with a bold, surprising statement.",
        "intro": f"Write a 30-second channel intro for Zeal_into_myworld covering: {title}.",
        "main_content": f"Write 6 minutes of detailed YouTube content about: {title}. Context: {summary}",
        "impact_analysis": f"Write 90 seconds analyzing the real-world impact of: {title}",
        "outro": f"Write a 30-second YouTube outro summarizing: {title}. Include CTA to like/subscribe/comment.",
    }
    prompt = section_prompts.get(section, f"Write content for section '{section}' about {title}")
    return await chat_completion(prompt, system=SCRIPT_SYSTEM_PROMPT, max_tokens=2048)


def _generate_tags(title: str, keywords: list[str]) -> list[str]:
    """Generate YouTube tags from title and keywords."""
    base_tags = ["AI", "artificial intelligence", "tech news", "AI tools", "machine learning",
                 "coding", "developer tools", "AI 2025", "technology", "open source AI"]
    custom_tags = list(set(keywords + base_tags))[:20]
    return custom_tags


def _generate_description(script: dict) -> str:
    """Generate YouTube description from script data."""
    title = script.get("title", "")
    hook = script.get("sections", {}).get("hook", "")[:200]
    timestamps = script.get("chapter_timestamps", [])
    tags = script.get("tags", [])[:5]

    ts_text = "\n".join([f"{t['time']} — {t['title']}" for t in timestamps])
    hashtags = " ".join([f"#{t.replace(' ', '')}" for t in tags[:5]])

    return f"""{hook}

👉 TIMESTAMPS:
{ts_text}

🔧 TOOLS & LINKS MENTIONED:
• Links will be added here after research

📩 SUBSCRIBE for daily AI & tech updates: https://youtube.com/@Zeal_into_myworld

🐦 Twitter/X: @Zeal_into_myworld
💬 Discord: Coming soon!

{hashtags}"""


def _create_fallback_script(video_id: str, topic: dict, date_str: str) -> dict:
    """Create a basic script template when generation fails."""
    title = topic.get("title", "AI Update")
    return {
        "video_id": video_id,
        "title": title,
        "date": date_str,
        "total_word_count": 0,
        "sections": {
            "hook": f"What just happened in AI is going to change everything for developers. Stay tuned.",
            "intro": f"Welcome to Zeal_into_myworld. Today we're covering {title}. Don't forget to subscribe.",
            "main_content": f"Here's what you need to know about {title}. {topic.get('topic_summary', '')}",
            "impact_analysis": "This development will significantly impact developers and tech teams worldwide.",
            "outro": "That's all for today! Like this video if you found it helpful, subscribe for daily updates, and drop a comment below.",
        },
        "chapter_timestamps": [],
        "tags": _generate_tags(title, topic.get("search_keywords", [])),
        "description": f"{title}\n\nSubscribe for daily AI & tech news.",
        "topic": topic,
    }


async def generate_all_scripts(topics: list[dict], date_str: str) -> list[dict]:
    """
    Generate scripts for all 3 selected topics.
    Returns list of complete script dicts.
    """
    logger.info(f"Generating scripts for {len(topics)} topics...")
    scripts = []
    for i, topic in enumerate(topics):
        video_id = f"video_{i+1}_{date_str}"
        logger.info(f"Generating script {i+1}/3: {topic.get('title', '?')}")
        script = await generate_script_for_topic(topic, video_id, date_str)
        save_script_tool(video_id, script, date_str)
        scripts.append(script)
        # Small delay between API calls
        await asyncio.sleep(2)

    logger.info(f"All {len(scripts)} scripts generated successfully")
    return scripts


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # Test with a sample topic
    test_topics = [{
        "rank": 1,
        "title": "OpenAI Just Released a Free Coding Agent",
        "topic_summary": "OpenAI released a new autonomous coding agent that writes, tests, and deploys code without human intervention. Developers are calling it a game-changer.",
        "search_keywords": ["AI coding agent", "OpenAI codex", "AI developer tools"],
        "viral_score": 92,
        "freshness_score": 95,
    }]
    date_str = datetime.utcnow().strftime("%Y-%m-%d")
    scripts = asyncio.run(generate_all_scripts(test_topics, date_str))
    print(f"\n✅ Scripts generated: {len(scripts)}")
    for s in scripts:
        print(f"  - {s['title']} ({s['total_word_count']} words)")
