"""Opt-in rendering checks. Compare frames on the same machine, never across GPUs."""

import os
from pathlib import Path
import shutil
import struct
import unittest

from test_runtime import NativeFixture, triangle_rig


@unittest.skipUnless(os.environ.get("TATO_TEST_GRAPHICS") == "1", "test --graphics needs a display")
class GraphicsTests(NativeFixture):
    def setUp(self):
        super().setUp()
        # Keep captures and malformed scripts out of the actual game project.
        shutil.copytree(Path(__file__).resolve().parents[1] / "shaders", self.root / "shaders")

    def capture(self, ticks=0, *options):
        info = self.query("--capture", "assets/scene.json", str(ticks), *options)
        self.assertEqual(info["path"], "out/preview.png")
        self.assertEqual(info["ticks"], ticks)
        self.assertIs(info["colliders"], "--colliders" in options)
        image = (self.root / info["path"]).read_bytes()
        self.assertEqual(image[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", image[16:24]), (info["width"], info["height"]))
        return image

    def test_animation_moves_the_rendered_pose(self):
        self.write("assets/rig.gltf", triangle_rig())
        self.scene(entities=[
            {"name": "rig", "visual": {"shape": "mesh", "mesh": "assets/rig.gltf",
                                        "animation": {"clip": "Offset"}}},
            {"name": "marker", "visual": {"shape": "sphere"},
             "attachment": {"parent": "rig", "joint": "Pivot"}},
        ])
        self.assertNotEqual(self.capture(0), self.capture(30))

    def test_colliders_and_replayed_hud(self):
        shapes = ("ramp", "cylinder", "polygon", "cone", "cube")
        self.scene("""
            local show = false
            function update() if tato.pressed("Mouse1") then show = true end end
            function draw()
                if show then
                    local x, y = tato.mouse()
                    tato.rect(x, y, 120, 24, 0, 0, 0, 1)
                    tato.text(x + 4, y + 4, "selected")
                end
            end
        """, [{"name": shape, "position": [index - 2, 0, 0], "visual": {"shape": shape},
               "body": "static", "collider": {"shape": ("sphere", "capsule", "box")[index % 3]}}
              for index, shape in enumerate(shapes)])
        self.write("trace.json", [{"tick": 1, "down": ["Mouse1"], "mouse": [20, 20]}])
        plain = self.capture(1)
        self.assertNotEqual(plain, self.capture(1, "--colliders"))
        self.assertNotEqual(plain, self.capture(1, "trace.json"))

    def test_draw_error_reports_the_callback(self):
        self.scene('function draw() error("invalid label") end')
        error = self.rejected("--capture")
        self.assertIn("draw:", error)
        self.assertIn("invalid label", error)
