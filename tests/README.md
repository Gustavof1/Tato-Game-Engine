# Test a game by replaying its controls

For a quick game check with Python and Node.js, run
`python tools/tato.py test --portable`. The [included engine](../docs/PREVIEW.md)
runs the same game replays without compiling. Use `preview --test` to
generate `out/Play.html` if they pass. For native changes use the full
suite below. To rerun game checks only with a current desktop binary,
use `python tools/tato.py test --game --no-build`.

Run `python tools/tato.py test` from the project root. It builds once, checks
assets, Lua syntax and engine bindings, exercises the startup scene for up to
120 ticks, and runs [the cases](playtests.json) followed by Python tests.
After changing only data, Lua or tests, `python tools/tato.py test --no-build`
reuses the same executable. Run trusted code only. Each simulation has isolated
in-memory Tato saves. Standard Lua file and OS access remains available.

With a display and OpenGL 3.3, add `--graphics` to render the startup scene
to `out/preview.png` and exercise the renderer with temporary rigs, shapes,
colliders and UI. This replaces the previous capture. The default suite
skips graphics tests so it also works on a headless machine.

The Python checks include [Design Studio](../docs/DESIGN.md#check-the-studio).
Run `python -m unittest discover -s tests -p "test_design.py"` for the review
and packaging checks alone. The optional browser checks use Playwright.

Use `python tools/tato.py test --live` to include the graphics checks and
open one short-lived window. A disposable scene exercises application
startup, a silent audio cue, fixed updates, rendering, a transition and
shutdown. It tolerates a missing audio device. This test sends no desktop
input. Adapt the temporary scenes if your native game hooks need specific
entities. Use `run` for real controls and audible sound.

## Adapt the preview tests

Replace the six preview cases and their input files when you change the game.
Keep a successful route, a failure or boundary condition, and a restart.
Use an input file for a particular action sequence. For example, [jump.json](jump.json)
lets the cube settle, presses two keys together, releases jump and then stops.
At 60 Hz, one second is 60 ticks.

```sh
python tools/tato.py simulate --ticks 132 --input tests/jump.json
python tools/tato.py capture --ticks 63 --input tests/jump.json --colliders
```

Read the reported positions and gameplay state. Reduce the tick count to find
when a regression starts. Capture the same instant to check what a player sees.
See [input format, outputs and limits](../source/Tools/README.md#headless-simulation).
Inspect the result in live play before deciding a change feels right.

Each case in `tests/playtests.json` has a unique `name`, integer `ticks` from
0 through 36000 and a nonempty `expect` object. This is a complete one-case file.

```json
[
  {
    "name": "Landing on the pad completes the objective",
    "ticks": 132,
    "input": "tests/jump.json",
    "expect": { "state": { "reached": true }, "entities": { "marker": { "visible": false } } }
  }
]
```

- `scene` defaults to `assets/scene.json`. Omit `input` for idle controls.
  Both paths are project-relative. The launcher starts fresh for each case.
- Assert only relevant fields. Object keys form a subset. Arrays match in
  length and order. Numbers use absolute `tolerance`, default 0.01. Use 0
  for exact counters. Booleans, strings and nulls match exactly.
- `quit` defaults to false and `nextScene` to an empty string. Override them
  explicitly to test an exit or level transition. Execution stops at the
  first such request. Assert `ticks` to check its timing.
- If positions cannot express a rule, add an optional global Lua callback
  such as `function snapshot() return {turn = turn, score = score} end`.
  It runs once after simulation. Return a flat table of named scalars and
  assert them under `state`. Keep the callback free of side effects.

## Engine checks

Keep checks that apply to any game in `test_*.py`. Generate small fixtures
in temporary directories and use `TATO_TEST_EXE` for the already built
launcher. Avoid reading game-specific scenes or changing real saves. The
runner uses Python's standard library. For tools-only work,
`python -m unittest discover -s tests` skips native fixtures unless the
executable is set. The regular `test` command sets it automatically.

## Browser build

Use an [offline preview](../docs/PREVIEW.md) or [web package](../docs/WEB.md).
Optional browser tests use the Node.js `playwright` package. Reuse an
existing installation via `NODE_PATH` or install it in an ignored test
directory with `npm install --prefix build-browser playwright`. For that
directory set `$env:NODE_PATH = "$PWD/build-browser/node_modules"` in
PowerShell or `export NODE_PATH="$PWD/build-browser/node_modules"` in Bash.
From the game root, choose an installed browser.

```sh
node tests/web_browser.cjs out/Play.html chrome --screenshots
node tests/web_browser.cjs build-web/site chrome
node tests/web_browser.cjs build-web/site msedge
node tests/web_browser.cjs build-web/site firefox
node tests/web_browser.cjs build-web/site webkit
```

Add `--screenshots` to either kind of test to replace the startup images in
`out/browser/`. The check reloads the original game before capturing desktop,
landscape and portrait. It flags offscreen controls or blocked centers.
Inspect the images for HUD overlap. `layout.json` lists the part of each
visible control over the canvas as a bounding rectangle in drawable pixels,
with `x` and `y` measured from the top left. Empty space around a round pad
is inside that rectangle. The report only describes the sampled screens.

For Firefox and WebKit use the matching Playwright browser builds
(`npx playwright install firefox webkit` in the test environment).
The test serves the package at a subpath or opens the local HTML with
network requests blocked. It loads the game in two fresh browser
contexts and places a Lua probe in browser memory. It checks WebGL 2,
key edges, pad controls, rotation, save behavior on reload and restarting
the original scene. Chromium also checks two simultaneous touches and
cancellation. Firefox and WebKit use a pad, keyboard and a reset tap.
The probe reads each game's pad and button mappings from its packaged
page. Blank games without touch bindings still get keyboard checks.
Adapt selectors if you replace the entire browser shell.
Pass an extracted release directory to check the upload itself.
Touch emulation is useful for regressions. Check physical devices for
frame time, audio, thermal limits, Safari support and readability.
