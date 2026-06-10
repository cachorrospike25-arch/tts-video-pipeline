"""Regression test: concat_audio must create the output parent directory.

Found during real-run verification — the demo failed with
"No such file or directory: 'output/article.mp3'" because the output dir
didn't exist yet. Uses real ffmpeg; skipped if ffmpeg is unavailable.
"""

import shutil
import subprocess

import pytest

from ttsvp.render.ffmpeg import concat_audio, ffmpeg_bin


def _ffmpeg_available() -> bool:
    return shutil.which(ffmpeg_bin()) is not None or ffmpeg_bin().startswith("/")


def _make_tone(path) -> None:
    subprocess.run(
        [
            ffmpeg_bin(), "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=0.3",
            "-c:a", "libmp3lame", "-y", str(path),
        ],
        check=True,
        stdin=subprocess.DEVNULL,
    )


@pytest.mark.skipif(not _ffmpeg_available(), reason="ffmpeg not installed")
def test_concat_creates_missing_parent_dir(tmp_path):
    part = tmp_path / "p0.mp3"
    _make_tone(part)
    out = tmp_path / "nested" / "deeper" / "result.mp3"  # parents don't exist
    assert concat_audio([part], out) is True
    assert out.exists()


@pytest.mark.skipif(not _ffmpeg_available(), reason="ffmpeg not installed")
def test_concat_multiple_parts(tmp_path):
    parts = []
    for i in range(2):
        p = tmp_path / f"p{i}.mp3"
        _make_tone(p)
        parts.append(p)
    out = tmp_path / "out" / "joined.mp3"
    assert concat_audio(parts, out) is True
    assert out.exists()


def test_concat_empty_returns_false(tmp_path):
    assert concat_audio([], tmp_path / "x.mp3") is False
