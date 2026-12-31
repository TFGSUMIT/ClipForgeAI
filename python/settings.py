"""Configuration management for ClipForge AI Python backend."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
import tomli
import tomli_w


class VideoConfig(BaseSettings):
    """Video processing configuration."""
    encoder: str = "auto"
    parallel_renders: int = 3
    default_preset: str = "youtube_shorts"
    ffmpeg_path: str = ""

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_VIDEO_")


class TrackingConfig(BaseSettings):
    """Speaker tracking configuration."""
    detector: str = "mediapipe"
    sample_fps: int = 8
    shot_detect_threshold: float = 0.3
    max_pan_speed: float = 0.15
    dead_zone: float = 0.02

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_TRACKING_")


class TranscriptionConfig(BaseSettings):
    """Transcription configuration."""
    provider: str = "openrouter"
    model: str = "whisper-1"
    language: str = "auto"

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_TRANSCRIPTION_")


class AIConfig(BaseSettings):
    """AI/LLM configuration."""
    llm_provider: str = "openrouter"
    scoring_model: str = "anthropic/claude-3.5-sonnet"
    translation_model: str = "google/gemini-1.5-flash"
    edit_model: str = "openai/gpt-4o"
    temperature: float = 0.4
    max_tokens: int = 4096

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_AI_")


class ScoringConfig(BaseSettings):
    """Clip scoring configuration."""
    weights_text: float = 0.30
    weights_visual: float = 0.20
    weights_reaction: float = 0.20
    weights_audio: float = 0.20
    weights_engagement: float = 0.10
    min_score: int = 55
    max_clips_per_video: int = 0
    min_duration: int = 10
    max_duration: int = 60
    action_bonus: int = 10
    audience_bonus: int = 8
    creator_context_max: int = 6
    rerank_pool: int = 8

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_SCORING_")


class ClipsConfig(BaseSettings):
    """Clips output configuration."""
    captions: bool = True
    vertical: bool = True
    outro: bool = False
    caption_style: str = "default"

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_CLIPS_")


class QueueConfig(BaseSettings):
    """Job queue configuration."""
    max_concurrent: int = 1
    prefetch_enabled: bool = True
    retry_limit: int = 3

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_QUEUE_")


class PublishConfig(BaseSettings):
    """Publishing configuration."""
    youtube_enabled: bool = False
    youtube_client_secret: str = ""
    youtube_daily_limit: int = 6

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_PUBLISH_")


class EditorConfig(BaseSettings):
    """Editor configuration."""
    enabled: bool = True
    animation_library: str = "local"

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_EDITOR_")


class AppConfig(BaseSettings):
    """Main application configuration."""
    data_dir: str = ""
    log_level: str = "INFO"
    check_updates: bool = True
    host: str = "127.0.0.1"
    port: int = 8765

    # Nested configs
    video: VideoConfig = Field(default_factory=VideoConfig)
    tracking: TrackingConfig = Field(default_factory=TrackingConfig)
    transcription: TranscriptionConfig = Field(default_factory=TranscriptionConfig)
    ai: AIConfig = Field(default_factory=AIConfig)
    scoring: ScoringConfig = Field(default_factory=ScoringConfig)
    clips: ClipsConfig = Field(default_factory=ClipsConfig)
    queue: QueueConfig = Field(default_factory=QueueConfig)
    publish: PublishConfig = Field(default_factory=PublishConfig)
    editor: EditorConfig = Field(default_factory=EditorConfig)

    model_config = SettingsConfigDict(
        env_prefix="CLIPFORGE_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    @field_validator("data_dir", mode="before")
    @classmethod
    def resolve_data_dir(cls, v: str) -> str:
        if not v:
            # Default to APPDATA/ClipForge/data on Windows, ~/.config/ClipForge/data on Unix
            if os.name == "nt":
                base = os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
            else:
                base = os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))
            return str(Path(base) / "ClipForge" / "data")
        return str(Path(v).expanduser().resolve())

    def to_toml_dict(self) -> dict[str, Any]:
        """Convert config to TOML-compatible dictionary."""
        return {
            "app": {
                "data_dir": self.data_dir,
                "log_level": self.log_level,
                "check_updates": self.check_updates,
            },
            "video": self.video.model_dump(),
            "tracking": self.tracking.model_dump(),
            "transcription": self.transcription.model_dump(),
            "ai": self.ai.model_dump(),
            "scoring": self.scoring.model_dump(),
            "clips": self.clips.model_dump(),
            "queue": self.queue.model_dump(),
            "publish": self.publish.model_dump(),
            "editor": self.editor.model_dump(),
        }

    @classmethod
    def from_toml_file(cls, path: Path) -> AppConfig:
        """Load configuration from TOML file."""
        if not path.exists():
            return cls()

        with path.open("rb") as f:
            data = tomli.load(f)

        # Flatten nested sections for pydantic-settings
        flat = {}
        for section, values in data.items():
            if isinstance(values, dict):
                for key, value in values.items():
                    flat[f"{section}__{key}"] = value
            else:
                flat[section] = values

        return cls(**flat)

    def save_to_toml(self, path: Path) -> None:
        """Save configuration to TOML file."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as f:
            tomli_w.dump(self.to_toml_dict(), f)


# Global config instance
_config: AppConfig | None = None
_config_path: Path | None = None


def get_config() -> AppConfig:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = load_config()
    return _config


def load_config(config_path: Path | None = None) -> AppConfig:
    """Load configuration from file and environment."""
    global _config, _config_path

    if config_path is None:
        # Default config location
        if os.name == "nt":
            base = os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
        else:
            base = os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))
        config_path = Path(base) / "ClipForge" / "config.toml"

    _config_path = config_path
    _config = AppConfig.from_toml_file(config_path)
    return _config


def save_config(config: AppConfig | None = None) -> None:
    """Save configuration to file."""
    global _config, _config_path
    if config is not None:
        _config = config
    if _config is not None and _config_path is not None:
        _config.save_to_toml(_config_path)


def get_config_path() -> Path:
    """Get the configuration file path."""
    global _config_path
    if _config_path is None:
        if os.name == "nt":
            base = os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
        else:
            base = os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))
        _config_path = Path(base) / "ClipForge" / "config.toml"
    return _config_path