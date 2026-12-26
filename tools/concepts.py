"""Prepare comparable art directions or render them with an optional local Diffusers pipeline."""

import argparse
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from tools.build import ROOT, ToolError
from tools.project_json import load_json

# Only named, built-in pipelines. Weights stay in the artist's own model
# library and never become an engine dependency or a game asset.
MODELS = {
    "flux-schnell": ("FluxPipeline", "black-forest-labs/FLUX.1-schnell", 4, 0.0),
    "z-image-turbo": ("ZImagePipeline", "Tongyi-MAI/Z-Image-Turbo", 9, 0.0),
    "sdxl": ("StableDiffusionXLPipeline", "stabilityai/stable-diffusion-xl-base-1.0", 30, 5.0),
}


def prepare(scene, styles, seed):
    if not 1 <= len(styles) <= 3 or any(not value.strip() for value in [scene, *styles]):
        raise ToolError("Provide a scene and one to three nonempty styles.")
    if len({x.strip().casefold() for x in styles}) != len(styles):
        raise ToolError("Use different styles for the comparison.")
    if not 0 <= seed < 2**32:
        raise ToolError("Choose an integer seed between 0 and 4294967295.")
    return [{"id": f"look-{i}", "style": style.strip(), "seed": seed,
             "prompt": f"{scene.strip()}. Art direction: {style.strip()}. "
                       "One wide gameplay concept frame, clear silhouette, legible path, no typography."}
            for i, style in enumerate(styles, 1)]


def load_pipeline(model, folder, device):
    folder = folder.resolve(strict=True)
    name, _, _, _ = MODELS[model]
    index = folder / "model_index.json"
    config = load_json(index) if index.is_file() else None
    if not isinstance(config, dict) or config.get("_class_name") != name:
        raise ToolError(f"Expected a complete local {name} directory including model_index.json.")
    # Prevent implicit model resolution and Hub calls even when a local
    # snapshot is incomplete. This runs only in the optional CLI process.
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    try:
        import torch
        import diffusers
        pipeline = getattr(diffusers, name)
    except (ImportError, AttributeError, RuntimeError) as error:
        raise ToolError(f"Install the optional environment for {name}. See toolkit images. {error}") from error
    if device != "cpu" and not torch.cuda.is_available():
        raise ToolError("CUDA unavailable. Use --device cpu if you have enough RAM, or export prompts only.")
    dtype = torch.float32
    if device != "cpu":
        if model != "sdxl" and not torch.cuda.is_bf16_supported():
            raise ToolError("This preset requires CUDA BF16 support. Choose CPU or SDXL.")
        dtype = torch.float16 if model == "sdxl" else torch.bfloat16
    pipe = pipeline.from_pretrained(str(folder), torch_dtype=dtype, local_files_only=True,
                                    use_safetensors=True, trust_remote_code=False)
    if device == "offload":
        pipe.enable_model_cpu_offload()
    else:
        pipe.to(device)
    return torch, pipe


def render(model, folder, device, studies, dest):
    """Generate in isolation. A failed comparison must not replace an earlier study."""
    if dest.exists() or dest.is_symlink():
        raise ToolError("Choose a new folder for this set of concepts.")
    if any(dest.resolve().is_relative_to(ROOT / name) for name in ("assets", "shaders")):
        raise ToolError("Keep concept studies outside runtime folders. Try art/concepts.")
    if dest.resolve().is_relative_to(folder.resolve()):
        raise ToolError("Choose an output folder outside the model library.")
    torch, pipe = load_pipeline(model, folder, device)
    _, source, steps, guidance = MODELS[model]
    metadata = {"modelPreset": source, "device": device, "steps": steps, "guidance": guidance,
                "size": [1024, 576], "studies": studies}
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        work = Path(temp)
        for study in studies:
            # A new generator per image starts each style from the same noise.
            image = pipe(prompt=study["prompt"], height=576, width=1024, num_inference_steps=steps,
                         guidance_scale=guidance, generator=torch.Generator(device="cpu").manual_seed(study["seed"])
                         ).images[0]
            if image is None:
                raise ToolError("No image was returned. Review the prompt before retrying.")
            image.save(work / (study["id"] + ".png"), format="PNG")
            # A full-resolution PNG may exceed the offline review's 900 kB
            # per-image budget. Supply a separate compact copy for comparison.
            preview = work / (study["id"] + ".jpg")
            image.convert("RGB").save(preview, format="JPEG", quality=86, optimize=True)
            if preview.stat().st_size > 900_000:
                raise ToolError("Image exceeds the design review size limit.")
        (work / "studies.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
        # Reserve the destination exclusively even if another job finished first.
        dest.mkdir()
        for file in work.iterdir():
            shutil.move(str(file), dest / file.name)
    return metadata


def main(argv):
    parser = argparse.ArgumentParser(prog="python tools/tato.py concepts", description=__doc__)
    parser.add_argument("scene", help="one moment with camera, action and framing")
    parser.add_argument("--style", action="append", required=True, help="repeat for up to three art directions")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--model", choices=MODELS, help="default prints prompts only")
    parser.add_argument("--weights", type=Path, help="trusted local Diffusers directory, never a remote ID")
    parser.add_argument("--out", type=Path, help="new folder for PNGs and studies.json")
    parser.add_argument("--device", choices=("offload", "cuda", "cpu"), default="offload")
    args = parser.parse_args(argv)
    studies = prepare(args.scene, args.style, args.seed)
    if not (args.model or args.weights or args.out):
        print(json.dumps({"studies": studies, "rendered": False, "options": "python tools/tato.py toolkit images"}))
        return 0
    if not (args.model and args.weights and args.out):
        parser.error("rendering requires --model, --weights and --out together")
    try:
        render(args.model, args.weights, args.device, studies, args.out)
    except (ImportError, RuntimeError, TypeError, KeyError, AttributeError) as error:
        raise ToolError(f"Local render failed. Check the model snapshot, device and dependencies. {error}") from error
    print(json.dumps({"rendered": True, "folder": str(args.out), "review": [
        ["python", "tools/tato.py", "design", "style", s["id"], str(args.out / (s["id"] + ".jpg")),
         "--label=" + s["style"][:80], "--description=" + args.scene.strip()[:500]] for s in studies]}))
    return 0
