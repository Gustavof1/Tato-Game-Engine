-- Camera-relative movement in Tato's left-handed world (+Y up, +Z forward).
-- Keep a View per player. Angles are in degrees, world distances in meters.
local View = {}
View.__index = View

function View.new(yaw, pitch)
    return setmetatable({yaw = yaw or 0, pitch = pitch or 0}, View)
end

function View:turn(right, up)
    self.yaw = (self.yaw + right) % 360
    -- Keep the view independent of the up vector at both poles.
    self.pitch = math.max(-85, math.min(85, self.pitch + up))
end

function View:drag(sensitivity)
    local x, y = tato.mouse()
    if tato.down("Mouse1") then
        if self.x then self:turn((x - self.x) * sensitivity, (self.y - y) * sensitivity) end
        self.x, self.y = x, y
    else
        self.x, self.y = nil, nil
    end
end

function View:direction(right, forward)
    -- Normalize diagonals without discarding partial stick deflection.
    local length = math.max(1, math.sqrt(right * right + forward * forward))
    local yaw = math.rad(self.yaw)
    local s, c = math.sin(yaw), math.cos(yaw)
    return (right * c + forward * s) / length, (forward * c - right * s) / length
end

function View:follow(x, y, z, distance, orthoHeight)
    -- A zero boom length puts the viewer at the pivot (first person).
    -- Positive distances orbit around it and keep the same aim direction.
    local dx, dz = self:direction(0, 1)
    local p = math.rad(self.pitch)
    local dy = math.sin(p)
    dx, dz = dx * math.cos(p), dz * math.cos(p)
    if distance == 0 then
        tato.set_camera(x, y, z, x + dx, y + dy, z + dz, orthoHeight or 0)
    else
        tato.set_camera(x - distance * dx, y - distance * dy, z - distance * dz,
                        x, y, z, orthoHeight or 0)
    end
end

return View
