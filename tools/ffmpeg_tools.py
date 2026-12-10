"""
FFmpeg Video Rendering Tools
Assembles final videos from images, audio, subtitles, intro/outro.
Requires: ffmpeg installed on system (brew install ffmpeg)
"""
import json
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

ASSETS_DIR = Path(__file__).parent.parent / "assets"


def _run_ffmpeg(args: list[str], description: str = "") -> bool:
    """Run an ffmpeg command and log output."""
    cmd = ["ffmpeg", "-y"] + args
    logger.info(f"FFmpeg: {description}")
    logger.debug(f"Command: {' '.join(cmd)}")
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300
        )
        if result.returncode != 0:
            logger.error(f"FFmpeg error:\n{result.stderr[-1000:]}")
            return False
        return True
    except FileNotFoundError:
        logger.error("FFmpeg not found! Install with: brew install ffmpeg")
        return False
    except subprocess.TimeoutExpired:
        logger.error("FFmpeg timed out after 5 minutes")
        return False


def check_ffmpeg() -> bool:
    """Check if FFmpeg is installed."""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, timeout=5)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def create_image_slideshow(
    image_paths: list[str],
    audio_path: str,
    output_path: str,
    image_duration: float = 4.0,
) -> str:
    """
    Create a video slideshow from images synced to audio.
    AGY Tool: Use to assemble images into a timed video slideshow.

    Args:
        image_paths: Ordered list of image file paths
        audio_path: Path to voiceover MP3 file
        output_path: Output MP4 path
        image_duration: Seconds per image (default 4s)
    Returns: Path to output video
    """
    if not check_ffmpeg():
        logger.warning("FFmpeg not available — creating placeholder video")
        return _create_placeholder_video(output_path)

    if not image_paths:
        logger.warning("No images provided — creating placeholder video")
        return _create_placeholder_video(output_path)

    # Write concat file for images
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        concat_file = f.name
        for img in image_paths:
            f.write(f"file '{img}'\n")
            f.write(f"duration {image_duration}\n")
        # Last image needs to appear once more without duration
        if image_paths:
            f.write(f"file '{image_paths[-1]}'\n")

    # Scale all images to 1920x1080 with padding
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    # Create video from images
    temp_video = output_path.replace(".mp4", "_raw.mp4")
    success = _run_ffmpeg([
        "-f", "concat", "-safe", "0",
        "-i", concat_file,
        "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1",
        "-r", "30",
        "-c:v", "libx264", "-crf", "23", "-preset", "medium",
        "-pix_fmt", "yuv420p",
        temp_video
    ], "Creating image slideshow")

    os.unlink(concat_file)

    if not success:
        return _create_placeholder_video(output_path)

    # Merge with audio
    return merge_audio_video(temp_video, audio_path, output_path)


def merge_audio_video(video_path: str, audio_path: str, output_path: str) -> str:
    """
    Merge video and audio tracks.
    AGY Tool: Use to combine silent video with voiceover audio.
    """
    success = _run_ffmpeg([
        "-i", video_path,
        "-i", audio_path,
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        output_path
    ], "Merging audio and video")

    if not success:
        import shutil
        shutil.copy(video_path, output_path)

    return output_path


def add_background_music(
    video_path: str,
    output_path: str,
    music_volume: float = 0.08,
) -> str:
    """
    Mix background music into the video at low volume.
    AGY Tool: Use to add ambient background music to video.
    """
    music_file = ASSETS_DIR / "music" / "background.mp3"

    if not music_file.exists():
        logger.warning("Background music not found, skipping")
        import shutil
        shutil.copy(video_path, output_path)
        return output_path

    success = _run_ffmpeg([
        "-i", video_path,
        "-stream_loop", "-1", "-i", str(music_file),
        "-filter_complex",
        f"[0:a]volume=1.0[main];[1:a]volume={music_volume}[bg];[main][bg]amix=inputs=2:duration=first:dropout_transition=2[out]",
        "-map", "0:v", "-map", "[out]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        output_path
    ], "Adding background music")

    if not success:
        import shutil
        shutil.copy(video_path, output_path)
    return output_path


def add_subtitles(video_path: str, srt_path: str, output_path: str) -> str:
    """
    Burn subtitles into video.
    AGY Tool: Use to add captions/subtitles to a video.
    """
    if not Path(srt_path).exists():
        import shutil
        shutil.copy(video_path, output_path)
        return output_path

    success = _run_ffmpeg([
        "-i", video_path,
        "-vf", f"subtitles={srt_path}:force_style='FontName=Arial,FontSize=20,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,Bold=1,Outline=2'",
        "-c:a", "copy",
        output_path
    ], "Burning in subtitles")

    if not success:
        import shutil
        shutil.copy(video_path, output_path)
    return output_path


