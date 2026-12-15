-- Removable movement preview. All dimensions, visuals and bodies live in the scene.
local Actions = require("tato.actions")
local controls = Actions.new({
    left = {"A", "Left", "Pad:dpleft"}, right = {"D", "Right", "Pad:dpright"},
    forward = {"W", "Up", "Pad:dpup"}, back = {"S", "Down", "Pad:dpdown"},
    jump = {"Space", "Pad:a"}, reset = {"R", "Pad:y"}
})
local reached = false

local function held(action)
    return controls:down(action) and 1 or 0
end

function update()
    controls:update()
    local x, y, z = tato.position("preview")
    if controls:pressed("reset") or y < -3 then
        tato.load_scene("assets/scene.json")
        return
    end
    if not reached and tato.touching("preview", "pad") then
        reached = true
        tato.set_visible("marker", false)
        tato.set_color("pad", 0.12, 0.88, 0.78)
    end

    local dx = held("right") - held("left") + controls:axis("leftx")
    local dz = held("forward") - held("back") - controls:axis("lefty")
    -- Cap diagonal speed. Leave the vertical component to gravity between jumps.
    local speed = reached and 0 or 4 / math.max(1, math.sqrt(dx * dx + dz * dz))
    local _, vy = tato.velocity("preview")
    if not reached and controls:pressed("jump") then
        local below = tato.raycast(x, y, z, 0, -0.45, 0, "preview")
        if below == "surface" or below == "barrier" then vy = 5.6 end
    end
    tato.set_velocity("preview", speed * dx, vy, speed * dz)
end

-- A test can assert the rule separately from the marker's appearance.
function snapshot()
    return {reached = reached}
end

function draw()
    local width = tato.size()
    local prompt = reached and "Pad reached!  R to restart" or "Reach the yellow pad"
    local hint = "WASD / arrows to move     Space to jump     R to restart"
    tato.rect(0, 0, width, 68, 0.025, 0.035, 0.055, 1)
    tato.rect(20, 16, 4, 36, 0.12, 0.88, 0.78, 1)
    if tato.touch_controls() then
        tato.text(36, 13, tato.translate(reached and "Pad reached! Tap Reset" or prompt), 42)
    else
        tato.text(36, 9, tato.translate(prompt), 24)
        tato.text(36, 37, tato.translate(hint), 19)
    end
end
