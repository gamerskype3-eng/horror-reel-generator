"""FFmpeg helpers: build a 9:16 reel, check it, compress it.

Design rules baked in (learned from real uploads):
- Smooth slow zoom only. No camera shake, no jitter.
- Audio is normalised to 48 kHz stereo before any concat, and the
  final mix uses ``alimiter=...:level=0`` so the ceiling is real
  (the default makeup gain can push peaks back over 0 dB).
- ``check`` extracts start/middle/end frames so a human can frame-check
  before posting, and reports the measured max volume.
- ``compress`` caps bitrate to hit a target file size (browser uploads
  often reject very large files).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from .scenes import Scene

WIDTH, HEIGHT, FPS = 1080, 1920, 30


def _require(tool: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise RuntimeError(f"{tool} not found on PATH — install FFmpeg first")
    return path


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def probe(path: Path) -> dict:
    out = run([_require("ffprobe"), "-v", "quiet", "-print_format", "json",
               "-show_format", "-show_streams", str(path)]).stdout
    return json.loads(out)


def duration_of(path: Path) -> float:
    return float(probe(path)["format"]["duration"])


def build_reel(images: list[Path], scenes: list[Scene], output: Path,
               audio: Path | None = None, srt: Path | None = None) -> Path:
    """One image per scene (images cycle if fewer than scenes)."""
    if not images:
        raise ValueError("at least one image is required")
    ffmpeg = _require("ffmpeg")
    cmd: list[str] = [ffmpeg, "-y"]
    for i, scene in enumerate(scenes):
        # Single still frame per scene: zoompan's d= generates the
        # scene's frames. Looping the input here would multiply them.
        cmd += ["-i", str(images[i % len(images)])]
    audio_index = None
    if audio is not None:
        audio_index = len(scenes)
        cmd += ["-i", str(audio)]

    filters = []
    for i, scene in enumerate(scenes):
        # Segment runs until the next scene starts (gap included), so
        # video length matches the subtitle/voice timeline.
        seg_end = scenes[i + 1].start if i + 1 < len(scenes) else scene.end
        frames = max(1, int(round((seg_end - scene.start) * FPS)))
        # Scale up first so zoompan has pixels to move through, then a
        # slow eased-feeling zoom-in. zoompan is deterministic: no shake.
        filters.append(
            f"[{i}:v]scale={WIDTH * 2}:{HEIGHT * 2}:"
            f"force_original_aspect_ratio=increase,"
            f"crop={WIDTH * 2}:{HEIGHT * 2},"
            f"zoompan=z='min(1+0.0008*on,1.18)':d={frames}:"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"s={WIDTH}x{HEIGHT}:fps={FPS},setsar=1[v{i}]"
        )
    concat_inputs = "".join(f"[v{i}]" for i in range(len(scenes)))
    filters.append(f"{concat_inputs}concat=n={len(scenes)}:v=1:a=0[vout]")

    if srt is not None:
        # Escape the path for the subtitles filter.
        escaped = str(srt.resolve()).replace("\\", "/").replace(":", "\\:")
        filters.append(
            f"[vout]subtitles='{escaped}':force_style="
            f"'FontSize=13,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,"
            f"BorderStyle=1,Outline=2,Alignment=2,MarginV=90'[vsub]"
        )
        video_label = "[vsub]"
    else:
        video_label = "[vout]"

    cmd += ["-filter_complex", ";".join(filters), "-map", video_label]
    if audio_index is not None:
        cmd += ["-map", f"{audio_index}:a",
                "-af", "aresample=48000,alimiter=limit=0.89:level=0",
                "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-movflags", "+faststart", str(output)]
    output.parent.mkdir(parents=True, exist_ok=True)
    run(cmd)
    return output


def max_volume_db(path: Path) -> float | None:
    proc = subprocess.run(
        [_require("ffmpeg"), "-i", str(path), "-af", "volumedetect",
         "-f", "null", "-"], capture_output=True, text=True)
    match = re.search(r"max_volume:\s*(-?[\d.]+) dB", proc.stderr)
    return float(match.group(1)) if match else None


def extract_check_frames(path: Path, out_dir: Path) -> list[Path]:
    total = duration_of(path)
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for name, at in [("start", 0.2), ("middle", total / 2),
                     ("end", max(0.0, total - 0.3))]:
        frame = out_dir / f"{path.stem}-{name}.jpg"
        run([_require("ffmpeg"), "-y", "-ss", f"{at:.2f}", "-i", str(path),
             "-frames:v", "1", "-q:v", "3", str(frame)])
        frames.append(frame)
    return frames


def check_video(path: Path, frames_dir: Path | None = None) -> dict:
    info = probe(path)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"),
                 {})
    report = {
        "file": str(path),
        "duration_seconds": round(float(info["format"]["duration"]), 2),
        "size_mb": round(Path(path).stat().st_size / 1_000_000, 2),
        "width": video.get("width"),
        "height": video.get("height"),
        "max_volume_db": max_volume_db(path),
    }
    report["vertical_9_16"] = (
        report["width"] and report["height"]
        and abs(report["width"] / report["height"] - 9 / 16) < 0.01)
    report["audio_safe"] = (
        None if report["max_volume_db"] is None
        else report["max_volume_db"] < -0.5)
    if frames_dir is not None:
        report["check_frames"] = [str(p) for p in
                                  extract_check_frames(path, frames_dir)]
    return report


def compress_to_target(path: Path, output: Path, target_mb: float = 45.0) -> Path:
    """Re-encode with a bitrate cap so the result is near target_mb."""
    seconds = duration_of(path)
    if seconds <= 0:
        raise ValueError("could not read duration")
    total_kbps = int(target_mb * 8000 / seconds)
    audio_kbps = 128
    video_kbps = max(200, total_kbps - audio_kbps)
    run([_require("ffmpeg"), "-y", "-i", str(path),
         "-c:v", "libx264", "-b:v", f"{video_kbps}k",
         "-maxrate", f"{int(video_kbps * 1.25)}k",
         "-bufsize", f"{video_kbps * 2}k",
         "-c:a", "aac", "-b:a", f"{audio_kbps}k",
         "-movflags", "+faststart", str(output)])
    return output
