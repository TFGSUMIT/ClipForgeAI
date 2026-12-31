# ClipForge AI — Technical Architecture

**Version:** 1.0 (Draft)
**Date:** December 11, 2026
**Based on:** Kitty Clips Technical Audit

---

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         CLIPFORGE AI DESKTOP APP                             │
│  ┌─────────────────────┐    ┌─────────────────────┐    ┌─────────────────┐  │
│  │   Tauri 2 / Rust    │    │    React 18 / TS    │    │   Sidecar:      │  │
│  │   (Main Process)    │◄──►│   (Renderer/UI)     │    │   Python FastAPI│  │
│  │                     │    │                     │    │   + Workers     │  │
│  │ • Window mgmt       │    │ • Dashboard         │    │                 │  │
│  │ • System tray       │    │ • Queue             │    │ • Pipeline API  │  │
│  │ • Auto-updater      │    │ • Clip Studio       │    │ • Analysis Svc  │  │
│  │ • File dialogs      │    │ • Editor (embedded) │    │ • Transcription │  │
│  │ • OS integration    │    │ • Settings          │    │ • Render Workers│  │
│  │ • Sidecar spawn     │    │ • Models/Providers  │    │ • Job Queue     │  │
│  └──────────┬───────────┘    └──────────┬──────────┘    └────────┬────────┘  │
│             │                           │                          │          │
│             │        Tauri IPC + HTTP   │                          │          │
│             │        (localhost:8765)   │                          │          │
│             ▼                           ▼                          ▼          │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │                        LOCAL STORAGE & QUEUE                             │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │ │
│  │  │   SQLite    │  │    Redis    │  │   Files     │  │   FFmpeg    │   │ │
│  │  │  (metadata, │  │  (job queue,│  │  (videos,   │  │  (system or │   │ │
│  │  │  clips,     │  │  cache,     │  │  clips,     │  │  bundled)   │   │ │
│  │  │  creators)  │  │  pub/sub)   │  │  transcripts)│  │             │   │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘   │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         CLOUD AI PROVIDERS (User's Own Keys)                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │  OpenRouter │  │   OpenAI    │  │ Anthropic   │  │  ElevenLabs │        │
│  │  (Multi-LLM)│  │  (Whisper,  │  │  (Claude,   │  │   (TTS)     │        │
│  │             │  │   GPT-4o)   │  │   Haiku)    │  │             │        │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                          │
│  │   Groq      │  │   Google    │  │   xAI       │                          │
│  │  (Whisper,  │  │  (Gemini,   │  │  (Grok)     │                          │
│  │   Llama)    │  │   Veo)      │  │             │                          │
│  └─────────────┘  └─────────────┘  └─────────────┘                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Technology Stack

| Layer | Technology | Version | Rationale |
|-------|------------|---------|-----------|
| **Desktop Shell** | Tauri 2 | 2.x | Cross-platform, Rust backend, small binary |
| **Frontend** | React 18 + TypeScript | 18.x / 5.x | Mature ecosystem, type safety |
| **Styling** | Tailwind CSS | 4.x | Utility-first, fast builds |
| **Build Tool** | Vite | 5.x | Fast HMR, optimized production |
| **Backend (Sidecar)** | Python FastAPI | 0.110+ | ML/video ecosystem, async |
| **Task Queue** | Redis + Celery | 7.x / 5.x | Horizontal scaling, reliability |
| **Database** | SQLite (metadata) + Redis (queue) | 3.x / 7.x | Embedded + distributed |
| **Video Processing** | FFmpeg | 7.x+ | Industry standard, hardware encoders |
| **Pose Detection** | MediaPipe Pose | 0.10+ | Apache-2.0, no AGPL risk |
| **Diarization** | pyannote.audio | 3.x | MIT, SoTA speaker segmentation |
| **Transcription** | Cloud APIs (OpenRouter) | — | No local GPU dependency |
| **LLM Scoring** | Cloud APIs (OpenRouter) | — | Latest models, pay-per-use |
| **TTS Dubbing** | ElevenLabs API | — | High-quality multilingual |
| **Scheduler** | Tauri commands + APScheduler | — | Background automation |

---

## 3. Component Architecture

### 3.1 Tauri Main Process (Rust)
```
src-tauri/
├── src/
│   ├── main.rs              # Entry point, window setup
│   ├── sidecar.rs           # Python sidecar lifecycle management
│   ├── ipc.rs               # Tauri commands (invoke from React)
│   ├── tray.rs              # System tray menu
│   ├── updater.rs           # GitHub releases auto-update
│   ├── store.rs             # Persistent key-value (settings, window state)
│   ├── ffmpeg.rs            # FFmpeg detection/validation
│   └── python.rs            # Python environment detection
├── Cargo.toml
└── tauri.conf.json
```

**Key Responsibilities:**
- Spawn/monitor Python sidecar process
- Expose Tauri commands to React: `process_video`, `get_queue`, `export_clips`, `open_editor`, etc.
- Manage system tray, notifications, auto-updates
- Validate FFmpeg installation on startup
- Handle file associations, drag-and-drop

### 3.2 React Renderer (TypeScript)
```
ui/
├── src/
│   ├── main.tsx                 # React entry
│   ├── App.tsx                  # Routing, providers
│   ├── components/              # Shared UI components
│   ├── pages/                   # Route-level pages
│   │   ├── Dashboard.tsx        # Paste URL, generate clips
│   │   ├── Queue.tsx            # Job queue with progress
│   │   ├── ClipStudio.tsx       # Clip library, preview, publish
│   │   ├── Editor.tsx           # Embedded video editor
│   │   ├── Settings.tsx         # All settings panes
│   │   ├── Providers.tsx        # Cloud AI keys, models
│   │   └── Creators.tsx         # Creator profiles, knowledge
│   ├── hooks/                   # Custom React hooks
│   │   ├── useApi.ts            # Typed API client (generated)
│   │   ├── useWebSocket.ts      # Progress subscription
│   │   └── useTauri.ts          # Tauri command wrappers
│   ├── api/                     # Generated from OpenAPI
│   ├── store/                   # Zustand/Redux for UI state
│   ├── types/                   # Shared TypeScript types
│   └── utils/
├── package.json
├── tsconfig.json
├── vite.config.ts
└── tailwind.config.ts
```

### 3.3 Python FastAPI Sidecar
```
python/
├── main.py                      # FastAPI app factory
├── config.py                    # Pydantic settings (TOML + env)
├── database/
│   ├── models.py                # SQLAlchemy models
│   ├── sqlite.py                # SQLite async engine
│   └── redis.py                 # Redis connection pool
├── api/
│   ├── routes/
│   │   ├── jobs.py              # Job CRUD, queue management
│   │   ├── clips.py             # Clip metadata, operations
│   │   ├── videos.py            # Video processing status
│   │   ├── creators.py          # Creator intelligence
│   │   ├── settings.py          # Config management
│   │   ├── providers.py         # Cloud AI keys, model list
│   │   ├── export.py            # Batch export, publish
│   │   └── health.py            # Health checks
│   ├── websocket.py             # Progress broadcasting
│   └── middleware.py            # Auth, logging, errors
├── pipeline/
│   ├── orchestrator.py          # Stage coordination
│   ├── stages/
│   │   ├── download.py          # yt-dlp wrapper
│   │   ├── transcribe.py        # Cloud Whisper
│   │   ├── analyze.py           # Signal extraction + LLM scoring
│   │   ├── track.py             # MediaPipe + pyannote tracking
│   │   ├── render.py            # FFmpeg crop + captions
│   │   ├── metadata.py          # Titles, descriptions, hashtags
│   │   └── export.py            # Final output + publish
│   └── signals/
│       ├── audio.py             # RMS, spikes, bursts, laughter
│       ├── visual.py            # Scene cuts, motion, faces
│       └── engagement.py        # Chat, heatmap
├── workers/
│   ├── celery_app.py            # Celery configuration
│   ├── tasks.py                 # Job tasks (process, render, export)
│   └── beat.py                  # Periodic tasks (watched channels)
├── ai/
│   ├── llm.py                   # OpenRouter client + prompts
│   ├── transcription.py         # Whisper API client
│   ├── diarization.py           # pyannote + speaker ID
│   └── tts.py                   # ElevenLabs client
├── editor/
│   ├── operations.py            # Edit ops: cut, volume, caption, etc.
│   ├── timeline.py              # Non-destructive timeline model
│   └── render.py                # Apply ops → FFmpeg
├── utils/
│   ├── ffmpeg.py                # FFmpeg command builder
│   ├── storage.py               # File management
│   └── logging.py               # Structured logging
└── pyproject.toml
```

---

## 4. Data Flow: Video → Clips

```
USER ACTION (Dashboard)
       │
       ▼
┌────────────────────────────────────────────────────────────────┐
│ TAURI COMMAND: process_video(url, options)                     │
│   → Validates URL, creates job in SQLite                       │
│   → Enqueues Celery task: process_video_task(job_id)           │
└────────────────────────────────────────────────────────────────┘
       │
       ▼
┌────────────────────────────────────────────────────────────────┐
│ WORKER: process_video_task(job_id)                             │
│                                                                │
│  STAGE 1: DOWNLOAD (sources/)                                  │
│  ├─ yt-dlp → data/downloads/{video_id}.mp4                     │
│  ├─ Extract metadata (title, duration, channel)                │
│  ├─ Prefer H.264; convert AV1/VP9/HEVC → H.264 if needed      │
│  └─ Update job status: "downloaded"                            │
│                                                                │
│  STAGE 2: TRANSCRIBE (transcription/)                          │
│  ├─ Extract audio → cloud Whisper (OpenRouter/OpenAI/Groq)    │
│  ├─ Get word-level timestamps + language                      │
│  ├─ Cache transcript: data/transcripts/{video_id}.json        │
│  └─ Update job status: "transcribed"                           │
│                                                                │
│  STAGE 3: ANALYZE (analysis/) — PARALLEL SIGNAL EXTRACTION    │
│  ├─ Audio signals (background): RMS, spikes, bursts, silence→explosion │
│  ├─ Visual signals (background): scene cuts, motion, faces    │
│  ├─ Engagement signals: Twitch chat, YouTube heatmap          │
│  ├─ LLM Scoring: transcript chunks + EVENTS timeline          │
│  │   ├─ Transcript pool candidates                             │
│  │   ├─ Signal-peak pool candidates                            │
│  │   ├─ Fusion scoring (weighted + bonuses)                   │
│  │   ├─ Deduplication (overlap, text, segment)                │
│  │   └─ Rerank (head-to-head)                                 │
│  ├─ Clip candidates → ClipCandidate[] with subscores          │
│  └─ Update job status: "analyzed"                              │
│                                                                │
│  STAGE 4: TRACK & RENDER (tracking/ + render/)                 │
│  ├─ For each candidate (parallel, max 3):                     │
│  │   ├─ MediaPipe Pose: 8fps keypoints                         │
│  │   ├─ pyannote VAD: speech segments                         │
│  │   ├─ Speaker ID: WeSpeaker embeddings                      │
│  │   ├─ TalkNet alternative: pyannote decides speaker target  │
│  │   ├─ Shot detection: FFmpeg scene detect                   │
│  │   ├─ Crop path: speaker-aware, shot-snap, smoothed         │
│  │   ├─ Captions: ASS from word timestamps + style preset     │
│  │   ├─ FFmpeg: single-pass crop + scale + captions + encode  │
│  │   └─ Output: data/clips/{channel}/{title}[{id}]/clip_N.mp4 │
│  ├─ Batched metadata generation (titles, desc, hashtags)      │
│  └─ Update job status: "rendered"                              │
│                                                                │
│  STAGE 5: FINALIZE                                            │
│  ├─ Creator knowledge extraction (background)                 │
│  ├─ Job status: "done"                                        │
│  └─ WebSocket: job complete event                             │
└────────────────────────────────────────────────────────────────┘
       │
       ▼
UI: Real-time progress via WebSocket → ClipStudio shows results
```

---

## 5. Database Schema (SQLite)

```sql
-- Core processing
CREATE TABLE videos (
    video_id      TEXT PRIMARY KEY,
    source_url    TEXT NOT NULL,
    platform      TEXT NOT NULL,          -- youtube, twitch, kick, local
    title         TEXT,
    channel_name  TEXT,
    duration_sec  REAL,
    status        TEXT NOT NULL,          -- queued, downloading, downloaded, transcribed, analyzing, analyzed, rendering, rendered, done, failed
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL,
    error_msg     TEXT
);

CREATE TABLE clips (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id      TEXT NOT NULL REFERENCES videos(video_id),
    start_sec     REAL NOT NULL,
    end_sec       REAL NOT NULL,
    score         INTEGER NOT NULL,       -- 0-100
    hook          TEXT,
    subscores     TEXT,                   -- JSON: {text, visual, reaction, audio, engagement, bonuses}
    file_path     TEXT,
    render_opts   TEXT,                   -- JSON: caption_style, crop_mode, watermark, etc.
    status        TEXT NOT NULL DEFAULT 'rendered',
    exported_at   TEXT,
    published_at  TEXT,
    UNIQUE(video_id, start_sec, end_sec)
);

CREATE TABLE jobs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    type          TEXT NOT NULL,          -- process, render, export, publish
    payload       TEXT NOT NULL,          -- JSON snapshot
    status        TEXT NOT NULL,          -- queued, running, done, failed, cancelled
    video_id      TEXT,
    clip_id       INTEGER,
    celery_task_id TEXT,
    error_msg     TEXT,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);

-- Creator intelligence
CREATE TABLE creators (
    creator_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name  TEXT NOT NULL,
    aliases       TEXT NOT NULL DEFAULT '[]',  -- JSON array
    description   TEXT,                       -- User notes for AI
    learning_enabled INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL
);

CREATE TABLE platform_accounts (
    account_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id           INTEGER NOT NULL REFERENCES creators(creator_id),
    platform             TEXT NOT NULL,      -- youtube, twitch, kick
    platform_account_id  TEXT NOT NULL,
    username             TEXT,
    display_name         TEXT,
    UNIQUE(platform, platform_account_id)
);

CREATE TABLE creator_knowledge (
    knowledge_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id     INTEGER NOT NULL REFERENCES creators(creator_id),
    knowledge_type TEXT NOT NULL,            -- topic, game, series, catchphrase, joke, collaborator, format, life_detail
    information    TEXT NOT NULL,
    confidence     TEXT NOT NULL DEFAULT 'medium',  -- high, medium, low
    source_video   TEXT,
    created_at     TEXT NOT NULL,
    last_used      TEXT,
    times_seen     INTEGER NOT NULL DEFAULT 1,
    last_seen      TEXT,
    last_video     TEXT
);

CREATE TABLE creator_events (
    event_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id      INTEGER NOT NULL REFERENCES creators(creator_id),
    event_name      TEXT NOT NULL,
    description     TEXT,
    status          TEXT NOT NULL DEFAULT 'announced',  -- announced, in_progress, completed, stale
    detected_date   TEXT NOT NULL,
    completed_date  TEXT,
    source_video    TEXT
);

CREATE TABLE clip_feedback (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id    INTEGER,
    clip_id       INTEGER NOT NULL,
    action        TEXT NOT NULL,            -- exported, deleted, rerendered, timestamps_adjusted, captions_edited
    clip_meta     TEXT NOT NULL DEFAULT '{}',  -- JSON snapshot
    created_at    TEXT NOT NULL
);

-- Branding & multilingual
CREATE TABLE branding_profiles (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    config     TEXT NOT NULL DEFAULT '{}',   -- JSON: type, text, font, size, color, opacity, position, image_asset
    created_at TEXT NOT NULL
);

CREATE TABLE creator_terms (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    creator_id INTEGER,                      -- NULL = global
    term       TEXT NOT NULL,
    rule       TEXT NOT NULL DEFAULT 'protect',  -- protect, ignore
    created_at TEXT NOT NULL,
    UNIQUE(creator_id, term)
);

CREATE TABLE translations (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    clip_id        INTEGER NOT NULL REFERENCES clips(id),
    language       TEXT NOT NULL,            -- ISO 639-1
    caption_lines  TEXT NOT NULL,            -- JSON: translated lines
    edited         INTEGER NOT NULL DEFAULT 0,  -- Human reviewed
    created_at     TEXT NOT NULL,
    updated_at     TEXT NOT NULL,
    UNIQUE(clip_id, language)
);

-- Queue management (Redis handles queue; this is for persistence/history)
CREATE TABLE queue_state (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
```

---

## 6. Job Queue Architecture (Redis + Celery)

### 6.1 Queue Design
```
┌─────────────────────────────────────────────────────────────────┐
│                    REDIS QUEUES                                  │
├─────────────────────────────────────────────────────────────────┤
│  clips:process    → Video processing (download → render)        │
│  clips:render     → Single clip re-render (edited)              │
│  clips:export     → Batch export                                │
│  clips:publish    → YouTube/TikTok upload                       │
│  clips:automation → Watched channel polling                     │
│  clips:priority   → High-priority (user-initiated re-render)    │
└─────────────────────────────────────────────────────────────────┘
```

### 6.2 Worker Configuration
```python
# celery_app.py
app = Celery('clipforge')
app.conf.update(
    task_routes={
        'pipeline.tasks.process_video': {'queue': 'clips:process'},
        'pipeline.tasks.render_clip': {'queue': 'clips:render'},
        'pipeline.tasks.export_batch': {'queue': 'clips:export'},
        'pipeline.tasks.publish_clip': {'queue': 'clips:publish'},
        'automation.tasks.poll_channels': {'queue': 'clips:automation'},
    },
    worker_prefetch_multiplier=1,        # One task per worker at a time
    task_acks_late=True,                 # Ack after completion
    worker_max_tasks_per_child=10,       # Recycle to prevent memory leaks
    task_time_limit=7200,                # 2h max per task
    task_soft_time_limit=6900,           # Graceful shutdown warning
)

# Scale workers per queue:
# clips:process  → 1-2 workers (GPU intensive)
# clips:render   → 3-4 workers (parallel renders)
# clips:export   → 2 workers
# clips:publish  → 1 worker (rate limited)
# clips:automation → 1 worker (periodic)
```

### 6.3 Job Lifecycle
```
QUEUED → CLAIMED (worker picks up) → RUNNING 
    → DOWNLOADING → TRANSCRIBING → ANALYZING → RENDERING → FINALIZING → DONE
    ↓                                                                     
FAILED (retry up to 3x) → DEAD LETTER QUEUE (manual review)
    ↓
CANCELLED (user) → CLEANUP (partial files removed)
```

---

## 7. Cloud AI Provider Abstraction

### 7.1 Provider Interface
```python
# ai/providers/base.py
from abc import ABC, abstractmethod
from typing import AsyncIterator

class LLMProvider(ABC):
    @abstractmethod
    async def generate(self, prompt: str, **kwargs) -> str: ...
    
    @abstractmethod
    async def generate_json(self, prompt: str, schema: dict, **kwargs) -> dict: ...
    
    @abstractmethod
    async def stream(self, prompt: str, **kwargs) -> AsyncIterator[str]: ...

class TranscriptionProvider(ABC):
    @abstractmethod
    async def transcribe(self, audio_path: Path, language: str | None) -> Transcript: ...

class TTSProvider(ABC):
    @abstractmethod
    async def synthesize(self, text: str, voice: str, language: str) -> bytes: ...
```

### 7.2 Provider Implementations
| Provider | Classes | Models |
|----------|---------|--------|
| OpenRouter | `OpenRouterLLM`, `OpenRouterTranscription` | All (Claude, GPT, Gemini, Llama, etc.) |
| OpenAI | `OpenAILLM`, `OpenAITranscription`, `OpenAITTS` | GPT-4o, Whisper, TTS |
| Anthropic | `AnthropicLLM` | Claude 3.5 Sonnet/Haiku |
| Google | `GeminiLLM`, `GeminiTranscription` | Gemini 1.5 Pro/Flash |
| Groq | `GroqLLM`, `GroqTranscription` | Llama 3, Whisper |
| ElevenLabs | `ElevenLabsTTS` | Multilingual v2 |

### 7.3 Configuration (config.toml)
```toml
[ai]
default_llm_provider = "openrouter"
default_transcription_provider = "openrouter"
default_tts_provider = "elevenlabs"

[ai.openrouter]
api_key = "${OPENROUTER_API_KEY}"
base_url = "https://openrouter.ai/api/v1"
app_name = "ClipForge AI"
app_url = "https://clipforge.ai"

[ai.openai]
api_key = "${OPENAI_API_KEY}"

[ai.anthropic]
api_key = "${ANTHROPIC_API_KEY}"

[ai.elevenlabs]
api_key = "${ELEVENLABS_API_KEY}"

[models]
# Clip scoring
scoring_model = "anthropic/claude-3.5-sonnet"
# Translation
translation_model = "google/gemini-1.5-flash"
# AI Edit Chat
edit_model = "openai/gpt-4o"
# Transcription
transcription_model = "whisper-1"  # or "groq/whisper-large-v3"
```

---

## 8. Video Processing Pipeline Details

### 8.1 Signal Extraction (Parallel During Transcription)
```python
# pipeline/signals/audio.py
async def extract_audio_signals(video_path: Path) -> AudioSignals:
    # FFmpeg → numpy arrays
    # 1-second bins, percentile normalized
    return AudioSignals(
        rms=...,           # Loudness envelope
        spikes=...,        # Shout/cheer detection
        bursts=...,        # Laughter/applause clusters
        silence_explosion=...  # Payoff shape
    )

# pipeline/signals/visual.py
async def extract_visual_signals(video_path: Path) -> VisualSignals:
    # FFmpeg scene detect + MediaPipe face metrics
    return VisualSignals(
        scene_cuts=...,    # HSV histogram distance
        motion=...,        # Frame difference
        face_count=...,    # MediaPipe detections
        face_area=...,     # Max face area per bin
        face_delta=...     # Area change (lean-in/zoom)
    )
```

### 8.2 LLM Scoring Prompt (Simplified)
```python
# ai/prompts/score_clips.txt
TRANSCRIPT:
{transcript_chunks}

EVENTS TIMELINE (1-second bins, normalized 0-1):
{audio_excitement}
{visual_activity}
{reaction}
{engagement}

TASK: Score each candidate window 0-100 for viral potential.
Consider: hook strength, payoff, quotability, emotional intensity.
OUTPUT: JSON array of {start, end, score, reason, hook}
```

### 8.3 Tracking & Cropping
```python
# pipeline/track.py
async def track_speaker(video_path: Path, clip_window: ClipWindow, 
                        diarization: DiarizationResult) -> CropPath:
    # 1. MediaPipe Pose at 8fps → keypoints
    # 2. pyannote VAD → speech segments per speaker
    # 3. Speaker ID (WeSpeaker) → main speaker embedding
    # 4. For each frame: target = speaker's head position
    # 5. Shot detection (FFmpeg) → snap crop at cuts
    # 6. Smooth: EMA + dead zone (2%) + max pan (15%/sec)
    # 7. Return: [(timestamp, center_x_normalized), ...]
```

### 8.4 FFmpeg Render (Single Pass)
```python
# utils/ffmpeg.py
def build_render_cmd(
    input_path: Path,
    output_path: Path,
    crop_path: CropPath,
    captions_path: Path | None,
    encoder: str = "auto",
    preset: str = "p5",
    bitrate: str = "8M"
) -> list[str]:
    # Hardware encoder probe result
    vcodec_args = ENCODER_MAP[encoder]
    
    filter_graph = [
        f"crop=w='iw*min(1920/ih\,1080/iw)':h='ih*min(1920/ih\,1080/iw)':x='(iw-ow)/2':y='(ih-oh)/2'",
        f"scale=1080:1920:force_original_aspect_ratio=decrease",
        f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
    ]
    
    if captions_path:
        filter_graph.append(f"subtitles='{captions_path}'")
    
    return [
        "ffmpeg", "-y", "-hwaccel", "auto",
        "-i", str(input_path),
        "-vf", ",".join(filter_graph),
        *vcodec_args,
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_path)
    ]
```

---

## 9. Embedded Video Editor

### 9.1 Editor Architecture (React + Canvas)
```
Editor.tsx
├── Timeline (Canvas/SVG)
│   ├── Video Track (thumbnails + waveform)
│   ├── Caption Track (editable text blocks)
│   ├── Audio Track (volume envelope)
│   └── Overlay Track (animations, watermarks)
├── Preview Panel (video element + caption overlay)
├── Properties Panel (selected clip/layer settings)
├── Caption Editor (inline text, speaker colour, timing)
└── Export Dialog (presets, destination)
```

### 9.2 Edit Operations (Non-Destructive)
```python
# editor/operations.py
@dataclass
class EditOps:
    # Timeline edits
    keep_ranges: list[tuple[float, float]] = field(default_factory=list)  # [(start, end), ...]
    cuts: list[float] = field(default_factory=list)                        # Internal cut points
    
    # Audio
    volume: float = 1.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    mute_segments: list[tuple[float, float]] = field(default_factory=list)
    music_bed: MusicBed | None = None
    
    # Captions
    caption_lines: list[CaptionLine] = field(default_factory=list)  # Overrides burned captions
    caption_style: CaptionStyle | None = None
    speaker_edits: list[SpeakerEdit] = field(default_factory=list)  # Speaker colour overrides
    
    # Visual
    crop_mode: CropMode = "track"      # track, split, fit_blur, center
    crop_override: CropPath | None = None  # Manual crop keyframes
    filters: list[Filter] = field(default_factory=list)
    watermark: WatermarkConfig | None = None
    animations: list[AnimationLayer] = field(default_factory=list)
    
    # Output
    normalize_audio: bool = False
```

### 9.3 Re-render on Export
```python
# editor/render.py
async def render_with_edits(
    source_path: Path,
    output_path: Path,
    ops: EditOps,
    original_crop: CropPath,
    original_captions: Path,
    encoder: str
) -> Path:
    # Build filter graph from ops
    # Apply keep_ranges/cuts → trim filter
    # Apply volume/fades → volume filter
    # Apply caption_lines → new ASS → subtitles filter
    # Apply crop_override or original_crop → crop filter
    # Single FFmpeg pass
```

---

## 10. Frontend-Backend Communication

### 10.1 Tauri Commands (Rust → Python)
```rust
// src-tauri/src/ipc.rs
#[tauri::command]
async fn process_video(url: String, options: ProcessOptions) -> Result<JobId, String> {
    // Validate, create job in SQLite, enqueue Celery task
}

#[tauri::command]
async fn get_queue() -> Result<QueueState, String> {
    // Query Redis + SQLite
}

#[tauri::command]
async fn export_clips(clip_ids: Vec<i64>, preset: ExportPreset, dest: Path) -> Result<ExportResult, String> {
    // Enqueue export task
}

#[tauri::command]
async fn open_editor(clip_id: i64) -> Result<(), String> {
    // Navigate to Editor page with clip_id prop
}
```

### 10.2 HTTP API (React → Python FastAPI)
```typescript
// ui/src/api/generated.ts (from OpenAPI)
export const api = {
  jobs: {
    create: (data: JobIn) => fetch('/jobs', { method: 'POST', body: JSON.stringify(data) }),
    list: () => fetch('/jobs'),
    get: (id: number) => fetch(`/jobs/${id}`),
    retry: (id: number) => fetch(`/jobs/${id}/retry`, { method: 'POST' }),
    cancel: () => fetch('/cancel', { method: 'POST' }),
  },
  clips: {
    list: (videoId: string) => fetch(`/videos/${videoId}/clips`),
    update: (id: number, data: ClipPatch) => fetch(`/clips/${id}`, { method: 'PATCH', ... }),
    render: (id: number, opts: RenderOpts) => fetch(`/clips/${id}/render`, { method: 'POST', ... }),
    export: (id: number, preset: ExportPreset) => fetch(`/clips/${id}/export`, { method: 'POST', ... }),
  },
  // ... creators, settings, providers, export, publish
}
```

### 10.3 WebSocket Progress
```python
# api/websocket.py
class ProgressBroadcaster:
    async def broadcast(self, job_id: int, event: ProgressEvent):
        await self.manager.broadcast(json.dumps({
            "job_id": job_id,
            "stage": event.stage,
            "progress": event.progress,      # 0-1
            "message": event.message,
            "clip": event.clip_num,
            "total_clips": event.total_clips,
        }))
```

```typescript
// ui/src/hooks/useWebSocket.ts
function useJobProgress(jobId: number) {
  const [progress, setProgress] = useState<ProgressEvent>();
  
  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8765/ws?job=${jobId}`);
    ws.onmessage = (e) => setProgress(JSON.parse(e.data));
    return () => ws.close();
  }, [jobId]);
  
  return progress;
}
```

---

## 11. Configuration Management

### 11.1 Config File (config.toml)
```toml
# ClipForge AI Configuration
# Location: %APPDATA%/ClipForge/config.toml (Windows)
#           ~/Library/Application Support/ClipForge/config.toml (macOS)
#           ~/.config/ClipForge/config.toml (Linux)

