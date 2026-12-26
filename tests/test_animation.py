"""Disposable Aseprite-style exports and a real Tato playback check."""

from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import animation
from tools.build import ToolError
from tools.playtest import report


class AnimationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "assets").mkdir()
        self.export = self.root / "hero.json"
        self.png = self.root / "hero.png"
        # Exported poses occupy different rectangles in their original 3 × 2 canvases.
        self.frames = [{"duration": ms, "rotated": False, "trimmed": True,
                        "frame": {"x": i, "y": 0, "w": 1, "h": 1},
                        "spriteSourceSize": {"x": 2 - i, "y": 1, "w": 1, "h": 1},
                        "sourceSize": {"w": 3, "h": 2}} for i, ms in enumerate([40, 80, 30])]
        self.tags = [{"name": "Run", "from": 0, "to": 2},
                     {"name": "Land", "from": 1, "to": 2, "direction": "reverse", "repeat": "2"}]
        self.data = {"frames": self.frames, "meta": {"image": self.png.name,
                                                    "size": {"w": 3, "h": 1}, "frameTags": self.tags}}

    def cli(self, name="hero"):
        self.export.write_text(json.dumps(self.data), encoding="utf-8")
        out = StringIO()
        with patch.object(animation, "ROOT", self.root), redirect_stdout(out):
            self.assertEqual(animation.main(["hero.json", name]), 0)
        return json.loads(out.getvalue())

    def test_hash_order_direction_and_unequal_holds(self):
        self.data["frames"] = dict(zip(["1", "2", "10"], self.frames))
        self.tags.extend([{"name": "Swing", "from": 0, "to": 2, "direction": "pingpong"},
                          {"name": "Back", "from": 0, "to": 2, "direction": "pingpong_reverse"},
                          {"name": "Blink", "from": 1, "to": 1, "direction": "pingpong"}])
        clips = animation.timeline(self.data)[1]
        self.assertEqual(clips["Run"], {"frames": [1, 2, 3], "ends": [40, 120, 150], "cycles": 0})
        self.assertEqual(clips["Land"], {"frames": [3, 2], "ends": [30, 110], "cycles": 2})
        self.assertEqual(clips["Swing"]["frames"], [1, 2, 3, 2])
        self.assertEqual(clips["Back"]["frames"], [3, 2, 1, 2])
        self.assertEqual(clips["Blink"]["frames"], [2])
        self.tags.clear()
        self.assertEqual(animation.timeline(self.data)[1]["default"], clips["Run"])

    def test_invalid_data_and_existing_files_are_never_published(self):
        for fields in ({"direction": "sideways"}, {"name": "Land"}, {"from": -1}, {"to": 3},
                       {"from": False}, {"repeat": "-2"}, {"direction": "pingpong", "repeat": 1}):
            with self.subTest(fields=fields), patch.dict(self.tags[0], fields), self.assertRaises(ToolError):
                self.cli()
        with patch.dict(self.frames[2], duration=0), self.assertRaisesRegex(ToolError, "duration"):
            self.cli()
        for file in ("../hero.png", "C:\\hero.png", "sheet/hero.png", "hero.jpg"):
            with patch.dict(self.data["meta"], image=file), self.assertRaisesRegex(ToolError, "beside"):
                self.cli()
        for name in ("hero.lua", "../hero", "con", "hero/run", "com1"):
            with self.subTest(name=name), self.assertRaisesRegex(ToolError, "identifier"):
                self.cli(name)
        lua = self.root / "assets/scripts/animations/hero.lua"
        lua.parent.mkdir(parents=True)
        lua.write_bytes(b"mine")
        with self.assertRaisesRegex(ToolError, "Already exists"):
            self.cli()
        self.assertEqual(lua.read_bytes(), b"mine")
        self.assertFalse((self.root / "assets/images/hero.png").exists())

    def test_restore_pivots_and_optional_pillow(self):
        self.png.touch()
        try:
            from PIL import Image
        except (ImportError, OSError):
            with self.assertRaisesRegex(ToolError, "Pillow"):
                self.cli()
            return
        pixels = [(i * 61, 17, 255, 45 * (i + 1)) for i in range(3)]
        sheet = Image.new("RGBA", (3, 1))
        sheet.putdata(pixels)
        sheet.save(self.png)
        for fields in ({"rotated": True}, {"frame": {"x": 3, "y": 0, "w": 1, "h": 1}},
                       {"sourceSize": {"w": 2, "h": 2}}):
            with patch.dict(self.frames[-1], fields), self.assertRaises(ToolError):
                self.cli()
        # A failure while creating the module must also remove the new sheet.
        with patch.object(animation, "module", side_effect=OSError("write failed")), self.assertRaises(OSError):
            self.cli()
        result = self.cli()
        self.assertEqual(result["clips"]["Run"], {"durationMs": 150, "cycles": 0})
        self.assertEqual(result["module"], "animations.hero")
        self.assertEqual(result["visual"]["sheet"]["fps"], 0)
        columns = result["visual"]["sheet"]["columns"]
        with Image.open(self.root / result["file"]) as image:
            for i in range(3):
                x, y = i % columns * 3, i // columns * 2
                self.assertEqual(image.getpixel((x + 2 - i, y + 1)), pixels[i])
                self.assertEqual(image.getpixel((x, y)), (0, 0, 0, 0))
        with self.assertRaisesRegex(ToolError, "Already exists"):
            self.cli()
        self.frames[0]["duration"] = 12
        self.assertIn("60 Hz", self.cli("short")["warning"])

    @unittest.skipUnless(os.environ.get("TATO_TEST_EXE"), "run via tools/tato.py test")
    def test_generated_player_in_runtime(self):
        # Exercise actual Lua module loading and one-based frame selection.
        # This test intentionally works without the optional image converter.
        self.tags.append({"name": 'Lua "tag" \\ céu', "from": 2, "to": 2})
        clips = animation.timeline(self.data)[1]
        folder = self.root / "assets/scripts/animations"
        folder.mkdir(parents=True)
        (folder / "hero.lua").write_text(animation.module(clips), encoding="utf-8")
        (folder.parent / "main.lua").write_text(r'''
            local hero = require("animations.hero")
            local tick = 0
            function start()
                assert(hero.frame([[Lua "tag" \ céu]], 0) == 3)
                local index, done = hero.frame("Land", 13)
                assert(index == 2 and not done)
                index, done = hero.frame("Land", 14)
                assert(index == 2 and done)
                index, done = hero.frame("Run", 9, true)
                assert(index == 3 and done)
            end
            function update()
                local index = hero.frame("Run", tick)
                local cycle = tick % 9
                assert(index == (cycle < 3 and 1 or cycle < 8 and 2 or 3))
                tato.set_frame("hero", index)
                tick = tick + 1
            end
            function snapshot() return {tick=tick} end
        ''', encoding="utf-8")
        scene = {"script": "assets/scripts/main.lua", "entities": [
            {"name": "hero", "visual": {"shape": "sprite", "texture": "assets/hero.png",
                                        "sheet": {"columns": 3, "rows": 1, "fps": 0}}}]}
        (self.root / "assets/scene.json").write_text(json.dumps(scene), encoding="utf-8")
        (self.root / "assets/hero.png").touch()
        result = report(self.root, Path(os.environ["TATO_TEST_EXE"]).resolve(), "--simulate", "600")
        self.assertEqual(result["state"]["tick"], 600)
