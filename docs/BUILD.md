# Build, run and deploy

Use a native machine for each target. Run the commands in the project root.
The presets expect a 64-bit desktop with an OpenGL 3.3 core driver, a C++17
compiler and CMake 3.28 or newer. The first configure needs internet access
to GitHub and lua.org. [Dependencies.cmake](../cmake/Dependencies.cmake)
fetches nine source archives into the build tree and verifies SHA-256 hashes.
Downloads and intermediate objects are reused on subsequent builds.

The same presets build Assimp 6.0.5 and ozz-animation 0.15.0. Assimp
imports glTF, GLB and OBJ. Ozz builds and samples embedded animation tracks
in memory. No separate conversion tool, SDK installation or preprocessed
animation file is required. See the [animation guide](../source/Animation/README.md)
for export limits and [shader guide](../shaders/README.md) for GPU skinning.

## Windows x64

Install [Git for Windows](https://git-scm.com/download/win),
[Visual Studio 2022 or its Build Tools](https://visualstudio.microsoft.com/downloads/)
with **Desktop development with C++**, the MSVC v143 x64 toolset and a Windows SDK.
Install [CMake](https://cmake.org/download/) and select the option to add it to PATH
if it is not already available. Open a fresh PowerShell window. A short checkout path
such as `C:\dev\Tato` helps avoid long paths in third-party projects.

```powershell
cmake --preset windows
cmake --build --preset windows --parallel 4
.\build-windows\bin\Release\Tato.exe .
```

The Windows preset uses the Visual Studio 17 2022 generator. You can also open
the generated solution and start `tato_app` in Release. The Visual Studio debugger
argument points to the checkout so F5 in the running application reads source assets.

## Linux x64

For Ubuntu 24.04, install the compiler, Ninja and system headers first.
X11 and GLX development files are needed by GLEW even on a Wayland desktop.
These packages also let SDL use desktop video and audio backends.

```bash
sudo apt update
sudo apt install build-essential git cmake ninja-build pkg-config ca-certificates \
  libgl1-mesa-dev libglx-dev libegl1-mesa-dev libx11-dev libxext-dev libxrandr-dev \
  libxi-dev libxcursor-dev libxfixes-dev libxinerama-dev libxss-dev \
  libwayland-dev wayland-protocols libxkbcommon-dev libasound2-dev libpulse-dev
cmake --preset linux
cmake --build --preset linux --parallel 4
./build-linux/bin/Release/Tato .
```

For other distributions install the equivalent packages. Use a graphical desktop
session with the matching display driver. If SDL detects the wrong video backend,
try `SDL_VIDEODRIVER=x11 ./build-linux/bin/Release/Tato .` in an X11 or XWayland session.

## Development workflow

The trailing `.` selects the current folder as the project root. You can supply
another root containing both `assets/` and `shaders/`. Without an argument,
the launcher looks beside the executable, which is the installed layout.

The [inspection commands](../source/Tools/README.md) use the current
working directory as their project root. Pass a flag in place of the
trailing `.`. They print JSON to standard output and return 0 on success
or 1 on failure. They work without opening a window or executing Lua.

| Arguments after the executable | Result |
| --- | --- |
| `--api` | Registered Lua function names |
| `--inspect` | Checks `assets/scene.json`, the entry script's syntax, models, clip names, attachment links and explicit texture paths. Lists entities and audio cues. |
| `--inspect assets/next.json` | Checks a different project-relative scene |
| `--inspect-model assets/models/rig.glb` | Reports model geometry counts, joint names, clips and durations |

The last two rows use example paths. Replace them with your own files.
Inspection leaves shader compilation, texture decoding, Lua imports and
runtime behavior to the graphical application.

| Change | Action |
| --- | --- |
| Scene, script, shader, image or model | Save it and press F5 in the app. |
| C++ code | Build the same preset again, then relaunch. |
| Compiler, dependency or CMake option | Configure again before building. Use a fresh build directory when switching compilers. |
| Limited memory | Reduce `--parallel 4` to `--parallel 1`. |
| Hash mismatch | Check the URL and archive against the pinned source before updating the hash. |
| Missing assets or black window | Check the root argument, filename case and console output. Verify a desktop OpenGL 3.3 context is available. |

For an offline configure, provide all nine extracted source trees as
configure options. Use `-DFETCHCONTENT_SOURCE_DIR_OZZ=/absolute/path/to/ozz-animation`
for example. The suffixes are `SDL2`, `SDL2_IMAGE`, `ASSIMP`, `OZZ`, `JOLT`,
`GLEW`, `GLM`, `LUA` and `IMGUI`. Point each option to the root of the
corresponding archive, including Jolt's root above `Build/`. A local override
skips the download and hash check. Match the pins in
[THIRD_PARTY.md](../THIRD_PARTY.md). The other two direct dependencies,
miniaudio and nlohmann/json, ship as [headers](../vendor/README.md).

The automatic download applies [AssimpSkin.cmake](../cmake/AssimpSkin.cmake)
to the extracted Assimp importer. A local source override skips that step.
For offline builds, use a private copy of the pinned Assimp sources, change
into its root and run `cmake -P /absolute/path/to/Tato/cmake/AssimpSkin.cmake`
before configuration. The script edits only the glTF 2 importer in that copy.

## Deploy a game

Choose a unique, stable `TATO_APP_NAME` without a filename extension. It sets
both the executable name and the [per-user storage directory](../source/Storage/README.md).
Changing the window title in the scene preserves the same saves.
Use a fresh staging directory for each release so removed assets cannot persist.
The following commands produce a folder with the executable, runtime assets,
shaders, third-party credits and notices. Replace `MyGame` with the desired filename.

**Windows PowerShell**

```powershell
cmake --preset windows -DTATO_TOOLS=OFF -DTATO_APP_NAME=MyGame
cmake --build --preset windows --parallel 4
cmake --install build-windows --config Release --component Runtime --prefix dist/windows
.\dist\windows\MyGame.exe
```

**Linux shell**

```bash
cmake --preset linux -DTATO_TOOLS=OFF -DTATO_APP_NAME=MyGame
cmake --build --preset linux --parallel 4
cmake --install build-linux --config Release --component Runtime --prefix dist/linux
./dist/linux/MyGame
```

The `Runtime` component installs `assets/` and `shaders/` beside the
executable, excluding Markdown and `*.schema.json` in those directories.
Keep the whole shader set, including disabled effects. The renderer links
all programs when loading a scene. Include any external glTF buffers and
textures under `assets/` with the same relative paths and letter case.
The install also includes `THIRD_PARTY.md` and `notices/`.

Distribute the entire staging folder. Content is copied in editable form, including
Lua. Keep secrets out of the tree. Retain executable permissions on Linux, for
example by using a tar archive. Windows machines need the matching
[Microsoft Visual C++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe).
Linux machines need compatible system libraries and graphics drivers. Build on the
oldest Linux distribution you plan to support and check the result on a clean machine.
The project links the selected engine dependencies statically. It does not bundle
OS drivers or a universal Linux runtime.

Configuration options persist in the build directory. Restore development defaults
with `cmake --preset windows -DTATO_TOOLS=ON -DTATO_APP_NAME=Tato` or use
`--preset linux` on Linux, then build again.

## Manual checks for each platform

1. Open the preview with `.`. Confirm the cube lands, Space lifts it and resizing
   preserves the proportions. Toggle F1 and edit its tint.
2. Save a color in JSON and press F5. Confirm the disk value replaces the temporary edit.
   Try an invalid field, verify the previous scene stays visible, then undo and reload.
3. Check the installed copy away from the checkout with no arguments. The preview
   should work. F1 and F5 should be inactive with tools disabled.

### Optional feature checks in a game checkout

- Inspect a GLB with two clips, then use its actual clip and joint names
  in the [scene example](../source/Scene/README.md#animation-and-joint-attachments).
  Pause and seek in F1. The marker and shadow should follow the same pose.
  Duplicate the entity, change only one clip and check independent playback.
- Try an unknown clip or joint during F5. Confirm the old scene stays
  usable and the error identifies the offending reference. Correct it and
  reload. Check `--inspect` returns a successful JSON report.
- Enable fog, FXAA and shadows. Resize the window, then check that
  [UI buttons](UI.md) still line up with the pointer and controller focus.
- Query overlap with a sensor, then verify the same body can move through
  it. Play a cue, fade its voice and confirm F5 stops the old voice.
- Use a disposable save slot. Save two different strings, relaunch and
  confirm the second string loads. Test backup recovery on a copy only.
