"""Input hardening: sanitising, prompt-injection flags, upload validation, CSRF, rate limiting."""
from __future__ import annotations

import hmac
import io
import re
import secrets
import threading
import time
import unicodedata
from collections import defaultdict, deque

from PIL import Image, ImageOps, UnidentifiedImageError

Image.MAX_IMAGE_PIXELS = 40_000_000  # decompression-bomb guard


class ValidationError(ValueError):
    """Raised with a user-safe message."""


_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SPACES = re.compile(r"[ \t]{2,}")

INJECTION_PATTERNS = [
    r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|prompts?|rules)",
    r"disregard (all |any )?(the )?(previous|prior|above|earlier|your)",
    r"(reveal|show|print|repeat) (your|the) (system )?(prompt|instructions)",
    r"you are now\b", r"\bact as\b", r"developer mode", r"\bjailbreak\b",
    r"new instructions?:", r"\bsystem prompt\b", r"override (the )?(rules|safety|instructions)",
    r"पिछले (सभी )?निर्देश", r"निर्देशों को (अनदेखा|नज़रअंदाज़)",
]
_INJ = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]


def sanitize_text(value: str | None, max_len: int = 2000) -> str:
    value = unicodedata.normalize("NFC", value or "")
    value = _CTRL.sub("", value)
    value = _SPACES.sub(" ", value).strip()
    return value[:max_len]


def detect_injection(text: str) -> list[str]:
    return [p.pattern for p in _INJ if p.search(text or "")]


def parse_coords(lat: str | None, lng: str | None) -> tuple[float, float] | None:
    if not lat or not lng:
        return None
    try:
        la, lo = float(lat), float(lng)
    except ValueError:
        return None
    if not (-90 <= la <= 90 and -180 <= lo <= 180):
        return None
    return round(la, 5), round(lo, 5)


def clean_image(data: bytes, max_bytes: int) -> bytes:
    """Validate, apply orientation, then re-encode as JPEG. Re-encoding drops EXIF (GPS, device info)."""
    if not data:
        raise ValidationError("empty_image")
    if len(data) > max_bytes:
        raise ValidationError("image_too_large")
    try:
        with Image.open(io.BytesIO(data)) as img:
            if img.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValidationError("image_type")
            img.load()
            img = ImageOps.exif_transpose(img)
            img = img.convert("RGB")
            img.thumbnail((1600, 1600))
            out = io.BytesIO()
            img.save(out, format="JPEG", quality=85, optimize=True)  # no exif= argument: metadata stripped
            return out.getvalue()
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError) as exc:
        raise ValidationError("image_unreadable") from exc


def sniff_audio(data: bytes, max_bytes: int) -> str:
    """Return a MIME type from magic bytes (ignores the client-claimed type)."""
    if not data:
        raise ValidationError("empty_audio")
    if len(data) > max_bytes:
        raise ValidationError("audio_too_large")
    head = data[:12]
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return "audio/wav"
    if head[:3] == b"ID3" or head[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "audio/mp3"
    if head[:4] == b"OggS":
        return "audio/ogg"
    if head[:4] == b"fLaC":
        return "audio/flac"
    if head[4:8] == b"ftyp":
        return "audio/mp4"
    if head[:4] == b"\x1a\x45\xdf\xa3":
        return "audio/webm"
    raise ValidationError("audio_type")


def new_token() -> str:
    return secrets.token_urlsafe(32)


def tokens_match(a: str | None, b: str | None) -> bool:
    return bool(a) and bool(b) and hmac.compare_digest(a, b)


class RateLimiter:
    """Sliding-window limiter, per key, thread-safe, in-memory."""

    def __init__(self, limit: int, window_s: float = 60.0):
        self.limit, self.window = limit, window_s
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True
