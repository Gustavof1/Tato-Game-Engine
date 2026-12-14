# Tato Game Engine

A C++17 starter engine for building desktop games with an AI coding assistant or by hand.
The engine is a static library, `Tato::Engine`. A small launcher loads one JSON scene and
an optional Lua script. You can edit every engine layer. No model, account or API key
is needed to run the engine.

## Start a project

1. Select **Use this template** on GitHub to create a separate repository for a game.
   Clone that repository and open its root in your editor.
2. Follow the [Windows or Linux setup guide](docs/BUILD.md). The first configure
   downloads eight pinned dependencies. The two single-header libraries are included.
3. In the preview, a teal cube settles on a platform. Press **Space** or a controller's
   **A** button to lift it. **F1** opens a live inspector. **F5** reloads the active
   scene, shaders, models, textures, translations and scripts from disk.
4. Change [the scene](assets/scene.json) or [the script](assets/scripts/main.lua).
   For a completely empty project replace the scene with `{"entities":[]}`.
   The preview has no external art or audio and no special handling in the engine.

F1 changes are temporary. Save edits in the project files before reloading.
The [deployment guide](docs/BUILD.md#deploy-a-game) covers disabling developer
shortcuts and packaging an executable with its data and third-party notices.

## What you can build on

| Area | Included | Where to start |
| --- | --- | --- |
| Scenes | Named entities, transforms, scene changes, validation, hot reload | [Scene format](source/Scene/README.md) · [Schema](assets/scene.schema.json) |
| Graphics | OpenGL 3.3, perspective and orthographic cameras, lit cubes and planes, static GLB/glTF and OBJ meshes, textures, sprites and text | [Renderer](source/Renderer/README.md) · [Shaders](shaders/) |
| Behavior | Lua 5.4, native hooks, reusable C++ components and a 60 Hz fixed update | [Lua API](source/Scripting/README.md) · [C++](source/README.md) |
| Simulation | Jolt static and dynamic box colliders, gravity, velocity and raycasts | [Physics](source/Components/Physics/README.md) |
| Controls | Keyboard, mouse and one hot-pluggable game controller | [Input](source/Platform/README.md) |
| Sound | Stereo and positional WAV, FLAC and MP3 playback | [Audio](source/Audio/README.md) |
| Utilities | English and Brazilian Portuguese example, background jobs, Dear ImGui inspector | [Localization](assets/localization/README.md) · [Threading](source/Threading/README.md) |

The initial renderer imports static geometry. Skeletal animation, networking, game rules,
and additional collider types are extensions. Windows x64 and Linux x64 have native build
presets. New platforms need a compatible window, graphics and dependency setup.

## Working with an AI assistant

Start with [AGENTS.md](AGENTS.md) and the [authoring guide](docs/AUTHORING.md).
The JSON schema documents every scene field. [Lua declarations](docs/tato.lua)
describe parameters, return values and units. Use those files as context for a prompt
such as “Turn the preview into a top-down scene. Use an orthographic camera and make
the cube move with WASD. Keep the engine independent of game rules.”

Review generated scripts before loading them. Lua has standard file and OS access.
Use trusted local content. See [third-party credits](THIRD_PARTY.md) for library versions,
attribution and the notices shipped by the install step.
