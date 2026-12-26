# Compare art directions for one playable moment

Start with what the player has approved. Offer two or three views of the
same scene if the style is open. Keep the camera, subject, scale, time of
day and action fixed. Change the art direction. Ask which silhouette
reads best at the intended screen size. Label these images as concepts.

## Choose a source

- Use the player's authorized references, original illustrations or a
  licensed kit. For a block test keep art studies separate from the build.
- For an artist's paint-over workflow, try [Krita AI Diffusion](https://github.com/Acly/krita-ai-diffusion).
  For visual workflows and reusable graphs, try [ComfyUI](https://github.com/Comfy-Org/ComfyUI).
  Both are open-source tools. Review custom nodes before installing them.
  For local work use a local backend. A hosted service may transmit data.
- An assistant with an image tool can use the same prompts. Get permission
  before sending private references to another service or incurring costs.
- For repeatable local generation the Tato checkout includes an optional
  [Diffusers](https://huggingface.co/docs/diffusers/en/using-diffusers/loading)
  adapter. This guide travels with the skill. The command runs in the game
  checkout. No generator is required by the game or by its players.

## Start with prompts only

This command uses Python alone. It prints JSON and leaves files untouched.

```sh
python tools/tato.py concepts "Side view, small courier landing on a stone bridge over a ravine" --style "Ink outlines and flat amber shadows" --style "Cut paper with cool blue layers" --seed 28
```

Use each `prompt` in a chosen tool. A shared seed gives comparable starting
noise within one pipeline. Camera and character consistency still need
visual review. Keep prompts concise, especially with SDXL.

## Optional local rendering

The model's weights have their own terms. The following links point to
the specific checkpoints, not all versions in a model family.

| Preset | Official model card and weights | Starting point |
| --- | --- | --- |
| `flux-schnell` | [FLUX.1 [schnell]](https://huggingface.co/black-forest-labs/FLUX.1-schnell) · Apache 2.0 | Four steps for fast variations. The full weights need substantial memory. |
| `z-image-turbo` | [Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) · Apache 2.0 | Try for natural lighting or detailed environments. Requires Diffusers with `ZImagePipeline`. |
| `sdxl` | [SDXL base 1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0) · CreativeML Open RAIL++-M | Standalone base model with use restrictions. A separate refiner is optional outside this command. |

1. Run `python tools/tato.py media doctor`. This lists installed package
   versions without loading models. Check disk space, RAM, GPU and the
   checkpoint's terms before any large download. Respect local-only requests.
2. For an authorized installation use a separate Python environment, e.g.
   `python -m venv .venv`. Activate it with `.venv\Scripts\Activate.ps1`
   in PowerShell or `source .venv/bin/activate` on Linux. Install
   [PyTorch for the device](https://pytorch.org/get-started/locally/), then
   `python -m pip install diffusers transformers accelerate safetensors sentencepiece protobuf pillow`.
   Record the working versions. Keep models and the environment out of the
   game, source control and player downloads.
3. Use an existing trusted local Diffusers snapshot of the selected model.
   To obtain one, follow the corresponding card and its access terms.
   The directory must include `model_index.json`, tokenizers, configuration
   and complete safetensors weights. A single checkpoint file won't work.
   Set `--weights` to this directory. Use a new output folder each time.

```sh
python tools/tato.py concepts "Side view, courier landing on a bridge" --style "Amber ink" --style "Blue cut paper" --seed 28 --model flux-schnell --weights ../models/schnell --out art/bridge
```

By default `--device offload` moves parts of the pipeline between CPU and
CUDA. Choose `--device cuda` only if the full pipeline fits, or `--device cpu`
for float32 with enough system memory and time. The FLUX and Z-Image CUDA
presets need BF16 support. These settings cannot guarantee that a given
GPU or model fits. If loading fails, keep the prompts and describe the
limitation. Do not silently switch to a hosted service.

## Hand off the results

Review the full PNGs, compact JPEGs and `studies.json` locally. The record
includes the requested preset, seed, scene prompt and settings. Record the
actual model revision, license and human edits separately. Keep the record
private if it includes player material. Run the printed `review` argument
lists for shareable choices in a game with an active plan, then
`python tools/tato.py design build`. Check `design/Game-Design.html`.
Use unique IDs for later proposals. The command never edits a review itself.

For production, isolate and clean up individual sprites, check proportions
and pivots across frames, or model the chosen silhouette in 3D. Compare a
real capture with the selected concept at gameplay scale. Track rights and
credits for every shipped file.
