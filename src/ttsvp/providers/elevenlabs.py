"""ElevenLabs TTS — optional cloud provider.

The API key is read from the ELEVENLABS_API_KEY environment variable (never
hardcoded).
"""

from __future__ import annotations

import os
from pathlib import Path

API_URL = "https://api.elevenlabs.io/v1/text-to-speech"
DEFAULT_MODEL = "eleven_v3"


class ElevenLabsProvider:
    name = "elevenlabs"
    requires_key = True
    char_limit = 5000  # ElevenLabs per-request character cap

    def __init__(self, voice_id: str | None = None, model: str = DEFAULT_MODEL, **_):
        self.api_key = os.environ.get("ELEVENLABS_API_KEY", "")
        self.voice_id = voice_id or os.environ.get("ELEVENLABS_VOICE_ID", "")
        self.model = model

    def synthesize(self, text: str, out_path: Path) -> bool:
        import requests  # deferred

        if not self.api_key:
            raise RuntimeError("Set ELEVENLABS_API_KEY to use the elevenlabs provider.")
        if not self.voice_id:
            raise RuntimeError("Set ELEVENLABS_VOICE_ID (or pass voice_id).")

        resp = requests.post(
            f"{API_URL}/{self.voice_id}",
            headers={"xi-api-key": self.api_key, "Content-Type": "application/json"},
            json={
                "text": text,
                "model_id": self.model,
                "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
            },
            timeout=180,
        )
        if resp.status_code != 200:
            return False
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(resp.content)
        return True
