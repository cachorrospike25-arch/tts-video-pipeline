"""TTS providers behind one interface.

The default is Kokoro (local, no API key). ElevenLabs and Gemini are optional
cloud providers. Providers are imported lazily by name so the package imports
without their dependencies installed.
"""

from __future__ import annotations

from ttsvp.providers.base import TTSProvider

PROVIDERS = ("kokoro", "elevenlabs", "gemini")
DEFAULT_PROVIDER = "kokoro"


def get_provider(name: str, **kwargs) -> TTSProvider:
    if name == "kokoro":
        from ttsvp.providers.kokoro import KokoroProvider

        return KokoroProvider(**kwargs)
    if name == "elevenlabs":
        from ttsvp.providers.elevenlabs import ElevenLabsProvider

        return ElevenLabsProvider(**kwargs)
    if name == "gemini":
        from ttsvp.providers.gemini import GeminiProvider

        return GeminiProvider(**kwargs)
    raise ValueError(f"unknown provider: {name!r} (choose from {PROVIDERS})")


__all__ = ["TTSProvider", "get_provider", "PROVIDERS", "DEFAULT_PROVIDER"]
