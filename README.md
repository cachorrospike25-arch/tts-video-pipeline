# tts-video-pipeline

[![CI](https://github.com/0xkaz/tts-video-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/0xkaz/tts-video-pipeline/actions/workflows/ci.yml)

Turn a Markdown / text article into a narrated video — text → speech (TTS) →
video. **Local-first: the default path runs on-device with no API key** (Kokoro
TTS + ffmpeg); cloud voices and YouTube publishing are opt-in plugins.

A small, plugin-based pipeline that:

1. **Prepares text** from Markdown / plain text (strips formatting, splits long input).
2. **Synthesizes speech** via a pluggable TTS provider — **Kokoro (local, no API key)** by default, with optional ElevenLabs and Gemini cloud providers.
3. **Renders a video** with ffmpeg (background image or generated solid + on-screen title).
4. **(Optional) Publishes** to YouTube via a separate plugin (OAuth upload,
   optional playlist add).

> Status: alpha — the core text → speech → video pipeline (local Kokoro) is
> implemented and verified end-to-end with `make demo`; cloud providers and the
> YouTube plugin are optional. See `docs/architecture.md` for the design.

## How it works

```mermaid
flowchart LR
    A[Markdown / text] --> B[prepare<br/>strip + chunk]
    B --> C{TTS provider}
    C --> D[kokoro<br/>local, default]
    C --> E[elevenlabs<br/>cloud]
    C --> F[gemini<br/>cloud]
    E -. fallback .-> D
    F -. fallback .-> D
    D --> G[concat audio<br/>ffmpeg]
    E --> G
    F --> G
    G --> H[render video<br/>ffmpeg: bg + title]
    H --> I[(MP4)]
    I -.->|--publish youtube| J[YouTube<br/>upload + playlist]
```

The default path (kokoro → ffmpeg) runs locally with no API key. Cloud providers
and YouTube publishing are optional; a failing cloud provider automatically
falls back to local Kokoro.

## Quick start

**Prerequisites:** Python 3.10+ and [ffmpeg](https://ffmpeg.org/) on your `PATH`.

```bash
# macOS
brew install ffmpeg
# Debian / Ubuntu
sudo apt-get install -y ffmpeg
```

```bash
make install
make demo                          # sample_input/article.md → output/article.mp4 (Kokoro, no API key)
make demo INPUT=path/to/post.md    # render your own Markdown/text instead
```

The default demo renders the bundled `article.md` into a 1280×720 H.264 MP4 with
an AAC narration track — no API key, no account. Pass `INPUT=path/to/file` to
render your own Markdown or text file (the output is named after it).

## CLI options

```
ttsvp render <input...> [options]
```

| Option | Default | Description |
|---|---|---|
| `--out PATH` | `output` | Output file, or a directory for batch runs. |
| `--provider NAME` | `kokoro` | `kokoro` (local), `elevenlabs`, or `gemini`. |
| `--title TEXT` | from filename | On-screen title overlay (single input). |
| `--heading TEXT` | — | Heading line shown above the title. |
| `--bg-image PATH` | solid color | Background image instead of a generated color. |
| `--no-fallback` | off | Disable the automatic fallback to local Kokoro. |
| `--keep-audio` | off | Keep the intermediate narration MP3. |
| `--publish youtube` | off | Publish via the YouTube plugin (see below). |
| `--privacy LEVEL` | `unlisted` | `public` / `unlisted` / `private`. |
| `--playlist ID` | — | Add the upload to a playlist. |
| `--dry-run` / `--force` | off | Preview the plan / overwrite existing videos. |

Pass a directory as input to render every Markdown/text file inside it.

## Optional: cloud TTS providers

ElevenLabs and Gemini are optional cloud providers. Install the cloud extra and
set the provider-specific environment variables before selecting them:

```bash
pip install -e ".[cloud]"
export ELEVENLABS_API_KEY=...
export ELEVENLABS_VOICE_ID=...
ttsvp render article.md --provider elevenlabs --out output

export GEMINI_API_KEY=...
ttsvp render article.md --provider gemini --out output
```

If a cloud provider fails and `--no-fallback` is not set, the pipeline retries
with local Kokoro.

## Why it's interesting

- **Local-first, zero API keys** — the default path synthesizes speech on-device
  (Kokoro) and renders with ffmpeg: no account, no per-use cost, and no audio
  sent to a cloud service (the Kokoro model is fetched once on first use).
- **Provider abstraction** — local and cloud TTS behind one interface, with
  automatic fallback to local when a cloud provider fails.
- **Idempotent CLI** — `--dry-run`, `--force`, skips inputs whose output already exists, batch over a directory.

## Optional: publish to YouTube

Uploads the rendered video via the YouTube Data API v3 (OAuth desktop flow,
resumable upload, optional playlist add).

```bash
pip install -e ".[youtube]"
export TTSVP_YT_CLIENT_SECRETS=client_secrets.json   # OAuth desktop app from Google Cloud
export TTSVP_YT_TOKEN=youtube_token.json             # created on first run
ttsvp render article.md --out output/article.mp4 \
  --provider kokoro --publish youtube --privacy unlisted --playlist <PLAYLIST_ID>
```

Credentials are never read from source — only from those env vars (or paths you
pass). They are gitignored.

## Docs

- [docs/architecture.md](docs/architecture.md)
- [docs/agent-workflow.md](docs/agent-workflow.md)
- [README.ja.md](README.ja.md)

## License

MIT (see `LICENSE`).
