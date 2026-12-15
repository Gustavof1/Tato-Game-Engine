# Reusable Lua modules

Import these helpers from a [scene script](../../../source/Scripting/README.md).
Keep each game's data, inputs and callbacks in separate files under
`assets/scripts/`. Top-level imports and constructors prepare data only.
Call the [Tato API](../../../docs/tato.lua) inside engine callbacks, once
the global `tato` table exists. Each new scene or F5 reload resets the
module cache and all instance state.

## Player camera and movement

```lua
local view = require("tato.view").new(0, -12)

function update(dt)
    view:drag(0.18)
    view:turn(90 * dt * tato.axis("rightx"), -90 * dt * tato.axis("righty"))
    local x, y, z = tato.position("player")
    view:follow(x, y + 1, z, 4)
end
```

Keep one view per player. Angles are degrees. `drag` takes degrees per
drawable pixel while the left mouse button is held. `turn` changes yaw
and pitch. `direction(right, forward)` returns a camera-relative XZ vector
with length capped at one. `follow(x, y, z, distance, orthoHeight)` uses
the position as the eye when distance is zero and as a pivot otherwise.
Omit the last argument for perspective or supply a positive orthographic
height in meters. See the [six starters](../../../docs/KITS.md).

## A camera move with a choice

Try this as `assets/scripts/main.lua` with the starter scene. At two
seconds the camera pauses for a choice. Use the arrow keys and Space
to select an option or Escape to skip the sequence.

```lua
local Timeline = require("tato.timeline")
local Dialogue = require("tato.dialogue")

local menu = Dialogue.new({
    start = {
        text = "Select an option",
        choices = {
            {text = "Continue"},
            {
                text = "Controls",
                condition = function(state) return not state.seen end,
                action = function(state) state.seen = true end,
                next = "help"
            }
        }
    },
    help = {text = "Press Space to return", next = "start"}
}, {})

local shot = Timeline.new{
    duration = 4,
    camera = {
        {time = 0, eye = {4, 3, -6}, target = {0, 0, 0}, ease = "smooth"},
        {time = 4, eye = {-4, 3, -6}, target = {0, 0, 0}}
    },
    events = {
        {time = 2, run = function(player)
            player:pause(true)
            menu:start()
        end}
    },
    on_end = function(skipped)
        menu:close()
        if skipped then tato.set_camera(4, 3, -6, 0, 0, 0) end
    end
}

function start()
    shot:play()
end

function update(dt)
    if tato.pressed("Escape") then shot:skip() return end
    if menu:current() then
        if tato.pressed("Up") then menu:move(-1) end
        if tato.pressed("Down") then menu:move(1) end
        if tato.pressed("Space") then menu:advance() end
        if not menu:current() then shot:pause(false) end
        return
    end
    shot:update(dt)
end

function draw()
    menu:draw(24, 60)
end
```

### Timelines

[Timeline.new(spec)](timeline.lua) takes a positive duration in seconds.
Both lists are optional. Omit `camera` to schedule events independently.
Treat the specification as read-only after construction.

- `play()` restarts playback and fires cues at zero. `update(dt)` fires
  every crossed cue in chronological order, including the end time.
  Give events nondecreasing times within the duration. Equal-time cues
  run in list order. Pausing inside `run(player)` discards the remainder
  of the tick. `pause(false)` lets the next tick process pending cues.
- Camera key times must strictly increase. Each eye or target can be an
  XYZ array or a live entity name resolved with `tato.position`. Keep the
  entities available and ensure the viewing direction stays distinct
  from zero and independent of camera up throughout the move. Interpolation
  from a key uses `smooth` by default, `linear` for constant velocity or
  `hold` for a cut. The original projection is preserved.
- `active()` stays true during a pause. `skip()` ends playback immediately
  and discards future cues. Optional `on_end(skipped)` receives true for
  skips and false for natural completion. The last applied camera pose
  remains in effect unless another controller changes it.

### Dialogue

[Dialogue.new(nodes, state)](dialogue.lua) shares the node definitions.
Pass a mutable state table or omit it for a new empty table. `start(id)`
enters the given node, defaulting to `"start"`. Each node needs `text`
and may define `speaker`, `on_show(state)`, `choices` and `next`.

- Entry runs `on_show` then filters choices once through each optional
  `condition(state)`. `current()` returns the node, visible choices and
  selected one-based index. The index is nil when no choices are visible.
