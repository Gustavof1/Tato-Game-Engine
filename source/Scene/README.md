# Scene authoring

Edit `assets/scene.json`. A blank scene needs only `{"entities": []}`.
Include the local [JSON Schema](../../assets/scene.schema.json) for editor
completion and validation. The engine loads JSON with
[nlohmann/json](../../notices/nlohmann-json.txt) and checks it in
[Scene.cpp](Scene.cpp). The loader rejects unknown fields.

This example places a falling box above a floor. Both are unit cubes before
scaling, so the default box colliders match their visible dimensions. The
top face of the floor lies at Y = 0.

```json
{
  "$schema": "./scene.schema.json",
  "title": "Physics preview",
  "clearColor": [0.06, 0.08, 0.14],
  "camera": { "eye": [4, 3, -6], "target": [0, 1, 0] },
  "entities": [
    {
      "name": "floor",
      "position": [0, -0.25, 0],
      "scale": [8, 0.5, 8],
      "visual": { "shape": "cube", "color": [0.2, 0.4, 0.5, 1] },
      "body": "static"
    },
    {
      "name": "box",
      "position": [0, 2, 0],
      "visual": { "shape": "cube", "color": [1, 0.6, 0.25, 1] },
      "body": "dynamic"
    }
  ]
}
```

## Files and camera

- `$schema` is an editor reference relative to the JSON file. The optional
  `script` and all explicit `mesh` and `texture` paths resolve from the project
  root, for example `assets/models/prop.glb`. Use forward slashes and exact
  filename case. Keep files inside the project and omit `..` segments.
- `title` defaults to `Tato Game Engine`. `clearColor` is RGB. Use numeric
  channels from 0 to 1 for ordinary colors.
- The default camera looks from `[3, 2, -5]` toward `[0, 0, 0]` with
  `up: [0, 1, 0]`. Keep `eye` and `target` distinct. Choose an `up` vector
  perpendicular to the view direction for a top-down camera, for example
  `[0, 0, 1]` when looking along negative Y.
- For perspective, leave `orthoHeight` at zero and set the vertical `fov`
  in degrees, strictly between 0 and 180. The default is 60. For an
  orthographic view, set `orthoHeight` to the visible height in meters.
  Both projections require `0 < nearPlane < farPlane`, defaulting to 0.05
  and 1000 meters. The loader checks these relationships and the view basis.

## Entities

Each entity needs a unique, nonempty, case-sensitive `name`. Match it
exactly in Lua and C++. Use `position`, `rotation` and `scale` as three
numbers in XYZ order. Positions use meters with Y up in world space.
Rotation uses Euler angles in degrees. Every scale axis must be positive.
The default transform is at the origin with zero rotation and unit scale.

Omit `visual` for a marker or invisible collider. With a visual, specify
`shape`, optionally add an RGBA `color` tint and a `texture` image.

| Shape | Dimensions and placement |
| --- | --- |
| `cube` | One meter per side, centered on the actor. |
| `plane` | One meter square on the XZ plane, facing +Y. |
| `mesh` | Set `mesh` to a model file. Imported geometry uses its authored origin. |
| `sprite` | Center in drawable pixels from the top left, +Y down. Set scale to `[width, height, 1]`. |

Sprites draw after all world objects. Later sprites cover earlier ones.
The `visible` flag defaults to true. Hiding an entity keeps its components
and collider active.

`body` defaults to `"none"`. Choose `"static"` or `"dynamic"` for a box
centered on the actor. The default `halfExtents` equal half the scale.
For custom mesh bounds, supply three explicit half sizes in meters, each
between 0.001 and 10000 inclusive. These sizes already account for scale.
A scene can register up to 8192 bodies. See [physics](../Components/Physics/README.md).

## C++ integration

`Scene::load` parses data and can throw on invalid input. Prepare visuals
with the renderer, then call `attachBodies` on an empty physics world.
If attachment fails, clear the partially populated world before discarding
the scene. Keep actor names stable because `find` indexes them at creation.

`spawn` creates a visible entity at the supplied position. It copies the
prototype's visual, rotation, scale and body settings. Its body starts at
rest and C++ components must be attached separately. `remove` immediately
releases the body and actor. Schedule spawns and removals outside any loop
over `entities()` because both can invalidate iterators. Resolve names again
after a scene reload.

When adding a field, update its allowlist and validation in [Scene.cpp](Scene.cpp),
its default in [Scene.h](Scene.h) or [Renderer.h](../Renderer/Renderer.h),
the schema and these examples together. Decide whether spawned entities
should inherit the field.
