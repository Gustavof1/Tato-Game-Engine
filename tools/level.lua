-- Editable top-down playtest for a Tiled map or maze. World XY uses one meter per
-- tile. Keep map data in the scene so player rules can survive a re-export.
local controls = require("tato.actions").new({
    left = {"A", "Left", "Pad:dpleft"}, right = {"D", "Right", "Pad:dpright"},
    up = {"W", "Up", "Pad:dpup"}, down = {"S", "Down", "Pad:dpdown"},
    reset = {"R", "Pad:y"}
})
local reached = false
local sx, sy, sz

local function frameMap()
    -- World origin is the lower left. Include both edges even on a narrow
    -- viewport or after a resize. The board stays behind every other quad.
    local x, y = tato.position("board")
    local width, height = tato.size()
    if width > 0 and height > 0 then
        local span = math.max(2*y + 1, (2*x + 1)*height/width)
        tato.set_camera(x, y, -10, x, y, 0, span)
    end
end

function start()
    sx, sy, sz = tato.position("player")
    frameMap()
end

local function held(action)
    return controls:down(action) and 1 or 0
end

function update(dt)
    frameMap()
    controls:update()
    if controls:pressed("reset") then
        reached = false
        tato.set_position("player", sx, sy, sz)
        tato.set_velocity("player", 0, 0, 0)
        return
    end
    reached = reached or tato.touching("player", "goal")
    local x = held("right") - held("left") + controls:axis("leftx")
    local y = held("up") - held("down") - controls:axis("lefty")
    -- Cap diagonals without discarding gentle stick movement.
    local speed = reached and 0 or 4 / math.max(1, math.sqrt(x*x + y*y))
    tato.set_velocity("player", x*speed, y*speed, 0)
end

function draw()
    if reached then
        local w = tato.size()
        tato.rect(0, 0, w, 56, .025, .04, .09, .95)
        tato.text(16, 12, tato.touch_controls() and "Reached! Tap Reset." or "Reached! R to restart.", 28)
    end
end

function snapshot()
    local x, y = tato.position("player")
    return {reached = reached, x = x, y = y}
end
