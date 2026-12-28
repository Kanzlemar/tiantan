"""Versioned JSON projects and public assembly recipes."""

from __future__ import annotations

import json
from dataclasses import dataclass
from math import cos, pi, sin, tan
from pathlib import Path

from .assembly import Assembly, Joint, Pose
from .dougong import HallBracket
from .parameters import validate
from .roof import Boards, Finial, Profile, Rafters, Roof
from .timber import Beam, Column, Dougong, Footing, Frieze, Platform, Railing


@dataclass(frozen=True)
class Pavilion:
    sides: int = 6
    radius: float = 2.65
    column_height: float = 3.15
    column_radius: float = 0.16
    column_finish: str = "vermilion"
    doukou: float = 0.066
    steps: int = 3
    overhang: float = 1.05
    rise: float = 2.42
    upturn: float = 0.43
    tiles: str = "green"
    railings: bool = True

    def build(self, name="Pavilion") -> Assembly:
        validate(self)
        n = self.sides
        profile = Profile(n, self.radius, self.overhang, self.rise, self.upturn)
        bracket = Dougong(self.doukou, self.steps)
        length = 2 * self.radius * sin(pi / n)
        if length <= 2 * (3.4 + 1.36 * (self.steps - 1)) * self.doukou:
            raise ValueError("Brackets are too wide for this bay. Reduce doukou or steps")
        if length < 3.1 * self.column_radius * (sin(pi / n) + cos(pi / n)):
            raise ValueError("Adjacent column bases overlap. Reduce column_radius")
        if self.rise > self.radius * 1.7 or self.upturn > self.overhang * 0.85:
            raise ValueError("Check rise and upturn against radius and overhang")
        footing = Footing(self.column_radius)
        column = Column(self.column_height, self.column_radius, self.column_finish)
        beam = Beam(length, half_angle=pi / n)
        railing = Railing(length, self.column_radius, pi / n)
        frieze = Frieze(length, self.column_radius, pi / n)
        assembly = Assembly(name)
        # Leave the entire square of each rotated footing inside the platform.
        apron = max(0.68, 1.55 * self.column_radius * (1 + tan(pi / n)) + 0.06)
        assembly.add("platform", Platform(n, self.radius, apron=apron))
        for i in range(1, n + 1):
            assembly.attach(f"foot-{i}", footing, "platform", f"post-{i}")
            assembly.attach(f"column-{i}", column, f"foot-{i}")
            assembly.attach(f"bracket-{i}", bracket, f"column-{i}")
        for i in range(1, n + 1):
            # Bay 1 faces south and spans the last and first columns.
            for key, part, socket in (("frieze", frieze, "head"), ("rail", railing, "rail")):
                if socket == "rail" and (i == 1 or not self.railings):
                    continue
                assembly.add(
                    f"{key}-{i}",
                    part,
                    joints=(
                        Joint(f"column-{i - 1 or n}", socket, "start"),
                        Joint(f"column-{i}", socket, "end"),
                    ),
                )
            assembly.add(
                f"beam-{i}",
                beam,
                joints=(
                    Joint(f"bracket-{i - 1 or n}", "top", "start"),
                    Joint(f"bracket-{i}", "top", "end"),
                ),
            )
        assembly.add(
            "rafters",
            Rafters(profile),
            joints=tuple(Joint(f"beam-{i}", "top", f"tie-{i}") for i in range(1, n + 1)),
        )
        assembly.attach("boards", Boards(profile), "rafters")
        assembly.attach("tiles", Roof(profile, self.tiles), "boards")
        assembly.attach("crown", Finial(profile.apex * 1.24), "tiles")
        return assembly


@dataclass(frozen=True)
class Bay:
    span: float = 3.2
    column_height: float = 3.15
    doukou: float = 0.066

    def build(self, name="Timber bay") -> Assembly:
        validate(self)
        a = Assembly(name)
        for side, sign in (("left", -1), ("right", 1)):
            a.add(side + "-foot", Footing(), Pose(x=sign * self.span / 2))
            a.attach(side + "-post", Column(self.column_height), side + "-foot")
            a.attach(side + "-bracket", Dougong(self.doukou), side + "-post")
        a.add(
            "beam",
            Beam(self.span),
            joints=(Joint("left-bracket", "top", "start"), Joint("right-bracket", "top", "end")),
        )
        return a


RECIPES = {"pavilion": Pavilion, "bay": Bay, "bracket": HallBracket}


def _unique(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate field {k!r}")
        obj[k] = v
    return obj


def load(path: Path | str) -> Assembly:
    path = Path(path)
    if path.is_dir():
        path /= "building.json"
    doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    fields = ("version", "name", "type", "parameters")
    if not isinstance(doc, dict) or set(doc) - {"$schema"} != set(fields):
        raise ValueError(f"Expected fields: {', '.join(fields)}")
    if "$schema" in doc and not isinstance(doc["$schema"], str):
        raise ValueError("$schema must be a string")
    if type(doc["version"]) is not int or doc["version"] != 1:
        raise ValueError("Expected project version 1")
    if not isinstance(doc["type"], str) or doc["type"] not in RECIPES:
        raise ValueError(f"Expected type in {tuple(RECIPES)}")
    if not isinstance(doc["parameters"], dict):
        raise ValueError("parameters must be an object")
    try:
        recipe = RECIPES[doc["type"]](**doc["parameters"])
    except TypeError as exc:
        raise ValueError(str(exc)) from exc
    return recipe.build(doc["name"])