[app]
data_dir = "{APPDATA}/ClipForge/data"  # Auto-resolved
log_level = "INFO"
check_updates = true

[video]
encoder = "auto"              # auto, nvenc, amf, qsv, cpu
parallel_renders = 3
default_preset = "youtube_shorts"
ffmpeg_path = ""              # Empty = auto-detect in PATH

[tracking]
detector = "mediapipe"        # mediapipe (only option)
sample_fps = 8
shot_detect_threshold = 0.3
max_pan_speed = 0.15          # Fraction of width per second
dead_zone = 0.02              # Fraction of width

[transcription]
provider = "openrouter"       # openrouter, openai, groq
model = "whisper-1"
language = "auto"             # auto or ISO 639-1

[ai]
llm_provider = "openrouter"
scoring_model = "anthropic/claude-3.5-sonnet"
translation_model = "google/gemini-1.5-flash"
edit_model = "openai/gpt-4o"
temperature = 0.4
max_tokens = 4096

[scoring]
weights = { text = 0.30, visual = 0.20, reaction = 0.20, audio = 0.20, engagement = 0.10 }
min_score = 55
max_clips_per_video = 0       # 0 = unlimited
min_duration = 10
max_duration = 60
action_bonus = 10
audience_bonus = 8
creator_context_max = 6
rerank_pool = 8

