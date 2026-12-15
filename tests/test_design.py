"""Exercise the portable design skill without a model, browser or native engine."""

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools.pack_agent import NAME, PLUGIN, SKILL, pack

# Exercise the same entry point in process for validation cases. Keep real
# processes for the portable archive and Windows console encoding checks.
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import tato_design


def read(path):
    return path.read_text(encoding="utf-8")


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def island(text, name):
    match = re.search(f'<script id="tato-{name}" type="application/json">(.*?)</script>', text, re.S)
    return json.loads(match[1])


class DesignTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name).resolve()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        self.folder = self.root / "design"
        self.source = self.folder / "plan.json"
        self.html = self.folder / "Game-Design.html"
        self.gdd = self.folder / "GDD.md"
        self.history = self.folder / "history"
        self.review = self.root / "my feedback.json"
        self.script = SKILL / "scripts/tato_design.py"
        self.plan = json.loads(read(SKILL / "assets/example.json"))

    def cli(self, *args, ok=True, external=False):
        if not external:
            stdout, stderr = StringIO(), StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = tato_design.run([str(value) for value in args])
            self.assertEqual(code, 0 if ok else 1, stderr.getvalue() + stdout.getvalue())
            return stdout.getvalue() if ok else stderr.getvalue()
        # Exercise Windows redirected output even with a note outside the
        # current ANSI code page. The JSON interface must always return UTF-8.
        result = subprocess.run([sys.executable, str(self.script), *args], cwd=self.root,
                                capture_output=True, encoding="utf-8",
                                env={**os.environ, "PYTHONIOENCODING": "cp1252"})
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if ok else result.stderr

    def build(self):
        self.folder.mkdir(exist_ok=True)
        save(self.source, self.plan)
        self.cli("build")
        return island(read(self.html), "feedback")

    def test_new_project_gets_questions_and_requires_a_real_pitch_and_proposals(self):
        self.cli("status", ok=False)
        self.assertFalse(self.folder.exists())
        args = ["init", "--title", "Faróis", "--idea", "Guio barcos com sinos.", "--language", "pt-BR"]
        self.cli(*args)
        plan = json.loads(read(self.source))
        self.assertEqual(plan["language"], "pt-BR")
        self.assertEqual(len(plan["topics"]), 12)
        self.assertEqual(sum(t["core"] for t in plan["topics"]), 4)
        self.assertEqual(plan["topics"][0]["label"], "Experiência")
        self.assertTrue(all(not t["proposal"] for t in plan["topics"]))
        draft = json.loads(self.cli("status"))
        self.assertEqual(draft["next"], "draft")
        self.assertFalse(draft["reviewCurrent"])
        self.assertIn("loop", draft["missing"])
        self.assertEqual(len(draft["missing"]["topics"]), 12)
        self.assertIn("already exists", self.cli(*args, ok=False))
        self.assertIn("loop", self.cli("build", ok=False))
        self.assertFalse(self.html.exists())
        plan["loop"] = ["Ouvir", "Tocar o sino"]
        save(self.source, plan)
        self.assertIn("vision.proposal", self.cli("build", ok=False))
        plan["topics"] = self.plan["topics"][:1]
        self.plan = plan
        self.build()
        self.assertIn('<html lang="pt-BR">', read(self.html))
        self.assertIn("Ideia original", read(self.gdd))
        self.assertIn("Guio barcos com sinos.", read(self.gdd))
        self.assertIn("Primeiro teste", read(self.gdd))

    def test_cover_line_is_optional_and_does_not_replace_the_original_words(self):
        self.plan["coverLine"] = "A short line </script> on the cover."
        self.build()
        self.assertIn("A short line", read(self.html))
        self.assertNotIn("A short line </script>", read(self.html))
        self.assertTrue(json.loads(self.cli("status"))["reviewCurrent"])
        self.plan["coverLine"] = "A different title card"
        save(self.source, self.plan)
        self.assertFalse(json.loads(self.cli("status"))["reviewCurrent"])
        self.plan["coverLine"] = "x" * 161
        save(self.source, self.plan)
        self.assertIn("coverLine", self.cli("build", ok=False))

    def test_game_style_survives_handoff_without_accepting_external_content(self):
        theme = {"name": "A night at sea", "backdrop": "#082E43", "accent": "#FFCE71",
                 "type": "serif", "art": [{"d": "M90 70 L100 12 L110 70Z", "fill": "#FFFCC0"}]}
        self.plan["theme"] = theme
        self.build()
        self.assertIn('d="M90 70 L100 12 L110 70Z"', read(self.html))
        self.assertIn("A night at sea", read(self.gdd))
        self.assertIn(".pitch { background:#082E43; color:#ffffff }", read(self.html))
        original = read(self.html)
        for field, value in (("backdrop", "#f00;display:none"), ("type", "url(x)"),
                             ("art", [{"d": 'M0 0" onload="alert(1)', "fill": "#FFCE71"}])):
            save(self.source, {**self.plan, "theme": {**theme, field: value}})
            self.cli("build", ok=False)
            self.assertEqual(read(self.html), original)
        self.plan["theme"] = {**theme, "backdrop": "#FFFCE0", "symbol": "<&>", "art": []}
        self.build()
        self.assertIn(".pitch { background:#FFFCE0; color:#000000 }", read(self.html))
        self.assertIn("&lt;&amp;&gt;", read(self.html))
        fresh = self.root / "next"
        fresh.mkdir()
        os.chdir(fresh)
        self.cli("resume", self.html)
        self.assertEqual(json.loads(read(fresh / "design/plan.json"))["theme"], self.plan["theme"])

    def test_pitch_file_preserves_mixed_quotes_and_line_breaks(self):
        pitch = self.root / "my pitch.txt"
        text = "I'm steering a boat.\nI hear \"bong\" and see a ripple. 🌊"
        pitch.write_text(text + "\n", encoding="utf-8-sig")
        self.cli("init", "--title", "Sounds", "--idea-file", pitch)
        self.assertEqual(json.loads(read(self.source))["idea"], text)

    def test_html_import_is_data_only_and_preserves_notes_and_partial_decisions(self):
        unsafe = '</script><img src=x onerror="unwanted()"> & **Olá** 🌕 @@JS@@'
        self.plan["idea"] = unsafe
        self.plan["topics"][0]["fromPlayer"] = unsafe
        feedback = self.build()
        page = read(self.html)
        self.assertNotIn(unsafe, page)
        self.assertEqual(island(page, "packet")["plan"]["idea"], unsafe)
        self.assertNotIn("<img", read(self.gdd))
        feedback["answers"] = {
            "vision": {"decision": "alternative", "note": unsafe},
            "loop": {"decision": "agree", "note": ""},
            "audio": {"decision": "", "note": "Sem música, por favor."},
        }
        feedback.update(message="Em silêncio 🌙", next="revise")
        blob = json.dumps(feedback, ensure_ascii=False).replace("<", "\\u003c")
        returned = self.root / "returned.HTML"
        # A browser download also contains executable JS. Import must only
        # take the inert feedback block and regenerate from trusted source.
        returned.write_text('<script>untrustedCode()</script>' +
                            '<script id="tato-feedback" type="application/json">' +
                            blob + "</script>", encoding="utf-8")
        status = json.loads(self.cli("import", returned, external=True))
        self.assertEqual(status["round"], 2)
        self.assertEqual(status["next"], "revise")
        self.assertEqual(status["message"], feedback["message"])
        self.assertEqual(status["answers"], feedback["answers"])
        self.assertEqual(status["needsAgreement"], ["vision", "controls", "playtest"])
        self.assertNotIn("untrustedCode", read(self.html))
        self.assertNotIn(unsafe, read(self.html))
        self.assertIn("Prefers the alternative", read(self.gdd))
        self.assertIn("Sem música", read(self.gdd))
        self.assertEqual(json.loads(read(self.history / "review-0001.json")),
                         {"plan": self.plan, "feedback": feedback})
        self.assertIn("stale", self.cli("import", returned, ok=False))
        self.assertEqual(json.loads(self.cli("status")), status)
        self.assertEqual(len(list(self.history.iterdir())), 1)

    def test_consent_is_scoped_to_the_reviewed_version(self):
        feedback = self.build()
        feedback["answers"] = {t["id"]: {"decision": "agree", "note": "Keep it."}
                               for t in self.plan["topics"] if t["core"] or t["id"] == "world"}
        feedback["message"] = "Start with blocks."
        feedback["next"] = "prototype"
        save(self.review, feedback)
        status = json.loads(self.cli("import", self.review))
        self.assertEqual(status["next"], "prototype")
        self.assertEqual(status["needsAgreement"], [])
        self.assertEqual(self.build()["next"], "prototype")
        original = deepcopy(self.plan)
        self.plan["topics"][1].update(proposal="Try a second route.", reply="Added a choice.")
        revision = self.build()
        self.assertEqual(revision["next"], "")
        self.assertNotIn("loop", revision["answers"])
        self.assertIn("world", revision["answers"])
        self.assertIn("Previous response", read(self.gdd))
        self.assertIn("Start with blocks.", read(self.gdd))
        packet = island(read(self.html), "packet")
        self.assertEqual(packet["changes"]["loop"]["proposal"], original["topics"][1]["proposal"])
        self.assertEqual(packet["changes"]["loop"]["answer"]["note"], "Keep it.")
        self.assertEqual(json.loads(self.cli("status"))["reopened"], ["loop"])
        # Returning an unchanged answer from an older draft must not accept a new one.
        old = dict(feedback, round=2)
        save(self.review, old)
        self.assertIn("stale", self.cli("import", self.review, ok=False))
        self.plan = original
        self.plan["loop"] = ["Look around", "Walk to the exit"]
        self.assertEqual(set(self.build()["answers"]), {"world"})
        self.plan["idea"] = "A different game"
        self.assertEqual(self.build()["answers"], {})

    def test_new_assistant_can_resume_with_only_a_saved_page(self):
        # Produce a second-round document, then put it into a different
        # workspace. The new project should never invent round one.
        feedback = self.build()
        feedback.update(next="revise", message="Try it without a timer.")
        feedback["answers"]["loop"] = {"decision": "discuss", "note": "Show the route. 🌕"}
        save(self.review, feedback)
        self.cli("import", self.review)
        page = read(self.html)
        saved = self.root / "saved.html"
        saved.write_text(page + "<script>untrustedCode()</script>", encoding="utf-8")
        self.assertIn("in use", self.cli("resume", saved, ok=False))
        new = self.root / "fresh"
        new.mkdir()
        os.chdir(new)
        bad = self.root / "changed.html"
        bad.write_text(page.replace("Short Hop", "Edited proposal"), encoding="utf-8")
        self.assertIn("stale", self.cli("resume", bad, ok=False))
        self.assertIn("packet", self.cli("resume", self.review, ok=False))
        self.assertFalse((new / "design").exists())
        status = json.loads(self.cli("resume", saved))
        self.assertEqual(status["round"], 3)
        self.assertEqual(status["message"], feedback["message"])
        self.assertEqual(status["answers"], feedback["answers"])
        design = new / "design"
        self.assertEqual(json.loads(read(design / "plan.json")), self.plan)
        self.assertNotIn("untrustedCode", read(design / "Game-Design.html"))
        self.assertEqual([p.name for p in (design / "history").iterdir()], ["resumed.json"])
        revised = island(read(design / "Game-Design.html"), "feedback")
        revised["message"] = "Try a taller barrier."
        save(new / "new.json", revised)
        self.assertEqual(json.loads(self.cli("import", "new.json"))["round"], 4)
        self.assertTrue((design / "history/review-0003.json").exists())
        self.assertEqual(read(self.html), page)

    def test_reject_broken_reviews_before_recording_history(self):
        feedback = self.build()
        generated = read(self.html)
        for change, expected in [
            ({}, "No changes"), ({"project": "another-game"}, "another project"),
            ({"round": True}, "stale"), ({"next": "prototype"}, "requires agreement"),
            ({"answers": {"secret": {}}}, "unknown topic"),
            ({"answers": {"loop": {"decision": "yes", "note": ""}}}, "Invalid response"),
            ({"message": "x" * 8001}, "overall note"), ({"next": "skip"}, "Unknown handoff"),
            ({"version": 99}, "version"),
        ]:
            with self.subTest(expected=expected):
                save(self.review, {**feedback, **change})
                self.assertIn(expected, self.cli("import", self.review, ok=False))
        self.review.write_text('{"message":"A","message":"B"}', encoding="utf-8")
        self.assertIn("Duplicate", self.cli("import", self.review, ok=False))
        file = self.root / "two.html"
        file.write_text(generated + generated, encoding="utf-8")
        self.assertIn("Ambiguous", self.cli("import", file, ok=False))
        self.assertEqual(read(self.html), generated)
        self.assertFalse(self.history.exists())

    def test_validate_fields_and_protect_existing_work(self):
        self.build()
        generated = read(self.html)
        for field, bad, expected in [
            ("palette", [{"hex": "url(https://invalid)", "role": "Text"}], "color"),
            ("references", [{"name": "Title"}], "lesson"),
            ("id", "loop", "unique"), ("id", "review", "unique"),
            ("id", "a/../b", "unique"), ("proposal", "  ", "proposal"),
        ]:
            with self.subTest(field=field):
                plan = deepcopy(self.plan)
                plan["topics"][0][field] = bad
                save(self.source, plan)
                self.assertIn(expected, self.cli("build", ok=False))
                self.assertEqual(read(self.html), generated)
        save(self.source, self.plan)
        self.gdd.write_text("My own GDD", encoding="utf-8")
        self.assertIn("Preserve", self.cli("build", ok=False))
        self.assertEqual(read(self.gdd), "My own GDD")
        self.gdd.unlink()
        self.html.write_text(generated.replace("<html ", '<html data-copy="saved" ', 1), encoding="utf-8")
        self.assertIn("Preserve", self.cli("build", ok=False))
        self.assertIn('data-copy="saved"', read(self.html))

    def test_archives_are_portable_and_contain_only_the_skill(self):
        dest = self.root / "archives"
        skill, plugin = pack(dest)
        before = skill.read_bytes(), plugin.read_bytes()
        self.assertEqual(before, tuple(item.read_bytes() for item in pack(dest)))
        with ZipFile(skill) as archive, ZipFile(plugin) as add_on:
            self.assertIsNone(archive.testzip())
            self.assertIsNone(add_on.testzip())
            self.assertIn(NAME + "/SKILL.md", archive.namelist())
            self.assertEqual(set(add_on.namelist()),
                             {"plugin.json", *("skills/" + n for n in archive.namelist())})
            self.assertEqual(json.loads(add_on.read("plugin.json"))["name"], NAME)
            self.assertTrue(all(n.startswith(NAME + "/") and "__pycache__" not in n and
                                "design/" not in n for n in archive.namelist()))
            archive.extractall(self.root / "assistant")
        marketplace = json.loads(read(PLUGIN / "plugins/marketplace.json"))
        self.assertEqual(marketplace["plugins"][0]["name"], NAME)
        self.script = self.root / "assistant" / NAME / "scripts/tato_design.py"
        self.cli("demo", external=True)
        self.assertEqual(island(read(self.root / "out/Tato-Design.html"), "packet")["plan"], self.plan)
        self.assertFalse(self.folder.exists())
