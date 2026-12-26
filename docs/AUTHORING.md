# Authoring games with Tato

Start with the [playtest workflow](WORKFLOW.md) and the current
[brief](PROJECT.md). Use untextured shapes, simple collisions and text
while deciding how the game should play. Choose the smallest layer that can
express the idea and keep the engine reusable for the next project.

| Goal | Entry point | Feedback |
| --- | --- | --- |
| Place a rig, set its initial clip, change lighting or choose a camera | [Scene](../assets/scene.json) and [schema](../assets/scene.schema.json) | Save and press F5 |
| Change animation, define controls, rules or a HUD | [Lua script](../assets/scripts/main.lua) and [API declarations](tato.lua) | Save and press F5 |
| Change how materials are shaded | [Vertex](../shaders/surface.vert) and [fragment](../shaders/surface.frag) shaders | Save and press F5 |
| Add native behavior or call a library | [Launcher](../app/Main.cpp), [hooks](../source/Engine.h) and [components](../source/Components/README.md) | Rebuild |
| Expose a new engine feature to game scripts | [Binding groups](../source/Scripting/Bindings.h), [Lua hints](tato.lua) and [scripting guide](../source/Scripting/README.md) | Rebuild |
| Add a platform | [Window and input](../source/Platform/), [renderer](../source/Renderer/), [dependencies](../cmake/Dependencies.cmake) and [presets](../CMakePresets.json) | Build and verify on that target |

## Choose how to implement a feature

First look for a Tato function, schema field or [reusable Lua module](../assets/scripts/tato/README.md).
For creative work, run `python tools/tato.py toolkit` or add one topic
such as `python tools/tato.py toolkit effects`. Choose from `2d`, `3d`,
`effects`, `audio` and `ui`. The [creative toolkit](TOOLKIT.md) shows
how artists and agents can exchange work through supported file formats.
Use [local media tools](MEDIA.md) to prepare assets when needed.

If a capability is missing, decide who should own the complexity.

| Situation | Approach | Example |
| --- | --- | --- |
| Established algorithms, file formats, hardware or operating system integration | Reuse a maintained library behind a small engine API. Verify the pinned version's actual headers. | Assimp reads glTF, Ozz samples and blends, Jolt resolves contacts, miniaudio mixes voices, SDL2 handles devices. |
| A small, well-defined transformation specific to the engine | Write a focused adapter with explicit inputs, units and error behavior. | Map joint names to poses, convert a world point to pixels, verify a sound cue. |
| Behavior likely to change during design | Compose existing APIs in a Lua module with instance-local state. | Decide when to switch clips, map an input action or sequence a camera move. |
| Expensive custom code or native integration | Use the native game target first. Promote a capability to the engine once it has a clear game-independent interface. | A project-specific controller that later yields a reusable movement helper. |

For a new library, compare platform coverage, maintenance, license and notices,
download and build cost, runtime cost and the effort of a local implementation.
Avoid a second library for an operation an existing dependency already handles.
Keep library types private where possible. A feature belongs in this template
when another project can use it without knowing a character, level or game rule.

## Give an agent reliable context

- Read [the brief](PROJECT.md) and the current design. For a new game,
  confirm whether the player wants a fast block test with no finished art
  or wants to skip blocks and play with graphics in the first scene.
  If the look is open, offer two or three example images of the same
  moment, invite references or work from a description. Keep collision
  shapes independent of the visible art.
- Open the root in a Lua Language Server editor. [The workspace config](../.luarc.json)
  resolves `require("tato.ui")` against `assets/scripts/tato/ui.lua` and includes
  the engine declarations. Never import the editor declarations at runtime.
- Run `python tools/tato.py context` for a concise feature list. Use
  [inspection](../source/Tools/README.md) to check real paths, clip names,
  colliders and script registrations. Run `python tools/tato.py test` after
  edits and keep the [playtests](../tests/README.md) aligned with the rules.
- Keep one entry script per scene. Put each independent behavior or screen
  in a named module. Pass dependencies and state into constructors. Keep
  lasting preferences in [storage](../source/Storage/README.md) and resolve
  entity names again in `start` after a scene change or F5.
- Review the engine's [frame order](../source/README.md) before scheduling
  work. Use seconds for clocks, meters for world coordinates and drawable
  pixels for UI. A camera change affects world rendering and projected labels.

## Add an animated model

For a first scene with graphics or a later art pass, place a
[credited](ASSETS.md) rigged GLB under `assets/models/`. Check clip and
node names with `python tools/tato.py model --portable assets/models/rig.glb`
using Node.js, or omit `--portable` for the native importer. Use
[the scene example](../source/Scene/README.md#animation-and-joint-attachments)
to set an initial clip or attach an object to a joint. For a transition,
call this function once when the desired animation changes.

```lua
local function transition(entity, nextClip)
    if not tato.exists(entity) then return false end
    if tato.animation(entity).clip == nextClip then return true end
    return tato.animate(entity, nextClip, true, 1, 0.15)
end
```

A successful call starts a 150 ms fade. Calling `animate` every tick would
restart playback. Handle a false result by checking `tato.clips(entity)`.
The visual pose, joint positions and physics body have separate purposes.
See [animation limits](../source/Animation/README.md#import-limits).

## Example change for a 2D game

Replace `assets/scene.json` with this data. Sprites are centered in drawable pixels
with Y increasing downward. Positive scale sets the rectangle's width and height.
No external images are needed.

```json
{
  "$schema": "./scene.schema.json",
  "title": "2D canvas",
  "script": "assets/scripts/main.lua",
  "entities": [
    {
      "name": "cursor",
      "position": [80, 80, 0],
      "scale": [32, 32, 1],
      "visual": { "shape": "sprite", "color": [0.3, 0.9, 0.8, 1] }
    }
  ]
}
```

Replace the starter script at the same time. The two files share the entity name.

```lua
function update(dt)
    local x, y = tato.mouse()
    tato.set_position("cursor", x, y, 0)
    local size = tato.down("Mouse1") and 48 or 32
    tato.set_scale("cursor", size, size, 1)
end
```

To use a texture, put a PNG in `assets/images/`, add its project-relative path
as the visual's `texture` and use a white tint. For 3D, use meters and Y up.
Attach a `mesh` visual to import GLB or OBJ files. See the
[scene examples](../source/Scene/README.md) for collision and camera options.

## A prompt for an assistant

> Read AGENTS.md and docs/PROJECT.md. I want a top-down game where I rescue
> lost hikers with a radio. Give me an interactive HTML design review first.
> Show how a controller would work and let me compare a fixed camera with a
> scrolling view. Show the same rescue in two styles so I can choose.
> Once I ask to play, skip the block test and use that style in the first
> scene. Write the rules in Lua and build and test with tools/tato.py.

Include any fixed requirements. Use the [GDD](DESIGN.md) to explore open
choices like controls, camera, platforms and win conditions. Check the spelling
of every entity, path and function against the actual files. Review script
imports and file access before running generated content.

## Extend the engine deliberately

For a new authorable field, add its default to the owning type, update the
scene parser's allowlist and validation, and update the JSON schema. Decide
what should happen on spawn and reload. Expose dynamic behavior through Lua
when useful. Document the units and provide a short example.

For a new platform, first check the window and graphics context, input,
filesystem, compiler and dependency availability. Then add its preset,
packaging rules and launch instructions. Record a manual smoke check on the
target before promising support.
