"""Play the actual generated scene in a disposable game when an engine is available."""

from collections import deque
import json
import os
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory
import unittest
import zlib

from tools.build import ROOT, ToolError
from tools.level import convert, maze, parse, rectangles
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

    def test_seed_recreates_the_same_maze(self):
        def generate(name, seed):
            result = maze(self.root, Path(f"assets/{name}.json"), 8, 5, seed)
            level = json.loads((self.root / result["scene"]).read_bytes())
            self.assertEqual(result["seed"], seed)
            self.assertEqual(level["script"], result["script"])
            self.assertTrue((self.root / result["script"]).is_file())
            return level["entities"]

        original = generate("original", 42)
        self.assertNotEqual(original, generate("variant", 43))
        self.assertEqual(original, generate("repeat", 42))
        self.assertFalse((self.root / "assets/scene.json").exists())

    def test_maze_walls_connect_all_rooms_and_place_a_farthest_exit(self):
        for cols, rows, seed in ((2, 2, 1), (3, 9, 7), (8, 5, 42), (40, 40, 0)):
            with self.subTest(cols=cols, rows=rows):
                result = maze(self.root, Path(f"assets/m{seed}.json"), cols, rows, seed)
                w, h = 2 * cols + 1, 2 * rows + 1
                self.assertEqual((result["width"], result["height"]), (w, h))
                level = json.loads((self.root / result["scene"]).read_bytes())
                items = {item["name"]: item for item in level["entities"]}
                self.assertEqual(items["board"]["scale"][:2], [w, h])
                self.assertEqual(items["player"]["position"][:2], [1.5, h - 1.5])
                gx, gy = result["goal"]
                self.assertEqual(items["goal"]["position"][:2], [gx + 0.5, h - gy - 0.5])

                # Rebuild the walkable cells from the actual exported colliders.
                # This catches coordinate or merge errors after maze carving.
                cells = {(x, y) for x in range(w) for y in range(h)}
                walls = [item for name, item in items.items() if name.startswith("wall_")]
                self.assertEqual(len(walls), result["walls"])
                for wall in walls:
                    self.assertEqual(wall["body"], "static")
                    x, y, _ = wall["position"]
                    dx, dy, _ = wall["scale"]
                    left, top = int(x - dx / 2), int(h - y - dy / 2)
                    for ax in range(left, left + dx):
                        for ay in range(top, top + dy):
                            cells.remove((ax, ay))
                self.assertTrue(all(0 < x < w-1 and 0 < y < h-1 for x, y in cells))
                self.assertTrue(all((x, y) in cells for x in range(1, w, 2) for y in range(1, h, 2)))
                self.assertEqual(len(cells), 2 * cols * rows - 1)  # rooms plus connecting passages

                distance = {(1, 1): 0}
                queue = deque(distance)
                while queue:
                    x, y = queue.popleft()
                    for neighbor in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                        if neighbor in cells and neighbor not in distance:
                            distance[neighbor] = distance[x, y] + 1
                            queue.append(neighbor)
                self.assertEqual(set(distance), cells)
                self.assertEqual(result["steps"], distance[gx, gy])
                self.assertEqual(result["steps"], max(distance.values()))

    def test_maze_size_limits_and_exclusive_outputs(self):
        for cols, rows in ((1, 5), (8, 1), (41, 5), (8, 41), (3.5, 4)):
            with self.subTest(cols=cols, rows=rows), self.assertRaisesRegex(ToolError, "2 to 40"):
                maze(self.root, self.output, cols, rows, 1)
        self.assertFalse((self.root / self.output.parent).exists())
        for ext in (".json", ".lua"):
            output = Path(f"assets/keep_{ext[1:]}.json")
            keep = self.root / output.with_suffix(ext)
            keep.write_bytes(b"untouched")
            with self.assertRaisesRegex(ToolError, "Already exists"):
                maze(self.root, output, 2, 2, 1)
            self.assertEqual(keep.read_bytes(), b"untouched")
            self.assertFalse(keep.with_suffix(".lua" if ext == ".json" else ".json").exists())

    @unittest.skipUnless(os.environ.get("TATO_TEST_EXE"), "run via tools/tato.py test")
    def test_maze_can_be_finished_in_the_engine(self):
        result = maze(self.root, self.output, 2, 2, 1)
        shutil.copytree(ROOT / "assets/scripts/tato", self.root / "assets/scripts/tato")
        exe = Path(os.environ["TATO_TEST_EXE"]).resolve()
        # The four rooms form a U. Each two-tile leg takes half a second.
        keys = "DSA" if result["goal"] == (1, 3) else "SDW"
        moves = [{"tick": i * 30 + 1, "down": [key]} for i, key in enumerate(keys)]
        (self.root / "walk.json").write_text(json.dumps(moves), encoding="utf-8")
        run = report(self.root, exe, "--simulate", "100", result["scene"], "walk.json")
        self.assertTrue(run["state"]["reached"])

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
