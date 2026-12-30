"""Script parsing and subtitle timing.

A script is a plain UTF-8 text file. Each non-empty line is one scene
(one spoken line). Lines starting with ``#`` are comments; the first
``# title: ...`` line sets the title.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Scene:
    index: int
    text: str
    start: float = 0.0
    end: float = 0.0

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


def parse_script(text: str) -> tuple[str, list[Scene]]:
    title = ""
    scenes: list[Scene] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            body = line.lstrip("#").strip()
            if body.lower().startswith("title:") and not title:
                title = body.split(":", 1)[1].strip()
            continue
        scenes.append(Scene(index=len(scenes) + 1, text=line))
    if not scenes:
        raise ValueError("script me koi scene line nahi mili (no scene lines found)")
    return title, scenes


def estimate_seconds(text: str, chars_per_second: float = 13.0,
                     minimum: float = 2.0) -> float:
    """Rough spoken duration for one line (Hindi narration pace)."""
    spoken = len([c for c in text if not c.isspace()])
    return max(minimum, spoken / chars_per_second)


def time_scenes(scenes: list[Scene], total_duration: float | None = None,
                gap: float = 0.25) -> list[Scene]:
    """Assign start/end to every scene.

    If ``total_duration`` (the real voiceover length) is given, scene
    lengths are scaled proportionally so subtitles match the voice.
    Otherwise each scene uses its estimated spoken length.
    """
    weights = [estimate_seconds(s.text) for s in scenes]
    if total_duration is not None:
        if total_duration <= 0:
            raise ValueError("total_duration must be positive")
        usable = max(1.0, total_duration - gap * max(0, len(scenes) - 1))
        scale = usable / sum(weights)
        weights = [w * scale for w in weights]
    cursor = 0.0
    for scene, length in zip(scenes, weights):
        scene.start = cursor
        scene.end = cursor + length
        cursor = scene.end + gap
    return scenes


def _srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def make_srt(scenes: list[Scene]) -> str:
    blocks = []
    for scene in scenes:
        blocks.append(
            f"{scene.index}\n{_srt_time(scene.start)} --> "
            f"{_srt_time(scene.end)}\n{scene.text}\n"
        )
    return "\n".join(blocks)
