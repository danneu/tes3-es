"""A minimal ElevenLabs client built on urllib."""

from __future__ import annotations

from collections.abc import Callable
import json
import os
from pathlib import Path
import re
import secrets
import threading
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

BASE_URL: str = "https://api.elevenlabs.io"
KEY_NAME: str = "ELEVENLABS_API_KEY"
# audio.normalize re-encodes every take at the game's bitrate, so a take
# fetched at that bitrate would be encoded lossy twice. Credits are per
# character, not per format.
OUTPUT_FORMAT: str = "mp3_44100_128"
DEFAULT_MODEL: str = "eleven_v4"
MODELS: tuple[str, ...] = (
    "eleven_v4",
    "eleven_v4_turbo",
    "eleven_multilingual_v2",
    "eleven_v3",
    "eleven_flash_v2_5",
    "eleven_turbo_v2_5",
)
# Models that read [bracketed] audio tags as delivery directions; the others
# would speak them aloud.
TAG_MODELS: frozenset[str] = frozenset({"eleven_v3", "eleven_v4", "eleven_v4_turbo"})
# The voice settings a model reads. Eleven v4 takes stability and similarity
# alone; style, speed and speaker boost are gone, and tags steer pace and mood
# instead (https://elevenlabs.io/docs/overview/capabilities/text-to-speech/eleven-v4).
SETTINGS: tuple[str, ...] = ("stability", "similarity_boost", "style", "use_speaker_boost", "speed")
V4_MODELS: frozenset[str] = frozenset({"eleven_v4", "eleven_v4_turbo"})
V4_SETTINGS: tuple[str, ...] = ("stability", "similarity_boost")
# Every line is Spanish. Left to guess, a model now and then reads a short or
# name-heavy line as another language. Multilingual v2 does not take the code
# (https://elevenlabs.io/docs/api-reference/text-to-speech/convert).
LANGUAGE_CODE: str = "es"
# The speech-to-text model `just transcribe` writes down English with; its
# name is what a `voice-unscripted` row's english_source records.
STT_MODEL: str = "scribe_v1"
NO_LANGUAGE_MODELS: frozenset[str] = frozenset({"eleven_multilingual_v2"})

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


def new_boundary() -> str:
    """Return a fresh multipart boundary that cannot occur in mp3 or text data."""
    return "----voice-ui-" + secrets.token_hex(16)


def multipart_body(
    fields: list[tuple[str, str]],
    files: list[tuple[str, str, str, bytes]],
    boundary: str,
) -> bytes:
    """Encode a multipart/form-data body: the text fields first, then the file parts.

    `files` entries are (field name, file name, content type, payload). Every
    line ends with CRLF and the body ends with the closing `--<boundary>--`.
    """
    marker = ("--" + boundary).encode("utf-8")
    out = bytearray()
    for name, value in fields:
        out += marker + b"\r\n"
        out += f'Content-Disposition: form-data; name="{name}"\r\n'.encode("utf-8")
        out += b"\r\n"
        out += value.encode("utf-8") + b"\r\n"
    for name, filename, content_type, payload in files:
        out += marker + b"\r\n"
        out += (
            f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
        ).encode("utf-8")
        out += f"Content-Type: {content_type}\r\n".encode("utf-8")
        out += b"\r\n"
        out += payload + b"\r\n"
    out += marker + b"--\r\n"
    return bytes(out)


def request_line(method: str, url: str, data: bytes | None, content_type: str | None) -> str:
    """One log line for an API call: method, URL with its query, and the JSON
    body. A multipart body (a voice clone) carries audio, so only its type and
    size show. The key travels in a header and never appears."""
    line = f"elevenlabs {method} {url}"
    if data is None:
        return line
    if content_type == "application/json":
        return f"{line} {json.dumps(json.loads(data), ensure_ascii=False)}"
    return f"{line} <{(content_type or '').split(';')[0]}, {len(data)} bytes>"


