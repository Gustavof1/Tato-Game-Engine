"""Opt-in rendering checks. Compare frames on the same machine, never across GPUs."""

import os
from pathlib import Path
import shutil
import struct
import subprocess
import unittest
import wave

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

    def test_style_modes_change_surface_lighting(self):
        images = set()
        for style in ("smooth", "flat", "cel", "unlit"):
            self.scene(entities=[{"name": "sample", "scale": [3, 3, 3],
                                  "visual": {"shape": "sphere", "shading": style}}])
            images.add(self.capture())
        self.assertEqual(len(images), 4)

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
                    assert(not tato.touch_controls())
                    tato.text(10, 40, "goal", 32)
                    assert(not pcall(tato.text, 10, 40, "invalid", -1))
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

    @unittest.skipUnless(os.environ.get("TATO_TEST_LIVE") == "1", "test --live opens a window")
    def test_live_scene_change_and_exit(self):
        # Use real application startup and swaps. Preview simulation stops
        # before a queued scene change and never initializes the audio device.
        with wave.open(str(self.root / "assets/silence.wav"), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(22050)
            output.writeframes(bytes(4410))
        self.write("assets/sounds.json", {"sounds": {"silent": {"file": "assets/silence.wav"}}})
        self.scene("""
            local rendered, ticks = false, 0
            function start()
                local handle = tato.cue("silent")
                if handle > 0 then tato.stop(handle) end
            end
            function draw() rendered = true end
            function update()
                ticks = ticks + 1
                if rendered and ticks >= 6 then tato.load_scene("assets/second.json") end
            end
        """)
        self.write("assets/second.json", {"entities": [], "script": "assets/scripts/second.lua"})
        (self.scripts / "second.lua").write_text("""
            function draw()
                print("TATO_SECOND_FRAME_OK")
                tato.quit()
            end
        """, encoding="utf-8")
        result = subprocess.run([self.exe, "."], cwd=self.root, capture_output=True, timeout=30,
                                encoding="utf-8", errors="replace")
        self.assertEqual(result.returncode, 0, result.stderr[-1000:])
        self.assertIn("TATO_SECOND_FRAME_OK", result.stdout, result.stderr[-1000:])
