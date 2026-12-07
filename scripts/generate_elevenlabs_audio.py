#!/usr/bin/env python3
"""ElevenLabs TTS v1 Audio Pipeline & Narration Manifest Manager (ROC van Amsterdam).

Pure Python 3.12 standard library (python3 -I safe, zero third-party imports).
Manages assets/audio/narration-manifest.json (200 Dutch narration clips across
MBO Niveau 1–4 × Week 1–5) and synthesizes teacher-voice MP3 narration via the
official ElevenLabs REST API v1.
"""

from __future__ import annotations

import argparse
import concurrent.futures
from datetime import datetime, timezone
import email.utils
import hashlib
import http.client
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import threading
import time
from typing import Any, Callable
import urllib.error
import urllib.parse
import urllib.request

# ---------------------------------------------------------------------------
# Constants & Authoritative ElevenLabs REST API v1 Rules
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST_PATH = REPO_ROOT / "assets" / "audio" / "narration-manifest.json"
DEFAULT_OUT_DIR = REPO_ROOT / "assets" / "audio"
DEFAULT_LESSON_DATA_PATH = REPO_ROOT / "src" / "lessons" / "lesson-data.js"
DEFAULT_MEDIA_SCRIPT_PATH = REPO_ROOT / "scripts" / "build_media.py"

DEFAULT_API_BASE_URL = "https://api.elevenlabs.io"
DEFAULT_MODEL_ID = "eleven_multilingual_v2"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"
DEFAULT_MANIFEST_UPDATED_AT = "2026-12-07T00:00:00Z"

MODELS_WITH_LANGUAGE_CODE: frozenset[str] = frozenset(
    {"eleven_flash_v2_5", "eleven_turbo_v2_5", "eleven_v3", "eleven_v4"}
)
MODELS_WITHOUT_SPEED: frozenset[str] = frozenset({"eleven_v3", "eleven_v4"})
MODEL_MAX_CHARS: dict[str, int] = {
    "eleven_multilingual_v2": 10000,
    "eleven_flash_v2_5": 40000,
    "eleven_turbo_v2_5": 40000,
    "eleven_v3": 5000,
    "eleven_v4": 100000,
}

RETRYABLE_STATUS_CODES: frozenset[int] = frozenset({429, 500, 502, 503, 504})
FAIL_FAST_STATUS_CODES: frozenset[int] = frozenset({400, 401, 402, 403, 404, 422})

VOICE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
CLIP_ID_RE = re.compile(r"^n([1-4])-w([1-5])-(intro|3d-s[1-5]|video-s[1-4])$")
OUTPUT_FORMAT_RE = re.compile(r"^[a-z0-9_]{3,32}$")
LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})

LESSON_VAR_NAMES: tuple[str, ...] = ("week1", "week2", "week3", "week4", "week5", "weeks")

# MPEG Audio tables for pure-stdlib frame header validation & duration calculation
# Version ID: 0=MPEG2.5, 1=reserved, 2=MPEG2, 3=MPEG1
# Layer ID:   0=reserved, 1=Layer III, 2=Layer II, 3=Layer I
_MPEG_SAMPLE_RATES: dict[int, tuple[int, int, int]] = {
    3: (44100, 48000, 32000),  # MPEG 1
    2: (22050, 24000, 16000),  # MPEG 2
    0: (11025, 12000, 8000),   # MPEG 2.5
}

_MPEG_BITRATES_KBPS: dict[tuple[int, int], tuple[int, ...]] = {
    # (mpeg_group: 1 for MPEG1 else 2, layer_id) -> 16-entry table (0=free, 15=bad)
    (1, 3): (0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448, 0),  # V1 L1
    (1, 2): (0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384, 0),     # V1 L2
    (1, 1): (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0),      # V1 L3
    (2, 3): (0, 32, 48, 56, 64, 80, 96, 112, 128, 144, 160, 176, 192, 224, 256, 0),     # V2 L1
    (2, 2): (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0),          # V2 L2
    (2, 1): (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0),          # V2 L3
}


class ElevenLabsError(RuntimeError):
    """Actionable error raised on ElevenLabs API or CLI validation failure."""

    def __init__(self, message: str, *, status_code: int | None = None, retryable: bool = False) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


# ---------------------------------------------------------------------------
# Pure Python 3.12 Stdlib JS Literal Parser (matching scripts/build_imscc.py)
# ---------------------------------------------------------------------------


