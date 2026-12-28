"""Build the standalone explore/ directory for the Pages branch. No Git writes."""

from __future__ import annotations

import argparse
import re
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIEWER = ROOT / "docs" / "explore"
FILES = (
    "app.js",
    "quanxu_logo.png",
    "studio.css",
    "three.min.js",
    "THREE.txt",
    "models/hall.js",
    "models/bracket.js",
    "models/pavilion.js",
)


def stage(target: Path, revision: str):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Use the full source commit to keep links independent of main")
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"Choose a new directory: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    template = (VIEWER / "index.html").read_text(encoding="utf-8")
    values = {
        'name="source-revision" content="main"': f'name="source-revision" content="{revision}"',
        'data-src="../../examples/assembly.mp4"': 'data-src="assembly.mp4"',
    }
    for key, value in values.items():
        if template.count(key) != 1:
            raise ValueError(f"Unexpected viewer template: {key}")
        template = template.replace(key, value)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        site = Path(scratch) / "explore"
        (site / "models").mkdir(parents=True)
        for file in FILES:
            shutil.copyfile(VIEWER / file, site / file)
        shutil.copyfile(ROOT / "examples" / "assembly.mp4", site / "assembly.mp4")
        shutil.copyfile(ROOT / "LICENSE", site / "LICENSE.txt")
        (site / "index.html").write_text(template, encoding="utf-8")
        site.rename(target)
    return target / "index.html"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="A new directory for the site")
    parser.add_argument("--revision", required=True, help="Source commit used in the guide link")
    args = parser.parse_args()
    print(stage(args.directory, args.revision))
