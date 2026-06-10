"""Gemini TTS — optional cloud provider.

Returns 24kHz PCM which we wrap into a WAV, then transcode to the requested
format with ffmpeg. API key read from the GEMINI_API_KEY environment variable.
"""

from __future__ import annotations

import base64
import os
import struct
import subprocess
import tempfile
from pathlib import Path

from ttsvp.render.ffmpeg import ffmpeg_bin

BASE_URL = "https://generativelanguage.googleapis.com"
DEFAULT_MODEL = "gemini-2.5-flash-preview-tts"
DEFAULT_VOICE = "Charon"


def _api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Set GEMINI_API_KEY to use the gemini provider.")
    return key


def _pcm_to_wav(pcm: bytes, sample_rate: int = 24000) -> bytes:
    """Wrap raw 16-bit mono PCM into a WAV container."""
    data_size = len(pcm)
    header = b"RIFF" + struct.pack("<I", 36 + data_size) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16)
    header += b"data" + struct.pack("<I", data_size)
    return header + pcm


class GeminiProvider:
    name = "gemini"
    requires_key = True
    char_limit = 4800

    def __init__(self, voice: str = DEFAULT_VOICE, model: str = DEFAULT_MODEL, **_):
        self.voice = voice
        self.model = model

    def synthesize(self, text: str, out_path: Path) -> bool:
        import requests  # deferred

        api_key = _api_key()
        resp = requests.post(
            f"{BASE_URL}/v1beta/models/{self.model}:generateContent?key={api_key}",
            headers={"Content-Type": "application/json"},
            json={
                "contents": [{"parts": [{"text": text}]}],
                "generationConfig": {
                    "responseModalities": ["AUDIO"],
                    "speechConfig": {
                        "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": self.voice}}
                    },
                },
            },
            timeout=180,
        )
        if resp.status_code != 200:
            return False
        parts = resp.json()["candidates"][0]["content"]["parts"]
        b64 = next((p["inlineData"]["data"] for p in parts if "inlineData" in p), None)
        if not b64:
            return False
        pcm = base64.b64decode(b64)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = Path(tmp.name)
        try:
            wav_path.write_bytes(_pcm_to_wav(pcm))
            out_path.parent.mkdir(parents=True, exist_ok=True)
            result = subprocess.run(
                [
                    ffmpeg_bin(), "-hide_banner", "-loglevel", "error",
                    "-i", str(wav_path),
                    "-ar", "44100", "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "192k",
                    "-y", str(out_path),
                ],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
            )
            return result.returncode == 0
        finally:
            wav_path.unlink(missing_ok=True)
