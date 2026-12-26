# Tagged 2D animation

Turn an artist's [Aseprite](https://github.com/aseprite/aseprite) export
into one regular PNG atlas and a Lua module that plays named clips.
Keep the original frame timings and restore trimmed frames to a common
canvas so the sprite stays planted. The same files work on Windows, Linux
and the web. Only the machine importing the artwork needs
[Pillow](MEDIA.md). An existing export is enough.

For a simple sequence of numbered PNGs with one playback rate, use
[`media sheet`](MEDIA.md) instead. For a rigged 3D character, see
[animated models](AUTHORING.md#add-an-animated-model).

## Export the timeline

Name the poses in the timeline with tags such as `Idle`, `Run` and
`Land`. Export one flattened sprite, all frames, with a PNG sheet and
JSON data including frame tags. Keep both files in the same private
working directory outside `assets/` and `shaders/`. For an existing
Aseprite installation on PATH, this is an example
[export command](https://www.aseprite.org/docs/cli/#list-tags).

```sh
aseprite -b art/hero.aseprite --list-tags --format json-array --sheet art/hero.png --data art/hero.json
python tools/tato.py animation art/hero.json hero
```

The second command only needs the exported JSON and PNG. Its last
argument is a new lowercase identifier for the files.

- `assets/images/hero.png` contains all the poses. Credit this image
  in [the asset manifest](ASSETS.md).
- `assets/scripts/animations/hero.lua` samples the clips. Keep the
  generated code together with its matching sheet.
- The command prints JSON with clip names, duration per cycle in
  milliseconds, frame size and a complete `visual` to paste into the
  sprite's entity in `assets/scene.json`. Leave `sheet.fps` at zero.
  Set `scale` to the desired display size, e.g. `[96, 96, 1]`.

Existing files are protected. To compare a revision, import it under a
fresh name like `hero_v2` and update both the visual and the Lua import.

## Play a clip

Use the exact tag name and a separate clock for each character. This
example expects an entity named `hero` and an animation named `Run`.

```lua
local Hero = require("animations.hero")
local tick = 0

local function pose()
    local index = Hero.frame("Run", tick)
    tato.set_frame("hero", index)
end

function start()
    tick = 0
    pose()
end

function update()
    tick = tick + 1
    pose()
end
```

Reset the clock to zero on a transition. For a one-shot landing, call
`local index, finished = Hero.frame("Land", tick, true)`. The first
return value is a one-based Tato frame. The second turns true after
the last pose has played for its full duration. Keep showing that pose or
switch to the next state. Use the collision event to start a landing.

## Check timing and layout

- `tick` counts 60 Hz updates since entering the clip. Timing uses
  accumulated milliseconds from the export, avoiding drift on holds such
  as 40 ms. For example, a 40/80/30 ms sequence restarts every nine ticks.
  Poses shorter than one tick may disappear. The importer warns about those.
- JSON arrays and hashes follow export order. Prefer arrays if another
  tool rewrites the JSON. Missing tags give one clip called `default`.
  Each tag plays independently, even when its frames overlap another tag.
- Forward and reverse support finite repetitions. Zero cycles means loop
  forever. Ping-pong and reverse ping-pong loop without repeating the
  endpoints. Use explicit forward poses for a finite ping-pong, including
  the final resting pose. Slices, custom pivots, rotation, split layers
  and tag nesting rules are outside this importer.
- Use a single static PNG up to 16 megapixels, at most 4,096 poses and
  a common original canvas. Restored cells must fit a 4,096 × 4,096
  texture. Check the actual phone and GPU limits for your targets.
- Run `python tools/tato.py check --static` and replay the animation in
  the scene. Inspect a full loop, a clip change and a final pose. Compare
  the feet against the ground and confirm the collision timing stayed put.
