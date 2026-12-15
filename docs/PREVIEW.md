# The first playable file

After the player requests a prototype, put the agreed loop in the game
folder and add a few [replays](../tests/README.md). For trusted game code,
run this from the game root.

```sh
python tools/tato.py preview --test --open
```

The command checks asset credits, JSON, Lua syntax, engine bindings and the
startup scene, then simulates startup and the game's replays. On success it
creates **`out/Play.html`** and opens it. Use `preview --test` on a machine
without a display. A failing check leaves the previous file untouched.
Fix the error and repeat the command before sharing a new version.

- **To play**, open the single file in a desktop browser with WebGL 2,
  WebAssembly and JavaScript. Click **Start game**. Saves last until reload.
  Use a [hosted web build](WEB.md) for a link, mobile browsers and persistent
  saves. A chat attachment viewer may block scripts. Open the downloaded
  file in a browser.
- **To generate**, use Python 3.10+ with the standard library. Run
  `python tools/tato.py preview` to create the file without running Lua.
  `--open` starts the default browser. These steps work offline.
- **To test**, `--test` uses [Node.js](https://nodejs.org/) on PATH.
  The checks use no npm packages, compiler or graphics driver. Inspection and
  simulation run the bundled C++ engine in WebAssembly. A simulation checks
  rules and state. Still inspect the actual frame, controls, audio and retry.
- **To share**, send just `out/Play.html`, controls and one specific question.
  The file contains readable Lua, game data and media from `assets/` and
  `shaders/` plus the engine and credits. Keep personal or unreleased material
  elsewhere. Only share media cleared for distribution. Private design files,
  tests, Git metadata and build directories stay out of the game.

## See what the player sees

Open the game and check its first instruction, goal and retry with the
browser controls visible. A replay can pass even if a button covers the score.
With the optional [Playwright setup](../tests/README.md#browser-build), run

```sh
node tests/web_browser.cjs out/Play.html chrome --screenshots
```

Inspect `out/browser/desktop.png`, `landscape.png` and `portrait.png`.
Use `layout.json` beside them to locate browser controls in the same
coordinates as `tato.rect`. Check small text, color contrast and obscured
targets yourself. The images show the actual game just after startup.
Play through success, failure and retry too.

## Short checks for agents

| Need | Command |
| --- | --- |
| Check that the portable runtime matches the project | `python tools/tato.py doctor --preview` |
| Check JSON and asset credits with Python alone | `python tools/tato.py check --static` |
| Check scripts and scene without running game logic | `python tools/tato.py check --portable` |
| Inspect a scene without executing Lua | `python tools/tato.py inspect --portable assets/scene.json` |
| Replay the game's tests | `python tools/tato.py test --portable` |
| Get the game's `snapshot()` and transition state without entity details | `python tools/tato.py simulate --portable --ticks 120 --state-only` |

Use `--input tests/your-replay.json` on `simulate` to replay inputs. Keep
test inputs under `tests/` and game data in the shipped directories. Each
portable check uses a fresh in-memory filesystem. The native `api` and
`model` commands also accept `--portable`. On Linux, use `python3` if needed.

## When to compile

Use the bundled build for changes to Lua, scenes, shaders, assets, touch
bindings and compatible web styling. For larger projects, prefer
`python tools/tato.py web MyGame --portable --archive` to generate a
hosted package without a compiler. Embedding data in a single HTML file increases
size and memory usage. Keep the standard external script and stylesheet
tags in `web/index.html` for the bundler to inline. Custom hosts that fetch
additional resources need a separate deployment.

For native code changes, use [desktop builds](BUILD.md) and recompile
[the web target](WEB.md). The offline tool refuses mismatched native inputs.
A full native `test --live` exercises the engine suite and a window.
Use `test --game --no-build` for quick game-only checks against a current
native binary.

## Maintaining the bundled build

The [refresh script](../tools/refresh_preview.py) compiles the separate
`tato_preview` target using the same engine, launcher, inspector and fixed-tick
simulator. It adds the inspection entry point to the portable build only.
The browser and the Node runner load the same Wasm. See the Emscripten
[Module interface](https://emscripten.org/docs/api_reference/module.html)
and [filesystem API](https://emscripten.org/docs/api_reference/Filesystem-API.html).

1. Activate the [web SDK](WEB.md) version recorded in `runtime/web.json`.
   Run `python tools/refresh_preview.py` after changing engine sources,
   build definitions or notices. Inspect the manifest and archive together.
   The archive contains the loader, Wasm and licenses only.
2. Run `python tools/tato.py preview --test`. Check the game in a browser.
   With the optional Playwright setup in [web testing](WEB.md), run
   `node tests/web_browser.cjs out/Play.html chrome`. Repeat with `msedge`,
   `firefox` or `webkit` where available. It checks offline input, graphics,
   reload, temporary saves and absence of network requests.
3. For a template change that adds or removes files, stage the changes,
   run `python tools/template_files.py` and review `tools/template-files.txt`.
   This list lets an extracted ZIP export the same files as a clone.
