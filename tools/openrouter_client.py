"""
OpenRouter LLM + Image Generation Client
All AI calls go through OpenRouter — only OPENROUTER_API_KEY needed.
Primary LLM: google/gemma-4-31b-it:free
Fallback LLMs: google/gemma-4-26b-a4b-it:free, nvidia/nemotron-3.5-lightning:free
Image models: black-forest-labs/flux-schnell (free), stabilityai/sdxl-turbo
"""
import asyncio
import io
import json
import logging
import os
import re
from pathlib import Path
from typing import Optional

import aiohttp
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

FREE_LLM_MODELS = [
    "nvidia/nemotron-3.5-lightning:free",
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "google/gemma-4-26b-a4b-it:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "liquid/lfm-3-1.7b:free",
]

# Optional override from .env (placed first in fallback chain if set)
_env_model = os.getenv("OPENROUTER_MODEL", "").strip()
if _env_model and _env_model not in FREE_LLM_MODELS:
    FREE_LLM_MODELS.insert(0, _env_model)

# OpenRouter image generation models (cheapest/free first)
IMAGE_MODELS = [
    "black-forest-labs/flux-schnell",
    "stabilityai/sdxl-turbo",
]


def get_api_key() -> str:
    key = os.getenv("OPENROUTER_API_KEY", "")
    if not key:
        raise ValueError("OPENROUTER_API_KEY is not set in .env")
    return key


def get_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        base_url=OPENROUTER_BASE_URL,
        api_key=get_api_key(),
        default_headers={
            "HTTP-Referer": "https://github.com/zeal-into-myworld",
            "X-Title": "Zeal_into_myworld AI Automation",
        },
    )


# ─── Text / Chat Completion ───────────────────────────────────────────────────

async def chat_completion(
    prompt: str,
    system: str = "You are a professional YouTube content creator and tech journalist.",
    model_index: int = 0,
    temperature: float = 0.7,
    max_tokens: int = 4096,
    response_format: Optional[dict] = None,
) -> str:
    """Call OpenRouter LLM with automatic fallback across free models."""
    client = get_client()
    model = FREE_LLM_MODELS[model_index % len(FREE_LLM_MODELS)]

    kwargs: dict = dict(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    if response_format:
        kwargs["response_format"] = response_format

    try:
        logger.info(f"OpenRouter LLM: {model}")
        response = await client.chat.completions.create(**kwargs)
        content = response.choices[0].message.content if response.choices else None
        if not content or not content.strip():
            raise ValueError(f"Model {model} returned empty content")
        logger.info(f"LLM response: {len(content)} chars")
        return content
    except Exception as e:
        if response_format and "response_format" in str(e):
            logger.warning(f"{model} does not support response_format; retrying without it")
            return await chat_completion(
                prompt, system, model_index, temperature, max_tokens, None
            )
        logger.error(f"OpenRouter LLM failed ({model}): {e}")
        if "429" in str(e):
            await asyncio.sleep(1.5)
        if model_index + 1 < len(FREE_LLM_MODELS):
            logger.info(f"Falling back to {FREE_LLM_MODELS[model_index + 1]}")
            return await chat_completion(
                prompt, system, model_index + 1, temperature, max_tokens, response_format
            )
        raise


async def json_completion(prompt: str, system: str = "") -> dict:
    """Return parsed JSON dict from LLM."""
    sys = system or "You are a JSON generation assistant. Always respond with valid JSON only."
    raw = await chat_completion(
        prompt, system=sys, temperature=0.3,
        response_format={"type": "json_object"},
    )
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"```(?:json)?\s*([\s\S]+?)```", raw)
        if match:
            return json.loads(match.group(1))
        # Try extracting first JSON object
        match2 = re.search(r"\{[\s\S]+\}", raw)
        if match2:
            return json.loads(match2.group(0))
        raise ValueError(f"Could not parse JSON from response: {raw[:300]}")


# ─── Image Generation ─────────────────────────────────────────────────────────

