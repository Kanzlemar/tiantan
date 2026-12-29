"""Run the existing showcase builder or open a trusted packed .blend, never save over it."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from collections import deque
from contextlib import contextmanager
from pathlib import Path

from .plan import ROOT, SHOWCASE
from .storage import digest, encode, read, safe, sha, write


def command():
    exe = (
        os.getenv("BLENDER")
        or shutil.which("blender")
        or "/Applications/Blender.app/Contents/MacOS/Blender"
    )
    return [
        exe,
        "--background",
        "--factory-startup",
        "--disable-autoexec",
        "--offline-mode",
        "--python-exit-code",
        "1",
    ]


def build_showcase(root):
    cache = ROOT / "build"
    inputs = [
        cache / "scene.bin",
        cache / "scene.json",
        *sorted((cache / "textures").glob("*.png")),
        SHOWCASE / "shot.json",
        *sorted(SHOWCASE.glob("*.py")),
        *sorted((ROOT / "src").glob("*.py")),
        ROOT / "tools/daylight/hall/convert.py",
    ]
    if not all(p.is_file() for p in inputs) or not (cache / "textures").is_dir():
        raise ValueError("Run python tt.py world in the checkout first or pass --scene FILE.blend")
    key = digest(encode({str(p.relative_to(ROOT)): sha(p) for p in inputs}))
    scene, record = safe(root / "showcase.blend"), safe(root / "builder.json")
    if scene.exists() or record.exists():
        if not (
            record.exists() and scene.exists() and read(record) == dict(key=key, sha256=sha(scene))
        ):
            raise ValueError("The cached scene or its inputs changed. Use a new output folder.")
        return scene
    with tempfile.TemporaryDirectory(dir=root) as temp:
        target = Path(temp).resolve() / "showcase.blend"
        subprocess.run(
            [*command(), "-P", str(SHOWCASE / "build.py"), "--", str(target)], check=True
        )
        target.replace(scene)
        write(record, encode(dict(key=key, sha256=sha(scene))))
    return scene


class Worker:
    def __init__(self, process):
        self.process = process
        self.info = self.result()

    def result(self):
        tail = deque(maxlen=12)
        for line in self.process.stdout:
            if line.startswith("GUJIAN "):
                return json.loads(line[7:])
            if line.strip():
                tail.append(line.strip())
        raise ValueError("Blender stopped before returning a result:\n" + "\n".join(tail))

    def frame(self, n, render):
        self.process.stdin.write(json.dumps(dict(frame=n, render=render)) + "\n")
        self.process.stdin.flush()
        reply = self.result()
        if reply.get("frame") != n:
            raise ValueError(f"Unexpected Blender response for frame {n}")
        return reply


@contextmanager
def worker(scene, device, staging):
    cmd = [
        *command(),
        str(scene.resolve()),
        "-P",
        str(Path(__file__).with_name("blender_worker.py")),
        "--",
        str(staging.resolve()),
        device,
    ]
    with subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    ) as proc:
        try:
            yield Worker(proc)
            proc.stdin.close()
            proc.stdout.read()
            if proc.wait() != 0:
                raise ValueError("Blender did not close cleanly")
        finally:
            if proc.poll() is None:
                proc.kill()
