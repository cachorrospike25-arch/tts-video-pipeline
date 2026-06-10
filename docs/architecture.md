# Architecture — tts-video-pipeline

## Goal

`text → speech → video → (optional) publish`, with TTS providers and the
publisher as swappable plugins. The default path runs with no API keys.

## Stages

```
Markdown/text ──▶ text.prepare ──▶ providers.<tts> ──▶ render.ffmpeg.render_video ──▶ output.mp4
                                                                               └──▶ publish.youtube (optional)
```

1. **text.prepare** — strip Markdown, drop `//` comments / heading marks, split
   long input into chunks under the provider's character limit.
2. **providers** — common interface `synthesize(text, out_path) -> bool`:
   - `kokoro` (local ML, default, no key)
   - `elevenlabs` (cloud, optional)
   - `gemini` (cloud, optional)
   Providers are imported lazily by name. Selection supports automatic fallback
   (e.g. cloud quota exceeded → local).
3. **render.ffmpeg** — background image or generated solid color +
   `drawtext` title; mux audio; `-shortest`.
4. **publish.youtube** (optional) — OAuth, upload, playlist add.
   Imported lazily.

## Cross-cutting

- **Idempotency**: a batch run skips an input whose output file already exists
  (`--force` to overwrite).
- **CLI flags**: `--dry-run`, `--force`, `--publish`, `--provider`.
- **Secrets**: read only from environment variables or untracked files.
- **Generated artifacts**: keep rendered audio/video out of git.

## Provider interface (sketch)

```python
class TTSProvider(Protocol):
    name: str
    requires_key: bool
    char_limit: int
    def synthesize(self, text: str, out_path: Path) -> bool: ...
```
