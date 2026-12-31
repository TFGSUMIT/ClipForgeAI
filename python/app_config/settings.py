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
    """Transcription configuration - LOCAL only, no API keys needed."""
    provider: str = "local"  # local, openai, groq, openrouter
    model: str = "large-v3-turbo"
    language: str = "auto"
    device: str = "cuda"  # cuda, cpu
    compute_type: str = "float16"  # float16, int8, int8_float16

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_TRANSCRIPTION_")


class AIConfig(BaseSettings):
    """AI/LLM configuration - uses local Ollama Nemotron."""
    llm_provider: str = "ollama"  # ollama, openrouter, openai, anthropic
    scoring_model: str = "nemotron3-ultra"  # Model name in Ollama
    translation_model: str = "nemotron3-ultra"
    edit_model: str = "nemotron3-ultra"
    temperature: float = 0.4
    max_tokens: int = 4096
    ollama_base_url: str = "http://localhost:11434"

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
    min_duration: int = 15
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
    instagram_enabled: bool = False
    instagram_user_id: str = ""
    instagram_access_token: str = ""
    tiktok_enabled: bool = False
    tiktok_access_token: str = ""

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_PUBLISH_")


class EditorConfig(BaseSettings):
    """Editor configuration."""
    enabled: bool = True
    animation_library: str = "local"

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_EDITOR_")


class ContentRewardsConfig(BaseSettings):
    """Content rewards / trending topics configuration."""
    enabled: bool = True
    check_interval_hours: int = 6
    min_views_threshold: int = 10000
    keywords: list[str] = Field(default_factory=lambda: [
        "viral", "trending", "fyp", "shorts", "reels", "viral video",
        "how to", "tutorial", "tips", "hack", "secret", "mistake"
    ])

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_REWARDS_")


class StorageConfig(BaseSettings):
    """Storage management - auto cleanup after upload."""
    auto_delete_after_upload: bool = True
    keep_source_days: int = 1
    keep_clips_days: int = 7
    max_storage_gb: float = 50.0

    model_config = SettingsConfigDict(env_prefix="CLIPFORGE_STORAGE_")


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
    rewards: ContentRewardsConfig = Field(default_factory=ContentRewardsConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)

    model_config = SettingsConfigDict(
        env_prefix="CLIPFORGE_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    @field_validator("data_dir", mode="before")
    @classmethod
    def resolve_data_dir(cls, v: str) -> str:
        if not v:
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
                "host": self.host,
                "port": self.port,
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
            "rewards": self.rewards.model_dump(),
            "storage": self.storage.model_dump(),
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