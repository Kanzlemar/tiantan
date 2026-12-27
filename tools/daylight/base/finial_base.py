"""Only the procedural channels needed for the finial."""
import json

from textures import OUT, MATS, surf
from skydomes import write_sky


if __name__ == "__main__":
    surf()
    (OUT / "scene.json").write_text(json.dumps(dict(materials=MATS)), encoding="utf-8")
    write_sky("clear")
