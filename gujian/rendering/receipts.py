"""Validate a source frame and its production receipt as one unit."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

from .quality import png
from .storage import MARKER, read, safe

IDENTITY = ("sceneHash", "build", "camera", "device", "samples")


class DifferentCapture(ValueError):
    """A valid frame belonging to another camera, device or scene."""


@dataclass(frozen=True)
class Sequence:
    frames: Path
    receipts: Path | None

    @property
    def root(self):
        if self.frames.name == "frames" and (self.frames.parent / MARKER).is_file():
            return self.frames.parent
        return self.frames

    @classmethod
    def find(cls, source: Path):
        if not source.is_dir() or source.is_symlink():
            raise ValueError("Expected a frame directory")
        if source.name == "frames" and (source.parent / MARKER).exists():
            source = source.parent
        if (source / MARKER).exists():
            frames, records = source / "frames", source / "receipts"
        elif (source / ".lan").is_dir():
            if (source / ".lan").is_symlink():
                raise ValueError("Symlinked receipt folder")
            frames, records = source, source / ".lan" / "receipts"
        else:
            return cls(source, None)
        if any(p.is_symlink() for p in (frames, records)):
            raise ValueError("Symlinked sequence folder")
        return cls(frames, records)

    def load(self, n, shot, expected=None, *, embed=False, stage=None, retain=False):
        path = safe(self.frames / f"{n:04d}.png")
        if not path.is_file():
            raise FileNotFoundError(path)
        record = dict(frame=n)
        if self.receipts is not None:
            file = safe(self.receipts / f"{n:04d}.json")
            if not file.is_file():
                raise ValueError("receipt")
            record = validate(read(file), n)
            if expected and any(record[key] != expected[key] for key in IDENTITY):
                raise DifferentCapture("identity")
        data = path.read_bytes()
        sample = png(data, shot, record, embed=embed, retain=retain)
        if stage is not None:
            with stage.open("xb") as tmp:
                tmp.write(data)
        return sample


def validate(raw, n):
    keys = ("frame", *IDENTITY, "job", "seconds", "size", "sha256")
    if (
        not all(k in raw for k in keys)
        or type(raw["frame"]) is not int
        or raw["frame"] != n
        or any(
            not isinstance(raw[k], str) or not raw[k] for k in ("device", "job", "build", "camera")
        )
        or any(type(raw[k]) is not int or raw[k] < 1 for k in ("samples", "size"))
        or any(
            not isinstance(raw[k], str) or not re.fullmatch("[0-9a-f]{64}", raw[k])
            for k in ("sceneHash", "sha256")
        )
        or type(raw["seconds"]) not in (float, int)
        or not math.isfinite(raw["seconds"])
        or raw["seconds"] < 0
    ):
        raise ValueError("receipt")
    record = {key: raw[key] for key in keys}
    if "hits" in raw:
        if not isinstance(raw["hits"], list) or not all(
            isinstance(h, dict)
            and h.get("kind") in ("near", "crossing")
            and isinstance(h.get("object"), str)
            for h in raw["hits"]
        ):
            raise ValueError("receipt")
        record["hits"] = raw["hits"]
    return record
