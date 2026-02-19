# ClearScript — AI Voice Transcription

> Record audio, upload a file, or paste text — get a clean, AI-polished transcript in seconds. Powered by Groq's free API.

**Features:**
- Real-time voice recording (hold `V` to record)
- Drag-and-drop or file-picker audio upload (MP3, WAV, M4A, WebM, OGG)
- Paste raw text for LLM cleaning without audio
- Live streaming transcript — watch words appear as the AI types them
- 13-language support (auto-detect or manual selection)
- Customizable AI cleaning prompt
- Export transcript as `.txt`
- 100% free to run (Groq free tier: 14,400 requests/day)
- Dark mode UI

---

## What It Does

1. **You speak or upload audio.** ClearScript sends your audio to Groq's cloud Whisper model (`whisper-large-v3-turbo`), which converts speech to raw text almost instantly.

2. **The raw transcript is cleaned by an LLM.** Groq runs `llama-3.1-8b-instant` to strip filler words ("um", "uh", "like, you know"), fix grammar, and produce clean readable text. This streams back to your browser token-by-token in real time, so you see a blinking cursor as the AI writes.

3. **You copy or export the result.** Both the raw and cleaned transcripts are shown. Copy to clipboard or download as `.txt`.

---

## Tech Stack

### Overview Table

| Layer | Technology | Version |
|---|---|---|
| Frontend framework | React | 19.2 |
| Type safety | TypeScript | 5.9 |
| Build tool | Vite | 7.1 |
| Styling | CSS Modules | — |
| Icons | lucide-react | 0.552 |
| Backend framework | FastAPI | 0.115+ |
| ASGI server | Uvicorn | 0.32+ |
| Python package manager | uv | latest |
| AI API | Groq | (free cloud) |
| Speech-to-text model | Whisper large-v3-turbo | via Groq |
| LLM model | llama-3.1-8b-instant | via Groq |
| HTTP client (Python) | openai SDK | 1.0+ |
| Streaming protocol | Server-Sent Events (SSE) | — |

---

### Why Each Technology?

#### React 19
React is the industry-standard JavaScript UI library. It lets you build the interface as a set of **components** — small, reusable pieces of UI (like `RecordButton`, `UploadZone`, `TranscriptionResults`) that each manage their own state and rendering. When something changes (e.g. the transcript text updates mid-stream), React figures out the minimal DOM change needed, keeping the UI fast.

React 19 is the latest stable version and includes performance improvements and better async support.

#### TypeScript 5.9
TypeScript adds **static type checking** on top of JavaScript. Every variable, function parameter, and API response has a declared type. This catches bugs at development time instead of runtime — for example, if you accidentally pass a `null` value where a `string` is expected, TypeScript will show an error before you even run the code. The `frontend/src/types/index.ts` file defines all the shared types used across the app.

#### Vite 7
Vite is the **build tool and development server**. In development, it serves your frontend files and — critically — proxies any request starting with `/api` to the Python backend on port 8000. This means the frontend only needs to know one URL (`localhost:3000`) and can talk to the backend without CORS issues during development.

Vite is much faster than older tools like Create React App (webpack) because it uses native ES modules in the browser during dev — no bundling needed until production.

#### CSS Modules
Instead of one giant CSS file, every component has its own `.module.css` file (e.g. `RecordButton.module.css`). CSS Modules automatically **scope class names** to their component, so `.button` in `RecordButton.module.css` never conflicts with `.button` in another file. This eliminates an entire class of CSS bugs without needing a framework like Tailwind or styled-components.

#### lucide-react
A lightweight icon library (Mic, Upload, Sparkles, Copy, etc.) that ships as React SVG components. Each icon is tree-shaken — only the icons you actually import are included in the final bundle.

#### Python 3.12
Python is used for the backend because it has the best ecosystem for AI/ML work. Python 3.12 specifically is required because the code uses `str | None` union type syntax (new in 3.10+) and other modern features. The backend is very lean — it's essentially just a thin API layer that calls Groq.

#### FastAPI
FastAPI is a modern Python web framework that is:
- **Fast to write** — you declare endpoints as regular Python functions with type hints, and FastAPI generates all the validation and OpenAPI docs automatically
- **Async-native** — built on Python's `asyncio`, so it can handle many requests concurrently without blocking
- **Streaming-friendly** — the `StreamingResponse` class makes it trivial to send Server-Sent Events for real-time output

