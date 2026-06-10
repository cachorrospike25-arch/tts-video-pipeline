"""Optional publishing plugins.

Imported lazily so the core pipeline never depends on Google API libraries.
"""

from __future__ import annotations


def get_publisher(name: str, **kwargs):
    if name == "youtube":
        from ttsvp.publish.youtube import YouTubePublisher

        return YouTubePublisher(**kwargs)
    raise ValueError(f"unknown publisher: {name!r}")
