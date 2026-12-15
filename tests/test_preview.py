"""Validate an offline playtest without opening a browser or installing an SDK."""

from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools.build import ROOT, ToolError
from tools.new_project import GAME, blank_files
from tools.portable import inspector
from tools.bundle import ARCHIVE, MANIFEST, check_runtime, source_digest
from tools.preview import MARKER, create_preview
from tools.web import portable_content, web


class PreviewTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        for name, text in blank_files().items():
            self.write(name, text)
        for name in ("host.css", "host.js", "preview.js", "portable.js", "index.html"):
            shutil.copyfile(ROOT / "web" / name, self.root / "web" / name)
        self.write("CMakeLists.txt", "project(Game)\n")
        self.write("source/Engine.cpp", "// native\n")
        self.write("assets/credits.json", "[]")
        self.write("assets/schema.schema.json", "{}")
        self.write("shaders/basic.vert", "void main() {}")
        self.write("design/plan.json", "private design")
        self.write("assets/README.md", "private art notes")
        self.write("LICENSE", "engine terms")
        path = self.root / ARCHIVE
        path.parent.mkdir()
        with ZipFile(path, "w") as archive:
            archive.writestr("portable.js", "// test loader")
            archive.writestr("portable.wasm", b"binary")
            archive.writestr("notices/test.txt", "library terms")
            archive.writestr("notices/Emscripten.txt", "compiler terms")
        self.write(MANIFEST, json.dumps({"sources": source_digest(self.root),
                                        "sha256": sha256(path.read_bytes()).hexdigest()}))

    def write(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8", newline="\n")

    def test_preview_packs_runtime_data_and_not_the_design(self):
        self.write("assets/scene.json", json.dumps({"title": "</script>@@TITLE@@", "entities": []}))
        self.write("assets/scripts/main.lua", 'name = "</script>"')
        page = create_preview(self.root).read_text(encoding="utf-8")
        self.assertTrue(page.startswith(MARKER))
        self.assertIn("&lt;/script&gt;@@TITLE@@", page)
        self.assertNotIn("<script src=", page)
        bundle = json.loads(page.split('id="tato-bundle">', 1)[1].split("</script>", 1)[0])
        files = dict(bundle["files"])
        self.assertEqual(b64decode(bundle["wasm"]), b"binary")
        self.assertEqual(b64decode(files["assets/scripts/main.lua"]), b'name = "</script>"')
        self.assertIn("shaders/basic.vert", files)
        self.assertFalse(any(p.startswith(("design/", "tests/")) or p.endswith((".md", ".schema.json"))
                             for p in files))
        credits = b64decode(re.search(r'data:text/plain;base64,([^"]+)', page)[1])
        self.assertIn(b"library terms", credits)
        self.assertIn(b"engine terms", credits)

    def test_rebuild_is_safe_and_does_not_hide_native_changes(self):
        target = create_preview(self.root)
        before = target.read_bytes()
        (self.root / "source/Engine.cpp").write_bytes(b"// native\r\n")
        check_runtime(self.root)  # Git line endings alone do not change the runtime.
        self.write("assets/scripts/main.lua", "function update(dt) end")
        create_preview(self.root)
        self.assertNotEqual(before, target.read_bytes())
        current = target.read_bytes()
        self.write("app/Game.cpp", "// new code")
        with self.assertRaisesRegex(ToolError, "Native sources"):
            create_preview(self.root)
        self.assertEqual(current, target.read_bytes())
        target.write_text("my page")
        with self.assertRaisesRegex(ToolError, "existing"):
            create_preview(self.root)
        self.assertEqual(target.read_text(), "my page")

    def test_portable_web_stages_the_same_files_without_an_sdk(self):
        site = self.root / "site"
        (site / "notices").mkdir(parents=True)
        self.write("assets/scripts/estação legal.lua", "-- local data")
        portable_content(self.root, site)
        self.assertEqual((site / "game.wasm").read_bytes(), b"binary")
        self.assertEqual((site / "notices/Emscripten.txt").read_bytes(), b"compiler terms")
        loader = (site / "content.js").read_text(encoding="utf-8")
        self.assertIn("game.wasm", loader)
        sizes = json.loads(re.search(r"const files = (.*);", loader)[1])
        page = create_preview(self.root).read_text(encoding="utf-8")
        bundle = json.loads(page.split('id="tato-bundle">', 1)[1].split("</script>", 1)[0])
        expected = {name: b64decode(value) for name, value in bundle["files"]}
        with (site / "content.data").open("rb") as data:
            self.assertEqual({name: data.read(size) for name, size in sizes}, expected)
            self.assertFalse(data.read())
        for no_build, configure in ((True, False), (False, True)):
            with self.assertRaisesRegex(ToolError, "portable"):
                web("Game", 1, no_build, configure, False, False, 8080, portable=True)

    def test_clear_errors_for_missing_tools_archive_and_custom_shell(self):
        with patch("tools.portable.shutil.which", return_value=None):
            with self.assertRaisesRegex(ToolError, "Node.js"), inspector(self.root):
                self.fail("Node is unavailable")
        self.write("web/index.html", "<html>custom host</html>")
        with self.assertRaisesRegex(ToolError, "web/index.html"):
            create_preview(self.root)
        self.write(ARCHIVE, "not the original build")
        with self.assertRaisesRegex(ToolError, "mismatch"):
            check_runtime(self.root)
        (self.root / ARCHIVE).unlink()
        with self.assertRaisesRegex(ToolError, "Missing"):
            check_runtime(self.root)

    @unittest.skipIf((ROOT / GAME).exists(), "A game may intentionally replace native code")
    def test_distributed_runtime_matches_engine_sources(self):
        check_runtime(ROOT)
        with ZipFile(ROOT / ARCHIVE) as archive:
            names = archive.namelist()
            self.assertNotIn(b"\r\n", archive.read("portable.js"))
            for name in ("LICENSE", "THIRD_PARTY.md"):
                self.assertEqual(archive.read(name), (ROOT / name).read_bytes().replace(b"\r\n", b"\n"))
            self.assertTrue({"portable.js", "portable.wasm", "LICENSE", "THIRD_PARTY.md",
                             "notices/Emscripten.txt"} <= set(names))
            self.assertTrue(all(name.startswith("notices/") or name in
                                ("portable.js", "portable.wasm", "LICENSE", "THIRD_PARTY.md") for name in names))
