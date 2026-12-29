"""隔扇下段。P06 可见闭合时的饰件分布，E125 见门框实物。
王贵祥的说明确认双面如意云与镀金黄铜面页。云头曲线、浅浮雕厚度和钉位为示意。
"""
from kit import *
from functools import lru_cache


def strand(q, pts, y, ch, rad, closed=False):
    v = curve(pts, closed, max(rad * 1.6, 0.0046))
    q.tube([(x, y, z) for x, z in v], rad, ch, 8)


def _head(q, x, y, z, w, h, flip, style, inv=1):
    # 云头用外唇、卷尖和次线表现三层起伏，朱漆阴处压深，金线只留在边缘。
    for s in (-1, 1):

        def p(coords, t, clr, r):
            strand(q, [(x + u * w * s, z + v * h * flip) for u, v in coords], y + t * inv, clr, r)

        a = [
            (0, -0.76),
            (0.194, -0.41),
            (0.44, -0.29),
            (0.826, -0.27),
            (0.998, 0.064),
            (0.867, 0.431),
            (0.56, 0.482),
            (0.447, 0.516),
            (0.359, 0.855),
            (0.18, 1.016),
            (0, 1.07),
        ]
        b = [
            (0.08, -0.48),
            (0.327, -0.195),
            (0.794, -0.137),
            (0.87, 0.136),
            (0.732, 0.342),
            (0.476, 0.34),
            (0.38, 0.085),
            (0.522, -0.028),
            (0.647, 0.098),
        ]
        c = [(0.317, 0.366), (0.234, 0.773), (0.079, 0.752), (0.09, 0.556)]
        for points in (a, b, c):
            p(points, 0, DEEP if not style else OLDGOLD, min(h * 0.17, 0.011))
            p(points, 0.0046, RED if not style else BRASS, min(h * 0.13, 0.0085))
        p(a, 0.0095, OLDGOLD, min(h * 0.071, 0.00287))
        p(b, 0.0093, CIN if not style else OLDGOLD, min(h * 0.071, 0.00226))


@lru_cache(None)
def carved(w):
    q = Mesh("裙板绦环 · 内外两面的如意云头、铜面页与裙边")
    for sign in (-1, 1):
        # 殿外方位 -Y。镶板背面有单独的浅雕和压线。
        front = sign == -1
        if not front:
            q.box((0, 0.083, 0.77), (w - 0.264, 0.033, 0.713), RED, 0.004)
            q.box((0, 0.094, 0.772), (w - 0.328, 0.027, 0.594), CIN, 0.005)
            for z, h in [(0.286, 0.098), (1.295, 0.133)]:
                q.box((0, 0.084, z), (w - 0.238, 0.028, h), RED, 0.007)
        y = -0.134 if front else 0.109
        half = (w - 0.377) * 0.5
        for u in (-1, 1):
            for v in (-1, 1):
                # 角部卷折，与横抹相接
                def edge(coords, depth, col, r):
                    strand(
                        q,
                        [(u * (half - a), 0.772 + v * (0.264 - b)) for a, b in coords],
                        y + sign * depth,
                        col,
                        r,
                    )

                coords = [
                    (0.009, 0.173),
                    (0.026, 0.099),
                    (0.112, 0.113),
                    (0.112, 0.048),
                    (0.037, 0.046),
                    (0.07, 0.091),
                    (0.141, 0.076),
                    (0.151, 0.023),
                    (0.216, 0.041),
                    (0.297, 0.059),
                    (0.377, 0.017),
                    (0.51, 0.009),
                ]
                edge(coords, 0, DEEP, 0.0092)
                edge(coords, 0.0062, RED, 0.0069)
                edge(coords, 0.0116, OLDGOLD, 0.00252)
                _head(q, u * 0.355, y, 0.772 + v * 0.094, 0.088, 0.057, v, False, sign)
            _head(q, 0, y, 0.772 + u * 0.047, 0.227, 0.154, u, False, sign)
            # 木雕如意的根部合于小珠
            strand(
                q,
                [
                    (u * a, 0.772 + b)
                    for a, b in [
                        (0.012, 0),
                        (0.108, 0.026),
                        (0.173, 0),
                        (0.24, -0.015),
                        (0.266, 0.051),
                        (0.237, 0.072),
                        (0.216, 0.04),
                    ]
                ],
                y + sign * 0.004,
                RED,
                0.0072,
            )
            for z, h in ((1.295, 0.043), (0.286, 0.031)):
                place = -0.122 if front else 0.099
                _head(q, u * 0.169, place, z, 0.133, h, 1 if z > 1 else -1, True, sign)
                for dz in (-1, 1):
                    a = (0.0, place, z + dz * h * 0.91)
                    b = (u * 0.395, place, z + dz * h * 0.91)
                    q.rod(a, b, 0.0025, OLDGOLD, 6)
        # 两端面页轮廓以门扇宽度拟合，避免在背面产生悬空饰条。
        for u in (-1, 1):
            for z, d in [(0.204, 1), (0.373, -1), (1.173, 1), (1.426, -1)]:
                x = u * (w / 2 - 0.068)
                yy = -0.128 if front else 0.099
                q.box((x - u * 0.092, yy, z), (0.269, 0.016, 0.057), BRASS, 0.005)
                q.box((x, yy, z - d * 0.018), (0.078, 0.017, 0.107), OLDGOLD, 0.006)
                for dx in (0.0, 0.064, 0.154, 0.205):
                    q.rod(
                        (x - u * dx, yy + sign * 0.006, z),
                        (x - u * dx, yy + sign * 0.018, z),
                        0.0093,
                        GOLD,
                        10,
                        0.0053,
                    )
                q.ball((x - u * 0.224, yy, z), (0.044, 0.013, 0.034), BRASS, 16, 6)
        q.ball((0, y + sign * 0.014, 0.772), (0.021, 0.011, 0.021), OLDGOLD, 16, 8)
    return q
