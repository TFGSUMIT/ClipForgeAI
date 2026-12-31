# ClipForge AI — Implementation Roadmap

**Version:** 1.0 (Draft)
**Date:** December 11, 2026
**Based on:** Kitty Clips Technical Audit + Feature Comparison + Architecture

---

## Phased Development Plan

### Phase 0: Foundation (Weeks 1-3)
**Goal:** Working development environment, core infrastructure, CI/CD

| Task | Owner | Duration | Dependencies | Deliverable |
|------|-------|----------|--------------|-------------|
| Initialize Tauri 2 + React + TypeScript project | Team | 3 days | — | `ui/` + `src-tauri/` scaffolding |
| Setup Python FastAPI sidecar structure | Team | 2 days | — | `python/` with FastAPI, Celery, Redis |
| Configure CI/CD (GitHub Actions) | Team | 2 days | Repo setup | Build + test pipeline for Win/macOS/Linux |
| Implement Tauri commands (process_video, get_queue, etc.) | Rust | 3 days | Tauri setup | IPC layer working |
| Setup SQLite + Redis + SQLAlchemy models | Python | 2 days | Python setup | Database layer with migrations |
| Implement config.toml + settings management | Rust + Python | 2 days | Config schema | Type-safe config in both languages |
| Setup OpenAPI codegen (Python → TypeScript) | Team | 1 day | FastAPI routes | `ui/src/api/generated.ts` |
| Basic logging + error handling | Both | 2 days | — | Structured logs, error boundaries |
| **Milestone:** Empty app launches, sidecar starts, health check passes | | | | **✅ Phase 0 Complete** |

---

### Phase 1: Video Ingestion & Transcription (Weeks 4-6)
**Goal:** Download video → get transcript with word timestamps

| Task | Owner | Duration | Dependencies | Deliverable |
|------|-------|----------|--------------|-------------|
| Implement yt-dlp wrapper (YouTube, Twitch, Kick, local) | Python | 3 days | Phase 0 | `pipeline/stages/download.py` |
| Add H.264 conversion for slow codecs (AV1/VP9/HEVC) | Python | 2 days | Download | FFmpeg pre-convert utility |
| Cloud transcription client (OpenRouter, OpenAI, Groq) | Python | 3 days | Phase 0 | `ai/transcription.py` with provider abstraction |
| Word-level timestamp parsing + caching | Python | 2 days | Transcription | `data/transcripts/{video_id}.json` |
| Language auto-detect + forced override | Python | 1 day | Transcription | Config + API param |
| Job queue: process_video task with stages | Python | 3 days | Celery + DB | Job progresses: queued → downloading → transcribed |
| React Dashboard: paste URL, start job, show progress | React | 3 days | Tauri IPC + WS | Working Dashboard page |
| WebSocket progress broadcasting | Python | 2 days | Celery tasks | Real-time stage updates in UI |
| **Milestone:** Paste YouTube URL → get transcript with word timestamps | | | | **✅ Phase 1 Complete** |

---

### Phase 2: Clip Detection & Scoring (Weeks 7-10)
**Goal:** Transcript + signals → ranked clip candidates

| Task | Owner | Duration | Dependencies | Deliverable |
|------|-------|----------|--------------|-------------|
| Audio signal extraction (RMS, spikes, bursts, silence→explosion) | Python | 3 days | Phase 1 | `pipeline/signals/audio.py` |
| Visual signal extraction (scene cuts, motion, MediaPipe faces) | Python | 3 days | Phase 1, MediaPipe | `pipeline/signals/visual.py` |
| Engagement signals (Twitch chat, YouTube heatmap) | Python | 3 days | Phase 1 | `pipeline/signals/engagement.py` |
| LLM scoring prompt engineering + JSON output | Python | 3 days | Phase 0 config | `ai/prompts/score_clips.txt` + parser |
| Two-pool candidate generation (transcript + signal peaks) | Python | 2 days | Signals | `pipeline/stages/analyze.py` |
| Fusion scoring (weights + bonuses) | Python | 2 days | Config | Configurable scoring |
| Deduplication (overlap, text similarity, segment reuse) | Python | 2 days | Candidates | Three-check dedup |
| Rerank pass (head-to-head LLM comparison) | Python | 2 days | Top candidates | Relative ranking |
| Selection v2 (strongest peaks, 8-at-a-time) | Python | 1 day | Scoring | Long-video support |
| User clip direction (intent) parsing | Python | 2 days | LLM | `ai/prompts/intent.txt` |
| ClipStudio UI: list clips with scores, preview | React | 3 days | API + WS | Working ClipStudio page |
| **Milestone:** 2hr video → 50 ranked clips with subscores | | | | **✅ Phase 2 Complete** |

