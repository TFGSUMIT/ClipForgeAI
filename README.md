# ClipForge AI

Transform long-form videos into viral short clips with AI-powered analysis, speaker tracking, and automatic editing.

## Features

- 🎬 **Video Import** - Import from YouTube, Twitch, Kick, or local files
- 🎙️ **AI Transcription** - Cloud-based transcription with word-level timestamps
- 🤖 **Smart Clip Detection** - LLM-powered identification of viral moments
- 📱 **Vertical Conversion** - Automatic 9:16 cropping with speaker tracking
- 📝 **Auto Captions** - Word-synced animated captions with multiple styles
- ✂️ **Embedded Editor** - Non-destructive timeline editor for fine-tuning
- 📤 **Export & Publish** - Batch export with platform presets, YouTube upload

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    ClipForge AI Desktop                      │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────────┐  │
│  │  Tauri 2    │◄──►│  React 18   │    │  Python FastAPI │  │
│  │  (Rust)     │    │  + TypeScript│   │  + Workers      │  │
│  └─────────────┘    └─────────────┘    └─────────────────┘  │
│       │                   │                    │             │
│       └───────────────────┴────────────────────┘             │
│                           │                                   │
│              ┌─────────────────────────────┐                 │
│              │   Local Storage & Queue      │                 │
│              │  ┌─────────┐  ┌──────────┐  │                 │
│              │  │ SQLite  │  │  Files   │  │                 │
│              │  │(metadata)│  │(videos,  │  │                 │
│              │  │         │  │ clips,   │  │                 │
│              │  │         │  │transcripts)           │
│              │  └─────────┘  └──────────┘  │                 │
│              └─────────────────────────────┘                 │
└─────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Desktop Shell | Tauri 2 (Rust) |
| Frontend | React 18 + TypeScript + Vite |
| Styling | Tailwind CSS 4 |
| Backend | Python FastAPI |
| Database | SQLite |
| Video Processing | FFmpeg |
| AI Transcription | OpenRouter / OpenAI / Groq |
| AI Scoring | OpenRouter (Claude, GPT, Gemini) |

## Prerequisites

- **Node.js** 20+
- **Rust** 1.75+ (via rustup)
- **Python** 3.12+
- **FFmpeg** (in PATH or specify in settings)
- **Git**

## Quick Start

### 1. Clone and Install

```bash
git clone https://github.com/TFGSUMIT/ClipForgeAI.git
cd ClipForgeAI

# Install frontend dependencies
cd ui
npm install

# Install Python dependencies
cd ../python
pip install -r requirements.txt

# Copy environment template
cd ..
cp .env.example .env
# Edit .env with your API keys
```

### 2. Configure API Keys

Edit `.env` and add your API keys:

```env
OPENROUTER_API_KEY=sk-or-v1-xxxxx
OPENAI_API_KEY=sk-xxxxx
# ... other keys
```

### 3. Development Mode

```bash
# Terminal 1: Start Python backend
cd python
python main.py

# Terminal 2: Start Tauri dev
cd ui
npm run tauri dev
```

### 4. Production Build

```bash
# Build frontend
cd ui
npm run build

# Build Tauri app
cd ../src-tauri
cargo tauri build
```

## Project Structure

```
ClipForgeAI/
├── ui/                    # React frontend
│   ├── src/
│   │   ├── components/    # Reusable UI components
│   │   ├── pages/         # Page components
│   │   ├── hooks/         # Custom React hooks
│   │   ├── store/         # Zustand state management
│   │   ├── types/         # TypeScript types
│   │   └── utils/         # Utility functions
│   ├── package.json
│   └── vite.config.ts
├── src-tauri/             # Tauri/Rust backend
│   ├── src/
│   │   ├── main.rs        # Entry point
│   │   ├── sidecar.rs     # Python process management
│   │   ├── ipc.rs         # Tauri commands
│   │   ├── store.rs       # Persistent storage
│   │   ├── ffmpeg.rs      # FFmpeg detection
│   │   └── python.rs      # Python detection
│   ├── Cargo.toml
│   └── tauri.conf.json
├── python/                # Python FastAPI backend
│   ├── main.py            # App entry point
│   ├── config.py          # Configuration management
│   ├── database/          # SQLite models & setup
│   ├── api/               # REST API routes
│   │   ├── routes/        # API endpoints
│   │   └── websocket.py   # WebSocket progress
│   ├── workers/           # Background workers
│   └── utils/             # Utilities
├── config/                # Configuration templates
├── data/                  # Runtime data (gitignored)
├── docs/                  # Documentation
└── .env.example           # Environment template
```

## Configuration

Settings are stored in `config.toml` (OS-specific location):

- **Windows**: `%APPDATA%/ClipForge/config.toml`
- **macOS**: `~/Library/Application Support/ClipForge/config.toml`
- **Linux**: `~/.config/ClipForge/config.toml`

Key settings:
- Data directory
- Video encoder preferences
- Transcription provider & model
- AI scoring weights
- Clip output settings
- Queue behavior
- API keys (stored in OS keychain)

## Development

### Running Tests

```bash
# Python tests
cd python
pytest

# Frontend tests
cd ui
npm run test

# Rust tests
cd src-tauri
cargo test
```

### Code Quality

```bash
# Python
cd python
ruff check .
black .

# Frontend
cd ui
npm run lint

# Rust
cd src-tauri
cargo clippy
```

## Building for Distribution

```bash
# Windows (MSIX/EXE)
cargo tauri build --target x86_64-pc-windows-msvc

# macOS (DMG)
cargo tauri build --target x86_64-apple-darwin

# Linux (AppImage)
cargo tauri build --target x86_64-unknown-linux-gnu
```

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## Support

- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions
- **Documentation**: `/docs` folder

---

Built with ❤️ by the ClipForge AI Team