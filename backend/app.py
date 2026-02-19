import os
import tempfile
from contextlib import asynccontextmanager
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from transcription import TranscriptionService

load_dotenv()


class CleanRequest(BaseModel):
    text: str
    system_prompt: str | None = None


service = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes Groq-powered transcription and LLM service."""
    global service
    print("🚀 Starting AI Transcript App...")

    service = TranscriptionService(
        groq_api_key=os.getenv("GROQ_API_KEY"),
        llm_model=os.getenv("LLM_MODEL", "llama-3.1-8b-instant"),
    )
    print("✅ Ready!")
    yield


app = FastAPI(title="AI Transcript App", lifespan=lifespan)

# CORS - configurable via ALLOWED_ORIGINS (comma-separated) for production
_default_origins = ["http://localhost:3000", "http://localhost:5173"]
_origins = os.getenv("ALLOWED_ORIGINS")
allow_origins = (
    [o.strip() for o in _origins.split(",") if o.strip()]
    if _origins
    else _default_origins
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/status")
async def get_status():
    return {
        "status": "ready" if service else "initializing",
        "llm_model": os.getenv("LLM_MODEL", "llama-3.1-8b-instant"),
        "transcription": "groq/whisper-large-v3-turbo",
    }


@app.get("/api/system-prompt")
async def get_system_prompt():
    if not service:
        raise HTTPException(status_code=503, detail="Service not ready")

    return {"default_prompt": service.get_default_system_prompt()}


@app.post("/api/transcribe")
async def transcribe_audio(
    audio: Annotated[UploadFile, File()],
    language: Annotated[str | None, Form()] = None,
):
    if not service:
        raise HTTPException(
            status_code=503, detail="Service not ready, still initializing"
        )

    # Normalize empty string to None so Whisper auto-detects
    lang = language if language and language.strip() else None

    suffix = os.path.splitext(audio.filename)[1] or ".webm"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await audio.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        raw_text = service.transcribe(tmp_path, language=lang)
        return {"success": True, "text": raw_text}

    except Exception as e:
        print(f"❌ Transcription error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Transcription failed: {str(e)}"
        ) from e

    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


@app.post("/api/clean")
async def clean_text(request: CleanRequest):
    """Blocking LLM cleaning — returns full result at once."""
    if not service:
        raise HTTPException(status_code=503, detail="Service not ready")

    try:
        cleaned_text = service.clean_with_llm(
            request.text, system_prompt=request.system_prompt
        )
        return {"success": True, "text": cleaned_text}

    except Exception as e:
        print(f"❌ LLM cleaning error: {e}")
        raise HTTPException(status_code=500, detail=f"Cleaning failed: {str(e)}") from e


@app.post("/api/clean-stream")
async def clean_text_stream(request: CleanRequest):
    """Streaming LLM cleaning — returns SSE stream of text chunks."""
    if not service:
        raise HTTPException(status_code=503, detail="Service not ready")

    def generate():
        try:
            for chunk in service.clean_with_llm_stream(
                request.text, system_prompt=request.system_prompt
            ):
                # SSE format: data: <chunk>\n\n
                yield f"data: {chunk}\n\n"
            # Signal end of stream
            yield "data: [DONE]\n\n"
        except Exception as e:
            print(f"❌ Streaming LLM error: {e}")
            yield f"data: [ERROR] {str(e)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# Serve static frontend (production: Docker copies frontend/dist to backend/static)
# In local dev, static/ does not exist — Vite serves the frontend separately
_static_dir = os.getenv("STATIC_DIR", "static")
if os.path.isdir(_static_dir):
    app.mount("/", StaticFiles(directory=_static_dir, html=True), name="static")
