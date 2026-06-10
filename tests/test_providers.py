import pytest

from ttsvp.providers import DEFAULT_PROVIDER, get_provider
from ttsvp.providers.base import TTSProvider


def test_default_provider_is_kokoro_and_keyless():
    assert DEFAULT_PROVIDER == "kokoro"
    p = get_provider("kokoro")
    assert isinstance(p, TTSProvider)
    assert p.requires_key is False


def test_cloud_providers_require_key():
    assert get_provider("elevenlabs").requires_key is True
    assert get_provider("gemini").requires_key is True


def test_char_limits():
    assert get_provider("kokoro").char_limit == 0
    assert get_provider("elevenlabs").char_limit == 5000
    assert get_provider("gemini").char_limit == 4800


def test_unknown_provider_raises():
    with pytest.raises(ValueError):
        get_provider("bogus")
