from pathlib import Path

from ttsvp.cli import _output_for, main


def test_output_for_explicit_file():
    out = _output_for("output/article.mp4", Path("foo.md"), multiple=False)
    assert out == Path("output/article.mp4")


def test_output_for_dir_without_suffix_derives_stem(tmp_path):
    # `--out output` (no suffix, not yet existing) → treat as dir, derive name.
    out = _output_for(str(tmp_path / "output"), Path("my_post.md"), multiple=False)
    assert out.name == "my_post.mp4"
    assert out.parent.name == "output"


def test_output_for_trailing_slash_is_dir(tmp_path):
    out = _output_for(str(tmp_path) + "/", Path("clip.md"), multiple=False)
    assert out.name == "clip.mp4"


def test_output_for_multiple_always_dir(tmp_path):
    out = _output_for(str(tmp_path / "vids.mp4"), Path("a.md"), multiple=True)
    # Even with a .mp4-looking arg, batching forces directory semantics.
    assert out.name == "a.mp4"


def test_dry_run_reports_plan(tmp_path, capsys):
    src = tmp_path / "my_article.md"
    src.write_text("# Hello\n\nSome body text.\n")
    rc = main(["render", str(src), "--out", str(tmp_path / "out"), "--dry-run"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "[dry-run]" in out
    assert "my_article.md" in out
    assert "My Article" in out  # derived title


def test_dry_run_cloud_provider_reports_chunks(tmp_path, capsys):
    src = tmp_path / "long.md"
    src.write_text("word " * 4000)  # > elevenlabs 5000-char limit
    rc = main(["render", str(src), "--out", str(tmp_path), "--provider", "elevenlabs", "--dry-run"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "chunks=" in out
    # 20000 chars / 5000 → multiple chunks
    assert "chunks=1)" not in out


def test_skip_when_output_exists(tmp_path, capsys):
    src = tmp_path / "a.md"
    src.write_text("body")
    out = tmp_path / "a.mp4"
    out.write_bytes(b"existing")
    rc = main(["render", str(src), "--out", str(out)])
    assert rc == 0
    assert "[skip]" in capsys.readouterr().out


def test_no_inputs_errors(tmp_path):
    assert main(["render", str(tmp_path / "missing.md")]) == 1


def test_directory_expansion(tmp_path, capsys):
    (tmp_path / "a.md").write_text("x")
    (tmp_path / "b.txt").write_text("y")
    (tmp_path / "image.png").write_bytes(b"x")
    rc = main(["render", str(tmp_path), "--out", str(tmp_path / "o"), "--dry-run"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "a.md" in out and "b.txt" in out
    assert "image.png" not in out
