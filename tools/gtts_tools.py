"""
gTTS Voiceover Tools
Free text-to-speech using Google's TTS engine.
No API key required.
"""
import asyncio
import io
import logging
import os
import re
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)


def clean_script_for_tts(script_text: str) -> str:
    """Clean script text for natural TTS delivery."""
    # Remove markdown formatting
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", script_text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    text = re.sub(r"#{1,6}\s+", "", text)
    text = re.sub(r"\[.*?\]\(.*?\)", "", text)  # remove links
    # Replace common abbreviations
    replacements = {
        "AI": "A.I.",
        "GPT": "G.P.T.",
        "LLM": "L.L.M.",
        "API": "A.P.I.",
        "SDK": "S.D.K.",
        "ML": "M.L.",
        "OpenAI": "Open A.I.",
        "vs.": "versus",
        "&": "and",
    }
    for abbr, expanded in replacements.items():
        text = text.replace(abbr, expanded)
    # Clean extra whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def split_text_for_tts(text: str, max_chars: int = 4500) -> list[str]:
    """Split long text into chunks for gTTS (which has a ~5000 char limit per call)."""
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks = []
    current = ""
    for sentence in sentences:
        if len(current) + len(sentence) < max_chars:
            current += " " + sentence
        else:
            if current:
                chunks.append(current.strip())
            current = sentence
    if current:
        chunks.append(current.strip())
    return chunks


def generate_voiceover(
    text: str,
    output_path: str,
    lang: str = "en",
    tld: str = "com",
    slow: bool = False,
) -> str:
    """
    Generate MP3 voiceover using gTTS.
    Returns path to generated audio file.
    AGY Tool: Use to generate voiceover for a video script.

    Args:
        text: The script text to convert to speech
        output_path: Full path where the MP3 should be saved
        lang: Language code (default: en)
        tld: Top-level domain for accent (com=US, co.uk=British, com.au=Australian)
        slow: Whether to speak slowly (default: False for faster pace)
    """
    from gtts import gTTS

    cleaned = clean_script_for_tts(text)
    chunks = split_text_for_tts(cleaned)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    if len(chunks) == 1:
        tts = gTTS(text=chunks[0], lang=lang, tld=tld, slow=slow)
        tts.save(output_path)
    else:
        # Generate each chunk, then concatenate
        from pydub import AudioSegment
        combined = AudioSegment.empty()
        for i, chunk in enumerate(chunks):
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                tts = gTTS(text=chunk, lang=lang, tld=tld, slow=slow)
                tts.save(tmp.name)
                seg = AudioSegment.from_mp3(tmp.name)
                combined += seg
                os.unlink(tmp.name)
        combined.export(output_path, format="mp3")

    logger.info(f"Voiceover generated: {output_path} ({len(cleaned)} chars)")
    return output_path


def apply_audio_enhancements(input_path: str, output_path: str) -> str:
    """
    Apply audio enhancements: normalize volume, slight speed-up for engagement.
    Returns path to enhanced audio file.
    """
    try:
        from pydub import AudioSegment
        from pydub.effects import normalize

        audio = AudioSegment.from_mp3(input_path)
        # Normalize volume
        audio = normalize(audio)
        # Speed up slightly (1.1x) for YouTube engagement optimization
        audio = audio._spawn(audio.raw_data, overrides={
            "frame_rate": int(audio.frame_rate * 1.08)
        }).set_frame_rate(audio.frame_rate)
        # Export
        audio.export(output_path, format="mp3", bitrate="192k")
        logger.info(f"Audio enhanced and saved: {output_path}")
        return output_path
    except Exception as e:
        logger.warning(f"Audio enhancement failed, using original: {e}")
        import shutil
        shutil.copy(input_path, output_path)
        return output_path


def generate_video_voiceover(
    script_sections: dict,
    output_dir: str,
    video_id: str,
) -> dict[str, str]:
    """
    Generate voiceover for all sections of a video script.
    Returns dict mapping section_name -> audio_file_path.
    AGY Tool: Use to generate all audio for a complete video.

    Args:
        script_sections: Dict with keys: hook, intro, main_content, impact_analysis, outro
        output_dir: Directory to save audio files
        video_id: Unique identifier for this video
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    audio_files = {}

    # Generate full script audio (all sections combined)
    full_script = "\n\n".join([
        script_sections.get("hook", ""),
        script_sections.get("intro", ""),
        script_sections.get("main_content", ""),
        script_sections.get("impact_analysis", ""),
        script_sections.get("outro", ""),
    ])

    raw_path = os.path.join(output_dir, f"{video_id}_raw.mp3")
    enhanced_path = os.path.join(output_dir, f"{video_id}_voiceover.mp3")

    generate_voiceover(full_script, raw_path)
    apply_audio_enhancements(raw_path, enhanced_path)
    audio_files["full"] = enhanced_path

    return audio_files


def get_audio_duration(audio_path: str) -> float:
    """Get duration of audio file in seconds."""
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_mp3(audio_path)
        return len(audio) / 1000.0
    except Exception:
        return 0.0
