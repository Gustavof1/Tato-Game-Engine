"""Small, temporary projects. Never depend on the game's scene or save slots."""

import base64
import json
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest

from tools.playtest import report


def triangle_rig() -> dict:
    """A single weighted triangle and a moving joint, generated without an art file."""
    binary = bytearray()
    views, accessors = [], []

    def add(values, fmt, component, shape, count, **metadata):
        data = struct.pack("<" + fmt, *values)
        views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(data)))
        binary.extend(data)
        accessors.append(dict(bufferView=len(views) - 1, componentType=component,
                              count=count, type=shape, **metadata))
        return len(accessors) - 1

    positions = add([0, 0, 0, 1, 0, 0, 0, 1, 0], "9f", 5126, "VEC3", 3,
                    min=[0, 0, 0], max=[1, 1, 0])
    joints = add([0] * 12, "12B", 5121, "VEC4", 3)
    weights = add([255, 0, 0, 0] * 3, "12B", 5121, "VEC4", 3, normalized=True)
    clock = add([0, 1], "2f", 5126, "SCALAR", 2, min=[0], max=[1])
    translations = add([0, 0, 0, 2, 0, 0], "6f", 5126, "VEC3", 2)
    return {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "Root", "children": [1, 2]}, {"name": "Pivot"},
                  {"name": "Triangle", "mesh": 0, "skin": 0}],
        "buffers": [{"byteLength": len(binary),
                     "uri": "data:application/octet-stream;base64," + base64.b64encode(binary).decode()}],
        "bufferViews": views, "accessors": accessors,
        "meshes": [{"primitives": [{"attributes": {"POSITION": positions, "JOINTS_0": joints,
                                                    "WEIGHTS_0": weights}}]}],
        # glTF permits identity inverse binds to be omitted. This exercises
        # the pinned Assimp compatibility patch as well as Ozz sampling.
        "skins": [{"joints": [1], "skeleton": 1}],
        "animations": [{"name": "Offset", "samplers": [{"input": clock, "output": translations}],
                        "channels": [{"sampler": 0, "target": {"node": 1, "path": "translation"}}]}],
    }


@unittest.skipUnless(os.environ.get("TATO_TEST_EXE"), "run via tools/tato.py test")
class NativeFixture(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Tato fixture"
        self.scripts = self.root / "assets/scripts"
        self.scripts.mkdir(parents=True)
        self.exe = Path(os.environ["TATO_TEST_EXE"]).resolve()

    def scene(self, code="", entities=None):
        self.write("assets/scene.json", {"entities": entities or [], "script": "assets/scripts/main.lua"})
        (self.scripts / "main.lua").write_text(code, encoding="utf-8")

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data), encoding="utf-8")

    def query(self, *args):
        return report(self.root, self.exe, *args)

    def rejected(self, *args):
        result = subprocess.run([self.exe, *args], cwd=self.root, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 1, result.stderr)
        data = json.loads(result.stdout)
        self.assertIs(data["ok"], False)
        return data["error"]