async def generate_image(
    prompt: str,
    output_path: str,
    width: int = 1024,
    height: int = 576,   # 16:9 aspect ratio
    model_index: int = 0,
) -> str:
    """
    Generate an image via OpenRouter's image generation API.
    Downloads the result and saves to output_path.
    Returns output_path on success, or empty string on failure.

    Args:
        prompt: Text description of the image to generate
        output_path: Absolute path where the PNG should be saved
        width: Image width in pixels
        height: Image height in pixels
        model_index: Which image model to try (0 = primary)
    """
    api_key = get_api_key()
    model = IMAGE_MODELS[model_index % len(IMAGE_MODELS)]

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    logger.info(f"OpenRouter Image: {model} — {prompt[:80]}...")

    try:
        async with aiohttp.ClientSession() as session:
            payload = {
                "model": model,
                "prompt": prompt,
                "n": 1,
                "size": f"{width}x{height}",
            }
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/zeal-into-myworld",
                "X-Title": "Zeal_into_myworld",
            }

            async with session.post(
                f"{OPENROUTER_BASE_URL}/images/generations",
                json=payload,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=90),
            ) as resp:
                if resp.status != 200:
                    err_text = await resp.text()
                    raise ValueError(f"Image API error {resp.status}: {err_text[:200]}")

                data = await resp.json()
                image_url = data["data"][0].get("url") or data["data"][0].get("b64_json")

                if not image_url:
                    raise ValueError("No image URL in response")

                # If it's a URL, download it
                if image_url.startswith("http"):
                    async with session.get(image_url) as img_resp:
                        image_bytes = await img_resp.read()
                else:
                    # base64-encoded
                    import base64
                    image_bytes = base64.b64decode(image_url)

                Path(output_path).write_bytes(image_bytes)
                logger.info(f"✅ Image saved: {output_path} ({len(image_bytes) // 1024} KB)")
                return output_path

    except Exception as e:
        logger.warning(f"Image generation failed ({model}): {e}")
        if model_index + 1 < len(IMAGE_MODELS):
            return await generate_image(prompt, output_path, width, height, model_index + 1)
        logger.error(f"All image models failed — using Pillow fallback")
        return _pillow_fallback(prompt, output_path, width, height)


def _pillow_fallback(prompt: str, output_path: str, width: int, height: int) -> str:
    """Create a styled placeholder image with Pillow when API fails."""
    try:
        from PIL import Image, ImageDraw, ImageFont
        import math

        img = Image.new("RGB", (width, height), (10, 10, 15))
        draw = ImageDraw.Draw(img)

        # Draw animated-looking grid
        for x in range(0, width, 60):
            alpha_val = max(20, int(60 * (1 - abs(x - width // 2) / (width // 2))))
            draw.line([(x, 0), (x, height)], fill=(108, 99, 255, alpha_val), width=1)
        for y in range(0, height, 60):
            draw.line([(0, y), (width, y)], fill=(0, 212, 255, 30), width=1)

        # Draw glowing orb
        cx, cy = width // 2, height // 2
        for r in range(min(cx, cy) - 20, 0, -15):
            ratio = 1 - r / min(cx, cy)
            color = (
                int(108 * ratio),
                int(99 * ratio),
                int(255 * ratio),
            )
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=1)

        # Accent lines
        draw.rectangle([0, 0, width - 1, 3], fill=(108, 99, 255))
        draw.rectangle([0, height - 4, width - 1, height - 1], fill=(0, 212, 255))

        # Text overlay
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Impact.ttf", 28)
            small_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)
        except Exception:
            font = ImageFont.load_default()
            small_font = font

        # Wrap prompt text
        words = prompt[:80].split()
        lines, line = [], []
        for w in words:
            line.append(w)
            if len(" ".join(line)) > 30:
                lines.append(" ".join(line[:-1]))
                line = [w]
        if line:
            lines.append(" ".join(line))

        y_text = cy - (len(lines) * 36) // 2
        for text_line in lines[:3]:
            draw.text((cx, y_text), text_line.upper(), font=font,
                      fill=(200, 200, 255), anchor="mm")
            y_text += 36

        draw.text((cx, height - 20), "ZEAL_INTO_MYWORLD", font=small_font,
                  fill=(108, 99, 255), anchor="mm")

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, "PNG")
        logger.info(f"Pillow fallback image saved: {output_path}")
        return output_path

    except Exception as e:
        logger.error(f"Pillow fallback also failed: {e}")
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).touch()
        return output_path
