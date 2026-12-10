"""
Thumbnail Agent — Generates A/B thumbnail variants using AGY's generate_image tool
Creates MrBeast-level click-optimized thumbnails (1280x720)
"""
import asyncio
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont
import textwrap

load_dotenv()
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / "data"

THUMBNAIL_SYSTEM_PROMPT = """You are a YouTube thumbnail designer specializing in viral tech content.
Create thumbnails that get maximum click-through rate (CTR).
Style: Dark background, glowing elements, bold text concepts, futuristic tech aesthetic.
Think MrBeast-level visual impact but for tech/AI audience."""


async def generate_thumbnails_for_video(script: dict) -> dict:
    """
    Generate 2 A/B thumbnail variants for a video.
    Returns script with thumbnail_paths and thumbnail_variant_b_path added.
    AGY Tool: Use to generate thumbnails for a video.
    """
    video_id = script.get("video_id", "unknown")
    title = script.get("title", "AI News")
    topic = script.get("topic", {})
    thumbnail_concept = topic.get("thumbnail_concept", title)
    thumbnail_text = script.get("thumbnail_text", title[:30])

    output_dir = DATA_DIR / "thumbnails" / video_id
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Generating thumbnails for: {title}")

    # Generate A/B variants with different prompts
    variants = [
        {
            "variant": "A",
            "filename": f"{video_id}_thumb_A.png",
            "prompt": (
                f"YouTube thumbnail for tech/AI video: '{title}'. "
                f"Dark background (#0a0a0f), glowing neon purple and cyan elements, "
                f"dramatic lighting, futuristic tech aesthetic. "
                f"Include visual: {thumbnail_concept}. "
                f"Style: cinematic, high contrast, MrBeast-level visual impact for tech audience. "
                f"1280x720 pixels, 16:9 aspect ratio. No text in image."
            ),
        },
        {
            "variant": "B",
            "filename": f"{video_id}_thumb_B.png",
            "prompt": (
                f"YouTube thumbnail for AI/tech video. "
                f"Shocking or surprising visual concept related to: {title}. "
                f"Electric blue and red accent colors, dark background, "
                f"explosive dynamic composition, dramatic glow effects. "
                f"Ultra high-energy tech aesthetic, eye-catching for YouTube browse feed. "
                f"1280x720, no text overlay."
            ),
        }
    ]

    thumbnail_paths = {}
    from tools.openrouter_client import generate_image

    for variant in variants:
        output_path = str(output_dir / variant["filename"])
        try:
            # Generate 1280x720 thumbnail
            saved_path = await generate_image(variant["prompt"], output_path, width=1280, height=720)

            if saved_path and Path(saved_path).exists():
                # Add text overlay to the generated thumbnail
                final_path = _add_text_overlay(
                    saved_path, thumbnail_text, variant["variant"]
                )
                thumbnail_paths[f"variant_{variant['variant']}"] = final_path
                logger.info(f"✅ Thumbnail {variant['variant']} saved: {final_path}")
            else:
                raise ValueError("Thumbnail generation returned empty path or file doesn't exist")

            await asyncio.sleep(1)

        except Exception as e:
            logger.error(f"Thumbnail generation failed for variant {variant['variant']}: {e}")
            fallback = _create_styled_thumbnail(
                output_path, title, thumbnail_text, variant["variant"]
            )
            thumbnail_paths[f"variant_{variant['variant']}"] = fallback

    script["thumbnail_path"] = thumbnail_paths.get("variant_A", "")
    script["thumbnail_variant_b"] = thumbnail_paths.get("variant_B", "")
    script["thumbnail_paths"] = thumbnail_paths
    return script


def _add_text_overlay(image_path: str, text: str, variant: str) -> str:
    """Add bold text overlay to a thumbnail image."""
    try:
        img = Image.open(image_path).convert("RGBA")
        img = img.resize((1280, 720), Image.LANCZOS)
        draw = ImageDraw.Draw(img)

        # Add semi-transparent gradient overlay at bottom for text readability
        overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        for i in range(300):
            alpha = int(180 * (i / 300))
            overlay_draw.rectangle([0, 720 - 300 + i, 1280, 720 - 299 + i], fill=(0, 0, 0, alpha))
        img = Image.alpha_composite(img, overlay)

        draw = ImageDraw.Draw(img)

        # Try to use bold font, fall back to default
        try:
            font_size = 72
            font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Impact.ttf", font_size)
            small_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
        except Exception:
            font = ImageFont.load_default()
            small_font = font

        # Wrap text for thumbnail
        words = text.upper().split()
        lines = []
        current_line = []
        for word in words:
            current_line.append(word)
            if len(" ".join(current_line)) > 20:
                lines.append(" ".join(current_line[:-1]))
                current_line = [word]
        lines.append(" ".join(current_line))
        lines = lines[:3]  # Max 3 lines

        # Draw text with stroke for readability
        y_start = 720 - 250
        for line in lines:
            # Stroke (outline)
            for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2)]:
                draw.text((70 + dx, y_start + dy), line, font=font, fill=(0, 0, 0))
            # Main text
            draw.text((70, y_start), line, font=font, fill=(255, 255, 255))
            y_start += 80

        # Channel label top-left
        draw.text((20, 20), "ZEAL_INTO_MYWORLD", font=small_font, fill=(108, 99, 255))

        output_path = image_path.replace(".png", f"_text.png")
        img = img.convert("RGB")
        img.save(output_path, "PNG", quality=95)
        return output_path

    except Exception as e:
        logger.warning(f"Text overlay failed: {e}")
        return image_path


