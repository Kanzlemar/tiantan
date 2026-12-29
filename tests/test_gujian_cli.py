"""Public commands, independent projects, portable previews and overwrite protection."""

import base64
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from gujian import Bay, load, save, schema
from gujian.cli import main


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "木构 example"
        self.call("init", self.project, "--template", "bay")
        self.config = self.project / "building.json"

    def call(self, *words, fail=False):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            if fail:
                with self.assertRaises(SystemExit) as ex:
                    main(list(map(str, words)))
                self.assertEqual(ex.exception.code, 2)
                return err.getvalue()
            main(list(map(str, words)))
        return out.getvalue()

    def test_public_entry_and_schema(self):
        p = subprocess.run(
            [sys.executable, "-m", "gujian", "check", str(self.project)],
            cwd=Path(__file__).resolve().parents[1],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("7 parts", p.stdout)
        self.assertEqual(json.loads(self.call("schema")), schema())
        config = json.loads(self.config.read_bytes())
        self.assertEqual(json.loads((self.project / config["$schema"]).read_bytes()), schema())
        self.assertEqual(config["name"], "木构 example")
        self.assertEqual(load(self.project).manifest(), Bay().build(config["name"]).manifest())

    def test_strict_document_fields(self):
        for doc in (
            "[]",
            "{}",
            '{"name":"A","name":"B"}',
            '{"type":false}',
            '{"type":"bay","version":1,"parameters":[],"name":"a"}',
            '{"type":"bay","version":true,"parameters":{},"name":"a"}',
            '{"type":[],"version":1,"parameters":{},"name":"a"}',
            '{"type":"bay","version":1,"parameters":{},"name":" "}',
            '{"type":"bay","version":1,"parameters":{"foo":2},"name":"test"}',
            '{"type":"bay","version":1,"parameters":{"span":1e400},"name":"a"}',
            '{"type":"bay","version":1,"parameters":{"doukou":NaN},"name":"a"}',
            '{"type":"bay","version":1,"parameters":{},"name":"a","extra":3}',
        ):
            with self.subTest(doc=doc):
                self.config.write_text(doc, encoding="utf-8")
                self.assertIn("error", self.call("check", self.config, fail=True))
        self.assertFalse((self.project / "out").exists())

    def test_validate_build_animate_preview_and_new_export(self):
        old = self.config.read_bytes()
        self.assertIn("6 joints", self.call("check", self.config))
        self.assertFalse((self.project / "out").exists())
        folder = self.project / "out"
        output = self.call("build", self.project, "--animate")
        page = folder / "index.html"
        self.assertIn(page.resolve().as_uri(), output)
        html = page.read_text(encoding="utf-8")
        logo = Path(__file__).resolve().parents[1] / "docs/explore/quanxu_logo.png"
        encoded = base64.b64encode(logo.read_bytes()).decode("ascii")
        self.assertIn(f'src="data:image/png;base64,{encoded}"', html)
        self.assertNotIn('src="quanxu_logo.png"', html)
        self.assertEqual(
            json.loads((folder / "assembly.json").read_bytes()), load(self.project).manifest()
        )
        payload = (folder / "assembly.glb").read_bytes()
        self.assertEqual(payload, load(self.project).glb(animate=True))
        target = self.root / "a new file.glb"
        self.call("export", self.project, "--animate", "-o", target)
        self.assertEqual(payload, target.read_bytes())
        self.call("export", self.project, "-o", target, fail=True)
        self.assertEqual(payload, target.read_bytes())
        self.call("export", self.project, "-o", self.root / "a.obj", fail=True)
        (folder / "notes.txt").write_text("keep")
        with patch("gujian.cli.webbrowser.open", return_value=True) as browser:
            self.call("preview", self.project)
            browser.assert_called_once_with(page.resolve().as_uri())
        self.assertEqual((folder / "notes.txt").read_text(), "keep")
        self.assertEqual(self.config.read_bytes(), old)
        self.assertEqual((folder / "assembly.glb").read_bytes(), load(self.project).glb())

    def test_avoid_overwriting_existing_project_or_output(self):
        before = {f.name: f.read_bytes() for f in self.project.iterdir()}
        self.call("init", self.project, fail=True)
        self.call("build", self.project, "-o", self.project, fail=True)
        self.assertEqual(before, {f.name: f.read_bytes() for f in self.project.iterdir()})
        folder = self.root / "user files"
        folder.mkdir()
        mine = folder / "assembly.glb"
        mine.write_bytes(b"do not replace")
        self.call("build", self.project, "-o", folder, fail=True)
        self.assertEqual(mine.read_bytes(), b"do not replace")

    def test_symlink_safety(self):
        folder = self.project / "out"
        folder.mkdir()
        (folder / ".gujian").write_bytes(b"gujian:1\n")
        mine = self.root / "notes"
        mine.write_bytes(b"unrelated")
        try:
            (folder / "index.html").symlink_to(mine)
        except (OSError, NotImplementedError) as err:
            self.skipTest(str(err))
        self.call("build", self.project, fail=True)
        self.assertFalse((folder / "assembly.glb").exists())
        self.assertEqual(mine.read_bytes(), b"unrelated")

    def test_embedded_preview_has_own_geometry_and_safe_title(self):
        name = "</title><script>bad()</script>"
        page = save(Bay().build(name), self.root / "portable")
        html = page.read_text(encoding="utf-8")
        self.assertIn("&lt;/title&gt;", html)
        self.assertNotIn(name, html)
        self.assertNotIn("<script src=", html)
        self.assertNotIn('<link rel="stylesheet"', html)
        self.assertIn('id="embedded"', html)
        self.assertIn("three.js authors", html)
        license_file = Path(__file__).resolve().parents[1] / "LICENSE"
        self.assertIn(license_file.read_text(encoding="utf-8").strip(), html)


if __name__ == "__main__":
    unittest.main()
