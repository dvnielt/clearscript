# =============================================================================
# Stage 1: Build the React frontend
# =============================================================================
FROM node:24-slim AS frontend-builder

WORKDIR /build/frontend

# Copy package files first to leverage Docker layer caching.
# If package.json and package-lock.json haven't changed, Docker skips npm ci.
COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

# Copy the rest of the frontend source and build it.
# Vite outputs the compiled React app to frontend/dist/ by default.
COPY frontend/ ./

RUN npm run build


# =============================================================================
# Stage 2: Python runtime — serves both the API and the compiled frontend
# =============================================================================
FROM python:3.12-slim-bookworm AS runtime

# Install curl to fetch the uv installer, then clean up apt cache.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install uv — the fast Python package manager used in this project.
RUN curl -LsSf https://astral.sh/uv/install.sh | sh \
    && mv /root/.local/bin/uv /usr/local/bin/uv \
    && chmod +x /usr/local/bin/uv

WORKDIR /app

# Copy Python dependency manifests first.
# uv sync uses pyproject.toml + uv.lock for a fully reproducible install.
# This layer is cached unless pyproject.toml or uv.lock change.
COPY backend/pyproject.toml backend/uv.lock ./

# Install production Python dependencies.
# --no-dev  : skips ruff and black (dev-only tools)
# --frozen  : uses exact versions from uv.lock (no re-resolution)
# --no-cache: avoids writing to uv's download cache (keeps image smaller)
RUN uv sync --no-dev --frozen --no-cache

# Copy backend application source files.
# system_prompt.txt must be in the same directory as transcription.py
# because transcription.py loads it via: Path(__file__).parent / "system_prompt.txt"
COPY backend/app.py backend/transcription.py backend/system_prompt.txt ./

# Copy the compiled React app from Stage 1 into the static/ directory.
# FastAPI's StaticFiles mount (in app.py) looks for this directory by default:
#   _static_dir = os.getenv("STATIC_DIR", "static")
# Since WORKDIR is /app, "static" resolves to /app/static — exactly here.
COPY --from=frontend-builder /build/frontend/dist ./static

# Render injects the PORT environment variable at runtime.
# We default to 10000 (Render's standard port for Docker services).
ENV PORT=10000

# Document the port (Render ignores EXPOSE and uses $PORT instead).
EXPOSE 10000

# Start the FastAPI server.
# Shell form is intentional — the shell expands $PORT at container start time,
# after Render has injected the PORT environment variable.
# "uv run" activates the uv-managed Python environment automatically.
# No --reload flag: this is a production build.
CMD uv run uvicorn app:app --host 0.0.0.0 --port $PORT
