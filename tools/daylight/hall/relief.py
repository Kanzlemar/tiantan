"""祈谷坛丹陛石。D04、D05、D06 对照，1.75 × 4.24m；图案是自绘浮雕研究稿。"""
from rock import *
from cliff import sea, cloudy, cloudframe
from feather import encounter
from stele import returns, tracery, doubles, vapour, breakers


def border(o):
    returns(o.c)
    tracery(o)
    for i in range(11):
        x = 73 + i * 55
        cloud(o, x, 21, 0.542, (-1) ** i, 0.16, 0.91)
    for y in [0.006, 1695.994]:
        o.pen([(0, y), (700, y)], 3.1, 1.0, 2.74)


def relief(style):
    tag = ["朵云", "升降凤", "升降龙"][style]
    c = Carver(700, 1696, 2)
    o = Mark(c)
    border(o)
    untouched = [p.copy() for p in (c.top, c.tint)]
    # 阴刻雷纹保存在第二层，免得大笔画的包围盒擦掉刀痕。
    interior = np.s_[48 * c.sc : 1574 * c.sc, 49 * c.sc : 652 * c.sc]
    gt = np.minimum(c.top[interior], 0).copy()
    gm = np.minimum(c.tint[interior], 0).copy()
    c.top[interior] = np.maximum(c.top[interior], 0)
    c.tint[interior] = np.maximum(c.tint[interior], 0)
    c.select("云气 · 曲卷与流云")
    if style == 0:
        cloudy(o)
    else:
        vapour(o, style)
        if style == 1:
            encounter(o)
        if style == 2:
            doubles(o.loc(700, 0, 1.0, 0, -1))
    sea(o)
    breakers(o)
    grain = np.clip(1 - c.top[interior] * 0.31, 0, 1)
    c.top[interior] += gt * grain
    c.tint[interior] += gm * grain
    # 以四边的内侧阴线为界逐渐收刀，卷草边自身的凹凸不能被云头切断。
    sy, sx = np.ogrid[: c.top.shape[0], : c.top.shape[1]]
    dx = np.minimum(sx / c.sc - 49, 651 - sx / c.sc)
    dy = np.minimum(sy / c.sc - 43, 1651 - sy / c.sc)
    u = np.clip(np.minimum(dx, dy) / 7.6, 0.0, 1.0).astype("f")
    u = u * u * (3 - 2 * u)
    for q, p in zip((c.top, c.tint), untouched):
        q[:] = p + (q - p) * u
    # 最高点适当削低，控制石雕边坡，减轻小投影黑线。
    c.top[:] = np.where(c.top <= 9.0, c.top, 9.0 + (c.top - 9.0) * 0.744)
    savepaths(c, "0%d·御路%s" % (5 + style, tag))
    q = Mesh("丹陛石 · " + tag)
    q.box((0, SLAB * 0.5, -0.13), (1.75, SLAB, 0.235), ST2, 0.003)
    # 边沿闭合，沿长度侧面有石胎，凹处留下真实投影。
    for j in [0, 1]:
        q.box((0, j * SLAB, -0.079), (1.746, 0.007, 0.163), ST2, 0.002)

    def fn(u, v, h):
        return (u - 0.5) * 1.75, v * SLAB, h * 0.00257

    carving(c, q, 949, 2300, fn, GSTONE, 1.0, 0.628, False, -1)
    for s in [-1, 1]:
        q.box((s * 0.876, SLAB * 0.5, -0.049), (0.014, SLAB, 0.101), ST, 0.005)
    return q


def build():
    z = 0
    for k, (r, h) in enumerate(QIGU):
        disp = relief(k)
        slope = asin(h / SLAB)
        run = cos(slope) * SLAB
        grp = "新作 07 · " + ["云涛江崖", "双凤系珠", "双龙戏珠"][k]
        source[grp] = "D0%d。京报网 2025 年 6 月 24 日，御路石宽 175 厘米、长 424 厘米。照片没有区分南北，背面与局部残损不做臆补。" % (6 - k)
        origin = hypot(0, sqrt((r - BAR) ** 2 - (WIDTH[0] * 0.5 + 0.118) ** 2))
        for a in (-pi / 2, pi / 2):
            emit(disp, grp, arcpos(origin + run, a, z + 0.217) @ Rx(slope))
        z += h
        print(grp, len(disp.v) // 10, flush=True)


if __name__ == "__main__":
    build()
    export("relief")