The Pydantic models in `app.py` (`CleanRequest`) automatically validate incoming JSON and give you typed data inside the handler.

#### Uvicorn
Uvicorn is the **ASGI server** that actually runs FastAPI and listens for HTTP connections. Think of FastAPI as the "what to do with requests" logic, and Uvicorn as the "listen on port 8000 and hand requests to FastAPI" layer. The `--reload` flag during development makes it auto-restart when you change Python files.

#### uv
`uv` is a modern Python package manager written in Rust — it's dramatically faster than `pip` and handles virtual environments automatically. When you run `uv sync`, it reads `pyproject.toml`, creates a `.venv`, and installs all dependencies. When you run `uv run uvicorn ...`, it activates the venv automatically. No need to manually `source .venv/bin/activate`.

#### Groq API
Groq provides cloud AI inference on custom hardware (LPUs — Language Processing Units) that is **extremely fast** and has a **generous free tier** (14,400 requests/day, no credit card required). Groq hosts two things this app uses:

1. **`whisper-large-v3-turbo`** — OpenAI's Whisper model for speech-to-text. Supports 99 languages. Much faster than running Whisper locally.
2. **`llama-3.1-8b-instant`** — Meta's Llama 3.1 8B model for text cleaning. Small enough to be fast, capable enough to fix grammar and remove filler words reliably.

#### OpenAI SDK (used with Groq)
The Python `openai` package is used as the HTTP client to call Groq — **not** OpenAI itself. Groq's API is 100% compatible with OpenAI's API format (same endpoints, same request/response shape). The only difference is the base URL:

```python
# This calls Groq, not OpenAI:
client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=groq_api_key)
```

This means you can switch providers (e.g. to actual OpenAI, or any other OpenAI-compatible provider) by just changing the base URL and API key — zero code changes to the logic.

#### Server-Sent Events (SSE)
SSE is a browser protocol for **one-way streaming from server to client over HTTP**. When you ask the LLM to clean your transcript, the backend opens a streaming response and pushes text chunks as they come out of the LLM — each chunk formatted as `data: <text>\n\n`. The frontend reads these with the Fetch API's `ReadableStream` and appends each chunk to the state, giving you the live-typing effect.

SSE was chosen over WebSockets because it's simpler (one-directional, works over regular HTTP), and the browser handles reconnection automatically. It's the right tool for this use case.

---

## Project Structure

```
local-ai-transcript-app/
│
├── backend/                        # Python FastAPI server
│   ├── app.py                      # API endpoints (transcribe, clean, clean-stream)
│   ├── transcription.py            # TranscriptionService: Groq Whisper + LLM calls
│   ├── system_prompt.txt           # The prompt that instructs the LLM how to clean text
│   ├── pyproject.toml              # Python dependencies and project config
│   ├── uv.lock                     # Locked dependency versions (commit this)
│   ├── .env                        # Your secrets — NEVER commit this (gitignored)
│   └── .env.example                # Template showing what .env should contain
│
├── frontend/                       # React + TypeScript app
│   ├── src/
│   │   ├── App.tsx                 # Root component — all state lives here
│   │   ├── App.module.css          # App-level layout styles
│   │   ├── index.css               # Global styles (body, scrollbars, etc.)
│   │   ├── main.tsx                # React entry point (renders <App /> into the DOM)
│   │   ├── components/             # One folder = one component + its CSS
│   │   │   ├── Header.tsx          # App title and subtitle
│   │   │   ├── RecordButton.tsx    # Record / Stop / Processing button
│   │   │   ├── UploadZone.tsx      # Drag-and-drop + file picker
│   │   │   ├── TextInputZone.tsx   # Paste raw text input
│   │   │   ├── SettingsPanel.tsx   # LLM toggle, language picker, system prompt
│   │   │   ├── TranscriptionResults.tsx  # Shows raw + cleaned text, export button
│   │   │   ├── TextBox.tsx         # Reusable textarea/display box
│   │   │   ├── Box.tsx             # Reusable card container with optional header
│   │   │   ├── ErrorMessage.tsx    # Dismissible error banner
│   │   │   └── Spinner.tsx         # Loading spinner animation
│   │   ├── styles/
│   │   │   └── variables.css       # All CSS custom properties (colors, spacing, etc.)
│   │   └── types/
│   │       └── index.ts            # TypeScript interfaces for all props and API responses
│   ├── vite.config.ts              # Vite config: dev server port, API proxy to backend
│   ├── tsconfig.json               # TypeScript compiler config
│   ├── package.json                # npm dependencies and scripts
│   └── index.html                  # HTML shell (Vite injects the React bundle here)
│
├── .devcontainer/                  # VS Code Dev Container config (optional)
│   ├── devcontainer.json           # Container settings, extensions, port forwarding
│   ├── docker-compose.yml          # Docker services definition
│   ├── Dockerfile                  # Container image (Python 3.12 + Node 24 + uv)
│   └── post-create.sh              # Auto-setup script (runs after container creation)
│
├── .gitignore                      # Excludes .env, node_modules, .venv, etc.
└── README.md                       # This file
```

