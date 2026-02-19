#!/usr/bin/env python3
"""
Uses Groq API for transcription (Whisper large-v3-turbo) and LLM cleaning (llama-3.1-8b-instant).
Groq is OpenAI API-compatible — free tier, fast inference.
Configuration is loaded from .env file.
"""

import os
from pathlib import Path
from typing import Generator

from openai import OpenAI

# Edit system_prompt.txt to change how the LLM cleans transcriptions
PROMPT_FILE = Path(__file__).parent / "system_prompt.txt"
SYSTEM_PROMPT = PROMPT_FILE.read_text().strip()

GROQ_BASE_URL = "https://api.groq.com/openai/v1"


class TranscriptionService:
    """Uses Groq API for Whisper transcription and LLM cleaning. OpenAI SDK-compatible."""

    def __init__(self, groq_api_key: str, llm_model: str):
        self.client = OpenAI(base_url=GROQ_BASE_URL, api_key=groq_api_key)
        self.llm_model = llm_model
        print(f"✅ Groq client ready (LLM: {llm_model})")

    def transcribe(self, audio_file_path: str, language: str | None = None) -> str:
        print(f"🔄 Transcribing with Groq Whisper (language={language or 'auto'})...")

        with open(audio_file_path, "rb") as f:
            response = self.client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=f,
                language=language,  # None = auto-detect
                response_format="text",
            )

        text = response.strip() if isinstance(response, str) else str(response).strip()
        print(f"📝 Raw: {text}")
        return text

    def get_default_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def clean_with_llm_stream(
        self, text: str, system_prompt: str | None = None
    ) -> Generator[str, None, None]:
        """Yields text chunks from the LLM as they stream in."""
        if not text:
            return

        prompt_to_use = system_prompt if system_prompt else SYSTEM_PROMPT
        print("🤖 Streaming LLM cleaning...")

        try:
            stream = self.client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": prompt_to_use},
                    {"role": "user", "content": text},
                ],
                temperature=0.3,
                max_tokens=2000,
                stream=True,
            )

            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta

        except Exception as e:
            print(f"⚠️  LLM error: {e}")
            yield text  # Fallback: yield the raw text

    def clean_with_llm(self, text: str, system_prompt: str | None = None) -> str:
        """Blocking version — returns fully cleaned text."""
        return "".join(self.clean_with_llm_stream(text, system_prompt))
