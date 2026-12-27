"""Generate one finial or the complete hall in a separate, local working tree.

Run with the repository's regular Python dependencies. Network access, a GPU
and Blender are not required for this step. See docs/daylight/README.en.md.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARTS = (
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
ASSETS = ("jingcai", "pigment", "longfeng", "assembly", "skydomes")
PAINT = ("paints", "lotus", "detailing")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(4 * 1024**2), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_sources():
    """Use a clean source overlay. Do not see the user's lettering, skies or movie cache."""
    files = {}
    for base in (ROOT / "src", HERE / "base"):
        for path in sorted(base.glob("*.py")):
            files[path.name] = path.read_bytes()
    files["palette.py"] += b"\nfrom inside_colors import *\n"
    return files


def tasks(part):
    if part == "finial":
        return ("finial_base", "crest")
    if part != "hall":
        raise ValueError("Unknown part " + part)
    return ASSETS + PAINT + PARTS


def expected(key):
    b = "base/build/"
    exterior = "hxcircle hxcloud hxdragon hxpad hxribbon hxwing hxwings"
    interior = "zang0 zang1 zfeng zgrid0 zgrid1 zgrid2 zknot zlong zpost zring"

    def channels(directory, names):
        return [directory + name + ".png" for name in names.split()]

    if key in PARTS:
        result = ["parts/" + key + ext for ext in (".bin", ".json")]
        if key == "headwork":
            result.extend(channels("parts/paint/", "jingcap jbird jdragon"))
        return result
    return {
        "finial_base": [
            b + "textures/glaze.png",
            b + "textures/gilt.png",
            b + "scene.json",
            b + "skies/clear.hdr",
        ],
        "pigment": channels(
            b + "textures/",
            exterior + " beam ceiling cliff cloudpost coffer cscroll deepflower dirt dragonpost ds dx"
            " gilt glaze gong grain hq hxcinnabar lacquer needle panel pave plaster ramp"
            " relief rimwood rope roughwood spray stone tablet wall window wood xuanzi",
        ),
        "jingcai": channels(b + "textures/", interior),
        "longfeng": [b + "carved.png", b + "gild.png", "base/drawing/龙凤明镜.svg"],
        "assembly": [b + "scene.bin", b + "scene.json"],
        "skydomes": [b + f"skies/{k}.hdr" for k in ("clear", "morning", "noon", "dusk")],
        "paints": channels("parts/paint/", exterior + " " + interior + " seal gildtrim"),
        "lotus": ["parts/paint/dragonpost.png"],
        "detailing": channels("parts/paint/", "eavebeam twindragon phoenix ruby sidecircle"),
    }[key]


def receipts(root, key):
    paths = [root / s for s in expected(key)]
    if key in PARTS:
        data = json.loads(paths[1].read_text(encoding="utf-8"))
        count = sum(n * 40 + length * 4 for _, n, length, *_ in data["meshes"])
        if count != paths[0].stat().st_size or not data["items"]:
            raise ValueError(f"Invalid mesh buffer for {key}")
    result = {}
    for path in paths:
        if not path.stat().st_size or path.is_symlink():
            raise ValueError(f"Missing generated asset: {path}")
        result[path.relative_to(root).as_posix()] = digest(path)
    return result


def save(path, values):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(values, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def run(folder, part, resume=False):
    root = Path(folder).expanduser().resolve()
    base = root / "base"
    stage = root / "stage.json"
    snapshot = stage_sources()
    files = {f"base/{k}": hashlib.sha256(v).hexdigest() for k, v in snapshot.items()}
    files.update({"hall/" + p.name: digest(p) for p in sorted((HERE / "hall").glob("*.py"))})
    files["build.py"] = digest(Path(__file__))
    doc = dict(version=1, part=part, inputs=files, done={})
    if resume:
        previous = json.loads(stage.read_text(encoding="utf-8"))
        if any(previous[k] != doc[k] for k in ("version", "part", "inputs")):
            raise ValueError("Source files changed. Choose a fresh output directory.")
        doc = previous
        if (base / "local").exists():
            raise ValueError("The build directory must not contain private overrides.")
    else:
        if root.exists() and any(root.iterdir()):
            raise FileExistsError("Choose a new empty folder, or --resume this build.")
        for path in ("base/src", "base/build", "base/drawing", "parts/paint", "parts/paths"):
            (root / path).mkdir(parents=True, exist_ok=True)
        for name, raw in snapshot.items():
            (base / "src" / name).write_bytes(raw)
        save(stage, doc)
    for name, raw in snapshot.items():
        if (base / "src" / name).read_bytes() != raw:
            raise ValueError(f"Unexpected edit in generated source: {name}")
    env = dict(
        os.environ,
        TT_STAGE=str(root),
        PYTHONUTF8="1",
        PYTHONDONTWRITEBYTECODE="1",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
    )
    for i, key in enumerate(tasks(part), start=1):
        if key in doc["done"]:
            if receipts(root, key) != doc["done"][key]["outputs"]:
                raise ValueError("Damaged outputs for " + key)
            continue
        print(f"[{i}/{len(tasks(part))}] {key}", flush=True)
        code = base / "src" if key in ASSETS or key == "finial_base" else HERE / "hall"
        start = time.monotonic()
        subprocess.run([sys.executable, "-B", str(code / (key + ".py"))], check=True, cwd=base, env=env)
        doc["done"][key] = {
            "outputs": receipts(root, key),
            "seconds": round(time.monotonic() - start, 2),
        }
        save(stage, doc)
    print(f"Ready: {root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--part", choices=("finial", "hall"), default="finial")
    parser.add_argument("--resume", action="store_true", help="Verify completed stages and continue")
    args = parser.parse_args()
    run(args.out, args.part, args.resume)
