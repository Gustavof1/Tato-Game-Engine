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
The [reusable modules](../../assets/scripts/tato/README.md) provide
`require("tato.path")` for sampling routes, `require("tato.timeline")` for
camera tracks and scheduled events, and `require("tato.dialogue")` for
branching choices. Keep project-specific data and controllers alongside
`main.lua` in their own modules.

## When callbacks run

Callbacks are optional **global functions**. Returning a table
of methods or declaring a local function leaves the corresponding global
undefined. Native `Game` hooks run first in each phase.

| Callback | Timing | Typical work |
| --- | --- | --- |
| `start()` | Once after scene activation and successful reload | Resolve names, set the camera, start audio |
| `update(dt)` | Every 1/60 second, after particles advance and before components, animation and physics | Read input, change velocities, start clips |
| `draw()` | Once per rendered frame, after the scene, particles and sprites | Submit rectangles and text in drawing order |
| `snapshot()` | Once at the end of `--simulate` only | Return values for [playtest assertions](../../tests/README.md) |

Keep `snapshot` free of side effects. Return a flat table with string keys
and boolean, finite number or string values, such as `{score = score}`.
Omitting the callback leaves the simulation report's `state` object empty.

A rendered frame can contain zero or several simulation ticks. Read
`tato.pressed(key)` in `update` for one-shot actions. The engine retains a
tap until a tick runs and clears it at the end of that tick. Repeated reads
within one tick give the same answer. Use `tato.down(key)` for held input.
Call `tato.text` and `tato.rect` only in `draw` and submit them every frame.

## Binding guide

All functions below belong to `tato`. See [the declarations](../../docs/tato.lua)
for the full parameter lists, optional arguments and multiple return values.
Use finite numbers. Most entity functions raise an error for an unknown
name, even when a missing body, visual or clip has a separate fallback.

### Entities, controls and camera

- **Input.** Use `"W"`, `"Mouse1"` or `"Pad:a"` with `down` and `pressed`.
  Read controller axes with `axis("leftx")`. `mouse()` returns X and Y,
  and `size()` returns width and height. Both use drawable pixels, matching
  sprites and overlay text. The origin is the top left. See [input](../Platform/README.md).
- **Entities.** Names are case-sensitive. Check `exists(name)` before using
  a name that might be missing. `spawn(prototype, name, x, y, z)` creates
  a visible copy immediately and returns true, or false and a reason.
  A copy inherits the prototype's attachment and current animation pose,
  then advances independently. A missing prototype raises an error.
  `remove(name)` immediately deletes the entity and its body.
- **Transforms.** `position(name)` and `rotation(name)` return three numbers.
  Use `set_position` and `set_rotation` to move the entity and its body.
  World units are meters with Y up. Sprites use drawable pixels. For an
  attachment, transforms are local to the parent joint. Rotations use
  degrees. `set_scale` needs three positive values and leaves collision
  dimensions unchanged.
- **Appearance.** `set_color(name, r, g, b, a)` requires a visual and
  defaults alpha to 1. `set_visible(name, false)` hides it while physics
  and components continue. `set_frame(name, index)` selects a one-based
  frame across rows of `visual.sheet`. For manual control, leave `fps`
  at zero. A positive rate continues advancing from the selected frame.
- **Camera.** `set_camera(ex, ey, ez, tx, ty, tz, height)`
  sets eye and target. Omit height to preserve the projection, use zero
  for perspective or a positive orthographic height in meters. A world
  point passed to `project(x, y, z)` yields drawable X and Y or nil outside
  the view. Geometry occluding the point has no effect on this calculation.

### Skeletal animation

This standalone `main.lua` uses the `model` entity from the
[animation guide](../Animation/README.md). Supply your own animated GLB.
You can omit `visual.animation` to let the script start the first available
clip. Space cycles clips, P toggles pause and Home seeks to the beginning.

```lua
local model = "model"
local clips, index

function start()
    clips, index = tato.clips(model), 1
    assert(#clips > 0, "The model needs at least one transform clip")
    assert(tato.animate(model, clips[index]))
end

function update(dt)
    if tato.pressed("Space") then
        index = index % #clips + 1
        assert(tato.animate(model, clips[index], true, 1, 0.2))
    end
    if tato.pressed("P") then
        tato.pause_animation(model, not tato.animation(model).paused)
    end
    if tato.pressed("Home") then tato.seek_animation(model, 0) end
end

function draw()
    local state = tato.animation(model)
    tato.rect(12, 12, 320, 28, 0, 0, 0, 0.7)
    tato.text(18, 18, string.format("%s  %.2f / %.2f s",
        state.clip, state.time, state.duration))
end
```

- `clips(name)` and `joints(name)` return fresh one-based arrays, empty
  when unavailable. Joints include the root and helper nodes.
  `joint_position(name, joint)` returns world X, Y, Z or nil if the joint
  name is missing or ambiguous or the attachment cannot be resolved.
- `animate(name, clip, loop, speed, fadeSeconds)` restarts and unpauses.
  Defaults are the first clip, true, 1 and 0. An empty clip name also
  selects the first. Missing clips, negative speeds and negative fades
  return false without changing playback. A fade blends from the pose
  displayed at the time of the call.
