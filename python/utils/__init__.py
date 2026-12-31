"""Utils package for ClipForge AI"""
from utils.logging import setup_logging, get_logger
from utils.ffmpeg import (
    extract_audio,
    get_video_info,
    get_video_duration,
    get_audio_duration,
    split_audio,
    convert_to_h264,
    detect_scenes,
    generate_thumbnail,
    render_vertical_video,
    create_ass_captions,
    FFmpegError,
)

__all__ = [
    "setup_logging",
    "get_logger",
    "extract_audio",
    "get_video_info",
    "get_video_duration",
    "get_audio_duration",
    "split_audio",
    "convert_to_h264",
    "detect_scenes",
    "generate_thumbnail",
    "render_vertical_video",
    "create_ass_captions",
    "FFmpegError",
]