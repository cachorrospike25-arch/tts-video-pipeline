"""CLI for tts-video-pipeline.

    ttsvp render <input.md ...> --out <file-or-dir> [--provider kokoro|elevenlabs|gemini]
        [--title TITLE] [--heading TEXT] [--bg-image PATH] [--keep-audio]
        [--no-fallback] [--dry-run] [--force]

Idempotent: skips an input whose output video already exists unless --force.
--dry-run reports the plan without invoking any TTS model.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ttsvp.providers import DEFAULT_PROVIDER, PROVIDERS, get_provider
from ttsvp.render.ffmpeg import VideoStyle
from ttsvp.text import prepare_text, split_for_limit

TEXT_EXTS = {".md", ".markdown", ".txt"}


def _expand_inputs(inputs: list[str]) -> list[Path]:
    paths: list[Path] = []
    for raw in inputs:
        p = Path(raw)
        if p.is_dir():
            paths.extend(sorted(f for f in p.iterdir() if f.suffix.lower() in TEXT_EXTS))
        elif p.exists():
            paths.append(p)
        else:
            print(f"[warn] not found: {p}", file=sys.stderr)
    return paths


def _title_from(path: Path, explicit: str | None) -> str:
    if explicit:
        return explicit
    return path.stem.replace("_", " ").replace("-", " ").title()


def _output_for(out_arg: str, source: Path, multiple: bool) -> Path:
    out = Path(out_arg)
    # Treat --out as a directory when batching, when it already exists as a
    # directory, when it ends with a slash, or when it has no file suffix
    # (e.g. `--out output`). Otherwise it's an explicit output filename.
    as_dir = multiple or out.is_dir() or out_arg.endswith("/") or out.suffix == ""
    if as_dir:
        out.mkdir(parents=True, exist_ok=True)
        return out / f"{source.stem}.mp4"
    return out


def cmd_render(args: argparse.Namespace) -> int:
    inputs = _expand_inputs(args.input)
    if not inputs:
        print("[error] no input files", file=sys.stderr)
        return 1

    multiple = len(inputs) > 1
    style = VideoStyle(
        heading=args.heading or "",
        bg_image=Path(args.bg_image) if args.bg_image else None,
    )
    if args.size:
        style.width, style.height = (int(v) for v in args.size.lower().split("x"))

    rc = 0
    for src in inputs:
        out_video = _output_for(args.out, src, multiple)
        if out_video.exists() and not args.force:
            print(f"[skip] {src.name} — {out_video.name} already exists")
            continue

        title = _title_from(src, args.title if not multiple else None)

        if args.dry_run:
            raw = src.read_text(encoding="utf-8")
            limit = get_provider(args.provider).char_limit or 0
            chunks = len(split_for_limit(prepare_text(raw), limit)) if limit else 1
            publish = f", publish={args.publish}" if args.publish else ""
            print(
                f"[dry-run] {src.name} → {out_video} "
                f"(provider={args.provider}, fallback={not args.no_fallback}, "
                f"title={title!r}, chunks={chunks}{publish})"
            )
            continue

        # Defer the (potentially heavy) pipeline import until we actually run.
        from ttsvp.pipeline import render as run_pipeline

        print(f"[run] {src.name} (provider={args.provider})")
        try:
            result = run_pipeline(
                src.read_text(encoding="utf-8"),
                out_video,
                title=title,
                provider=args.provider,
                fallback=not args.no_fallback,
                style=style,
                keep_audio=out_video.with_suffix(".mp3") if args.keep_audio else None,
                provider_kwargs={"voice": args.voice} if args.voice else None,
            )
        except Exception as e:
            print(f"[error] {src.name}: {e}", file=sys.stderr)
            rc = 1
            continue
        print(
            f"[ok]   {src.name} → {out_video.name} "
            f"(provider={result.provider_used}, chunks={result.chunks})"
        )

        if args.publish == "youtube":
            try:
                _publish_youtube(result.video_path, title, args)
            except Exception as e:
                print(f"[error] publish {src.name}: {e}", file=sys.stderr)
                rc = 1

    return rc


def _publish_youtube(video_path: Path, title: str, args: argparse.Namespace) -> None:
    from ttsvp.publish import get_publisher

    publisher = get_publisher("youtube")
    print(f"[publish] uploading {video_path.name} to YouTube ({args.privacy}) ...")
    result = publisher.upload(video_path, title=title, privacy=args.privacy)
    print(f"[publish] {result.url}")
    if args.playlist:
        publisher.add_to_playlist(result.video_id, args.playlist)
        print(f"[publish] added to playlist {args.playlist}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ttsvp", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    r = sub.add_parser("render", help="Render text into a narrated video.")
    r.add_argument("input", nargs="+", help="Markdown/text file(s) or a directory.")
    r.add_argument("--out", default="output", help="Output file or directory.")
    r.add_argument("--provider", default=DEFAULT_PROVIDER, choices=PROVIDERS)
    r.add_argument("--title", default=None, help="Video title overlay (single input only).")
    r.add_argument("--heading", default=None, help="Heading line shown above the title.")
    r.add_argument("--bg-image", default=None, help="Background image path.")
    r.add_argument("--voice", default=None, help="Voice id for the provider (e.g. pf_dora for Kokoro pt-BR).")
    r.add_argument("--size", default=None, metavar="WxH", help="Video size, e.g. 1080x1920 for vertical.")
    r.add_argument("--keep-audio", action="store_true", help="Keep the intermediate MP3.")
    r.add_argument("--no-fallback", action="store_true", help="Disable Kokoro fallback.")
    r.add_argument("--publish", default=None, choices=("youtube",),
                   help="Publish the rendered video (optional plugin).")
    r.add_argument("--privacy", default="unlisted",
                   choices=("public", "unlisted", "private"))
    r.add_argument("--playlist", default=None, help="Playlist ID to add the upload to.")
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--force", action="store_true", help="Overwrite existing videos.")
    r.set_defaults(func=cmd_render)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
