# Authoring games with Tato

A human or an AI assistant can edit every part of the project. Choose the smallest
layer that can express the idea and keep the engine reusable for the next project.

| Goal | Entry point | Feedback |
| --- | --- | --- |
| Place a mesh, change lighting colors or choose a camera | [Scene](../assets/scene.json) and [schema](../assets/scene.schema.json) | Save and press F5 |
| Define controls, rules, animation by transforms or a HUD | [Lua script](../assets/scripts/main.lua) and [API declarations](tato.lua) | Save and press F5 |
| Change how materials are shaded | [Vertex](../shaders/surface.vert) and [fragment](../shaders/surface.frag) shaders | Save and press F5 |
| Add native behavior or call a library | [Launcher](../app/Main.cpp), [hooks](../source/Engine.h) and [components](../source/Components/README.md) | Rebuild |
| Expose a new engine feature to game scripts | [Binding table](../source/Scripting/Script.cpp), [Lua hints](tato.lua) and [scripting guide](../source/Scripting/README.md) | Rebuild |
| Add a platform | [Window and input](../source/Platform/), [renderer](../source/Renderer/), [dependencies](../cmake/Dependencies.cmake) and [presets](../CMakePresets.json) | Build and verify on that target |

## Example change for a 2D game

Replace `assets/scene.json` with this data. Sprites are centered in drawable pixels
with Y increasing downward. Positive scale sets the rectangle's width and height.
No external images are needed.

```json
{
  "$schema": "./scene.schema.json",
  "title": "2D canvas",
  "script": "assets/scripts/main.lua",
  "entities": [
    {
      "name": "cursor",
      "position": [80, 80, 0],
      "scale": [32, 32, 1],
      "visual": { "shape": "sprite", "color": [0.3, 0.9, 0.8, 1] }
    }
  ]
}
```

Replace the starter script at the same time. The two files share the entity name.

```lua
function update(dt)
    local x, y = tato.mouse()
    tato.set_position("cursor", x, y, 0)
    local size = tato.down("Mouse1") and 48 or 32
    tato.set_scale("cursor", size, size, 1)
end
```

To use a texture, put a PNG in `assets/images/`, add its project-relative path
as the visual's `texture` and use a white tint. For 3D, use meters and Y up.
Attach a `mesh` visual to import GLB or OBJ files. See the
[scene examples](../source/Scene/README.md) for collision and camera options.

## A prompt for an assistant

> Read AGENTS.md, the scene schema and docs/tato.lua first. I want a top-down
> prototype with a fixed camera and controller support. Put the rules in Lua.
> Keep separate modules under assets/scripts and list any new engine APIs you
> need. Preserve Windows and Linux paths. Tell me which files changed and what
> I should see when I launch it.

State the target resolution, controls, camera, asset filenames, win and loss
conditions and which platforms matter. Ask the assistant to check the spelling
of every entity, path and function against the actual files. Review script
imports and file access before running generated content.

## Extend the engine deliberately

For a new authorable field, add its default to the owning type, update the
scene parser's allowlist and validation, and update the JSON schema. Decide
what should happen on spawn and reload. Expose dynamic behavior through Lua
when useful. Document the units and provide a short example.

For a new platform, first check the window and graphics context, input,
filesystem, compiler and dependency availability. Then add its preset,
packaging rules and launch instructions. Record a manual smoke check on the
target before promising support.
