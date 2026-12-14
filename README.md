# Tato Game Engine

A C++17 starter engine for building desktop games with an AI coding assistant or by hand.
The engine is a static library, `Tato::Engine`. A small launcher loads one JSON scene and
an optional Lua script. You can edit every engine layer. No model, account or API key
is needed to run the engine.

## Start a project

1. Select **Use this template** on GitHub to create a separate repository for a game.
   Clone that repository and open its root in your editor.
2. Follow the [Windows or Linux setup guide](docs/BUILD.md). The first configure
   downloads nine pinned dependencies. The two single-header libraries are included.
3. In the preview, a teal cube settles on a platform. Press **Space** or a controller's
   **A** button to lift it. **F1** opens a live inspector. **F5** reloads the active
   scene, shaders, models, textures, sound cues, translations and scripts from disk.
4. Change [the scene](assets/scene.json) or [the script](assets/scripts/main.lua).
   For a completely empty project replace the scene with `{"entities":[]}`.
   The preview has no external art or audio and no special handling in the engine.

F1 can also select, pause and scrub embedded clips and show frame timings.
Inspector changes are temporary. Save edits in the project files before reloading.
The [deployment guide](docs/BUILD.md#deploy-a-game) covers disabling developer
shortcuts and packaging an executable with its data and third-party notices.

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
| Developer tools | JSON inspection, F1 inspector with CPU timings and draw counts, F5 reload | [Tooling](source/Tools/README.md) |

The desktop presets target Windows x64 and Linux x64. Other platforms require
compatible window, graphics and dependency support. Supply your own models,
clips, sound files and game logic in a project created from this template.
The [animation guide](source/Animation/README.md#import-limits) describes rig limits.

## Working with an AI assistant

Start with [AGENTS.md](AGENTS.md) and [the authoring guide](docs/AUTHORING.md).
The scene and audio schemas describe authorable data. [Lua declarations](docs/tato.lua)
describe parameters, return values and units. The launcher can list registered
functions with `--api`, inspect scene references with `--inspect` and report
actual clip and joint names with `--inspect-model`. See [usage and limits](source/Tools/README.md).

Tato uses established libraries for import, animation sampling, audio, input
and physics. Agents can compose them through JSON and Lua or change the C++
adapters when reusable functionality is missing. No AI service is required.

Review generated scripts before loading them. Lua has standard file and OS access.
Use trusted local content. See [third-party credits](THIRD_PARTY.md) for library
versions, attribution and the notices shipped by the install step.
