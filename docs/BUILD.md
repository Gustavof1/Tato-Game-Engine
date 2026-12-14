# Build, run and deploy

Use a native machine for each target. Run the commands in the project root.
The presets expect a 64-bit desktop with an OpenGL 3.3 core driver, a C++17
compiler and CMake 3.28 or newer. The first configure needs internet access
to GitHub and lua.org. [Dependencies.cmake](../cmake/Dependencies.cmake)
fetches source archives into the build tree and verifies SHA-256 hashes.
Downloads and intermediate objects are reused on subsequent builds.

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

| Change | Action |
| --- | --- |
| Scene, script, shader, image or model | Save it and press F5 in the app. |
| C++ code | Build the same preset again, then relaunch. |
| Compiler, dependency or CMake option | Configure again before building. Use a fresh build directory when switching compilers. |
| Limited memory | Reduce `--parallel 4` to `--parallel 1`. |
| Hash mismatch | Check the URL and archive against the pinned source before updating the hash. |
| Missing assets or black window | Check the root argument, filename case and console output. Verify a desktop OpenGL 3.3 context is available. |

Each FetchContent dependency can also use an already extracted source tree,
for example `-DFETCHCONTENT_SOURCE_DIR_ASSIMP=/absolute/path/to/assimp`. Use
the versions in [THIRD_PARTY.md](../THIRD_PARTY.md). A local override skips the
archive download and its hash check. For a fully offline configure, supply all
eight source directories using the identifiers in the dependency file.

## Deploy a game

Choose the executable name with `TATO_APP_NAME` and the window title in the scene.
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
