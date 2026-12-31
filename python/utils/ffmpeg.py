"""FFmpeg utilities for audio/video processing"""
from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from app_config import get_config

logger = logging.getLogger(__name__)


class FFmpegError(Exception):
    """FFmpeg operation error."""
    pass


def get_ffmpeg_path() -> str:
    """Get FFmpeg executable path from config or PATH."""
    config = get_config()
    if config.video.ffmpeg_path:
        return config.video.ffmpeg_path
    return "ffmpeg"


def get_ffprobe_path() -> str:
    """Get FFprobe executable path."""
    ffmpeg_path = get_ffmpeg_path()
    ffprobe_path = str(Path(ffmpeg_path).with_name("ffprobe"))
    if Path(ffprobe_path).exists():
        return ffprobe_path
    return "ffprobe"


async def run_ffmpeg(
    args: list[str],
    timeout: int = 300,
    capture_output: bool = True,
) -> subprocess.CompletedProcess:
    """Run FFmpeg command asynchronously."""
    ffmpeg = get_ffmpeg_path()
    cmd = [ffmpeg, "-y", *args]
    
    logger.debug(f"Running FFmpeg: {' '.join(cmd)}")
    
    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE if capture_output else None,
            stderr=asyncio.subprocess.PIPE if capture_output else None,
        )
        
        stdout, stderr = await asyncio.wait_for(
            process.communicate(),
            timeout=timeout,
        )
        
        result = subprocess.CompletedProcess(
            args=cmd,
            returncode=process.returncode or 0,
            stdout=stdout,
            stderr=stderr,
        )
        
        if result.returncode != 0:
            error_msg = stderr.decode('utf-8', errors='replace') if stderr else "Unknown error"
            logger.error(f"FFmpeg failed: {error_msg}")
            raise FFmpegError(f"FFmpeg failed (exit {result.returncode}): {error_msg}")
        
        return result
    
    except asyncio.TimeoutError:
        raise FFmpegError(f"FFmpeg timed out after {timeout}s")
    except FileNotFoundError:
        raise FFmpegError(f"FFmpeg not found at {ffmpeg}")
    except Exception as e:
        raise FFmpegError(f"FFmpeg error: {e}")


async def extract_audio(
    video_path: Path,
    output_path: Path | None = None,
    sample_rate: int = 16000,
    channels: int = 1,
    format: str = "mp3",
    bitrate: str = "128k",
) -> Path:
    """Extract audio from video file."""
    if output_path is None:
        output_path = video_path.with_suffix(f".{format}")
    
    args = [
        "-i", str(video_path),
        "-vn",  # No video
        "-acodec", "libmp3lame" if format == "mp3" else "aac",
        "-ar", str(sample_rate),
        "-ac", str(channels),
        "-b:a", bitrate,
        str(output_path),
    ]
    
    await run_ffmpeg(args)
    logger.info(f"Extracted audio to {output_path}")
    return output_path


async def get_video_info(video_path: Path) -> dict:
    """Get video metadata using ffprobe."""
    ffprobe = get_ffprobe_path()
    
    args = [
        ffprobe,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    
    try:
        process = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
            raise FFmpegError(f"ffprobe failed: {stderr.decode('utf-8', errors='replace')}")
        
        import json
        return json.loads(stdout.decode('utf-8', errors='replace'))
    
    except Exception as e:
        raise FFmpegError(f"ffprobe error: {e}")


async def get_video_duration(video_path: Path) -> float:
    """Get video duration in seconds."""
    info = await get_video_info(video_path)
    duration = info.get("format", {}).get("duration")
    if duration:
        return float(duration)
    
    # Fallback to first video stream
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "video":
            dur = stream.get("duration")
            if dur:
                return float(dur)
    
    return 0.0


async def get_audio_duration(audio_path: Path) -> float:
    """Get audio duration in seconds."""
    info = await get_video_info(audio_path)
    duration = info.get("format", {}).get("duration")
    if duration:
        return float(duration)
    return 0.0


async def split_audio(
    audio_path: Path,
    chunk_duration: int = 600,  # 10 minutes
    output_dir: Path | None = None,
    format: str = "mp3",
) -> list[Path]:
    """Split audio into chunks for transcription."""
    if output_dir is None:
        output_dir = audio_path.parent / "chunks"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    duration = await get_audio_duration(audio_path)
    num_chunks = int(duration / chunk_duration) + 1
    
    chunks = []
    for i in range(num_chunks):
        start = i * chunk_duration
        chunk_path = output_dir / f"{audio_path.stem}_chunk_{i:03d}.{format}"
        
        args = [
            "-i", str(audio_path),
            "-ss", str(start),
            "-t", str(chunk_duration),
            "-c:a", "libmp3lame" if format == "mp3" else "aac",
            "-b:a", "128k",
            str(chunk_path),
        ]
        
        await run_ffmpeg(args)
        chunks.append(chunk_path)
        logger.info(f"Created chunk {i+1}/{num_chunks}: {chunk_path}")
    
    return chunks


async def convert_to_h264(
    input_path: Path,
    output_path: Path | None = None,
    crf: int = 23,
    preset: str = "medium",
) -> Path:
    """Convert video to H.264 for compatibility."""
    if output_path is None:
        output_path = input_path.with_stem(f"{input_path.stem}_h264")
    
    args = [
        "-i", str(input_path),
        "-c:v", "libx264",
        "-preset", preset,
        "-crf", str(crf),
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_path),
    ]
    
    await run_ffmpeg(args, timeout=600)
    logger.info(f"Converted to H.264: {output_path}")
    return output_path


