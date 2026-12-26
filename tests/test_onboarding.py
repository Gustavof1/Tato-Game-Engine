"""Exercise the real design CLI in a small stand-in for an extracted template."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools.build import ROOT, ToolError
from tools.new_project import GAME, MANIFEST, STUDIO, blank_files, create, template_paths
from tools.workflow import project_status


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.template = Path(directory.name).resolve() / "Tato engine"
        self.game = self.template.parent / "My first game"
        skill = Path(STUDIO).parents[1]
        shutil.copytree(ROOT / skill, self.template / skill, ignore=shutil.ignore_patterns("__pycache__"))
        for name in [*blank_files(), "tools/tato.py", "AGENTS.md", "README.md", "CMakeLists.txt", "docs/DESIGN.md"]:
            file = self.template / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("original", encoding="utf-8")
        files = sorted(p.relative_to(self.template).as_posix() for p in self.template.rglob("*") if p.is_file())
        (self.template / MANIFEST).write_text("\n".join(files) + "\n", encoding="utf-8")
        (self.template / ".env").write_text("private", encoding="utf-8")
        self.plan = self.game / "design/plan.json"

    def start(self):
        pitch = self.template / "idea only.txt"
        pitch.write_text("A two-line pitch.\nGuio barcos. 🌙\n", encoding="utf-8-sig")
        create(self.template, self.game, True,
               ["--idea-file", str(pitch), "--title", "Faróis", "--language", "pt-BR"])

    def studio(self, *args):
        subprocess.run([sys.executable, str(self.game / STUDIO), *args], cwd=self.game,
                       capture_output=True, check=True)

    def test_zip_uses_only_named_files_and_can_resume_from_each_stage(self):
        self.start()
        self.assertTrue((self.game / GAME).is_file())
        self.assertFalse((self.game / ".env").exists())
        self.assertFalse((self.game / "idea only.txt").exists())
        plan = json.loads(self.plan.read_text(encoding="utf-8"))
        self.assertEqual(plan["idea"], "A two-line pitch.\nGuio barcos. 🌙")
        self.assertEqual(plan["language"], "pt-BR")
        self.assertEqual(project_status(self.game)["stage"], "draft")

        # A proposal alone grants no approval, even after it renders.
        plan.update(loop=["Ouvir", "Tocar"])
        plan["topics"] = plan["topics"][:1]
        plan["topics"][0].update(proposal="A", why="B", alternative="C", test="D")
        self.plan.write_text(json.dumps(plan), encoding="utf-8")
        self.assertEqual(project_status(self.game)["stage"], "render")
        self.studio("build")
        current = project_status(self.game)
        self.assertEqual(current["stage"], "review")
        self.assertEqual(current["needsAgreement"], ["vision"])
        self.assertNotIn("command", current)
        html = (self.game / "design/Game-Design.html").read_text(encoding="utf-8")
        review = json.loads(html.split('id="tato-feedback"', 1)[1].split(">", 1)[1].split("</script>", 1)[0])
        saved = self.game / "received.json"
        review.update(message="Try a clearer control.")
        saved.write_text(json.dumps(review), encoding="utf-8")
        self.studio("import", str(saved))
        self.assertEqual(project_status(self.game)["stage"], "revise")
        review.update(round=2, next="prototype", firstBuild="blocks", message="",
                      answers={"vision": {"decision": "agree", "note": ""}})
        saved.write_text(json.dumps(review), encoding="utf-8")
        self.studio("import", str(saved))
        self.assertEqual(project_status(self.game)["stage"], "prototype")
        (self.game / "assets/scripts/main.lua").write_text("-- changed", encoding="utf-8")
        self.assertEqual(project_status(self.game)["stage"], "replays")
        (self.game / "tests/playtests.json").write_text(
            '[{"name":"One move","ticks":1,"expect":{"ticks":1}}]', encoding="utf-8")
        self.assertEqual(project_status(self.game)["stage"], "playtest")
        plan["topics"][0]["proposal"] = "A different idea"
        self.plan.write_text(json.dumps(plan), encoding="utf-8")
        self.assertEqual(project_status(self.game)["stage"], "render")
        self.studio("build")
        self.assertEqual(project_status(self.game)["reopened"], ["vision"])
        self.assertEqual(project_status(self.game)["stage"], "review")

    def test_failed_start_can_retry_and_does_not_overwrite(self):
        with self.assertRaisesRegex(ToolError, "idea"):
            create(self.template, self.game, True, ["--title", "Game", "--idea", " "])
        self.assertFalse(self.game.exists())
        self.start()
        pitch = self.plan.read_bytes()
        with self.assertRaisesRegex(ToolError, "exists"):
            self.start()
        self.assertEqual(self.plan.read_bytes(), pitch)
        with self.assertRaisesRegex(ToolError, "already a game"):
            create(self.game, self.template.parent / "Nested", True)

    def test_bad_zip_paths_and_incomplete_downloads_leave_no_game(self):
        manifest = self.template / MANIFEST
        original = manifest.read_text()
        for name in ("../escape", "/absolute", ".env", "design/hidden.json", "missing.txt", "bad\\name"):
            manifest.write_text(original + name + "\n")
            with self.subTest(name=name), self.assertRaises(ToolError):
                self.start()
            self.assertFalse(self.game.exists())
        self.assertFalse((self.template.parent / "escape").exists())

    def test_release_allowlist_includes_tools_and_excludes_the_site(self):
        paths = template_paths(ROOT)
        self.assertEqual(paths, sorted(set(paths)))
        self.assertTrue({MANIFEST, STUDIO, "tools/tato.py", "runtime/tato-web.zip", "web/preview.js"} <= set(paths))
        self.assertFalse(any(path.startswith(("website/", "design/", "out/", "dist/")) for path in paths))
