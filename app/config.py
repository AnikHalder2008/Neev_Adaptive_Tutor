"""Server-side configuration for Patha Adaptive Tutor.

Reads GENIFFY_API_KEY and optional LLM keys from environment variables only.
Never expose API keys to frontend clients.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    geniffy_api_key: str
    gemini_api_key: str
    openai_api_key: str
    llm_provider: str
    port: int

    @property
    def geniffy_configured(self) -> bool:
        key = self.geniffy_api_key.strip()
        return bool(key) and not key.endswith("your_key_here")

    @property
    def active_llm_provider(self) -> str:
        pref = self.llm_provider.strip().lower()
        if pref == "gemini" and self.gemini_api_key:
            return "gemini"
        if pref == "openai" and self.openai_api_key:
            return "openai"
        if pref == "diagnostic":
            return "diagnostic"
        if self.gemini_api_key:
            return "gemini"
        if self.openai_api_key:
            return "openai"
        return "diagnostic"


def get_settings() -> Settings:
    return Settings(
        geniffy_api_key=os.getenv("GENIFFY_API_KEY", "").strip(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        llm_provider=os.getenv("LLM_PROVIDER", "auto").strip(),
        port=int(os.getenv("PORT", "8000")),
    )
