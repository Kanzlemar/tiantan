"""四大枋看明间的上下交替。箍头和找头按 E169、F118 拆成独立可调的笔路。"""
from fresco import *
import baystudy, bracketgold
from filigree import curling, phoenix_rising


def ruyi_frame(x, y, sx, sy, bg, edge):
    with at(x, y, sx, sy):
        p = "M0,-93 Q10,-96 17,-83 C27,-71 39,-81 47,-53 Q64,-47 65,-31 C60,-13 72,-15 70,0 C72,16 60,13 65,31 Q64,47 47,53 C39,81 27,71 17,83 Q7,95 0,94 Q-7,95 -17,83 C-27,71 -39,81 -47,53 Q-64,47 -65,31 C-60,13 -72,16 -70,0 C-72,-15 -60,-13 -65,-31 Q-64,-47 -47,-53 C-39,-81 -27,-71 -17,-83 Q-10,-96 0,-93Z"
        for d, c in [(1.065, BB), (1.026, edge), (0.978, DARK), (0.94, G), (0.912, bg)]:
            with at(s=d):
                shape(p, c, 0.3, c)


def scroll(x, y, scale, col):
    with at(x, y, scale):
        for j in (0.0, 180.0):
            with at(a=j):
                for s0 in [-1, 1]:
                    with at(s=s0, v=1.0):
                        path(
                            "M0 8 Q1 15 8 17 Q20 17 18 9 Q16 3 11 8 Q6 14 13 12 M0 15 Q-1 27 6 31 Q18 37 14 43 Q9 53 4 44 Q2 40 8 40",
                            col,
                            3.1,
                        )
                        shape("M 6 26 Q11 16 18 20 Q19 24 14 25 Q11 35 6 26", col, 0.84)
        flower(0, 0, 12, G)


def frame_pair(d):
    w, h = 1840, 225
    main = B if d else M2
    far = M2 if d else B
    ground(w, h, main)
    for dy, c in [(0, BB), (4, W), (6, far), (12, main)]:
        box(0, dy, w, h - 2 * dy, c)
    for s in (1, -1):
        with at(0 if s == 1 else w, 0, s, 1):
            for x, col in [(16, main), (185, main)]:
                box(x, 2, 42, 221, col, G, 1.56)
                for y in (58, 166):
                    scroll(x + 21, y, 0.858, G)
                for y in (7, 112, 215):
                    flower(x + 21, y, 14)
            box(58, 3, 127, 218, main, W, 0.913)
            for a in range(2):
                for b in range(2):
                    with at(73 + 97 * a, 17 + 190 * b, 1 if a == 0 else -1, 1 if b == 0 else -1):
                        for u in range(4):
                            with at(5 * u, 6 * u, 1.0 - u * 0.111):
                                path(
                                    "M -7 22 Q7 34 17 26 Q25 19 17 14 Q7 11 8 21 Q17 26 16 21 Q15 18 13 20 M11,-9Q16 6 5 12Q-6 14 0 5Q6 2 4 9",
                                    BB,
                                    2.38,
                                )
            ruyi_frame(121, 112, 0.831, 1.069, far, main)
            if d:
                with at(121, 111, 0.591, 1.027):
                    bracketgold.coil()
            else:
                with at(121, 113, -0.869, 1.035):
                    bracketgold.upright()
            for y in [38, 112, 187]:
                with at(228, y, 1, 0.963):
                    for p, col in [(0, BB), (2, G), (5, W), (9, far), (14, M3), (19, main)]:
                        shape(f"M0 {-38+p*.66}H104 L{131-p} 0 L104 {38-p*.66} H0 Z", col, 0)
                    with at(57, 0, 0.711, 0.72, 90):
                        scroll(0, 0, 0.926, G)
            # 多道退晕线保持折角在同一中心线上。
            for x, y in [(278, 37), (271, 110), (268, 185)]:
                flower(x, y, 13)
            for j, c in [
                (0, BB),
                (4, G),
                (7, M3),
                (11, W),
                (20, BB),
                (29, far),
                (40, W),
                (44, main),
                (50, far),
            ]:
                x = 364 + j
                shape(f"M{x} 0 H928 V225 H{x} l-40 -55 l40 -57 l-40 -58 Z", c, 0.39, c)
            if d:
                with at(467, 110, 0.973, 1.013):
                    bracketgold.rise_bird()
            else:
                with at(463, 113, 1.194, 0.986):
                    bracketgold.ascent()
            for a in [1, -1]:
                cloud(511, 112 + 74 * a, 0.638, a)
            for j, c in [
                (0, BB),
                (7, G),
                (11, M3),
                (14, W),
                (20, B),
                (27, W),
                (32, M2),
                (39, BB),
                (44, main),
            ]:
                x = 577 + j
                shape(f"M{x} 3 H932 V222 H{x} l-31 -54 l31 -56 l-31 -54 Z", c, 0)
            if d:
                with at(574, -8, 0.661, 0.931):
                    baystudy.gold_pair()
            else:
                with at(561, -4, 0.691, 0.78):
                    baystudy.azure_bird()
    if d:
        baystudy.jewel(920, 86, 0.976)
    else:
        with at(920, 49, 0.924, 0.94):
            baystudy.peony()
        baystudy.fleck(920, 109, 0.592, 1, "#8d5c27")
    write("twindragon" if d else "phoenix", 6748, w, h, "06·升降双龙大枋" if d else "05·绿地双凤大枋")


def purlin():
    # 半圆柱挑檐檩的图案从实拍中回看。居中行龙，左右展翅。
    w, h = 2160, 122
    ground(w, h, BB)
    for x, c in [(2, W), (4, M2), (10, B), (13, BB)]:
        box(x, x * 0.5, w - 2 * x, h - x, c)
    for side in [1, -1]:
        with at(0 if side == 1 else w, 0, side, 1.0):
            box(5, 0, 409, h, M2, W, 1.41)
            ruyi_frame(212, 61, 1.37, 0.582, BB, M2)
            with at(209, 61, 0.671, 0.533):
                dragon()
            for k in [-1, 1]:
                scroll(211 + 113 * k, 62, 0.89, G)
            for k in [0, 1]:
                with at(358, 32 + 58 * k, 0.86, 0.51):
                    for u, col in enumerate([BB, W, M3, B]):
                        shape(f"M0 {-52+6*u} H102 L{125-8*u},0 L102,{52-6*u} H0 Z", col, 0.35, col)
                    with at(57, 0, 0.77, 0.92, 90):
                        scroll(0, 0, 1, G)
            for x, col in [(459, G), (465, BB), (473, M3), (481, W), (491, M2)]:
                shape(f"M{x},0 H711 V122 H{x} l-23,-31 l23,-31 l-23,-30 Z", col, 0.2)
            with at(584, 53, 0.761, 0.546):
                phoenix()
            for j, c in [(0, W), (7, M2), (13, G), (18, B), (27, BB)]:
                x = 682 + j
                shape(f"M{x},4 H1081 V118 H{x} l-19 -28 l19 -28 l-19 -29 Z", c, 0.1)
            with at(865, 61, 1.318, 0.717):
                dragon()
            for x in (744, 790, 943, 1013):
                cloud(x, 21 + 76 * (x % 2), 0.414)
    flaming(1080, 61, 0.842)
    write("eavebeam", 6144, w, h, "07·挑檐檩与行龙")


if __name__ == "__main__":
    frame_pair(0)
    frame_pair(1)
    purlin()
    baystudy.band()
    bracketgold.regalia()
