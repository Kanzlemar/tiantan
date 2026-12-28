"""One-based frame numbers match the film player, Blender and the PNG sequence."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHOWCASE = ROOT / "tools" / "showcase"
PRESET = SHOWCASE / "shot.json"


@dataclass(frozen=True)
class Shot:
    title: str
    width: int
    height: int
    fps: int
    frames: int
    beats: tuple[int, ...]
    samples: int | None = None
    loop: bool = False

    @classmethod
    def read(cls, path: Path, *, showcase=False):
        if not path.is_file():
            raise ValueError(f"Missing shot table: {path}. Use the checkout or supply --shot.")
        return cls.parse(json.loads(path.read_text(encoding="utf-8")), showcase=showcase)

    @classmethod
    def parse(cls, data, *, showcase=False):
        if not isinstance(data, dict):
            raise ValueError("Expected a shot object")
        fps, width, height = (data.get(k) for k in ("fps", "width", "height"))
        if any(type(n) is not int or n <= 0 for n in (fps, width, height)):
            raise ValueError("fps, width and height must be positive integers")
        if width % 2 or height % 2:
            raise ValueError("H.264 requires even width and height")
        samples, frames = data.get("samples"), data.get("frames")
        if samples is not None and (type(samples) is not int or samples <= 0):
            raise ValueError("samples must be a positive integer")
        if "duration" in data:
            seconds = data["duration"]
            if type(seconds) not in (int, float) or not (0 < seconds * fps <= 9999):
                raise ValueError("Invalid duration")
            count = round(seconds * fps)
            if abs(count - seconds * fps) > 1e-7 or (frames is not None and frames != count):
                raise ValueError("Duration must match an integral frame count")
            frames = count
        if type(frames) is not int or not 1 <= frames <= 9999:
            raise ValueError("Specify frames (1–9999) or duration in seconds")
        beats = data.get("beats", [1, frames] if frames > 1 else [1])
        if (
            not isinstance(beats, (list, tuple))
            or not beats
            or any(type(x) is not int or not 1 <= x <= frames for x in beats)
            or list(beats) != sorted(set(beats))
        ):
            raise ValueError("beats must be unique, ascending frame numbers in the shot")
        title, loop = data.get("title", "Untitled"), data.get("loop", showcase)
        if type(loop) is not bool or not isinstance(title, str):
            raise ValueError("Expected a string title and a boolean loop")
        return cls(title, width, height, fps, frames, tuple(beats), samples, loop)


@dataclass(frozen=True)
class Pass:
    name: str
    new: tuple[int, ...]
    grid: tuple[int, ...]
    rate: int


def schedule(shot: Shot, progressive: bool, until=None) -> list[Pass]:
    """Keep off-grid beats for review. Only the regular grid sets movie timestamps."""
    stages, seen = [], set()
    if progressive:
        keys = tuple(sorted({1, *shot.beats}))
        stages.append(Pass("beats", keys, keys, shot.fps))
        seen.update(keys)
    for step in (8, 4, 2, 1) if progressive else (1,):
        if shot.fps % step or shot.frames % step:
            continue  # a sparse movie must have the same exact duration
        grid = tuple(range(1, shot.frames + 1, step))
        todo = tuple(f for f in grid if f not in seen)
        rate = shot.fps // step
        stages.append(Pass(str(rate), todo, grid, rate))
        seen.update(grid)
    if until is not None:
        for i, stage in enumerate(stages):
            if stage.name == until:
                return stages[: i + 1]
        raise ValueError("Choose --until from " + ", ".join(s.name for s in stages))
    return stages
