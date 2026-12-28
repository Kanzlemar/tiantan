"""Seven reusable pieces from the Hall's original close-up. No film dependencies."""

from __future__ import annotations

import base64
import gzip
import json
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files

from .assembly import Assembly, Pose, positive
from .mesh import Mesh
from .parameters import validate

NAMES = ("block", "arm-1", "cross-1", "arm-2", "cross-2", "arm-3", "cross-3")


@lru_cache(maxsize=1)
def _source():
    data = files("gujian").joinpath("bracket.json.gz").read_bytes()
    doc = json.loads(gzip.decompress(data))
    if doc["version"] != 1 or len(doc["pieces"]) != len(NAMES):
        raise ValueError("Unknown bracket asset")
    doc["paint"] = base64.b64decode(doc["paint"])
    return doc


@dataclass(frozen=True)
class BracketPiece:
    """The next installation frame is a datum, not a bounding-box contact."""

    member: str
    scale: float = 1.0

    def __post_init__(self):
        if self.member not in NAMES:
            raise ValueError(f"Expected one of {NAMES}")
        positive(scale=self.scale)
        if not 0.05 <= self.scale <= 10:
            raise ValueError("Bracket scale must be 0.05–10")

    @property
    def layer(self):
        if self.member == "block":
            return "block"
        return "arms" if self.member.startswith("arm") else "crosses"

    @property
    def _data(self):
        return _source()["pieces"][NAMES.index(self.member)]

    @property
    def source_id(self):
        return self._data["source"]

    def anchors(self):
        return {"base": Pose(), "top": Pose(*(a * self.scale for a in self._data["top"]))}

    def mesh(self):
        src = self._data
        m = Mesh()
        m.positions = [tuple(v * self.scale for v in p) for p in src["points"]]
        m.normals = [tuple(n) for n in src["normals"]]
        m.faces.update({k: list(v) for k, v in src["faces"].items()})
        m.finishes.update({k: tuple(v) for k, v in _source()["finishes"].items()})
        if src["uv"]:
            m.uv = [tuple(p) for p in src["uv"]]
            m.textures["斗栱彩绘"] = _source()["paint"]
        return m


@dataclass(frozen=True)
class HallBracket:
    """Install the film bracket anywhere, preserving each piece's source address."""

    scale: float = 1.0

    def install(
        self,
        assembly: Assembly,
        *,
        parent: str | None = None,
        socket="top",
        prefix="",
        pose: Pose | None = None,
    ):
        validate(self)
        if parent is not None and pose is not None:
            raise ValueError("Use either a parent socket or a free pose")
        if any(prefix + name in assembly.parts for name in NAMES):
            raise ValueError("Choose a unique prefix for each bracket")
        for member in NAMES:
            piece = BracketPiece(member, self.scale)
            key = prefix + member
            if parent is None:
                last = assembly.add(key, piece, pose)
            else:
                last = assembly.attach(key, piece, parent, socket)
            parent, socket = key, "top"
        return last

    def build(self, name="Hall bracket") -> Assembly:
        assembly = Assembly(name)
        self.install(assembly)
        return assembly
