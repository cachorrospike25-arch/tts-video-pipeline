# Local-First Video Narration

Short articles are often easier to share as narrated videos. This demo shows how
a Markdown file can become a simple video without any cloud account or API key.

The pipeline first cleans the Markdown, removes formatting that should not be
spoken aloud, and prepares the remaining text for narration.

Kokoro then generates speech locally. ffmpeg combines the narration with a
simple visual background and title card, producing a ready-to-share MP4.

Cloud voices and YouTube publishing can be added later, but the default workflow
stays local, repeatable, and inexpensive.
