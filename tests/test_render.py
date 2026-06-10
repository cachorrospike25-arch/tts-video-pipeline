from pathlib import Path

from ttsvp.render.ffmpeg import VideoStyle, _build_vf, _escape_drawtext, _escape_path


def test_escape_drawtext_handles_colon_quote_backslash():
    out = _escape_drawtext("Time: it's a \\test")
    assert "\\:" in out
    assert "\\\\'" in out


def test_escape_path_for_subtitles():
    assert _escape_path(Path("/tmp/My Video:1.srt")) == "/tmp/My Video\\:1.srt"


def test_build_vf_without_srt_centers_title():
    vf = _build_vf("My Title", VideoStyle(heading="Heading"), srt=None)
    assert "drawtext" in vf
    assert "subtitles" not in vf
    assert "My Title" in vf


def test_build_vf_with_srt_includes_subtitles_filter(tmp_path):
    srt = tmp_path / "x.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nhi\n")
    vf = _build_vf("T", VideoStyle(heading="H"), srt=srt)
    assert "subtitles=" in vf
    assert "force_style" in vf
