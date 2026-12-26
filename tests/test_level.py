"""Play the actual generated scene in a disposable game when an engine is available."""

import json
import os
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory
import unittest
import zlib

from tools.build import ROOT, ToolError
from tools.level import convert, parse, rectangles
from tools.playtest import report


def tiled():
    return {"type": "map", "orientation": "orthogonal", "infinite": False,
            "width": 6, "height": 4, "tilewidth": 16, "tileheight": 16,
            "layers": [
                {"type": "tilelayer", "name": "Solids", "width": 6, "height": 4,
                 "data": [0, 0, 1, 1, 0, 0,
                          0, 0, 1, 0x80000001, 0, 0,
                          0, 0, 0, 0, 0, 0,
                          0, 1, 0, 0, 0, 0]},
                {"type": "objectgroup", "name": "Markers", "objects": [
                    {"point": True, "name": "spawn", "x": 8, "y": 24},
                    {"point": True, "name": "goal", "x": 88, "y": 24}]}],
            "tilesets": [{"firstgid": 1, "source": "never-opened.tsj"}]}


def png(w, h):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    rows = (b"\0" + b"\x30\x55\x77" * w) * h
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


class LevelTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "assets").mkdir()
        self.source = self.root / "map.tmj"
        self.source.write_text(json.dumps(tiled()), encoding="utf-8")
        self.output = Path("assets/levels/room.json")

    def load_scene(self, **options):
        result = convert(self.root, self.source, self.output, **options)
        self.assertEqual((result["steps"], result["walls"]), (7, 2))
        scene = json.loads((self.root / self.output).read_text(encoding="utf-8"))
        self.assertTrue((self.root / scene["script"]).is_file())
        return {item["name"]: item for item in scene["entities"]}

    def test_walls_and_marker_coordinates(self):
        items = self.load_scene()
        self.assertEqual(items["wall_2_0"]["position"], [3, 3, 0])
        self.assertEqual(items["wall_2_0"]["scale"], [2, 2, 1])
        self.assertEqual(items["wall_1_3"]["position"], [1.5, 0.5, 0])
        self.assertEqual(items["player"]["position"][:2], [0.5, 2.5])
        self.assertTrue(items["goal"]["collider"]["sensor"])
        self.assertEqual(items["player"]["body"], "dynamic")
        self.assertNotIn("texture", items["board"]["visual"])
        self.assertFalse((self.root / "assets/scene.json").exists())

    def test_optional_map_art_and_custom_layer(self):
        data = tiled()
        data["layers"][0]["name"] = "Barriers"
        self.source.write_text(json.dumps(data), encoding="utf-8")
        art = Path("assets/board.png")
        (self.root / art).write_bytes(png(96, 63))
        with self.assertRaisesRegex(ToolError, "96 x 64"):
            self.load_scene(art=art, solids="Barriers")
        (self.root / art).write_bytes(png(96, 64))
        items = self.load_scene(art=art, solids="Barriers")
        self.assertEqual(items["board"]["visual"]["texture"], "assets/board.png")
        self.assertNotIn("visual", items["wall_2_0"])
        self.assertEqual(items["wall_2_0"]["body"], "static")

    def test_refuses_ambiguous_inputs_and_unreachable_goals(self):
        for change, error in [
                (lambda m: m.update(infinite=True), "finite"),
                (lambda m: m.update(orientation="isometric"), "orthogonal"),
                (lambda m: m.update(tileheight=8), "square"),
                (lambda m: m["layers"][0].update(offsetx=8), "offset"),
                (lambda m: m["layers"][0].update(data="abc"), "CSV"),
                (lambda m: m["layers"][0]["data"].pop(), "CSV"),
                (lambda m: m["layers"][0]["data"].__setitem__(8, True), "CSV"),
                (lambda m: m["layers"].append(m["layers"][0]), "top-level"),
                (lambda m: m["layers"][1]["objects"][0].update(point=False), "point"),
                (lambda m: m["layers"][1]["objects"][0].update(x=96), "inside"),
                (lambda m: m["layers"][1]["objects"][0].update(x=32), "solid"),
                (lambda m: m["layers"][1]["objects"][0].update(x=88), "different cells"),
                (lambda m: m["layers"][0]["data"].__setitem__(14, 1), "unreachable")]:
            data = tiled()
            change(data)
            with self.subTest(error=error), self.assertRaisesRegex(ToolError, error):
                parse(data, "Solids")
        with self.assertRaisesRegex(ToolError, "Too many"):
            rectangles(129, 129, [i % 2 for i in range(129 * 129)])

    def test_preserves_existing_work_and_rejects_unsafe_paths(self):
        for relative in ("assets/../map.json", "out/map.json", "assets/map.lua"):
            with self.assertRaises(ToolError):
                convert(self.root, self.source, Path(relative))
        for ext in (".json", ".lua"):
            output = Path("assets") / f"existing_{ext[1:]}.json"
            keep = self.root / output.with_suffix(ext)
            keep.write_text("original", encoding="utf-8")
            with self.assertRaisesRegex(ToolError, "Already exists"):
                convert(self.root, self.source, output)
            self.assertEqual(keep.read_text(encoding="utf-8"), "original")
            self.assertFalse(keep.with_suffix(".json" if ext == ".lua" else ".lua").exists())

    @unittest.skipUnless(os.environ.get("TATO_TEST_EXE"), "run via tools/tato.py test")
    def test_actual_wall_detour_goal_and_retry(self):
        self.load_scene()
        shutil.copytree(ROOT / "assets/scripts/tato", self.root / "assets/scripts/tato")
        exe = Path(os.environ["TATO_TEST_EXE"]).resolve()
        scene = self.output.as_posix()
        report(self.root, exe, "--inspect", scene)

        def run(keys):
            (self.root / "route.json").write_text(json.dumps([
                {"tick": tick, "down": down} for tick, down in keys]), encoding="utf-8")
            return report(self.root, exe, "--simulate", "130", scene, "route.json")["state"]

        blocked = run([(1, ["D"])])
        self.assertFalse(blocked["reached"])
        self.assertAlmostEqual(blocked["x"], 1.65, delta=0.06)
        route = [(1, ["S"]), (16, ["D"]), (91, ["W"]), (106, [])]
        self.assertTrue(run(route)["reached"])
        reset = run(route + [(115, ["R"])])
        self.assertFalse(reset["reached"])
        self.assertAlmostEqual(reset["x"], 0.5, delta=0.01)
        self.assertAlmostEqual(reset["y"], 2.5, delta=0.01)

        if os.environ.get("TATO_TEST_GRAPHICS") == "1":
            shutil.copytree(ROOT / "shaders", self.root / "shaders")
            report(self.root, exe, "--capture", scene, "5")