async def detect_scenes(
    video_path: Path,
    threshold: float = 0.3,
) -> list[float]:
    """Detect scene changes in video."""
    args = [
        "-i", str(video_path),
        "-filter:v", f"select='gt(scene,{threshold})',showinfo",
        "-f", "null",
        "-",
    ]
    
    result = await run_ffmpeg(args, capture_output=True)
    stderr = result.stderr.decode('utf-8', errors='replace') if result.stderr else ""
    
    # Parse scene timestamps from showinfo output
    scenes = []
    for line in stderr.split("\n"):
        if "pts_time:" in line:
            try:
                pts_part = line.split("pts_time:")[1].split()[0]
                scenes.append(float(pts_part))
            except (IndexError, ValueError):
                continue
    
    return scenes


async def generate_thumbnail(
    video_path: Path,
    output_path: Path | None = None,
    timestamp: float = 1.0,
    width: int = 320,
) -> Path:
    """Generate thumbnail from video at timestamp."""
    if output_path is None:
        output_path = video_path.with_suffix(".jpg")
    
    args = [
        "-i", str(video_path),
        "-ss", str(timestamp),
        "-vframes", "1",
        "-vf", f"scale={width}:-1",
        str(output_path),
    ]
    
    await run_ffmpeg(args)
    logger.info(f"Generated thumbnail: {output_path}")
    return output_path


async def render_vertical_video(
    input_path: Path,
    output_path: Path,
    crop_x: float = 0.5,  # 0.0 to 1.0, center of crop
    crop_width: float = 0.5625,  # 9/16 of height
    captions_path: Path | None = None,
    encoder: str = "auto",
    bitrate: str = "8M",
) -> Path:
    """Render vertical 9:16 video with optional captions."""
    config = get_config()
    
    # Build filter graph
    filters = [
        f"crop=w='ih*{crop_width}':h=ih:x='iw*{crop_x}-ow/2':y=0",
        "scale=1080:1920:force_original_aspect_ratio=decrease",
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black",
    ]
    
    if captions_path and captions_path.exists():
        filters.append(f"subtitles='{captions_path}'")
    
    # Encoder selection
    vcodec_args = []
    if encoder == "auto":
        # Try hardware encoders in order
        for enc in ["h264_nvenc", "h264_amf", "h264_qsv", "libx264"]:
            if await test_encoder(enc):
                vcodec_args = get_encoder_args(enc, bitrate)
                break
    else:
        vcodec_args = get_encoder_args(encoder, bitrate)
    
    args = [
        "-i", str(input_path),
        "-vf", ",".join(filters),
        *vcodec_args,
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_path),
    ]
    
    await run_ffmpeg(args, timeout=600)
    logger.info(f"Rendered vertical video: {output_path}")
    return output_path


async def test_encoder(encoder: str) -> bool:
    """Test if an encoder is available."""
    try:
        args = [
            "-f", "lavfi",
            "-i", "testsrc=duration=1:size=320x240:rate=1",
            "-c:v", encoder,
            "-t", "1",
            "-f", "null",
            "-",
        ]
        await run_ffmpeg(args, timeout=30)
        return True
    except FFmpegError:
        return False


def get_encoder_args(encoder: str, bitrate: str) -> list[str]:
    """Get encoder-specific arguments."""
    encoder_map = {
        "h264_nvenc": ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "23", "-b:v", bitrate],
        "h264_amf": ["-c:v", "h264_amf", "-quality", "balanced", "-b:v", bitrate],
        "h264_qsv": ["-c:v", "h264_qsv", "-preset", "medium", "-b:v", bitrate],
        "libx264": ["-c:v", "libx264", "-preset", "medium", "-crf", "23", "-b:v", bitrate],
    }
    return encoder_map.get(encoder, encoder_map["libx264"])


async def create_ass_captions(
    segments: list[dict],
    output_path: Path,
    style: dict | None = None,
) -> Path:
    """Create ASS subtitle file from transcript segments."""
    default_style = {
        "fontname": "Arial",
        "fontsize": 48,
        "primary_color": "&HFFFFFF",  # White
        "outline_color": "&H000000",  # Black
        "outline": 2,
        "shadow": 1,
        "margin_v": 150,
        "alignment": 2,  # Bottom center
    }
    
    if style:
        default_style.update(style)
    
    ass_header = f"""[Script Info]
Title: ClipForge Captions
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{default_style['fontname']},{default_style['fontsize']},{default_style['primary_color']},{default_style['outline_color']},&H000000,&H000000,0,0,0,0,100,100,0,0,1,{default_style['outline']},{default_style['shadow']},{default_style['alignment']},10,10,{default_style['margin_v']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(ass_header)
        
        for seg in segments:
            start = format_ass_time(seg["start"])
            end = format_ass_time(seg["end"])
            text = seg["text"].strip().replace("\n", "\\N")
            f.write(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}\n")
    
    logger.info(f"Created ASS captions: {output_path}")
    return output_path


def format_ass_time(seconds: float) -> str:
    """Format seconds as ASS time (H:MM:SS.cc)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centiseconds = int((seconds - int(seconds)) * 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"