-- A removable preview of the physics and input APIs. No game rules live in C++.
local hint = "Space to lift the cube"

function update(dt)
    if tato.pressed("Space") or tato.pressed("Pad:a") then
        tato.set_velocity("preview", 0, 4.5, 0)
    end
end

function draw()
    tato.text(24, 24, tato.translate(hint))
end
