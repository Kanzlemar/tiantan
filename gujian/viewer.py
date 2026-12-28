"""Produce portable HTML with no server, CDN or source-tree dependencies."""

import base64
import gzip
import html
import json
from importlib.resources import files
from pathlib import Path


def _resource(name):
    # The repository serves these same files on Pages. Wheels include them as package data.
    source = Path(__file__).parent.parent / "docs" / "explore"
    if (
        not (Path(__file__).parent / "web" / "index.html").exists()
        and (source / "index.html").is_file()
    ):
        return source / name
    return files("gujian.web").joinpath(name)


def asset(name):
    return _resource(name).read_text(encoding="utf-8")


def packet(glb: bytes) -> str:
    return base64.b64encode(gzip.compress(glb, compresslevel=6, mtime=0)).decode("ascii")


def standalone(name, glb):
    page = asset("index.html")
    logo = base64.b64encode(_resource("quanxu_logo.png").read_bytes()).decode("ascii")
    page = page.replace('src="quanxu_logo.png"', f'src="data:image/png;base64,{logo}"')
    page = page.replace(
        '<link rel="stylesheet" href="studio.css">', f"<style>{asset('studio.css')}</style>"
    )
    page = page.replace(
        "<title>Gujian · Assembly studio</title>", f"<title>{html.escape(name)} · Gujian</title>"
    )
    page = page.replace(
        "<!-- local model -->",
        '<script id="embedded" type="application/json">' + json.dumps(packet(glb)) + "</script>",
    )
    for path in ("three.min.js", "app.js"):
        js = asset(path).replace("</script", "<\\/script")
        page = page.replace(f'<script src="{path}"></script>', f"<script>{js}</script>")
    return page
