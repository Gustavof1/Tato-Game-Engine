# 2D art and frame animation

## Pick the look at play size

Offer to make example images or use the player's references when the look is
open. Show the **same action** at the intended camera angle, zoom and HUD size.
Vary one useful axis such as silhouette, line weight or lighting. Ask which
features to keep. Record the choice and rejected details in the game brief.
Keep visual studies in the design folder until cleared for use in the game.

## Draw and assemble

- For painted characters and backgrounds use [Krita](https://github.com/KDE/krita).
  [Krita AI Diffusion](https://github.com/Acly/krita-ai-diffusion) with
  [ComfyUI](https://github.com/Comfy-Org/ComfyUI) can refine a selected area.
  With an authorized setup, lock the model, palette and proportions. Check
  each frame for changes in anatomy or costume. Review model rights and any
  custom nodes before use.
- For pixel animation use [Pixelorama](https://github.com/Orama-Interactive/Pixelorama).
  For hand-drawn or stop-motion sequences try [Pencil2D](https://github.com/pencil2d/pencil)
  or [Tahoma2D](https://github.com/tahoma2d/tahoma2d). Mark contact poses,
  then draw the motion between them. Use one canvas, baseline and pivot.
- Export transparent, equally sized [numbered PNGs](https://docs.krita.org/en/reference_manual/render_animation.html).
  Hold a pose by repeating its frame. Arrange frames left to right, then down,
  using Tato or [ImageMagick montage](https://imagemagick.org/montage/).
  Include an equal inset inside every cell for soft edges. Keep every cell
  occupied, with no trimming, rotation or external gaps.

For uneven PNG poses use `python tools/tato.py media sprites art/run assets/images/run.png --anchor bottom`.
Review the foot placement. Avoid trimming when margins encode motion or a
fixed pivot. See [image alternatives](images.md) for local style comparisons.

## Import clips with different poses and timing

For [Aseprite](https://github.com/aseprite/aseprite), export one flattened
timeline as a PNG and a JSON array with frame tags. Keep them together
outside the game assets. With Pillow installed in a Tato checkout, run
`python tools/tato.py animation art/hero.json hero`. The command restores
trimmed poses, writes one sheet and creates a matching Lua module.

Use the returned `visual` with `fps` zero. Load
`local Hero = require("animations.hero")`, then inside a game callback
set `local index = Hero.frame("Run", tick)` and call
`tato.set_frame("hero", index)`. Start `tick` at zero on a transition.
Advance once per 60 Hz update. Check the clip name and phase against
the import report. See `docs/ANIMATION.md` in the engine checkout for
one-shot poses, timing limits and a complete example.

## Put a sheet in the game

For example, put four 96 × 96 PNGs in `art/move/`. With
[Pillow](https://github.com/python-pillow/Pillow), make a 192 × 192 sheet.

```sh
python tools/tato.py media sheet art/move assets/images/move.png --columns 2 --fps 12
```

Use this as an entity's `visual` in `assets/scene.json`. Set the entity's
`scale` to `[96, 96, 1]` for a 96-pixel square on screen.

```json
{
  "shape": "sprite",
  "texture": "assets/images/move.png",
  "filter": "linear",
  "sheet": { "columns": 2, "rows": 2, "fps": 12, "loop": true }
}
```

Use `nearest` for crisp pixel edges. A sprite is centered in drawable pixels
and ignores the camera. Use an upright world `quad` with `shading` set to
`unlit` for camera movement in XY. For gameplay-driven poses set `fps` to
zero and call `tato.set_frame(name, frame)` with a one-based index.
At 60 simulation ticks per second, each 12 fps frame lasts five ticks.

Credit the sheet in `assets/credits.json`. Replay a full cycle on light and
dark surfaces at actual size. Check for seams, foot sliding, shifting pivots
and contact frames that disagree with collision timing.
