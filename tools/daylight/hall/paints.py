"""重绘外檐的曲面展开稿。以存档原创笔画为母本，图样不嵌入实拍像素。"""
from pathlib import Path
import sys, os, re
from resvg_py import svg_to_bytes

BASE = Path(os.environ["TT_STAGE"])
SRC = BASE / "base/src"
sys.path.insert(0, str(SRC))
D = BASE / "parts/paint"
D.mkdir(exist_ok=True, parents=True)
A = BASE / "base/drawing"
from math import *
import numpy as np
from chisel import curve
from contextlib import contextmanager
from frieze import (
    B,
    BB,
    M,
    M2,
    M3,
    W,
    DARK,
    G,
    G2,
    G3,
    R,
    out,
    path,
    shape,
    dot,
    box,
    at,
    ground,
    dragon,
    phoenix,
    serpent,
    head,
    claw,
    flower,
    cloud,
    lotus,
)


def raster(key, path, w, h=None):
    svg = path.read_text()
    sw, sh = map(float, re.search('viewBox="0 0 ([0-9.]+) ([0-9.]+)', svg).groups())
    if not h:
        h = round(w * sh / sw)
    # 重新采样作者的原始矢量稿，而不是放大小图。
    dst = D / (key + ".png")
    dst.write_bytes(svg_to_bytes(svg_string=svg, width=w, height=h))
    print(key, w, h, flush=True)


def archive():
    for k, stem, w in [
        ("hxwings", "双凤青枋", 4656),
        ("hxdragon", "双龙蓝枋", 4656),
        ("hxwing", "升凤", 2352),
        ("hxcloud", "云龙", 2352),
        ("hxcircle", "小柱箍头", 2160),
        ("hxpad", "斗栱间火焰纹", 1200),
        ("hxribbon", "青箍金纹", 1536),
    ]:
        raster(k, A / "彩枋" / (stem + ".svg"), w)
    for k, start, w in [
        ("zgrid0", "外圈", 1536),
        ("zgrid1", "二圈", 1536),
        ("zgrid2", "里圈", 1536),
        ("zpost", "井内贴饰", 2080),
        ("zlong", "井口梁 · 双龙", 3600),
        ("zfeng", "井口梁 · 双凤", 3600),
        ("zang0", "弧梁 · 翎羽", 2450),
        ("zang1", "弧梁 · 云龙", 2450),
        ("zring", "小井", 2630),
        ("zknot", "十字", 792),
    ]:
        raster(k, next((A / "藻井彩样").glob(start + "*.svg")), w)


def write(key, w, sx, sy, label):
    file = D / (label + ".svg")
    file.write_text("".join(out) + "</svg>")
    raster(key, file, w, round(sy * w / sx))


def flaming(x, y, s):
    with at(x, y, s):
        for a in range(0, 360, 60):
            with at(a=a):
                path(
                    "M 8 -9 C 22 -21 19 -29 14 -32 Q 11 -37 22 -42 Q 10 -39 10 -31 C 10 -24 12 -22 5 -18",
                    G,
                    2.9,
                )
                shape("M 0 -9 Q 2 -17 -2 -29 Q 12 -19 6 -8Z", G, 1.4)
        dot(0, 0, 12.5, G2, G3, 1.4)
        dot(0, 0, 9, G, G3, 1)
        path("M -8 4 C 0 -9 9 -6 3 1 Q -3 10 -3 2", G2, 1.45)


def lifetime():
    # 圆椽端寿字，图案按 C07 实拍的横画、竖画和下部回折重新布线。
    ground(200, 200, "#165584")
    for r, c in [(99, "#34436b"), (94, "#efe0a8"), (89, "#10356e"), (82, "#dbb568"), (76, "#123980")]:
        dot(100, 100, r, c)
    for d in [
        "M66 43 H134 M48 62 H152 M100 31 V62",
        "M37 83 H146 V101 H56 V119 H165",
        "M44 118 H57 M101 103 V119 M72 102 H130",
        "M56 137 H93 V156 H68 Z M109 137 H151 M132 120 V154 L119 157 M111 145 h2",
    ]:
        path(d, "#f2ce77", 8)
    write("seal", 576, 200, 200, "03·圆椽寿字")


def trim():
    w = 524
    h = 106
    ground(w, h, "#183774")
    for y, c, dy in [(1, M, 9), (10, W, 3), (92, W, 3), (95, M, 9)]:
        box(0, y, w, dy, c)
    for sx in [1, -1]:
        with at(w / 2, h / 2, sx, 1):
            for i in range(3):
                with at(i * 77 + 33, 0):
                    for s in [-1, 1]:
                        with at(0, 0, 1, s):
                            path(
                                "M -28 0 Q -18 -23 0 -4 Q 23 -28 30 -2 Q 20 -8 8 1 Q 1 11 -10 3 Q -19 -10 -28 0Z",
                                G,
                                1.5,
                                G,
                            )
                            path(
                                "M 1 -1 Q 0 -21 -15 -23 Q-5 -30 0 -19 Q 7 -28 17 -24 Q3 -21 1 -1Z",
                                G,
                                1.3,
                                G,
                            )
                    dot(0, 0, 3.9, G2)
                    dot(28, 0, 2.6, G2)
    write("gildtrim", 1572, w, h, "04·门扇贴金边线")


def run():
    archive()
    lifetime()
    trim()


if __name__ == "__main__":
    run()