[clips]
captions = true
vertical = true
outro = false
caption_style = "default"

[queue]
max_concurrent = 1            # Process queue concurrency
prefetch_enabled = true
retry_limit = 3

[publish]
youtube_enabled = false
youtube_client_secret = ""
youtube_daily_limit = 6

[editor]
enabled = true
animation_library = "local"   # local or hyperframes
```

### 11.2 Settings UI Mapping
| Config Section | Settings Page | UI Components |
|----------------|---------------|---------------|
| `[video]` | Settings → Video | Encoder dropdown, parallel renders slider |
| `[tracking]` | Settings → Tracking | Sample FPS, shot sensitivity |
| `[transcription]` | Settings → AI → Transcription | Provider select, model, language |
| `[ai]` | Settings → AI → Models | Provider, model pickers, temperature |
| `[scoring]` | Settings → Scoring | Weight sliders, bonus toggles |
| `[clips]` | Settings → Clips | Caption toggle, duration range |
| `[queue]` | Settings → Queue | Concurrency, prefetch |
| `[publish]` | Settings → Publish | YouTube OAuth, limits |
| `[editor]` | Settings → Editor | Animation source |

---

## 12. Security & Privacy

### 12.1 Data Handling
- **Local-first:** All video files, transcripts, clips stay on user's machine
- **Cloud AI only on opt-in:** User provides own API keys; keys stored in OS keychain (Windows: DPAPI, macOS: Keychain, Linux: libsecret)
- **No telemetry by default:** Opt-in anonymous usage stats
- **No account required:** Fully offline-capable except cloud AI/publishing

### 12.2 API Key Storage
```rust
// src-tauri/src/secrets.rs
use tauri::api::dialog::blocking::FileDialogBuilder;
use keyring::Entry;

