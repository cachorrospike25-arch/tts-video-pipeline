import pytest

from ttsvp.publish import get_publisher
from ttsvp.publish.youtube import UploadResult, _resolve


def test_resolve_prefers_explicit(tmp_path, monkeypatch):
    monkeypatch.delenv("TTSVP_YT_TOKEN", raising=False)
    p = tmp_path / "token.json"
    assert _resolve(p, "TTSVP_YT_TOKEN") == p


def test_resolve_falls_back_to_env(monkeypatch):
    monkeypatch.setenv("TTSVP_YT_CLIENT_SECRETS", "/tmp/cs.json")
    from pathlib import Path

    assert _resolve(None, "TTSVP_YT_CLIENT_SECRETS") == Path("/tmp/cs.json")


def test_resolve_missing_raises(monkeypatch):
    monkeypatch.delenv("TTSVP_YT_TOKEN", raising=False)
    with pytest.raises(RuntimeError):
        _resolve(None, "TTSVP_YT_TOKEN")


def test_get_publisher_unknown_raises():
    with pytest.raises(ValueError):
        get_publisher("vimeo")


def test_get_publisher_youtube_constructs(monkeypatch):
    # Constructing must not require google libs (those import lazily at call time).
    monkeypatch.setenv("TTSVP_YT_CLIENT_SECRETS", "/tmp/cs.json")
    monkeypatch.setenv("TTSVP_YT_TOKEN", "/tmp/token.json")
    pub = get_publisher("youtube")
    assert pub.client_secrets.name == "cs.json"


def test_upload_result_url():
    r = UploadResult(video_id="abc123", url="https://www.youtube.com/watch?v=abc123")
    assert r.video_id in r.url
