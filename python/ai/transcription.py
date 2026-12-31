"""Transcription provider abstraction and implementations"""
from __future__ import annotations

import abc
import asyncio
import logging
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator, Optional

import httpx

from app_config import get_config

logger = logging.getLogger(__name__)


@dataclass
class TranscriptSegment:
    """A single transcript segment with word-level timestamps."""
    id: int
    start: float
    end: float
    text: str
    words: list[dict] | None = None
    language: str | None = None


@dataclass
class Transcript:
    """Complete transcript with metadata."""
    video_id: str
    language: str
    duration: float
    segments: list[TranscriptSegment]
    raw_response: dict | None = None
    
    def to_dict(self) -> dict:
        return {
            "video_id": self.video_id,
            "language": self.language,
            "duration": self.duration,
            "segments": [
                {
                    "id": s.id,
                    "start": s.start,
                    "end": s.end,
                    "text": s.text,
                    "words": s.words,
                }
                for s in self.segments
            ],
            "raw_response": self.raw_response,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> Transcript:
        segments = [
            TranscriptSegment(
                id=s["id"],
                start=s["start"],
                end=s["end"],
                text=s["text"],
                words=s.get("words"),
            )
            for s in data["segments"]
        ]
        return cls(
            video_id=data["video_id"],
            language=data["language"],
            duration=data["duration"],
            segments=segments,
            raw_response=data.get("raw_response"),
        )


class TranscriptionProvider(abc.ABC):
    """Abstract base class for transcription providers."""
    
    @abc.abstractmethod
    async def transcribe(
        self,
        audio_path: Path,
        language: str | None = None,
        prompt: str | None = None,
    ) -> Transcript:
        """Transcribe audio file to text with timestamps."""
        pass
    
    @abc.abstractmethod
    async def transcribe_streaming(
        self,
        audio_path: Path,
        language: str | None = None,
    ) -> AsyncIterator[TranscriptSegment]:
        """Stream transcription results as they arrive."""
        pass
    
    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Provider name."""
        pass
    
    @property
    @abc.abstractmethod
    def supports_word_timestamps(self) -> bool:
        """Whether provider supports word-level timestamps."""
        pass
    
    @property
    @abc.abstractmethod
    def max_file_size_mb(self) -> int:
        """Maximum file size in MB."""
        pass


class OpenAITranscription(TranscriptionProvider):
    """OpenAI Whisper API transcription."""
    
    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or "https://api.openai.com/v1"
        self._client: httpx.AsyncClient | None = None
        
        if not self.api_key:
            raise ValueError("OpenAI API key not configured")
    
    @property
    def name(self) -> str:
        return "openai"
    
    @property
    def supports_word_timestamps(self) -> bool:
        return True
    
    @property
    def max_file_size_mb(self) -> int:
        return 25  # OpenAI limit
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=300.0,
            )
        return self._client
    
    async def transcribe(
        self,
        audio_path: Path,
        language: str | None = None,
        prompt: str | None = None,
    ) -> Transcript:
        client = await self._get_client()
        
        # Prepare form data
        with open(audio_path, "rb") as f:
            files = {"file": (audio_path.name, f, "audio/mpeg")}
            data = {
                "model": "whisper-1",
                "response_format": "verbose_json",
                "timestamp_granularities[]": ["word", "segment"],
            }
            if language:
                data["language"] = language
            if prompt:
                data["prompt"] = prompt
            
            response = await client.post("/audio/transcriptions", files=files, data=data)
            response.raise_for_status()
            result = response.json()
        
        return self._parse_openai_response(result, audio_path.stem)
    
    async def transcribe_streaming(
        self,
        audio_path: Path,
        language: str | None = None,
    ) -> AsyncIterator[TranscriptSegment]:
        # OpenAI doesn't support streaming, yield all at once
        transcript = await self.transcribe(audio_path, language)
        for segment in transcript.segments:
            yield segment
    
    def _parse_openai_response(self, response: dict, video_id: str) -> Transcript:
        segments = []
        for i, seg in enumerate(response.get("segments", [])):
            words = seg.get("words", [])
            # Convert words format
            word_list = [
                {
                    "word": w["word"],
                    "start": w["start"],
                    "end": w["end"],
                    "probability": w.get("probability", 1.0),
                }
                for w in words
            ]
            segments.append(TranscriptSegment(
                id=i,
                start=seg["start"],
                end=seg["end"],
                text=seg["text"].strip(),
                words=word_list if word_list else None,
            ))
        
        return Transcript(
            video_id=video_id,
            language=response.get("language", "en"),
            duration=segments[-1].end if segments else 0,
            segments=segments,
            raw_response=response,
        )
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None


class GroqTranscription(TranscriptionProvider):
    """Groq Whisper API transcription (faster, larger file limit)."""
    
    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.base_url = base_url or "https://api.groq.com/openai/v1"
        self._client: httpx.AsyncClient | None = None
        
        if not self.api_key:
            raise ValueError("Groq API key not configured")
    
    @property
    def name(self) -> str:
        return "groq"
    
    @property
    def supports_word_timestamps(self) -> bool:
        return True
    
    @property
    def max_file_size_mb(self) -> int:
        return 100  # Groq limit
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=300.0,
            )
        return self._client
    
    async def transcribe(
        self,
        audio_path: Path,
        language: str | None = None,
        prompt: str | None = None,
    ) -> Transcript:
        client = await self._get_client()
        
        with open(audio_path, "rb") as f:
            files = {"file": (audio_path.name, f, "audio/mpeg")}
            data = {
                "model": "whisper-large-v3-turbo",
                "response_format": "verbose_json",
                "timestamp_granularities[]": ["word", "segment"],
            }
            if language:
                data["language"] = language
            if prompt:
                data["prompt"] = prompt
            
            response = await client.post("/audio/transcriptions", files=files, data=data)
            response.raise_for_status()
            result = response.json()
        
        return self._parse_groq_response(result, audio_path.stem)
    
    async def transcribe_streaming(
        self,
        audio_path: Path,
        language: str | None = None,
    ) -> AsyncIterator[TranscriptSegment]:
        transcript = await self.transcribe(audio_path, language)
        for segment in transcript.segments:
            yield segment
    
    def _parse_groq_response(self, response: dict, video_id: str) -> Transcript:
        # Groq uses same format as OpenAI
        segments = []
        for i, seg in enumerate(response.get("segments", [])):
            words = seg.get("words", [])
            word_list = [
                {
                    "word": w["word"],
                    "start": w["start"],
                    "end": w["end"],
                    "probability": w.get("probability", 1.0),
                }
                for w in words
            ]
            segments.append(TranscriptSegment(
                id=i,
                start=seg["start"],
                end=seg["end"],
                text=seg["text"].strip(),
                words=word_list if word_list else None,
            ))
        
        return Transcript(
            video_id=video_id,
            language=response.get("language", "en"),
            duration=segments[-1].end if segments else 0,
            segments=segments,
            raw_response=response,
        )
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None


class OpenRouterTranscription(TranscriptionProvider):
    """OpenRouter Whisper API transcription (multi-provider)."""
    
    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self.base_url = base_url or "https://openrouter.ai/api/v1"
        self._client: httpx.AsyncClient | None = None
        
        if not self.api_key:
            raise ValueError("OpenRouter API key not configured")
    
    @property
    def name(self) -> str:
        return "openrouter"
    
    @property
    def supports_word_timestamps(self) -> bool:
        return True
    
    @property
    def max_file_size_mb(self) -> int:
        return 25  # Depends on underlying provider
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "HTTP-Referer": "https://clipforge.ai",
                    "X-Title": "ClipForge AI",
                },
                timeout=300.0,
            )
        return self._client
    
    async def transcribe(
        self,
        audio_path: Path,
        language: str | None = None,
        prompt: str | None = None,
    ) -> Transcript:
        client = await self._get_client()
        
        with open(audio_path, "rb") as f:
            files = {"file": (audio_path.name, f, "audio/mpeg")}
            data = {
                "model": "openai/whisper-large-v3-turbo",
                "response_format": "verbose_json",
                "timestamp_granularities[]": ["word", "segment"],
            }
            if language:
                data["language"] = language
            if prompt:
                data["prompt"] = prompt
            
            response = await client.post("/audio/transcriptions", files=files, data=data)
            response.raise_for_status()
            result = response.json()
        
        return self._parse_openrouter_response(result, audio_path.stem)
    
    async def transcribe_streaming(
        self,
        audio_path: Path,
        language: str | None = None,
    ) -> AsyncIterator[TranscriptSegment]:
        transcript = await self.transcribe(audio_path, language)
        for segment in transcript.segments:
            yield segment
    
    def _parse_openrouter_response(self, response: dict, video_id: str) -> Transcript:
        segments = []
        for i, seg in enumerate(response.get("segments", [])):
            words = seg.get("words", [])
            word_list = [
                {
                    "word": w["word"],
                    "start": w["start"],
                    "end": w["end"],
                    "probability": w.get("probability", 1.0),
                }
                for w in words
            ]
            segments.append(TranscriptSegment(
                id=i,
                start=seg["start"],
                end=seg["end"],
                text=seg["text"].strip(),
                words=word_list if word_list else None,
            ))
        
        return Transcript(
            video_id=video_id,
            language=response.get("language", "en"),
            duration=segments[-1].end if segments else 0,
            segments=segments,
            raw_response=response,
        )
    
    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None


class LocalWhisperTranscription(TranscriptionProvider):
    """Local faster-whisper transcription (runs on NVIDIA GPU)."""
    
    def __init__(self, model: str | None = None, device: str = "cuda", compute_type: str = "float16"):
        self.model_name = model or "large-v3-turbo"
        self.device = device
        self.compute_type = compute_type
        self._model = None
    
    @property
    def name(self) -> str:
        return "local-whisper"
    
    @property
    def supports_word_timestamps(self) -> bool:
        return True
    
    @property
    def max_file_size_mb(self) -> int:
        return 1000  # No practical limit for local
    
    def _load_model(self):
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError:
                raise RuntimeError("faster-whisper not installed. Run: pip install faster-whisper")
            
            logger.info(f"Loading faster-whisper model: {self.model_name} on {self.device}")
            self._model = WhisperModel(
                self.model_name,
                device=self.device,
                compute_type=self.compute_type,
            )
    
    async def transcribe(
        self,
        audio_path: Path,
        language: str | None = None,
        prompt: str | None = None,
    ) -> Transcript:
        self._load_model()
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._transcribe_sync, audio_path, language, prompt)
    
    def _transcribe_sync(self, audio_path: Path, language: str | None, prompt: str | None) -> Transcript:
        segments, info = self._model.transcribe(
            str(audio_path),
            language=language,
            initial_prompt=prompt,
            word_timestamps=True,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
        )
        
        segments = []
        for i, seg in enumerate(segments):
            words = seg.words if hasattr(seg, 'words') and seg.words else []
            word_list = [
                {
                    "word": w.word,
                    "start": w.start,
                    "end": w.end,
                    "probability": w.probability,
                }
                for w in words
            ] if words else None
            
            segments.append(TranscriptSegment(
                id=i,
                start=seg.start,
                end=seg.end,
                text=seg.text.strip(),
                words=word_list,
                language=info.language,
            ))
        
        return Transcript(
            video_id=audio_path.stem,
            language=info.language,
            duration=segments[-1].end if segments else 0,
            segments=segments,
        )
    
    async def transcribe_streaming(
        self,
        audio_path: Path,
        language: str | None = None,
    ) -> AsyncIterator[TranscriptSegment]:
        transcript = await self.transcribe(audio_path, language)
        for segment in transcript.segments:
            yield segment

    @property
    def max_file_size_mb(self) -> int:
        return 1000  # No practical limit for local
    
    async def close(self):
        pass


async def transcribe_with_fallback(
    audio_path: Path,
    language: str | None = None,
    prompt: str | None = None,
) -> Transcript:
    """Try multiple providers in order of preference."""
    config = get_config()
    providers = [config.transcription.provider]
    
    # Add fallbacks
    if config.transcription.provider != "groq":
        providers.append("groq")
    if config.transcription.provider != "openai":
        providers.append("openai")
    if config.transcription.provider != "openrouter":
        providers.append("openrouter")
    
    last_error = None
    for provider_name in providers:
        try:
            provider = get_transcription_provider(provider_name)
            logger.info(f"Attempting transcription with {provider_name}")
            return await provider.transcribe(audio_path, language, prompt)
        except Exception as e:
            logger.warning(f"Transcription failed with {provider_name}: {e}")
            last_error = e
            continue
    
    raise RuntimeError(f"All transcription providers failed. Last error: {last_error}")


def get_transcription_provider(provider: str | None = None) -> TranscriptionProvider:
    """Factory function to get transcription provider."""
    config = get_config()
    provider = provider or config.transcription.provider
    
    if provider == "openai":
        return OpenAITranscription()
    elif provider == "groq":
        return GroqTranscription()
    elif provider == "openrouter":
        return OpenRouterTranscription()
    elif provider == "local":
        return LocalWhisperTranscription()
    else:
        raise ValueError(f"Unknown transcription provider: {provider}")