"""Feedback should be concise, portable and dependable before any C++ build."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import tarfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import build, tato
from tools.playtest import cases, compare, play
from tools.project_json import load_json


class ToolTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / "tests/playtests.json"
        self.file.parent.mkdir()

    def test_context_lookup_matches_every_declared_function(self):
        context = tato.project_context()
        for signature in context["bindings"] + context["callbacks"]:
            name = signature.partition("(")[0]
            lookup = tato.project_context(name)
            self.assertEqual(lookup["signature"].removeprefix("tato."), signature)
            self.assertTrue(lookup["notes"], name)
        self.assertEqual(tato.project_context("tato.raycast"), tato.project_context("raycast"))
        with self.assertRaisesRegex(build.ToolError, "Unknown Lua function"):
            tato.project_context("missing_function")

    def test_windows_jobs_apply_to_the_compilers_across_projects(self):
        for preset in ("windows", "linux"):
            with self.subTest(preset=preset), patch.object(build, "ROOT", self.root), \
                    patch.object(build, "PRESET", preset), patch.object(build, "configure_key", return_value="key"), \
                    patch.object(build, "find_cmake", return_value="cmake"), patch.object(build, "executable"), \
                    patch.object(build, "logged") as run:
                (self.root / ("build-" + preset)).mkdir()
                build.build(2)
                command = run.call_args.args[0]
                self.assertEqual(command[command.index("--parallel") + 1], "2")
                if preset == "windows":
                    self.assertIn("/p:UseMultiToolTask=true", command)
                    self.assertIn("/p:EnforceProcessCountAcrossBuilds=true", command)
                    self.assertIn("/p:CL_MPCount=2", command)
                else:
                    self.assertFalse(any(option.startswith("/p:") for option in command))

    def test_json_rejects_lost_fields_and_nonfinite_numbers(self):
        for text in ['{"a":{"b":true,"b":false}}', '[NaN]', '[Infinity]', '[-Infinity]', '[1e9999]']:
            self.file.write_text(text, encoding="utf-8")
            with self.subTest(text=text), self.assertRaises(ValueError):
                load_json(self.file)
        self.file.write_text('[1.5, true]', encoding="utf-8-sig")
        self.assertEqual(load_json(self.file), [1.5, True])

    def test_only_expected_fields_checked_with_numeric_tolerance(self):
        compare({"point": [1, 2]}, {"point": [1.005, 1.995], "name": "unused"}, 0.01)
        for expected, actual in [(True, 1), (0, False), ([1], [1, 2]), (1, 1.05), ("true", True)]:
            with self.subTest(expected=expected), self.assertRaisesRegex(ValueError, r"state\.ready"):
                compare({"state": {"ready": expected}}, {"state": {"ready": actual}}, 0.01)
        with self.assertRaisesRegex(ValueError, r"state\.turn missing"):
            compare({"state": {"turn": 3}}, {"state": {}}, 0)

    def test_cases_reject_typos_invalid_types_and_duplicates(self):
        self.assertEqual(cases(self.root), [])
        valid = {"name": "startup", "ticks": 0, "expect": {"ticks": 0}}
        self.file.write_text(json.dumps([valid]), encoding="utf-8")
        self.assertEqual(cases(self.root), [valid])
        invalid = [[], [valid, valid]]
        for override in ({"name": " "}, {"ticks": True}, {"ticks": 36001}, {"tolerance": -1},
                         {"input": 3}, {"scene": ""}, {"expect": {}}, {"inpt": "trace.json"}):
            invalid.append([{**valid, **override}])
        for tests in invalid:
            self.file.write_text(json.dumps(tests), encoding="utf-8")
            with self.subTest(tests=tests), self.assertRaises(ValueError):
                cases(self.root)

    def test_early_transition_requires_an_explicit_expectation(self):
        case = {"name": "transition", "ticks": 20, "expect": {"ticks": 3}}
        snapshot = {"ticks": 3, "quit": False, "nextScene": "assets/next.json"}
        with patch("tools.playtest.report", return_value=snapshot):
            with self.assertRaisesRegex(ValueError, "nextScene"):
                play(self.root, Path("unused"), case)
            case["expect"]["nextScene"] = "assets/next.json"
            play(self.root, Path("unused"), case)

    def test_no_build_resolves_custom_name_without_running_cmake(self):
        folder = self.root / "build-linux"
        exe = folder / "bin/Release/Custom"
        exe.parent.mkdir(parents=True)
        (folder / "CMakeCache.txt").write_text("TATO_APP_NAME:STRING=Custom\n", encoding="utf-8")
        with patch.object(build, "ROOT", self.root), patch.object(build, "PRESET", "linux"), \
                patch.object(build, "find_cmake", side_effect=AssertionError("unexpected CMake")):
            with self.assertRaisesRegex(build.ToolError, "build command first"):
                build.development(1, no_build=True)
            exe.touch()
            self.assertEqual(build.development(1, no_build=True), exe)

    def test_archives_keep_the_game_folder_and_refuse_overwrite(self):
        folder = self.root / "Game"
        (folder / "assets").mkdir(parents=True)
        (folder / "assets/scene.json").write_text("{}", encoding="utf-8")
        (folder / "Game").write_bytes(b"test executable")
        with patch.object(tato, "PRESET", "windows"):
            with ZipFile(tato.archive_runtime(folder)) as archive:
                self.assertEqual(archive.read("Game/assets/scene.json"), b"{}")
                self.assertEqual(archive.read("Game/Game"), b"test executable")
            with self.assertRaises(FileExistsError):
                tato.archive_runtime(folder)
        with patch.object(tato, "PRESET", "linux"):
            with tarfile.open(tato.archive_runtime(folder)) as archive:
                self.assertEqual(archive.getmember("Game/assets/scene.json").size, 2)
                self.assertTrue(archive.getmember("Game/Game").isfile())
            with self.assertRaises(FileExistsError):
                tato.archive_runtime(folder)

    def test_packages_never_replace_an_existing_directory(self):
        with patch.object(tato, "ROOT", self.root), patch.object(tato, "PRESET", "linux"), \
                patch.object(tato, "build", side_effect=AssertionError("unexpected build")):
            folder = self.root / "dist/linux/Existing"
            folder.mkdir(parents=True)
            for name in ("Existing", "../Unsafe", "COM1", "dir/name", "nul", "MyGame.exe"):
                with self.subTest(name=name), self.assertRaises(build.ToolError):
                    tato.package(name, 1)
