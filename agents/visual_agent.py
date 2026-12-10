"""
Visual Agent — Generates video visuals using AGY's built-in generate_image tool
Creates per-section images matching the script content for each video
"""
import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / "data"
CHANNEL_CONFIG = json.loads(
    (Path(__file__).parent.parent / "config" / "channel_config.json").read_text()
)

VISUAL_STYLE = """
Dark futuristic aesthetic:
- Deep black background (#0a0a0f or similar)
- Glowing neon purple (#6c63ff) and cyan (#00d4ff) accents
- Cinematic widescreen composition (16:9)
- Clean modern UI elements, holographic overlays
- High contrast, professional quality
- No text overlays in the image (text will be added in post)
- Photorealistic or high-quality illustration style
"""

VISUAL_PROMPTS_TEMPLATE = {
    "hook": "A dramatic futuristic visualization representing {topic} — dark background, glowing elements, cinematic quality, tech aesthetic",
    "intro": "A sleek tech news studio environment with holographic displays showing AI data, futuristic dark theme",
    "main_content_1": "A detailed visualization of {topic} concept — diagrams, code, or technology showing the key innovation",
    "main_content_2": "Side-by-side comparison showing before and after, old technology vs new AI-powered approach, dark futuristic theme",
    "main_content_3": "A developer or user interacting with {topic} technology — modern setup, dual monitors, code on screen",
    "main_content_4": "Data visualization or statistics dashboard showing the impact of {topic} — glowing charts and metrics",
    "impact": "A global network of connected devices and people, showing the widespread impact of {topic} — epic scale visualization",
    "outro": "A futuristic call-to-action ending scene with glowing subscribe button, like button, bell icon — dark theme",
}

VISUAL_SYSTEM_PROMPT = """You are a visual director for Zeal_into_myworld YouTube channel.
Your job is to generate compelling images for tech/AI video content.
Always use the dark futuristic aesthetic: deep blacks, neon purples and cyans, cinematic quality.
Generate images that will captivate tech-savvy viewers aged 18-35."""


async def generate_visuals_for_script(script: dict) -> dict:
    """
    Generate all visual frames for a single video script.
    Uses AGY's built-in generate_image tool.
    Returns script with image_paths added.
    """
    video_id = script.get("video_id", "unknown")
    title = script.get("title", "AI News")
    sections = script.get("sections", {})

    output_dir = DATA_DIR / "visuals" / video_id
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Generating visuals for: {title}")

    # Build image prompts for this video
    image_prompts = _build_image_prompts(title, sections)

    # Run OpenRouter to generate images
    image_paths = await _generate_images_with_openrouter(
        image_prompts, str(output_dir), video_id
    )

    script["image_paths"] = image_paths
    logger.info(f"Generated {len(image_paths)} images for {video_id}")
    return script


def _build_image_prompts(title: str, sections: dict) -> list[dict]:
    """Build a list of image generation prompts for a video."""
    prompts = []

    # Extract key concepts from sections for better prompts
    main_content = sections.get("main_content", "")
    words = main_content.split()[:50]  # First 50 words for context
    context = " ".join(words)

    prompt_configs = [
        ("hook", f"Dramatic futuristic tech visualization for YouTube video about: {title}. {VISUAL_STYLE}"),
        ("concept_1", f"Cinematic illustration of the concept: {title}. Tech-focused, dark futuristic aesthetic with glowing neon elements. {VISUAL_STYLE}"),
        ("concept_2", f"Developer productivity and AI tools visualization. A modern developer workspace with holographic AI interface elements, dark theme, neon highlights."),
        ("concept_3", f"Abstract data flow and neural network visualization representing artificial intelligence and machine learning innovation. Dark futuristic aesthetic with glowing connections."),
        ("concept_4", f"Technology comparison graphic: old manual approach vs new AI-powered automation. Clean infographic style, dark background, cyan and purple highlights."),
        ("impact_1", f"Global digital network showing technology adoption and impact. Earth surrounded by glowing data streams, professional futuristic aesthetic."),
        ("impact_2", f"Business and developer transformation through AI tools. Modern tech company office with AI dashboards, dark professional aesthetic."),
        ("outro", f"YouTube engagement visual: like, subscribe, and bell notification icons rendered in a futuristic glowing neon style on dark background. Premium YouTube branding aesthetic."),
    ]

    for name, prompt in prompt_configs:
        prompts.append({
            "name": name,
            "prompt": prompt,
            "filename": f"{name}.png",
        })

    return prompts


async def _generate_images_with_openrouter(
    image_prompts: list[dict],
    output_dir: str,
    video_id: str,
) -> list[str]:
    """Use OpenRouter generate_image client to create all images."""
    image_paths = []
    from tools.openrouter_client import generate_image

    for prompt_config in image_prompts:
        name = prompt_config["name"]
        prompt = prompt_config["prompt"]
        output_path = f"{output_dir}/{prompt_config['filename']}"

        try:
            logger.info(f"Generating image: {name}")
            saved_path = await generate_image(prompt, output_path)
            if saved_path and Path(saved_path).exists():
                image_paths.append(saved_path)
                logger.info(f"✅ Image saved: {saved_path}")
            else:
                raise ValueError("Image generation returned empty path or file doesn't exist")

            await asyncio.sleep(1)

        except Exception as e:
            logger.error(f"Image generation failed for {name}: {e}")
            # Create placeholder image
            placeholder = _create_placeholder_image(output_path, name)
            if placeholder:
                image_paths.append(placeholder)

    return image_paths


def _create_placeholder_image(output_path: str, label: str) -> str | None:
    """Create a simple placeholder image when generation fails."""
    try:
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGB", (1920, 1080), color=(10, 10, 15))
        draw = ImageDraw.Draw(img)

        # Draw gradient-like border
        for i in range(5):
            draw.rectangle(
                [i * 10, i * 10, 1920 - i * 10, 1080 - i * 10],
                outline=(108, 99, 255, int(255 * (0.3 + i * 0.1)))
            )

        # Draw centered text
        draw.text(
            (960, 540),
            f"Zeal_into_myworld\n{label.upper().replace('_', ' ')}",
            fill=(108, 99, 255),
            anchor="mm"
        )

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, "PNG")
        logger.info(f"Placeholder image created: {output_path}")
        return output_path
    except Exception as e:
        logger.error(f"Failed to create placeholder image: {e}")
        return None


async def generate_all_visuals(scripts: list[dict]) -> list[dict]:
    """
    Generate visuals for all 3 video scripts.
    Returns scripts with image_paths added.
    """
    logger.info(f"Starting visual generation for {len(scripts)} scripts...")
    results = []
    for script in scripts:
        result = await generate_visuals_for_script(script)
        results.append(result)
    logger.info("All visuals generated")
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_scripts = [{
        "video_id": "video_1_test",
        "title": "OpenAI Just Released a Free Coding Agent",
        "sections": {
            "main_content": "OpenAI released a new autonomous coding agent that changes everything for developers.",
        }
    }]
    result = asyncio.run(generate_all_visuals(test_scripts))
    for r in result:
        print(f"Images: {len(r.get('image_paths', []))} generated for {r['video_id']}")
