# Inspection, simulation and capture

Use the project wrapper from the repository root. Replace example paths
with files from your project. The [build guide](../../docs/BUILD.md) covers
setup, caching and deployment.

```sh
python tools/tato.py context raycast
python tools/tato.py check
python tools/tato.py api
python tools/tato.py inspect assets/scene.json
python tools/tato.py model assets/models/rig.glb
```

## Read-only inspection

Before compiling, use `context` to list supported shapes, colliders,
modules and signatures. Pass a callback or binding name such as `start`,
`raycast` or `tato.raycast` for the exact signature, parameter annotations,
units and returns from [the editor declarations](../../docs/tato.lua).
The live `api` report below lists what the binary actually registered.

The launcher also accepts a direct option in place of the project directory.
It uses the current working directory as the project root and emits one JSON
object on standard output. Success returns 0 with `ok: true`. Failure returns
1 with `ok: false` and an `error` string. These four options skip script
execution, window and device setup, and save access. Use trusted model
bundles. Assimp reads sidecar files.

| Option | Success fields | Use |
| --- | --- | --- |
| `--api` | `functions` | Names from the actual Lua registration tables, without the `tato.` prefix. Use [tato.lua](../../docs/tato.lua) for parameters and units. |
| `--check-lua` | `scripts` | Count of Lua files parsed recursively under `assets/scripts/`. Includes modules even if the active scene never loads them. The wrapper includes this in `check`. |
| `--inspect-model path` | `meshes`, `instances`, `joints`, `clips` | Each clip has `name` and duration in `seconds`. The ordered joints include helper nodes. Empty or duplicate names are unsuitable for lookups. |
| `--inspect [scene]` | `scene`, `script`, `entities`, `models`, `cues` | Defaults to `assets/scene.json`. Models are keyed by project path. Entities include names, visibility and positions. When present, see the shape, body, resolved collider dimensions, sensor flag, mesh and clip. |

The scene command uses the engine parser, verifies explicitly named textures
and cue files exist, parses the Lua entry file, imports models and resolves
clips and joint attachments. It skips required Lua modules, callback behavior,
audio and image decoding, GPU upload, shader compilation and live physics.
Use a binary corresponding to the source revision under review. A successful
report alone cannot establish runtime compatibility.

## Headless simulation

Run a short logic check before a playtest. **Use only trusted scripts.**
Simulation and capture execute Lua, including top-level imports, with
standard file and OS access. Tato's [save functions](../Storage/README.md)
use empty in-memory slots that disappear after each invocation. Lua
`print` and normal `io.write` output go to standard error.

```sh
python tools/tato.py simulate --ticks 120
python tools/tato.py simulate --ticks 132 --scene assets/scene.json --input tests/jump.json
```

The executable accepts `--simulate [ticks] [scene.json] [input.json]`. It
defaults to 120 ticks of `assets/scene.json` with all buttons released.
Choose 0 to check initialization and `start` alone. The maximum is 36,000
ticks. The shared 60 Hz loop advances particles, Lua `update(dt)`, actor
components, animation and Jolt physics. It stops after the requested ticks,
on a quit request or at the first queued scene transition. Each invocation
starts fresh. Use a fixed seed in randomized test scripts and tolerances for
floating-point assertions.

The [starter replay](../../tests/jump.json) combines movement and a jump.
A replay contains changes in strictly increasing tick order. To isolate
the jump, save the following as `tests/tap.json` and use `--input tests/tap.json`.
This lets the scene settle for one second before a one-tick Space tap.

```json
[
  { "tick": 61, "down": ["Space"] },
  { "tick": 62, "down": [] }
]
```

Each change replaces the complete set of [held buttons](../Platform/README.md)
before that update, starting with tick 1. Held inputs persist until the next
change. `pressed` fires on a new press only. Optionally include `"mouse": [x, y]`
in a change. The cursor starts at (0, 0) and retains the last position in a
1280 × 720 virtual viewport. Optionally supply `"axes": {"leftx": 0.8}` for
a complete set of nonzero stick or trigger values. The set persists across
button changes. Use `"axes": {}` to clear it. See [the controller
route](../../tests/controller.json) and [supported ranges](../Platform/README.md).

Read `ticks`, `quit` and `nextScene` to confirm how far the run advanced.
Look up the final state in `entities` by name. Each record has `position`
(local for attachments), `visible`, plus `velocity` for dynamic bodies and
`clip` and `time` in seconds for active clips. For the isolated tap, compare
tick 60 to tick 75 to confirm the jump moved the body up.
The optional [Lua snapshot](../Scripting/README.md#when-callbacks-run)
returns game-defined values in `state`. Use [replay assertions](../../tests/README.md)
for rules that cannot be inferred from positions or visibility. An error in
`start` or `update` identifies the callback or failing tick.

Simulation skips custom native game hooks, `draw`, graphics, physical input
and the audio device. Exercise those paths in the live application.

## Capture a frame

```sh
python tools/tato.py capture
python tools/tato.py capture assets/scene.json --ticks 63 --input tests/jump.json --colliders
```

The executable accepts `--capture [scene.json] [ticks] [input.json] [--colliders]`.
It opens a hidden OpenGL window, advances the same simulation and renders
the scene, effects and Lua `draw()` once. The default is the initial frame,
before any ticks. Each capture replaces `out/preview.png`. Copy it elsewhere
before the next call to compare changes. Capture needs a [graphics
session](../../docs/BUILD.md) and skips physical input, audio playback and
custom native game hooks. Check controls, sound and frame pacing in the live app.

## Live diagnostics

With `TATO_TOOLS` enabled, F1 shows CPU wall times for simulation (including
physics), physics alone and scene draw submission. The timers sum all fixed
ticks in the displayed frame and skip clock reads while closed. Timings exclude
buffer swap and do not measure GPU execution. Draw counters count geometry
submissions in the main and shadow passes, excluding fullscreen passes and
ImGui. The cull count includes rejected rigid parts in both passes.

Expand an entity to edit its transform or color temporarily. For models with
clips, select one by name, pause it and drag the seconds slider to inspect
poses. F2 toggles the same outlines as `capture --colliders`. Static bodies
are blue, dynamic bodies green and sensors pink, even on invisible entities.
F5 rebuilds the scene from disk. These controls never write edits back.
