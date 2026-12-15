"""Exercise local template export independently of the working Git repository."""

from io import BytesIO
import json
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools.build import ToolError
from tools.new_project import blank_files, create
from tools.playtest import cases


class NewProjectTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Template"
        (self.root / ".git").mkdir(parents=True)
        (self.root / ".env").write_text("ignored", encoding="utf-8")
        self.target = self.root.parent / "My Game"
        archive = BytesIO()
        with ZipFile(archive, "w") as files:
            for name in {"AGENTS.md", "CMakeLists.txt", "tools/tato.py", "assets/scripts/tato/ui.lua", "README.md",
                         "docs/DESIGN.md", ".agents/skills/tato-game-engine/scripts/tato_design.py",
                         *blank_files()}:
                files.writestr(name, "original")
        self.result = CompletedProcess([], 0, archive.getvalue(), b"")

    def test_preview_uses_only_committed_source(self):
        with patch("tools.new_project.subprocess.run", return_value=self.result) as export:
            create(self.root, self.target, False)
        export.assert_called_once_with(["git", "archive", "--format=zip", "HEAD"],
                                       cwd=self.root.resolve(), capture_output=True)
        self.assertEqual((self.target / "assets/scene.json").read_text(), "original")
        self.assertFalse((self.target / ".git").exists())
        self.assertFalse((self.target / ".env").exists())
        self.assertIn("already the game folder", (self.target / "README.md").read_text(encoding="utf-8"))
        self.assertIn("status", (self.target / "README.md").read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ToolError, "already a game"):
            create(self.target, self.root.parent / "Second", True)

    def test_blank_keeps_modules_and_replaces_preview_tests(self):
        with patch("tools.new_project.subprocess.run", return_value=self.result):
            create(self.root, self.target, True)
        scene = json.loads((self.target / "assets/scene.json").read_text())
        self.assertEqual(scene["entities"], [])
        self.assertTrue((self.target / scene["script"]).is_file())
        self.assertEqual((self.target / "assets/scripts/tato/ui.lua").read_text(), "original")
        self.assertEqual(cases(self.target)[0]["expect"], {"ticks": 120})
        brief = (self.target / "docs/PROJECT.md").read_text(encoding="utf-8")
        self.assertIn("**Phase** — Design", brief)
        self.assertIn("DESIGN.md", brief)
        self.assertTrue((self.target / ".agents/skills/tato-game-engine/scripts/tato_design.py").is_file())

    def test_refuse_existing_or_nested_directories(self):
        self.target.mkdir()
        for path in (self.root / "nested", self.target, self.root):
            with self.subTest(target=path), self.assertRaises(ToolError):
                create(self.root, path, False)
        self.assertEqual(list(self.target.iterdir()), [])
