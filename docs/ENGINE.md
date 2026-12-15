# Engine reference

For a new game, begin with [your idea](../README.md#start-with-your-idea)
and [Design Studio](DESIGN.md). Use this reference for the included
movement example, development commands and engine capabilities.

For a specific perspective, see the six [camera starters](KITS.md).
For a game that runs from a link, follow [web setup](WEB.md).

## Play the engine preview

From a fresh Tato download, run `python tools/tato.py preview --open`
with Python 3.10+ for the [offline example](PREVIEW.md). Add `--test`
with Node.js to verify movement and collisions first.

For desktop development, follow these steps.

1. Choose **Use this template** on GitHub and clone the new game repository.
   From a local template clone, you can also run `python tools/tato.py new ../MyGame`
   to [create a separate game folder](WORKFLOW.md#start-locally). Add
   `--blank` for a new design without the preview. Open the game root.
2. Follow [Windows or Linux setup](BUILD.md) once. Use Python 3.10+
   and the same [project script](../tools/tato.py) for development and release.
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
Replace its [scene](../assets/scene.json), [script](../assets/scripts/main.lua),
[translations](../assets/localization/pt-BR.json) and [playtests](../tests/README.md)
when starting your own game. For a blank scene use `{"entities":[]}`.

## Work with an AI assistant

Give the assistant [AGENTS.md](../AGENTS.md), the [project brief](PROJECT.md)
and your idea. The [studio workflow](WORKFLOW.md) includes a first prompt
and a playtest checklist. Keep a short record of the current question, feedback
and next change so another assistant can continue the work.

| Task | Command from the project root |
| --- | --- |
| Start a separate game from a pitch | `python tools/tato.py start ../MyGame --idea "Pitch"` |
| Resume an existing game | `python tools/tato.py status` |
| Turn a pitch into an outline in a game without a plan | `python tools/tato.py design init --title "Title" --idea "Pitch"` |
| Test and bundle an offline game | `python tools/tato.py preview --test` |
| Render an authored proposal as HTML and Markdown | `python tools/tato.py design build` |
| Record a returned review and see the remaining decisions | `python tools/tato.py design import "review.html"` |
| Continue in an empty workspace with only a saved HTML | `python tools/tato.py design resume "review.html"` |
| See current feedback and first-playtest scope | `python tools/tato.py design status` |
| Discover features, modules and Lua signatures without compiling | `python tools/tato.py context` |
| Look up arguments and results for one Lua function | `python tools/tato.py context raycast` |
| Build after native changes | `python tools/tato.py build` |
| Validate JSON, credits, Lua syntax and scene references | `python tools/tato.py check` |
| Get positions, shapes and collider dimensions | `python tools/tato.py inspect` |
| Replay a jump and inspect the final game state | `python tools/tato.py simulate --ticks 132 --input tests/jump.json` |
| See the colliders mid-jump in `out/preview.png` | `python tools/tato.py capture --ticks 63 --input tests/jump.json --colliders` |
| Install a standalone desktop folder | `python tools/tato.py package MyGame` |
| List the starter cameras and controls | `python tools/tato.py kit` |
| Build and serve a browser playtest | `python tools/tato.py web MyGame --serve` |
| Pack the web game with an index page at the root | `python tools/tato.py web MyGame --archive` |

For data-only edits, add `--no-build` to reuse a current executable, for
example `python tools/tato.py test --no-build`. [Test and capture](../source/Tools/README.md)
execute trusted game scripts. Lua has standard file and OS access. Review
generated code and imports before running them.

Use the [authoring guide](AUTHORING.md) to choose between data, Lua,
native code and existing libraries. The [editor declarations](tato.lua)
list parameters, units and results. When the design is ready for art, follow
the [asset guide](ASSETS.md) for player-supplied files, library assets,
original creations and authorized AI services.

## What you can build on

| Area | Included | Where to start |
| --- | --- | --- |
| Game design | Portable HTML proposals, individual choices and notes, review history, Markdown GDD, English and Brazilian Portuguese controls | [Design Studio](DESIGN.md) · [Agent skill](../.agents/skills/tato-game-engine/SKILL.md) |
| Scenes | Named entities, transforms, scene changes, validation, hot reload | [Scene format](../source/Scene/README.md) · [Schema](../assets/scene.schema.json) |
| Animation | GLB/glTF skeletons, GPU skinning, clip playback, crossfades, joint queries and attachments | [Animation](../source/Animation/README.md) |
| Graphics | OpenGL 3.3 and WebGL 2, perspective and orthographic cameras, world sprites, GLB/glTF and OBJ, texture filters, sprite sheets and culling | [Renderer](../source/Renderer/README.md) · [Art styles](KITS.md#materials) |
| Effects | Sun shadows, point lights, sky, fog, tone mapping, FXAA and particles | [Shaders](../shaders/README.md) · [Particles](../source/Components/Particles/README.md) |
| Behavior | Lua 5.4, reusable behaviors, paths, timelines, dialogue, native hooks and fixed 60 Hz updates | [Lua API](../source/Scripting/README.md) · [Modules](../assets/scripts/tato/README.md) · [C++](../source/README.md) |
| Physics | Jolt bodies, boxes, capsules, spheres, sensors, materials, overlap queries, impulses and raycasts | [Physics](../source/Components/Physics/README.md) |
| Input and UI | Keyboard, mouse, controller, action mappings, screen widgets and projected labels | [Input](../source/Platform/README.md) · [UI](UI.md) |
| Sound | Positional audio, named cues, mix buses and fades | [Audio](../source/Audio/README.md) · [Schema](../source/Audio/sounds.schema.json) |
| Services | Save slots with backup recovery, translations and background jobs | [Storage](../source/Storage/README.md) · [Localization](../assets/localization/README.md) · [Threading](../source/Threading/README.md) |
| Developer tools | JSON inspection, fixed-tick replays, game state assertions, PNG capture, timings, collider overlays and hot reload | [Tooling](../source/Tools/README.md) |

The desktop presets target Windows x64 and Linux x64. The web target
compiles the same game to WebAssembly for desktop and mobile browsers
with WebGL 2. Supply your own models,
clips, sound files and game logic in a project created from this template.
The [animation guide](../source/Animation/README.md#import-limits) describes rig limits.

The [deployment guide](BUILD.md#deploy-a-game) covers desktop runtime
requirements and the [third-party credits](../THIRD_PARTY.md) shipped with a game.
