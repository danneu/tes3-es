"""A minimal ElevenLabs client built on urllib."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import threading
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

BASE_URL: str = "https://api.elevenlabs.io"
KEY_NAME: str = "ELEVENLABS_API_KEY"
OUTPUT_FORMAT: str = "mp3_44100_64"
DEFAULT_MODEL: str = "eleven_multilingual_v2"
MODELS: tuple[str, ...] = (
    "eleven_multilingual_v2",
    "eleven_v3",
    "eleven_flash_v2_5",
    "eleven_turbo_v2_5",
)

_ENVRC_LINE = re.compile(
    r"^\s*(?:export\s+)?" + KEY_NAME + r"\s*=\s*[\"']?([^\"'\s#]+)[\"']?\s*$"
)


class ElevenError(RuntimeError):
    """An ElevenLabs API call that failed, carrying the response body."""

    def __init__(self, message: str, status: int = 502) -> None:
        super().__init__(message)
        self.status = status


def api_key(repo_root: Path) -> str | None:
    """Return the API key from the environment, falling back to .envrc."""
    from_env = os.environ.get(KEY_NAME)
    if from_env:
        return from_env.strip()
    envrc = repo_root / ".envrc"
    if not envrc.is_file():
        return None
    for line in envrc.read_text(encoding="utf-8").splitlines():
        match = _ENVRC_LINE.match(line)
        if match is not None:
            return match.group(1)
    return None


class ElevenClient:
    """Talks to the ElevenLabs REST API and caches the voice list in memory."""

    def __init__(self, key: str | None, timeout: float = 180.0) -> None:
        self.key = key
        self.timeout = timeout
        self._lock = threading.Lock()
        self._voices: list[dict[str, Any]] | None = None

    @property
    def has_key(self) -> bool:
        """Report whether an API key was found."""
        return bool(self.key)

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[bytes, str]:
        """Perform one API call and return (payload, content type)."""
        if not self.key:
            raise ElevenError(f"{KEY_NAME} is not set", status=400)
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(BASE_URL + path, data=data, method=method)
        request.add_header("xi-api-key", self.key)
        request.add_header("accept", "*/*")
        if data is not None:
            request.add_header("content-type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return response.read(), response.headers.get_content_type()
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace").strip()
            raise ElevenError(
                f"ElevenLabs {method} {path} failed with {error.code}: {detail[:600]}",
                status=502,
            ) from error
        except urllib.error.URLError as error:
            raise ElevenError(f"ElevenLabs {method} {path} failed: {error.reason}") from error

    def _json(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        """Perform one API call whose response is JSON."""
        payload, _content_type = self._request(method, path, body)
        try:
            decoded: dict[str, Any] = json.loads(payload.decode("utf-8"))
        except ValueError as error:
            raise ElevenError(f"ElevenLabs {method} {path} returned invalid JSON") from error
        return decoded

    def voices(self, refresh: bool = False) -> list[dict[str, Any]]:
        """Return the account's voices, cached for the process lifetime."""
        with self._lock:
            if self._voices is not None and not refresh:
                return self._voices
        payload = self._json("GET", "/v1/voices")
        found: list[dict[str, Any]] = []
        for voice in payload.get("voices", []):
            found.append(
                {
                    "voice_id": voice.get("voice_id", ""),
                    "name": voice.get("name", ""),
                    "category": voice.get("category", ""),
                    "labels": voice.get("labels", {}) or {},
                    "preview_url": voice.get("preview_url") or "",
                    "description": voice.get("description") or "",
                }
            )
        with self._lock:
            self._voices = found
        return found

    def subscription(self) -> dict[str, Any]:
        """Return the character usage counters for the account."""
        payload = self._json("GET", "/v1/user/subscription")
        return {
            "character_count": payload.get("character_count"),
            "character_limit": payload.get("character_limit"),
            "next_character_count_reset_unix": payload.get("next_character_count_reset_unix"),
        }

    def text_to_speech(
        self,
        voice_id: str,
        text: str,
        model_id: str,
        settings: dict[str, Any],
        seed: int | None = None,
    ) -> bytes:
        """Synthesize one line and return the mp3 bytes as the API sent them."""
        body: dict[str, Any] = {
            "text": text,
            "model_id": model_id or DEFAULT_MODEL,
            "voice_settings": voice_settings(settings),
        }
        if seed is not None:
            body["seed"] = seed
        query = urllib.parse.urlencode({"output_format": OUTPUT_FORMAT})
        path = f"/v1/text-to-speech/{urllib.parse.quote(voice_id)}?{query}"
        payload, content_type = self._request("POST", path, body)
        if not content_type.startswith("audio/"):
            raise ElevenError(
                "ElevenLabs returned "
                f"{content_type}: {payload.decode('utf-8', 'replace')[:600]}"
            )
        return payload


def voice_settings(settings: dict[str, Any]) -> dict[str, Any]:
    """Return the voice_settings body, dropping speed when it is neutral."""
    prepared: dict[str, Any] = {}
    for name in ("stability", "similarity_boost", "style"):
        value = settings.get(name)
        if isinstance(value, (int, float)):
            prepared[name] = float(value)
    boost = settings.get("use_speaker_boost")
    if isinstance(boost, bool):
        prepared["use_speaker_boost"] = boost
    speed = settings.get("speed")
    if isinstance(speed, (int, float)) and float(speed) != 1.0:
        prepared["speed"] = float(speed)
    return prepared
