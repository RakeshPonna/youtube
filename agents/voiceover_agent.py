"""
Voiceover Agent — Converts scripts to audio using gTTS
Generates MP3 audio files for each video
"""
import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from tools.gtts_tools import generate_video_voiceover, get_audio_duration

load_dotenv()
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / "data"


async def generate_all_voiceovers(scripts: list[dict]) -> list[dict]:
    """
    Generate voiceover audio for all scripts.
    Returns scripts with audio_path added.
    AGY Tool: Use to generate audio for all 3 daily videos.
    """
    logger.info(f"Starting voiceover generation for {len(scripts)} scripts...")
    results = []

    for script in scripts:
        video_id = script.get("video_id", "unknown")
        title = script.get("title", "")
        sections = script.get("sections", {})

        logger.info(f"Generating voiceover for: {title}")
        output_dir = str(DATA_DIR / "audio")

        try:
            audio_files = generate_video_voiceover(
                script_sections=sections,
                output_dir=output_dir,
                video_id=video_id,
            )

            audio_path = audio_files.get("full", "")
            duration = get_audio_duration(audio_path) if audio_path else 0

            script["audio_path"] = audio_path
            script["audio_duration_seconds"] = duration
            logger.info(
                f"✅ Voiceover complete: {video_id} — "
                f"{duration:.1f}s ({duration/60:.1f} min)"
            )

        except Exception as e:
            logger.error(f"Voiceover failed for {video_id}: {e}")
            script["audio_path"] = ""
            script["audio_duration_seconds"] = 0

        results.append(script)
        await asyncio.sleep(1)

    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # Test with sample script
    test_scripts = [{
        "video_id": "video_1_test",
        "title": "OpenAI Just Released a Free Coding Agent",
        "sections": {
            "hook": "Everything you know about coding is about to change. OpenAI just dropped something massive.",
            "intro": "Welcome back to Zeal_into_myworld. I'm your host, and today we're covering the biggest AI coding news of the year. Subscribe if you haven't already.",
            "main_content": "OpenAI just released a free autonomous coding agent. This isn't just another code completion tool. This thing can write entire features from scratch. It reads your codebase, understands the context, writes the code, runs the tests, and fixes the bugs — all without you touching a single line. And the most shocking part? It's completely free for all developers.",
            "impact_analysis": "This changes everything for solo developers. You can now ship products at the speed of a full team. For companies, this means massive productivity gains. Some developers are already saying it replaces 80% of their daily coding tasks.",
            "outro": "So that's the deal with OpenAI's new coding agent. Game changing or overhyped? Let me know in the comments below. If this video helped you, hit that like button and subscribe for daily tech and AI updates. See you tomorrow!",
        }
    }]
    result = asyncio.run(generate_all_voiceovers(test_scripts))
    for r in result:
        print(f"Audio: {r.get('audio_path')} ({r.get('audio_duration_seconds', 0):.1f}s)")
