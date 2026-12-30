"""Command line interface: horror-reel <command> ..."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import ffmpeg_tools
from .pack import make_pack
from .scenes import make_srt, parse_script, time_scenes

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def _load_script(path: Path, audio: Path | None):
    title, scenes = parse_script(path.read_text(encoding="utf-8"))
    total = ffmpeg_tools.duration_of(audio) if audio else None
    return title, time_scenes(scenes, total_duration=total)


def cmd_scenes(args) -> int:
    title, scenes = _load_script(Path(args.script),
                                 Path(args.audio) if args.audio else None)
    if title:
        print(f"Title: {title}")
    for s in scenes:
        print(f"{s.index:>3}. [{s.start:6.2f}-{s.end:6.2f}s] {s.text}")
    print(f"Total: {scenes[-1].end:.2f}s, {len(scenes)} scenes")
    return 0


def cmd_srt(args) -> int:
    _, scenes = _load_script(Path(args.script),
                             Path(args.audio) if args.audio else None)
    out = Path(args.output)
    out.write_text(make_srt(scenes), encoding="utf-8")
    print(f"SRT likha: {out} ({len(scenes)} lines)")
    return 0


def cmd_build(args) -> int:
    audio = Path(args.audio) if args.audio else None
    _, scenes = _load_script(Path(args.script), audio)
    images = sorted(p for p in Path(args.images).iterdir()
                    if p.suffix.lower() in IMAGE_EXTS)
    if not images:
        print(f"error: {args.images} me koi image nahi mili", file=sys.stderr)
        return 1
    srt_path = None
    if not args.no_captions:
        srt_path = Path(args.output).with_suffix(".srt")
        srt_path.write_text(make_srt(scenes), encoding="utf-8")
    out = ffmpeg_tools.build_reel(images, scenes, Path(args.output),
                                  audio=audio, srt=srt_path)
    print(f"Reel ban gaya: {out}")
    print(json.dumps(ffmpeg_tools.check_video(out), indent=2,
                     ensure_ascii=False))
    return 0


def cmd_check(args) -> int:
    frames = Path(args.frames) if args.frames else None
    print(json.dumps(ffmpeg_tools.check_video(Path(args.video), frames),
                     indent=2, ensure_ascii=False))
    return 0


def cmd_compress(args) -> int:
    out = ffmpeg_tools.compress_to_target(Path(args.video), Path(args.output),
                                          target_mb=args.target_mb)
    size = out.stat().st_size / 1_000_000
    print(f"Compressed: {out} ({size:.1f} MB, target {args.target_mb} MB)")
    return 0


def cmd_pack(args) -> int:
    text = make_pack(args.topic, kind=args.kind)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Pack likha: {args.output}")
    else:
        print(text)
    return 0


def cmd_demo(args) -> int:
    """Build a sample reel with generated images — no assets needed."""
    work = Path(args.output).parent / "demo-assets"
    work.mkdir(parents=True, exist_ok=True)
    colours = ["0x1a0a2e", "0x0d1b2a", "0x2b0a0a"]
    images = []
    for i, colour in enumerate(colours, 1):
        img = work / f"scene{i}.png"
        ffmpeg_tools.run(["ffmpeg", "-y", "-f", "lavfi",
                          "-i", f"color=c={colour}:s=1080x1920",
                          "-frames:v", "1", str(img)])
        images.append(img)
    script = work / "script.txt"
    script.write_text(
        "# title: Demo — Teesri Dastak\n"
        "Raat ke do baje darwaze par dastak hui.\n"
        "Usne pucha, kaun hai? Koi jawab nahi aaya.\n"
        "Teesri dastak par darwaza khud khul gaya.\n", encoding="utf-8")
    _, scenes = _load_script(script, None)
    srt = Path(args.output).with_suffix(".srt")
    srt.write_text(make_srt(scenes), encoding="utf-8")
    out = ffmpeg_tools.build_reel(images, scenes, Path(args.output), srt=srt)
    print(f"Demo reel: {out}")
    print(json.dumps(ffmpeg_tools.check_video(out), indent=2,
                     ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="horror-reel",
        description="Hindi horror/story script se 9:16 reel banao "
                    "(script + images + voice -> MP4, captions ke saath).")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scenes", help="script ke scenes aur timing dekho")
    p.add_argument("script"); p.add_argument("--audio")
    p.set_defaults(func=cmd_scenes)

    p = sub.add_parser("srt", help="script se .srt subtitle banao")
    p.add_argument("script"); p.add_argument("-o", "--output", default="out.srt")
    p.add_argument("--audio", help="voice file, timing uske hisaab se")
    p.set_defaults(func=cmd_srt)

    p = sub.add_parser("build", help="reel MP4 banao")
    p.add_argument("script")
    p.add_argument("--images", required=True, help="images wala folder")
    p.add_argument("--audio", help="voiceover MP3/WAV (optional)")
    p.add_argument("-o", "--output", default="reel.mp4")
    p.add_argument("--no-captions", action="store_true")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("check", help="video check: size, volume, frames")
    p.add_argument("video")
    p.add_argument("--frames", help="start/middle/end frame is folder me")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("compress", help="upload ke liye size kam karo")
    p.add_argument("video"); p.add_argument("-o", "--output", required=True)
    p.add_argument("--target-mb", type=float, default=45.0)
    p.set_defaults(func=cmd_compress)

    p = sub.add_parser("pack", help="title + hashtags pack banao")
    p.add_argument("topic")
    p.add_argument("--kind", default="horror",
                   choices=["horror", "story", "islamic", "funny"])
    p.add_argument("-o", "--output")
    p.set_defaults(func=cmd_pack)

    p = sub.add_parser("demo", help="bina assets ke sample reel banao")
    p.add_argument("-o", "--output", default="demo-reel.mp4")
    p.set_defaults(func=cmd_demo)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