- `move(delta)` wraps the highlight. `advance(index)` confirms a visible
  choice, defaulting to the highlight, runs its optional `action(state)`
  and follows its `next` link. With no visible choices, use `advance()` to
  follow the node's own link. A link may be an ID or a function receiving
  state and returning an ID. A missing link or nil result closes dialogue.
- `advance` returns false on an invalid selection or closed dialogue.
  `close()` clears the current node without firing an action. Use
  `draw(x, y)` inside `draw` for translated single-line text in drawable
  pixels, or build your own layout from `current()`.

## Paths

[Path.new(points, loop)](path.lua) precomputes a polyline in meters from
at least two distinct XYZ points. Repeated adjacent points are ignored.
Open paths clamp to the endpoints. A true second argument adds a closing
segment and wraps positive and negative distances.

```lua
local Path = require("tato.path")
local route = Path.new({{0, 0, 0}, {2, 0, 0}, {2, 0, 2}})
local x, y, z, tx, ty, tz = route:sample(3)  -- (2, 0, 1), facing +Z
local distance, gap = route:closest(3, 4, 1, true)  -- 3 m along, 1 m away
```

`route.length` is the total 3D distance. `sample(distance)` returns the
position and unit tangent. Corners use the outgoing direction. Advance
the distance by speed in meters per second times `dt` for uniform motion.
`closest(x, y, z, ground)` finds the nearest point and returns its distance
along the path and the gap to the query. With `ground = true`, the query
uses only X and Z and the returned path distance still includes height.

These modules adapt the path, shot and conversation behavior of
GameDevEnvSDL's PathActor, CutsceneSystem and DialogueSystem. They use the
engine's [Lua 5.4](../../../notices/lua.txt) from Lua.org and PUC-Rio.

## Entity behaviors

[Behavior](behavior.lua) adapts the scheduling and distance checks from
GameDevEnvSDL's AIComponent. The project supplies the callback. To try
two independent instances in the starter scene, use this scene script.
It places a second preview 1.5 meters farther along Z and checks each
entity on alternate ticks.

```lua
local Behavior = require("tato.behavior")
local first, second

local function observe(self, seconds)
    local state = self.state
    state.elapsed = (state.elapsed or 0) + seconds
    state.near = self:in_circle(state.target, 3)
    state.ahead = self:in_cone(state.target, 3, 45, 0, 1)
end

function start()
    assert(tato.spawn("preview", "copy", -2.6, 0.5, 1.5))
    first = Behavior.new("preview", observe, 2, 0)
    second = Behavior.new("copy", observe, 2, 1)
    first.state.target, second.state.target = "copy", "preview"
end

function update(dt)
    first:update(dt)
    second:update(dt)
end

function draw()
    for i, instance in ipairs({first, second}) do
        local s = instance.state
        if s.elapsed then
            tato.text(16, i * 24, string.format("%s   %.2f s   near %s   ahead %s",
                instance.name, s.elapsed, tostring(s.near), tostring(s.ahead)))
        end
    end
end
```

- `Behavior.new(name, step, everyTicks, offsetTicks)` allocates a fresh
  `state` table. The interval defaults to one tick. The offset defaults
  to zero and must be less than the interval. Offset zero starts on the
  first update. Distribute offsets to spread callbacks across ticks.
- Call `instance:update(dt)` every fixed tick. `step(instance, seconds)`
  receives the accumulated time since the previous call or construction.
  The scheduler leaves physics and animation running at full rate.
  A missing owner retires the instance and returns false. Create a new
  instance on each spawn, including names reused between two updates.
- `in_circle(target, radius)` and `in_cone(target, radius, halfAngleDegrees,
  forwardX, forwardZ)` compare entity centers in the XZ plane, ignoring
  height and obstacles. Use world entities without attachments. Distances
  are meters. Boundaries count as inside. Missing entities return false.
  The cone accepts a half-angle from 0 to 180 degrees. A forward vector
  of `0, 1` faces +Z, so 45 degrees covers a 90-degree field. A zero
  direction or coincident XZ positions return false for the cone.

## Input actions and widgets

See the [actions and UI guide](../../../docs/UI.md) for examples using
`require("tato.actions")` and `require("tato.ui")` with keyboard, mouse
and controller input.