---

## Prerequisites

Install these before starting:

| Tool | Version | Install |
|---|---|---|
| **Git** | any | [git-scm.com](https://git-scm.com) |
| **Node.js** | 24.0.0+ | [nodejs.org](https://nodejs.org) (use the LTS installer) |
| **Python** | 3.12+ | [python.org](https://www.python.org/downloads/) |
| **uv** | latest | See below |

**Install uv (Python package manager):**

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Verify everything is installed:

```bash
git --version
node --version    # should show v24.x.x or higher
python --version  # should show 3.12.x or higher
uv --version
```

---

## Getting Started (Local Setup)

### Step 1 — Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
cd YOUR_REPO_NAME
```

### Step 2 — Get a free Groq API key

1. Go to [console.groq.com](https://console.groq.com) and create a free account
2. Navigate to **API Keys** and click **Create API Key**
3. Copy the key — it starts with `gsk_`

The free tier gives you **14,400 requests per day** with no credit card required.

### Step 3 — Configure the backend

```bash
cd backend

# Copy the example env file
cp .env.example .env
```

Open `backend/.env` in any text editor and replace the placeholder with your actual key:

```env
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxx
LLM_MODEL=llama-3.1-8b-instant
```

### Step 4 — Install Python dependencies

Still inside the `backend/` folder:

```bash
uv sync
```

This creates a `.venv` virtual environment and installs all dependencies from `pyproject.toml`. You only need to run this once (or again if dependencies change).

### Step 5 — Start the backend server

```bash
uv run uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

You should see:

```
🚀 Starting AI Transcript App...
✅ Groq client ready (LLM: llama-3.1-8b-instant)
✅ Ready!
INFO:     Uvicorn running on http://0.0.0.0:8000
```

Leave this terminal running. Open a new terminal for the frontend.

### Step 6 — Install frontend dependencies

```bash
cd frontend
npm install
```

This installs all packages from `package.json` into `node_modules/`. You only need to run this once.

### Step 7 — Start the frontend

```bash
npm run dev
```

You should see:

```
  VITE v7.x.x  ready in xxx ms

  ➜  Local:   http://localhost:3000/
```

### Step 8 — Open the app

Open your browser and navigate to **[http://localhost:3000](http://localhost:3000)**

You now have two servers running:
- **Frontend** at `localhost:3000` — the React UI you interact with
- **Backend** at `localhost:8000` — the FastAPI server (Vite automatically proxies all `/api/*` requests to it, so you never need to touch port 8000 directly)

---

## Getting Started (VS Code Dev Container)

If you use VS Code with Docker, you can skip the manual setup above and use the pre-configured Dev Container instead.

**Requirements:**
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- [VS Code](https://code.visualstudio.com/) with the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
- Host machine: 4+ CPU cores, 16 GB RAM, 32 GB free disk

**Steps:**

1. Open the project folder in VS Code
2. When prompted "Reopen in Container", click **Reopen in Container** — or press `F1` and search "Dev Containers: Reopen in Container"
3. Wait for the container to build and run `post-create.sh` (this automatically installs all dependencies)
4. Add your Groq API key to `backend/.env`
5. Open two terminals inside VS Code:

```bash
# Terminal 1 — Backend
cd backend && uv run uvicorn app:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Frontend
cd frontend && npm run dev
```

6. VS Code will offer to open `localhost:3000` in your browser automatically

---

## Environment Variables

All backend configuration lives in `backend/.env` (gitignored — never committed to source control).

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | Yes | — | Your Groq API key. Get one free at [console.groq.com](https://console.groq.com) |
| `LLM_MODEL` | No | `llama-3.1-8b-instant` | The Groq LLM model used to clean transcripts |

**Available LLM models on Groq (free tier):**

| Model | Speed | Quality | Best For |
|---|---|---|---|
| `llama-3.1-8b-instant` | Fastest | Good | Default — daily transcription use |
| `llama-3.3-70b-versatile` | Slower | Higher | Long or complex transcripts |
| `gemma2-9b-it` | Fast | Good | Alternative option |

Change the model by editing `LLM_MODEL` in `backend/.env` and restarting the backend.

---

## How It Works

### Architecture

```
Browser (localhost:3000)
        │
        │  HTTP requests to /api/*
        ▼
Vite Dev Server (proxy)
        │
        │  forwards to localhost:8000
        ▼
FastAPI Backend (localhost:8000)
        │
        ├── POST /api/transcribe ──► Groq Whisper API
        │                            (whisper-large-v3-turbo)
        │                            Returns: raw text string
        │
        └── POST /api/clean-stream ─► Groq LLM API
                                      (llama-3.1-8b-instant)
                                      Returns: SSE token stream
```

### Full Data Flow

**Recording or uploading audio:**
When you click "Start Recording" or drop a file, the frontend captures audio as a `Blob` (binary data) and packages it into a `FormData` object along with the selected language code. This is sent as a `multipart/form-data` POST to `/api/transcribe`.

**Transcription:**
The FastAPI backend receives the file, saves it temporarily, and calls Groq's Whisper endpoint:
```python
response = self.client.audio.transcriptions.create(
    model="whisper-large-v3-turbo",
    file=f,
    language=language,   # e.g. "es" for Spanish, None = auto-detect
    response_format="text",
)
```
Groq runs Whisper in the cloud and returns the raw transcript as a string. The temp file is deleted immediately.

**LLM cleaning (streaming):**
The frontend sends the raw text to `/api/clean-stream`. The backend opens a streaming LLM call with `stream=True` and yields each token as a Server-Sent Event:
```
data: Hello\n\n
data:  world\n\n
data: [DONE]\n\n
```
The frontend reads this stream using the browser's `ReadableStream` API, appending each chunk to the displayed text in real time. This is why the transcript appears to "type itself."

**Display:**
The `TranscriptionResults` component shows:
- **Original Transcription** — the raw Whisper output (collapsible)
- **Cleaned Transcription** — the LLM-polished version with word count, reading time, and an Export `.txt` button

---

## Available Scripts

### Backend

```bash
# Install all dependencies (run once, or after editing pyproject.toml)
cd backend && uv sync

# Start the development server (auto-reloads on file changes)
cd backend && uv run uvicorn app:app --reload --host 0.0.0.0 --port 8000

# Format Python code
cd backend && uv run black .

# Lint Python code
cd backend && uv run ruff check .

# Lint and auto-fix
cd backend && uv run ruff check --fix .
```

### Frontend

```bash
# Install all dependencies (run once, or after editing package.json)
cd frontend && npm install

# Start the development server with hot reload
cd frontend && npm run dev

# Build for production (outputs to frontend/dist/)
cd frontend && npm run build

# Preview the production build locally
cd frontend && npm run preview

# TypeScript type-check only (no output files)
cd frontend && npm run type-check

# Lint with ESLint
cd frontend && npm run lint

# Auto-fix lint issues
cd frontend && npm run lint:fix

# Format with Prettier
cd frontend && npm run format
```

---

## Customization

### Change the AI cleaning instructions

Edit `backend/system_prompt.txt`. This file contains the instructions the LLM receives before it cleans your transcript. The default removes filler words and fixes grammar. You could customize it to:

- Keep technical jargon and acronyms intact
- Format output as bullet points or numbered lists
- Summarize instead of clean
- Output in a different language than the input

Restart the backend after editing this file.

### Upgrade the LLM model

In `backend/.env`, set a more capable model for higher quality output:

```env
LLM_MODEL=llama-3.3-70b-versatile
```

Restart the backend. No code changes needed.

### Add more languages to the dropdown

In `frontend/src/components/SettingsPanel.tsx`, add entries to the `LANGUAGES` array:

```typescript
{ code: 'nl', label: '🇳🇱 Dutch' },
{ code: 'sv', label: '🇸🇪 Swedish' },
```

Language codes follow [ISO 639-1](https://en.wikipedia.org/wiki/List_of_ISO_639_language_codes). `whisper-large-v3-turbo` supports 99 languages.

### Switch to a different AI provider

Because the app uses the OpenAI SDK with a custom `base_url`, switching providers requires changing only two values in `backend/transcription.py`:

```python
# Current (Groq — free):
client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=groq_api_key)
# whisper model: "whisper-large-v3-turbo"

# OpenAI (paid, highest quality):
client = OpenAI(api_key="sk-...")
# whisper model: "whisper-1"

# Local Ollama (no internet required, LLM only — no Whisper):
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
```

---

## API Reference

All endpoints are served by FastAPI on port 8000. During development the Vite proxy lets you call them via `localhost:3000/api/*`.

### `GET /api/status`
Health check. Returns current service configuration.

```json
{ "status": "ready", "llm_model": "llama-3.1-8b-instant", "transcription": "groq/whisper-large-v3-turbo" }
```

### `GET /api/system-prompt`
Returns the current system prompt from `system_prompt.txt`.

```json
{ "default_prompt": "You are a transcript editor..." }
```

### `POST /api/transcribe`
Transcribes an audio file.

**Request:** `multipart/form-data`

| Field | Type | Required | Description |
|---|---|---|---|
| `audio` | File | Yes | Audio file (MP3, WAV, M4A, WebM, OGG) |
| `language` | string | No | ISO 639-1 code (e.g. `"es"`). Omit for auto-detect. |

**Response:**
```json
{ "success": true, "text": "raw transcript text here" }
```

### `POST /api/clean`
Cleans text with the LLM. Blocking — returns only when fully complete.

**Request:** `application/json`
```json
{ "text": "raw transcript", "system_prompt": "optional custom prompt" }
```

**Response:**
```json
{ "success": true, "text": "cleaned transcript" }
```

### `POST /api/clean-stream`
Cleans text with the LLM. Returns a **Server-Sent Events** stream for real-time display.

**Request:** Same JSON body as `/api/clean`

**Response:** `text/event-stream`
```
data: Cleaned \n\n
data: text \n\n
data: appears \n\n
data: here.\n\n
data: [DONE]\n\n
```

Each `data:` line is a text fragment. `[DONE]` signals stream completion. `[ERROR] <msg>` signals a failure.

---

## Troubleshooting

**"Microphone access denied"**
Your browser blocked microphone access. Click the lock/mic icon in the address bar, allow microphone access, and refresh the page.

**Transcription fails with an auth error**
Your `GROQ_API_KEY` in `backend/.env` is missing or incorrect. Verify it starts with `gsk_` and has no surrounding quotes or spaces.

**"Service not ready, still initializing"**
The backend is still starting. Wait a few seconds and try again. Check the backend terminal for any error messages.

**Frontend can't reach the backend**
Confirm both servers are running — the backend on port 8000 and the frontend (`npm run dev`) on port 3000. The Vite proxy only works when Vite is running; opening `index.html` directly from the filesystem will not work.

**Audio file upload fails**
The accepted formats are `.mp3`, `.wav`, `.m4a`, `.webm`, `.ogg`. Video files like `.mp4` are not accepted even if they contain audio. Convert with [ffmpeg](https://ffmpeg.org/): `ffmpeg -i input.mp4 output.mp3`

**Groq rate limit errors**
The free tier has per-minute limits in addition to the daily cap. If you hit a rate limit, wait 60 seconds and try again. For high-volume use, upgrade to a Groq paid plan or switch to a self-hosted model.

**`uv sync` fails with a Python version error**
Ensure Python 3.12+ is installed and on your PATH. Check with `python --version` or `python3 --version`. If you have multiple versions, you can specify the path: `uv sync --python python3.12`.
