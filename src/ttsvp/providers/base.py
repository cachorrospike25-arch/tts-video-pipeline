"""TTS provider protocol."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class TTSProvider(Protocol):
    name: str
    requires_key: bool
    char_limit: int  # max characters per single synthesis request (0 = unlimited)

    def synthesize(self, text: str, out_path: Path) -> bool:
        """Synthesize `text` to an audio file at `out_path`. Return success."""
        ...