class ElevenClient:
    """Talks to the ElevenLabs REST API and caches the voice list in memory."""

    def __init__(self, key: str | None, timeout: float = 180.0, base_url: str = BASE_URL) -> None:
        self.key = key
        self.timeout = timeout
        self.base_url = base_url.rstrip("/")
        self._lock = threading.Lock()
        self._voices: list[dict[str, Any]] | None = None
        # Called with one line per API call (request_line); voice-ui sets it.
        self.log: Callable[[str], None] | None = None

    @property
    def has_key(self) -> bool:
        """Report whether an API key was found."""
        return bool(self.key)

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[bytes, str]:
        """Perform one API call whose body, if any, is JSON."""
        data = json.dumps(body).encode("utf-8") if body is not None else None
        return self._send(method, path, data, "application/json" if data is not None else None)

    def _send(
        self, method: str, path: str, data: bytes | None, content_type: str | None
    ) -> tuple[bytes, str]:
        """Perform one API call and return (payload, content type)."""
        if not self.key:
            raise ElevenError(f"{KEY_NAME} is not set", status=400)
        if self.log is not None:
            self.log(request_line(method, self.base_url + path, data, content_type))
        request = urllib.request.Request(self.base_url + path, data=data, method=method)
        request.add_header("xi-api-key", self.key)
        request.add_header("accept", "*/*")
        if content_type is not None:
            request.add_header("content-type", content_type)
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
        """Return the character and voice-slot counters for the account."""
        payload = self._json("GET", "/v1/user/subscription")
        return {
            "character_count": payload.get("character_count"),
            "character_limit": payload.get("character_limit"),
            "next_character_count_reset_unix": payload.get("next_character_count_reset_unix"),
            "voice_limit": payload.get("voice_limit"),
            "voice_slots_used": payload.get("voice_slots_used"),
        }

    def text_to_speech(
        self,
        voice_id: str,
        text: str,
        model_id: str,
        settings: dict[str, Any],
        seed: int | None = None,
        language_code: str | None = None,
    ) -> bytes:
        """Synthesize one line and return the mp3 bytes as the API sent them."""
        body: dict[str, Any] = {
            "text": text,
            "model_id": model_id or DEFAULT_MODEL,
            "voice_settings": voice_settings(settings, model_id or DEFAULT_MODEL),
        }
        if seed is not None:
            body["seed"] = seed
        if language_code:
            body["language_code"] = language_code
        query = urllib.parse.urlencode({"output_format": OUTPUT_FORMAT})
        path = f"/v1/text-to-speech/{urllib.parse.quote(voice_id)}?{query}"
        payload, content_type = self._request("POST", path, body)
        if not content_type.startswith("audio/"):
            raise ElevenError(
                "ElevenLabs returned "
                f"{content_type}: {payload.decode('utf-8', 'replace')[:600]}"
            )
        return payload

    def speech_to_text(self, name: str, audio: bytes, model_id: str = STT_MODEL,
                       language: str = "en") -> str:
        """Transcribe one recording and return its text, audio events
        ("(laughs)") left out (tools/voice/transcribe.py)."""
        boundary = new_boundary()
        fields = [("model_id", model_id), ("language_code", language),
                  ("tag_audio_events", "false")]
        body = multipart_body(fields, [("file", name, "audio/mpeg", audio)], boundary)
        payload, content_type = self._send(
            "POST", "/v1/speech-to-text", body, f"multipart/form-data; boundary={boundary}")
        if "json" not in content_type:
            raise ElevenError(
                "ElevenLabs POST /v1/speech-to-text returned "
                f"{content_type}: {payload.decode('utf-8', 'replace')[:600]}")
        try:
            decoded: dict[str, Any] = json.loads(payload.decode("utf-8"))
        except ValueError as error:
            raise ElevenError("ElevenLabs POST /v1/speech-to-text returned invalid JSON") from error
        text = decoded.get("text")
        if not isinstance(text, str):
            raise ElevenError(f"ElevenLabs returned no text: {str(decoded)[:400]}")
        return text.strip()

    def training_audio(self, voice_id: str) -> bytes:
        """Return the audio a cloned voice was trained on, its samples joined
        in order (mp3 frames play back to back)."""
        quoted = urllib.parse.quote(voice_id)
        samples = self._json("GET", f"/v1/voices/{quoted}").get("samples") or []
        if not samples:
            raise ElevenError(f"voice {voice_id} has no training audio "
                              f"(only cloned voices keep one)", status=404)
        joined = bytearray()
        for sample in samples:
            sample_id = urllib.parse.quote(str(sample.get("sample_id") or ""))
            payload, _content_type = self._request(
                "GET", f"/v1/voices/{quoted}/samples/{sample_id}/audio")
            joined += payload
        return bytes(joined)

    def add_voice(
        self,
        name: str,
        sample_name: str,
        sample: bytes,
        description: str = "",
        labels: dict[str, str] | None = None,
        remove_background_noise: bool = False,
    ) -> dict[str, Any]:
        """Clone a voice from one mp3 sample and return the API's answer."""
        boundary = new_boundary()
        fields: list[tuple[str, str]] = [
            ("name", name),
            ("description", description or ""),
            ("labels", json.dumps(labels or {}, ensure_ascii=False, sort_keys=True)),
            ("remove_background_noise", "true" if remove_background_noise else "false"),
        ]
        body = multipart_body(fields, [("files", sample_name, "audio/mpeg", sample)], boundary)
        payload, content_type = self._send(
            "POST", "/v1/voices/add", body, f"multipart/form-data; boundary={boundary}"
        )
        if "json" not in content_type:
            raise ElevenError(
                "ElevenLabs POST /v1/voices/add returned "
                f"{content_type}: {payload.decode('utf-8', 'replace')[:600]}"
            )
        try:
            decoded: dict[str, Any] = json.loads(payload.decode("utf-8"))
        except ValueError as error:
            raise ElevenError("ElevenLabs POST /v1/voices/add returned invalid JSON") from error
        voice_id = str(decoded.get("voice_id") or "")
        if not voice_id:
            raise ElevenError(f"ElevenLabs returned no voice_id: {str(decoded)[:400]}")
        return {
            "voice_id": voice_id,
            "requires_verification": bool(decoded.get("requires_verification")),
        }