class RuntimeTests(NativeFixture):
    def test_inspection_never_executes_project_lua(self):
        self.scene('error("entry ran")')
        (self.scripts / "unused.lua").write_text('error("module ran")', encoding="utf-8")
        self.assertTrue(self.query("--inspect")["ok"])
        self.assertEqual(self.query("--check-lua")["scripts"], 2)
        self.assertIn("entry ran", self.rejected("--simulate", "0"))
        (self.scripts / "unused.lua").write_text("local =", encoding="utf-8")
        self.assertIn("unused.lua", self.rejected("--check-lua"))

    def test_replay_edges_and_isolated_saves(self):
        self.scene("""
            print("script diagnostics")
            io.write("still diagnostics")
            local count, held = 0, 0
            function start()
                assert(tato.load("one") == nil)
                assert(tato.save("one", "ok") and tato.load("ONE") == "ok")
            end
            function update()
                if tato.pressed("Space") then count = count + 1 end
                if tato.down("Space") then held = held + 1 end
            end
            function snapshot()
                local x, y = tato.mouse()
                return {edges=count, held=held, x=x, y=y, status=tato.load("one")}
            end
        """)
        self.write("trace.json", [{"tick": 1, "down": ["Space"]},
                                 {"tick": 2, "down": ["Space"], "mouse": [11, 17]},
                                 {"tick": 4, "down": []}, {"tick": 5, "down": ["Space"]}])
        for _ in range(2):
            state = self.query("--simulate", "5", "assets/scene.json", "trace.json")["state"]
            self.assertEqual(state, {"edges": 2, "held": 4, "x": 11, "y": 17, "status": "ok"})

    def test_analog_replay_persists_across_button_edges(self):
        self.scene("""
            local sum, presses = 0, 0
            function update()
                sum = sum + tato.axis("leftx") + tato.axis("righttrigger")
                if tato.pressed("Pad:a") then presses = presses + 1 end
            end
            function snapshot() return {sum=sum, presses=presses, final=tato.axis("leftx")} end
        """)
        self.write("trace.json", [
            {"tick": 1, "down": [], "axes": {"leftx": -0.5, "righttrigger": 0.25}},
            {"tick": 2, "down": ["Pad:a"]}, {"tick": 4, "down": [], "axes": {}}])
        state = self.query("--simulate", "5", "assets/scene.json", "trace.json")["state"]
        self.assertEqual(state, {"sum": -0.75, "presses": 1, "final": 0})
        for invalid in ({"lefty": 2}, {"lefttrigger": -0.1}, {"missing": 1}, {"rightx": True}, []):
            self.write("trace.json", [{"tick": 1, "down": [], "axes": invalid}])
            self.rejected("--simulate", "1", "assets/scene.json", "trace.json")

    def test_invalid_input_and_callback_errors(self):
        self.scene('function update() error("bad step") end')
        self.assertIn("tick 1", self.rejected("--simulate", "1"))
        self.assertIn("36000", self.rejected("--simulate", "36001"))
        for trace, message in (([{"tick": 1, "down": ["Not_A_Key"]}], "Unknown button"),
                               ([{"tick": 2, "down": []}, {"tick": 1, "down": []}], "increase")):
            self.write("trace.json", trace)
            self.assertIn(message, self.rejected("--simulate", "2", "assets/scene.json", "trace.json"))
        self.scene("function snapshot() return {bad = {}} end")
        self.assertIn("snapshot.bad", self.rejected("--simulate", "0"))

    def test_graybox_and_resolved_colliders(self):
        kinds = ("sphere", "ramp", "cone", "cylinder", "polygon", "plane", "quad", "cube", "sprite")
        shapes = [{"name": shape, "visual": {"shape": shape}} for shape in kinds]
        shapes.append({"name": "trigger", "body": "static", "scale": [1, 2, 3],
                       "collider": {"sensor": True}})
        self.scene(entities=shapes)
        entities = self.query("--inspect")["entities"]
        self.assertEqual([e["shape"] for e in entities[:-1]], list(kinds))
        self.assertEqual(entities[-1]["collider"],
                         {"shape": "box", "sensor": True, "halfExtents": [0.5, 1, 1.5]})
        shapes[4]["visual"]["sides"] = 2
        self.scene(entities=shapes)
        self.assertIn("side count", self.rejected("--inspect"))

    def test_visual_styles_and_validation(self):
        visuals = [{"name": mode, "visual": {"shape": "sphere", "shading": mode, "filter": "nearest"}}
                   for mode in ("smooth", "flat", "cel", "unlit")]
        self.scene(entities=visuals)
        for entry in self.query("--inspect")["entities"]:
            self.assertEqual(entry["shading"], entry["name"])
            self.assertEqual(entry["filter"], "nearest")
        for field in ("filter", "shading"):
            self.scene(entities=[{"name": "wrong", "visual": {"shape": "quad", field: "unknown"}}])
            self.assertIn(field, self.rejected("--inspect"))

    def test_embedded_animation_and_attachment(self):
        self.write("assets/rig.gltf", triangle_rig())
        rig = self.query("--inspect-model", "assets/rig.gltf")
        self.assertIn("Pivot", rig["joints"])
        self.assertEqual(rig["clips"], [{"name": "Offset", "seconds": 1}])
        entities = [
            {"name": "marker", "visual": {"shape": "cube"},
             "attachment": {"parent": "rig", "joint": "Pivot"}},
            {"name": "rig", "visual": {"shape": "mesh", "mesh": "assets/rig.gltf",
                                        "animation": {"clip": "Offset"}}},
        ]
        self.scene('function snapshot() return {x=tato.joint_position("rig", "Pivot")} end', entities)
        self.assertAlmostEqual(self.query("--simulate", "30")["state"]["x"], 1.0, delta=0.002)
        entities[0]["attachment"]["joint"] = "missing"
        self.scene(entities=entities)
        self.assertIn("missing", self.rejected("--inspect"))
