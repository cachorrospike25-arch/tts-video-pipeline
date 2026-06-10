"""ffmpeg helpers: locate the binary, concatenate audio, render a video.

- A solid-color background (or a supplied image) is looped under the audio.
- A configurable heading + title line are drawn with `drawtext`.
- An optional SRT is burned in via the `subtitles` filter; on failure we
  retry without subtitles.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

_PREFERRED = "/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg"


def ffmpeg_bin() -> str:
    """Prefer ffmpeg-full (has drawtext); fall back to ffmpeg on PATH."""
    if Path(_PREFERRED).exists():
        return _PREFERRED
    return shutil.which("ffmpeg") or "ffmpeg"


def _escape_drawtext(text: str) -> str:
    return text.replace("\\", "\\\\").replace("'", "\\\\'").replace(":", "\\:")


def _escape_path(path: Path) -> str:
    return str(path).replace("\\", "/").replace(":", "\\:")


def concat_audio(parts: list[Path], out_path: Path) -> bool:
    """Concatenate audio files (same codec) into one MP3 via the concat demuxer."""
    if not parts:
        return False
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if len(parts) == 1:
        shutil.copyfile(parts[0], out_path)
        return True

    listing = "\n".join(f"file '{p.resolve()}'" for p in parts)
    list_file = out_path.with_suffix(".concat.txt")
    list_file.write_text(listing, encoding="utf-8")
    try:
        result = subprocess.run(
            [
                ffmpeg_bin(), "-hide_banner", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", str(list_file),
                "-c", "copy", "-y", str(out_path),
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        return result.returncode == 0
    finally:
        list_file.unlink(missing_ok=True)


@dataclass
class VideoStyle:
    heading: str = ""
    width: int = 1280
    height: int = 720
    bg_color: str = "0x1a365d"
    bg_image: Path | None = None


def _build_vf(title: str, style: VideoStyle, srt: Path | None) -> str:
    heading = _escape_drawtext(style.heading) if style.heading else ""
    title_e = _escape_drawtext(title)

    if srt is not None:
        filters = []
        if heading:
            filters.append(
                f"drawtext=text='{heading}':fontsize=36:fontcolor=white:"
                "x=(w-text_w)/2:y=40"
            )
        filters.append(
            f"drawtext=text='{title_e}':fontsize=24:fontcolor=0xa0aec0:"
            "x=(w-text_w)/2:y=90"
        )
        filters.append(
            f"subtitles='{_escape_path(srt)}':force_style='FontSize=20,"
            "PrimaryColour=&HFFFFFF,OutlineColour=&H000000,Outline=2,"
            "MarginV=80,Alignment=2'"
        )
        return ",".join(filters)

    # No subtitles: center the heading + title.
    filters = []
    if heading:
        filters.append(
            f"drawtext=text='{heading}':fontsize=42:fontcolor=white:"
            "x=(w-text_w)/2:y=(h/2)-80"
        )
    filters.append(
        f"drawtext=text='{title_e}':fontsize=28:fontcolor=0xa0aec0:"
        "x=(w-text_w)/2:y=(h/2)+20"
    )
    return ",".join(filters)


def render_video(
    audio_path: Path,
    out_path: Path,
    title: str,
    *,
    style: VideoStyle | None = None,
    srt_path: Path | None = None,
) -> bool:
    style = style or VideoStyle()
    has_srt = srt_path is not None and srt_path.exists()
    vf = _build_vf(title, style, srt_path if has_srt else None)

    if style.bg_image and style.bg_image.exists():
        bg_input = ["-loop", "1", "-i", str(style.bg_image)]
    else:
        bg_input = ["-f", "lavfi", "-i", f"color=c={style.bg_color}:s={style.width}x{style.height}"]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_bin(), "-hide_banner", "-loglevel", "error",
        *bg_input,
        "-i", str(audio_path),
        "-vf", vf,
        "-c:v", "libx264", "-tune", "stillimage",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest", "-y", str(out_path),
    ]
    result = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if result.returncode != 0:
        if has_srt:
            # Retry without burned-in subtitles.
            return render_video(audio_path, out_path, title, style=style, srt_path=None)
        out_path.unlink(missing_ok=True)
        return False
    return True
