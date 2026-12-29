"""以 CC0 采样补入微表面响应。石色、宫廷彩画和木胎轮廓仍由本项目给定。
所有尺寸以 m 为单位。表面间不共享错用色彩空间的数据图。
"""
import bpy, os, json, math
from pathlib import Path
from functools import lru_cache

BASE = Path(os.environ["TT_STAGE"]) / "maps"


@lru_cache(None)
def picture(asset, channel):
    path = BASE / asset / (channel + ".jpg")
    ref = json.loads((BASE / asset / "source.json").read_text())
    n = bpy.data.images.load(str(path), check_existing=True)
    n.name = asset + "_" + channel + ".jpg"
    n.colorspace_settings.name = "sRGB" if channel == "Color" else "Non-Color"
    n["来源"] = ref["origin"]
    n["许可"] = ref["license"]
    n["作者"] = ref["author"]
    n["校验"] = ref["files"][path.name]["sha256"]
    return n


def polish(
    m, uv, sd, bump, node, link, base, roughness, remap, mult, metal, stone, glaze, lacquer, paint
):
    if not BASE.exists():
        return base
    which = m["index"]
    key = m["pattern"]
    if not (
        stone
        or glaze
        or metal
        or (lacquer and which in (21, 22, 23, 213, 214, 226, 227, 228))
        or key == "wood"
    ):
        return base
    # 凸凹数据、底色和光滑度都用三向投射。分离到独立分支，隐藏接缝。
    cells = {}
    row = [0]

    def read(asset, channel, size):
        row[0] += 1
        y = -1610 - row[0] * 306
        if (asset, size) not in cells:
            loc = node("VectorMath", -1961, y)
            loc.operation = "MULTIPLY"
            loc.inputs[1].default_value = size if isinstance(size, tuple) else (1.0 / size,) * 3
            link(uv.outputs["Object"], loc.inputs[0])
            rnd = node("ObjectInfo", -2260, y - 180)
            offset = node("VectorMath", -1751, y - 130)
            offset.operation = "SCALE"
            offset.inputs[0].default_value = (0.862, 0.374, 0.735)
            link(rnd.outputs["Random"], offset.inputs["Scale"])
            v = node("VectorMath", -1517, y)
            v.operation = "ADD"
            link(loc.outputs[0], v.inputs[0])
            link(offset.outputs[0], v.inputs[1])
            cells[asset, size] = v.outputs[0]
        im = node("TexImage", -1231, y)
        im.image = picture(asset, channel)
        im.projection = "BOX"
        im.projection_blend = 0.268
        im.interpolation = "Linear"
        im.label = asset + " · " + channel
        link(cells[asset, size], im.inputs["Vector"])
        return im.outputs[0]

    def value(a):
        k = node("RGBToBW", -936, -1610 - row[0] * 306)
        link(a, k.inputs[0])
        return k.outputs[0]

    def relief(h, dist, strength):
        n = node("Bump", -266, -1636 - row[0] * 306)
        n.inputs["Distance"].default_value = dist
        n.inputs["Strength"].default_value = strength
        link(h, n.inputs["Height"])
        cur = bump.inputs["Normal"]
        if cur.is_linked:
            old = cur.links[0].from_socket
            link(old, n.inputs["Normal"])
        link(n.outputs["Normal"], cur)

    def zone(a, b, c, d, e):
        return remap(a, b, c, d, e, -640, -1610 - row[0] * 306)

    def variation(sample, t):
        mix = node("MixRGB", 16, -1678 - row[0] * 306)
        mix.inputs[0].default_value = t
        link(roughness, mix.inputs[1])
        link(sample, mix.inputs[2])
        link(mix.outputs[0], sd.inputs["Roughness"])

    def tint(f, amount):
        return mult(base, f, 222, -1610 - row[0] * 306, amount)

    if which in (217, 218):
        # 磨光的旧铺地。石块有极轻的起伏，反光在迎人的中间区域较连贯，近墙和缝隙较散。
        marble = value(read("Marble025", "Color", 0.78 if which == 217 else 0.489))
        base = tint(
            zone(marble, 0.492, 0.692, 0.571 if which == 217 else 0.33, 1.109),
            0.67 if which == 217 else 0.897,
        )
        gloss = value(read("SurfaceImperfections020", "Roughness", 0.716))
        rough = zone(gloss, 0.26, 0.658, 0.131, 0.37)
        p = node("NewGeometry", -1865, -3111)
        center = node("VectorMath", -1679, -3111)
        center.operation = "ADD"
        center.inputs[1].default_value = (0, 2.14, -5.748)
        link(p.outputs["Position"], center.inputs[0])
        scaled = node("VectorMath", -1454, -3111)
        scaled.operation = "MULTIPLY"
        scaled.inputs[1].default_value = (0.175, 0.089, 0)
        link(center.outputs[0], scaled.inputs[0])
        sz = node("VectorMath", -1207, -3111)
        sz.operation = "LENGTH"
        link(scaled.outputs[0], sz.inputs[0])
        track = remap(sz.outputs["Value"], 0.241, 1.371, -0.026, 0.14, -988, -3123)
        uneven = node("TexNoise", -1265, -3404)
        uneven.inputs["Scale"].default_value = 5.93
        uneven.inputs["Detail"].default_value = 4.7
        link(uv.outputs["Object"], uneven.inputs["Vector"])
        g = remap(uneven.outputs[0], 0.283, 0.671, -0.039, 0.081, -1055, -3386)
        total = node("Math", -518, -3392)
        total.operation = "ADD"
        link(track, total.inputs[0])
        link(g, total.inputs[1])
        mottle = node("Math", -246, -3020)
        mottle.operation = "ADD"
        link(total.outputs[0], mottle.inputs[0])
        link(rough, mottle.inputs[1])
        link(mottle.outputs[0], sd.inputs["Roughness"])
        sd.inputs["IOR"].default_value = 1.537
        bump.inputs["Strength"].default_value = 0.124
        bump.inputs["Distance"].default_value = 0.00064
        relief(uneven.outputs[0], 0.000991, 0.445)
        base = tint(zone(uneven.outputs[0], 0.29, 0.69, 0.729, 1.19), 0.412)
        m["资料"] = "I006、I014、I017、I024。铺面凹度与磨光范围据反射目估。中央龙凤石选自然脉纹，未追刻图案。"
        return base
    if stone:
        # 淡色脉线只占底色少量变化，不让石头出现现代石板的高抛光效果。
        a = "Marble025"
        size = 0.779
        c = value(read(a, "Color", size))
        base = tint(zone(c, 0.56, 0.735, 0.772, 1.072), 0.68)
        r = value(read(a, "Roughness", size))
        variation(zone(r, 0.283, 0.431, 0.524, 0.81), 0.48)
        h = value(read(a, "Displacement", size))
        relief(h, 0.00273, 0.419)
        base = tint(zone(h, 0.29, 0.748, 0.716, 1.036), 0.373)
        sd.inputs["IOR"].default_value = 1.49
        if which == 229:
            # 鼻唇、石根和出水之间的沉积做在曲面上。场景坐标给每一件不同的脉理。
            geo = node("NewGeometry", -1773, -3324)
            uvh = node("VectorMath", -1535, -3331)
            uvh.operation = "MULTIPLY"
            uvh.inputs[1].default_value = (67.0, 67.0, 45.0)
            link(geo.outputs["Position"], uvh.inputs[0])
            speck = node("TexNoise", -1282, -3311)
            speck.inputs["Scale"].default_value = 1.12
            speck.inputs["Detail"].default_value = 4.85
            speck.inputs["Roughness"].default_value = 0.721
            link(uvh.outputs[0], speck.inputs[0])
            flow = node("Attribute", -1271, -3692)
            flow.attribute_name = "OutletPath"
            local = remap(speck.outputs["Fac"], 0.356, 0.624, 0.277, 0.956, -957, -3422)
            color = node("MixRGB", -659, -3652)
            color.inputs[1].default_value = (1.0, 1.0, 1.0, 1.0)
            color.inputs[2].default_value = (0.206, 0.142, 0.087, 1.0)
            link(local, color.inputs[0])
            mask = node("MixRGB", -437, -3686)
            mask.inputs[1].default_value = (1.0, 1.0, 1.0, 1.0)
            link(flow.outputs["Fac"], mask.inputs[0])
            link(color.outputs[0], mask.inputs[2])
            base = mult(base, mask.outputs[0], 502, -3766, 0.973)
            relief(speck.outputs["Fac"], 0.000926, 0.314)
            m["水迹依据"] = "F123、F124、F127。参照孔道和根部按造型估算。石根、唇沟留有不均匀的深色沉积。"
        if which in (0, 1, 207, 211, 229):
            # 沿世界竖向的水线。在大块条石底座更明显，浮雕只保留轻微暖灰变化。
            geo = node("NewGeometry", -1821, -3321)
            rain = node("VectorMath", -1624, -3342)
            rain.operation = "MULTIPLY"
            rain.inputs[1].default_value = (19.0, 19.0, 2.16) if which == 211 else (26.0, 26.0, 8.8)
            link(geo.outputs["Position"], rain.inputs[0])
            cloud = node("TexNoise", -1374, -3267)
            link(rain.outputs[0], cloud.inputs["Vector"])
            cloud.inputs["Scale"].default_value = 0.536
            cloud.inputs["Detail"].default_value = 5.84
            cloud.inputs["Roughness"].default_value = 0.622
            tr = remap(cloud.outputs["Fac"], 0.241, 0.542, 0.17, 1.036, -1060, -3373)
            base = mult(base, tr, 43, -3351, 0.275 if which == 211 else 0.188)
            if which == 211:
                w = node("TexNoise", -1270, -3555)
                w.inputs["Scale"].default_value = 2.41
                w.inputs["Detail"].default_value = 5.72
                link(geo.outputs["Position"], w.inputs["Vector"])
                wash = remap(w.outputs["Fac"], 0.216, 0.604, 0.287, 1.226, -774, -3686)
                base = mult(base, wash, 336, -3679, 0.399)
                drip = node("Attribute", -1393, -4081)
                drip.attribute_name = "DrainExposure"
                drip.label = "上口渗水与竖向水痕 · 随出水位置"
                # 出水口下面的细水线由窄尺度垂直纹控制；连续性和深浅限于 DrainExposure 区域。
                vec = node("VectorMath", -1659, -4384)
                vec.operation = "MULTIPLY"
                vec.inputs[1].default_value = (47.1, 47.1, 2.92)
                link(geo.outputs["Position"], vec.inputs[0])
                film = node("TexNoise", -1400, -4482)
                film.inputs["Scale"].default_value = 0.924
                film.inputs["Detail"].default_value = 4.355
                film.inputs["Distortion"].default_value = 0.255
                film.inputs["Roughness"].default_value = 0.653
                link(vec.outputs[0], film.inputs[0])
                contour = node("MixRGB", -1127, -4332)
                contour.inputs[0].default_value = 0.522
                link(cloud.outputs[0], contour.inputs[1])
                link(film.outputs["Fac"], contour.inputs[2])
                depth = remap(contour.outputs[0], 0.381, 0.619, 0.97, 0.116, -877, -4263)
                line = node("MixRGB", -613, -4217)
                line.inputs[1].default_value = (0.876, 0.875, 0.873, 1.0)
                line.inputs[2].default_value = (0.183, 0.152, 0.117, 1.0)
                link(depth, line.inputs[0])
                coverage = node("MixRGB", -392, -4313)
                coverage.inputs[1].default_value = (1.0, 1.0, 1.0, 1.0)
                link(drip.outputs["Fac"], coverage.inputs[0])
                link(line.outputs[0], coverage.inputs[2])
                base = mult(base, coverage.outputs[0], 653, -4261, 0.91)
                relief(cloud.outputs["Fac"], 0.00244, 0.37)
        bump.inputs["Strength"].default_value = 0.277
        m["资料"] = "ambientCG Marble025，按实物石色调低透光与对比。"
    elif glaze:
        a = "SurfaceImperfections020"
        size = 0.554
        r = value(read(a, "Roughness", size))
        variation(zone(r, 0.31, 0.48, 0.128, 0.394), 0.486)
        fade = value(read(a, "Opacity", size))
        base = tint(zone(fade, 0.052, 0.632, 1.027, 0.757), 0.416)
        relief(value(read(a, "Displacement", size)), 0.00045, 0.286)
        sd.inputs["Coat Weight"].default_value = 0.673 if which not in [47, 48] else 0.052
        sd.inputs["Coat Roughness"].default_value = 0.19
        sd.inputs["Coat IOR"].default_value = 1.534
        sd.inputs["Metallic"].default_value = 0.007
        m["资料"] = "ambientCG SurfaceImperfections020，罩釉上的轻微起伏与粗糙度。"
    elif metal:
        a = "Metal042A"
        size = 0.241 if which in (32, 209) else 0.135
        f = value(read(a, "Color", size))
        base = tint(zone(f, 0.588, 0.754, 0.88, 1.077), 0.502)
        relief(value(read(a, "Displacement", size)), 0.000616, 0.305 if which == 32 else 0.411)
        worn = "Metal048C"
        r = value(read(worn, "Roughness", size * 2.84))
        variation(zone(r, 0.167, 0.474, 0.228, 0.546), 0.522)
        streak = value(read(worn, "Color", size * 2.84))
        base = tint(zone(streak, 0.39, 0.786, 0.762, 1.048), 0.464)
        sd.inputs["Metallic"].default_value = 0.926 if which in (32, 209) else 0.772
        m["资料"] = "ambientCG Metal042A 与 Metal048C。手调锤纹深度，碎斑只调旧金粗糙度与轻微色差。"
    else:
        a = "fine_grained_wood"
        # 漆膜高光保留，木纹藏在罩漆下。彩画图层不接受木纹覆盖。
        size = (0.713, 0.713, 0.598)
        c = value(read(a, "Color", size))
        base = tint(zone(c, 0.018, 0.058, 0.836, 1.064), 0.34 if lacquer else 0.884)
        relief(c, 0.00082 if lacquer else 0.00238, 0.16 if lacquer else 0.4)
        variation(zone(value(read(a, "Roughness", size)), 0.851, 0.928, 0.345, 0.634), 0.317)
        m["资料"] = "Poly Haven · Rob Tuytel / fine_grained_wood。下调漆面木纹对比。"
        if which in (226, 227, 228):
            # 滴水尖的正下方有极微弱的雨走向。木口内收，面漆的边沿仍有自然的明暗变化。
            g = node("NewGeometry", -1871, -3351)
            xyz = node("SeparateXYZ", -1654, -3351)
            link(g.outputs["Position"], xyz.inputs[0])
            theta = node("Math", -1475, -3391)
            theta.operation = "ARCTAN2"
            link(xyz.outputs["Y"], theta.inputs[0])
            link(xyz.outputs["X"], theta.inputs[1])
            u = node("Math", -1293, -3351)
            u.operation = "MULTIPLY"
            link(theta.outputs[0], u.inputs[0])
            u.inputs[1].default_value = (288, 252, 180)[which - 226]
            wave = node("Math", -1082, -3337)
            wave.operation = "COSINE"
            link(u.outputs[0], wave.inputs[0])
            blot = remap(wave.outputs[0], -1.0, -0.685, 0.898, 1.0, -923, -3271)
            z = node("VectorMath", -1476, -3565)
            z.operation = "MULTIPLY"
            z.inputs[1].default_value = (92, 92, 11)
            link(g.outputs["Position"], z.inputs[0])
            streak = node("TexNoise", -1269, -3557)
            link(z.outputs[0], streak.inputs["Vector"])
            streak.inputs["Scale"].default_value = 0.674
            streak.inputs["Detail"].default_value = 4.11
            mixed = remap(streak.outputs[0], 0.293, 0.66, 0.116, 0.774, -1044, -3557)
            combine = node("MixRGB", -646, -3378)
            combine.inputs[1].default_value = (1.0, 1.0, 1.0, 1.0)
            link(mixed, combine.inputs[0])
            link(blot, combine.inputs[2])
            base = mult(base, combine.outputs[0], 405, -3411, 1.0)
            m["资料"] = "F120、E171。连檐与滴水端部对位。局部雨痕深浅依实拍估计，非逐处摹录。"
    return base
