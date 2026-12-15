-- Editable graybox. Keep the camera, rules and art independent.
local View = require("tato.view")
local Actions = require("tato.actions")
local view = View.new(@YAW@, @PITCH@)
local controls = Actions.new({
    left = {"A", "Pad:dpleft"}, right = {"D", "Pad:dpright"},
    forward = {"W", "Pad:dpup"}, back = {"S", "Pad:dpdown"},
    jump = {"Space", "Pad:a"}, reset = {"R", "Pad:y"}
})
local reached = false

local function button(value)
    return value and 1 or 0
end

local function camera(x, y, z)
    @CAMERA@
end

function start()
    camera(tato.position("player"))
end

function update(dt)
    controls:update()
    local x, y, z = tato.position("player")
    if controls:pressed("reset") or y < -3 then
        tato.load_scene("assets/scene.json")
        return
    end
    if not reached and tato.touching("player", "goal") then
        reached = true
        tato.set_color("goal", 0.15, 0.88, 0.74)
    end

    local right = button(controls:down("right")) - button(controls:down("left")) + controls:axis("leftx")
    local forward = button(controls:down("forward")) - button(controls:down("back")) - controls:axis("lefty")
    local _, vy = tato.velocity("player")
    @MOTION@
    local speed = reached and 0 or @SPEED@
    tato.set_velocity("player", dx * speed, vy, dz * speed)
    camera(x, y, z)
end

function draw()
    local w = tato.size()
    tato.rect(0, 0, w, 64, 0.045, 0.07, 0.13, 0.95)
    local goal = "Reach the gold marker."
    if tato.touch_controls() then
        tato.text(20, 11, reached and "Reached! Tap Reset." or goal, 42)
    else
        tato.text(18, 8, reached and "Reached!" or goal, 24)
        tato.text(18, 35, "@HELP@   /   R to restart", 19)
    end
end

function snapshot()
    return {reached = reached, yaw = view.yaw}
end
