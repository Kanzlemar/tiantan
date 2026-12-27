"""Public atlas tests. No network, private files or browser required."""
import copy
import json
import re
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from tools.atlas import ATLAS, PRIVATE, build, package, validate


class AtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ATLAS / "catalog.json").read_text(encoding="utf-8"))
        cls.rows = {row["id"]: row for row in cls.data["items"]}

    def test_generated_files_and_permissions(self):
        files = build(check_only=True)
        for p in files:
            if not p.endswith(".webp"):
                self.assertNotRegex((ATLAS / p).read_text(encoding="utf-8"), PRIVATE)
        for page in ("README.md", "README.en.md"):
            s = (ATLAS / page).read_text(encoding="utf-8")
            for k, record in self.rows.items():
                self.assertIn(f"#{k})", s)
                self.assertEqual(f"(images/{k}.webp)" in s, bool(record.get("image")))
                self.assertIn(record["title"][int(".en." in page)], s)
        self.assertEqual(self.rows["A01"]["image"]["origin"], "E125")
        self.assertIn("J2764", self.rows["J3856"]["related"])
        self.assertEqual(self.rows["J2764"]["group"], "check")

    def test_palace_museum_plates(self):
        # Printed page numbers differ from the page order on the website.
        for key, page in (("T02", "007"), ("T06", "011"), ("T07", "012")):
            with self.subTest(key=key):
                row = self.rows[key]
                self.assertTrue(all(page in title for title in row["title"]))
                self.assertTrue(row["document"].endswith(".pdf"))

        # The caption on p. 012 identifies two other buildings.
        record = self.rows["T07"]
        self.assertEqual(record["group"], "check")
        self.assertTrue(record["document"].endswith("d2c46b6e421e114a0b175e557043d36c.pdf"))
        for note, words in zip(record["note"], [
            ("皇穹宇", "御花园", "都不能"),
            ("Imperial Vault of Heaven", "Imperial Garden", "Neither"),
        ]):
            for word in words:
                self.assertIn(word, note)
            for cross_reference in ("T06", "I007", "P17"):
                self.assertIn(cross_reference, note)
                self.assertIn(cross_reference, self.rows)
                self.assertNotEqual(self.rows[cross_reference]["group"], "check")

    def test_fail_closed(self):
        for field, value in [
            ("source", "file:///tmp/example.jpg"),
            ("note", ["", "Missing translation"]),
            ("group", "unknown"),
            ("related", ["not-an-id"]),
        ]:
            data = copy.deepcopy(self.data)
            data["items"][0][field] = value
            with self.assertRaises(ValueError):
                validate(data)
        for field in ("author", "work", "licenseUrl", "imagesHash"):
            data = copy.deepcopy(self.data)
            next(r for r in data["items"] if "image" in r)["image"][field] = ""
            with self.assertRaises(ValueError):
                validate(data)

    def test_deep_links_and_offline_bundle(self):
        page = (ATLAS / "index.html").read_text(encoding="utf-8")
        for pair in re.findall('data-duo="([^"]+)"', page) + ["A02+E119"]:
            keys = pair.split("+")
            self.assertEqual(len(set(keys)), 2)
            self.assertTrue(all("image" in self.rows[k] for k in keys))
        self.assertNotRegex(page, r'<(?:img|script)\s[^>]*src="https?:')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            files = build(check_only=True)
            package(files, path)
            with ZipFile(path / "tiantan-atlas.zip") as archive:
                self.assertEqual(sorted(archive.namelist()), sorted(files))
                self.assertIsNone(archive.testzip())
                for f in files:
                    self.assertEqual(archive.read(f), (ATLAS / f).read_bytes())
            with self.assertRaises(ValueError):
                package(files, path)
