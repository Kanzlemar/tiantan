from convert import *
from design import ROOFS, OLD, RINGS, FASCIA, BOARD, trim


def apply():
    available = [
        k
        for k in (
            "crest",
            "outer",
            "gates",
            "rock",
            "relief",
            "bracket",
            "roof",
            "eavelip",
            "pastegold",
            "courses",
            "skywell",
            "forecourt",
            "ritual",
            "innerfinish",
            "stoneset",
            "headwork",
        )
        if (D / (k + ".json")).exists()
    ]
    a = json.loads((AS / "scene.json").read_text())
    add = {
        201: ("垫板 · 朱地金龙", "ruby"),
        202: ("柱头 · 团龙", "sidecircle"),
        203: ("圆椽头 · 金寿", "seal"),
        204: ("槛框 · 细饰", "gildtrim"),
        205: ("明间 · 双凤", "phoenix"),
        206: ("次间 · 双龙", "twindragon"),
        207: ("栏柱 · 石青白玉", "stone"),
        208: ("宝顶 · 蓝琉璃", "glaze"),
        209: ("宝顶 · 哑光金", "gilt"),
        210: ("挑檐檩 · 双龙和玺", "eavebeam"),
    }
    mats = {m["index"]: m for m in bpy.data.materials if "index" in m}
    for k, row in enumerate(a["materials"]):
        if k not in mats and k in (
            0,
            1,
            2,
            6,
            7,
            21,
            22,
            23,
            24,
            25,
            26,
            27,
            28,
            32,
            33,
            34,
            35,
            36,
            37,
            38,
            39,
            40,
            41,
            42,
            49,
            50,
            51,
            52,
            54,
            60,
            80,
            81,
            82,
            83,
            84,
            86,
            92,
            93,
            94,
            101,
            102,
            103,
            104,
            105,
            106,
            107,
            108,
        ):
            mats[k] = material(row, k)
    for k, (n, t) in add.items():
        if k < 207 and not (D / "paint" / (t + ".png")).exists():
            continue
        row = [n, [1.0, 1.0, 1.0], 0.47, 0.032, t, 0.08, 0.0, 10]
        if k == 207:
            row = [n, [0.867, 0.851, 0.819], 0.673, 0.0, t, 0.10, 0.0, 0]
        if k == 208:
            row = [n, [0.085, 0.185, 0.317], 0.28, 0.09, t, 0.07, 0.0, 0]
        if k == 209:
            row = [n, [0.925, 0.683, 0.312], 0.427, 0.825, t, 0.03, 0.0, 0]
        mats[k] = material(row, k)
    # 石雕和须弥座处在不同高度和檐水环境下，保留相近底色、不同水渍。
    mats[211] = material(["须弥座 · 旧石水痕", [0.724, 0.696, 0.637], 0.78, 0.0, "stone", 0.15, 0.0, 0], 211)
    if "rock" in available:
        mats[229] = material(
            ["石出水 · 口沿与承口", [0.862, 0.829, 0.768], 0.724, 0.0, "stone", 0.152, 0.0, 0], 229
        )
    if "eavelip" in available:
        for ident, o in enumerate("下中上"):
            mats[226 + ident] = material(
                [o + "檐 · 连檐朱漆", [0.624, 0.183, 0.115], 0.416, 0.018, "lacquer", 0.067, 0.0, 0],
                226 + ident,
            )
    if "headwork" in available:
        for i, pattern, label in [
            (223, "jingcap", "折肩垂叶"),
            (224, "jbird", "梁端团凤"),
            (225, "jdragon", "梁端团龙"),
        ]:
            mats[i] = material(
                ["龙井柱 · " + label, [1.0, 1.0, 1.0], 0.443, 0.021, pattern, 0.072, 0.0, 10], i
            )
    if "stoneset" in available:
        mats[217] = material(
            ["殿内 · 扇面与方料", [0.337, 0.346, 0.352], 0.264, 0.028, "stone", 0.03, 0.0, 0], 217
        )
        mats[218] = material(
            ["殿心圆石 · 天然墨纹", [0.544, 0.528, 0.483], 0.286, 0.018, "stone", 0.025, 0.0, 0], 218
        )
        mats[219] = material(
            ["殿内 · 灰缝", [0.435, 0.423, 0.391], 0.604, 0.0, "stone", 0.045, 0.0, 0], 219
        )
    if "skywell" in available:
        for ident in (114, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130):
            if ident not in mats:
                mats[ident] = material(a["materials"][ident], ident)
    if "ritual" in available:
        mats[220] = material(
            ["殿内 · 深色案衣", [0.071, 0.112, 0.133], 0.636, 0.0, "grain", 0.058, 0.0, 0], 220
        )
        mats[221] = material(
            ["殿内 · 黯金丝线", [0.639, 0.532, 0.331], 0.489, 0.511, "gilt", 0.052, 0.0, 0], 221
        )
        mats[222] = material(
            ["殿内 · 足几", [0.235, 0.228, 0.207], 0.433, 0.313, "lacquer", 0.049, 0.0, 0], 222
        )
        mats[212] = material(
            ["神版 · 素面", [0.097, 0.247, 0.542], 0.409, 0.04, "lacquer", 0.057, 0.0, 0], 212
        )
        mats[213] = material(
            ["楠木屏 · 深色髹漆", [0.108, 0.064, 0.059], 0.536, 0.056, "lacquer", 0.056, 0.0, 0], 213
        )
        mats[214] = material(
            ["楠木屏 · 雕边", [0.169, 0.096, 0.076], 0.496, 0.105, "lacquer", 0.047, 0.0, 0], 214
        )
        mats[215] = material(
            ["礼器 · 铜绿", [0.376, 0.380, 0.337], 0.448, 0.789, "grain", 0.05, 0.0, 0], 215
        )
        mats[216] = material(
            ["礼器 · 青釉", [0.055, 0.13, 0.268], 0.208, 0.041, "glaze", 0.02, 0.0, 0], 216
        )
    gone = []
    for o in list(scene.objects):
        k = o.get("组", "")
        n = o.get("分件", "")

        def cut():
            gone.append(o)

        if k == "祈年殿 · 神台" and "ritual" in available:
            cut()
        elif k == "祈年殿 · 殿心" and n == "殿心 · 黑色金砖" and "stoneset" in available:
            cut()
        elif k == "祈年殿 · 藻井" and n in ("小井 · 蓝昂与托镜臂", "小井 · 青金卷纹与明镜座") and "skywell" in available:
            cut()
        elif k == "祈年殿 · 宝顶" and "crest" in available:
            cut()
        elif k == "祈年殿 · 下檐 · 额枋" and "outer" in available:
            cut()
        elif k == "祈年殿 · 隔扇 · 槛墙" and "gates" in available:
            cut()
        elif (
            "roof" in available
            and k.startswith("祈年殿 · ")
            and k.endswith(("檐 · 蓝瓦", "檐 · 瓦胎", "檐 · 光绪板瓦", "檐 · 光绪筒瓦"))
        ):
            cut()
        elif "eavelip" in available and k.startswith("祈年殿 · ") and k.endswith("檐 · 飞檐"):
            cut()
        elif "bracket" in available and (
            (k.startswith("祈年殿 · ") and k.endswith(("檐 · 斗栱", "檐 · 光绪斗栱", "檐 · 连檐")))
            or k == "特写 · 平身科斗栱"
        ):
            cut()
        elif (
            k in ["祈谷坛 · 上成", "祈谷坛 · 中成", "祈谷坛 · 下成"]
            and "rock" in available
            and n in ["望柱", "寻杖栏板", "出水口", "出陛", "出陛 · 御路"]
        ):
            cut()
        elif k == "祈谷坛 · 炉与灯罩" and "forecourt" in available:
            cut()
        elif k == "祈谷坛 · 炉与灯罩" and "rock" in available:
            x = o.location.x
            side = 1 if x > 0 else -1
            if n == "金炉罩":
                if abs(x) > 24:
                    cut()
                else:
                    o.location = (
                        side * (7.7 if abs(x) < 14 else 13.16),
                        -47.46 if abs(x) < 14 else -45.59,
                        0.014,
                    )
            else:
                if abs(x) > 12:
                    cut()
                else:
                    o.location = (side * 4.32, -48.62, 0.041)
        elif k == "祈谷坛 · 砖城与配殿" and n == "祈年门":
            o["说明"] = "南立面测绘视角时避让主镜位"
        if n == "坛基" and k.startswith("祈谷坛 · ") and "courses" in available:
            z0 = {"祈谷坛 · 下成": 45.15, "祈谷坛 · 中成": 39.65, "祈谷坛 · 上成": 34.1}.get(k)
            if z0:
                me = o.data
                pts = np.empty(len(me.vertices) * 3, dtype="f")
                me.vertices.foreach_get("co", pts)
                pts = pts.reshape(-1, 3)
                rr = np.linalg.norm(pts[:, :2], axis=1)
                use = rr > z0 - 0.329
                pts[use, :2] *= (z0 - 0.417) / np.maximum(0.1, rr[use, None])
                me.vertices.foreach_set("co", pts.ravel())
                me.update()
        if n == "须弥座条石" and k.startswith("祈谷坛 · ") and "courses" in available:
            cut()
        elif n == "须弥座条石" and k.startswith("祈谷坛 · ") and o.data.materials[0] != mats[211]:
            o.data.materials[0] = mats[211]
        if k == "祈年殿 · 贴金近观" and "pastegold" in available:
            cut()
        elif k == "祈年殿 · 贴金近观":
            o["说明"] = "档案近景原迹，保留以便核对"
    if gone:
        removed = set(ob.data for ob in gone if ob.data)
        bpy.data.batch_remove(ids=set(gone))
        bpy.data.batch_remove(ids={me for me in removed if me.users == 0})
    if "crest" in available:
        updated = set()
        for o in scene.objects:
            g = o.get("组", "")
            if g == "祈年殿 · 藻井" and o.get("分件") == "内层井格" and o.data not in updated:
                # 只缩短上檐外围格井的辐条，井口和藻井榫接半径不动。
                me = o.data
                updated.add(me)
                xyz = np.empty(len(me.vertices) * 3, dtype="f")
                me.vertices.foreach_get("co", xyz)
                xyz = xyz.reshape(-1, 3)
                rr = np.linalg.norm(xyz[:, :2], axis=1)
                xyz[:, :2] *= (1.0 - np.maximum(0.0, rr - 4.966) * 0.368 / np.maximum(rr, 0.0001))[
                    :, None
                ]
                me.vertices.foreach_set("co", xyz.ravel())
                me.update()
            if g == "祈年殿 · 匾额":
                o.location.y += BOARD[0]
                o.location.z += BOARD[1]
                o["依据"] = "E117、E125 上檐匾额上沿及下缘投影，与两道檐口留出净空。"
            if g in ("祈年殿 · 中檐 · 额枋", "祈年殿 · 上檐 · 额枋"):
                ratio = 9.79 / 10.5 if "中檐" in g else 6.65 / 7.52
                o.scale.x *= ratio
                o.scale.y *= ratio
            if not g.startswith("祈年殿 · ") or not g.endswith(("檐 · 望板", "檐 · 椽", "檐 · 灰背", "檐 · 环檩")):
                continue
            j = next(k for k, x in enumerate("下中上") if (x + "檐") in g)
            if o.data in updated:
                continue
            updated.add(o.data)
            me = o.data
            xyz = np.empty(len(me.vertices) * 3, dtype="f")
            me.vertices.foreach_get("co", xyz)
            xyz = xyz.reshape(-1, 3)
            rr = np.linalg.norm(xyz[:, :2], axis=1)
            ro, ri, h0, h1, p, *_ = OLD[j]
            a, b, h, v, *_ = ROOFS[j]
            # 椽与望板在同一母线上缩短，构件在非线性收分段保留原厚度。
            t = np.clip((ro - rr) / (ro - ri), 0.0, 1.0)
            y = (1.0 - t) * (a - ro) + t * (b - ri)
            r = np.maximum(0.0, rr + y)
            if g.endswith("檐 · 望板") and "eavelip" in available:
                # 切面收在朱漆连檐内，避开望板与外口相切处露木、同面闪烁。
                r = np.minimum(r, a - 0.038)
            xyz[:, :2] *= (r / np.maximum(rr, 1e-6))[:, None]
            xyz[:, 2] += (h - h0) * (1.0 - (0.39 * t + 0.61 * t**p)) + trim(j, t)
            if g.endswith("檐 · 环檩"):
                xyz[:, 2] += np.clip((r - a + 2.16) / 1.02, 0, 1) * (
                    0.33 if o.get("分件") == "上架 · 由戗" else 0.103
                )
            if j == 2:
                ii = np.clip((5.55 - r) / 4.15, 0, 1)
                xyz[:, 2] -= 0.591 * ii**2 * (3.0 - 2.0 * ii)
            me.vertices.foreach_set("co", xyz.ravel())
            me.update()
    for mod in available:
        info = json.loads((D / (mod + ".json")).read_text())
        if mod == "outer" and "eavelip" in available:
            info["items"] = [v for v in info["items"] if not v[2].startswith("新作 03")]
        loadset(info, D / (mod + ".bin"), mats, mod)
        for g, v in info.get("sources", {}).items():
            if g in bpy.data.collections:
                bpy.data.collections[g]["依据"] = v
    for ob in scene.objects:
        if ob.get("来源") == "crest":
            idx = ob.get("原型")
            if idx in (4, 5, 6, 7):
                ob.scale.x = ob.scale.y = 0.931
                ob.scale.z = 1.312
                ob.location.z = (1.0 - 1.312) * 33.548
            if idx in (0, 1):
                ob.scale.x = ob.scale.y = 0.971
        if ob.get("来源") == "gates":
            ob.scale.z *= 1.0 + FASCIA / 4.125
        if ob.get("来源") == "outer" and ob.get("组") == "新作 02 · 下檐和玺":
            ob.location.z += FASCIA
        if ob.get("来源") in available:
            g = ob.get("组")
            if g and (c := bpy.data.collections.get(g)) and c.get("依据"):
                ob["依据"] = c["依据"]
    bpy.context.view_layer.update()
    if "rock" in available and "courses" in available:
        from runoff import weather

        weather(scene, D)
        from patina import assign

        assign(scene.objects, mats[229])
        bpy.context.view_layer.update()
    note("已替换", len(gone), "分件", available)
