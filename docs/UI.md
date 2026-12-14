# Input actions and UI

[Actions](../assets/scripts/tato/actions.lua) maps named controls to keyboard,
mouse and controller inputs. [UI](../assets/scripts/tato/ui.lua) uses its own
action map to navigate buttons and draws through [Tato's Lua API](tato.lua).
Both are optional. Keep screen content, transitions and any saved preferences
in the project's own Lua modules.

## A complete panel

This scene script needs no images or audio. Choose a button with the arrow
keys, D-pad or left stick and press Return, Space or controller A. Clicking
either button also changes the label.

```lua
local UI = require("tato.ui")
local panel = UI.new(260, 128)
panel:rect(0, 0, 260, 128)
local status = panel:text(16, 12, "Select a value")
panel:button("low", 16, 40, 228, 32, "Low")
panel:button("high", 16, 80, 228, 32, "High")

function update(dt)
    local choice = panel:update()
    if choice then status.label = "Selected " .. choice end
end

function draw()
    panel:draw()
end
```

Build the panel once. Constructors and widget registration do not read the
engine and can run at module load. Use `start()` for work that requires
`tato`, such as translating labels. Scene replacement and F5 create fresh
Lua instances.

## Widget reference

`UI.new()` uses the drawable's top left as the origin. `UI.new(width, height)`
centers a panel of that size on each resize. Coordinates are physical pixels
from the panel's top left with Y increasing downward. The panel does not clip
or scale widgets. Draw backgrounds first since later widgets cover earlier ones.

| Call | Result |
| --- | --- |
| `panel:rect(x, y, width, height, color)` | Filled rectangle. Omit color to use `panel.colors.panel`. |
| `panel:text(x, y, label)` | White text at the given position. |
| `panel:button(id, x, y, width, height, label, enabled)` | Focusable button with a unique string ID. Enabled by default. |
| `panel:focus(id)` | Selects a button. Returns false for an unknown or disabled ID. |
| `panel:update()` | Reads input and returns one activated ID or `nil`. Call once per simulation tick for the active panel. |
| `panel:draw()` | Draws all widgets in registration order. Call only in `draw()`. |
| `panel:clear()` | Removes all widgets and focus, retaining panel dimensions, colors and bindings. |

Registration returns the widget. Edit its position, dimensions, `label` or
`enabled` flag as appropriate. Keep its kind and ID stable. Colors use
`{red, green, blue, alpha}` with channels from 0 to 1. Customize
`panel.colors.panel`, `button`, `focus` and `disabled` per instance.

Focus starts at the first enabled button and wraps in registration order,
skipping disabled entries. Mouse movement over a button also focuses it.
The last drawn button under the pointer receives the click. Disabled buttons
block clicks through to buttons underneath. A motionless pointer leaves
keyboard and controller navigation alone.

The built-in actions are `previous`, `next`, `accept` and `click`. For example,
`panel.actions:bind("accept", {"Return", "Pad:x"})` replaces the default
confirmation keys. The panel updates this map itself. Gate any other input
while a modal panel is active because reading a press does not consume it.

## Standalone controls

```lua
local Actions = require("tato.actions")
local input = Actions.new({
    confirm = {"Return", "Mouse1", "Pad:a", {axis = "righttrigger", threshold = 0.6}},
    left = {"Left", "A", "Pad:dpleft", {axis = "leftx", direction = -1}}
})

function update(dt)
    input:update()
    local confirmed = input:pressed("confirm")
    local movingLeft = input:down("left")
    local analogX = input:axis("leftx", 0.15)
    -- Apply these values in the owning script.
end
```

- Call `input:update()` once at the start of each `update(dt)`. `down(name)`
  is true while any binding is held. `pressed(name)` is true on the tick any
  binding is pressed, including a quick tap that ended before the tick.
  Multiple readers see the same result.
- Button strings use SDL scancode names, `Mouse1` (left), `Mouse2` (right),
  `Mouse3` (middle) or `Pad:` plus an SDL controller button name. Unknown
  button strings stay inactive. Unknown action names raise an error.
- Axis bindings take `leftx`, `lefty`, `rightx`, `righty`, `lefttrigger` or
  `righttrigger`. Direction defaults to 1. Use -1 for left or up. Threshold
  defaults to 0.5 and must be above 0 and at most 1. A held axis must drop
  below 80% of its threshold to rearm, filtering small stick fluctuations.
- `input:axis(name, deadZone)` reads a continuous controller axis and rescales
  travel beyond the dead zone (default 0.2, range 0 inclusive to 1 exclusive).
  Stick outputs range from -1 to 1 and trigger outputs from 0 to 1.
- `input:bind(name, sources)` replaces all bindings for one action and resets
  its held state. Pass `{}` to disable it. Reapply any saved preferences in
  `start()` after reload.
