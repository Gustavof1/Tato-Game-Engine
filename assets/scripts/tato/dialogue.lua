-- Reusable choices and node callbacks adapted from DialogueSystem. Input,
-- camera policy and storage of the state table belong to the caller.
local Dialogue = {}
Dialogue.__index = Dialogue

local function checkLink(nodes, target)
    if target == nil or type(target) == "function" then return end
    assert(type(target) == "string" and nodes[target], "Unknown dialogue node " .. tostring(target))
end

---Nodes are keyed by ID. Each instance can share a graph and own its state.
function Dialogue.new(nodes, state)
    assert(type(nodes) == "table", "Expected a dialogue graph")
    for id, node in pairs(nodes) do
        assert(type(id) == "string" and type(node) == "table" and type(node.text) == "string",
               "Expected a dialogue node with string ID and text")
        checkLink(nodes, node.next)
        for _, choice in ipairs(node.choices or {}) do
            assert(type(choice.text) == "string", "Expected choice text at " .. id)
            checkLink(nodes, choice.next)
        end
    end
    return setmetatable({nodes = nodes, state = state or {}}, Dialogue)
end

function Dialogue:close()
    self.node, self.visible, self.selected = nil, nil, nil
end

---Enter one node. Filtering once keeps the displayed indices stable until
---the next transition, even if the game changes flags while the UI is open.
function Dialogue:start(id)
    id = id or "start"
    local node = assert(self.nodes[id], "Unknown dialogue node " .. tostring(id))
    self.node, self.visible, self.selected = node, {}, nil
    if node.on_show then node.on_show(self.state) end
    if self.node ~= node then return end
    for _, choice in ipairs(node.choices or {}) do
        if not choice.condition or choice.condition(self.state) then
            table.insert(self.visible, choice)
        end
    end
    if #self.visible > 0 then self.selected = 1 end
end

---Return the active node, filtered choices and highlighted index.
function Dialogue:current()
    return self.node, self.visible, self.selected
end

function Dialogue:move(delta)
    if self.selected then
        assert(math.tointeger(delta), "Selection delta must be an integer")
        self.selected = (self.selected - 1 + delta) % #self.visible + 1
    end
end

---Confirm a visible choice or follow the current line's next link.
---Return false for closed dialogue or an invalid selection.
function Dialogue:advance(index)
    if not self.node then return false end
    local target = self.node.next
    if self.selected then
        if index == nil then index = self.selected end
        local choice = self.visible[index]
        if not choice then return false end
        self:close()
        if choice.action then choice.action(self.state) end
        target = choice.next
    elseif index ~= nil then
        return false
    else
        self:close()
    end

    -- Resolve a conditional destination after applying the choice. Taking
    -- one link per call also allows cyclic graphs without recursive traversal.
    if type(target) == "function" then target = target(self.state) end
    if target ~= nil then
        assert(type(target) == "string", "Expected a dialogue node ID or nil")
        self:start(target)
    end
    return true
end

---Optional overlay. Use current() to build a custom UI instead.
function Dialogue:draw(x, y)
    if not self.node then return end
    local line = tato.translate(self.node.text)
    if self.node.speaker then line = tato.translate(self.node.speaker) .. "  " .. line end
    tato.text(x, y, line)
    for i, choice in ipairs(self.visible) do
        local marker = i == self.selected and "> " or "  "
        tato.text(x, y + i * 20, marker .. tato.translate(choice.text))
    end
end

return Dialogue