def directed_text(direction: str, text: str, model_id: str) -> str:
    """Return the text to synthesize: the line led by its audio-tag direction.

    A direction with no brackets is one tag, so "slow,angry" becomes
    "[slow, angry]" and is never read aloud; the owner never types brackets
    (`tools/voice/tones.py#plain_direction`). Its tags are sent joined by a
    comma and a space, the form ElevenLabs documents ("[whispering, playful]",
    TOOL-0541), whatever form the table stores. Raises ValueError for a direction,
    or a line holding brackets of its own ("[Gran bostezo.]"), on a model
    outside TAG_MODELS (plan/261023-0940/I6).
    """
    direction = direction.strip()
    if model_id not in TAG_MODELS and (direction or "[" in text):
        raise ValueError(f"{model_id} speaks audio tags aloud; use one of {sorted(TAG_MODELS)}")
    if not direction:
        return text
    if "[" not in direction:
        tags = (tag.strip() for tag in direction.split(","))
        direction = "[" + ", ".join(tag for tag in tags if tag) + "]"
    return f"{direction} {text}"


def language_code(model_id: str) -> str | None:
    """The language code a take on model_id is sent with, or None to let it detect."""
    return None if model_id in NO_LANGUAGE_MODELS else LANGUAGE_CODE


def model_settings(model_id: str) -> tuple[str, ...]:
    """The voice settings model_id reads; it ignores the rest."""
    return V4_SETTINGS if model_id in V4_MODELS else SETTINGS


def applied_settings(settings: dict[str, Any], model_id: str) -> dict[str, Any]:
    """The settings model_id reads, as a take records them."""
    names = model_settings(model_id)
    return {name: value for name, value in settings.items() if name in names}


def voice_settings(settings: dict[str, Any], model_id: str) -> dict[str, Any]:
    """Return the voice_settings body: only what model_id reads, and no speed
    when it is neutral."""
    names = model_settings(model_id)
    prepared: dict[str, Any] = {}
    for name in ("stability", "similarity_boost", "style"):
        value = settings.get(name)
        if name in names and isinstance(value, (int, float)):
            prepared[name] = float(value)
    boost = settings.get("use_speaker_boost")
    if "use_speaker_boost" in names and isinstance(boost, bool):
        prepared["use_speaker_boost"] = boost
    speed = settings.get("speed")
    if "speed" in names and isinstance(speed, (int, float)) and float(speed) != 1.0:
        prepared["speed"] = float(speed)
    return prepared
