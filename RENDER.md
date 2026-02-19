# Deploying ClearScript to Render

This guide walks you through deploying ClearScript to [Render](https://render.com) as a **single Docker Web Service** — free tier, no credit card required.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Docker build (on Render's build servers)               │
│                                                         │
│  Stage 1 — node:24-slim (frontend-builder)              │
│    npm ci && npm run build → /build/frontend/dist/      │
│                                                         │
│  Stage 2 — python:3.12-slim-bookworm (runtime)          │
│    uv sync (Python deps)                                │
│    COPY backend/*.py  → /app/                           │
│    COPY dist/         → /app/static/   ◄── key step     │
└─────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│  Running container (Render Web Service)                 │
│                                                         │
│  uvicorn app:app --host 0.0.0.0 --port $PORT            │
│                                                         │
│  GET  /            → React SPA (served by StaticFiles)  │
│  POST /api/transcribe  → Groq Whisper STT               │
│  POST /api/clean-stream → Groq LLM (SSE streaming)      │
│  GET  /api/status       → health check                  │
└─────────────────────────────────────────────────────────┘
```

Everything runs in **one container on one port** — no reverse proxy, no separate static CDN, no CORS issues.

---

## Prerequisites

| Requirement | Where to get it |
|---|---|
| GitHub account | [github.com](https://github.com) |
| Render account | [render.com](https://render.com) — free, no card needed |
| Groq API key | [console.groq.com](https://console.groq.com) — free tier (14,400 req/day) |
| Your repo pushed to GitHub | `git push origin main` |

> **Important:** Make sure `backend/uv.lock` is committed to your repo. The Dockerfile uses `--frozen`, which requires the lock file to exist.
>
> Verify: `git ls-files backend/uv.lock` — if it prints the path, you're good.

---

## Option A: Blueprint Deploy (Recommended — One Click)

The repo includes a `render.yaml` Blueprint that automates service configuration.

### Steps

1. **Push all files to GitHub**
   ```bash
   git add Dockerfile .dockerignore render.yaml RENDER.md
   git commit -m "Add Render deployment files"
   git push origin main
   ```

2. **Go to your Render dashboard**
   → [dashboard.render.com](https://dashboard.render.com)

3. **Click → New → Blueprint**

4. **Connect your GitHub repo**
   - Authorise Render to access your GitHub (first time only)
   - Search for and select your `clearscript` (or whatever you named it) repo
   - Click **Connect**

5. **Enter your secret**
   Render reads `render.yaml` and sees that `GROQ_API_KEY` has `sync: false` — it will show a form field asking you to enter the value.
   - Paste your Groq API key (starts with `gsk_...`)
   - Click **Apply**

6. **Wait for the build**
   Render will:
   - Clone your repo
   - Run the multi-stage Docker build (~3–5 minutes first time)
   - Start the container
   - Run the health check against `/api/status`

7. **Visit your app**
   Once the status turns green, click the URL at the top of the service page (e.g. `https://clearscript.onrender.com`).

   Test the health endpoint first:
   ```
   https://clearscript.onrender.com/api/status
   ```
   You should see:
   ```json
   {"status": "ready", "llm_model": "llama-3.1-8b-instant", "transcription": "groq/whisper-large-v3-turbo"}
   ```

---

## Option B: Manual Deploy (Dashboard Only)

Use this if you prefer not to use `render.yaml`.

1. Go to [dashboard.render.com](https://dashboard.render.com) → **New → Web Service**

2. **Connect your GitHub repo** and select it

3. **Configure the service:**

   | Setting | Value |
   |---|---|
   | Name | `clearscript` (or any name) |
   | Region | Pick the one closest to you |
   | Branch | `main` |
   | Runtime | **Docker** |
   | Dockerfile Path | `./Dockerfile` |
   | Plan | **Free** |

4. **Add environment variables** (under the "Environment" section):

   | Key | Value | Notes |
   |---|---|---|
   | `GROQ_API_KEY` | `gsk_...` | Paste your actual key |
   | `LLM_MODEL` | `llama-3.1-8b-instant` | Or `llama-3.3-70b-versatile` for higher quality |
   | `STATIC_DIR` | `static` | Tells FastAPI where to find the compiled React app |

5. **Set the Health Check Path** → `/api/status`

6. Click **Create Web Service**

---

## First Deploy Expectations

| Phase | What you'll see in logs | Duration |
|---|---|---|
| Cloning | `Cloning into '/repo'...` | ~5s |
| Stage 1 (Node) | `npm ci`, `npm run build`, Vite output | ~60–90s |
| Stage 2 (Python) | `uv sync`, package downloads | ~60–120s |
| Startup | `🚀 Starting AI Transcript App...`, `✅ Ready!` | ~5s |
| Health check | `GET /api/status → 200` | immediate |

**Total: roughly 3–5 minutes** on first deploy. Subsequent deploys are faster because Render caches Docker layers.

---

## Free Tier Limitations

| Limit | Detail |
|---|---|
| **Sleep after inactivity** | Container spins down after ~15 minutes of no requests |
| **Cold start** | First request after sleep takes ~20–40 seconds (Render is waking the container) |
| **RAM** | 512 MB |
| **CPU** | 0.1 vCPU (shared) |
| **Bandwidth** | 100 GB/month outbound |
| **Build minutes** | 500 free minutes/month |

**The cold start delay is normal.** After the first request the app responds instantly. The React frontend will show a loading spinner or appear to hang during cold start — this is expected.

---

## Upgrading to Paid (Remove Sleep)

If the 15-minute sleep is annoying (especially for demos), upgrade the service to **Starter** ($7/month):

1. Go to your service → **Settings** → **Plan**
2. Select **Starter**
3. Click **Save Changes**

This gives you: always-on (no sleep), 512 MB RAM, 0.5 CPU.

---

## Redeploying

### Automatic (recommended)
Push to your connected branch → Render automatically rebuilds and redeploys:
```bash
git push origin main
```

### Manual
In the Render dashboard → your service → **Manual Deploy** → **Deploy latest commit**

### After changing environment variables
Environment variable changes take effect on the **next deploy**. Trigger a manual deploy after updating any env vars.

---

## Troubleshooting

### Build fails: `ERROR: failed to read dockerfile`
**Cause:** Render can't find the Dockerfile.
**Fix:** In your service settings, confirm the **Dockerfile Path** is `./Dockerfile` (relative to repo root).

---

### Build fails: `uv.lock not found` or `--frozen requires uv.lock`
**Cause:** `backend/uv.lock` is not committed to your repo.
**Fix:**
```bash
git add backend/uv.lock
git commit -m "Track uv.lock for reproducible builds"
git push
```

---

### Build fails: `npm ci` error or `package-lock.json not found`
**Cause:** `frontend/package-lock.json` is gitignored or missing.
**Fix:**
```bash
cd frontend
npm install          # generates package-lock.json
git add package-lock.json
git commit -m "Add package-lock.json"
git push
```

---

### Health check fails / service never goes green
**Cause:** The `/api/status` endpoint isn't responding within the timeout.
**Fix:**
1. Click **Logs** in the Render dashboard and look for Python errors
2. Most common cause: `GROQ_API_KEY` is missing or wrong — the service logs `KeyError` or `AuthenticationError`
3. Check that your Groq key starts with `gsk_` and was pasted without extra spaces

---

### App loads but transcription fails with `401 Unauthorized`
**Cause:** `GROQ_API_KEY` is set to a wrong or expired value.
**Fix:**
1. Go to [console.groq.com](https://console.groq.com) → **API Keys** → generate a new key
2. In Render dashboard → your service → **Environment** → update `GROQ_API_KEY`
3. Trigger a manual redeploy

---

### App loads but shows blank page / 404 on reload
**Cause:** React Router routes (if any) return 404 when the page is hard-refreshed.
**Fix:** FastAPI's `StaticFiles(html=True)` already handles this by serving `index.html` for all unmatched routes. If you still see 404, confirm `STATIC_DIR=static` is set and the build logs show files being copied to `/app/static/`.

---

### Cold start takes longer than 60 seconds
**Cause:** Groq client initialisation or first model warm-up.
**Fix:** This is normal for the very first request after a sleep. Subsequent requests are fast. Upgrade to Starter plan to eliminate sleep entirely.

---

## Custom Domain

1. In your Render service → **Settings** → **Custom Domains** → **Add Custom Domain**
2. Enter your domain (e.g. `clearscript.yourdomain.com`)
3. Render shows you a CNAME record to add to your DNS provider
4. Add the CNAME, wait for DNS propagation (~5–30 minutes)
5. Render automatically provisions a free TLS certificate via Let's Encrypt

---

## Quick Reference

### Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | ✅ Yes | — | Your Groq API key (`gsk_...`) |
| `LLM_MODEL` | No | `llama-3.1-8b-instant` | LLM used for transcript cleaning |
| `STATIC_DIR` | No | `static` | Directory FastAPI serves React from |
| `ALLOWED_ORIGINS` | No | localhost origins | Comma-separated CORS origins (not needed for single-container deploy) |
| `PORT` | No | `10000` | Injected automatically by Render — do not set manually |

### Useful Links

| Resource | URL |
|---|---|
| Render Dashboard | [dashboard.render.com](https://dashboard.render.com) |
| Render Docs (Docker) | [render.com/docs/docker](https://render.com/docs/docker) |
| Render Blueprint Docs | [render.com/docs/blueprint-spec](https://render.com/docs/blueprint-spec) |
| Groq Console | [console.groq.com](https://console.groq.com) |
| Groq Model List | [console.groq.com/docs/models](https://console.groq.com/docs/models) |

### API Endpoints (once deployed)

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/status` | Health check — returns service status |
| `GET` | `/api/system-prompt` | Returns the default LLM system prompt |
| `POST` | `/api/transcribe` | Upload audio → raw transcript text |
| `POST` | `/api/clean` | Clean transcript text (blocking) |
| `POST` | `/api/clean-stream` | Clean transcript text (SSE streaming) |
