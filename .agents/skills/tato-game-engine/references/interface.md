# Interface, input and polish

## Map the decisions

Sketch the path from first input to outcome and retry in
[Excalidraw](https://github.com/excalidraw/excalidraw) or on paper. Put
the game's most time-sensitive decision on screen first. For each state
list what can be pressed, what is focused and how to leave. Keep an
always-visible clue for time-critical audio or color signals.

Use [Penpot](https://github.com/penpot/penpot) to compare layouts over an
actual game frame. [Export PNGs](https://help.penpot.app/user-guide/export-import/exporting-layers/)
for decorations. Keep text and changing data live. For approved
[Lucide icons](https://github.com/lucide-icons/lucide), retain the applicable
[license notices](https://lucide.dev/license) and list files and changes
in `assets/credits.json`. With [Inkscape](https://gitlab.com/inkscape/inkscape),
convert a local SVG to
a new image using `python tools/tato.py media image art/icon.svg assets/images/icon.png --width 96`.

## Wire the selected screen

- Place persistent artwork in scene sprites. Use `require("tato.ui")`
  for focusable buttons. Register widgets once in draw order and call
  `panel:update()` once per active tick, `panel:draw()` in `draw()`.
  Gate gameplay input behind a modal panel. Presses are shared.
- `UI.new(width, height)` centers a panel without scaling or clipping it.
  For a responsive custom layout read `tato.size()` and derive drawing
  and hit boxes from the same dimensions. Check translated and long labels.
- Keep the actions in `tato.actions` aligned with `web/controls.json`.
  Use `tato.touch_controls()` to replace keyboard hints. Reserve space
  at top right for fullscreen and around the touch controls. The browser
  fits a 1280 × 720 canvas to different screen shapes.

## Check a real interaction

Open `out/Play.html` after `python tools/tato.py preview --test`. With the
optional Playwright setup in `tests/README.md`, run

```sh
node tests/web_browser.cjs out/Play.html chrome --screenshots
```

Inspect the desktop, landscape and portrait PNGs in `out/browser/`.
Compare `layout.json` control rectangles with the visible HUD. Then play
through a menu, an error and a retry with the requested inputs. Check
focus order, tap targets, disabled actions and duplicate triggers.
Report which devices were emulated. Record one remaining question about
readability or input feel in `docs/PROJECT.md`.
