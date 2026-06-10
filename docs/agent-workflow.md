# Agent workflow — tts-video-pipeline

## Development loop

1. `make install` once.
2. Implement in `src/ttsvp/`. Keep cloud and publish integrations lazily
   imported so the default path works without optional dependencies.
3. `make lint-fix && make typecheck && make test`.
4. `make demo` must keep working with no API keys (local Kokoro).

## Adding a TTS provider

1. Add `src/ttsvp/providers/<name>.py` implementing the `TTSProvider` protocol.
2. Register it in the provider factory.
3. Read secrets from env vars or untracked local config; set
   `requires_key = True` for cloud providers.
4. Add a unit test that mocks the network call.

## Current implementation

- `text.prepare`, `providers.kokoro`, `render.ffmpeg`, and `cli`.
- Optional `providers.elevenlabs` and `providers.gemini` with fallback logic.
- Optional `publish.youtube`, README/demo assets, and CI.

Never commit API keys, OAuth tokens, service-account JSON, generated media, or
personal data.
