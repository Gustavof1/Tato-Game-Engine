# Tato Game Engine

Build a playable prototype with an AI assistant or by hand. Start with simple
shapes, controls, collisions and a short text HUD. Put it in a player's hands,
adjust the rules from feedback, then replace the shapes with art. Everything
in the C++17 engine, JSON scenes and Lua 5.4 scripts is editable. The engine
runs locally without an AI account, API key or specific editor.

## Play the prototype

1. Choose **Use this template** on GitHub and clone the new game repository.
   From a local template clone, you can also run `python tools/tato.py new ../MyGame`
   to [create a separate game folder](docs/WORKFLOW.md#start-locally). Open the game root.
2. Follow [Windows or Linux setup](docs/BUILD.md) once. Use Python 3.10+
   and the same [project script](tools/tato.py) for development and release.
   Use `python3` on Linux or `py -3` on Windows if needed.

```sh
python tools/tato.py doctor
python tools/tato.py test
python tools/tato.py run
```

The first build fetches nine pinned source archives and compiles the engine.
Further builds reuse that work. **Move the teal cube to the yellow pad.** Go
around the barrier or jump over it. Falling off the platform restarts the scene.

| Action | Keyboard | Controller |
| --- | --- | --- |
| Move | WASD or arrow keys | Left stick or D-pad |
| Jump | Space | A |
| Restart | R | Y |

**F1** inspects entities, clips and timings. **F2** outlines colliders and
sensors. **F5** reloads the scene, Lua, shaders and assets from disk.
Inspector edits are temporary. The preview uses no external art or audio.
Replace its [scene](assets/scene.json), [script](assets/scripts/main.lua),
[translations](assets/localization/pt-BR.json) and [playtests](tests/README.md)
when starting your own game. For a blank scene use `{"entities":[]}`.

## Work with an AI assistant

Give the assistant [AGENTS.md](AGENTS.md), the [project brief](docs/PROJECT.md)
and your idea. The [studio workflow](docs/WORKFLOW.md) includes a first prompt
and a playtest checklist. Keep a short record of the current question, feedback
and next change so another assistant can continue the work.

| Task | Command from the project root |
| --- | --- |
| Discover features, modules and Lua signatures without compiling | `python tools/tato.py context` |
| Look up arguments and results for one Lua function | `python tools/tato.py context raycast` |
| Build after native changes | `python tools/tato.py build` |
| Validate JSON, credits, Lua syntax and scene references | `python tools/tato.py check` |
| Get positions, shapes and collider dimensions | `python tools/tato.py inspect` |
| Replay a jump and inspect the final game state | `python tools/tato.py simulate --ticks 132 --input tests/jump.json` |
| See the colliders mid-jump in `out/preview.png` | `python tools/tato.py capture --ticks 63 --input tests/jump.json --colliders` |
| Install a standalone desktop folder | `python tools/tato.py package MyGame` |

For data-only edits, add `--no-build` to reuse a current executable, for
example `python tools/tato.py test --no-build`. [Test and capture](source/Tools/README.md)
execute trusted game scripts. Lua has standard file and OS access. Review
generated code and imports before running them.

Use the [authoring guide](docs/AUTHORING.md) to choose between data, Lua,
native code and existing libraries. The [editor declarations](docs/tato.lua)
list parameters, units and results. When the design is ready for art, follow
the [asset guide](docs/ASSETS.md) for player-supplied files, library assets,
original creations and authorized AI services.

## What you can build on

| Area | Included | Where to start |
| --- | --- | --- |
| Scenes | Named entities, transforms, scene changes, validation, hot reload | [Scene format](source/Scene/README.md) · [Schema](assets/scene.schema.json) |
| Animation | GLB/glTF skeletons, GPU skinning, clip playback, crossfades, joint queries and attachments | [Animation](source/Animation/README.md) |
| Graphics | OpenGL 3.3, perspective and orthographic cameras, primitives, GLB/glTF and OBJ, textures, sprite sheets and culling | [Renderer](source/Renderer/README.md) |
| Effects | Sun shadows, point lights, sky, fog, tone mapping, FXAA and particles | [Shaders](shaders/README.md) · [Particles](source/Components/Particles/README.md) |
| Behavior | Lua 5.4, reusable behaviors, paths, timelines, dialogue, native hooks and fixed 60 Hz updates | [Lua API](source/Scripting/README.md) · [Modules](assets/scripts/tato/README.md) · [C++](source/README.md) |
| Physics | Jolt bodies, boxes, capsules, spheres, sensors, materials, overlap queries, impulses and raycasts | [Physics](source/Components/Physics/README.md) |
| Input and UI | Keyboard, mouse, controller, action mappings, screen widgets and projected labels | [Input](source/Platform/README.md) · [UI](docs/UI.md) |
| Sound | Positional audio, named cues, mix buses and fades | [Audio](source/Audio/README.md) · [Schema](source/Audio/sounds.schema.json) |
| Services | Save slots with backup recovery, translations and background jobs | [Storage](source/Storage/README.md) · [Localization](assets/localization/README.md) · [Threading](source/Threading/README.md) |
| Developer tools | JSON inspection, fixed-tick replays, game state assertions, PNG capture, timings, collider overlays and hot reload | [Tooling](source/Tools/README.md) |

The desktop presets target Windows x64 and Linux x64. Other platforms require
compatible window, graphics and dependency support. Supply your own models,
clips, sound files and game logic in a project created from this template.
The [animation guide](source/Animation/README.md#import-limits) describes rig limits.

The [deployment guide](docs/BUILD.md#deploy-a-game) covers desktop runtime
requirements and the [third-party credits](THIRD_PARTY.md) shipped with a game.
