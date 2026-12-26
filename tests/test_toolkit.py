"""The game pitch and concept tools must work in a plain Python checkout."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from tools import concepts, recommend
from tools.build import ROOT, ToolError
from tools.kits import KITS
from tools.pack_agent import GUIDES, SKILL


class RecommendationTests(unittest.TestCase):
    def test_examples_and_guides_exist(self):
        for key, filename in GUIDES.items():
            self.assertTrue((SKILL / "references" / (filename+".md")).is_file(), key)
        for item in recommend.RULES:
            self.assertIn(item["guide"], GUIDES)
            if item["kit"]:
                self.assertIn(item["kit"], KITS)
            if item["example"].startswith("assets/"):
                self.assertTrue((ROOT / item["example"]).is_file())

    def test_compatible_camera_and_word_boundaries(self):
        options = recommend.suggest("Top-down racing with textured 3D cars. No music.")["optional"]
        self.assertEqual([e["starter"] for e in options if "starter" in e], ["top-down"])
        self.assertIn("Blender", [e["tool"] for e in options])
        self.assertNotIn("audio", [e["guide"] for e in options])
        self.assertEqual(recommend.suggest("Some fruit on a platforming schedule.")["optional"], [])
        with self.assertRaises(ToolError):
            recommend.suggest("  ")

    def test_plan_uses_the_pitch_without_modifying_it(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            plan = root / "design/plan.json"
            plan.parent.mkdir()
            saved = json.dumps({"idea":"Labirinto com guardas no celular, sem música", "language":"pt-BR",
                                "title":"3D racing", "topics":[{"proposal":"low poly"}]})
            plan.write_text(saved, encoding="utf-8")
            result = recommend.for_plan(root)["optional"]
            self.assertIn("labirinto", result[0]["why"])
            self.assertIn("level maze", result[0]["example"])
            self.assertIn("Tato · UI", [entry["tool"] for entry in result])
            self.assertFalse(any(entry["guide"] in ("3d", "audio") for entry in result))
            self.assertEqual(plan.read_text(encoding="utf-8"), saved)


class ConceptTests(unittest.TestCase):
    def test_plain_prompts_are_repeatable_and_never_load_models(self):
        first = concepts.prepare("Wide bridge", ["Ink", "Chalk"], 27)
        self.assertNotEqual(first[0]["prompt"], first[1]["prompt"])
        output = StringIO()
        with redirect_stdout(output), patch.object(concepts, "load_pipeline") as load:
            concepts.main(["Wide bridge", "--style", "Ink", "--style", "Chalk", "--seed", "27"])
            load.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["studies"], first)
        for styles in (["Fog","fog "], [""], ["a","b","c","d"]):
            with self.assertRaises(ToolError):
                concepts.prepare("Bridge", styles, 27)

    def test_model_contract_uses_only_local_weights(self):
        with TemporaryDirectory() as temp, patch.dict("os.environ", {}):
            root = Path(temp)
            with self.assertRaisesRegex(ToolError, "model_index"):
                concepts.load_pipeline("sdxl", root, "cpu")
            for key, (name, _, _, _) in concepts.MODELS.items():
                (root / "model_index.json").write_text(json.dumps({"_class_name":name}), encoding="utf-8")
                diffusers, torch = Mock(), Mock()
                with patch.dict(sys.modules, {"diffusers":diffusers,"torch":torch}):
                    _, pipeline = concepts.load_pipeline(key, root, "offload")
                    loader = getattr(diffusers, name).from_pretrained
                    self.assertTrue(loader.call_args.kwargs["local_files_only"])
                    self.assertTrue(loader.call_args.kwargs["use_safetensors"])
                    self.assertFalse(loader.call_args.kwargs["trust_remote_code"])
                    pipeline.enable_model_cpu_offload.assert_called_once()

    def test_compare_studies_and_preserve_previous_output(self):
        with TemporaryDirectory() as temp, patch.object(concepts, "load_pipeline") as load:
            output = Path(temp) / "studies"
            studies = concepts.prepare("Ravine", ["Ink", "Chalk"], 18)
            torch, pipeline = Mock(), Mock()
            load.return_value = (torch, pipeline)
            picture = Mock()
            picture.convert.return_value = picture
            picture.save.side_effect = lambda path, **kw: path.write_bytes(kw["format"].encode())
            pipeline.return_value.images = [picture]
            concepts.render("flux-schnell", Path(temp)/"weights", "cpu", studies, output)
            self.assertEqual(torch.Generator.call_count, 2)
            self.assertEqual([args.kwargs["prompt"] for args in pipeline.call_args_list],
                             [s["prompt"] for s in studies])
            self.assertEqual(json.loads((output / "studies.json").read_bytes())["studies"], studies)
            self.assertEqual((output / "look-1.jpg").read_bytes(), b"JPEG")
            self.assertEqual((output / "look-2.png").read_bytes(), b"PNG")
            for dest in (output, ROOT / "assets/concepts", ROOT / "shaders/folder"):
                with self.assertRaises(ToolError):
                    concepts.render("sdxl", Path(temp)/"weights", "cpu", studies, dest)
            self.assertEqual(load.call_count, 1)
            pipeline.side_effect = RuntimeError("unavailable")
            with self.assertRaises(RuntimeError):
                concepts.render("sdxl", Path(temp)/"weights", "cpu", studies, output / "other")
            self.assertFalse((output / "other").exists())