---

### Phase 3: Speaker Tracking & Cropping (Weeks 11-14)
**Goal:** Clips → speaker-tracked 9:16 vertical video

| Task | Owner | Duration | Dependencies | Deliverable |
|------|-------|----------|--------------|-------------|
| MediaPipe Pose integration (8fps keypoints) | Python | 3 days | Phase 0 | `pipeline/track/pose.py` |
| pyannote VAD + speaker segmentation | Python | 3 days | Phase 0 | `ai/diarization.py` |
| WeSpeaker speaker identification + caching | Python | 2 days | Diarization | `data/voice_profiles/` |
| Shot detection (FFmpeg scene detect) | Python | 2 days | Phase 1 | `pipeline/track/shots.py` |
| Crop path generation (speaker target + shot snap + smoothing) | Python | 3 days | Pose + VAD + Shots | `pipeline/track/crop.py` |
| Framing modes: track, split, fit_blur, center, vertical_live | Python | 3 days | Crop path | Mode selection logic |
| Gaming layout detection (webcam region) | Python | 3 days | Pose + crop | `gaming/detect.py` equivalent |
| FFmpeg render: single-pass crop + scale + captions + encode | Python | 3 days | Phase 1 | `utils/ffmpeg.py` render builder |
| Hardware encoder probe (NVENC/AMF/QSV/CPU) | Python | 2 days | FFmpeg | Auto-detect + fallback |
| Parallel render worker pool (configurable) | Python | 2 days | Celery | `clips:render` queue workers |
| ClipStudio: clip preview with crop visualization | React | 2 days | Render output | Preview player |
| **Milestone:** Clips rendered as 1080×1920 with speaker tracking | | | | **✅ Phase 3 Complete** |

---

### Phase 4: Captions & Metadata (Weeks 15-17)
**Goal:** Burned captions + titles/descriptions/hashtags

| Task | Owner | Duration | Dependencies | Deliverable |
|------|-------|----------|--------------|-------------|
| ASS caption generation from word timestamps | Python | 2 days | Phase 1 | `pipeline/stages/captions.py` |
| Caption presets (font, size, position, outline, safe zones) | Python | 2 days | Phase 3 | `config/caption_presets.json` |
| Second speaker colour (diarization integration) | Python | 1 day | Phase 3 | Caption style per speaker |
| Font system (script-aware fallback) | Python | 2 days | Presets | Bundled fonts + mapping |
| LLM metadata generation (batched titles, desc, hashtags) | Python | 3 days | Phase 2 | `ai/prompts/metadata.txt` |
| Sport-specific metadata rules (extensible) | Python | 1 day | Metadata | Plugin hook |
| Required hashtags + glossary protection | Python | 1 day | Metadata | Config + translation |
| ClipStudio: caption preview, edit before burn | React | 3 days | Captions | Inline caption editor |
| **Milestone:** Clips have burned captions + AI metadata | | | | **✅ Phase 4 Complete** |

---

### Phase 5: Embedded Video Editor (Weeks 18-22)
**Goal:** Full non-destructive editor in React

| Task | Owner | Duration | Dependencies | Deliverable |
|------|-------|----------|--------------|-------------|
| Editor page layout (timeline, preview, properties) | React | 3 days | Phase 0 | Editor.tsx scaffold |
| Timeline component (Canvas/SVG, tracks, zoom) | React | 5 days | Editor | Video, caption, audio, overlay tracks |
| Video track: thumbnails, waveform, trim handles | React | 3 days | Timeline | Visual editing |
| Caption track: editable text blocks, speaker colour | React | 3 days | Phase 4 | Caption editor |
| Audio track: volume envelope, fade handles, music bed | React | 3 days | Timeline | Audio editing |
| Overlay track: animations, watermarks, hook text | React | 2 days | Timeline | Visual overlays |
| Preview panel: video + caption overlay sync | React | 2 days | Timeline | Real-time preview |
| Properties panel: selected item settings | React | 2 days | Timeline | Contextual controls |
| Edit operations model (non-destructive JSON) | Python + React | 3 days | All tracks | `editor/operations.py` + TS types |
| Re-render on export (apply ops → FFmpeg) | Python | 3 days | Edit ops | `editor/render.py` |
| AI Edit Chat (plain language → validated ops) | Python + React | 3 days | LLM + ops | `ai/prompts/edit_clip.txt` |
| Silence/filler removal (Whisper + LLM) | Python | 2 days | Transcript + LLM | `pipeline/stages/tighten.py` |
| Keyboard shortcuts + accessibility | React | 2 days | Editor | Pro editing UX |
| **Milestone:** Edit any clip → export with all changes applied | | | | **✅ Phase 5 Complete** |

