-- Multiple bindings per action, adapted from OptionsManager. Keep state on
-- each instance so a menu and the rest of the application can rebind separately.
local Actions = {}
Actions.__index = Actions

local axes = {
    leftx = true, lefty = true, rightx = true, righty = true,
    lefttrigger = true, righttrigger = true
}

local function checkAxis(name)
    assert(axes[name], "Unknown controller axis " .. tostring(name))
end

---Create a map without reading input. Safe to call before start().
function Actions.new(bindings)
    local self = setmetatable({entries = {}}, Actions)
    for name, sources in pairs(bindings or {}) do self:bind(name, sources) end
    return self
end

---Replace a complete list of buttons and axis directions. An empty list
---disables the action. Copy axis settings so maps never share held state.
function Actions:bind(name, sources)
    assert(type(name) == "string" and name ~= "", "Expected a nonempty action name")
    assert(type(sources) == "table", "Expected a list of bindings for " .. name)
    local entry = {keys = {}, axes = {}, down = false, pressed = false}
    local count = 0
    for index, source in pairs(sources) do
        count = count + 1
        assert(type(index) == "number" and math.tointeger(index) and index > 0 and index <= #sources,
               "Expected an array of bindings for " .. name)
        if type(source) == "string" then
            assert(source ~= "", "Empty button name for " .. name)
            table.insert(entry.keys, source)
        else
            assert(type(source) == "table", "Expected a button name or axis for " .. name)
            checkAxis(source.axis)
            local direction = source.direction
            if direction == nil then direction = 1 end
            local threshold = source.threshold
            if threshold == nil then threshold = 0.5 end
            assert(direction == -1 or direction == 1, "Axis direction must be -1 or 1")
            assert(type(threshold) == "number" and threshold > 0 and threshold <= 1,
                   "Axis threshold must be above 0 and at most 1")
            table.insert(entry.axes, {
                name = source.axis, direction = direction, threshold = threshold, active = false
            })
        end
    end
    assert(count == #sources, "Missing binding in " .. name)
    self.entries[name] = entry
end

---Sample once per simulation tick. Keep presses available to every reader
---until the next tick, including taps released before the poll.
function Actions:update()
    for _, entry in pairs(self.entries) do
        local down, pressed = false, false
        for _, key in ipairs(entry.keys) do
            down = down or tato.down(key)
            pressed = pressed or tato.pressed(key)
        end
        for _, axis in ipairs(entry.axes) do
            -- A lower release threshold prevents noisy analog inputs from
            -- repeating a press while hovering near the activation point.
            local threshold = axis.active and axis.threshold * 0.8 or axis.threshold
            local active = tato.axis(axis.name) * axis.direction >= threshold
            pressed = pressed or (active and not axis.active)
            down = down or active
            axis.active = active
        end
        entry.down, entry.pressed = down, pressed
    end
end

function Actions:down(name)
    local entry = assert(self.entries[name], "Unknown action " .. tostring(name))
    return entry.down
end

function Actions:pressed(name)
    local entry = assert(self.entries[name], "Unknown action " .. tostring(name))
    return entry.pressed
end

---Read a continuous axis. Rescale the remaining travel after the dead zone
---so the output starts at zero and still reaches full deflection.
function Actions:axis(name, deadZone)
    checkAxis(name)
    if deadZone == nil then deadZone = 0.2 end
    assert(type(deadZone) == "number" and deadZone >= 0 and deadZone < 1,
           "Dead zone must be at least 0 and below 1")
    local value = tato.axis(name)
    if math.abs(value) <= deadZone then return 0 end
    if value < 0 then return (value + deadZone) / (1 - deadZone) end
    return (value - deadZone) / (1 - deadZone)
end

return Actions
