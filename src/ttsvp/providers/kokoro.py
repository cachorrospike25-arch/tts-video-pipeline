"""Kokoro TTS — local, no API key. The default provider.

Synthesizes to a temporary WAV, then transcodes to the requested format with
ffmpeg.
"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from ttsvp.render.ffmpeg import ffmpeg_bin


class KokoroProvider:
    name = "kokoro"
    requires_key = False
    char_limit = 0  # Kokoro handles long text internally (chunked by the pipeline)

    def __init__(self, voice: str = "am_adam", speed: float = 1.0, **_):
        self.voice = voice
        self.speed = speed

    def synthesize(self, text: str, out_path: Path) -> bool:
        try:
            import numpy as np
            import soundfile as sf
            from kokoro import KPipeline
        except ImportError as e:  # pragma: no cover - only without the dep
            raise RuntimeError(
                "kokoro is not installed. Run `make install` "
                "(or `pip install kokoro soundfile`)."
            ) from e

        # Kokoro voice ids start with the language code: a/b = English,
        # p = Brazilian Portuguese (pf_dora, pm_alex, pm_santa), etc.
        lang_code = self.voice[:1] if self.voice[:1] in "abefhijpz" else "a"
        try:
            pipeline = KPipeline(lang_code=lang_code, repo_id="hexgrad/Kokoro-82M")
        except TypeError:  # older kokoro releases have no repo_id argument
            pipeline = KPipeline(lang_code=lang_code)
        chunks = [audio for _, _, audio in pipeline(text, voice=self.voice, speed=self.speed)]
        if not chunks:
            return False
        full_audio = np.concatenate(chunks)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = Path(tmp.name)
        try:
            sf.write(str(wav_path), full_audio, 24000)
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
