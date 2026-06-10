# AGENTS.md — tts-video-pipeline

Short, always-on rules for coding agents. Detailed workflow lives in
[docs/agent-workflow.md](docs/agent-workflow.md); architecture in
[docs/architecture.md](docs/architecture.md). If this file conflicts with the
detailed docs, this file wins.

## Must follow

- Never commit API keys, OAuth tokens, service-account JSON, client names, or
  personal data.
- The default pipeline path MUST run with **zero API keys** using local Kokoro TTS.
- Cloud TTS providers and YouTube publishing are **optional plugins**; the core
  must not import them at module load time.
- Read secrets only from environment variables or an untracked config file.
- Do not commit generated artifacts (`output/`, audio, video).

## Standard Make targets

`make install` / `make lint` / `make lint-fix` / `make test` / `make build` /
`make dev` / `make typecheck` / `make demo`

## Layout

- `src/ttsvp/text/` — text preparation
- `src/ttsvp/providers/` — TTS providers behind one interface
- `src/ttsvp/render/` — ffmpeg video rendering
- `src/ttsvp/publish/` — optional publishing plugins
- `src/ttsvp/cli.py` — CLI entrypoint

## Reporting on completion

List changed files, the reason for each, the blast radius, what the user should
check, and the verification commands you ran with their results.
