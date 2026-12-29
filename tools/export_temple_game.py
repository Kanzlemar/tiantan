"""Create one offline Three.js building game from the generated Temple of Heaven scene.

Run after `python3 tt.py world`. The playable HTML is generated media, not a
source scene and not a measured architectural survey.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import json
import math
import re
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SCENE = ROOT / "build" / "scene.json"
BINARY = ROOT / "build" / "scene.bin"
TEMPLATE = ROOT / "tools" / "temple_game.template.html"
THREE = ROOT / "tools" / "assets" / "three-r150.min.js"
FONT = ROOT / "tools" / "assets" / "temple-game-cjk.ttf"
OUTPUT = ROOT / "renders" / "祈年殿_古建拼装游戏.html"
LOGO = ROOT / "docs" / "explore" / "quanxu_logo.png"
QUESTIONS = {
    "台基": "QN-001",
    "柱础": "QN-001",
    "梁架": "QN-004",
    "斗栱": "QN-004",
    "屋面": "QN-003",
    "内檐": "QN-006",
    "收顶": "QN-001",
}


def bilingual(phases, translations):
    """Preserve the Chinese unit names and their order in existing saved games."""
    if {p[0] for p in phases} != translations.keys():
        raise ValueError("Update the English assembly stages to match the source")
    result = []
    for title, tag, fact, units in phases:
        name, labels, description = translations[title]
        if isinstance(labels, list) and len(labels) != len(units):
            raise ValueError(f"Expected a name for each unit in {title}")
        rows = []
        for i, (label, objects, center) in enumerate(units):
            if isinstance(labels, list):
                en = labels[i]
            else:
                en = labels[label.rsplit(" ", 1)[0]] if isinstance(labels, dict) else labels
                if len(units) > 1:
                    en += f" {i + 1:02d}"
            rows.append([[label, en], objects, center])
        result.append(
            {
                "title": [title, name],
                "tag": tag,
                "fact": [fact, description],
                "question": QUESTIONS.get(tag),
                "units": rows,
            }
        )
    return result


def active(item):
    return any(start <= 120 < end for start, end in item[4])


def model():
    scene = json.loads(SCENE.read_text())
    items = scene["items"]
    phases = []

    def center_of(obj):
        x, y, z = scene["meshes"][obj[0]][3]
        m = obj[3]
        return (
            m[0] * x + m[1] * y + m[2] * z + m[3],
            m[4] * x + m[5] * y + m[6] * z + m[7],
            m[8] * x + m[9] * y + m[10] * z + m[11],
        )

    def phase(title, tag, fact, groups):
        stages = []
        for label, objects in groups:
            if not objects:
                continue
            coords = [v for obj in objects for v in center_of(obj)]
            center = [round(sum(coords[j::3]) / len(objects), 3) for j in range(3)]
            stages.append([label, [[obj[0], obj[3]] for obj in objects], center])
        if not stages:
            raise ValueError(f"No playable units for {title}")
        phases.append([title, tag, fact, stages])

    def take(group, *, name=None):
        return [
            obj for obj in items if obj[2] == group and active(obj) and (name is None or obj[1] == name)
        ]

    for g, title, fact in [
        ("祈谷坛 · 下成", "第一层坛基", "从地面开始搭三层圆坛。模型中第一层坛面高出地面 1.69 米。"),
        ("祈谷坛 · 中成", "第二层坛基", "第二层比第一层收窄了一圈。模型中它的坛面距地面 3.38 米。"),
        (
            "祈谷坛 · 上成",
            "第三层坛基",
            "模型中上层坛面高 5.20 米，殿坪高 5.72 米。两处相差的 52 厘米，还缺实测剖面核对。",
        ),
    ]:
        phase(
            title,
            "台基",
            fact,
            [(title, take(g, name="坛基") + (take("祈年殿 · 殿心") if g.endswith("上成") else []))],
        )
    for kind, title, count, fact in [
        ("龙井柱", "四根龙井柱柱础", 4, "四根内柱的柱础定位内圈承重体系。"),
        ("金柱", "十二金柱柱础", 12, "十二金柱环绕中心，形成内圈空间。"),
        ("檐柱", "十二檐柱柱础", 12, "十二檐柱支撑外圈檐下空间。"),
    ]:
        bases = take("祈年殿 · " + kind, name="柱础")
        if len(bases) != count:
            raise ValueError(f"{kind} needs {count} bases")
        phase(title, "柱础", fact, [(f"{kind}柱础 {i + 1:02d}", [obj]) for i, obj in enumerate(bases)])
    for kind, title, fact in [
        ("龙井柱", "四根龙井柱", "四根龙井柱立于中心，原模型以约 19.2 米为柱身参考值。"),
        ("金柱", "十二金柱", "十二金柱与四根龙井柱构成内圈柱网。"),
        ("檐柱", "十二檐柱", "十二檐柱形成外圈，柱网体现中国木构的模数与向心布局。"),
    ]:
        obj = take("祈年殿 · " + kind)
        obj = [x for x in obj if x[1] != "柱础" and "绳" not in x[1] and "索" not in x[1]]
        phase(title, "柱网", fact, [(x[1], [x]) for x in obj])
    for layer, title, fact in [
        ("下檐", "下层额枋", "额枋连接檐柱，将分散的柱网联成稳定的环形框架。"),
        ("中檐", "中层额枋", "梁、枋、檩分层传递屋面荷载，并非靠砖墙承重。"),
        ("上檐", "上层额枋", "三层梁架逐层向内收，形成三重檐的承托关系。"),
    ]:
        phase(
            title,
            "梁架",
            fact,
            [(f"{layer}额枋 {i + 1:02d}", [x]) for i, x in enumerate(take(f"祈年殿 · {layer} · 额枋"))],
        )
    for layer, title, fact in [
        ("下檐", "下檐斗栱", "斗栱由斗与栱层叠，过渡柱头与挑出的檐部；这里按攒组合装。"),
        ("中檐", "中檐斗栱", "层层出跳的斗栱为深远的屋檐提供结构支承。"),
        ("上檐", "上檐斗栱", "比较三圈斗栱。为了便于拼装，游戏每层选取十二攒作为代表。"),
    ]:
        posts = take(f"祈年殿 · {layer} · 光绪斗栱")
        clusters = {}
        for obj in posts:
            key = (round(obj[3][3], 1), round(obj[3][7], 1))
            clusters.setdefault(key, []).append(obj)
        sites = sorted(clusters, key=lambda k: math.atan2(k[1], k[0]))
        # Keep twelve complete bracket sets, not stray individual bracket pieces.
        selected = [sites[round(i * len(sites) / 12) % len(sites)] for i in range(12)]
        if len(set(selected)) != 12:
            raise ValueError(f"Expected twelve distinct bracket sets for {layer}")
        phase(
            title, "斗栱", fact, [(f"{layer}斗栱 {i + 1:02d}", clusters[k]) for i, k in enumerate(selected)]
        )
    for layer, title, fact in [
        ("下檐", "下檐蓝瓦", "蓝色琉璃与圆形、三重檐是祈年殿醒目的外观语言。"),
        ("中檐", "中檐蓝瓦", "上层屋面覆盖下层的木构接缝；本游戏以四片原模型檐面为一块拼装。"),
        ("上檐", "上檐蓝瓦", "多层屋檐向上收束，轴心处留待宝顶压轴。"),
    ]:
        roof = take(f"祈年殿 · {layer} · 灰背")
        # Source has 48 curved backing sectors per eave. Use them as a
        # lightweight roof proxy; individual glazed tiles are omitted.
        if len(roof) != 48:
            raise ValueError(f"Expected 48 roof sectors for {layer}, got {len(roof)}")
        roof.sort(key=lambda x: math.atan2(center_of(x)[1], center_of(x)[0]))
        phase(
            title,
            "屋面",
            fact,
            [(f"{layer}扇区 {i + 1:02d}", roof[i * 4 : (i + 1) * 4]) for i in range(12)],
        )
    doors = take("祈年殿 · 隔扇 · 槛墙")
    phase(
        "隔扇与槛窗",
        "围护",
        "门窗安在相邻的檐柱之间。转到入口一侧，找找隔扇门和槛窗的区别。",
        [(x[1] + f" {i + 1:02d}", [x]) for i, x in enumerate(doors)],
    )
    caisson = take("祈年殿 · 藻井")
    phase(
        "殿内藻井",
        "内檐",
        "分层查看井格如何向中心收拢。游戏省略了中央的贴金雕刻。",
        [
            ("外层井格", [x for x in caisson if x[1] == "外檐井格"]),
            ("中层井格", [x for x in caisson if x[1] == "中层格井 · 两进"]),
            ("内层井格", [x for x in caisson if x[1] == "内层井格"]),
        ],
    )
    phase(
        "鎏金宝顶",
        "收顶",
        "三重屋面在中轴线上收束。宝顶的位置取自本项目的模型。",
        [(x[1], [x]) for x in take("祈年殿 · 宝顶")],
    )

    translations = json.loads(TEMPLATE.with_name("temple_game.en.json").read_text(encoding="utf-8"))
    phases = bilingual(phases, translations)
    used = {obj[0] for p in phases for piece in p["units"] for obj in piece[1]}
    offsets = []
    offset = 0
    for _, n, l, _, _ in scene["meshes"]:
        offsets.append(offset)
        offset += n * 40 + l * 4
    if BINARY.stat().st_size != offset:
        raise ValueError("Scene index and binary sizes disagree. Rebuild them together with tt.py world")
    shapes = {}
    with BINARY.open("rb") as source:
        for i in sorted(used):
            name, n, l, _, _ = scene["meshes"][i]
            if not 0 < n < 100000 or l <= 0 or l % 3:
                raise ValueError(f"Invalid assembly mesh size for {name}")
            source.seek(offsets[i])
            arr = np.fromfile(source, dtype="<f4", count=n * 10).reshape(n, 10)
            faces = np.fromfile(source, dtype="<i4", count=l)
            if faces.min() < 0 or faces.max() >= n:
                raise ValueError(f"Invalid triangle indices for {name}")
            # Centimetre scale reduces download size but retains the actual mesh
            # silhouette and each instance's source transform.
            coords = np.round(arr[:, :3] * 100)
            if not np.isfinite(coords).all() or np.max(np.abs(coords)) > 32767:
                raise ValueError(f"Out-of-range assembly coordinates for {name}")
            coords = coords.astype("int16")
            shapes[str(i)] = [coords.ravel().tolist(), faces.tolist()]
    questions = {}
    for key in sorted(set(QUESTIONS.values())):
        record = json.loads((ROOT / "research" / "questions" / f"{key}.json").read_text(encoding="utf-8"))
        questions[key] = record["title"]
    return {
        "meshes": shapes,
        "phases": phases,
        "questions": questions,
        "source": "build/scene.json + build/scene.bin",
        "counts": {
            "source_objects": len(items),
            "source_prototypes": len(scene["meshes"]),
            "playable_prototypes": len(used),
            "playable_units": sum(len(p["units"]) for p in phases),
        },
    }


def page(payload, revision="main", film=False):
    if revision != "main" and not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Expected a full source commit")
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    licenses = (ROOT / "LICENSE", THREE.with_name("three-LICENSE"), FONT.with_name("NotoSansSC-OFL.txt"))
    values = {
        "REVISION": revision,
        "FILM": "construction.mp4" if film else "",
        "LOGO": base64.b64encode(LOGO.read_bytes()).decode(),
        "FONT": base64.b64encode(FONT.read_bytes()).decode(),
        "STYLE": TEMPLATE.with_name("temple_game.css").read_text(encoding="utf-8"),
        "LICENSES": escape("\n\n".join(p.read_text(encoding="utf-8") for p in licenses)),
        "THREE_BUNDLE": THREE.read_text(encoding="utf-8"),
        "SCENE_DATA": base64.b64encode(gzip.compress(data, mtime=0)).decode(),
        "GAME": TEMPLATE.with_name("temple_game.js").read_text(encoding="utf-8"),
    }
    template = TEMPLATE.read_text(encoding="utf-8")
    pattern = r"@@([A-Z_]+)@@"
    if sorted(re.findall(pattern, template)) != sorted(values):
        raise ValueError("Unexpected assembly template placeholders")
    return re.sub(pattern, lambda m: values[m[1]], template)


def check_film(path):
    data = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,codec_name,avg_frame_rate,nb_frames,duration",
            "-of",
            "json",
            str(path),
        ]
    )
    streams = json.loads(data)["streams"]
    movies = [s for s in streams if s["codec_type"] == "video"]
    if (
        len(movies) != 1
        or movies[0]["codec_name"] != "h264"
        or movies[0].get("avg_frame_rate") != "24/1"
        or movies[0].get("nb_frames") != "576"
        or abs(float(movies[0].get("duration", 0)) - 24) > 0.001
    ):
        raise ValueError("Expected the 24-second H.264 construction film at 24 fps")


def build(*, site=None, film=None, revision="main"):
    if site is not None:
        if site.exists() or site.is_symlink():
            raise FileExistsError(f"Choose a new directory: {site}")
        if not film or revision == "main":
            raise ValueError("Staging requires --film and --revision")
        check_film(film)
    elif film:
        raise ValueError("Use --site when staging a film")
    payload = model()
    html = page(payload, revision, film is not None)
    if site is None:
        dest = OUTPUT
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(html, encoding="utf-8")
    else:
        site.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=site.parent) as scratch:
            folder = Path(scratch) / "assemble"
            folder.mkdir()
            shutil.copyfile(film, folder / "construction.mp4")
            (folder / "index.html").write_text(html, encoding="utf-8")
            folder.rename(site)
        dest = site / "index.html"
    counts = payload["counts"]
    print(
        f"{dest}: {dest.stat().st_size / 1048576:.2f} MiB; {len(payload['phases'])} phases; "
        f"{counts['playable_units']} units; {counts['playable_prototypes']} mesh prototypes"
    )
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, help="Stage an online edition in a new directory")
    parser.add_argument("--film", type=Path, help="Encoded 24-second reconstruction MP4")
    parser.add_argument("--revision", default="main", help="Source commit for the online edition")
    build(**vars(parser.parse_args()))
