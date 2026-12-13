"""Central configuration. All secrets come from environment variables (.env)."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def load_config(overrides: dict | None = None) -> dict:
    cfg = {
        "SECRET_KEY": os.getenv("SECRET_KEY") or secrets.token_hex(32),
        "GEMINI_API_KEY": os.getenv("GEMINI_API_KEY", ""),
        "GEMINI_MODEL": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        "GEMINI_TIMEOUT_S": float(os.getenv("GEMINI_TIMEOUT_S", "20")),
        "DATABASE_PATH": os.getenv("DATABASE_PATH", str(BASE_DIR / "rescuebridge.db")),
        "CONTACTS_PATH": str(BASE_DIR / "data" / "contacts.json"),
        "FONT_PATH": str(BASE_DIR / "fonts" / "NotoSansDevanagari-Regular.ttf"),
        "MAX_CONTENT_LENGTH": 10 * 1024 * 1024,  # whole request
        "MAX_IMAGE_BYTES": 8 * 1024 * 1024,
        "MAX_AUDIO_BYTES": 5 * 1024 * 1024,
        "MAX_TEXT_CHARS": 2000,
        "RATE_LIMIT_PER_MIN": int(os.getenv("RATE_LIMIT_PER_MIN", "10")),
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": _bool("SESSION_COOKIE_SECURE", False),
        "TESTING": False,
    }
    if overrides:
        cfg.update(overrides)
    return cfg