def _create_styled_thumbnail(
    output_path: str, title: str, text: str, variant: str
) -> str:
    """Create a fully designed thumbnail with Pillow when image gen fails."""
    try:
        # Background gradient
        img = Image.new("RGB", (1280, 720), (10, 10, 15))
        draw = ImageDraw.Draw(img)

        # Variant-specific color scheme
        if variant == "A":
            accent = (108, 99, 255)   # Purple
            highlight = (0, 212, 255)  # Cyan
        else:
            accent = (255, 50, 80)    # Red
            highlight = (255, 200, 0)  # Yellow

        # Draw grid pattern background
        for x in range(0, 1280, 80):
            draw.line([(x, 0), (x, 720)], fill=(*accent[:3], 20), width=1)
        for y in range(0, 720, 80):
            draw.line([(0, y), (1280, y)], fill=(*accent[:3], 20), width=1)

        # Draw glowing circle element
        for r in range(300, 0, -30):
            alpha = int(60 * (1 - r / 300))
            draw.ellipse([640 - r, 360 - r, 640 + r, 360 + r],
                        outline=(*accent[:3],), width=1)

        # Draw accent lines
        draw.line([(0, 5), (1280, 5)], fill=accent, width=4)
        draw.line([(0, 715), (1280, 715)], fill=accent, width=4)

        # Text rendering
        try:
            title_font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Impact.ttf", 88)
            sub_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 36)
            channel_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24)
        except Exception:
            title_font = ImageFont.load_default()
            sub_font = title_font
            channel_font = title_font

        # Main title text (centered)
        text_upper = text.upper()
        words = text_upper.split()
        lines = []
        line = []
        for w in words:
            line.append(w)
            if len(" ".join(line)) > 16:
                lines.append(" ".join(line[:-1]))
                line = [w]
        lines.append(" ".join(line))
        lines = lines[:3]

        y = 200
        for line in lines:
            # Stroke
            for dx, dy in [(-3, -3), (3, -3), (-3, 3), (3, 3), (0, -3), (0, 3)]:
                draw.text((640 + dx, y + dy), line, font=title_font, fill=(0, 0, 0), anchor="mm")
            draw.text((640, y), line, font=title_font, fill=(255, 255, 255), anchor="mm")
            # Accent highlight line
            draw.line([(640 - 200, y + 60), (640 + 200, y + 60)], fill=highlight, width=2)
            y += 100

        # "NEW" badge
        draw.rectangle([50, 550, 200, 610], fill=accent)
        draw.text((125, 580), "NEW", font=sub_font, fill=(255, 255, 255), anchor="mm")

        # Channel name bottom
        draw.text((640, 690), "ZEAL_INTO_MYWORLD", font=channel_font, fill=accent, anchor="mm")

        # Variant label (for A/B testing visibility)
        draw.text((1240, 20), f"[{variant}]", font=channel_font, fill=(100, 100, 100), anchor="rm")

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, "PNG", quality=95)
        logger.info(f"Styled thumbnail created: {output_path}")
        return output_path

    except Exception as e:
        logger.error(f"Styled thumbnail creation failed: {e}")
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).touch()
        return output_path


async def generate_all_thumbnails(scripts: list[dict]) -> list[dict]:
    """Generate thumbnails for all 3 video scripts."""
    logger.info(f"Generating thumbnails for {len(scripts)} videos...")
    results = []
    for script in scripts:
        result = await generate_thumbnails_for_video(script)
        results.append(result)
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_scripts = [{
        "video_id": "video_1_test",
        "title": "OpenAI Just Released a Free Coding Agent",
        "thumbnail_text": "FREE AI CODER IS HERE",
        "topic": {"thumbnail_concept": "Glowing robot writing code on multiple screens"},
    }]
    result = asyncio.run(generate_all_thumbnails(test_scripts))
    for r in result:
        print(f"Thumbnails: {r.get('thumbnail_paths', {})}")
