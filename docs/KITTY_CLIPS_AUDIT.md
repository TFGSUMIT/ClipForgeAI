# Kitty Clips Repository — Technical Audit Report

**Repository:** `C:\Users\sumit\Downloads\clips-studio-main\clips-studio-main`
**Audit Date:** December 11, 2026
**Auditor:** OpenCode AI Agent

---

## 1. Executive Summary

Kitty Clips (formerly Clips Studio) is a **local-first, open-source AI video clipping application** for Windows that transforms long-form content (YouTube videos, Twitch/Kick VODs, local files) into vertical Shorts/Reels/TikToks with automated clip selection, speaker tracking, captioning, and publishing. It is licensed under **Apache-2.0** but bundles several copyleft components (AGPL-3.0, GPL-3.0) that impose redistribution obligations.

The application architecture consists of:
- **Python FastAPI backend** (`server/`) — pipeline orchestration, AI inference, video processing, job queue
- **Electron + React + TypeScript frontend** (`ui/`) — desktop dashboard, editor, settings
- **SQLite database** (`core/state.py`) — persistent state, job queue, creator knowledge
- **FFmpeg** — all video encoding/decoding/rendering
- **Ollama** — local LLM inference (Gemma models by default)
- **Optional cloud AI** — OpenRouter, OpenAI, Anthropic, Gemini, xAI on user's own keys

---

## 2. Complete Directory & File Structure

```
clips-studio-main/
├── main.py                     # CLI entry: process, serve, models, status, channels
├── config/
│   ├── settings.yaml           # Main configuration (quick-setup + advanced)
│   ├── prompts/                # LLM prompt templates (9 files)
│   ├── gaming.yaml             # Game-specific highlight definitions
│   └── sports.yaml             # Sports moment definitions
├── core/                       # Shared backend infrastructure
│   ├── pipeline.py             # End-to-end video processing orchestration
│   ├── state.py                # SQLite schema + all queries
│   ├── models.py               # Dataclasses shared between stages
│   ├── progress.py             # Stage events → WebSocket
│   ├── cancel.py               # Cooperative cancellation flags
│   ├── modes.py                # Vertical Live, Gaming, Sports switches
│   ├── preflight.py            # Setup/health checks
│   ├── binaries.py             # Bundled FFmpeg, Ollama, model weights
│   ├── queue.py                # Queue manager: order, pause, retry, estimate
│   ├── prefetch.py             # Download-ahead for queued jobs
│   ├── housekeeping.py         # Disk reclamation
│   └── paths.py                # Path resolution (data dir, config, cache)
├── sources/                    # Video ingestion per platform
│   ├── dispatch.py             # URL → source module router
│   ├── youtube.py              # yt-dlp download, H.264 selection, heatmap
│   ├── twitch.py               # VOD download + chat replay
│   ├── kick.py                 # VOD download
│   ├── channel_feed.py         # RSS/feed monitoring for watched channels
│   ├── vod_finder.py           # Find VOD from completed livestream
│   └── ytdlp_common.py         # Chunked, resumable download shared by all
├── transcription/
│   ├── transcriber.py          # faster-whisper, word timestamps, GPU/CPU
│   └── cloud.py                # Cloud transcription on user's provider account
├── llm/                        # Swappable model layer
│   ├── base.py                 # LLMBackend interface
│   ├── ollama_backend.py       # Anything Ollama serves
│   ├── registry.py             # Config string → backend instance
│   ├── manager.py              # Install/switch/recommend models
│   ├── spec.py                 # Provider/model spec parsing
│   └── providers/              # Cloud AI on user's own account
├── analysis/                   # Clip detection & scoring engine
│   ├── audio_features.py       # Loudness, spikes, burst density, laughter
│   ├── visual_features.py      # Scene cuts, motion, face metrics
│   ├── hype.py                 # Twitch chat + YouTube heatmap
│   ├── gaming.py               # Gaming stream scoring
│   ├── game_audio.py           # Game sound detection (PANNs)
│   ├── game_text.py            # On-screen text (RapidOCR)
│   ├── game_vision.py          # Vision model reviews candidates
│   ├── chat_moments.py         # Chat reaction analysis
│   ├── panns.py                # PANNs sound tagger
│   ├── voice_turns.py          # Speaker diarization (pyannote + WeSpeaker)
│   ├── intent.py               # User clip direction parsing
│   ├── fusion.py               # Candidate generation, weighted scoring, rerank
│   ├── highlights.py           # LLM transcript scoring + dedup
│   ├── metadata.py             # Titles, descriptions, hashtags
│   ├── clip_edit.py            # AI edit chat → validated operations
│   └── tighten.py              # Silence/filler removal
├── creator/                    # Creator intelligence
│   ├── identity.py             # Channel → profile resolution, merging
│   ├── extractor.py            # Transcript → structured facts/events
│   ├── retrieval.py            # Knowledge → scoring context
│   ├── learning.py             # Preference learning from user actions
│   └── models.py               # Knowledge types, thresholds
├── video/                      # Rendering pipeline
│   ├── tracker.py              # YOLOv8 pose tracking, speaker-aware
│   ├── asd.py                  # TalkNet active-speaker detection
│   ├── framing.py              # Crop-path smoothing, shot logic
│   ├── cuts.py                 # Frame-exact cut detection
│   ├── podcast.py              # Multi-cam shot detection, per-shot framing
│   ├── cropper.py              # 9:16 render (track/split/fit_blur)
│   ├── captions.py             # Word-synced ASS captions
│   ├── cutter.py               # Accurate clip extraction
│   ├── filters.py              # Colour presets and adjustments
│   ├── encoding.py             # Hardware encoder detection/selection
│   ├── export_presets.py       # Export profiles (YouTube, TikTok, etc.)
│   ├── thumbnail.py            # Thumbnail generation
│   ├── mascot_art.py           # Mascot animations
│   ├── outro.py                # End card appending
│   └── hyperframes.py          # HyperFrames animation rendering
├── video_editor/               # Non-destructive clip editing
│   ├── timeline.py             # Edit model
│   ├── cuts.py                 # Trims and internal cuts
│   ├── audio.py                # Volume, fades, mutes, music
│   ├── captions.py             # Caption edits
│   ├── overlay.py              # Hook text
│   ├── watermark.py            # Branding profiles
│   └── export.py               # Final render
├── gaming/                     # Gaming / Reaction layouts
│   ├── detect.py               # Streamer webcam detection
│   ├── panels.py               # Chat boxes, timers to avoid
│   ├── layout.py               # 11 layout definitions
│   ├── compose.py              # FFmpeg render for layout
│   └── run.py                  # Pipeline integration
├── sports/                     # Sports (opt-in)
│   ├── core/                   # Evidence, moments, selection, reels
│   └── soccer/                 # Score box OCR, ball framing
├── longform/                   # 16:9 outputs
│   ├── profiles.py             # short_clips / clips_140 / highlights / edited_stream
│   ├── highlight_select.py     # Best-of selection
│   ├── downtime.py             # Dead-air detection
│   ├── assemble.py             # Multi-segment assembly
│   └── process.py              # Orchestration
├── multilingual/               # Translated publishing (19 languages)
│   ├── languages.py            # Supported languages + voices
│   ├── translate.py            # LLM translation + glossary
│   ├── glossary.py             # Protected terms per creator
│   ├── subtitles.py            # .srt writing
│   ├── burn.py                 # Burned translated captions
│   ├── dub.py                  # TTS dubbing
│   ├── voices.py               # Voice catalogue + auditioning
│   ├── metadata.py             # Translated titles/descriptions
│   └── publish.py              # Export bundles
├── server/                     # Local FastAPI service (127.0.0.1:8765)
│   ├── api.py                  # All HTTP + WebSocket routes
│   ├── jobs.py                 # SQLite-backed worker
│   ├── events.py               # WebSocket broadcasting
│   ├── feedback.py             # In-app bug reports
│   ├── ai_api.py               # Settings → AI configuration
│   ├── automation.py           # Watched channels automation
│   ├── agent.py                # Ask Clips Kitty assistant
│   ├── mcp.py                  # MCP server (stdio)
│   ├── integrations.py         # Streamer tool hand-offs
│   ├── webhooks.py             # Job completion callbacks
│   └── publisher.py            # Upload thread + providers
├── publish/                    # YouTube Data API, WoopSocial, Upload-Post
├── remote_render/              # Second PC renders clips (TLS gateway)
├── third_party/talknet/        # Vendored TalkNet-ASD (MIT)
├── models/                     # Model weights (TalkNet, PANNs, voice)
├── ui/                         # Electron + React desktop app
│   ├── src/main/               # Electron main process
│   └── src/renderer/           # React + TypeScript + Tailwind
├── feedback-relay/             # Cloudflare Worker → GitHub Issues
├── scripts/                    # Build/fetch utilities
├── tests/                      # Pytest + snapshot tests
├── sdk/                        # Plugin SDK (MIT)
├── plugins/                    # Plugin system
├── examples/                   # Example pipelines
├── packaging/                  # Windows installer, winget, MSIX
├── docker-compose.yml          # Containerised engine
├── Dockerfile                  # Engine image
├── pyproject.toml              # Ruff, pytest config
├── requirements.txt            # Pinned Python dependencies
├── clips-studio.spec           # PyInstaller spec
├── ARCHITECTURE.md             # Full system design (70KB)
├── README.md                   # User documentation (56KB)
├── LICENSE                     # Apache-2.0
├── NOTICE                      # Third-party licence inventory (28KB)
└── CHANGELOG.md                # Release history (108KB)
```

