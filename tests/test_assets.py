"""Asset checks are independent of the native engine and media decoders."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.asset_manifest import check_assets


class AssetManifestTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.assets = self.root / "assets"
        self.assets.mkdir()
        self.manifest = self.assets / "credits.json"

    def put(self, name):
        path = self.root / name
        # A future edit to the example must never write outside the fixture.
        self.assertTrue(path.resolve().is_relative_to(self.root.resolve()))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        return name

    def write(self, *records):
        self.manifest.write_text(json.dumps({"assets": records}), encoding="utf-8")

    @staticmethod
    def entry(*files, **overrides):
        return {
            "files": list(files),
            "origin": "user",
            "source": "Project team",
            "rights": "Supplied for this project",
            "attribution": None,
            **overrides,
        }

    def assert_issue(self, text):
        self.assertIn(text, "\n".join(check_assets(self.root)))

    def test_graybox_needs_no_manifest(self):
        self.put("assets/scene.json")
        self.put("assets/scripts/main.lua")
        self.assertEqual(check_assets(self.root), [])
        self.put("assets/music/intro.MP3")
        self.assert_issue("assets/credits.json")

    def test_all_origins_and_grouped_sidecars(self):
        self.write(
            self.entry(self.put("assets/ui/title.png")),
            self.entry(self.put("assets/prop.gltf"), self.put("assets/prop.bin"),
                       origin="library", attribution="Sample creator"),
            self.entry(self.put("assets/font.otf"), origin="generated", notes="Subset"),
            self.entry(self.put("assets/loop.wav"), origin="external-ai"),
        )
        self.assertEqual(check_assets(self.root), [])
        self.put("assets/music/theme.flac")
        self.assert_issue("missing credit for assets/music/theme.flac")

    def test_case_duplicates_and_missing(self):
        name = self.put("assets/Models/Item.GLB")
        self.write(self.entry(name), self.entry(name.lower(), "assets/missing.obj"))
        self.assert_issue("case mismatch")
        self.assert_issue("duplicate file")
        self.assert_issue("missing file assets/missing.obj")

    def test_invalid_paths(self):
        for path in ["assets/../file.wav", "assets//x.png", "assets/./y.jpg",
                     "outside/a.png", "/assets/image.png", "C:/art.glb",
                     "assets\\image.png", "assets/image.png\0", None, {}]:
            with self.subTest(path=path):
                self.write(self.entry(path))
                self.assert_issue("invalid asset path")

    def test_invalid_metadata(self):
        entry = self.entry(self.put("assets/voice.wav"), origin="unknown", source="", rights=1)
        del entry["attribution"]
        self.write(entry)
        for field in ("origin", "source", "rights", "attribution"):
            self.assert_issue(field)

    def test_unknown_fields_are_rejected_without_echoing_private_values(self):
        self.write(self.entry(self.put("assets/new.png"), token="example-private-value"))
        errors = "\n".join(check_assets(self.root))
        self.assertIn("unknown fields token", errors)
        self.assertNotIn("example-private-value", errors)

    def test_invalid_json_and_duplicate_keys(self):
        for text in ['{', '[]', '{"assets": [], "assets": []}', '{"assets": [null]}']:
            with self.subTest(text=text):
                self.manifest.write_text(text, encoding="utf-8")
                self.assert_issue("assets/credits.json")

    def test_manifest_example_matches_contract(self):
        example = Path(__file__).resolve().parents[1] / "docs" / "credits.example.json"
        self.manifest.write_bytes(example.read_bytes())
        for record in json.loads(example.read_text(encoding="utf-8"))["assets"]:
            for name in record["files"]:
                self.put(name)
        self.assertEqual(check_assets(self.root), [])

    def test_link_outside_assets(self):
        self.put("private.wav")
        try:
            (self.assets / "clip.wav").symlink_to(self.root / "private.wav")
        except (OSError, NotImplementedError):
            self.skipTest("Filesystem does not permit symbolic links")
        self.write(self.entry("assets/clip.wav"))
        self.assert_issue("local path inside assets/")
