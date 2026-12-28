"""Read the late-Qing rest pose, without changing the documentary's clock or mesh cache."""

from dataclasses import dataclass
from math import atan2, pi


@dataclass(frozen=True)
class Layer:
    key: str
    group: str
    lift: float  # additional vertical separation from previous layer, in metres


def _stack():
    yield Layer("stone", "stone", 0)
    yield Layer("frame", "frame", 0)
    for tier in ("lower", "middle", "upper"):
        yield Layer(
            tier + "-wall",
            "frame" if tier == "lower" else "enclosure",
            0 if tier == "lower" else 5.4,
        )
        for name, distance in (
            ("brackets", 1.0),
            ("purlins", 1.93),
            ("rafters", 1.28),
            ("boards", 1.36),
            ("mortar", 0.26),
            ("tiles", 1.87),
        ):
            yield Layer(tier + "-" + name, name, distance)
    yield Layer("finial", "finial", 3.5)


LAYERS = list(_stack())
BY_KEY = {layer.key: layer for layer in LAYERS}
TIERS = {"下檐": "lower", "中檐": "middle", "上檐": "upper"}
ROLES = {
    "额枋": "wall",
    "光绪斗栱": "brackets",
    "连檐": "purlins",
    "环檩": "purlins",
    "椽": "rafters",
    "飞檐": "rafters",
    "望板": "boards",
    "灰背": "mortar",
    "瓦胎": "tiles",
    "光绪板瓦": "tiles",
    "光绪筒瓦": "tiles",
}


def layer_for(item):
    """A layer is a display convention, not an inferred load path."""
    _, name, group, _, life = item[:5]
    if not any(a <= 120 < b for a, b in life):
        return None
    if group in ("祈谷坛 · 上成", "祈谷坛 · 中成", "祈谷坛 · 下成"):
        return "stone"
    if group == "特写 · 平身科斗栱":
        return "lower-brackets"
    if not group.startswith("祈年殿 · "):
        return None
    _, part, *sub = group.split(" · ")
    if part in TIERS:
        return TIERS[part] + "-" + ROLES[sub[0]]
    if part == "匾额":
        return "upper-wall"
    if part == "宝顶":
        return "finial"
    if part == "藻井":
        return "upper-purlins"
    if part == "隔扇":
        return "lower-wall"
    return "frame"


def sector(item, prototype, count=48):
    """Use the mesh centre, not the origin shared by radial instances."""
    x, y, z = prototype[3]
    t = item[3]
    a = t[0] * x + t[1] * y + t[2] * z + t[3]
    b = t[4] * x + t[5] * y + t[6] * z + t[7]
    return int(((atan2(a, -b) / (2 * pi)) % 1) * count) % count
