# Window and input

`Window` owns SDL2, the OpenGL 3.3 core context, SDL_image codecs and
Dear ImGui's SDL2/OpenGL backends. GLEW loads desktop GL functions after
context creation. Create the window before the runtime so all renderers and
input devices are destroyed while their platform APIs are still usable.
Pass SDL events to ImGui and Input, call `beginUI()`, run simulation and
render the scene, then call `present()` to submit UI and swap buffers.

The [browser](../../docs/WEB.md) uses WebGL 2 and GLSL ES 3.00. The
[game shell](../../web/host.js) calls `tato_key` for each change in touch
input. `Input` combines those keys with the physical keyboard. Use
`touchControls()` or Lua `tato.touch_controls()` to choose touch hints.
This reports the presence of the pads or buttons, independent of whether
a finger is currently down.

## Input

`tato::Input` uses [SDL2](https://www.libsdl.org/) by Sam Lantinga and
contributors. Create it after initializing `SDL_INIT_VIDEO` and
`SDL_INIT_GAMECONTROLLER`. Destroy it before shutting down SDL.

1. Pass every event to `handle(event)` and to your UI layer.
2. Call `refresh(window, captureKeyboard, captureMouse)` once after polling
   events. Use Dear ImGui's `WantCaptureKeyboard` and `WantCaptureMouse` when
   applicable. Captured keyboard or mouse buttons are hidden from gameplay.
3. During simulation, use `down(name)` for held controls and `pressed(name)`
   for a new press. Call `finishTick()` after each simulation tick. A quick
   tap survives frames without a tick, and multiple ticks in one frame see
   that press only on the first tick. Holding a key never repeats a press.

| Input | Names or coordinates |
| --- | --- |
| Keyboard | SDL scancode names such as `W`, `Space`, `Left`, `Left Shift`. These follow physical key locations. |
| Mouse buttons | `Mouse1` left, `Mouse2` right, `Mouse3` middle |
| Controller buttons | `Pad:a`, `Pad:b`, `Pad:start`, `Pad:dpup`, or another SDL controller button name after `Pad:` |
| `axis(name)` | `leftx`, `lefty`, `rightx`, `righty` range from −1 to 1. `lefttrigger` and `righttrigger` range from 0 to 1. Apply a dead zone in your project. |
| `mouse()`, `size()` | Cursor position and drawable extent in pixels, with origin at the top left and Y increasing downward. The cursor remains readable during UI capture. |

The first compatible controller stays active until disconnected. A second
connected controller takes over automatically. Unrecognized names and missing
controllers return false or zero. Losing focus clears button presses.

For a [headless run](../Tools/README.md#headless-simulation), construct
`Input(Vector2(1280, 720))` to skip hardware discovery. `replay(buttons, cursor, axes)`
replaces the entire held set at the beginning of a tick. It derives new
presses by comparing with the previous set and rejects unknown names.
Call `finishTick()` after every tick, even if the set stays unchanged.
Analog axes default to zero. The [replay reader](../Tools/Preview.cpp)
accepts the same stick and trigger names shown above.