class _JSLiteralParser:
    """Recursive-descent ES5 JS literal parser (zero Node.js dependency)."""

    def __init__(self, text: str, pos: int, env: dict[str, Any]) -> None:
        self.text = text
        self.pos = pos
        self.length = len(text)
        self.env = env

    def skip_ws_and_comments(self) -> None:
        while self.pos < self.length:
            ch = self.text[self.pos]
            if ch in " \t\r\n\f\v":
                self.pos += 1
            elif ch == "/" and self.pos + 1 < self.length:
                nxt = self.text[self.pos + 1]
                if nxt == "/":
                    nl = self.text.find("\n", self.pos + 2)
                    self.pos = self.length if nl == -1 else nl + 1
                elif nxt == "*":
                    end = self.text.find("*/", self.pos + 2)
                    if end == -1:
                        raise ValueError("Unterminated block comment in JS source")
                    self.pos = end + 2
                else:
                    break
            else:
                break

    def parse_value(self) -> Any:
        self.skip_ws_and_comments()
        if self.pos >= self.length:
            raise ValueError("Unexpected EOF while parsing JS value")
        ch = self.text[self.pos]
        if ch in ("'", '"'):
            return self._parse_string()
        if ch == "[":
            return self._parse_array()
        if ch == "{":
            return self._parse_object()
        if ch == "-" or ("0" <= ch <= "9"):
            return self._parse_number()
        if ch.isalpha() or ch in ("_", "$"):
            ident = self._parse_ident()
            if ident == "true":
                return True
            if ident == "false":
                return False
            if ident == "null":
                return None
            if ident in self.env:
                return self.env[ident]
            return ("__REF__", ident)
        raise ValueError(f"Unexpected character {ch!r} at offset {self.pos}")

    def _parse_ident(self) -> str:
        start = self.pos
        while self.pos < self.length and (
            self.text[self.pos].isalnum() or self.text[self.pos] in ("_", "$")
        ):
            self.pos += 1
        return self.text[start : self.pos]

    def _parse_string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out: list[str] = []
        escapes = {
            "'": "'",
            '"': '"',
            "\\": "\\",
            "/": "/",
            "n": "\n",
            "r": "\r",
            "t": "\t",
            "b": "\b",
            "f": "\f",
        }
        while self.pos < self.length:
            ch = self.text[self.pos]
            if ch == quote:
                self.pos += 1
                return "".join(out)
            if ch == "\\":
                self.pos += 1
                if self.pos >= self.length:
                    raise ValueError("Unterminated escape in JS string")
                esc = self.text[self.pos]
                if esc in escapes:
                    out.append(escapes[esc])
                    self.pos += 1
                elif esc == "u":
                    hex_str = self.text[self.pos + 1 : self.pos + 5]
                    if len(hex_str) != 4:
                        raise ValueError(f"Invalid \\u escape at offset {self.pos}")
                    out.append(chr(int(hex_str, 16)))
                    self.pos += 5
                elif esc == "x":
                    hex_str = self.text[self.pos + 1 : self.pos + 3]
                    if len(hex_str) != 2:
                        raise ValueError(f"Invalid \\x escape at offset {self.pos}")
                    out.append(chr(int(hex_str, 16)))
                    self.pos += 3
                elif esc == "\n":
                    self.pos += 1
                elif esc == "\r":
                    self.pos += 2 if (self.pos + 1 < self.length and self.text[self.pos + 1] == "\n") else 1
                else:
                    out.append(esc)
                    self.pos += 1
            else:
                out.append(ch)
                self.pos += 1
        raise ValueError("Unterminated JS string literal")

    def _parse_number(self) -> int | float:
        m = re.match(r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?", self.text[self.pos :])
        if not m:
            raise ValueError(f"Invalid JS number at offset {self.pos}")
        raw = m.group(0)
        self.pos += len(raw)
        if "." in raw or "e" in raw or "E" in raw:
            return float(raw)
        return int(raw)

    def _parse_array(self) -> list[Any]:
        self.pos += 1
        items: list[Any] = []
        while True:
            self.skip_ws_and_comments()
            if self.pos >= self.length:
                raise ValueError("Unterminated JS array")
            if self.text[self.pos] == "]":
                self.pos += 1
                return items
            items.append(self.parse_value())
            self.skip_ws_and_comments()
            if self.pos < self.length and self.text[self.pos] == ",":
                self.pos += 1
            elif self.pos < self.length and self.text[self.pos] == "]":
                self.pos += 1
                return items
            else:
                raise ValueError(f"Expected ',' or ']' in JS array at offset {self.pos}")

    def _parse_object(self) -> dict[str, Any]:
        self.pos += 1
        obj: dict[str, Any] = {}
        while True:
            self.skip_ws_and_comments()
            if self.pos >= self.length:
                raise ValueError("Unterminated JS object")
            if self.text[self.pos] == "}":
                self.pos += 1
                return obj
            ch = self.text[self.pos]
            if ch in ("'", '"'):
                key = self._parse_string()
            elif "0" <= ch <= "9":
                key = str(self._parse_number())
            elif ch.isalpha() or ch in ("_", "$"):
                key = self._parse_ident()
            else:
                raise ValueError(f"Invalid JS object key at offset {self.pos}: {ch!r}")
            self.skip_ws_and_comments()
            if self.pos >= self.length or self.text[self.pos] != ":":
                raise ValueError(f"Expected ':' after key {key!r} at offset {self.pos}")
            self.pos += 1
            val = self.parse_value()
            obj[key] = val
            self.skip_ws_and_comments()
            if self.pos < self.length and self.text[self.pos] == ",":
                self.pos += 1
            elif self.pos < self.length and self.text[self.pos] == "}":
                self.pos += 1
                return obj
            else:
                raise ValueError(f"Expected ',' or '}}' in JS object at offset {self.pos}")


def _assert_no_unresolved_refs(obj: Any, path: str = "ROCVA_LESSONS") -> None:
    if isinstance(obj, tuple) and len(obj) == 2 and obj[0] == "__REF__":
        raise ValueError(f"Unresolved JS identifier {obj[1]!r} at {path}")
    if isinstance(obj, list):
        for idx, item in enumerate(obj):
            _assert_no_unresolved_refs(item, f"{path}[{idx}]")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_no_unresolved_refs(v, f"{path}.{k}")


def load_lesson_data_js(js_path: Path) -> dict[str, Any]:
    """Parse src/lessons/lesson-data.js purely in Python 3.12 stdlib."""
    if not js_path.is_file():
        raise ValueError(f"Lesson data file not found: {js_path}")
    src = js_path.read_text(encoding="utf-8")
    env: dict[str, Any] = {}
    for var_name in LESSON_VAR_NAMES:
        m = re.search(rf"(?m)^  var {re.escape(var_name)}\s*=\s*", src)
        if not m:
            raise ValueError(f"Could not find '  var {var_name} =' in {js_path}")
        env[var_name] = _JSLiteralParser(src, m.end(), env).parse_value()

    m_root = re.search(r"(?m)^  var ROCVA_LESSONS\s*=\s*", src)
    if not m_root:
        raise ValueError(f"Could not find '  var ROCVA_LESSONS =' in {js_path}")
    root_obj = _JSLiteralParser(src, m_root.end(), env).parse_value()
    if not isinstance(root_obj, dict):
        raise ValueError("Parsed ROCVA_LESSONS is not an object")

    cleaned = {
        k: v
        for k, v in root_obj.items()
        if not (isinstance(v, tuple) and len(v) == 2 and v[0] == "__REF__")
    }
    _assert_no_unresolved_refs(cleaned)
    return cleaned


load_lesson_data = load_lesson_data_js


# ---------------------------------------------------------------------------
# Security, URL, Voice Settings, Hashing & Stitching Helpers
# ---------------------------------------------------------------------------


def redact_secret(text: str, secret: str | None) -> str:
    """Redact API key occurrences (raw and URL-encoded) from any string."""
    if not secret:
        return text
    out = text.replace(secret, "[REDACTED]")
    quoted = urllib.parse.quote(secret, safe="")
    if quoted and quoted != secret:
        out = out.replace(quoted, "[REDACTED]")
    return out


def validate_api_base_url(raw_url: str) -> str:
    """Validate --api-base-url: allow http:// ONLY for loopback, https:// elsewhere."""
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise ValueError("API base URL mag niet leeg zijn.")
    cleaned = raw_url.strip().rstrip("/")
    parsed = urllib.parse.urlparse(cleaned)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError(f"Ongeldige API base URL (geen host): {raw_url!r}")
    if parsed.username or parsed.password:
        raise ValueError("API base URL mag geen ingebedde inloggegevens bevatten.")
    if parsed.query or parsed.fragment:
        raise ValueError("API base URL mag geen queryparameters of fragment bevatten.")
    if scheme == "https":
        return cleaned
    if scheme == "http" and host in LOOPBACK_HOSTS:
        return cleaned
    raise ValueError(
        f"Onveilige API base URL {raw_url!r}: gebruik https:// (http:// is alleen toegestaan voor 127.0.0.1/localhost/::1)."
    )


def validate_voice_id(voice_id: str) -> str:
    if not isinstance(voice_id, str) or not VOICE_ID_RE.match(voice_id.strip()):
        raise ValueError(
            "Ongeldige voice_id: verwacht 1–64 tekens uit [A-Za-z0-9_-]. Gebruik --list-voices om beschikbare stem-ID's op te halen."
        )
    return voice_id.strip()


def validate_output_format(output_format: str) -> str:
    if not isinstance(output_format, str) or not OUTPUT_FORMAT_RE.match(output_format.strip()):
        raise ValueError(f"Ongeldig output_format: {output_format!r}")
    return output_format.strip()


def default_voice_settings_for_level(level: int) -> dict[str, Any]:
    return {
        "stability": 0.6 if level == 1 else 0.55,
        "similarity_boost": 0.78,
        "style": 0.0,
        "use_speaker_boost": True,
        "speed": 0.9 if level == 1 else 0.98,
    }


def _clamp_float(val: Any, low: float, high: float, default: float) -> float:
    try:
        num = float(val)
    except (TypeError, ValueError):
        return default
    if num != num or num in (float("inf"), float("-inf")):
        return default
    return round(max(low, min(high, num)), 4)


def normalize_voice_settings(
    raw: dict[str, Any] | None, *, model_id: str, level: int = 2
) -> dict[str, Any]:
    """Clamp voice_settings to authoritative ElevenLabs API bounds & model support."""
    defaults = default_voice_settings_for_level(level)
    src = raw if isinstance(raw, dict) else {}
    settings: dict[str, Any] = {
        "stability": _clamp_float(src.get("stability"), 0.0, 1.0, defaults["stability"]),
        "similarity_boost": _clamp_float(src.get("similarity_boost"), 0.0, 1.0, defaults["similarity_boost"]),
        "style": _clamp_float(src.get("style"), 0.0, 1.0, defaults["style"]),
        "use_speaker_boost": bool(src.get("use_speaker_boost", defaults["use_speaker_boost"])),
    }
    if model_id not in MODELS_WITHOUT_SPEED:
        settings["speed"] = _clamp_float(src.get("speed"), 0.7, 1.2, defaults["speed"])
    return settings


def build_tts_payload(
    clip: dict[str, Any],
    *,
    model_id: str,
    previous_text: str | None = None,
    next_text: str | None = None,
) -> dict[str, Any]:
    """Build exact JSON body for POST /v1/text-to-speech/{voice_id}?output_format=..."""
    text = str(clip.get("text", "")).strip()
    if not text:
        raise ValueError(f"Clip {clip.get('id')!r} heeft lege tekst.")
    max_chars = MODEL_MAX_CHARS.get(model_id, 10000)
    if len(text) > max_chars:
        raise ValueError(
            f"Clip {clip.get('id')!r} overschrijdt de tekenlimiet voor {model_id} ({len(text)} > {max_chars})."
        )
    level = int(clip.get("level", 2))
    payload: dict[str, Any] = {
        "text": text,
        "model_id": model_id,
        "voice_settings": normalize_voice_settings(clip.get("voiceSettings"), model_id=model_id, level=level),
    }
    # CRITICAL ElevenLabs API rule: omit language_code for eleven_multilingual_v2!
    if model_id in MODELS_WITH_LANGUAGE_CODE:
        payload["language_code"] = "nl"
    if isinstance(previous_text, str) and previous_text.strip():
        payload["previous_text"] = previous_text.strip()
    if isinstance(next_text, str) and next_text.strip():
        payload["next_text"] = next_text.strip()
    return payload


def compute_stitch_context(clips: dict[str, dict[str, Any]]) -> dict[str, tuple[str | None, str | None]]:
    """Compute (previous_text, next_text) strictly within (level, week, kind) sorted by index."""
    groups: dict[tuple[int, int, str], list[dict[str, Any]]] = {}
    context: dict[str, tuple[str | None, str | None]] = {}
    for clip_id, clip in clips.items():
        kind = str(clip.get("kind", ""))
        if kind == "intro":
            context[clip_id] = (None, None)
            continue
        key = (int(clip.get("level", 0)), int(clip.get("week", 0)), kind)
        groups.setdefault(key, []).append(clip)

    for group in groups.values():
        ordered = sorted(group, key=lambda c: int(c.get("index", 0)))
        for idx, clip in enumerate(ordered):
            prev_txt = str(ordered[idx - 1].get("text", "")).strip() if idx > 0 else None
            next_txt = str(ordered[idx + 1].get("text", "")).strip() if idx + 1 < len(ordered) else None
            context[str(clip["id"])] = (prev_txt or None, next_txt or None)
    return context


def compute_text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def compute_cache_sha256(
    *,
    text: str,
    voice_id: str,
    model_id: str,
    output_format: str,
    voice_settings: dict[str, Any],
) -> str:
    canonical = json.dumps(
        {
            "model_id": model_id,
            "output_format": output_format,
            "text": text,
            "voice_id": voice_id,
            "voice_settings": voice_settings,
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Pure-Stdlib MP3 Header Validation & Duration Estimation
# ---------------------------------------------------------------------------


def _parse_id3v2_offset(data: bytes) -> int | None:
    """Return byte offset after ID3v2 header if present and valid, 0 if no ID3v2, or None if invalid ID3."""
    if not data.startswith(b"ID3"):
        return 0
    if len(data) < 10:
        return None
    ver_major = data[3]
    ver_minor = data[4]
    flags = data[5]
    if ver_major == 0xFF or ver_minor == 0xFF:
        return None
    size_bytes = data[6:10]
    if any(b & 0x80 for b in size_bytes):
        return None
    tag_size = (
        ((size_bytes[0] & 0x7F) << 21)
        | ((size_bytes[1] & 0x7F) << 14)
        | ((size_bytes[2] & 0x7F) << 7)
        | (size_bytes[3] & 0x7F)
    )
    footer_len = 10 if (flags & 0x10) else 0
    offset = 10 + tag_size + footer_len
    if offset >= len(data) - 4:
        return None
    return offset


def _parse_mpeg_frame_header(data: bytes, pos: int) -> tuple[int, int, int, int, int] | None:
    """Parse 4-byte MPEG audio frame header at pos.

    Returns (version_id, layer_id, sample_rate, samples_per_frame, frame_size) or None.
    """
    if pos < 0 or pos + 4 > len(data):
        return None
    b0, b1, b2, _b3 = data[pos], data[pos + 1], data[pos + 2], data[pos + 3]
    if b0 != 0xFF or (b1 & 0xE0) != 0xE0:
        return None
    version_id = (b1 >> 3) & 0x03
    layer_id = (b1 >> 1) & 0x03
    if version_id == 1 or layer_id == 0:
        return None
    bitrate_idx = (b2 >> 4) & 0x0F
    samplerate_idx = (b2 >> 2) & 0x03
    padding = (b2 >> 1) & 0x01
    if bitrate_idx == 0 or bitrate_idx == 0x0F or samplerate_idx == 0x03:
        return None

    sample_rate = _MPEG_SAMPLE_RATES[version_id][samplerate_idx]
    mpeg_group = 1 if version_id == 3 else 2
    bitrate_kbps = _MPEG_BITRATES_KBPS[(mpeg_group, layer_id)][bitrate_idx]
    if bitrate_kbps <= 0:
        return None
    bitrate_bps = bitrate_kbps * 1000

    if layer_id == 3:  # Layer I
        samples_per_frame = 384
        frame_size = ((12 * bitrate_bps) // sample_rate + padding) * 4
    elif layer_id == 2:  # Layer II
        samples_per_frame = 1152
        frame_size = (144 * bitrate_bps) // sample_rate + padding
    else:  # Layer III (MP3)
        samples_per_frame = 1152 if version_id == 3 else 576
        coeff = 144 if version_id == 3 else 72
        frame_size = (coeff * bitrate_bps) // sample_rate + padding

    if frame_size < 24:
        return None
    return (version_id, layer_id, sample_rate, samples_per_frame, frame_size)


def _find_first_verified_mpeg_frame(data: bytes) -> tuple[int, tuple[int, int, int, int, int]] | None:
    """Locate the first genuine MPEG audio frame (verified by exact frame boundary or chained next frame)."""
    if len(data) < 128:
        return None
    start_offset = _parse_id3v2_offset(data)
    if start_offset is None:
        return None

    scan_limit = min(len(data) - 4, start_offset + 4096)
    pos = start_offset
    while pos <= scan_limit:
        if data[pos] == 0xFF and (data[pos + 1] & 0xE0) == 0xE0:
            hdr = _parse_mpeg_frame_header(data, pos)
            if hdr is not None:
                ver, layer, _sr, _spf, frame_size = hdr
                nxt_pos = pos + frame_size
                if nxt_pos + 4 <= len(data):
                    nxt_hdr = _parse_mpeg_frame_header(data, nxt_pos)
                    if (
                        nxt_hdr is not None
                        and nxt_hdr[0] == ver
                        and nxt_hdr[1] == layer
                        and nxt_pos + nxt_hdr[4] <= len(data)
                    ):
                        return (pos, hdr)
                elif nxt_pos == len(data):
                    return (pos, hdr)
        pos += 1
    return None


def is_valid_mp3_bytes(data: bytes) -> bool:
    """Validate that raw bytes are a real MP3 (>=128 bytes, genuine exact/chained MPEG frames)."""
    if not isinstance(data, (bytes, bytearray)):
        return False
    return _find_first_verified_mpeg_frame(bytes(data)) is not None


def is_valid_mp3_file(path: Path) -> bool:
    """Validate that an on-disk file exists and contains genuine MP3 audio (>=128 bytes)."""
    try:
        if not path.is_file() or path.stat().st_size < 128:
            return False
        return is_valid_mp3_bytes(path.read_bytes())
    except OSError:
        return False


def estimate_mp3_duration_sec(data: bytes) -> float | None:
    """Estimate MP3 playback duration in seconds by walking MPEG audio frames."""
    found = _find_first_verified_mpeg_frame(data)
    if found is None:
        return None
    pos, first_hdr = found
    expected_ver, expected_layer = first_hdr[0], first_hdr[1]
    end_limit = len(data)
    # Exclude trailing 128-byte ID3v1 tag if present
    if end_limit >= 128 and data[end_limit - 128 : end_limit - 125] == b"TAG":
        end_limit -= 128

    total_sec = 0.0
    frames = 0
    while pos + 4 <= end_limit:
        hdr = _parse_mpeg_frame_header(data, pos)
        if hdr is None or hdr[0] != expected_ver or hdr[1] != expected_layer:
            break
        _ver, _layer, sample_rate, samples_per_frame, frame_size = hdr
        if pos + frame_size > end_limit:
            break
        total_sec += samples_per_frame / float(sample_rate)
        frames += 1
        pos += frame_size

    if frames == 0:
        return None
    return round(total_sec, 2)


# ---------------------------------------------------------------------------
# Atomic File I/O & Safe Target Path Resolution
# ---------------------------------------------------------------------------


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """Atomically write bytes via same-directory .tmp file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_name = f".{path.name}.{os.getpid()}.{threading.get_ident()}.{time.time_ns()}.tmp"
    tmp_path = path.parent / tmp_name
    try:
        tmp_path.write_bytes(data)
        os.replace(tmp_path, path)
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        raise


def atomic_write_json(path: Path, obj: dict[str, Any]) -> None:
    payload = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    atomic_write_bytes(path, payload)


def validate_manifest_clip_entry(cid: str, clip: Any) -> tuple[int, int, str]:
    """Validate canonical clip key, id, level, week, and relative file path."""
    if not isinstance(cid, str) or not isinstance(clip, dict):
        raise ValueError(f"Ongeldige clip-invoer in manifest voor sleutel {cid!r}.")
    clip_id = clip.get("id")
    if not isinstance(clip_id, str) or clip_id != cid:
        raise ValueError(f"Manifest clipsleutel {cid!r} komt niet overeen met clip.id {clip_id!r}.")
    m = CLIP_ID_RE.match(clip_id)
    if not m:
        raise ValueError(f"Ongeldig clipId formaat in manifest: {clip_id!r}")
    level = int(m.group(1))
    week = int(m.group(2))
    raw_level = clip.get("level")
    raw_week = clip.get("week")
    if isinstance(raw_level, bool) or isinstance(raw_week, bool):
        raise ValueError(f"Clip {clip_id!r} heeft ongeldige level/week velden.")
    try:
        clip_level = int(raw_level)
        clip_week = int(raw_week)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Clip {clip_id!r} heeft ongeldige level/week velden.") from exc
    if clip_level != level or clip_week != week:
        raise ValueError(f"Clip {clip_id!r} heeft inconsistente level/week velden.")
    expected_rel = f"assets/audio/n{level}/w{week}/{clip_id}.mp3"
    raw_file = clip.get("file")
    if not isinstance(raw_file, str) or raw_file != expected_rel:
        raise ValueError(
            f"Ongeldig of gemanipuleerd bestandspad voor clip {clip_id!r}: "
            f"{raw_file!r} (verwacht {expected_rel!r})."
        )
    return (level, week, expected_rel)


def safe_clip_disk_path(out_dir: Path, clip: dict[str, Any]) -> Path:
    """Compute canonical on-disk MP3 path safely inside out_dir (prevents path traversal)."""
    if not isinstance(clip, dict):
        raise ValueError("Ongeldige clip-structuur in manifest (verwacht JSON-object).")
    clip_id = clip.get("id")
    if not isinstance(clip_id, str):
        raise ValueError(f"Ongeldig clipId formaat in manifest: {clip_id!r}")
    level, week, _expected_rel = validate_manifest_clip_entry(clip_id, clip)
    base_resolved = out_dir.resolve()
    target = (out_dir / f"n{level}" / f"w{week}" / f"{clip_id}.mp3").resolve()
    if not target.is_relative_to(base_resolved):
        raise ValueError(f"Pad buiten out-dir geblokkeerd voor {clip_id!r}: {target}")
    return target


# ---------------------------------------------------------------------------
# Retry-After Parsing & ElevenLabs REST API v1 Client
# ---------------------------------------------------------------------------


def parse_retry_after(
    header_value: str | None, *, now: datetime | None = None, max_delay: float = 30.0
) -> float | None:
    """Parse HTTP Retry-After header (numeric seconds OR RFC 9110 HTTP-date)."""
    if not header_value or not isinstance(header_value, str):
        return None
    raw = header_value.strip()
    if not raw:
        return None
    # 1. Numeric delay-seconds
    try:
        secs = float(raw)
        if secs == secs and secs not in (float("inf"), float("-inf")):
            return max(0.0, min(max_delay, secs))
    except ValueError:
        pass
    # 2. HTTP-date
    try:
        dt = email.utils.parsedate_to_datetime(raw)
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now_utc = now if now is not None else datetime.now(timezone.utc)
        if now_utc.tzinfo is None:
            now_utc = now_utc.replace(tzinfo=timezone.utc)
        delta = (dt - now_utc).total_seconds()
        return max(0.0, min(max_delay, delta))
    except (TypeError, ValueError, OverflowError):
        return None


def _extract_elevenlabs_error_detail(body_bytes: bytes, api_key: str | None) -> str:
    text = body_bytes.decode("utf-8", errors="replace").strip()
    if not text:
        return "geen aanvullende foutdetails ontvangen"
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return redact_secret(text[:300], api_key)

    detail = parsed.get("detail") if isinstance(parsed, dict) else parsed
    if isinstance(detail, dict):
        status = detail.get("status")
        msg = detail.get("message") or detail.get("detail") or json.dumps(detail, ensure_ascii=False)
        combined = f"{status}: {msg}" if status else str(msg)
        return redact_secret(combined[:400], api_key)
    if isinstance(detail, list):
        return redact_secret(json.dumps(detail, ensure_ascii=False)[:400], api_key)
    return redact_secret(str(detail)[:400], api_key)


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject all HTTP 30x redirects fail-fast so xi-api-key can never leak to another host or scheme."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        raise ElevenLabsError(
            f"ElevenLabs API gaf onverwachte HTTP {code}-redirect; redirect geblokkeerd om xi-api-key te beschermen.",
            status_code=int(code),
            retryable=False,
        )

    def http_error_302(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
    ) -> Any:
        try:
            fp.close()
        except Exception:
            pass
        raise ElevenLabsError(
            f"ElevenLabs API gaf onverwachte HTTP {code}-redirect; redirect geblokkeerd om xi-api-key te beschermen.",
            status_code=int(code),
            retryable=False,
        )

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


class ElevenLabsClient:
    """Minimal pure-stdlib ElevenLabs REST API v1 HTTP client with retries & redaction."""

    def __init__(
        self,
        *,
        api_key: str,
        api_base_url: str = DEFAULT_API_BASE_URL,
        timeout: float = 60.0,
        max_attempts: int = 5,
        sleep_fn: Callable[[float], None] = time.sleep,
        rng: random.Random | None = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise ValueError("ELEVENLABS_API_KEY ontbreekt.")
        self.api_key = api_key.strip()
        self.api_base_url = validate_api_base_url(api_base_url)
        self.timeout = float(timeout)
        self.max_attempts = max(1, int(max_attempts))
        self.sleep_fn = sleep_fn
        self.rng = rng if rng is not None else random.Random()
        self._opener = urllib.request.build_opener(_NoRedirectHandler())

    def _compute_backoff(self, attempt_idx: int, retry_after_header: str | None) -> float:
        parsed = parse_retry_after(retry_after_header)
        if parsed is not None:
            return parsed
        base = min(30.0, 1.5 * (2 ** attempt_idx))
        jitter = self.rng.uniform(0.0, 0.5)
        return min(30.0, base + jitter)

    def _request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
        accept: str = "application/json",
    ) -> bytes:
        url = f"{self.api_base_url}{path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        headers = {
            "xi-api-key": self.api_key,
            "Accept": accept,
            "User-Agent": "ROCvA-CyberAwareness-TTS/1.0",
        }
        data: bytes | None = None
        if json_body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(json_body, ensure_ascii=False).encode("utf-8")

        last_err: ElevenLabsError | None = None
        for attempt in range(self.max_attempts):
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with self._opener.open(req, timeout=self.timeout) as resp:
                    return resp.read()
            except urllib.error.HTTPError as exc:
                status = int(exc.code)
                try:
                    err_body = exc.read()
                except Exception:
                    err_body = b""
                detail = _extract_elevenlabs_error_detail(err_body, self.api_key)
                retry_hdr = exc.headers.get("Retry-After") if exc.headers else None
                try:
                    exc.close()
                except Exception:
                    pass

                if status in FAIL_FAST_STATUS_CODES:
                    hint = ""
                    if status == 401:
                        hint = " Controleer ELEVENLABS_API_KEY of je maandelijkse karakterquotum."
                    elif status == 402:
                        hint = " Controleer je ElevenLabs-abonnement/tegoed."
                    elif status == 404:
                        hint = " Controleer of de voice-id bestaat via --list-voices."
                    elif status == 422:
                        hint = " Controleer model-id, voice_settings en output_format."
                    raise ElevenLabsError(
                        redact_secret(f"ElevenLabs API HTTP {status} ({detail}).{hint}", self.api_key),
                        status_code=status,
                        retryable=False,
                    ) from None

                if status in RETRYABLE_STATUS_CODES:
                    last_err = ElevenLabsError(
                        redact_secret(f"ElevenLabs API tijdelijk onbeschikbaar HTTP {status} ({detail}).", self.api_key),
                        status_code=status,
                        retryable=True,
                    )
                    if attempt + 1 < self.max_attempts:
                        delay = self._compute_backoff(attempt, retry_hdr)
                        self.sleep_fn(delay)
                        continue
                    raise last_err from None

                raise ElevenLabsError(
                    redact_secret(f"Onverwachte ElevenLabs API HTTP {status} ({detail}).", self.api_key),
                    status_code=status,
                    retryable=False,
                ) from None
            except urllib.error.URLError as exc:
                reason = redact_secret(str(exc.reason), self.api_key)
                last_err = ElevenLabsError(
                    f"Netwerkfout bij verbinden met ElevenLabs API: {reason}",
                    status_code=None,
                    retryable=True,
                )
                if attempt + 1 < self.max_attempts:
                    delay = self._compute_backoff(attempt, None)
                    self.sleep_fn(delay)
                    continue
                raise last_err from None
            except TimeoutError:
                last_err = ElevenLabsError(
                    "Time-out bij verbinden met ElevenLabs API.",
                    status_code=None,
                    retryable=True,
                )
                if attempt + 1 < self.max_attempts:
                    delay = self._compute_backoff(attempt, None)
                    self.sleep_fn(delay)
                    continue
                raise last_err from None
            except (http.client.HTTPException, OSError) as exc:
                detail = redact_secret(f"{type(exc).__name__}: {exc}", self.api_key)
                last_err = ElevenLabsError(
                    f"Verbindingsfout bij lezen van ElevenLabs API-respons: {detail}",
                    status_code=None,
                    retryable=True,
                )
                if attempt + 1 < self.max_attempts:
                    delay = self._compute_backoff(attempt, None)
                    self.sleep_fn(delay)
                    continue
                raise last_err from None

        assert last_err is not None
        raise last_err

    def list_voices(self) -> list[dict[str, Any]]:
        raw = self._request("GET", "/v1/voices", accept="application/json")
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ElevenLabsError("Ongeldige JSON ontvangen van /v1/voices.") from exc
        voices = parsed.get("voices") if isinstance(parsed, dict) else None
        if not isinstance(voices, list):
            raise ElevenLabsError("Onverwachte structuur van /v1/voices (veld 'voices' ontbreekt).")
        return [v for v in voices if isinstance(v, dict)]

    def verify_voice(self, voice_id: str) -> dict[str, Any]:
        vid = validate_voice_id(voice_id)
        quoted = urllib.parse.quote(vid, safe="")
        raw = self._request("GET", f"/v1/voices/{quoted}", accept="application/json")
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ElevenLabsError("Ongeldige JSON ontvangen van /v1/voices/{voice_id}.") from exc
        if not isinstance(parsed, dict):
            raise ElevenLabsError("Onverwachte structuur van /v1/voices/{voice_id}.")
        return parsed

    def synthesize_clip(
        self,
        *,
        voice_id: str,
        payload: dict[str, Any],
        output_format: str = DEFAULT_OUTPUT_FORMAT,
    ) -> bytes:
        vid = validate_voice_id(voice_id)
        fmt = validate_output_format(output_format)
        quoted = urllib.parse.quote(vid, safe="")
        audio_bytes = self._request(
            "POST",
            f"/v1/text-to-speech/{quoted}",
            query={"output_format": fmt},
            json_body=payload,
            accept="audio/mpeg",
        )
        if not is_valid_mp3_bytes(audio_bytes):
            raise ElevenLabsError(
                f"Ongeldige MP3-respons ontvangen van ElevenLabs ({len(audio_bytes)} bytes, geen geldige MPEG-audioframes)."
            )
        return audio_bytes


# ---------------------------------------------------------------------------
# Manifest Generation (--rebuild-manifest), Validation & Scanning
# ---------------------------------------------------------------------------


def _split_dutch_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text.strip())
    if not cleaned:
        return []
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()]
    return parts if parts else [cleaned]


def _estimate_speech_subtitles(text: str, *, level: int) -> tuple[float, list[dict[str, Any]]]:
    """Deterministically build monotonic timed subtitle cues covering [0.0, estimatedDurationSec]."""
    sentences = _split_dutch_sentences(text)
    if not sentences:
        return (3.0, [{"start": 0.0, "end": 3.0, "text": ""}])
    words_per_sec = 2.05 if level == 1 else 2.4
    raw_durs: list[float] = []
    for sent in sentences:
        wc = max(1, len(sent.split()))
        dur = max(1.4, round((wc / words_per_sec) + 0.45, 2))
        raw_durs.append(dur)
    total_dur = max(3.0, round(sum(raw_durs), 2))
    scale = total_dur / sum(raw_durs) if sum(raw_durs) > 0 else 1.0

    subtitles: list[dict[str, Any]] = []
    cursor = 0.0
    for idx, (sent, raw_d) in enumerate(zip(sentences, raw_durs)):
        if idx == len(sentences) - 1:
            end_t = total_dur
        else:
            end_t = round(cursor + raw_d * scale, 2)
            if end_t <= cursor:
                end_t = round(cursor + 0.5, 2)
            if end_t >= total_dur:
                end_t = round(max(cursor + 0.25, total_dur - 0.25 * (len(sentences) - 1 - idx)), 2)
        subtitles.append({"start": round(cursor, 2), "end": round(end_t, 2), "text": sent})
        cursor = end_t
    return (total_dur, subtitles)


def _normalize_video_captions(captions: list[dict[str, Any]], duration_sec: float) -> tuple[float, list[dict[str, Any]]]:
    """Validate and normalize video scene captions so start==0.0 and end==estimatedDurationSec."""
    if not captions:
        raise ValueError("Video scene heeft geen captions.")
    out: list[dict[str, Any]] = []
    prev_end = 0.0
    for idx, cap in enumerate(captions):
        start_v = round(float(cap["start"]), 2)
        end_v = round(float(cap["end"]), 2)
        txt = str(cap["text"]).strip()
        if idx == 0 and start_v != 0.0:
            raise ValueError(f"Eerste video caption moet starten op 0.0, niet {start_v}")
        if not txt:
            raise ValueError(f"Lege video caption tekst op index {idx}")
        if start_v < prev_end or end_v <= start_v:
            raise ValueError(f"Niet-monotone caption timing op index {idx}: {start_v}..{end_v}")
        out.append({"start": start_v, "end": end_v, "text": txt})
        prev_end = end_v
    est_dur = round(float(duration_sec), 2)
    if abs(out[-1]["end"] - est_dur) > 0.01:
        raise ValueError(f"Laatste video caption eindigt op {out[-1]['end']} i.p.v. durationSec {est_dur}")
    out[-1]["end"] = est_dur
    return (est_dur, out)


def rebuild_manifest_from_lesson_data(
    lesson_data_path: Path,
    manifest_path: Path,
    *,
    write: bool = True,
) -> dict[str, Any]:
    """Deterministically build all 200 narration clips from src/lessons/lesson-data.js.

    Preserves status/cacheSha256/durationSec for clips whose textSha256 is unchanged,
    and preserves top-level voiceId/voiceName/updatedAt so consecutive runs are
    100% byte-identical.
    """
    lesson_data = load_lesson_data_js(lesson_data_path)
    weeks = lesson_data.get("weeks")
    if not isinstance(weeks, dict):
        raise ValueError("lesson-data.js mist het 'weeks'-object.")

    existing_manifest: dict[str, Any] = {}
    existing_clips: dict[str, dict[str, Any]] = {}
    if manifest_path.is_file():
        try:
            loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing_manifest = loaded
                if isinstance(loaded.get("clips"), dict):
                    existing_clips = loaded["clips"]
        except (OSError, json.JSONDecodeError):
            existing_manifest = {}
            existing_clips = {}

    clips: dict[str, dict[str, Any]] = {}
    for level in range(1, 5):
        lvl_key = str(level)
        for week in range(1, 6):
            wk_key = str(week)
            wk_obj = weeks.get(wk_key)
            if not isinstance(wk_obj, dict):
                raise ValueError(f"Week {week} ontbreekt in {lesson_data_path}")
            les_obj = (wk_obj.get("levels") or {}).get(lvl_key)
            if not isinstance(les_obj, dict):
                raise ValueError(f"Niveau {level} ontbreekt voor week {week} in {lesson_data_path}")

            video_scenes = wk_obj.get("videoScenes") or []
            if len(video_scenes) != 4:
                raise ValueError(f"Week {week} moet exact 4 videoScenes hebben.")

            # Build ordered 10 clips for (level, week): intro + 5 3d + 4 video
            raw_entries: list[dict[str, Any]] = []

            # 1. Intro clip
            intro_id = str(les_obj.get("introClipId", ""))
            intro_text = str(les_obj.get("introText", "")).strip()
            if intro_id != f"n{level}-w{week}-intro":
                raise ValueError(f"Onverwacht introClipId {intro_id!r} voor N{level} W{week}")
            if not intro_text:
                raise ValueError(f"Lege introText voor N{level} W{week}")
            est_intro, subs_intro = _estimate_speech_subtitles(intro_text, level=level)
            raw_entries.append(
                {
                    "id": intro_id,
                    "level": level,
                    "week": week,
                    "kind": "intro",
                    "index": 0,
                    "title": f"Week {week} (Niveau {level}): Lesintroductie",
                    "text": intro_text,
                    "estimatedDurationSec": est_intro,
                    "subtitles": subs_intro,
                }
            )

            # 2. 5 3D model steps
            steps = les_obj.get("model3dSteps") or []
            if len(steps) != 5:
                raise ValueError(f"N{level} W{week} moet exact 5 model3dSteps hebben.")
            for step_idx, step_obj in enumerate(steps, start=1):
                cid = str(step_obj.get("clipId", ""))
                if cid != f"n{level}-w{week}-3d-s{step_idx}":
                    raise ValueError(f"Onverwacht 3D clipId {cid!r} op N{level} W{week} stap {step_idx}")
                spoken = str(step_obj.get("narrationText") or step_obj.get("body") or "").strip()
                if not spoken:
                    raise ValueError(f"Lege 3D-tekst voor {cid}")
                est_3d, subs_3d = _estimate_speech_subtitles(spoken, level=level)
                raw_entries.append(
                    {
                        "id": cid,
                        "level": level,
                        "week": week,
                        "kind": "3d",
                        "index": step_idx,
                        "title": str(step_obj.get("title", "")).strip(),
                        "text": spoken,
                        "estimatedDurationSec": est_3d,
                        "subtitles": subs_3d,
                    }
                )

            # 3. 4 Video scenes
            v_narrs = les_obj.get("videoNarration") or []
            if len(v_narrs) != 4:
                raise ValueError(f"N{level} W{week} moet exact 4 videoNarration items hebben.")
            for scene_idx, (vn, scene) in enumerate(zip(v_narrs, video_scenes), start=1):
                cid = str(vn.get("clipId", ""))
                if cid != f"n{level}-w{week}-video-s{scene_idx}":
                    raise ValueError(f"Onverwacht video clipId {cid!r} op N{level} W{week} scene {scene_idx}")
                spoken = str(vn.get("text", "")).strip()
                if not spoken:
                    raise ValueError(f"Lege videotekst voor {cid}")
                est_vid, subs_vid = _normalize_video_captions(
                    vn.get("captions") or [], float(scene["durationSec"])
                )
                raw_entries.append(
                    {
                        "id": cid,
                        "level": level,
                        "week": week,
                        "kind": "video",
                        "index": scene_idx,
                        "title": str(scene.get("title", "")).strip(),
                        "text": spoken,
                        "estimatedDurationSec": est_vid,
                        "subtitles": subs_vid,
                    }
                )

            for entry in raw_entries:
                cid = entry["id"]
                text_hash = compute_text_sha256(entry["text"])
                prev = existing_clips.get(cid)
                preserve = isinstance(prev, dict) and prev.get("textSha256") == text_hash
                status = prev.get("status", "pending") if preserve else "pending"
                if status not in ("pending", "generated"):
                    status = "pending"
                cache_hash = prev.get("cacheSha256") if (preserve and status == "generated") else None
                dur_sec = prev.get("durationSec") if (preserve and status == "generated") else None

                clips[cid] = {
                    "id": cid,
                    "level": level,
                    "week": week,
                    "kind": entry["kind"],
                    "index": entry["index"],
                    "title": entry["title"],
                    "text": entry["text"],
                    "textSha256": text_hash,
                    "cacheSha256": cache_hash,
                    "file": f"assets/audio/n{level}/w{week}/{cid}.mp3",
                    "status": status,
                    "estimatedDurationSec": entry["estimatedDurationSec"],
                    "durationSec": dur_sec,
                    "voiceSettings": default_voice_settings_for_level(level),
                    "subtitles": entry["subtitles"],
                }

    if len(clips) != 200:
        raise ValueError(f"Verwachtte exact 200 clips, kreeg {len(clips)}")

    manifest: dict[str, Any] = {
        "schemaVersion": "1.0.0",
        "provider": "elevenlabs",
        "apiEndpoint": "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        "defaultModelId": existing_manifest.get("defaultModelId") or DEFAULT_MODEL_ID,
        "defaultOutputFormat": existing_manifest.get("defaultOutputFormat") or DEFAULT_OUTPUT_FORMAT,
        "voiceId": existing_manifest.get("voiceId"),
        "voiceName": existing_manifest.get("voiceName"),
        "updatedAt": existing_manifest.get("updatedAt") or DEFAULT_MANIFEST_UPDATED_AT,
        "clips": clips,
    }

    if write:
        atomic_write_json(manifest_path, manifest)
    return manifest


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    if not manifest_path.is_file():
        raise ValueError(
            f"Manifest niet gevonden op {manifest_path}. Gebruik --rebuild-manifest om het opnieuw te genereren."
        )
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Ongeldige JSON in manifest {manifest_path}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("clips"), dict):
        raise ValueError(f"Manifest {manifest_path} mist het vereiste 'clips'-object.")
    for cid, clip in data["clips"].items():
        validate_manifest_clip_entry(cid, clip)
    return data


def filter_clip_ids(
    clips: dict[str, dict[str, Any]],
    *,
    weeks: set[int] | None = None,
    levels: set[int] | None = None,
    kinds: set[str] | None = None,
) -> list[str]:
    selected: list[str] = []
    for cid, clip in clips.items():
        if weeks is not None and int(clip.get("week", 0)) not in weeks:
            continue
        if levels is not None and int(clip.get("level", 0)) not in levels:
            continue
        if kinds is not None and str(clip.get("kind", "")) not in kinds:
            continue
        selected.append(cid)
    return selected


def scan_existing_audio(
    manifest: dict[str, Any], out_dir: Path, selected_ids: list[str]
) -> tuple[dict[str, Any], dict[str, int]]:
    """Inspect existing MP3s on disk without deleting/overwriting any audio file."""
    clips = manifest["clips"]
    stats = {"generated": 0, "pending": 0, "invalid": 0, "changed": 0}
    for cid in selected_ids:
        clip = clips[cid]
        disk_path = safe_clip_disk_path(out_dir, clip)
        old_status = clip.get("status")
        old_dur = clip.get("durationSec")
        if disk_path.exists():
            raw = disk_path.read_bytes()
            if is_valid_mp3_bytes(raw):
                dur = estimate_mp3_duration_sec(raw)
                clip["status"] = "generated"
                clip["durationSec"] = dur
                stats["generated"] += 1
                if old_status != "generated" or old_dur != dur:
                    stats["changed"] += 1
            else:
                clip["status"] = "pending"
                clip["durationSec"] = None
                clip["cacheSha256"] = None
                stats["invalid"] += 1
                stats["pending"] += 1
                if old_status != "pending" or old_dur is not None:
                    stats["changed"] += 1
                print(
                    f"WAARSCHUWING: Ongeldig of te klein MP3-bestand genegeerd ({disk_path.name}); status blijft 'pending'.",
                    file=sys.stderr,
                )
        else:
            clip["status"] = "pending"
            clip["durationSec"] = None
            clip["cacheSha256"] = None
            stats["pending"] += 1
            if old_status != "pending" or old_dur is not None:
                stats["changed"] += 1
    return (manifest, stats)


def run_mux_videos_hook(
    out_dir: Path,
    weeks: list[int] | None,
    *,
    dry_run: bool,
    media_script: Path = DEFAULT_MEDIA_SCRIPT_PATH,
) -> int:
    """Invoke scripts/build_media.py --mux-audio if present, else gracefully no-op with notice."""
    if not media_script.is_file():
        print(
            f"INFO: {media_script.relative_to(REPO_ROOT) if media_script.is_relative_to(REPO_ROOT) else media_script} "
            "is nog niet aanwezig (wordt in M10 toegevoegd); --mux-videos netjes overgeslagen."
        )
        return 0
    cmd = [sys.executable, str(media_script), "--mux-audio", str(out_dir)]
    if weeks:
        cmd.extend(["--weeks", *[str(w) for w in sorted(set(weeks))]])
    if dry_run:
        print(f"DRY-RUN: zou video-muxing uitvoeren: {' '.join(cmd)}")
        return 0
    proc = subprocess.run(cmd, check=False)
    return int(proc.returncode)


# ---------------------------------------------------------------------------
# CLI Parsing & Orchestration
# ---------------------------------------------------------------------------


def _parse_int_list(values: list[str] | None, *, low: int, high: int, label: str) -> set[int] | None:
    if not values:
        return None
    out: set[int] = set()
    for token in values:
        for piece in token.split(","):
            piece = piece.strip()
            if not piece:
                continue
            try:
                num = int(piece)
            except ValueError as exc:
                raise ValueError(f"Ongeldige waarde voor {label}: {piece!r}") from exc
            if num < low or num > high:
                raise ValueError(f"Waarde voor {label} moet tussen {low} en {high} liggen: {num}")
            out.add(num)
    return out if out else None


def _parse_kind_list(values: list[str] | None) -> set[str] | None:
    if not values:
        return None
    valid = {"intro", "3d", "video"}
    out: set[str] = set()
    for token in values:
        for piece in token.split(","):
            piece = piece.strip().lower()
            if not piece:
                continue
            if piece not in valid:
                raise ValueError(f"Ongeldige waarde voor --kinds: {piece!r} (kies uit intro, 3d, video)")
            out.add(piece)
    return out if out else None


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="generate_elevenlabs_audio.py",
        description="ROC van Amsterdam Cyber Awareness — ElevenLabs TTS v1 docentstem-pipeline (pure stdlib).",
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH, help="Pad naar narration-manifest.json")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Doelmap voor MP3-bestanden")
    parser.add_argument("--lesson-data", type=Path, default=DEFAULT_LESSON_DATA_PATH, help="Pad naar src/lessons/lesson-data.js")
    parser.add_argument("--voice-id", type=str, default=None, help="ElevenLabs voice_id (of via ELEVENLABS_VOICE_ID)")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL_ID, help=f"ElevenLabs model_id (default: {DEFAULT_MODEL_ID})")
    parser.add_argument("--output-format", type=str, default=DEFAULT_OUTPUT_FORMAT, help=f"ElevenLabs output_format query param (default: {DEFAULT_OUTPUT_FORMAT})")
    parser.add_argument("--weeks", nargs="+", default=None, help="Filter weken (1..5, spatie- of kommagescheiden)")
    parser.add_argument("--levels", nargs="+", default=None, help="Filter niveaus (1..4, spatie- of kommagescheiden)")
    parser.add_argument("--kinds", nargs="+", default=None, help="Filter clipsoorten: intro, 3d, video")
    parser.add_argument("--concurrency", type=int, default=1, help="Aantal parallelle aanvragen (default: 1, max: 5)")
    parser.add_argument("--dry-run", action="store_true", help="Valideer manifest en toon schatting zonder netwerkaanroepen")
    parser.add_argument("--list-voices", action="store_true", help="Haal beschikbare stemmen op via GET /v1/voices")
    parser.add_argument("--verify-voice", action="store_true", help="Controleer de opgegeven --voice-id via GET /v1/voices/{voice_id}")
    parser.add_argument("--scan-existing", action="store_true", help="Scan handmatig geplaatste MP3's in --out-dir zonder API-sleutel")
    parser.add_argument("--force", action="store_true", help="Negeer SHA-256 cache en regenereer geselecteerde clips")
    parser.add_argument("--rebuild-manifest", action="store_true", help="Herbouw narration-manifest.json deterministisch uit lesson-data.js")
    parser.add_argument("--api-base-url", type=str, default=DEFAULT_API_BASE_URL, help=f"Basis-URL voor ElevenLabs API (default: {DEFAULT_API_BASE_URL})")
    parser.add_argument("--mux-videos", action="store_true", help="Roep na afloop scripts/build_media.py --mux-audio aan indien aanwezig")
    return parser


def _synthesize_batch(
    *,
    manifest: dict[str, Any],
    manifest_path: Path,
    out_dir: Path,
    selected_ids: list[str],
    client: ElevenLabsClient,
    voice_id: str,
    voice_name: str | None,
    model_id: str,
    output_format: str,
    concurrency: int,
    force: bool,
) -> tuple[int, int]:
    clips = manifest["clips"]
    stitch_ctx = compute_stitch_context(clips)
    lock = threading.Lock()
    stop_event = threading.Event()
    generated_count = 0
    skipped_count = 0

    def _process_one(cid: str) -> str:
        if stop_event.is_set():
            return "cancelled"
        with lock:
            clip = dict(clips[cid])
            prev_text, next_text = stitch_ctx.get(cid, (None, None))

        text = str(clip.get("text", "")).strip()
        text_hash = compute_text_sha256(text)
        payload = build_tts_payload(
            clip,
            model_id=model_id,
            previous_text=prev_text,
            next_text=next_text,
        )
        cache_hash = compute_cache_sha256(
            text=text,
            voice_id=voice_id,
            model_id=model_id,
            output_format=output_format,
            voice_settings=payload["voice_settings"],
        )
        disk_path = safe_clip_disk_path(out_dir, clip)

        if (
            not force
            and clip.get("status") == "generated"
            and clip.get("cacheSha256") == cache_hash
            and clip.get("textSha256") == text_hash
            and is_valid_mp3_file(disk_path)
        ):
            return "skipped"

        audio_bytes = client.synthesize_clip(
            voice_id=voice_id,
            payload=payload,
            output_format=output_format,
        )
        duration_sec = estimate_mp3_duration_sec(audio_bytes)
        atomic_write_bytes(disk_path, audio_bytes)

        with lock:
            target = clips[cid]
            target["textSha256"] = text_hash
            target["cacheSha256"] = cache_hash
            target["status"] = "generated"
            target["durationSec"] = duration_sec
            manifest["voiceId"] = voice_id
            manifest["voiceName"] = voice_name
            manifest["defaultModelId"] = model_id
            manifest["defaultOutputFormat"] = output_format
            manifest["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            atomic_write_json(manifest_path, manifest)
        return "generated"

    if concurrency <= 1:
        for cid in selected_ids:
            outcome = _process_one(cid)
            if outcome == "generated":
                generated_count += 1
            elif outcome == "skipped":
                skipped_count += 1
        return (generated_count, skipped_count)

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures: dict[concurrent.futures.Future[str], str] = {
            executor.submit(_process_one, cid): cid for cid in selected_ids
        }
        first_error: Exception | None = None
        for fut in concurrent.futures.as_completed(futures):
            try:
                outcome = fut.result()
                if outcome == "generated":
                    generated_count += 1
                elif outcome == "skipped":
                    skipped_count += 1
            except Exception as exc:
                stop_event.set()
                for pending_fut in futures:
                    pending_fut.cancel()
                if first_error is None:
                    first_error = exc
        if first_error is not None:
            raise first_error

    return (generated_count, skipped_count)


def main(argv: list[str] | None = None, *, sleep_fn: Callable[[float], None] = time.sleep) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    api_key = (os.environ.get("ELEVENLABS_API_KEY") or "").strip()

    try:
        weeks_filter = _parse_int_list(args.weeks, low=1, high=5, label="--weeks")
        levels_filter = _parse_int_list(args.levels, low=1, high=4, label="--levels")
        kinds_filter = _parse_kind_list(args.kinds)
        output_format = validate_output_format(args.output_format)
        model_id = str(args.model).strip()
        if not model_id:
            raise ValueError("--model mag niet leeg zijn.")
        api_base_url = validate_api_base_url(args.api_base_url)

        validated_cli_voice_id: str | None = None
        if args.voice_id is not None:
            validated_cli_voice_id = validate_voice_id(args.voice_id)
        env_voice_id_raw = os.environ.get("ELEVENLABS_VOICE_ID")
        validated_env_voice_id: str | None = None
        if env_voice_id_raw is not None and env_voice_id_raw != "":
            validated_env_voice_id = validate_voice_id(env_voice_id_raw)

        concurrency = int(args.concurrency)
        if concurrency < 1 or concurrency > 5:
            clamped = max(1, min(5, concurrency))
            print(
                f"INFO: --concurrency {concurrency} aangepast naar {clamped} (toegestaan bereik: 1..5).",
                file=sys.stderr,
            )
            concurrency = clamped

        # 1. --rebuild-manifest (zero API key, pure stdlib)
        if args.rebuild_manifest:
            manifest = rebuild_manifest_from_lesson_data(
                args.lesson_data,
                args.manifest,
                write=not args.dry_run,
            )
            total_chars = sum(len(c["text"]) for c in manifest["clips"].values())
            mode_lbl = "DRY-RUN rebuild" if args.dry_run else "Herbouwd"
            print(
                f"{mode_lbl}: {len(manifest['clips'])} clips ({total_chars} tekens) -> {args.manifest}"
            )
            if not (args.list_voices or args.verify_voice or args.scan_existing or args.mux_videos):
                return 0

        # 2. --list-voices
        if args.list_voices:
            if not api_key:
                raise ElevenLabsError(
                    "ELEVENLABS_API_KEY ontbreekt. Stel ELEVENLABS_API_KEY in als omgevingsvariabele voordat je --list-voices gebruikt."
                )
            client = ElevenLabsClient(api_key=api_key, api_base_url=api_base_url, sleep_fn=sleep_fn)
            voices = client.list_voices()
            print(f"Beschikbare ElevenLabs-stemmen ({len(voices)}):")
            for v in voices:
                vid = v.get("voice_id", "?")
                vname = v.get("name", "naamloos")
                cat = v.get("category", "-")
                print(f"  - {vid} | {vname} ({cat})")
            return 0

        # 3. --verify-voice
        if args.verify_voice:
            if not api_key:
                raise ElevenLabsError(
                    "ELEVENLABS_API_KEY ontbreekt. Stel ELEVENLABS_API_KEY in voordat je --verify-voice gebruikt."
                )
            raw_vid = validated_cli_voice_id or validated_env_voice_id
            if not raw_vid and args.manifest.is_file():
                raw_vid = load_manifest(args.manifest).get("voiceId")
            if not raw_vid:
                raise ValueError("Geef --voice-id op (of stel ELEVENLABS_VOICE_ID in) voor --verify-voice.")
            vid = validate_voice_id(str(raw_vid))
            client = ElevenLabsClient(api_key=api_key, api_base_url=api_base_url, sleep_fn=sleep_fn)
            info = client.verify_voice(vid)
            vname = info.get("name") or "onbekend"
            print(f"Voice geverifieerd: {vid} ({vname})")
            return 0

        # Load manifest for --scan-existing, --dry-run, or synthesis
        manifest = load_manifest(args.manifest)
        clips = manifest["clips"]
        selected_ids = filter_clip_ids(clips, weeks=weeks_filter, levels=levels_filter, kinds=kinds_filter)

        # 4. --scan-existing (zero API key required, never deletes/overwrites files)
        if args.scan_existing:
            manifest, stats = scan_existing_audio(manifest, args.out_dir, selected_ids)
            if stats["changed"] > 0 and not args.dry_run:
                manifest["updatedAt"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                atomic_write_json(args.manifest, manifest)
            print(
                f"Scan voltooid ({len(selected_ids)} clips): "
                f"{stats['generated']} geldig gegenereerd, {stats['pending']} pending "
                f"({stats['invalid']} ongeldig/genegeerd)."
            )
            if args.mux_videos:
                return run_mux_videos_hook(
                    args.out_dir,
                    sorted(weeks_filter) if weeks_filter else None,
                    dry_run=args.dry_run,
                )
            return 0

        # 5. --dry-run (zero API key, zero network calls)
        if args.dry_run:
            total_chars = 0
            cached_count = 0
            stitch_ctx = compute_stitch_context(clips)
            manifest_vid_raw = manifest.get("voiceId")
            validated_manifest_vid = (
                validate_voice_id(str(manifest_vid_raw)) if manifest_vid_raw is not None else None
            )
            dry_voice_id = validated_cli_voice_id or validated_env_voice_id or validated_manifest_vid or "dry-run-voice"
            for cid in selected_ids:
                clip = clips[cid]
                prev_t, next_t = stitch_ctx.get(cid, (None, None))
                payload = build_tts_payload(clip, model_id=model_id, previous_text=prev_t, next_text=next_t)
                total_chars += len(payload["text"])
                disk_path = safe_clip_disk_path(args.out_dir, clip)
                cache_h = compute_cache_sha256(
                    text=payload["text"],
                    voice_id=dry_voice_id,
                    model_id=model_id,
                    output_format=output_format,
                    voice_settings=payload["voice_settings"],
                )
                if (
                    not args.force
                    and clip.get("status") == "generated"
                    and clip.get("cacheSha256") == cache_h
                    and is_valid_mp3_file(disk_path)
                ):
                    cached_count += 1
            to_generate = len(selected_ids) - cached_count
            print(
                f"DRY-RUN OK — ROC van Amsterdam ElevenLabs Pipeline\n"
                f"  Manifest:        {args.manifest}\n"
                f"  Model:           {model_id} (output_format={output_format})\n"
                f"  Clips totaal:    {len(selected_ids)} / {len(clips)}\n"
                f"  Al gecached:     {cached_count}\n"
                f"  Te genereren:    {to_generate}\n"
                f"  Karakters:       {total_chars}\n"
                f"  Concurrency:     {concurrency}"
            )
            if args.mux_videos:
                return run_mux_videos_hook(
                    args.out_dir,
                    sorted(weeks_filter) if weeks_filter else None,
                    dry_run=True,
                )
            return 0

        # 6. Only --mux-videos requested without API key? Allow standalone --mux-videos if no voice_id/api_key
        if args.mux_videos and not api_key and not validated_cli_voice_id:
            return run_mux_videos_hook(
                args.out_dir,
                sorted(weeks_filter) if weeks_filter else None,
                dry_run=False,
            )

        # 7. Real ElevenLabs TTS synthesis run
        if not api_key:
            raise ElevenLabsError(
                "ELEVENLABS_API_KEY ontbreekt. Stel eerst ELEVENLABS_API_KEY in (of gebruik --dry-run / --scan-existing)."
            )
        raw_vid = validated_cli_voice_id or validated_env_voice_id or manifest.get("voiceId")
        if not raw_vid:
            raise ValueError(
                "Geen voice_id opgegeven. Geef --voice-id <ID> mee of stel ELEVENLABS_VOICE_ID in (zie --list-voices)."
            )
        voice_id = validate_voice_id(str(raw_vid))
        voice_name = manifest.get("voiceName") if manifest.get("voiceId") == voice_id else None

        client = ElevenLabsClient(api_key=api_key, api_base_url=api_base_url, sleep_fn=sleep_fn)
        gen_count, skip_count = _synthesize_batch(
            manifest=manifest,
            manifest_path=args.manifest,
            out_dir=args.out_dir,
            selected_ids=selected_ids,
            client=client,
            voice_id=voice_id,
            voice_name=voice_name,
            model_id=model_id,
            output_format=output_format,
            concurrency=concurrency,
            force=args.force,
        )
        print(
            f"Synthese voltooid: {gen_count} gegenereerd, {skip_count} overgeslagen via SHA-256 cache "
            f"(totaal geselecteerd: {len(selected_ids)})."
        )

        if args.mux_videos:
            return run_mux_videos_hook(
                args.out_dir,
                sorted(weeks_filter) if weeks_filter else None,
                dry_run=False,
            )
        return 0

    except (ElevenLabsError, ValueError, OSError, http.client.HTTPException) as exc:
        msg = redact_secret(str(exc), api_key)
        print(f"ERROR: {msg}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
