# Lua scripting

Set the top-level `script` field of a [scene](../Scene/README.md) to a
project-relative file such as `"assets/scripts/main.lua"`. Omit the field
to use the scene without Lua. Open the repository root in your editor so
Lua Language Server can find [docs/tato.lua](../../docs/tato.lua). That
file contains editor declarations only. Never load it from a game script.

**Run only trusted scripts.** The engine opens the standard Lua libraries,
including file access, OS functions and module loading. Review generated
scripts and dependencies before launching the project or pressing F5.
Scene validation cannot undo side effects such as file writes.

## First script

This example works with the floor and dynamic `box` in the
[scene example](../Scene/README.md). Add the `script` field there and save
the following as `assets/scripts/main.lua`.

```lua
local elapsed = 0

function start()
    assert(tato.exists("box"), "Expected a dynamic entity named box")
end

function update(dt)
    elapsed = elapsed + dt
    if tato.pressed("Space") then
        local x, y, z = tato.position("box")
        -- Include a small tolerance beyond the cube's half height.
        local below = tato.raycast(x, y, z, 0, -0.55, 0, "box")
        if below == "floor" then
            local vx, _, vz = tato.velocity("box")
            tato.set_velocity("box", vx, 4, vz)
        end
    end
end

function draw()
    tato.text(16, 16, string.format("Space to jump   %.1f s", elapsed))
end
```

The loader evaluates the file before installing the global `tato` table.
Keep top-level code to definitions, local state and imports. A call such as
`require("ui.labels")` resolves to `assets/scripts/ui/labels.lua`. Wait
until a callback to access `tato`, including inside imported modules.
Use a dot for calls, for example `tato.exists("box")`.

## When callbacks run

All three callbacks are optional **global functions**. Returning a table
of methods or declaring a local function leaves the corresponding global
undefined. Native `Game` hooks run first in each phase.

| Callback | Timing | Typical work |
| --- | --- | --- |
| `start()` | Once after scene activation and successful reload | Resolve names, set the camera, start audio |
| `update(dt)` | Every 1/60 second of simulation, before actor components and physics | Read input, change velocities, advance timers |
| `draw()` | Once per rendered frame, after the scene and sprites | Submit white text with `tato.text(x, y, message)` |

A rendered frame can contain zero or several simulation ticks. Read
`tato.pressed(key)` in `update` for one-shot actions. The engine retains a
tap until a tick runs and clears it at the end of that tick. Repeated reads
within one tick give the same answer. Use `tato.down(key)` for held input.
Call `tato.text` only in `draw` and submit the text again every frame.

## Binding guide

All functions below belong to `tato`. See [the declarations](../../docs/tato.lua)
for the full parameter lists, optional arguments and multiple return values.

- **Input.** Use `"W"`, `"Mouse1"` or `"Pad:a"` with `down` and `pressed`.
  Read controller axes with `axis("leftx")`. `mouse()` returns X and Y,
  and `size()` returns width and height. Both use drawable pixels, matching
  sprites and overlay text. The origin is the top left. See [input](../Platform/README.md).
- **Entities.** Names are case-sensitive. Check `exists(name)` before using
  a name that might be missing. `spawn(prototype, name, x, y, z)` creates
  a visible copy immediately and returns true, or false and a reason.
  A missing prototype raises an error. `remove(name)` immediately deletes
  the entity and its body.
- **Transforms.** `position(name)` and `rotation(name)` return three numbers.
  Use `set_position` and `set_rotation` to move the entity and its body.
  World units are meters with Y up. Rotations use degrees. `set_scale`
  needs three positive values and leaves collision dimensions unchanged.
- **Appearance.** `set_color(name, r, g, b, a)` requires a visual and
  defaults alpha to 1. `set_visible(name, false)` hides it while physics
  and components continue. `set_camera(ex, ey, ez, tx, ty, tz, height)`
  sets eye and target. Omit height to preserve the projection, use zero
  for perspective or a positive orthographic height in meters.
- **Physics.** `velocity(name)` returns X, Y and Z in meters per second.
  `set_velocity` requires a dynamic body. `raycast(x, y, z, dx, dy, dz, ignore)`
  uses a displacement with length, and optionally ignores one named entity.
  A hit returns the closest name, X, Y, Z and fraction along the segment.
  A miss returns nil. See [physics](../Components/Physics/README.md).
- **Audio.** `play(file, volume, loop)` takes a project-relative file.
  Volume defaults to 1 and looping defaults to false. Supply all three
  additional coordinates for spatial playback. A positive handle can be
  passed to `stop(handle)` or `move_sound(handle, x, y, z)`. Zero indicates
  playback failed. `volume(gain)` adjusts master gain from 0 to 1.
  See [audio](../Audio/README.md).
- **Localization.** `language(code)` selects a language declared in
  `assets/localization/localization.json`. `translate(source)` returns
  the translation or the original English string when unavailable.

## Scene changes and recovery

`tato.load_scene("assets/next.json")` queues a change for the next frame.
The current callback continues and the old scene can still draw. Return
after requesting a change to avoid further work on that scene. A later
request in the same frame replaces the earlier one. `tato.quit()` requests
shutdown and also lets the callback finish.

With developer tools enabled, F5 reloads the **active** scene from disk
and takes priority over pending scene changes. A successful replacement
stops old sounds and creates fresh actors, bodies and Lua state, including
module caches. Keep persistent data outside the scene if it must survive.

When a replacement fails during JSON parsing, asset preparation or Lua
definition loading, the previous scene remains available. Fix the file
and retry. On initial load there is no previous scene to restore. An error
inside a callback stops subsequent Lua callbacks for the active scene.
The error appears in the overlay and log. Fix the script and reload.

The [binding table](Script.cpp) uses the Lua C API from
[Lua.org and PUC-Rio](../../notices/lua.txt). Text uses
[Dear ImGui](../../notices/imgui.txt). When adding a binding, update its
implementation, editor declaration and this guide together.
