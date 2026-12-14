-- Arc-length sampling adapted from PathActor. Tato uses Y up, so the
-- optional ground projection ignores Y while retaining 3D route length.
local Path = {}
Path.__index = Path

local function finite(value)
    return type(value) == "number" and math.abs(value) < math.huge
end

---Build a path from an ordered list of {x, y, z} points in meters.
---@param points number[][]
---@param loop? boolean
function Path.new(points, loop)
    assert(type(points) == "table" and #points >= 2, "Path needs at least two points")
    local self = setmetatable({segments = {}, length = 0, loop = loop}, Path)
    for _, point in ipairs(points) do
        assert(type(point) == "table" and finite(point[1]) and finite(point[2])
               and finite(point[3]), "Expected finite XYZ coordinates")
    end

    -- Store independent segment data so editing the source table cannot
    -- invalidate the cumulative distances or tangents during playback.
    local count = loop and #points or #points - 1
    for i = 1, count do
        local a, b = points[i], points[i % #points + 1]
        local dx, dy, dz = b[1] * 1.0 - a[1], b[2] * 1.0 - a[2], b[3] * 1.0 - a[3]
        local length = math.sqrt(dx * dx + dy * dy + dz * dz)
        assert(finite(length), "Path segment is too long")
        if length > 0 then
            table.insert(self.segments, {
                x = a[1], y = a[2], z = a[3], dx = dx, dy = dy, dz = dz,
                start = self.length, length = length
            })
            self.length = self.length + length
        end
    end
    assert(self.length > 0, "Path needs distinct points")
    return self
end

---Return position x,y,z followed by the forward unit tangent tx,ty,tz.
---@param distance number Meters along the path.
function Path:sample(distance)
    assert(finite(distance), "Expected a finite distance")
    distance = self.loop and distance % self.length or math.max(0, math.min(distance, self.length))

    -- At a corner prefer the outgoing tangent. The last segment also
    -- supplies the direction at the end of a clamped, open path.
    local first, last = 1, #self.segments
    while first < last do
        local middle = (first + last + 1) // 2
        if self.segments[middle].start <= distance then
            first = middle
        else
            last = middle - 1
        end
    end
    local s = self.segments[first]
    local t = (distance - s.start) / s.length
    return s.x + s.dx * t, s.y + s.dy * t, s.z + s.dz * t,
           s.dx / s.length, s.dy / s.length, s.dz / s.length
end

---Return the nearest distance along the path and the gap from the query.
---@param ground? boolean Measure the gap in XZ only.
function Path:closest(x, y, z, ground)
    assert(finite(x) and finite(y) and finite(z), "Expected a finite query point")
    local best, gap2 = 0, math.huge
    for _, s in ipairs(self.segments) do
        local rx, ry, rz = x * 1.0 - s.x, y * 1.0 - s.y, z * 1.0 - s.z
        local dy = s.dy
        if ground then ry, dy = 0, 0 end
        local length2 = s.dx * s.dx + dy * dy + s.dz * s.dz
        -- A vertical segment projects to a single ground point.
        local t = length2 > 0 and (rx * s.dx + ry * dy + rz * s.dz) / length2 or 0
        t = math.max(0, math.min(1, t))
        rx, ry, rz = rx - s.dx * t, ry - dy * t, rz - s.dz * t
        local d2 = rx * rx + ry * ry + rz * rz
        if d2 < gap2 then
            best, gap2 = s.start + t * s.length, d2
        end
    end
    return best, math.sqrt(gap2)
end

return Path