---

### Phase 6: Creator Intelligence & Multilingual (Weeks 23-26)
**Goal:** Creator profiles, knowledge, translation, dubbing

| Task | Owner | Duration | Dependencies | Deliverable |
|------|-------|----------|--------------|-------------|
| Creator identity (cross-platform merge) | Python | 2 days | Phase 0 DB | `creator/identity.py` |
| Knowledge extraction (2-stage LLM: notes → structured) | Python | 3 days | Phase 2 LLM | `creator/extractor.py` |
| Repetition verification + dormancy | Python | 2 days | Knowledge | Verified facts only |
| Retrieval (deterministic capped bonus) | Python | 2 days | Knowledge | Scoring integration |
| Preference learning (bounded bias from exports) | Python | 2 days | Feedback | Weight adjustment |
| Creators UI: profiles, knowledge inspector, branding | React | 3 days | DB + API | Creators page |
| Translation (OpenRouter LLM + glossary) | Python | 3 days | Phase 4 | `ai/translation.py` |
| Translation review UI (side-by-side, edit before burn) | React | 3 days | Translation | Multilingual tab in ClipStudio |
| Subtitle export (.srt) | Python | 1 day | Translation | Standard format |
| Dubbing (ElevenLabs TTS + voice auditioning) | Python | 3 days | Phase 0 config | `ai/tts.py` |
| Export bundles (per-language folders) | Python | 1 day | Translation + Dubbing | Organized output |
| **Milestone:** Clips translated to 19 langs + dubbed + creator-aware scoring | | | | **✅ Phase 6 Complete** |

---

### Phase 7: Publishing, Export & Automation (Weeks 27-30)
**Goal:** YouTube upload, batch export, watched channels

| Task | Owner | Duration | Dependencies | Deliverable |
|------|-------|----------|--------------|-------------|
| YouTube OAuth flow (Google Cloud project) | Rust + Python | 3 days | Phase 0 | Settings → Publish → Connect |
| YouTube direct upload (resumable, scheduled) | Python | 3 days | OAuth | `publish/youtube.py` |
| Batch export (organized folders, metadata sidecars) | Python | 2 days | Phase 5 | `pipeline/stages/export.py` |
| Export presets (YouTube, TikTok, Twitter, archival) | Python | 1 day | Phase 3 | `config/export_presets.toml` |
| End card append (branding) | Python | 1 day | Phase 3 | `video/outro.py` equivalent |
| Watched channels (RSS polling + auto-clip + optional publish) | Python | 3 days | Phase 1 + 7 | `automation/tasks.py` |
| Queue UI: pause, reorder, retry, clear, estimates | React | 2 days | Phase 1 | Queue page |
| Webhook callbacks (signed, n8n/discord) | Python | 1 day | Celery | `api/webhooks.py` |
| MCP server (HTTP, not stdio) | Python | 2 days | API | `api/mcp.py` |
| **Milestone:** Full automation: channel → clips → publish | | | | **✅ Phase 7 Complete** |

---

### Phase 8: Polish, Testing & Release (Weeks 31-34)
**Goal:** Production-ready v1.0

| Task | Owner | Duration | Dependencies | Deliverable |
|------|-------|----------|--------------|-------------|
| Cross-platform testing (Win/macOS/Linux) | QA | 5 days | All phases | Verified builds |
| Performance profiling + optimization | Team | 3 days | All phases | Meet targets (Sec 15) |
| Accessibility audit (keyboard, screen reader, motion) | QA | 2 days | UI complete | WCAG 2.1 AA |
| Security audit (key storage, network boundaries) | Security | 2 days | All phases | No vulnerabilities |
| Documentation (user guide, API docs, contributing) | Team | 3 days | All phases | Complete docs |
| Beta release + feedback iteration | Team | 2 weeks | All phases | v1.0 Release Candidate |
| Microsoft Store / winget / Homebrew / Flathub submission | DevOps | 1 week | RC | Distribution channels |
| **Milestone:** ClipForge AI v1.0 shipped | | | | **✅ v1.0 RELEASE** |

---

## Resource Requirements

### Team Composition (Recommended)
| Role | Count | Phase Involvement |
|------|-------|-------------------|
| Rust/Tauri Engineer | 1 | All phases (0, 1, 7, 8) |
| Python/ML Engineer | 2 | Phases 1-7 (core pipeline) |
| React/TypeScript Engineer | 2 | Phases 0-8 (full frontend) |
| DevOps/Release Engineer | 0.5 | Phases 0, 8 |
| QA/Testing | 0.5 | Phases 4-8 |
| Technical Writer | 0.25 | Phase 8 |

