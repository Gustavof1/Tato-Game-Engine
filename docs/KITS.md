# Six starting views for a game

Use the [illustrated comparison](https://gustavof1.github.io/Tato-Game-Engine/#styles)
to talk about the **camera** and the **art direction** separately. Each
starter contains simple shapes, collision, input, a goal, restart and three
playtests. The concept illustrations stay on the site. They are visual
references for discussion. No finished characters, levels or art are installed.

## Choose the first playable look

The six starters are optional foundations for either approach. Use the
player's choice from the review or chat. Ask if the choice is still open.

- **Blocks first.** Test movement, timing and collision with plain shapes
  and simple hints. Explain that the first build has no finished art.
- **Graphics first.** Skip the block test. Use the starter's camera, rules
  or controls behind the scenes. Deliver a playable scene with the agreed
  artwork, environment and feedback. Preserve the collision dimensions.

If no style has been chosen, offer to make two or three images of the
same moment at the same camera angle. The player can also supply references
or describe the look. Try `python tools/tato.py toolkit 2d` or
`python tools/tato.py toolkit 3d` for the [art workflows](TOOLKIT.md).

## Start from an agreed idea

From the template, run `python tools/tato.py start ../MyGame --idea "Player pitch"`.
Open the new game and follow the [design review](DESIGN.md). Once the
player requests a playable version, choose a fitting starter in an
untouched blank game or use the camera module on its own.

```sh
python tools/tato.py kit
python tools/tato.py kit platformer
```

Adapt the starter to the chosen first build and update the replays.
Run `python tools/tato.py preview --test --open` to inspect the result.
The [offline preview](PREVIEW.md) uses Node.js for `--test`. Use `preview --open`
with Python alone or `test` and `run` for [desktop](BUILD.md).

A starter fills the blank `assets/scene.json`, `assets/scripts/main.lua`,
`web/controls.json` and `tests/playtests.json`, and adds two input replays.
It keeps your design and brief intact. If an existing game has custom
files, use a fresh blank folder for comparison and copy the parts you want.
The [camera module](../assets/scripts/tato/view.lua) works on its own.

In the original starter, move the teal shape to the gold marker.
Press **R** or controller **Y** to restart. A controller can move with
the left stick or D-pad.
[Web builds](WEB.md) expose equivalent touch controls. Edit the goal,
camera and replays once the basic test works.

## Platformer

`python tools/tato.py kit platformer`

Use **A/D** and **Space** or controller **A** to jump over the step.
The side camera looks along +Z. An XY quad follows the physical body.
A jump checks for ground with a short downward ray. For painted sprites,
give the quad a texture or [sheet](../source/Scene/README.md) and keep
the same collider. Try a longer jump without changing the obstacle.

## Top-down

`python tools/tato.py kit top-down`

**WASD** moves across the XZ floor. The camera points down with +Z at the
top of the screen. The horizontal player plane uses unlit color and nearest
filtering, useful for a crisp tile or sprite. Try smooth painted art with
`"filter": "linear"`. Test whether a path remains legible at phone size.

## Isometric

`python tools/tato.py kit isometric`

The orthographic view looks equally along all three world axes. **WASD**
maps to screen directions. Hold **W+D** for the straight route to the
marker. Flat shading keeps the sides of the geometry distinct. Try moving
the fixed camera and the movement heading together.

## First-person

`python tools/tato.py kit first-person`

Walk with **WASD**. Drag the mouse, use the arrow keys, right stick or
second touch pad to look around. The player body collides while hidden
from its eye-level view. This is a starting camera for first-person or
FPS-style movement. Try different fields of view and check the width
of the gate before adding surfaces and detail.

## Third-person

`python tools/tato.py kit third-person`

Move with **WASD** and turn with a drag, arrows, right stick or the second
touch pad. An orbit camera follows the pivot above the character. The
subject uses stepped lighting. Adjust the boom length in `view:follow`.
For tight spaces, raycast toward the proposed camera to shorten the boom
when a wall gets in the way.

## Chase

`python tools/tato.py kit chase`

Use **W/S** for forward and reverse, **A/D** for steering. The camera
stays behind the moving shape. Lane marks show how fast the world moves.
The initial controller sets velocity directly. Add momentum, suspension or
a different handling model when the player has chosen the driving feel.

## Materials

Camera, geometry, texture sampling and shading are independent. A game can
combine all four shading modes, use textured OBJ or glTF assets, draw
sprite sheets, or provide its own shaders.

| Visual property | What changes |
| --- | --- |
| `"shading": "smooth"` | Default lighting with the asset's vertex normals. Existing hard edges remain. |
| `"shading": "flat"` | Light each triangle with a face normal for a faceted surface. |
| `"shading": "cel"` | Quantize lighting into bands while preserving light colors. |
| `"shading": "unlit"` | Use the tint and texture without scene lights. World fog and post-processing still apply. |
| `"filter": "linear"` | Default smooth filtering with mipmaps. |
| `"filter": "nearest"` | Sample individual texels at the original resolution. Disable FXAA and align to the pixel grid for a crisp result. |

Use `quad` for a textured XY surface, `plane` for an XZ surface and
`sprite` for an unlit overlay in drawable pixels. Add `texture` under
`visual` for a textured surface. Follow the
[asset workflow](ASSETS.md) for credits. The [scene schema](../assets/scene.schema.json)
and `python tools/tato.py context` list every option.
