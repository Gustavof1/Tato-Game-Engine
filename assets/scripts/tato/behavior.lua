-- Adapted from GameDevEnvSDL's AIComponent. Keep scheduling and geometric
-- queries reusable while the caller supplies each entity's decisions.
local Behavior = {}
Behavior.__index = Behavior

local function finite(n)
    return type(n) == "number" and math.abs(n) < math.huge
end

---Each instance has its own state and clock, even when sharing a callback.
---@param name string
---@param step function Receives the instance and elapsed simulation seconds.
---@param everyTicks? integer Defaults to one.
---@param offsetTicks? integer Number of initial ticks to skip.
function Behavior.new(name, step, everyTicks, offsetTicks)
    assert(type(name) == "string" and name ~= "", "Expected an entity name")
    assert(type(step) == "function", "Expected a behavior callback")
    if everyTicks == nil then everyTicks = 1 end
    if offsetTicks == nil then offsetTicks = 0 end
    assert(finite(everyTicks) and math.tointeger(everyTicks) and everyTicks >= 1,
           "Expected a positive tick interval")
    assert(finite(offsetTicks) and math.tointeger(offsetTicks)
           and offsetTicks >= 0 and offsetTicks < everyTicks, "Offset outside tick interval")
    return setmetatable({name = name, state = {}, step = step, interval = everyTicks,
                         remaining = offsetTicks, elapsed = 0}, Behavior)
end

---Call once per simulation tick. Discard the instance when this returns false.
function Behavior:update(dt)
    if self.removed then return false end
    if not tato.exists(self.name) then
        -- A later spawn may reuse the same name. Never give it the old state.
        self.removed = true
        return false
    end
    assert(finite(dt) and dt >= 0, "Expected a nonnegative timestep")
    self.elapsed = self.elapsed + dt
    if self.remaining > 0 then
        self.remaining = self.remaining - 1
    else
        self:step(self.elapsed)
        self.remaining, self.elapsed = self.interval - 1, 0
    end
    return true
end

-- Ignore height and reject distant targets before normalizing directions.
local function nearby(self, target, radius)
    assert(finite(radius) and radius >= 0, "Expected a nonnegative radius")
    if self.removed or not tato.exists(self.name) or not tato.exists(target) then return end
    local x, _, z = tato.position(self.name)
    local tx, _, tz = tato.position(target)
    local dx, dz = tx - x, tz - z
    local squared = dx * dx + dz * dz
    if squared <= radius ^ 2 then return dx, dz, squared end
end

function Behavior:in_circle(target, radius)
    return nearby(self, target, radius) ~= nil
end

---Pass the forward direction explicitly so any model axis can face forward.
function Behavior:in_cone(target, radius, halfAngleDegrees, forwardX, forwardZ)
    assert(finite(halfAngleDegrees) and halfAngleDegrees >= 0 and halfAngleDegrees <= 180,
           "Expected a half angle between 0 and 180 degrees")
    assert(finite(forwardX) and finite(forwardZ), "Expected an XZ direction")
    local dx, dz, squared = nearby(self, target, radius)
    if not squared or squared == 0 then return false end
    local length = math.sqrt(forwardX ^ 2 + forwardZ ^ 2)
    if length == 0 then return false end
    local cosine = (dx * forwardX + dz * forwardZ) / (math.sqrt(squared) * length)
    -- Include the boundary despite rounding at right angles and parallel vectors.
    return cosine >= math.cos(math.rad(halfAngleDegrees)) - 1e-12
end

return Behavior