fn store_api_key(provider: &str, key: &str) -> Result<(), String> {
    let entry = Entry::new("ClipForge AI", &format!("{provider}_api_key"))?;
    entry.set_password(key).map_err(|e| e.to_string())
}

fn get_api_key(provider: &str) -> Result<String, String> {
    let entry = Entry::new("ClipForge AI", &format!("{provider}_api_key"))?;
    entry.get_password().map_err(|e| e.to_string())
}
```

### 12.3 Network Boundaries
| Component | Network Access |
|-----------|----------------|
| Tauri App | GitHub releases (updates), yt-dlp (video download) |
| Python Sidecar | Cloud AI providers (user-configured), yt-dlp |
| FFmpeg | None (local only) |
| Redis | Localhost only |
| SQLite | Local file only |

---

## 13. Deployment & Distribution

### 13.1 Build Pipeline
```yaml
# .github/workflows/build.yml
name: Build & Release
on:
  push:
    tags: ['v*']

jobs:
  build-windows:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - name: Setup Rust
        uses: dtolnay/rust-toolchain@stable
      - name: Setup Node
        uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - name: Setup Python
        uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - name: Install deps
        run: |
          cd ui && npm ci
          cd ../python && pip install -r requirements.txt
      - name: Build frontend
        run: cd ui && npm run build
      - name: Build Tauri
        run: cargo tauri build --target x86_64-pc-windows-msvc
      - name: Create installer
        run: cargo tauri build --target x86_64-pc-windows-msvc -- --config tauri.conf.json
      - name: Upload artifacts
        uses: actions/upload-artifact@v4

  build-macos:
    runs-on: macos-latest
    # ... similar

  build-linux:
    runs-on: ubuntu-latest
    # ... similar (AppImage, .deb, .rpm)
