"""Exercise each starter in a disposable game without touching its author's files."""

import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from tools.build import ROOT, ToolError
from tools.kits import KITS, activate
from tools.new_project import blank_files
from tools.playtest import cases, play, report
from tools.web import controls
from tools.workflow import game_progress


def empty_game(root):
    for name, content in blank_files().items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    shutil.copytree(ROOT / "tools/kits", root / "tools/kits")
    shutil.copytree(ROOT / "assets/scripts/tato", root / "assets/scripts/tato")
    shutil.copytree(ROOT / "shaders", root / "shaders")


class KitTests(unittest.TestCase):
    def test_all_modes_work_in_an_untouched_blank(self):
        for name in KITS:
            with self.subTest(kit=name), TemporaryDirectory() as temp:
                root = Path(temp).resolve()
                empty_game(root)
                brief = root / "docs/PROJECT.md"
                brief.write_text("Agreed pitch", encoding="utf-8")
                activate(root, name)
                self.assertEqual(game_progress(root), (name, False))
                self.assertEqual(brief.read_text(encoding="utf-8"), "Agreed pitch")
                self.assertIn("move", controls(root / "web/controls.json"))
                self.assertEqual(len(cases(root)), 3)
                with self.assertRaises(ToolError):
                    activate(root, name)
                if "TATO_TEST_EXE" in os.environ:
                    exe = Path(os.environ["TATO_TEST_EXE"]).resolve()
                    report(root, exe, "--inspect")
                    for test in cases(root):
                        play(root, exe, test)
                    if os.environ.get("TATO_TEST_GRAPHICS") == "1":
                        report(root, exe, "--capture", "assets/scene.json", "12")

    def test_manual_edits_stop_activation_before_first_write(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            empty_game(root)
            (root / "tests/kit-reset.json").write_text("my replay")
            with self.assertRaisesRegex(ToolError, "kit-reset"):
                activate(root, "top-down")
            self.assertEqual(json.loads((root / "assets/scene.json").read_text())["entities"], [])
            self.assertEqual((root / "tests/kit-reset.json").read_text(), "my replay")
