-- Shot interpolation and timed cues adapted from CutsceneSystem. Each
-- player owns its clock. Importing the module never takes over the camera.
local Timeline = {}
Timeline.__index = Timeline

local function finite(n)
    return type(n) == "number" and math.abs(n) < math.huge
end

local function validPoint(point)
    if type(point) == "string" then return point ~= "" end
    return type(point) == "table" and finite(point[1]) and finite(point[2]) and finite(point[3])
end

---Keys and events are ordered by time in seconds. Validate before playback
---so a bad cue does not interrupt the shot halfway through a sequence.
function Timeline.new(spec)
    assert(finite(spec.duration) and spec.duration > 0, "Expected a positive timeline duration")
    assert(spec.on_end == nil or type(spec.on_end) == "function", "Expected an on_end callback")
    local previous = -1
    for _, key in ipairs(spec.camera or {}) do
        assert(finite(key.time) and key.time >= 0 and key.time <= spec.duration
               and key.time > previous, "Camera times must increase inside the timeline")
        assert(validPoint(key.eye) and validPoint(key.target), "Expected camera eye and target")
        assert(key.ease == nil or key.ease == "smooth" or key.ease == "linear" or key.ease == "hold",
               "Unknown camera easing")
        previous = key.time
    end
    previous = 0
    for _, cue in ipairs(spec.events or {}) do
        assert(finite(cue.time) and cue.time >= previous and cue.time <= spec.duration
               and type(cue.run) == "function", "Expected ordered timeline events with run callbacks")
        previous = cue.time
    end
    return setmetatable({duration = spec.duration, camera = spec.camera or {},
        events = spec.events or {}, on_end = spec.on_end, generation = 0}, Timeline)
end

-- Resolve actor positions on every sample so either end of a camera
-- transition can follow a moving object without retaining native handles.
local function point(p)
    if type(p) == "string" then return tato.position(p) end
    return p[1], p[2], p[3]
end

local function interpolate(a, b, t)
    if t == 0 then return point(a) end
    local x, y, z = point(a)
    local u, v, w = point(b)
    return x + (u - x) * t, y + (v - y) * t, z + (w - z) * t
end

local function setCamera(self)
    local keys = self.camera
    if not keys[1] or self.time < keys[1].time then return end
    while keys[self.key + 1] and keys[self.key + 1].time <= self.time do
        self.key = self.key + 1
    end
    local a, b = keys[self.key], keys[self.key + 1]
    local t = 0
    if b and a.ease ~= "hold" then
        t = (self.time - a.time) / (b.time - a.time)
        if a.ease ~= "linear" then t = t * t * (3 - 2 * t) end
    end
    local x, y, z = interpolate(a.eye, b and b.eye, t)
    local u, v, w = interpolate(a.target, b and b.target, t)
    tato.set_camera(x, y, z, u, v, w)
end

function Timeline:active()
    return self.running == true
end

function Timeline:pause(value)
    self.paused = value
end

local function finish(self, skipped)
    self.running = false
    if self.on_end then self.on_end(skipped) end
end

function Timeline:skip()
    if self.running then finish(self, true) end
end

function Timeline:play()
    self.time, self.key, self.cue = 0, 1, 1
    self.running, self.paused = true, false
    self.generation = self.generation + 1
    self:update(0)
end

function Timeline:update(dt)
    if not self.running or self.paused then return end
    assert(finite(dt) and dt >= 0, "Expected a nonnegative timestep")
    local destination = math.min(self.time + dt, self.duration)
    local generation = self.generation
    -- Catch up every cue crossed by this tick in source order. Advance
    -- the cursor before calling user code so a pause never repeats a cue.
    while self.events[self.cue] and self.events[self.cue].time <= destination do
        local cue = self.events[self.cue]
        self.time, self.cue = cue.time, self.cue + 1
        setCamera(self)
        cue.run(self)
        if not self.running or self.paused or self.generation ~= generation then return end
    end
    self.time = destination
    setCamera(self)
    if self.time >= self.duration then finish(self, false) end
end

return Timeline
