# Creative toolkit

**Tato runs the game.** Use a companion tool when it makes an agreed part
of the game easier to produce. A painter can deliver a PNG, an animator a
GLB and a sound designer a WAV. Tato puts those files on the same timeline
of player input, gameplay and feedback. Choose only the tools the job needs.

## Match tools to a pitch

```sh
python tools/tato.py toolkit --idea "A top-down dungeon with guards and branching dialogue"
python tools/tato.py toolkit --idea "Plataforma 2D com pixel art e música" --language pt-BR
python tools/tato.py toolkit --plan
```

The last command reads `idea` and `language` from the current
`design/plan.json`. The first example suggests a camera, a playable maze,
guard behavior, pathfinding, dialogue and a map editor. Each recommendation
includes matching words, a reason and a guide. Look for an example command
or Lua module where available. Starter names describe candidates only.
No command selects a kit, edits the plan, installs software or contacts a
model. The [website](https://gustavof1.github.io/Tato-Game-Engine/#start)
uses the same catalog and also considers the style field. Tap suggestions
to remove them before copying the prompt.

Matching uses English and Portuguese phrases. It can miss context, slang
and negations. Check the player's latest instructions. If no terms match,
ask what action matters most and browse the guides below. For a saved
pitch that no longer describes the game, pass a current summary with `--idea`.

## Decide what the player will see

Start from [the review](DESIGN.md) and the player's latest instructions.
Explain the tradeoff before committing to a first build.

- **Test the rules with blocks.** Simple shapes show movement and collision
  clearly. The player will see temporary art. This is quicker to change.
- **Play with graphics from the start.** Build one playable moment in the
  chosen look, including a readable HUD and visual feedback. Keep simple
  collision shapes behind the art. Allow time to adapt the visuals if the
  camera or rules change.

If the look is still open, adapt this question to the player's language.

> Images make styles easier to compare. Would you like me to create two or
> three versions of the same moment? You can also share references or
> describe the look in words.

Use a real camera angle and likely screen size. Tell the player which images
are concepts and which show the running game. If they ask for examples,
let them compare before using one for production. If they already gave
specific direction, carry it forward. With a ready plan and an authorized
image at `art/ink.png`, this example adds a choice to the offline review.

```sh
python tools/tato.py design style ink art/ink.png --label "Ink wash" --description "Compare the soft shadows and the outline against the background."
python tools/tato.py design build
```

The shared HTML includes the picture. Keep private references out of it.

## Choose a task

These short guides also travel with the [portable skill](ASSISTANTS.md).
Open the relevant one with any assistant. In the game folder,
`python tools/tato.py toolkit` lists the guides. Add `2d`, `3d`, `levels`, `effects`,
`audio`, `ui` or `images` to read just one, as in `python tools/tato.py toolkit 3d`.
A companion tool needs its own installation or an available integration.

| Task | Optional companion projects | Result for Tato |
| --- | --- | --- |
| [2D art and frame animation](../.agents/skills/tato-game-engine/references/art-2d.md) | Aseprite, Krita, Pixelorama, Pencil2D, Tahoma2D, ComfyUI, ImageMagick | Transparent PNG, sheet or [timed clips](ANIMATION.md) |
| [3D modeling and skeletal animation](../.agents/skills/tato-game-engine/references/art-3d.md) | Blender, Material Maker, glTF-Validator, Three.js for comparison | Packed GLB with named clips |
| [Image comparisons](../.agents/skills/tato-game-engine/references/images.md) | Local Diffusers weights, Krita AI Diffusion, ComfyUI or another authorized tool | Matching prompts or a set of concepts for the design review |
| [Level design](../.agents/skills/tato-game-engine/references/levels.md) | Tiled, optional PNG scenery or the built-in maze generator | [Playable room](LEVELS.md) with merged walls and a checked path |
| [Effects, particles and shaders](../.agents/skills/tato-game-engine/references/effects.md) | Effekseer, glslang | Lua burst, baked effect sheet or tested shader |
| [Music, sound effects and mixing](../.agents/skills/tato-game-engine/references/audio.md) | jsfxr, Audacity, LMMS, FFmpeg | Cues, loops, volume controls and visual equivalents |
| [UI, input and polish](../.agents/skills/tato-game-engine/references/interface.md) | Excalidraw, Penpot, Lucide, Inkscape | Artwork, live labels, controls and checked layouts |

### Plan one action together

Give an assistant the following prompt alongside the project brief. Replace
the action with whatever the player will do most often.

> Plan the moment the player lands a jump. Break it into beats. For each
> beat give the trigger, timing in seconds or 60 Hz ticks, player control,
> camera, pose, art, effect, sound and what the player learns. Tie impact
> to the actual contact event. Include an interrupted landing, muted sound
> and reduced motion. Identify which existing Tato features can handle each
> beat and what needs a new asset. Match the agreed first build. Implement
> the playable action, test it and show me the result.

For example, during descent the camera can reveal the landing area. At
first ground contact, start the impact pose and play the cue once. Over the
next 12 ticks, fade dust while movement remains responsive. Falling into
a pit should never trigger a landing sound in midair. Keep the timing in
one gameplay event handler so a changed animation cannot silently change
the rules.

## Connect only the tools you need

Start from the files the artist already has. A conversion doesn't require
running the editor. Use a fresh output name each time.

| Input | What the assistant can run |
| --- | --- |
| [Aseprite](https://github.com/aseprite/aseprite) JSON and PNG with named clips | `python tools/tato.py animation art/hero.json hero` |
| [Tiled](https://github.com/mapeditor/tiled) finite orthogonal map with Solids and Markers | `python tools/tato.py level tiled art/room.tmj assets/levels/room.json` |
| An idea for a maze with no map yet | `python tools/tato.py level maze assets/levels/maze.json --columns 8 --rows 5 --seed 7` |
| Numbered poses with uneven dimensions | `python tools/tato.py media sprites art/run assets/images/run.png --padding 2 --anchor bottom` |
| Scene to compare in two styles | `python tools/tato.py concepts "Fox leaping across a river" --style "Flat gouache" --style "Layered paper"` |

For materials, build a surface in [Material Maker](https://github.com/RodZill4/material-maker)
and export texture images. Start with a base color map in Blender, pack
the images into the GLB and check a real frame in Tato. For ready-made
sources, browse [Kenney](https://kenney.nl/assets) for sprites or level
pieces and [Poly Haven](https://polyhaven.com/) for materials and models.
Choose a coherent set, check the individual download terms, and keep
the asset URL and attribution with the game's other credits.

The [media commands](MEDIA.md) can invoke [Pillow](https://github.com/python-pillow/Pillow),
[Inkscape](https://gitlab.com/inkscape/inkscape), [Blender](https://github.com/blender/blender)
and [FFmpeg](https://github.com/FFmpeg/FFmpeg) for local conversions.
Run `python tools/tato.py media doctor` to discover what's available.
Other companions exchange exported files or run their own checks. An agent
can use an existing editor, author content directly or bring in authorized
files. Adding an editor to the game's runtime dependencies is unnecessary.

1. Keep editable sources, AI workflows and design material outside
   `assets/` and `shaders/`. Review executable plugins and custom nodes.
   Use authorized services, budgets and inputs. Keep credentials local.
2. Save only the intended runtime outputs and required dependencies. Keep
   entity IDs, pivots, hit boxes and cue names consistent. Record tool
   versions and reproducible export settings in the game project.
3. Check each model, texture, sample, icon and generated output separately
   from the editor's license. Follow [asset credits](ASSETS.md) and run
   `python tools/tato.py media check` to check the records and file sizes.
4. Run [the playable preview](PREVIEW.md), replay the action and retry,
   then inspect the actual picture and listen to the mix. Check the same
   moment on the chosen targets, including [mobile layouts](WEB.md) if
   requested. State what ran and what still needs device testing.
