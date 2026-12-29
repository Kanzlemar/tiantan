"""I008 龙井柱上端。缠枝西番莲按实景可见笔势自行描拟，分瓣、蕊、鳞叶、回卷、折梗、结头。
纹样周期按照片中的柱面曲率估算，后侧作循环。色稿独立于圆柱和沥粉的高度模型。
"""
from paints import *

GOLD = "#dc9d37"
DARK = "#b87427"
SUN = "#f7c764"
RUB = "#a41412"
LIT = "#ffdb78"


def trace(d, w=6):
    for c, wd in [(DARK, w + 1.3), (GOLD, w), (SUN, w * 0.218)]:
        path(d, c, wd)


def bronze(d):
    shape(d, GOLD, 1.56, DARK)
    path(d, SUN, 0.706)


def plume():
    bronze(
        "M0 0C-12-15-10-26 0-36 C7-44 19-36 21-29 C24-20 17-17 13-21 C14-30 4-29 7-19 C9-7 24 3 29 14 C32 21 32 31 29 40 C40 29 46 34 42 43 C39 49 33 48 31 54 Q28 67 11 67 Q5 82-7 77 Q-14 89-33 86 L-51 99 C-65 103-83 97-80 84 C-73 72-62 92-61 80 Q-59 69-43 62 C-58 61-65 48-58 39 Q-53 33-47 40 Q-41 48-34 42 Q-22 37-16 20 Q-14 11 0 0Z"
    )
    for i in range(8):
        x = -45 + 8.7 * i
        y = 73 - 2.58 * i - 0.47 * i * i
        path(f"M{x-6} {y+3} q-1 -16 -9 -24", SUN, 1.301)
        path(f"M{x-3} {y+1} q-2 -17 -10 -21", DARK, 0.854)
    trace("M-91 97 C-54 77-7 79 9 35 C18 7 2 2 2-15", 3.47)


def hook():
    bronze(
        "M0 0 C22-27 37-34 55-28 Q43-45 57-53 Q62-56 68-62 C82-66 101-51 89-38 C80-30 75-41 80-47 C67-51 72-33 56-25 Q75-22 82-9 Q96-6 95 7 Q98 18 107 16 C112 12 106 10 110 5 Q122 1 124 15 Q124 31 105 29 Q95 28 90 23 Q74 38 58 23 Q53 18 52 10 Q46 7 44 14 Q38 24 30 17 Q22 9 31 3 C51-5 64 20 71 11 C79 0 61-13 43-13 C30-13 21-11 0 0Z"
    )
    trace("M-2 3 Q38-35 74-16 Q92-7 91 8 Q92 22 102 24", 3.3)
    for j in range(6):
        path(f"M{34+7.6*j} {-17+abs(j-2)*1.81} q10-3 11 8", SUN, 1.57)


def sprout():
    bronze(
        "M-4 3C-3-15-11-26-24-24 C-33-21-18-11-29-9 Q-40-11-39-24 Q-37-36-24-39 Q-6-40 0-29 Q6-40 24-39 Q37-36 39-24 Q40-11 29-9 C18-11 33-21 24-24 C11-26 3-15 4 3Z"
    )
    for s in [-1, 1]:
        with at(s=s, v=1):
            path("M1 0 Q1-25 14-30 Q28-38 34-27", SUN, 1.54)


def bloom():
    for i in range(12):
        with at(a=i * 30 + 1):
            bronze("M-10-39 Q-25-51-16-70 Q-9-85-1-101 Q0-84 12-75 C24-60 26-45 8-36Z")
            for h in [0, 1]:
                with at(s=1 if h else -1, v=1):
                    path("M0-88Q-2-77-12-66Q-18-54-6-45", SUN, 1.7)
                    path("M0-80Q-1-72-8-64Q-12-55-4-52", DARK, 1.55)
            trace("M0-90Q-3-70 1-57", 2.43)
    for i in range(12):
        with at(a=i * 30 + 15):
            bronze("M-17-27 C-21-43-11-60 3-64 C17-59 20-43 14-30 Q4-16-17-27Z")
            path("M3-58C-13-55-17-28 1-34C15-39 10-55 2-53Q-8-51-6-43 Q-3-37 2-41", DARK, 2.61)
            path("M3-59 Q20-46 4-35 Q-11-29-12-45", LIT, 1.46)
    dot(0, 0, 42, GOLD, DARK, 2.3)
    for a in range(0, 360, 6):
        with at(a=a):
            path("M0 -39 L1 -31", SUN, 1.05 if a % 12 else 2)
    for r, c, w in ((32, DARK, 1.8), (29, LIT, 1.65), (26, DARK, 0.93)):
        dot(0, 0, r, "none", c, w)
    for a in range(0, 360, 45):
        with at(a=a):
            dot(0, -18, 5, GOLD, DARK, 1.5)
            dot(-1, -18, 2.34, SUN)
    dot(0, 0, 10, GOLD, DARK, 1.47)
    dot(0, 0, 6, SUN, DARK, 0.9)


def unit():
    for side in [-1, 1]:
        with at(s=side, v=1):
            trace("M3 -26 C88-122 163-65 149-8 C143 28 91 30 86 3 C81-15 99-25 108-11", 8)
            with at(67, -57, 0.734, 0.744, 22):
                hook()
            with at(121, 24, 0.71, 0.66, -27):
                plume()
            trace("M2-128 C48-214 136-228 177-165 C195-131 187-83 155-91C128-97 136-122 147-120", 8.7)
            with at(17, -155, 1.22, 0.85, -16):
                hook()
            with at(168, -172, 0.892, 0.758, 34):
                plume()
            trace("M3 75 C6 136 85 152 134 184 Q180 219 161 255", 8)
            with at(79, 132, 0.86, 0.794, 135):
                plume()
            with at(110, 162, 0.65, 0.62, -9):
                hook()
            trace("M0-85 Q9-101 25-110 Q62-127 50-91 C46-80 29-81 39-96", 6)
    trace("M0-59 Q-3-119 0-156 Q0-202 0-247", 9)
    for y, s in [(-92, 0.862), (-153, 0.38), (-200, 0.56), (-230, 0.419)]:
        with at(0, y, s):
            sprout()
    for y in (-91, -140, -223):
        with at(0, y):
            bronze("M-16-3 Q0-9 16-3 L9 5 Q0 10-9 5Z")
            path("M-10-1 Q0 4 11-1", SUN, 1.54)
    with at(0, 0, 1.043, 0.991):
        bloom()


def draw():
    w, h = 1600, 1414
    ground(w, h, RUB)
    out.append('<defs><g id="lotus">')
    unit()
    out.append("</g></defs>")
    for j in range(-1, 6):
        for i in range(-1, 5):
            with at(i * 400 + j % 2 * 200, h * j / 4):
                out.append('<use xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="#lotus"/>')
    write("dragonpost", 5200, w, h, "龙井柱 · 缠枝西番莲 · 金线稿")


if __name__ == "__main__":
    draw()
