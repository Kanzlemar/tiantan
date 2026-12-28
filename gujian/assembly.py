"""Rigid assemblies in metres. Z is up, yaw turns counter-clockwise about Z."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from math import cos, dist, isfinite, remainder, sin, tau
from types import MappingProxyType
from typing import Protocol

from .mesh import Mesh


def positive(**dimensions: float) -> None:
    for name, value in dimensions.items():
        if type(value) not in (int, float) or not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite, positive number")


@dataclass(frozen=True)
class Pose:
    """A right-handed connection frame. Translation in metres, yaw in radians."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    yaw: float = 0.0

    def __post_init__(self):
        for v in (self.x, self.y, self.z, self.yaw):
            if type(v) not in (float, int) or not isfinite(v):
                raise ValueError("Pose coordinates must be finite")

    def __matmul__(self, local: Pose) -> Pose:
        c, s = cos(self.yaw), sin(self.yaw)
        return Pose(
            self.x + c * local.x - s * local.y,
            self.y + s * local.x + c * local.y,
            self.z + local.z,
            self.yaw + local.yaw,
        )

    def inverse(self) -> Pose:
        return Pose(yaw=-self.yaw) @ Pose(-self.x, -self.y, -self.z)


class Component(Protocol):
    """Implement as a frozen dataclass. Identical components share a prototype."""

    layer: str

    def anchors(self) -> Mapping[str, Pose]: ...
    def mesh(self) -> Mesh: ...


@dataclass(frozen=True)
class Joint:
    parent: str
    socket: str
    plug: str


@dataclass(frozen=True)
class Instance:
    id: str
    part: Component
    pose: Pose
    joints: tuple[Joint, ...]
    level: int

    def at(self, port: str) -> Pose:
        return self.pose @ _port(self.part, port)


def _port(part: Component, name: str) -> Pose:
    try:
        return part.anchors()[name]
    except KeyError:
        raise ValueError(f"Unknown {type(part).__name__} anchor {name!r}") from None


class Assembly:
    """Parents must already be placed. Multiple supports must agree in world space."""

    def __init__(self, name: str):
        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name) > 120
            or not name.isprintable()
        ):
            raise ValueError("Expected a printable name of 1–120 characters")
        self.name = name
        self._parts: dict[str, Instance] = {}

    @property
    def parts(self) -> Mapping[str, Instance]:
        return MappingProxyType(self._parts)

    def add(
        self, key: str, part: Component, pose: Pose | None = None, *, joints: tuple[Joint, ...] = ()
    ) -> Instance:
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]+", key) or key in self._parts:
            raise ValueError(f"Invalid or duplicate part ID {key!r}")
        if pose is not None and not isinstance(pose, Pose):
            raise TypeError("Expected a Pose")
        joints = tuple(joints)
        level = 0
        occupied = set()
        for joint in joints:
            if joint.plug in occupied:
                raise ValueError(f"Duplicate plug on {key}: {joint.plug}")
            occupied.add(joint.plug)
            parent = self._parts.get(joint.parent)
            if parent is None:
                raise ValueError(f"Missing parent {joint.parent} for {key}")
            target = parent.at(joint.socket)
            plug = _port(part, joint.plug)
            if pose is None:
                pose = target @ plug.inverse()
            actual = pose @ plug
            gap = dist((target.x, target.y, target.z), (actual.x, actual.y, actual.z))
            if gap > 1.0e-6 or abs(remainder(target.yaw - actual.yaw, tau)) > 1.0e-6:
                raise ValueError(
                    f"Joint mismatch on {key}.{joint.plug} at {joint.parent}.{joint.socket}"
                )
            level = max(level, parent.level + 1)
        instance = Instance(key, part, pose or Pose(), joints, level)
        self._parts[key] = instance
        return instance

    def attach(
        self, key: str, part: Component, parent: str, socket: str = "top", plug: str = "base"
    ) -> Instance:
        return self.add(key, part, joints=(Joint(parent, socket, plug),))

    def manifest(self) -> dict:
        return dict(
            version=1,
            name=self.name,
            units="m",
            up="Z",
            angle="rad",
            parts=[
                dict(
                    id=p.id,
                    kind=type(p.part).__name__,
                    layer=p.part.layer,
                    parameters=asdict(p.part),
                    pose=asdict(p.pose),
                    level=p.level,
                    **({"source": p.part.source_id} if hasattr(p.part, "source_id") else {}),
                    anchors={k: asdict(v) for k, v in p.part.anchors().items()},
                    joints=[asdict(j) for j in p.joints],
                )
                for p in self.parts.values()
            ],
        )

    def glb(self, *, animate: bool = False) -> bytes:
        from .gltf import encode

        return encode(self, animate=animate)
