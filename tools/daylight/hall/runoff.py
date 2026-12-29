"""依据 E117 / E125 / F125，按出水构件位置组织石材色差。权重是造型量，不是水文或病害实测。
只为发生变化的条石复制几何，保持其余构件可链接编辑。
"""
import math, json
from pathlib import Path
import numpy as np


def near_arc(radians, centers, radius):
    # 放样角从 -π/2 起顺次排到 3π/2。统一到同一周期后再计算最近水口距离。
    phase = np.mod(radians, math.tau)
    rows = np.sort(np.mod(centers, math.tau))
    ext = np.r_[rows[-1:] - math.tau, rows, rows[:1] + math.tau]
    pos = np.searchsorted(ext, phase)
    return np.minimum(abs(phase - ext[pos - 1]), abs(phase - ext[pos])) * radius


def weather(scene, D):
    refs = json.loads((D / "tiers.json").read_text())
    read = json.loads((D / "rock.json").read_text())
    for i, t in enumerate(refs):
        tier = "下中上"[i] + "成"
        mid = [
            math.atan2(a[3][7], a[3][3])
            for a in read["items"]
            if ("祈谷坛" + tier) in a[2] and "栏板" in a[1]
        ]
        centres = np.array([p[0] for p in t["spouts"]])
        assert len(centres) > 0 and len(mid) > 0
        ee = np.array(mid)
        post = centres
        turns = [
            o
            for o in scene.objects
            if o.get("来源") == "courses" and tier in o.get("组", "") and o.get("分件") in ("束腰与枭混", "上口承石")
        ]
        for o in turns:
            m = o.data.copy()
            o.data = m
            xyz = np.empty(len(m.vertices) * 3, dtype="f")
            m.vertices.foreach_get("co", xyz)
            xyz = xyz.reshape(-1, 3)
            v = xyz @ np.array(o.matrix_world.to_3x3(), dtype="f").T
            v += np.asarray(o.matrix_world.translation, dtype="f")
            a = np.arctan2(v[:, 1], v[:, 0])
            z = (v[:, 2] - t["elev"]) / t["height"]
            stain = near_arc(a, post, t["radius"])
            damp = near_arc(a, ee, t["radius"])
            # 石根两肩分流，孔下最窄，往下逐渐散开。各层几何取自相应栏板与勾嘴。
            sh = 0.79 * np.exp(-(((stain - 0.136) / (0.033 + 0.168 * (1.0 - z))) ** 2))
            belly = np.exp(-((stain / (0.178 + 0.145 * (1.0 - z))) ** 2)) * 0.795
            thin = 0.927 * np.exp(-((damp / (0.071 + 0.123 * (1.0 - z))) ** 2))
            strength = np.maximum(sh + 0.41 * belly, np.maximum(belly, thin))
            strength *= np.clip((z - 0.265) / 0.29, 0.004, 1.0)
            strength += 0.196 * np.exp(-(((z - 0.654) / 0.056) ** 2)) + 0.282 * np.exp(
                -(((z - 0.857) / 0.034) ** 2)
            )
            att = m.attributes.new(name="DrainExposure", domain="POINT", type="FLOAT")
            att.data.foreach_set("value", np.clip(strength, 0.0, 1.0).astype("f"))
            m.update()
        print("QINIAN", tier, len(turns), "条石", len(post), "处出水参照", flush=True)