### Infrastructure
| Resource | Purpose | Cost Estimate |
|----------|---------|---------------|
| GitHub Actions (macOS runners) | CI/CD cross-platform | $50-100/mo |
| Cloud AI API credits (dev/test) | OpenRouter, ElevenLabs, etc. | $200-500/mo |
| Test video corpus | Integration testing | One-time $100 |
| Code signing certs (Windows/macOS) | Distribution | $300-500/yr |

---

## Technical Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| MediaPipe Pose accuracy < YOLOv8 | Medium | High | Prototype early; fallback to cloud pose (OpenPose API) |
| pyannote diarization errors on noisy audio | Medium | Medium | Confidence thresholds; user correction UI |
| Cloud AI cost spikes | Low | Medium | Budget alerts; per-job cost estimates in UI |
| FFmpeg hardware encoder instability | Medium | High | Robust probe + CPU fallback; test on target GPUs |
| Tauri sidecar spawn failures (antivirus) | Medium | High | Code signing; allowlist docs; bundled Python |
| Redis memory growth | Low | Medium | TTL on keys; monitoring; maxmemory policy |
| yt-dlp breakage (site changes) | High | Medium | Pin version; auto-update check; fallback to local files |
| Cross-platform path/encoding bugs | Medium | Medium | Use `std::path` + `pathlib`; test on all OS |
| ElevenLabs API changes | Low | Medium | Versioned client; fallback to OpenAI TTS |

---

## Dependencies on External Services

| Service | Purpose | Alternative | Lock-in Risk |
|---------|---------|-------------|--------------|
| OpenRouter | Multi-LLM API (scoring, translation, edit) | Direct OpenAI/Anthropic/Gemini | Low (standard API) |
| OpenAI / Groq | Whisper transcription | Local faster-whisper (future) | Low |
| ElevenLabs | High-quality multilingual TTS | OpenAI TTS, Azure TTS | Medium |
| Google Cloud (YouTube API) | YouTube upload/schedule | None (platform requirement) | High |
| GitHub Releases | Auto-update distribution | Self-hosted | Low |

---

## Success Metrics (v1.0)

| Metric | Target |
|--------|--------|
| 2hr stream → 50 clips | < 30 min end-to-end |
| Clip selection precision | > 70% user keep rate |
| Caption sync accuracy | < 100ms drift |
| Speaker tracking accuracy | > 90% on talking-head |
| App startup (cold) | < 3 seconds |
| RAM (processing) | < 4 GB |
| Crash-free sessions | > 99.5% |
| Cross-platform parity | 100% feature parity |

---

## Post-v1.0 Roadmap (v1.1 - v2.0)

| Version | Focus | Key Features |
|---------|-------|--------------|
| v1.1 | Stability + Plugins | Plugin SDK (TypeScript), sports/gaming modules, more publishers |
| v1.2 | Cloud Render | Remote render farm, collaborative editing, team workspaces |
| v1.3 | Mobile Companion | iOS/Android app for review/approve on the go |
| v2.0 | AI-First Redesign | End-to-end multimodal model, real-time clipping, generative B-roll |

---

## Appendix: Phase Dependency Graph

```
Phase 0 (Foundation)
    │
    ├──→ Phase 1 (Ingestion + Transcription)
    │       │
    │       ├──→ Phase 2 (Clip Detection + Scoring)
    │       │       │
    │       │       ├──→ Phase 3 (Tracking + Cropping + Render)
    │       │       │       │
    │       │       │       ├──→ Phase 4 (Captions + Metadata)
    │       │       │       │       │
    │       │       │       │       ├──→ Phase 5 (Embedded Editor)
    │       │       │       │       │
    │       │       │       │       ├──→ Phase 6 (Creator + Multilingual)
    │       │       │       │       │
    │       │       │       │       └──→ Phase 7 (Publish + Export + Automation)
    │       │       │       │
    │       │       │       └──→ (parallel) Phase 5, 6, 7
    │       │       │
    │       │       └──→ (parallel) Phase 3, 4
    │       │
    │       └──→ (parallel) Phase 2, 3
    │
    └──→ (parallel) All phases after 0
```

---

## Appendix: Definition of Done (Per Phase)

- [ ] All tasks complete with passing tests
- [ ] Code reviewed (1 approval minimum)
- [ ] CI/CD green on Windows, macOS, Linux
- [ ] Documentation updated (API, config, user-facing)
- [ ] No critical/blocker bugs
- [ ] Performance benchmarks recorded
- [ ] Demo video recorded for stakeholder review

---

*End of Implementation Roadmap*