---

## 3. Frontend Architecture

### 3.1 Technology Stack
- **Electron 31** — desktop shell
- **React 18.3** — UI framework
- **TypeScript 5.5** — type-safe frontend
- **Vite 5.3** — build tool + dev server
- **Tailwind CSS 4** — styling
- **electron-vite** — Electron + Vite integration
- **electron-builder 24** — Windows installer/MSIX packaging

### 3.2 Process Architecture
```
┌─────────────────────────────────────────────────────────────┐
│ Electron Main Process (ui/src/main/index.ts)               │
│ - Spawns Python backend (api.exe or python main.py serve)  │
│ - Manages window lifecycle, auto-updater, IPC              │
│ - Handles editor launch (separate Clips Kitty Editor exe)  │
└─────────────────────┬───────────────────────────────────────┘
                      │ IPC + HTTP (127.0.0.1:8765)
                      ▼
┌─────────────────────────────────────────────────────────────┐
│ Electron Renderer Process (React App)                      │
│ - Dashboard, Queue, Clips, Editor, Settings, Models, etc.  │
│ - Talks exclusively to local FastAPI via fetch/WebSocket   │
│ - Never touches Python or filesystem directly              │
└─────────────────────────────────────────────────────────────┘
```

### 3.3 Key Frontend Files
| File | Purpose |
|------|---------|
| `ui/src/main/index.ts` | Main process: window, backend spawn, updater, IPC |
| `ui/src/main/editor.ts` | Clips Kitty Editor integration (55KB) |
| `ui/src/preload/index.ts` | Secure IPC bridge (contextBridge) |
| `ui/src/renderer/src/App.tsx` | React app root, routing |
| `ui/src/renderer/src/pages/Dashboard.tsx` | Main landing page: paste URL, generate clips |
| `ui/src/renderer/src/pages/Queue.tsx` | Job queue with pause/reorder/retry |
| `ui/src/renderer/src/pages/ClipStudio.tsx` | Clip library with metadata, preview, publish |
| `ui/src/renderer/src/pages/Editor.tsx` | Video editor integration |
| `ui/src/renderer/src/pages/Settings.tsx` | All settings panes (AI, Export, Publish, etc.) |
| `ui/src/renderer/src/pages/Models.tsx` | Model manager (download/switch Ollama models) |
| `ui/src/renderer/src/components/` | 50+ reusable components |

### 3.4 State Management
- **React Query / SWR pattern** — server state via API calls
- **Local React state** — UI ephemera (modals, form inputs)
- **WebSocket** (`/ws`) — live progress updates during processing
- **Electron Store** — window bounds, last-used paths

### 3.5 Identified Limitations
1. **Windows-only** — Electron build targets Windows (MSIX, AppX); no macOS/Linux builds
2. **Tight coupling to local API** — Renderer assumes `127.0.0.1:8765`; no multi-backend support
3. **No offline-first caching** — Requires backend running for all operations
4. **Editor is separate process** — `Clips Kitty Editor` (AGPL-3.0) launched via IPC, not embedded

---

## 4. Backend Architecture

### 4.1 Technology Stack
- **Python 3.11** — runtime (3.10 and 3.13+ unsupported due to dependency constraints)
- **FastAPI 0.141** — HTTP API framework
- **Uvicorn 0.52** — ASGI server
- **SQLite** — embedded database (via `sqlite3` stdlib)
- **Pydantic 2** — request/response validation

### 4.2 Service Components
| Module | Responsibility |
|--------|----------------|
| `server/api.py` | All 50+ REST endpoints + WebSocket |
| `server/jobs.py` | Background worker (sequential, crash-recoverable) |
| `server/events.py` | WebSocket broadcaster for progress |
| `server/automation.py` | Watched channels: RSS → clip → publish |
| `server/agent.py` | "Ask Clips Kitty" chat assistant |
| `server/mcp.py` | MCP server over stdio for AI agents |
| `server/publisher.py` | YouTube, WoopSocial, Upload-Post uploads |
| `server/webhooks.py` | Job completion callbacks |

### 4.3 API Surface (Key Endpoints)
```
POST   /jobs                      Queue a video (URL or local file)
GET    /jobs                      Queue state
POST   /jobs/batch                Queue multiple videos
PATCH  /jobs/{id}                 Update waiting job settings
DELETE /jobs/{id}                 Drop waiting job
POST   /jobs/{id}/retry           Re-queue failed job
GET    /queue                     Grouped queue + pause + estimate
POST   /queue/pause|resume        Stop/start claiming work
POST   /cancel                    Cancel running job
WS     /ws                        Live stage/progress events
GET    /videos                    Processed videos
GET    /videos/{id}/clips         Clips with metadata + subscores
PATCH  /clips/{id}                Edit title/description/hashtags
GET    /clips/{id}/captions       Caption lines
PUT    /clips/{id}/captions       Save edited captions (re-renders)
POST   /clips/{id}/render         Re-render with new options
POST   /clips/{id}/tighten        Silence/filler removal plan
POST   /clips/{id}/ai-edit        Plain-language edit request
POST   /clips/{id}/export         Export with final filename
POST   /export/batch              Export multiple clips
GET    /settings                  All settings (merged defaults + user)
PATCH  /settings                  Update settings
GET    /models                    Installed Ollama models + recommendations
POST   /models/pull               Download model
POST   /models/remove             Delete model
```

