-- Reusable rectangle, text and button ideas from UIRect, UIText and UIButton.
-- The caller decides what an activation means and which panel owns input.
local Actions = require("tato.actions")
local UI = {}
UI.__index = UI

local function finite(value)
    return type(value) == "number" and math.abs(value) < math.huge
end

local function checkSize(width, height)
    assert(finite(width) and width > 0 and finite(height) and height > 0,
           "Expected positive widget dimensions")
end

---Omit both dimensions to use the screen origin. Passing both centers
---the panel in drawable pixels without scaling or clipping its children.
function UI.new(width, height)
    if width ~= nil or height ~= nil then checkSize(width, height) end
    local self = setmetatable({
        width = width, height = height,
        colors = {
            panel = {0.07, 0.09, 0.13, 0.94},
            button = {0.17, 0.21, 0.28, 1},
            focus = {0.10, 0.38, 0.55, 1},
            disabled = {0.20, 0.20, 0.20, 0.55}
        },
        actions = Actions.new({
            previous = {"Up", "Pad:dpup", {axis = "lefty", direction = -1}},
            next = {"Down", "Pad:dpdown", {axis = "lefty"}},
            accept = {"Return", "Space", "Pad:a"},
            click = {"Mouse1"}
        })
    }, UI)
    self:clear()
    return self
end

function UI:clear()
    self.widgets, self.buttons, self.ids = {}, {}, {}
    self.selected, self.mouseX, self.mouseY = nil, nil, nil
end

local function add(self, widget)
    assert(finite(widget.x) and finite(widget.y), "Expected finite widget coordinates")
    if widget.kind ~= "text" then checkSize(widget.width, widget.height) end
    if widget.kind ~= "rect" then assert(type(widget.label) == "string", "Expected a label") end
    table.insert(self.widgets, widget)
    return widget
end

function UI:rect(x, y, width, height, color)
    return add(self, {kind = "rect", x = x, y = y, width = width, height = height, color = color})
end

function UI:text(x, y, label)
    return add(self, {kind = "text", x = x, y = y, label = label})
end

function UI:button(id, x, y, width, height, label, enabled)
    assert(type(id) == "string" and id ~= "" and not self.ids[id], "Expected a unique button ID")
    assert(enabled == nil or type(enabled) == "boolean", "Expected a boolean enabled flag")
    local button = add(self, {
        kind = "button", id = id, x = x, y = y, width = width, height = height,
        label = label, enabled = enabled ~= false
    })
    table.insert(self.buttons, button)
    self.ids[id] = #self.buttons
    if not self.selected and button.enabled then self.selected = #self.buttons end
    return button
end

function UI:focus(id)
    local index = self.ids[id]
    if not index or not self.buttons[index].enabled then return false end
    self.selected = index
    return true
end

-- Use the same origin for hit testing and drawing, including after a resize.
local function origin(self)
    if not self.width then return 0, 0 end
    local w, h = tato.size()
    return math.floor((w - self.width) / 2), math.floor((h - self.height) / 2)
end

local function hit(self, x, y)
    local ox, oy = origin(self)
    x, y = x - ox, y - oy
    -- The last drawn button wins. A disabled button still blocks clicks
    -- through its bounds to another button underneath.
    for i = #self.buttons, 1, -1 do
        local b = self.buttons[i]
        if x >= b.x and x < b.x + b.width and y >= b.y and y < b.y + b.height then
            if b.enabled then return i end
            return nil
        end
    end
end

local function move(self, step)
    local count = #self.buttons
    local index = self.selected or (step > 0 and 0 or 1)
    for _ = 1, count do
        index = (index - 1 + step) % count + 1
        if self.buttons[index].enabled then
            self.selected = index
            return
        end
    end
    self.selected = nil
end

---Call once in update(). Return at most one activated ID per tick.
function UI:update()
    local actions = self.actions
    actions:update()
    local x, y = tato.mouse()
    local moved = self.mouseX ~= nil and (x ~= self.mouseX or y ~= self.mouseY)
    self.mouseX, self.mouseY = x, y
    if not self.selected or not self.buttons[self.selected].enabled then move(self, 1) end

    -- A stationary pointer must never steal focus back from the controller.
    if actions:pressed("click") then
        local index = hit(self, x, y)
        if not index then return nil end
        self.selected = index
        return self.buttons[index].id
    elseif actions:pressed("previous") then
        move(self, -1)
    elseif actions:pressed("next") then
        move(self, 1)
    elseif actions:pressed("accept") then
        if self.selected then return self.buttons[self.selected].id end
    elseif moved then
        self.selected = hit(self, x, y) or self.selected
    end
    return nil
end

---Only submit overlay commands during draw(). Widgets retain their order.
function UI:draw()
    local ox, oy = origin(self)
    for _, widget in ipairs(self.widgets) do
        local x, y = ox + widget.x, oy + widget.y
        if widget.kind == "text" then
            tato.text(x, y, widget.label)
        else
            local color = widget.color or self.colors.panel
            if widget.kind == "button" then
                if not widget.enabled then color = self.colors.disabled
                elseif self.buttons[self.selected] == widget then color = self.colors.focus
                else color = self.colors.button end
            end
            tato.rect(x, y, widget.width, widget.height, color[1], color[2], color[3], color[4])
            if widget.kind == "button" then
                tato.text(x + 8, y + 6, widget.label)
            end
        end
    end
end

return UI