def add_intro_outro(video_path: str, output_path: str) -> str:
    """
    Prepend channel intro and append outro to video.
    AGY Tool: Use to add branded intro/outro to a rendered video.
    """
    intro_file = ASSETS_DIR / "intro" / "intro.mp4"
    outro_file = ASSETS_DIR / "outro" / "outro.mp4"

    segments = []
    concat_entries = []

    if intro_file.exists():
        segments.append(str(intro_file))
    segments.append(video_path)
    if outro_file.exists():
        segments.append(str(outro_file))

    if len(segments) == 1:
        import shutil
        shutil.copy(video_path, output_path)
        return output_path

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        concat_file = f.name
        for seg in segments:
            f.write(f"file '{seg}'\n")

    success = _run_ffmpeg([
        "-f", "concat", "-safe", "0",
        "-i", concat_file,
        "-c", "copy",
        output_path
    ], "Concatenating intro + video + outro")

    os.unlink(concat_file)

    if not success:
        import shutil
        shutil.copy(video_path, output_path)
    return output_path


def generate_srt_from_script(
    script_sections: dict,
    audio_duration: float,
    output_path: str,
) -> str:
    """
    Generate an SRT subtitle file from script sections based on timing.
    AGY Tool: Use to create subtitle file for a video.
    """
    # Simple timing: divide audio duration across sections
    sections = [
        ("hook", script_sections.get("hook", "")),
        ("intro", script_sections.get("intro", "")),
        ("main_content", script_sections.get("main_content", "")),
        ("impact_analysis", script_sections.get("impact_analysis", "")),
        ("outro", script_sections.get("outro", "")),
    ]

    total_chars = sum(len(s[1]) for s in sections)
    if total_chars == 0:
        return ""

    srt_lines = []
    index = 1
    current_time = 0.0

    for section_name, content in sections:
        if not content:
            continue
        sentences = content.replace("\n", " ").split(". ")
        section_duration = (len(content) / total_chars) * audio_duration

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            words = sentence.split()
            # Roughly 2.5 words per second for TTS
            duration = max(1.5, len(words) / 2.5)
            end_time = min(current_time + duration, audio_duration)

            def fmt_time(t: float) -> str:
                h = int(t // 3600)
                m = int((t % 3600) // 60)
                s = int(t % 60)
                ms = int((t % 1) * 1000)
                return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

            srt_lines.append(f"{index}")
            srt_lines.append(f"{fmt_time(current_time)} --> {fmt_time(end_time)}")
            srt_lines.append(sentence[:80])  # Max 80 chars per subtitle line
            srt_lines.append("")

            index += 1
            current_time = end_time + 0.1

            if current_time >= audio_duration:
                break

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text("\n".join(srt_lines))
    logger.info(f"SRT file generated: {output_path} ({index - 1} subtitles)")
    return output_path


def render_final_video(
    image_paths: list[str],
    audio_path: str,
    script_sections: dict,
    output_dir: str,
    video_id: str,
    add_music: bool = True,
    add_captions: bool = True,
) -> str:
    """
    Master rendering function: slideshow + audio + music + subtitles + intro/outro.
    AGY Tool: Use to render the final polished video.

    Args:
        image_paths: Ordered visual frames for the video
        audio_path: Path to voiceover MP3
        script_sections: Script sections dict for subtitle generation
        output_dir: Directory for output files
        video_id: Unique video identifier
        add_music: Whether to add background music
        add_captions: Whether to burn in subtitles

    Returns: Path to final rendered MP4
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    prefix = os.path.join(output_dir, video_id)

    logger.info(f"Starting video render for {video_id}...")

    # Step 1: Create slideshow
    slideshow = f"{prefix}_slideshow.mp4"
    create_image_slideshow(image_paths, audio_path, slideshow)

    current = slideshow

    # Step 2: Add background music
    if add_music:
        with_music = f"{prefix}_music.mp4"
        add_background_music(current, with_music)
        current = with_music

    # Step 3: Add subtitles
    if add_captions and audio_path:
        from tools.gtts_tools import get_audio_duration
        duration = get_audio_duration(audio_path)
        srt_path = f"{prefix}.srt"
        generate_srt_from_script(script_sections, duration, srt_path)
        with_subs = f"{prefix}_subtitled.mp4"
        add_subtitles(current, srt_path, with_subs)
        current = with_subs

    # Step 4: Add intro/outro
    final = f"{prefix}_final.mp4"
    add_intro_outro(current, final)

    logger.info(f"Video render complete: {final}")
    return final


def _create_placeholder_video(output_path: str) -> str:
    """Create a simple placeholder video when FFmpeg is unavailable."""
    logger.warning(f"Creating placeholder video at {output_path}")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    # Create a minimal valid MP4 (1-second black frame)
    success = _run_ffmpeg([
        "-f", "lavfi",
        "-i", "color=c=black:s=1920x1080:d=1",
        "-f", "lavfi",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-c:v", "libx264", "-c:a", "aac",
        "-shortest",
        output_path
    ], "Creating placeholder video")

    if not success:
        # Last resort: create an empty file
        Path(output_path).touch()
    return output_path