### 4.4 Concurrency Model
- **Single pipeline worker** — one video at a time (GPU bottleneck)
- **Parallel clip rendering** — `video.parallel_renders` (default 3) via `ThreadPoolExecutor`
- **CPU thread pooling** — `_share_the_cpu()` divides cores across workers, holds 2 back
- **Background threads** — signal extraction, hype fetch, game sounds run during transcription
- **Creator learning** — runs in background thread during rendering (doesn't use Ollama)

### 4.5 Identified Limitations
1. **No authentication on API** — binds `127.0.0.1` only by design
2. **Single-worker queue** — cannot process multiple videos concurrently
3. **No horizontal scaling** — SQLite + local FFmpeg + local Ollama = single-machine only
4. **Remote rendering** exists but is separate protocol (TLS gateway + worker)

---

## 5. Programming Languages & Frameworks

| Layer | Language | Key Frameworks |
|-------|----------|----------------|
| Backend | Python 3.11 | FastAPI, Uvicorn, Pydantic, sqlite3 |
| AI/ML | Python | PyTorch, Ultralytics (YOLOv8), faster-whisper, ONNX Runtime |
| Video | Python | OpenCV, FFmpeg (subprocess), PyAV |
| Frontend | TypeScript | React 18, Vite, Tailwind CSS 4 |
| Desktop | TypeScript/JS | Electron 31, electron-vite, electron-builder |
| Build | Python/JS | PyInstaller, npm, Ruff, pytest |

### Version Constraints (from `requirements.txt` & `pyproject.toml`)
```python
# Core AI/Video
yt-dlp>=2026.11.23
faster-whisper>=1.2.1,<2
ultralytics>=8.4.116,<9
opencv-python>=4.14.0.94,<5
rapidocr-onnxruntime>=1.4.4,<1.5
onnxruntime>=1.26,<2
torch==2.13.0 (cu130 for NVIDIA)

# API
fastapi>=0.141.1,<1
uvicorn[standard]>=0.52.4,<1

# Utilities
requests>=2.34.2,<3
psutil>=5.9.8,<6
nvidia-ml-py>=12.575.51,<14
PyYAML>=6.0.3,<7

# Dubbing/Voice
piper-tts>=1.5.0,<1.9
kokoro-onnx==0.6.1
```

### Frontend Dependencies (`ui/package.json`)
```json
{
  "react": "^18.3.1",
  "react-dom": "^18.3.1",
  "electron": "^31.0.0",
  "electron-builder": "^24.13.3",
  "electron-vite": "^2.3.0",
  "tailwindcss": "^4.0.0",
  "typescript": "^5.5.3",
  "vite": "^5.3.3"
}
```

---

## 6. Dependency Versions & Licensing Assessment

### 6.1 Core Dependencies & Licenses
| Package | Version | License | Notes |
|---------|---------|---------|-------|
| **ultralytics (YOLOv8)** | 8.4.116 | **AGPL-3.0** | Pose/face tracking + model weights — **COPYLEFT** |
| **E-BARD detection weights** | — | CC BY 4.0 + **AGPL-3.0** | Basketball ball/hoop/player detection |
| **FFmpeg** | 8.1.2 (gyan.dev) | **GPL-3.0-or-later** | All encoding/decoding — **COPYLEFT** |
| **PyAV (av)** | <19 | BSD-3-Clause | But bundles FFmpeg with libx264/x265 (GPL) |
| **Piper (piper-tts)** | 1.5-1.8 | **GPL-3.0-or-later** | Dubbing voices — **COPYLEFT** |
| **eSpeak NG** | via espeakng-loader | **GPL-3.0-or-later** | Phonemizer backend — **COPYLEFT** |
| **phonemizer** | — | **GPL-3.0** | Text→sounds for built-in voice — **COPYLEFT** |
| **Clips Kitty Editor** | 0.2.12 | **AGPL-3.0-or-later** | Separate process, based on Concat — **COPYLEFT** |
| **TalkNet-ASD** | vendored | MIT | Active speaker detection |
| **PANNs** | adapted | MIT | Game sounds, crowd, whistle |
| **pyannote segmentation** | 3.0 | MIT | Speaker diarization (who talks when) |
| **WeSpeaker** | ResNet34-LM | CC BY 4.0 | Speaker identification |
| **RapidOCR** | 1.4.4 | Apache-2.0 | On-screen text (bundles PaddleOCR models) |
| **faster-whisper** | 1.2.1 | MIT | Transcription |
| **Kokoro-82M** | via kokoro-onnx | Apache-2.0 | Built-in TTS voice |
| **ONNX Runtime** | 1.26+ | MIT | Runs all ONNX models |
| **Ollama** | bundled | MIT | Local LLM runtime |
| **PyTorch** | 2.13.0 | BSD-3-Clause | Tensor runtime |
| **OpenCV** | 4.14 | Apache-2.0 | Frame decoding (videoio plugin = LGPL FFmpeg) |
| **yt-dlp** | 2026.11.23 | Unlicense | Video downloading |
| **FastAPI/Uvicorn** | latest | MIT | API server |
| **Electron** | 31 | MIT | Desktop shell |
| **React** | 18.3 | MIT | UI framework |

### 6.2 Licensing Implications for ClipForge AI
- **Apache-2.0** (Kitty Clips core) — permissive, allows commercial use, modification, redistribution
- **AGPL-3.0** (ultralytics, Editor) — **requires source disclosure if distributed**; ClipForge must either:
  - Not bundle these, or
  - Release ClipForge source under AGPL-3.0, or
  - Replace with MIT/Apache alternatives
- **GPL-3.0** (FFmpeg, Piper, eSpeak, phonemizer) — **requires source disclosure if linked/distributed**; ClipForge using FFmpeg as subprocess is safer but bundling GPL FFmpeg in installer triggers GPL
- **MIT/Apache-2.0/BSD** — safe for proprietary use with attribution

### 6.3 Verdict
**ClipForge AI cannot directly bundle the Kitty Clips installer** without inheriting copyleft obligations. Options:
1. **Re-implement video processing** using FFmpeg as external dependency (user-installed)
2. **Replace YOLOv8** with alternative pose detection (MediaPipe, RTMPose, custom)
3. **Replace TalkNet** with alternative ASD (whisper.cpp VAD, pyannote only)
4. **Build own editor** or integrate existing MIT-licensed editor
5. **Use cloud AI only** for clip scoring (avoid local LLM/Ollama bundling)

---

## 7. AI Model Integrations

### 7.1 Local LLM (Ollama)
- **Backend:** `llm/ollama_backend.py` → `llm/registry.py` → `llm/base.py` (LLMBackend interface)
- **Default model:** `gemma:7b` (8GB VRAM) — configurable via `settings.yaml` → `llm.backend`
- **Model manager:** `llm/manager.py` — install/switch/recommend based on VRAM
- **Context window:** `llm.num_ctx` (default 8192, configurable)
- **Temperature:** `llm.temperature` (default 0.4)

### 7.2 Cloud AI Providers (Opt-in, User's Own Keys)
| Provider | Auth | File | Notes |
|----------|------|------|-------|
| OpenRouter | OAuth PKCE + API key | `llm/providers/openrouter.py` | Recommended; app-attribution headers |
| OpenAI | API key | `llm/providers/openai.py` | Direct API |
| Anthropic | API key | `llm/providers/anthropic.py` | Direct API |
| Gemini | API key | `llm/providers/gemini.py` | Direct API |
| xAI | API key | `llm/providers/xai.py` | Direct API |
| Meta (Llama) | API key | `llm/providers/openai.py` (compat) | OpenAI-compatible |
| Custom OpenAI-compat | API key | `llm/providers/base.py` adapter | Extensible |

**Key files:**
- `llm/providers/catalog.py` — provider registry
- `llm/providers/http.py` — shared HTTP client with retries, error handling
- `llm/providers/keys.py` — credential storage (OS keychain on Linux/mac, DPAPI on Windows)
- `llm/providers/oauth.py` — OpenRouter OAuth flow (localhost callback)

### 7.3 Model Usage by Stage
| Stage | Model | Local/Cloud |
|-------|-------|-------------|
| Clip scoring + titles | Gemma (configurable) | Both |
| Translation | Qwen3 (configurable, separate) | Both |
| AI Edit Chat | Gemma 4 (tool-use capable) | Both |
| Transcription | faster-whisper (Whisper large-v3-turbo) | Local or cloud |
| Active Speaker | TalkNet-ASD (vendored) | Local only |
| Speaker ID | pyannote + WeSpeaker | Local only |
| Game Sounds | PANNs (MobileNetV1) | Local only |
| OCR | RapidOCR (PaddleOCR) | Local only |
| Ball Detection | YOLOv8n (E-BARD weights) | Local only |
| TTS Dubbing | Piper (per-language) | Local only |
| Built-in TTS | Kokoro-82M | Local only |

### 7.4 Identified Limitations
1. **Ollama required for local LLM** — adds ~2GB bundled binary, separate process
2. **No model quantization control** — uses Ollama's defaults
3. **Cloud transcription limited** — only OpenAI/OpenRouter/xAI Whisper endpoints
4. **AI Chat requires tool-capable model** — Gemma 4 only; Gemma 3/7b cannot use tools
5. **No streaming LLM responses** — blocking `generate()` calls

---

## 8. LLM Integrations (Deep Dive)

### 8.1 Prompt Templates (`config/prompts/`)
| File | Purpose |
|------|---------|
| `score_clips.txt` | Score transcript chunks with EVENTS timeline |
| `score_windows.txt` | Score signal-peak windows (non-transcript candidates) |
| `rerank.txt` | Head-to-head comparison of top candidates |
| `metadata.txt` / `metadata_batch.txt` | Titles, descriptions, hashtags |
| `translate_captions.txt` | Caption translation with glossary |
| `translate_metadata.txt` | Title/description translation |
| `extract_knowledge.txt` | Creator fact extraction (2-stage) |
| `edit_clip.txt` | AI edit chat → validated operations |
| `look_at_game.txt` | Vision model reviews gaming candidates |

### 8.2 Clip Scoring Pipeline (`analysis/fusion.py`)
```
1. Signal Extraction (parallel during transcription)
   ├─ Audio: RMS, spikes, burst density, silence→explosion
   ├─ Visual: Scene cuts, motion, face count/area/delta
   └─ Reaction: Fusion of face + motion + audio at same timestamp

2. Candidate Generation (two pools)
   ├─ Transcript Pool: LLM scores chunked transcript + EVENTS timeline
   └─ Signal Pool: Windows exceeding percentile → scored by LLM

3. Fusion Scoring
   final = 0.30·text + 0.20·visual + 0.20·reaction + 0.20·audio + 0.10·engagement
   + additive bonuses: action (10), audience (8), creator_context (6)

4. Deduplication
   ├─ Timestamp overlap >40%
   ├─ Transcript similarity >70%
   └─ Segment reuse >40%

5. Rerank (head-to-head)
   Top N finalists compared in single LLM call → relative ordering

6. Validation
   Snap to sentence boundaries, enforce duration 10-60s
```

### 8.3 Creator Intelligence (`creator/`)
- **Identity resolution** — merges channels across platforms
- **Knowledge extraction** — 2-stage: free-form notes → structured facts
- **Repetition verification** — catchphrases must actually repeat
- **Dormancy** — facts not mentioned decay (time + video count)
- **Retrieval** — deterministic, capped, additive-only score bonus
- **Preference learning** — bounded bias from user exports/edits (max 20% shift)

---

## 9. Audio Transcription Implementation

### 9.1 Local Transcription (`transcription/transcriber.py`)
- **Engine:** `faster-whisper` (CTranslate2 backend)
- **Model:** `large-v3-turbo` (NVIDIA GPU) or `small` (CPU) — auto-selected
- **Device:** CUDA (NVIDIA only) or CPU — **no AMD/Intel GPU support** (CTranslate2 limitation)
- **Output:** Word-level timestamps (required for caption sync)
- **Caching:** `data/transcripts/{video_id}.json` — segments + words + detected language
- **Hotwords:** Sport-specific terms (player names) passed to Whisper

### 9.2 Cloud Transcription (`transcription/cloud.py`)
- **Providers:** OpenAI, OpenRouter, xAI (Whisper endpoints)
- **Audio upload:** Full audio extracted via FFmpeg → sent to provider
- **Response parsing:** Normalized to same segment/word format as local
- **Cache:** Same local cache file — downstream unchanged

### 9.3 Key Code Paths
```python
# transcriber.py: transcribe()
segments = transcribe(
    video_path, video_id, transcript_dir,
    model_size=config["whisper"]["model"],
    device=config["whisper"]["device"],
    language=forced_lang or None,
    online=cloud_config_or_none,
    hotwords=sport_terms
)
```

### 9.4 Identified Limitations
1. **No AMD/Intel GPU transcription** — CTranslate2 only has CUDA + CPU
2. **No speaker diarization in Whisper** — separate pipeline (pyannote)
3. **Bilingual streams problematic** — forced language overrides auto-detect
4. **No streaming/partial results** — full transcription before analysis starts
5. **AV1/VP9/HEVC decode slow** — converted to H.264 upfront (costs minutes)

---

## 10. Video Ingestion & Downloading

### 10.1 Source Modules (`sources/`)
| Module | Platform | Features |
|--------|----------|----------|
| `youtube.py` | YouTube | yt-dlp, H.264 format selection, heatmap (most-replayed) |
| `twitch.py` | Twitch | VOD download + chat replay (unique chatters/window) |
| `kick.py` | Kick | VOD download (no chat — Kick discards after stream) |
| `channel_feed.py` | All | RSS/yt-dlp/Kick API for watched channels |
| `vod_finder.py` | All | Find VOD from completed livestream URL |

### 10.2 Download Pipeline (`sources/ytdlp_common.py`)
- **Chunked, resumable** downloads with progress callbacks
- **H.264 preference** — avoids AV1/VP9/HEVC (2× slower decode)
- **Cookies fallback** — YouTube cookies for age-restricted/private
- **Metadata extraction** — title, duration, channel, game category

### 10.3 Watched Channels Automation (`server/automation.py`)
- **RSS polling** (YouTube) + API (Kick) every `poll_interval_minutes` (default 15)
- **New video → queue job → clip → optional publish**
- **State persisted in SQLite** — survives restarts

### 10.4 Identified Limitations
1. **No live stream support** — VODs only by design
2. **Twitch chat replay rate-limited** — unique chatters measured, not raw messages
3. **Kick has no chat signal** — chat discarded after stream ends
4. **YouTube heatmap not always available** — only for popular videos
5. **No TikTok/Instagram/Reels ingestion** — only YouTube/Twitch/Kick/local

---

## 11. Video Processing Pipeline

### 11.1 End-to-End Flow (`core/pipeline.py`)
```
DOWNLOAD (yt-dlp) → TRANSCRIBE (Whisper) → ANALYZE (signals + LLM) → RENDER (track + crop + captions) → METADATA (titles) → EXPORT
```

### 11.2 Stage Details

**Stage 1: Download** (`sources/dispatch.py` → platform module)
- Output: `data/downloads/{video_id}.mp4`
- Status: `downloaded`
- H.264 conversion if needed (`video/encoding.py`)

**Stage 2: Transcribe** (`transcription/transcriber.py`)
- Parallel: signal extraction (audio + visual) in background thread
- Parallel: hype fetch (chat/heatmap) in background thread
- Parallel: game sounds (PANNs) for gaming streams
- Output: segments with word timestamps
- Status: `transcribed`

**Stage 3: Analyze** (`analysis/fusion.py` → `analysis/highlights.py`)
- Wait for background threads
- LLM scoring with multimodal signals
- Candidate generation + deduplication + rerank
- Output: `ClipCandidate[]` with subscores
- Status: `analyzed`

**Stage 4: Render** (`video/tracker.py` → `video/cropper.py` + `video/captions.py`)
- Tracking: YOLOv8 pose + TalkNet ASD → crop path
- Framing modes: `track` (speaker), `split` (gaming), `fit_blur` (group), `vertical_live` (passthrough)
- Captions: ASS from word timestamps → burned in same FFmpeg pass
- Parallel renders: `video.parallel_renders` (default 3)
- Output: `data/clips/{channel}/{title} [{id}]/clip_{n}.mp4`
- Status: `rendered`

**Stage 5: Metadata** (`analysis/metadata.py`)
- Batched LLM calls for all clips
- Titles, descriptions, hashtags
- Sport-specific rules (basketball: player names)
- Status: `done`

### 11.3 Concurrency & Resource Management
```python
# CPU thread limiting (pipeline.py:_share_the_cpu)
cores = os.cpu_count()
per_worker = max(1, (cores - 2) // workers)
cv2.setNumThreads(per_worker)
torch.set_num_threads(per_worker)

# Parallel clip rendering
with ThreadPoolExecutor(max_workers=workers) as pool:
    futures = {pool.submit(_render_files, ...): (candidate, meta) ...}
```

### 11.4 Cancellation & Recovery
- **Cooperative cancellation** (`core/cancel.py`) — flag checked at safe points
- **SQLite commits before each stage** — crash resumes at failed stage
- **FFmpeg renders in-flight not interruptible** — stops at next clip boundary
- **Prefetch next video** during current render (network vs GPU overlap)

---

## 12. Clip Detection Algorithm

### 12.1 Signal Computation (`analysis/audio_features.py`, `visual_features.py`)
All signals computed in **1-second bins**, normalized by **percentile rank within video**:

**Audio Signals:**
- RMS loudness envelope
- Spike score vs rolling median (shouts, cheers)
- Burst density (rapid onset clusters → laughter/applause proxy)
- High-band energy ratio + zero-crossing rate (laughter/cheering proxy)
- Silence→explosion transitions (payoff shape)

**Visual Signals:**
- Scene cuts via HSV histogram distance
- Motion intensity via mean absolute frame difference
- Brightness/flash events
- Face metrics: count, max area, area delta (lean-in/zoom)

**Reaction Signal:**
- Fusion: face presence + face-area delta + motion near face + audio excitement

**Engagement Signals:**
- Twitch chat: unique chatters/window (gifted-sub spam resistant)
- YouTube heatmap: most-replayed (when available)

### 12.2 Candidate Generation (`analysis/fusion.py`)
Two independent pools:
1. **Transcript candidates** — LLM picks from chunked analysis (5-min chunks, 45s overlap)
2. **Signal-peak candidates** — windows exceeding `scoring.signal_peak_percentile` (default 85th)

### 12.3 Fusion Weights (Configurable)
```yaml
scoring:
  weights:
    text: 0.30
    visual: 0.20
    reaction: 0.20
    audio: 0.20
    engagement: 0.10
```

### 12.4 Additive Bonuses (Capped, Never Degrade)
| Bonus | Cap | Trigger |
|-------|-----|---------|
| `action_bonus` | 10 | Person on screen + moving (workouts, sports, dance) |
| `audience_bonus` | 8 | Real audience reaction (chat speed, heatmap) |
| `creator_context_max` | 6 | Verifiable callbacks to creator knowledge |

### 12.5 Rerank Pass
- Top `scoring.rerank_pool` (default 8) finalists
- Single LLM call: head-to-head comparison
- Relative judgment > absolute scoring for small models

### 12.6 Deduplication (Highest-Score-First)
1. Timestamp overlap > `analysis.max_overlap` (40%)
2. Transcript similarity > `analysis.max_text_similarity` (70%)
3. Segment reuse > `analysis.max_segment_reuse` (40%)

### 12.7 Gaming & Sports Variants
- **Gaming** (`analysis/gaming.py`): game metadata + chat moments + voice jumps + game sounds + OCR
- **Sports** (`sports/`): score box OCR (ground truth) + crowd/whistle (PANNs) + commentary + fixed moment windows

---

## 13. Viral Scoring Methodology

### 13.1 Scoring Philosophy
> "The transcript is **one signal among several**. A moment that reads flat in text but where the room explodes is exactly the moment a transcript-only scorer misses." — ARCHITECTURE.md

### 13.2 Score Composition
```
final_score = weighted_sum(signals) + additive_bonuses

weighted_sum = 0.30×text + 0.20×visual + 0.20×reaction + 0.20×audio + 0.10×engagement
```

Each signal normalized to 0-1 by **percentile rank within the video** — enables cross-content comparison (quiet podcast vs screaming stream).

### 13.3 LLM's Role
- Receives **transcript + EVENTS timeline** (not raw pixels)
- EVENTS timeline example:
  ```
  [244s] AUDIO spike (99th pct, burst cluster — laughter/cheering likely)
  [245s] SCENE CUT + high motion
  [251s] face zoom-in
  ```
- Scores 0-100 per candidate window
- Small models cluster scores → rerank fixes this

### 13.4 Selection v2 (`analysis/highlights.py`)
Changes for standard runs (not gaming/sports):
- Signal peaks scored 8 at a time (not 1) — matched by time
- Budget to strongest peaks (not earliest) — late peaks in long videos
- Transcript pick at min_score hides overlapping signal peak
- Clip start never moves past hook line; up to 6s complete sentences before

### 13.5 Longform Selection
- Independent `scoring.longform_selection` (default 1)
- Pinned in `longform/process.py` — unaffected by Shorts setting

---

## 14. Speaker Detection & Diarization

### 14.1 Active Speaker Detection (`video/asd.py` — TalkNet-ASD)
- **Model:** TalkNet-ASD (vendored in `third_party/talknet/`, MIT)
- **Input:** Face crops (112×112 greyscale) + audio MFCCs at 25fps
- **Output:** Per-frame speaking probability per face
- **Optimization:** Reuses YOLOv8 8fps boxes, interpolates to 25fps (+15% cost vs +452% for re-detection)
- **Only contested spans** — stretches with ≥2 faces on screen
- **Windowed scoring** (1/2/4/6s) — whole clip at once fails

### 14.2 Speaker Diarization (`analysis/voice_turns.py`)
- **Segmentation:** pyannote segmentation-3.0 (MIT) — who talks when
- **Identification:** WeSpeaker ResNet34-LM (CC BY 4.0) — whose voice
- **Main speaker:** Voice heard throughout video, cached in `data/voice_profiles/`
- **Second speaker colour:** Captions coloured differently when enabled
- **Fixes:** User corrections saved as `speaker_edits` (overrides at render time)

### 14.3 Integration with Tracking
- TalkNet decides **who camera follows** (only thing that decides)
- Speaker change → **hard cut** (not pan) — "what a human editor does"
- Fallback: motion prominence if TalkNet fails (never fails render)

### 14.4 Podcast Mode (`video/podcast.py`)
- Multi-camera footage → frame-exact cuts → per-shot framing
- Each shot: static crop on **one person** (TalkNet heard)
- New speaker ≥1s → one-frame snap (no pan, no split-screen)
- Opt-in only — worse for single-camera

---

## 15. Automatic Video Cropping

### 15.1 Tracking Pipeline (`video/tracker.py`)
```
1. Sample frames at tracking.sample_fps (default 8)
2. Detect with YOLOv8 pose (yolov8n-pose.pt) → head keypoints (nose, eyes, ears)
3. Select subject per frame: confidence × area × persistence
4. Speaker awareness: TalkNet ASD decides who talks
5. Smooth: EMA + dead zone + max pan speed (video/framing.py)
6. Shot-aware: detect cuts to frame → snap crop, reset tracking
```

### 15.2 Framing Modes (`video/cropper.py`)
| Mode | Description | Use Case |
|------|-------------|----------|
| `track` | Follow speaker horizontally, crop 9:16 | Standard talking-head |
| `split` | Webcam (35% top) + gameplay (65% bottom) | Gaming/Reaction |
| `fit_blur` | Full width fit + blurred top/bottom bands | Group, spread-out subjects |
| `vertical_live` | Passthrough 9:16, no tracking | Pre-composed vertical streams |
| `podcast` | Per-shot static crop on speaker | Multi-cam podcasts |

### 15.3 No-Stretch Guarantee
> "Crop windows are exactly 9:16, only repositioned and never reshaped, then uniformly scaled to 1080×1920. Distortion is impossible by construction." — ARCHITECTURE.md

### 15.4 Shot-Aware Framing (v3+)
- **Cut detection:** frame-exact (`video/cuts.py`) — HSV histogram + color + motion
- **At cut:** subject re-selected; framing = median position over first 0.5s of new shot
- **Hold-then-move:** crop parks, moves only on sustained drift
- **Trailing median target:** one bad detection can't yank framing

### 15.5 Gaming Layouts (`gaming/`)
- 11 predefined layouts (`gaming/layouts.json`)
- Webcam detection (`gaming/detect.py`) — finds streamer, ignores in-game characters
- Single FFmpeg encode (`gaming/compose.py`) — no Python frame processing

### 15.6 Sports Ball Tracking (`sports/soccer/ball.py`)
- YOLOv8n "sports ball" detector
- Frames on ball like automatic match cameras
- Basketball: E-BARD detection (ball, hoop, players) — CC BY 4.0 + AGPL-3.0 weights

---

## 16. Caption Generation & Animation

### 16.1 Caption Pipeline (`video/captions.py`)
1. **Word-level timestamps** from Whisper → ASS subtitle format
2. **Style presets** from `video/caption_presets.py` (synced with Editor)
3. **Words per caption** (default 3), pause-based splitting (0.8s)
4. **Second speaker colour** — uses diarization turns
5. **Font selection** — script-aware (Latin, Arabic, CJK, etc.)
6. **Safe zones** — avoids platform UI overlays (measured per platform)

### 16.2 Caption Presets (`config/caption_presets.json`)
- Generated from Clips Kitty Editor presets via `scripts/sync_editor_presets.py`
- Includes: font, size, position, outline, shadow, plate, words/line, casing
- Language-specific fonts for non-Latin scripts

### 16.3 Font System (`video/fonts.py`, `video/fontfile.py`)
- 40+ bundled fonts (SIL OFL 1.1 or Apache-2.0)
- `assets/fonts/manifest.json` — SHA256 for each
- Font matching: chosen preset → script-compatible font

### 16.4 Animations (`video/hyperframes.py`)
- **HyperFrames 0.9.94** (Apache-2.0) — HeyGen's animation engine
- Renders in bundled **Node.js 22 + chrome-headless-shell 158**
- Online catalog: download HTML/JS/CSS → render in headless Chrome
- Built-in animations: lower thirds, subscribe buttons, title cards, GG pop
- GSAP 3.14/3.15 inside HyperFrames (GSAP Standard License — **not open source**)

### 16.5 Caption Editing
- Editor: caption lines editable per clip
- Fixes: speaker swaps, text corrections
- Saved as `caption_lines` + `speaker_edits` in clip render_opts
- Re-render burns corrected captions

---

## 17. FFmpeg Commands & Rendering Pipeline

### 17.1 Encoder Selection (`video/encoding.py`)
```
Preference: NVENC (NVIDIA) → AMF (AMD) → QSV (Intel) → VideoToolbox (Apple) → libx264 (CPU)
```
- **Test-encode at startup** — probes with exact render arguments
- **Fallback chain** — failed probe → next candidate
- **Configurable** via `video.encoder` (auto/nvenc/amf/qsv/cpu)

### 17.2 Render Arguments (Key Examples)
**Tracked crop + captions (single pass):**
```bash
ffmpeg -hwaccel cuda -i input.mp4 \
  -vf "crop=w:h:x:y,scale=1080:1920,subtitles=captions.ass" \
  -c:v h264_nvenc -preset p5 -rc vbr -cq 23 \
  -c:a aac -b:a 128k \
  -movflags +faststart output.mp4
```

**Split layout (gaming):**
```bash
ffmpeg -i input.mp4 \
  -filter_complex "
    [0:v]crop=w1:h1:x1:y1[cam];
    [0:v]crop=w2:h2:x2:y2[game];
    [cam]scale=1080:672[cam_s];
    [game]scale=1080:1248[game_s];
    [cam_s][game_s]vstack
  " \
  -c:v h264_nvenc ... output.mp4
```

**Fit-blur:**
```bash
ffmpeg -i input.mp4 \
  -filter_complex "
    [0:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2[fg];
    [0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=30[bg];
    [bg][fg]overlay=(W-w)/2:(H-h)/2
  " ...
```

### 17.3 Hardware Acceleration Details
- **Decoding:** FFmpeg `-hwaccel cuda|qsv|d3d11va` for tracking + render reads
- **Encoding:** NVENC/AMF/QSV/VideoToolbox — 10-50× faster than libx264
- **Filters:** Some run on GPU (scale_npp), others CPU
- **Intel/AMD transcription unsupported** — Whisper CTranslate2 only has CUDA

### 17.4 End Card (`video/outro.py`)
- 2.9s appended clip (stream-copied, no re-encode)
- Optional per clip / per creator branding
- `outro.finish()` joins rendered clip + card

---

## 18. Video Preview & Editing Interface

### 18.1 Clips Kitty Editor (Separate Process)
- **Based on:** Concat (AGPL-3.0) — forked at `clips-kitty-editor` repo
- **Technology:** Slint (GPL-3.0-only) + FFmpeg (LGPL-3.0) + whisper.cpp (MIT)
- **Launch:** Electron main process spawns `clips-kitty-editor.exe` via IPC
- **Integration:** `ui/src/main/editor.ts` (55KB) handles communication

### 18.2 Editor Capabilities (`video_editor/`)
| Feature | Module | Description |
|---------|--------|-------------|
| Timeline | `timeline.py` | Non-destructive edit model |
| Cuts | `cuts.py` | Trims, internal cuts |
| Audio | `audio.py` | Volume, fades, mutes, music bed |
| Captions | `captions.py` | Text, style, speaker colour fixes |
| Overlay | `overlay.py` | Hook text, animations |
| Watermark | `watermark.py` | Branding profiles (image/text) |
| Export | `export.py` | Final render with all edits |

### 18.3 Edit Persistence
- Edits stored as **operations** (not baked files) in `clips.render_opts` JSON
- Re-render applies operations → new file
- Editor exports → `project_export_of` flag protects from overwrite

### 18.4 AI Edit Chat (`analysis/clip_edit.py`)
- Plain language → validated edit operations
- "Make it 5s longer" → extends keep range
- "Caption says 'gost'" → fixes caption text
- LLM proposes; deterministic code validates/applies

### 18.5 Preview in Dashboard
- Clip cards show: thumbnail, score, duration, title
- Inline caption preview
- Publish dialog with metadata preview
- No full timeline preview in dashboard (Editor for that)

---

## 19. Database & Persistence

### 19.1 SQLite Schema (`core/state.py`)
**Core Tables:**
| Table | Purpose |
|-------|---------|
| `videos` | Video metadata, status, duration |
| `clips` | Clip windows, scores, paths, render_opts, status |
| `rejections` | Dedup/quality rejections with reasons |
| `uploads` | YouTube upload records |
| `channels` | Watched channel list |
| `jobs` | Queue: process/render jobs with payload |

**Creator Intelligence:**
| Table | Purpose |
|-------|---------|
| `creators` | Profile (display_name, aliases, learning_enabled) |
| `platform_accounts` | YouTube/Twitch/Kick accounts per creator |
| `creator_knowledge` | Structured facts: topic, game, series, catchphrase, etc. |
| `creator_events` | Announced/in-progress/completed events |
| `clip_feedback` | User actions: deleted, rerendered, exported, etc. |

**Branding & Multilingual:**
| Table | Purpose |
|-------|---------|
| `branding_profiles` | Watermark configs (JSON blob) |
| `creator_terms` | Translation glossary (protect/ignore) |
| `translations` | Per-clip per-language caption translations |
| `dubbing_jobs` | TTS dubbing state |

### 19.2 Key Design Principles
- **Commit before next stage** — crash resumes cleanly
- **UNIQUE constraints** — prevent duplicate clips (`video_id, start_s, end_s`)
- **JSON blobs** — flexible config (render_opts, branding, knowledge) without migrations
- **Per-thread connections** — `sqlite3` not thread-safe; background threads open own

### 19.3 Data Directory Structure
```
data/
├── state.db                 # SQLite database
├── downloads/               # Source videos ({video_id}.mp4)
├── transcripts/             # Whisper output ({video_id}.json)
├── clips/                   # Rendered clips (channel/title [id]/clip_N.mp4)
├── voice_profiles/          # WeSpeaker embeddings per creator
├── branding/assets/         # Content-hashed watermark images
└── voices/                  # Piper TTS voices (downloaded on demand)
```

---

## 20. Background Job Management

### 20.1 Queue Architecture (`core/queue.py` + `server/jobs.py`)
- **Single pipeline worker** — sequential video processing
- **SQLite-backed** — survives restarts, crash recovery
- **Job types:** `process` (full pipeline), `render` (re-render clip), `editor_layout` (layout change)
- **Layout worker** — separate thread, never blocks pipeline

### 20.2 Queue Features
| Feature | Implementation |
|---------|----------------|
| Pause/Resume | `queue_paused` flag; stops claiming, never interrupts running |
| Reorder | `delta` or `to: top|bottom` |
| Retry | From `failed` or `cancelled`; same settings snapshot |
| Estimates | Median of last 5 completions × duration ratio; cold start 3600s |
| Prefetch | Download next video during current render (1 slot, timeout) |
| Webhooks | POST on terminal state (signed with secret) |
| Clear | Completed/failed/queued/all |

### 20.3 Job Payload (Snapshot)
```json
{
  "url": "...",
  "whole": false,
  "caption_style": {...},
  "captions": true,
  "focus": "user direction",
  "sport": {"name": "soccer", "highlights": ["goals"]},
  "gaming": true,
  "gaming_layout": {...},
  "pipeline": "plugin-id",
  "rate": [...],
  "understand": [...],
  "edit": [...]
}
```

### 20.4 Cancellation
- **Cooperative** — `core/cancel.py` flag checked at safe points
- **FFmpeg in-flight** — completes current clip, stops before next
- **Remote render** — cancellation forwarded to worker PC

---

## 21. API Endpoints

### 21.1 Complete Endpoint Map (`server/api.py`)
See Section 4.3 for full list. Key categories:

**Job Management:** `/jobs`, `/jobs/batch`, `/jobs/{id}`, `/queue`
**Video/Clip Access:** `/videos`, `/videos/{id}/clips`, `/clips/{id}`
**Clip Operations:** `/clips/{id}/render`, `/tighten`, `/ai-edit`, `/export`
**Settings:** `/settings`, `/models`, `/models/pull|remove`
**Creator:** `/creators`, `/creators/{id}/knowledge`, `/creators/{id}/branding`
**Publishing:** `/publish/youtube`, `/publish/woopsocial`, `/publish/uploadpost`
**Automation:** `/channels`, `/automation/status`
**AI Assistant:** `/agent/chat`, `/mcp` (stdio)
**Webhooks:** `/webhooks/register`
**Feedback:** `/feedback/submit`
**Health:** `/health`, `/version`

### 21.2 WebSocket (`/ws`)
- Broadcasts: `stage`, `progress`, `message`, `video_id`, `clip`, `total`
- Used by Dashboard for live progress bars

### 21.3 MCP Server (`server/mcp.py`)
- Same tools over stdio for Claude/Cursor/agents
- `claude mcp add clips-kitty -- python main.py mcp`
- Requires engine running on `127.0.0.1:8765`

---

## 22. Export Functionality

### 22.1 Export Presets (`video/export_presets.py`)
| Preset | Resolution | Codec | Use Case |
|--------|------------|-------|----------|
| `youtube_shorts` | 1080×1920 | H.264 | YouTube Shorts |
| `tiktok` | 1080×1920 | H.264 | TikTok |
| `instagram_reels` | 1080×1920 | H.264 | Instagram Reels |
| `twitter` | 1280×720 | H.264 | X/Twitter (16:9) |
| `archival` | Source | H.264/HEVC | High-quality backup |

### 22.2 Export Process
1. User selects clips → **Export dialog**
2. Choose preset + output folder
3. **Batch export** (`POST /export/batch`) — applies render_opts + preset
4. Filename template: `{creator}_{title}_{score}.mp4` (sanitized)
5. Metadata sidecar: `.json` with title, description, hashtags, chapters
6. Optional: upload to YouTube / WoopSocial / Upload-Post

### 22.3 Longform Export (`longform/`)
- Profiles: `short_clips` (≤60s), `clips_140` (≤140s), `highlights` (best-of), `edited_stream` (dead-air removed)
- Highlight reel: chapter timestamps in description
- Sports: match recap, team reels, player reels (joined from rendered clips)

---

## 23. Configuration & Environment Variables

### 23.1 Primary Config (`config/settings.yaml`)
```yaml
# Quick setup
model: gemma:7b
channel: "@YourHandle"
content_language: auto
auto_upload: false
privacy: public

# Advanced
llm:
  backend: "ollama/gemma:7b"
  translation_model: ""
  temperature: 0.4
  num_ctx: 8192
  ollama_host: "http://localhost:11434"

whisper:
  model: auto
  device: auto

transcription:
  backend: local
  model: ""

clips:
  min_score: 55
  max_clips_per_video: 0
  min_duration: 10
  max_duration: 60
  vertical: true
  captions: true
  outro: false

scoring: { weights: {...}, bonuses: {...} }
analysis: { chunk_seconds: 300, ... }
video: { encoder: auto, parallel_renders: 3 }
tracking: { detector: yolov8n-pose.pt, sample_fps: 8 }
```

### 23.2 Environment Overrides
| Variable | Purpose |
|----------|---------|
| `CLIPS_STUDIO_OLLAMA_HOST` | Override Ollama address (for bundled Ollama on private port) |
| `CLIPS_STUDIO_DATA_DIR` | Override data directory (Docker volume mount) |
| `CLIPSKITTY_SCRIPT_HOST` | Internal: plugin script host marker |

### 23.3 Prompt Files (`config/prompts/`)
All LLM prompts as editable text files — no code changes needed to tune behavior.

---

## 24. Error Handling & Logging

### 24.1 Error Handling Patterns
- **Stage-level try/catch** — each pipeline stage wrapped
- **Render failure aggregation** — identical FFmpeg errors counted, reported once
- **Graceful degradation** — TalkNet fails → motion fallback; cloud fails → job fails (no silent fallback)
- **Cancellation checks** — `cancel.check(video_id)` at stage boundaries
- **Database transactions** — status committed before next stage

### 24.2 Logging
- **Per-job logs** — `data/logs/job_{id}.log` (kept: 50 most recent)
- **Console output** — structured stage progress with emoji
- **WebSocket events** — real-time UI updates
- **Feedback Hub** — auto-collects diagnostics + user report → Cloudflare Worker → GitHub Issue

### 24.3 Error Reporting (`server/feedback.py`)
- No account required
- Includes: OS, GPU, Python version, config (sanitized), recent logs
- Sent to `feedback.relay_url` (Cloudflare Worker) or saved locally

---

## 25. Testing & Deployment

### 25.1 Testing
| Type | Tool | Location |
|------|------|----------|
| Unit/Integration | pytest | `tests/` |
| Snapshot | Custom | `tests/snapshots/render_argv/` |
| Type Check | mypy (implied) | `ui/` TypeScript |
| Lint | Ruff | `pyproject.toml` |

**Key Test Files:**
- `tests/test_tracker_cuts.py` — shot-aware framing regression
- `tests/test_fusion.py` — scoring logic
- `tests/test_captions.py` — caption generation
- `tests/fixtures/` — test videos, transcripts, render opts

### 25.2 Deployment Channels
| Channel | Method | Artifacts |
|---------|--------|-----------|
| Microsoft Store | MSIX package | `packaging/` + GitHub Actions `msix.yml` |
| Web Installer | PyInstaller + NSIS | `clips-studio.spec` + `releasing.yml` |
| winget | Manifest | `packaging/winget/` |
| Docker | `docker-compose.yml` | Engine + UI + Ollama containers |
| Source | Git clone + setup | `CONTRIBUTING.md` |

### 25.3 CI/CD (`.github/workflows/`)
- `ci.yml` — pytest + typecheck
- `docker-image.yml` — prebuilt engine image
- `msix.yml` — Windows installer build
- `pages.yml` — GitHub Pages (documentation)
- `hyperframes-update.yml` — HyperFrames version bump
- CodeQL, dependabot, labels automation

---

## 26. Licensing & Third-Party Dependencies

### 26.1 Project License
- **Apache-2.0** — `LICENSE` file
- **NOTICE** — 28KB inventory of all bundled component licenses

### 26.2 Copyleft Components (Redistribution Obligations)
| Component | License | Trigger |
|-----------|---------|---------|
| ultralytics (YOLOv8) | AGPL-3.0 | Bundling weights or importing |
| Clips Kitty Editor | AGPL-3.0-or-later | Shipping Editor binary |
| FFmpeg (gyan.dev) | GPL-3.0-or-later | Bundling in installer |
| PyAV wheels | GPL (libx264/x265) | Bundling PyAV |
| Piper TTS | GPL-3.0-or-later | Bundling piper-tts |
| eSpeak NG | GPL-3.0-or-later | Bundling via espeakng-loader/piper |
| phonemizer | GPL-3.0 | Bundling for Kokoro voice |

### 26.3 Safe Components (MIT/Apache/BSD)
TalkNet-ASD, PANNs, pyannote, WeSpeaker, RapidOCR, faster-whisper, Kokoro, ONNX Runtime, Ollama, PyTorch, OpenCV (core), yt-dlp, FastAPI, Electron, React, Tailwind, etc.

### 26.4 Fonts
- 40+ fonts: **SIL OFL 1.1** (most) or **Apache-2.0** (Kosugi Maru, Permanent Marker)
- Licence files alongside each font in `assets/fonts/`

### 26.5 Sound Effects
- Kenney packs: **CC0 1.0** (public domain)

---

## 27. Technical Limitations Summary

| Area | Limitation |
|------|------------|
| **Platform** | Windows only (no macOS/Linux desktop builds) |
| **GPU Transcription** | NVIDIA CUDA only (no AMD/Intel) |
| **Live Streams** | Not supported (VODs only) |
| **Concurrent Videos** | Single pipeline worker |
| **Horizontal Scaling** | None (SQLite + local FFmpeg + local Ollama) |
| **Cloud AI Fallback** | No silent fallback — cloud failure = job failure |
| **Model Quantization** | No control (Ollama defaults) |
| **Streaming LLM** | Blocking calls only |
| **Bilingual Streams** | Forced language only |
| **TikTok/Reels Ingestion** | Not supported |
| **VTuber Support** | No (detects people on camera only) |
| **Editor Embedding** | Separate AGPL process |

---

## 28. Potential Improvements for ClipForge AI

1. **Cross-platform** — Tauri 2 + Rust backend + React frontend (Windows/macOS/Linux)
2. **Cloud-first AI** — Remove local Ollama dependency; use OpenRouter/OpenAI/Claude APIs
3. **Replace YOLOv8** — MediaPipe Pose, RTMPose, or custom ONNX model (MIT/Apache)
4. **Replace TalkNet** — pyannote VAD + speaker embedding only (MIT)
5. **Replace FFmpeg bundling** — Require user-installed FFmpeg or static-linked MIT alternative
6. **Concurrent processing** — Job queue with worker pool (Redis + multiple Python workers)
7. **Streaming transcription** — Whisper streaming / faster-whisper streaming API
8. **Embedded editor** — MIT-licensed web-based editor (Remotion, custom Canvas) or Tauri-sidecar
9. **Plugin SDK in TypeScript** — For frontend extensions
10. **Database upgrade** — SQLite → DuckDB or PostgreSQL for analytics
11. **Telemetry/Analytics** — Opt-in usage metrics (privacy-first)
12. **Mac/Windows/Linux builds** — Tauri handles all three

---

*End of Audit Report*