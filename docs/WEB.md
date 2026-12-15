# Build for the web and mobile browsers

A game can run from a link on a desktop, phone or tablet with **WebGL 2**
and **WebAssembly**. The browser runs the same C++ engine, gameplay hooks,
Lua, scenes and assets as the [desktop game](BUILD.md). Use HTTP or HTTPS
to load the hosted build. For one local file that opens without a server,
see the [offline playtest](PREVIEW.md).

## Package a game with Python

For a game built with the included engine, Python 3.10+ can make a site
without a web compiler. From the game folder, run

```sh
python tools/tato.py web MyGame --portable --archive --serve
```

Open the local address printed by the command. The site is in
`build-web/site/`. The ZIP in `dist/` can go to a static host when you're
ready to publish. The local server accepts connections only from this
computer. Use a hosted HTTPS link for testing on a phone. The game can
store saves in the browser. Keep the same name across updates.

This command uses the bundled WebAssembly engine. It packages the current
scenes, Lua, assets, shaders and web controls. It refuses a mismatched
native build. Use the [offline preview](PREVIEW.md) to test game rules and
share a single file before hosting. Neither command uploads anything.

## Compile from source

Use this path for native changes or to produce the smaller web-only
executable without the inspection commands.

Use Python 3.10+, Git, CMake 3.28+, Ninja and the official
[Emscripten SDK](https://emscripten.org/docs/getting_started/downloads.html).
The commands below use the tested version 7.0.4. If you already have a
working SDK, activate it and skip installation. A web-only build needs
neither a native C++ compiler nor system OpenGL development packages.
Check the web toolchain with `python tools/tato.py doctor --web`.

Run from the game root. The first build downloads verified libraries,
compiles them and caches the results. Keep the checkout path short on
Windows. The shared script can find CMake and Ninja from Visual Studio
2022, or use [CMake](https://cmake.org/download/) and
[Ninja](https://ninja-build.org/) on PATH.

### Windows PowerShell

```powershell
git clone --depth 1 --branch 7.0.4 https://github.com/emscripten-core/emsdk.git build-cache/emsdk
.\build-cache\emsdk\emsdk.bat install 7.0.4
.\build-cache\emsdk\emsdk.bat activate 7.0.4
. .\build-cache\emsdk\emsdk_env.ps1
python tools/tato.py web MyGame --serve
```

If your PowerShell environment restricts scripts, use a Command Prompt
and run `build-cache\emsdk\emsdk_env.bat` before the Python command.

### Linux

Install Git, Python, CMake and Ninja with your package manager. Check
`cmake --version` against the minimum above.

```sh
git clone --depth 1 --branch 7.0.4 https://github.com/emscripten-core/emsdk.git build-cache/emsdk
./build-cache/emsdk/emsdk install 7.0.4
./build-cache/emsdk/emsdk activate 7.0.4
source build-cache/emsdk/emsdk_env.sh
python3 tools/tato.py web MyGame --serve
```

## Play and iterate

Open [the local game](http://127.0.0.1:8080/) and choose **Start game**.
The click or tap lets the game open audio. Stop the local server with
Ctrl+C. Use `--port 8123` if another project uses port 8080. The preview
server binds to the local computer. For physical phone testing, serve
the package on an HTTPS host you control.

| Change | Command |
| --- | --- |
| Use the bundled build with current game data | `python tools/tato.py web MyGame --portable` |
| C++, native libraries or build configuration | `python tools/tato.py web MyGame` |
| Lua, scene data, shaders, assets, touch layout or host styling | `python tools/tato.py web MyGame --no-build` |
| Refresh tool settings or reduce peak memory | `python tools/tato.py web MyGame --configure --jobs 2` |
| Package a fresh browser build | `python tools/tato.py web MyGame --archive` |

Reuse the same name so saves survive releases. New terminals can reuse
the configured SDK in this checkout. Activate its environment again if
your installation requires it. Logs live in `build-web/logs/`. Web builds
reuse `build-cache/downloads/`. Each host needs its own build directory.
When moving a game between machines, leave generated folders behind.

## Touch and layout

Edit [web/controls.json](../web/controls.json). Both pads map to SDL key
names in **left, right, up, down** order. Use `null` to omit a pad and
supply zero to four labeled action buttons. For example, a first-person
game could start with this layout.

```json
{
  "move": ["A", "D", "W", "S"],
  "look": ["Left", "Right", "Up", "Down"],
  "buttons": [{"label": "Use", "key": "E"}, {"label": "Jump", "key": "Space"}]
}
```

Bind the same keys through [tato.actions](../assets/scripts/tato/README.md).
Both pads are digital. A drag or real analog stick can provide finer control.
The shell shows pads on touch-capable devices. Try `?touch=1` or `?touch=0`
to preview or hide them. A blank game has no assigned controls. A
[starter](KITS.md) supplies its own bindings.

The game uses a 1280 × 720 drawable, fitted to the page without stretching.
In Lua, use `tato.touch_controls()` to switch from keyboard hints to
touch instructions. `tato.text(20, 12, "Find the gate", 42)` sets a larger
font in drawable pixels while keeping the scene the same on every platform.
In portrait, controls sit below the canvas. In landscape, leave the lower
corners clear. Allow space for fullscreen at the top right on desktop and
mobile. Its 44 CSS pixels cover more of the game at smaller screen sizes.
Use [browser screenshots](PREVIEW.md#see-what-the-player-sees) to measure
the overlap. Move, resize and restyle controls in [host.css](../web/host.css).
Test legibility, simultaneous input, switching apps, rotation, audio and
frame time on actual target devices. Browser support depends on available
memory, graphics hardware and the game's own requirements.
The engine can run silently without a Web Audio backend. Retain visual
feedback for important cues.

## Share a build

The local site is in `build-web/site/`. The release command creates
`dist/MyGame-web.zip` with `index.html` at its root. Move an earlier archive
aside before reusing the same name. Upload the ZIP to a host that accepts
HTML games or extract it and serve the files together. Keep file names and
case, including the JavaScript, Wasm, data and notices. Serve `.wasm` as
`application/wasm`. A static host is enough. Keep game releases separate
from the engine's own website.

The browser receives the contents of `assets/` and `shaders/`, excluding
authoring Markdown and schemas. **Keep credentials, private drafts and
source art outside the runtime folders.** The data file is downloadable.
Review your [asset permissions](ASSETS.md). Test the extracted archive at
a fresh URL and check the first load with an empty browser cache.

## How the port works

- [CMake](../CMakeLists.txt) uses the pinned SDL, Jolt, Ozz, Assimp, Lua,
  ImGui and miniaudio integrations. The desktop GL loader is unnecessary
  on WebGL. Emscripten's [file packager](https://emscripten.org/docs/porting/files/packaging_files.html)
  stages content separately from the compiled module for SDK builds.
  The [portable loader](../web/portable.js) instead reads file sizes and
  the same runtime files packed by Python, before enabling the start button.
- [The runtime](../source/Engine.cpp) presents one frame per animation
  callback. Desktop and browser share the same 60 Hz simulation.
  The browser uses a single-threaded Jolt scheduler and inline jobs.
  Heavy work can block a frame. No cross-origin isolation headers are required.
- [Shaders](../shaders/README.md) use GLSL ES 3.00 on WebGL 2. A float
  texture stores the skeleton pose. If a GPU lacks float render targets,
  post-processing uses an 8-bit target, with reduced highlight range.
- [The shell](../web/host.js) restores [IndexedDB](https://emscripten.org/docs/api_reference/Filesystem-API.html#idbfs)
  before starting the game. Saves are local to the browser, origin and game
  name. Storage restrictions or clearing site data may remove progress.
  A device does not automatically sync progress with a desktop install.
- Keep inspector, PNG capture, scripted replays and F5 reload on desktop.
  Use [browser checks](../tests/README.md#browser-build) for the packaged game.
