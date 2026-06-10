"""Orchestrate: text → speech (chunked) → concatenated audio → video.

Provider selection supports automatic fallback: if the chosen cloud provider
fails (e.g. quota exceeded), the pipeline falls back to the local Kokoro
provider.
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

from ttsvp.providers import DEFAULT_PROVIDER, get_provider
from ttsvp.render.ffmpeg import VideoStyle, concat_audio, render_video
from ttsvp.text import prepare_text, split_for_limit


@dataclass
class RenderResult:
    audio_path: Path
    video_path: Path
    chunks: int
    provider_used: str


def synthesize_to_audio(
    text: str,
    out_audio: Path,
    *,
    provider: str = DEFAULT_PROVIDER,
    fallback: bool = True,
    provider_kwargs: dict | None = None,
) -> str:
    """Synthesize text to a single audio file. Returns the provider actually used."""
    provider_kwargs = provider_kwargs or {}
    order = [provider]
    if fallback and provider != DEFAULT_PROVIDER:
        order.append(DEFAULT_PROVIDER)

    last_error: Exception | None = None
    for name in order:
        tts = get_provider(name, **provider_kwargs)
        limit = tts.char_limit
        chunks = split_for_limit(text, limit) if limit else [text]
        try:
            with tempfile.TemporaryDirectory() as tmp:
                parts: list[Path] = []
                ok = True
                for i, chunk in enumerate(chunks):
                    part = Path(tmp) / f"part_{i:03d}.mp3"
                    if not tts.synthesize(chunk, part):
                        ok = False
                        break
                    parts.append(part)
                if ok and parts and concat_audio(parts, out_audio):
                    return name
        except Exception as e:  # try the next provider
            last_error = e
            continue

    raise RuntimeError(
        f"all providers failed ({', '.join(order)})"
        + (f": {last_error}" if last_error else "")
    )


def render(
    source_text: str,
    out_video: Path,
    *,
    title: str,
    provider: str = DEFAULT_PROVIDER,
    fallback: bool = True,
    style: VideoStyle | None = None,
    keep_audio: Path | None = None,
    provider_kwargs: dict | None = None,
) -> RenderResult:
    """Full pipeline: clean text → speech → video."""
    speakable = prepare_text(source_text)
    limit = get_provider(provider).char_limit or 0
    n_chunks = len(split_for_limit(speakable, limit))

    audio_target = keep_audio or out_video.with_suffix(".mp3")
    used = synthesize_to_audio(
        speakable,
        audio_target,
        provider=provider,
        fallback=fallback,
        provider_kwargs=provider_kwargs,
    )

    if not render_video(audio_target, out_video, title, style=style):
        raise RuntimeError("ffmpeg video rendering failed")

    if keep_audio is None:
        audio_target.unlink(missing_ok=True)

    return RenderResult(
        audio_path=audio_target,
        video_path=out_video,
        chunks=n_chunks,
        provider_used=used,
    )
