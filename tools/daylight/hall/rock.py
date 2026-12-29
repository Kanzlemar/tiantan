"""三层栏板、三式勾嘴和出陛。制图用米。各角度取 M03 与 P19 可辨中心线估值。"""
from stonepillars import *
from outlet_mesh import solids as outlets

QIGU = [(45.15, 1.69), (39.65, 1.69), (34.10, 1.82)]
OFFSETS = [0, 27.4, 90, 168.3, 180, 191.7, 270, 332.6]
WIDTH = [4.79, 3.53, 4.58, 3.91, 4.79, 3.91, 4.58, 3.53]
STAIRS = [(radians(t) - pi / 2, w) for t, w in zip(OFFSETS, WIDTH)]
BAR = 0.19
SLAB = 4.24


def rung(h, w, run):
    q = Mesh("九级 · 踏跺条石")
    # 上一成踏面延伸至踏跺背后，挡住侧视时的空白。
    q.box((0, -run * 0.49, -0.151), (w + 0.122, run * 1.14, 0.17), ST2, 0.005)
    q.box((0, 0.236, h - 0.105), (w + 0.054, 0.573, 0.225), ST2, 0.005)
    for j in range(9):
        z = h * (j + 1) / 9 + (0.010 if j == 8 else 0.0014)
        th = h / 9
        d = run / 9
        t = -run + d * (j + 0.5)
        q.box(
            (0, t + 0.04, z * 0.5 - 0.014),
            (w, d + 0.099, z - 0.038),
            ST2,
            0.007,
            light=0.921 + 0.06 * rng.random(),
        )
        q.box(
            (0, t, z - 0.046),
            (w + 0.026, d + 0.009, 0.092),
            ST,
            0.009,
            light=0.923 + 0.074 * rng.random(),
        )
    for s in (-1, 1):
        u = s * (w / 2 + 0.118)
        q.beam((u, -run, 0.081), (u, 0, h + 0.081), 0.398, 0.184, ST, 0.013)
        q.beam((u, -run, 0.141), (u, 0, h + 0.141), 0.351, 0.075, ST, 0.009)
    return q


def stonework():
    ps, b, t = parts()
    ws = outlets()
    z = 0
    counts = []
    for k, (r, h) in enumerate(QIGU):
        g = "新作 05 · 祈谷坛" + ["下成 · 朵云", "中成 · 翔凤", "上成 · 盘龙"][k]
        source[
            g
        ] = "M03、P19 判读方向；E117、E125、S01 对照南面相邻出陛间八档及靠柱半净瓶。M04、S02–S08、F121–F127 对照望柱、寻杖及出水。其余间距推定。"
        st = "新作 06 · " + ["下成", "中成", "上成"][k] + "九级出陛"
        source[st] = "M03 / D04–06 / E117。按图估算出陛夹角及踏步宽度。每层八处、每处九级。"
        rr = r - BAR
        run = sqrt(SLAB**2 - h**2)
        num = [0, 0, 0]
        angles = []

        def put(cf, group):
            num[0] += 1
            lum = 0.934 + 0.092 * rng.random()
            for m in [ps[k], b, t]:
                emit(m, group, cf, b=lum)

        stairs = {}
        for i, (a, w) in enumerate(STAIRS):
            a0 = asin((w * 0.5 + 0.118) / rr)
            origin = sqrt(rr**2 - (w * 0.5 + 0.118) ** 2)
            cf = arcpos(origin, a, z)
            if w not in stairs:
                stairs[w] = rung(h, w, run)
            emit(stairs[w], st, cf)
            for sign in [-1, 1]:
                u = sign * (w * 0.5 + 0.118)
                for j in range(3):
                    # 楼梯上下尽端与水平栏共用柱位，上端不叠第二根。
                    if j < 2:
                        put(cf @ T(u, -run * (1 - j / 2), h * j / 2 + 0.126) @ Rz(sign * pi * 0.5), st)
                    if j < 2:
                        ratio = (j + 0.5) / 2
                        emit(
                            rail(round(run / 2, 5), round((h - 0.105) / run, 5)),
                            st,
                            cf @ T(u, -run * (1 - ratio), h * ratio + 0.114 * (1 - ratio)) @ Rz(pi / 2),
                        )
            a1, wn = STAIRS[(i + 1) % 8]
            if a1 < a:
                a1 += tau
            beg = a + a0
            end = a1 - asin((wn * 0.5 + 0.118) / rr)
            # E117 东南两陛之间三层分别能数出八档。其余档位以投影间距估算。
            n = 8 if i in (0, 7) else max(1, round(rr * (end - beg) / [2.121, 1.796, 1.472][k]))
            arc = (end - beg) / n
            length = round(2 * rr * sin(arc / 2), 5)
            assert length > 0.92, (r, i, length)
            for j in range(n + 1):
                angle = beg + arc * j
                put(arcpos(rr, angle, z + h), g)
                if j not in (0, n):
                    emit(ws[k], g, arcpos(r - 0.034, angle, z + h))
                    num[1] += 1
                    angles.append([angle, pol(r, angle, z + h).round(5).tolist()])
                if j < n:
                    emit(rail(length), g, arcpos(rr * cos(arc / 2), angle + arc / 2, z + h))
                    num[2] += 1
        print(g, *num, angles[:2], flush=True)
        counts.append(
            dict(
                tier=k,
                radius=r,
                height=h,
                elev=z,
                stair_run=run,
                stairs_count=8,
                steps=9,
                angles_deg=OFFSETS,
                widths_m=WIDTH,
                spacing_source="E117、E125 南部对照估算，非测绘数量",
                post=num[0],
                scuppers=num[1],
                panels=num[2],
                spouts=angles,
            )
        )
        z += h
    (D / "tiers.json").write_text(json.dumps(counts, ensure_ascii=False))


if __name__ == "__main__":
    stonework()
    export("rock")
