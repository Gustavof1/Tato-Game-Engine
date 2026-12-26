"""Media command tests use disposable game files. No authoring apps are launched."""

from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

from tools import media
from tools.build import ToolError


def triangle(**changes) -> bytes:
    """An untextured, unindexed glTF triangle for the single-file importer."""
    binary = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    data = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [{"buffer": 0, "byteLength": len(binary)}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3",
                       "min": [0, 0, 0], "max": [1, 1, 0]}],
        **changes,
    }
    meta = json.dumps(data).encode()
    meta += b" " * (-len(meta) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28 + len(meta) + len(binary), len(meta), b"JSON")
            + meta + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


class MediaTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "assets").mkdir()
        self.art = self.root / "art"
        self.art.mkdir()

    def cli(self, *args):
        out = StringIO()
        with patch.object(media, "ROOT", self.root), redirect_stdout(out):
            self.assertEqual(media.main([str(arg) for arg in args]), 0)
        return json.loads(out.getvalue())

    def test_import_checks_credits_and_preserves_files(self):
        source = self.art / "box.glb"
        source.write_bytes(triangle())
        path = "assets/models/box.glb"
        result = self.cli("model", "art/box.glb", path)
        self.assertEqual(result["meshes"], 1)
        self.assertEqual(result["file"], path)
        self.assertEqual((self.root / path).read_bytes(), source.read_bytes())
        with self.assertRaisesRegex(ToolError, "credits"):
            self.cli("check")
        manifest = {"assets": [{"files": [path], "origin": "generated", "source": "Test fixture",
                                "rights": "Created for this test", "attribution": None}]}
        (self.root / "assets/credits.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.assertEqual(self.cli("check")["largest"], [{"file": path, "bytes": len(triangle())}])
        source.write_bytes(b"edited")
        with self.assertRaisesRegex(ToolError, "Already exists"):
            self.cli("model", "art/box.glb", path)
        self.assertEqual((self.root / path).read_bytes(), triangle())
        self.assertEqual(source.read_bytes(), b"edited")

    def test_unsafe_names_and_wrong_directories_do_not_start_conversion(self):
        (self.art / "item.blend").touch()
        (self.root / "assets/model").mkdir()
        (self.root / "assets/item.blend").touch()
        with patch.object(media, "command") as run:
            for output in ("item.glb", "assets/../item.glb", "assets/.hidden.glb", "assets/item.wav",
                           "assets/MODEL/item.glb", str(self.root / "assets/item.glb")):
                with self.subTest(output=output), self.assertRaises(ToolError):
                    self.cli("model", "art/item.blend", output)
            with self.assertRaisesRegex(ToolError, "outside"):
                self.cli("model", "assets/item.blend", "assets/item.glb")
            run.assert_not_called()

    def test_glb_requires_complete_embedded_data(self):
        source = self.art / "shape.glb"
        for data in (triangle()[:-3], triangle(images=[{"uri": "texture.png"}]),
                     triangle(buffers=[]), triangle(meshes=[])):
            source.write_bytes(data)
            with self.assertRaises(ToolError):
                self.cli("model", source, "assets/part.glb")
            self.assertFalse((self.root / "assets/part.glb").exists())

    def test_failed_tool_leaves_no_runtime_data(self):
        (self.art / "left hand.blend").touch()

        def failed(tool, *args):
            self.assertEqual(tool, "blender")
            self.assertIn("--disable-autoexec", args)
            self.assertIn(self.art / "left hand.blend", args)
            Path(args[-1]).write_bytes(b"unfinished")
            raise ToolError("interrupted")

        with patch.object(media, "command", side_effect=failed), self.assertRaisesRegex(ToolError, "interrupted"):
            self.cli("model", "art/left hand.blend", "assets/models/final.glb")
        self.assertEqual(list((self.root / "assets").iterdir()), [])

    def test_no_silent_fallback_for_invalid_tool_override(self):
        with patch.dict(os.environ, {"TATO_INKSCAPE": "broken"}):
            (self.art / "mark.svg").touch()
            with self.assertRaisesRegex(ToolError, "TATO_INKSCAPE"):
                self.cli("image", "art/mark.svg", "assets/mark.png")

    def test_mono_wav_settings_and_duration(self):
        (self.art / "bell.flac").touch()

        def silent_clip(tool, *args):
            self.assertEqual(tool, "ffmpeg")
            self.assertEqual(args[args.index("-ac") + 1], "1")
            self.assertEqual(args[args.index("-ar") + 1], "48000")
            with wave.open(str(args[-1]), "wb") as clip:
                clip.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
                clip.writeframes(bytes(128))

        with patch.object(media, "command", side_effect=silent_clip):
            report = self.cli("audio", "art/bell.flac", "assets/bell.wav", "--mono")
            self.assertEqual((report["channels"], report["frames"]), (1, 64))

    def test_sheet_preserves_alpha_and_frame_order_or_explains_missing_pillow(self):
        frames = ["run1.png", "run2.png", "run10.png", "run11.png"]
        for path in frames:
            (self.art / path).touch()
        args = ("sheet", self.art, "assets/run.png", "--columns")
        with self.assertRaisesRegex(ToolError, "divides"):
            self.cli(*args, "3")
        with self.assertRaisesRegex(ToolError, "nonnegative"):
            self.cli(*args, "2", "--fps", "nan")
        try:
            from PIL import Image
        except (ImportError, OSError):
            with self.assertRaisesRegex(ToolError, "Pillow"):
                self.cli(*args, "2")
            return

        colors = [(i * 40, 92, 200, 30 * i) for i in range(1, 5)]
        for name, color in zip(frames, colors):
            Image.new("RGBA", (3, 2), color).save(self.art / name)
        report = self.cli(*args, "2", "--fps", "9", "--once")
        self.assertEqual(report["visual"]["sheet"], {"columns": 2, "rows": 2, "fps": 9, "loop": False})
        with Image.open(self.root / report["file"]) as sheet:
            self.assertEqual(sheet.size, (6, 4))
            self.assertEqual([sheet.getpixel((x, y)) for y in (0, 2) for x in (0, 3)], colors)

        Image.new("RGBA", (2, 2)).save(self.art / frames[1])
        with self.assertRaisesRegex(ToolError, "run2.png"):
            self.cli("sheet", self.art, "assets/other.png", "--columns", "2")
        self.assertFalse((self.root / "assets/other.png").exists())
