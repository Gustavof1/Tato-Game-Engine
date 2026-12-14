# Engine inspection

The launcher accepts a single inspection option in place of the project
directory. Run from the project root. Use the executable from the matching
[build preset](../../docs/BUILD.md) or the installed package. Replace model
paths with files from your own project.

```powershell
.\build-windows\bin\Release\Tato.exe --api
.\build-windows\bin\Release\Tato.exe --inspect
.\build-windows\bin\Release\Tato.exe --inspect-model assets/models/rig.glb
```

```sh
./build-linux/bin/Release/Tato --inspect assets/scene.json
```

Read one JSON object from standard output. Check the exit status and `ok`
first. Success returns 0. Failure returns 1 with an `error` string. The
commands don't create a window, initialize audio, execute scripts, or write
project or save files. Use trusted model bundles. Assimp reads sidecar files.

| Option | Success fields | Use |
| --- | --- | --- |
| `--api` | `functions` | Names from the actual Lua registration tables, without the `tato.` prefix. Use [tato.lua](../../docs/tato.lua) for parameters and units. |
| `--inspect-model path` | `meshes`, `instances`, `joints`, `clips` | Each clip has `name` and duration in `seconds`. The ordered joints include helper nodes. Empty or duplicate names are unsuitable for lookups. |
| `--inspect [scene]` | `scene`, `script`, `entities`, `models`, `cues` | Defaults to `assets/scene.json`. Models are keyed by project path. Entries include the same metadata as model inspection. Entities include names and visibility plus the mesh and selected clip where applicable. |

The scene command uses the engine parser, verifies explicitly named textures
and cue files exist, parses the Lua entry file, imports models and resolves
clips and joint attachments. It skips required Lua modules, callback behavior,
audio and image decoding, GPU upload, shader compilation and live physics.
Use a binary corresponding to the source revision under review. A successful
report alone cannot establish runtime compatibility.

## Live diagnostics

With `TATO_TOOLS` enabled, F1 shows CPU wall times for simulation (including
physics), physics alone and scene draw submission. The timers sum all fixed
ticks in the displayed frame and skip clock reads while closed. Timings exclude
buffer swap and do not measure GPU execution. Draw counters count geometry
submissions in the main and shadow passes, excluding fullscreen passes and
ImGui. The cull count includes rejected rigid parts in both passes.

Expand an entity to edit its transform or color temporarily. For models with
clips, select one by name, pause it and drag the seconds slider to inspect
poses. F5 rebuilds the scene from disk. These controls never write edits back.