- `animation(name)` returns a snapshot containing `clip`, `time`,
  `duration`, `paused` and `finished`. A one-shot holds its final pose.
  `pause_animation(name, paused)` affects both the clip and the fade.
  `seek_animation(name, seconds)` clamps to the duration, cancels a fade
  and samples immediately, even during a pause.

### Physics

- `velocity(name)` returns X, Y and Z in meters per second. `set_velocity`
  and `impulse(name, x, y, z)` require a dynamic body. Impulses act at
  the center of mass in newton-seconds. `gravity()` and
  `set_gravity(x, y, z)` read and write scene acceleration in m/s².
- `touching(first, second)` queries current overlap, including sensors,
  sleeping bodies and static pairs. It returns false for identical entities
  or missing bodies. Compare consecutive results for entry and exit.
- `raycast(x, y, z, dx, dy, dz, ignore)` uses a displacement with length
  and optionally ignores one named entity. A hit returns the closest
  name, X, Y, Z and fraction along the segment. A miss returns nil.
  See [physics](../Components/Physics/README.md).

### Lighting, particles and UI

- `set_sun(dx, dy, dz, r, g, b, intensity)` uses a nonzero direction
  pointing toward the sun. `set_light(index, x, y, z, r, g, b, intensity, radius)`
  updates an existing one-based entry in `environment.lights`. Supply a
  positive radius in meters and nonnegative RGB and intensity values.
- `emit(x, y, z, vx, vy, vz, r, g, b, a, size, seconds, screenSpace)`
  adds one [particle](../Components/Particles/README.md) with constant
  velocity and fading alpha. World cubes use meters and Y up. Pass true
  for screen squares in pixels with Y down. Use positive sizes and
  lifetimes. Both spaces share 4096 slots. Extra emissions are dropped.
  `clear_particles()` removes all live particles in the scene.
- `rect(x, y, width, height, r, g, b, a)` draws a filled rectangle.
  `text(x, y, message [, pixels])` draws white text with an optional font
  height of 1–512 drawable pixels. Use drawable pixels measured from the
  top left and RGBA values from 0 to 1. When `touch_controls()` is true,
  show larger labels and touch hints in place of keyboard shortcuts.
- `language(code)` selects a language declared in
  `assets/localization/localization.json`. `translate(source)` returns
  the translation or the original English string when unavailable.

### Sound and storage

Use `play(file, volume, loop)` for a project-relative sound on the
`sfx` bus. Volume defaults to 1 and looping defaults to false. To share
authored volume, loop and bus settings, define named cues in
[`assets/sounds.json`](../Audio/README.md) and call `cue(name)`. Append
all three coordinates to either form for spatial playback. Both return a
positive handle on success and zero on failure.

- `move_sound(handle, x, y, z)` moves a spatial source.
  `pause_sound(handle, paused)` preserves the playback cursor.
  `fade(handle, gain, seconds)` ramps over 0 to 3600 seconds. A gain of
  zero silences playback. Call `stop(handle)` to release a looping sound.
- `volume(gain)` sets master gain. `bus_volume(bus, gain)` controls
  `sfx`, `music`, `ambient`, `ui` or `voice`. These settings persist across
  scene changes. Use gains from 0 to 1. Pause, fade and bus changes
  return a boolean indicating success.

`save(slot, value)` writes a string of up to 4 MiB synchronously and
returns a boolean. Use 1–64 ASCII letters, digits, underscores or hyphens
for case-insensitive slot names. `load(slot)` tries the current and backup
copies, returning nil if neither is valid. An empty string is valid.
Write on meaningful changes, validate loaded values and keep secrets
out of [per-user storage](../Storage/README.md). For example, use these
helpers from callbacks to persist a bus gain.

```lua
local function restoreVolume()
    local gain = tonumber(tato.load("music_gain") or "")
    if gain and gain >= 0 and gain <= 1 then
        tato.bus_volume("music", gain)
    end
end

local function changeVolume(gain)
    if not tato.bus_volume("music", gain) then return false end
    return tato.save("music_gain", tostring(gain))
end
```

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

## Extending the API

The engine registers three function tables on the same global `tato`.
Choose the table that owns the operation.

| File | Responsibilities |
| --- | --- |
| [Script.cpp](Script.cpp) | Loading, callbacks, entities, input, camera, base audio, text, localization and scene changes |
| [Motion.cpp](Motion.cpp) | Animation, texture frames, gravity, impulses and overlap |
| [Services.cpp](Services.cpp) | Audio controls, storage, projection, rectangles, lights and particles |

[Bindings.h](Bindings.h) shares argument checks and access to the scene
context. Keep simulation logic in the native subsystem. Register each
function once, then update [the editor declarations](../../docs/tato.lua)
and this guide. A new group must also appear in `lua_api::groups` in
`Script.cpp`, which drives both runtime registration and the `--api`
function list. The bindings use the Lua C API from
[Lua.org and PUC-Rio](../../notices/lua.txt). Overlay drawing uses
[Dear ImGui](../../notices/imgui.txt).
