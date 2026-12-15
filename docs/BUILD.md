# Build, run and deploy

**Targets** · [Windows](#windows-x64) · [Linux](#linux-x64) · [Web and mobile browsers](WEB.md)

Use `--jobs 2` on a memory-constrained machine. The desktop script
defaults to at most four jobs. On Windows it also sets a shared
[MSBuild compiler limit](https://devblogs.microsoft.com/cppblog/cpp-build-throughput-investigation-and-tune-up/)
across dependencies for this build.

Each version uses the same scenes, assets, Lua and C++ game code. See
[camera starters](KITS.md) for the first prototype after design review.

To try the game before setting up a compiler, use the
[single-file preview](PREVIEW.md). Run `python tools/tato.py preview --test`
with Node.js, or `python tools/tato.py preview` with Python alone.
Open `out/Play.html` in a desktop browser.

Run [tools/tato.py](../tools/tato.py) from the project root. It uses only the
Python 3.10+ standard library. Build on each target desktop with CMake 3.28+
and a C++17 toolchain. The graphical application and PNG captures need an
OpenGL 3.3 core driver and a display session. Logic tests can run headlessly.

## Windows x64

Install [Git](https://git-scm.com/download/win), [Python](https://www.python.org/downloads/windows/)
and [Visual Studio 2022 or its Build Tools](https://visualstudio.microsoft.com/downloads/).
Select **Desktop development with C++**, MSVC v143 x64, a Windows SDK and the
C++ CMake tools. The script checks `CMAKE` (an executable path), then PATH,
then Visual Studio 2022's bundled copy. Install [CMake](https://cmake.org/download/)
separately if needed. A short path such as `C:\dev\Tato` helps with third-party
filenames. Open a fresh PowerShell session. Use `py -3` if required.

```powershell
python tools/tato.py doctor
python tools/tato.py test
python tools/tato.py run
```

The generated solution also runs `tato_app` in Release. Its debugger argument
points at the checkout so F5 in the application reads current assets.

## Linux x64

For Ubuntu 24.04, install the compiler, Ninja and system headers first.
X11 and GLX development files are needed by GLEW even on a Wayland desktop.
These packages also let SDL use desktop video and audio backends.

```bash
sudo apt update
sudo apt install python3 build-essential git cmake ninja-build pkg-config ca-certificates \
  libgl1-mesa-dev libglx-dev libegl1-mesa-dev libx11-dev libxext-dev libxrandr-dev \
  libxi-dev libxcursor-dev libxfixes-dev libxinerama-dev libxss-dev \
  libwayland-dev wayland-protocols libxkbcommon-dev libasound2-dev libpulse-dev
python3 tools/tato.py doctor
python3 tools/tato.py test
python3 tools/tato.py run
```

For other distributions use the equivalent packages. If SDL detects the wrong
backend, try `SDL_VIDEODRIVER=x11 python3 tools/tato.py run` in X11 or XWayland.

## Development workflow

`doctor` reports basic prerequisites without installing anything. Configuration
checks the remaining headers and drivers. The first build downloads nine
[pinned archives](../cmake/Dependencies.cmake) from GitHub and lua.org and
verifies their SHA-256 hashes. Development and release builds share those
archives in `build-cache/downloads/` and keep separate objects. Reuse that
cache for subsequent builds. The other two libraries ship as [headers](../vendor/README.md).

| Need | Command or action |
| --- | --- |
| Build the executable | `python tools/tato.py build` |
| Limit CPU and memory | Add `--jobs 1` to a build or test command. Default is up to four jobs. |
| Edit scripts, scenes, shaders or media | Save and press F5. For a separate process, `python tools/tato.py test --no-build` uses the existing executable. |
| Modify native code | Close the running app, then use `python tools/tato.py test` or `python tools/tato.py run`. Both build incrementally. |
| Refresh CMake options | `python tools/tato.py build --configure`. Pass a definition with `-D TATO_TOOLS=ON`. Options persist in that tree. |
| Check JSON and credits before toolchain setup | `python tools/tato.py check --static` |
| Inspect scene files without executing Lua | `python tools/tato.py check` or `python tools/tato.py inspect assets/scene.json` |
| Verify trusted behavior | [Run replays and assertions](../tests/README.md), then [capture a frame](../source/Tools/README.md#capture-a-frame). |
| Exercise the renderer | `python tools/tato.py test --graphics` includes a PNG capture and OpenGL checks. |
| Check live scene changes | `python tools/tato.py test --live` adds a short, self-closing window test. |

Full logs are in `build-windows/logs/` or `build-linux/logs/`. Use a fresh build
tree when switching compilers or moving a checkout. Investigate mismatches
against the pinned archive before changing a hash. For a missing asset, check
project-relative paths, filename case, the current project root and console output.

The [CMake presets](../CMakePresets.json) remain usable directly. For example,
`cmake --preset linux` then `cmake --build --preset linux` builds the same target.
Use `windows` on Windows. The output is `build-<preset>/bin/Release/Tato` with
`.exe` on Windows. The launcher takes a project directory such as `.` containing
`assets/` and `shaders/`. With no arguments it reads data beside the executable.
The [JSON tools](../source/Tools/README.md) use the current working directory.

## Offline builds

The simplest option is to copy the nine original archives into
`build-cache/downloads/` before running the script. Retain the filenames.
CMake verifies and extracts them and applies the Assimp compatibility patch.

To bypass archive handling, provide all nine extracted source trees as
options to `python tools/tato.py build`. Use `-D FETCHCONTENT_SOURCE_DIR_OZZ=/absolute/path/to/ozz-animation`
for example. The suffixes are `SDL2`, `SDL2_IMAGE`, `ASSIMP`, `OZZ`, `JOLT`,
`GLEW`, `GLM`, `LUA` and `IMGUI`. Point each option to the root of the
corresponding archive, including Jolt's root above `Build/`. A local override
skips the download and hash check. Match the pins in
[THIRD_PARTY.md](../THIRD_PARTY.md).

The automatic download applies [AssimpSkin.cmake](../cmake/AssimpSkin.cmake)
to the extracted Assimp importer. A local source override skips that step.
For offline builds, use a private copy of the pinned Assimp sources, change
into its root and run `cmake -P /absolute/path/to/Tato/cmake/AssimpSkin.cmake`
before configuration. The script edits only the glTF 2 importer in that copy.

## Deploy a game

For the browser version, use [web packaging](WEB.md#share-a-build).
The following steps create the Windows and Linux packages.

Run the tests first. Replace `MyGame` with a stable application name. It sets
the executable filename and [per-user save directory](../source/Storage/README.md).
Changing only the scene title keeps the same saves. Use an ASCII letter
followed by letters, digits, underscores or hyphens, up to 63 characters.

```powershell
python tools/tato.py package MyGame --archive
.\dist\windows\MyGame\MyGame.exe
```

```bash
python3 tools/tato.py package MyGame --archive
./dist/linux/MyGame/MyGame
```

Packaging uses `build-<preset>-package/` with `TATO_TOOLS=OFF` and
`TATO_APP_NAME=MyGame`. It checks references, installs the Runtime component
and inspects the installed copy. It also checks shipped Lua syntax and runs
up to 120 trusted simulation ticks from that directory. Move the previous
package before rebuilding the same name. Existing packages are never merged.
On Linux the installed binary is stripped. Keep the build tree for debugging.
The optional `--archive` flag also writes `MyGame-windows-x64.zip` or
`MyGame-linux-x64.tar.gz` alongside the game folder. Extract the entire
archive before playing. Move previous archives before reusing the name.

The `Runtime` component installs `assets/` and `shaders/` beside the
executable, excluding Markdown and `*.schema.json` in those directories.
Keep the whole shader set, including disabled effects. The renderer links
all programs when loading a scene. Include any external glTF buffers and
textures under `assets/` with the same relative paths and letter case.
The install also includes `LICENSE`, `THIRD_PARTY.md` and `notices/`.

Distribute the entire staging folder. Content is copied in editable form, including
Lua. Keep secrets out of the tree. Retain executable permissions on Linux, for
example by using a tar archive. Windows machines need the matching
[Microsoft Visual C++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe).
Linux machines need compatible system libraries and graphics drivers. Build on the
oldest Linux distribution you plan to support and check the result on a clean machine.
The project links the selected engine dependencies statically. It does not bundle
OS drivers or a universal Linux runtime.

## Manual checks for each platform

1. Launch the preview. Confirm both routes work, R restarts and resizing
   preserves the proportions. Toggle F1 and edit its tint.
2. Save a color in JSON and press F5. Confirm the disk value replaces the temporary edit.
   Try an invalid field, verify the previous scene stays visible, then undo and reload.
3. Check the installed copy away from the checkout with no arguments. The preview
   should work. F1, F2 and F5 should be inactive with tools disabled.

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
