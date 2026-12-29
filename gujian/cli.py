"""Command line for portable architectural projects. No changes to the film CLI."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import tempfile
import webbrowser
from dataclasses import asdict
from pathlib import Path

from .output import save, text
from .parameters import schema
from .project import RECIPES, load


def init(folder: Path, template: str):
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise ValueError(f"Choose a new or empty directory: {folder}")
    config = dict(
        version=1,
        name=folder.name or folder.resolve().name,
        type=template,
        parameters=asdict(RECIPES[template]()),
    )
    RECIPES[template]().build(config["name"])
    folder.mkdir(parents=True, exist_ok=True)
    config["$schema"] = "./building.schema.json"
    with (folder / "building.schema.json").open("x", encoding="utf-8") as f:
        f.write(text(schema()))
    with (folder / "building.json").open("x", encoding="utf-8") as f:
        f.write(text(config))
    with (folder / "README.md").open("x", encoding="utf-8") as f:
        f.write(
            "# Gujian\n\nEdit `building.json`. Lengths are metres. Run `gujian build .` "
            "and open `out/index.html` in a browser. Keep your own files outside `out/`.\n\n"
            "修改 `building.json` 中的米制参数，执行 `gujian build .` 后打开 `out/index.html`。"
            "请将自己的文件保存在 `out/` 之外。\n\n"
            "[Guide](https://github.com/kelaocai/tiantan) · "
            "[Content attribution](https://github.com/kelaocai/tiantan/blob/main/LICENSE-CONTENT.en.md)\n"
        )
    print(folder / "building.json")


def blender(glb, target):
    exe = (
        os.getenv("BLENDER")
        or shutil.which("blender")
        or "/Applications/Blender.app/Contents/MacOS/Blender"
    )
    if not Path(exe).is_file():
        raise ValueError("Install Blender 5.3 or set BLENDER to the executable")
    with tempfile.TemporaryDirectory() as td:
        source = Path(td) / "assembly.glb"
        source.write_bytes(glb)
        subprocess.run(
            [
                exe,
                "--background",
                "--factory-startup",
                "--offline-mode",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                str(Path(__file__).with_name("blender_import.py")),
                "--",
                str(source),
                str(target.resolve()),
            ],
            check=True,
        )


def run(args):
    if args.command in ("render", "inspect"):
        from .rendering.commands import execute

        return execute(args)
    if args.command == "schema":
        print(text(schema()), end="")
        return
    if args.command == "init":
        init(args.directory, args.template)
        return
    building = load(args.project)
    summary = (
        f"{building.name} · {len(building.parts)} parts · "
        f"{sum(len(p.joints) for p in building.parts.values())} joints"
    )
    if args.command in ("check", "export"):
        glb = building.glb(animate=args.animate)
        print(f"{summary} · {len(glb):,} bytes")
        if args.command == "check":
            return
        ext = args.output.suffix
        if ext not in (".glb", ".blend") or args.output.exists() or args.output.is_symlink():
            raise ValueError("Choose a new .glb or .blend file")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if ext == ".blend":
            blender(glb, args.output)
        else:
            with args.output.open("xb") as f:
                f.write(glb)
        print(args.output)
        return
    folder = args.output or (args.project if args.project.is_dir() else args.project.parent) / "out"
    page = save(building, folder, animate=args.animate)
    print(f"{summary} · {(folder / 'assembly.glb').stat().st_size:,} bytes")
    url = page.resolve().as_uri()
    print(url)
    if args.command == "preview":
        webbrowser.open(url)


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="gujian", description="Assemble traditional Chinese timber components"
    )
    sub = p.add_subparsers(dest="command", required=True)
    from .rendering.commands import register

    register(sub)
    sub.add_parser("schema", help="Print the project JSON Schema for editors")
    new = sub.add_parser("init", help="Start a new project without overwriting files")
    new.add_argument("directory", type=Path)
    new.add_argument("--template", choices=list(RECIPES), default="pavilion")
    for name, desc in (
        ("check", "Validate parameters, joints and geometry"),
        ("build", "Build a GLB, a joint list and an offline viewer"),
        ("preview", "Build and open the offline viewer"),
        ("export", "Write a new .glb or .blend"),
    ):
        cmd = sub.add_parser(name, help=desc)
        cmd.add_argument(
            "project", type=Path, nargs="?", default=Path("."), help="Directory or JSON file"
        )
        cmd.add_argument(
            "--animate", action="store_true", help="Include a five-second assembly loop"
        )
        if name != "check":
            cmd.add_argument(
                "-o",
                "--output",
                type=Path,
                required=name == "export",
                help="New file" if name == "export" else "Directory (default: PROJECT/out)",
            )
    try:
        if run(p.parse_args(argv)):
            p.exit(1)
    except (ValueError, OSError, OverflowError, subprocess.CalledProcessError) as exc:
        p.error(str(exc))