```

### 13.2 Distribution Channels
| Platform | Format | Channel |
|----------|--------|---------|
| Windows | MSIX / EXE | GitHub Releases, winget, Microsoft Store |
| macOS | DMG / .app | GitHub Releases, Homebrew |
| Linux | AppImage / Flatpak / .deb | GitHub Releases, Flathub |

### 13.3 Auto-Update
```rust
// src-tauri/src/updater.rs
use tauri::updater::Builder;

pub async fn check_updates(app: &tauri::AppHandle) -> Result<(), Box<dyn Error>> {
    let updater = Builder::new()
        .target("https://github.com/ClipForge/ClipForgeAI/releases/latest")
        .build(app)?;
    
    if let Some(update) = updater.check().await? {
        if update.is_update_available() {
            // Notify user, download in background
            update.download_and_install(|_| {}, || {}).await?;
        }
    }
    Ok(())
}
```

---

## 14. Testing Strategy

| Layer | Tool | Coverage Target |
|-------|------|-----------------|
| Rust (Tauri) | `cargo test` | 80% |
| Python (FastAPI) | `pytest` + `pytest-asyncio` | 85% |
| React | `vitest` + `react-testing-library` | 70% |
| E2E | `playwright` | Critical paths |
| Integration | Custom | Pipeline stages |

### 14.1 Key Test Scenarios
- Video download → transcribe → analyze → render → export (full pipeline)
- Job queue: pause, reorder, retry, cancel
- Caption edit → re-render → verify sync
- Multi-language translation review → export
- YouTube OAuth → upload → schedule
- Creator knowledge extraction → scoring bonus
- Hardware encoder detection fallback chain

---

## 15. Performance Targets

| Metric | Target | Notes |
|--------|--------|-------|
| App startup (cold) | < 3s | Tauri + sidecar spawn |
| Video download (1hr @ 1080p) | < 5 min | Depends on bandwidth |
| Transcription (1hr) | < 3 min | Cloud Whisper ~20x realtime |
| Analysis (1hr) | < 5 min | Parallel signals + LLM scoring |
| Render per clip (60s) | < 30s | NVENC ~2x realtime |
| Full pipeline (2hr stream → 50 clips) | < 30 min | End-to-end |
| RAM usage (idle) | < 500 MB | Tauri + Python sidecar |
| RAM usage (processing) | < 4 GB | With parallel renders |
| Binary size (Windows) | < 150 MB | Tauri + Python + FFmpeg |

---

## 16. Future Extensibility

### 16.1 Plugin System (v2)
```typescript
// Plugin manifest
interface ClipForgePlugin {
  name: string;
  version: string;
  type: 'detector' | 'scorer' | 'editor' | 'publisher';
  entry: string;  // WASM or JS module
  permissions: string[];
}
```

### 16.2 Sports/Gaming Modules
- Separate Python packages: `clipforge-sports`, `clipforge-gaming`
- Load dynamically via plugin system
- Sport-specific: score OCR, ball tracking, moment windows

### 16.3 Remote Rendering
- WebRTC-based render farm
- User's spare GPU machines
- Encrypted stream, signed results

---

*End of Architecture Document*