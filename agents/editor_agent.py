"""
Editor Agent — Assembles final videos using FFmpeg tools
Syncs voiceover, visuals, music, subtitles, intro/outro
"""
import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from tools.ffmpeg_tools import render_final_video, check_ffmpeg

load_dotenv()
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / "data"


async def edit_video(script: dict) -> dict:
    """
    Edit and render a complete video from script + audio + visuals.
    Returns script with final_video_path added.
    AGY Tool: Use to assemble the final rendered video.
    """
    video_id = script.get("video_id", "unknown")
    title = script.get("title", "")
    audio_path = script.get("audio_path", "")
    image_paths = script.get("image_paths", [])
    sections = script.get("sections", {})

    output_dir = str(DATA_DIR / "videos")
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    logger.info(f"Editing video: {title}")
    logger.info(f"  Images: {len(image_paths)}, Audio: {bool(audio_path)}")

    # Check FFmpeg availability
    ffmpeg_available = check_ffmpeg()
    if not ffmpeg_available:
        logger.warning("FFmpeg not installed — creating placeholder video")
        placeholder = str(DATA_DIR / "videos" / f"{video_id}_final.mp4")
        template_placeholder = DATA_DIR / "videos" / "placeholder.mp4"
        try:
            if not template_placeholder.exists():
                import urllib.request
                url = "https://raw.githubusercontent.com/mediaelement/mediaelement-files/master/echo-hereweare.mp4"
                logger.info(f"Downloading template placeholder MP4 from {url}...")
                urllib.request.urlretrieve(url, template_placeholder)
            
            if template_placeholder.exists():
                import shutil
                shutil.copy(template_placeholder, placeholder)
                logger.info(f"Copied template placeholder to {placeholder}")
                size_mb = Path(placeholder).stat().st_size / (1024 * 1024)
                script["video_size_mb"] = round(size_mb, 2)
            else:
                Path(placeholder).touch()
                script["video_size_mb"] = 0.0
        except Exception as e:
            logger.error(f"Error copying/downloading placeholder video: {e}")
            try:
                Path(placeholder).touch()
            except Exception:
                pass
            script["video_size_mb"] = 0.0
            
        script["final_video_path"] = placeholder
        script["render_status"] = "placeholder_ffmpeg_missing"
        return script

    # Use placeholder images if none were generated
    if not image_paths:
        logger.warning(f"No images for {video_id} — using placeholder images")
        image_paths = _create_placeholder_images(video_id)

    try:
        final_path = render_final_video(
            image_paths=image_paths,
            audio_path=audio_path,
            script_sections=sections,
            output_dir=output_dir,
            video_id=video_id,
            add_music=True,
            add_captions=bool(audio_path),
        )

        script["final_video_path"] = final_path
        script["render_status"] = "success"

        # Calculate file size
        if Path(final_path).exists():
            size_mb = Path(final_path).stat().st_size / (1024 * 1024)
            script["video_size_mb"] = round(size_mb, 2)
            logger.info(f"✅ Video rendered: {final_path} ({size_mb:.1f} MB)")
        else:
            logger.warning(f"Video file not found after render: {final_path}")
            script["render_status"] = "file_missing"

    except Exception as e:
        logger.error(f"Video render failed for {video_id}: {e}")
        script["final_video_path"] = ""
        script["render_status"] = f"error: {str(e)}"

    return script


def _create_placeholder_images(video_id: str) -> list[str]:
    """Create a set of placeholder images for testing without image generation."""
    from tools.ffmpeg_tools import _create_placeholder_video
    from PIL import Image, ImageDraw

    img_dir = DATA_DIR / "visuals" / video_id
    img_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    colors = [
        (10, 10, 15), (15, 10, 30), (10, 20, 15),
        (20, 10, 10), (10, 15, 30), (15, 15, 15),
        (10, 10, 25), (20, 15, 10),
    ]

    for i, color in enumerate(colors):
        img = Image.new("RGB", (1920, 1080), color=color)
        draw = ImageDraw.Draw(img)
        draw.text((960, 540), f"Scene {i+1}", fill=(108, 99, 255), anchor="mm")
        path = str(img_dir / f"placeholder_{i:02d}.png")
        img.save(path)
        paths.append(path)

    return paths


async def edit_all_videos(scripts: list[dict]) -> list[dict]:
    """
    Edit and render all 3 videos.
    Returns scripts with final_video_path added.
    """
    logger.info(f"Starting video editing for {len(scripts)} scripts...")
    results = []
    for script in scripts:
        result = await edit_video(script)
        results.append(result)
        await asyncio.sleep(1)
    logger.info("All videos edited and rendered")
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if not check_ffmpeg():
        print("❌ FFmpeg not installed. Install with: brew install ffmpeg")
    else:
        print("✅ FFmpeg is available")
    test_scripts = [{
        "video_id": "video_1_test",
        "title": "Test Video",
        "audio_path": "",
        "image_paths": [],
        "sections": {"hook": "Test hook", "intro": "Test intro", "main_content": "Main content"},
    }]
    result = asyncio.run(edit_all_videos(test_scripts))
    for r in result:
        print(f"Video: {r.get('final_video_path')} (status: {r.get('render_status')})")
