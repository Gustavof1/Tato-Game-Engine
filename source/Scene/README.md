# Scene authoring

Edit `assets/scene.json`. A blank scene needs only `{"entities": []}`.
Use `tato.load_scene("assets/next.json")` in Lua to queue another scene.
See [scripting](../Scripting/README.md) for scene changes and reloads.
Include the local [JSON Schema](../../assets/scene.schema.json) for editor
completion and validation. The engine loads JSON with
[nlohmann/json](../../notices/nlohmann-json.txt) and checks it in
[Scene.cpp](Scene.cpp). The loader rejects unknown fields. Keep all numbers
finite and within the range of a float. The engine also checks names, camera
geometry and references to imported data that the schema cannot validate.

This example places a falling box above a floor. Both are unit cubes before
scaling, so the default box colliders match their visible dimensions. The
top face of the floor lies at Y = 0.

```json
{
  "$schema": "./scene.schema.json",
  "title": "Physics preview",
  "clearColor": [0.06, 0.08, 0.14],
  "camera": { "eye": [4, 3, -6], "target": [0, 1, 0] },
  "environment": { "sky": true, "shadowDistance": 6, "fxaa": true },
  "gravity": [0, -9.81, 0],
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
      "body": "dynamic",
      "collider": { "restitution": 0.4, "mass": 1 }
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

## Light and atmosphere

All fields in `environment` are optional. Use nonnegative RGB values.
The [shader guide](../../shaders/README.md) includes a full lighting example.

- `ambient` lights every surface. `sunDirection` is a nonzero vector toward
  the sun. Set `sunColor` and a nonnegative `sunIntensity` for directional
  lighting. Set `shadowDistance` to a positive half-width in meters around
  the camera target for the sun's shadow map. The upper limit is 10000.
  The default value of zero disables shadows.
- `lights` holds up to eight point lights, each with a world `position`,
  `color`, nonnegative `intensity` and positive `radius` in meters.
- Enable `sky` to draw a gradient from `horizon` to `zenith`. A positive
  `fogDensity` in inverse meters fades distant geometry toward `fogColor`.
- `exposure` scales brightness and can be zero. `gamma` must be positive.
  Both default to one. Enable `toneMapping` to compress highlights, enable
  `fxaa` to smooth edges and use `vignette` from 0 to 1 to darken corners.
  Sprites draw after these effects.

## Entities

Each entity needs a unique, nonempty, case-sensitive `name`. Match it
exactly in Lua and C++. Use `position`, `rotation` and `scale` as three
numbers in XYZ order. Positions use meters with Y up in world space.
Rotation uses Euler angles in degrees. Every scale axis must be positive.
The default transform is at the origin with zero rotation and unit scale.

Omit `visual` for a marker or invisible collider. With a visual, specify
`shape`, optionally add an RGBA `color` tint and a `texture` image.
Use `shading` to choose `smooth` (default), `flat`, `cel` or `unlit`.
Use `filter` to choose `linear` (default) or `nearest` image sampling.
See [materials](../../docs/KITS.md#materials) for the visual differences.

| Shape | Dimensions and placement |
| --- | --- |
| `cube` | One meter per side, centered on the actor. |
| `plane` | One meter square on the XZ plane, facing +Y. |
| `quad` | One meter square in the XY plane, facing −Z. Uses the world camera, depth and material. |
| `sphere` | Diameter one meter. A nonuniform scale creates an ellipsoid. |
| `ramp` | Wedge inside a one-meter cube. The slope rises along +Z. |
| `cylinder` | One meter high along Y, base radius 0.5 meters. Set `sides` for a prism. |
| `cone` | One meter high along Y, base radius 0.5 meters, tip upward. Set `sides` for a pyramid. |
| `polygon` | Flat regular polygon in XZ, radius 0.5 meters, facing +Y. |
| `mesh` | Set `mesh` to a model file. Imported geometry uses its authored origin. |
| `sprite` | Center in drawable pixels from the top left, +Y down. Set scale to `[width, height, 1]`. |

Sprites draw after all world objects. Later sprites cover earlier ones.
The `visible` flag defaults to true. Hiding an entity keeps its components
and collider active.

### Graybox prototypes

Start with colored shapes and keep the entity names and gameplay stable
when replacing the visuals with art. For a `cylinder`, `cone` or `polygon`,
set `visual.sides` to an integer from 3 to 64. The default is 24. Try
`{"shape":"cone","sides":4}` for a pyramid or
`{"shape":"polygon","sides":6}` for a flat hexagon. The first corner
points along +X. Offset flat markers slightly above the floor to avoid
flicker where two surfaces coincide.

Visuals and [colliders](#bodies-and-gravity) are independent. A body
defaults to a box even when its visual is round. This small scene pairs
a half-meter ball with a matching sphere collider and a ramp with an
invisible sloped box. It needs no model, image or script.

```json
{
  "camera": { "eye": [4, 2, -3], "target": [0, 0.5, 0] },
  "entities": [
    {
      "name": "ball",
      "position": [0, 1.5, 0.3],
      "scale": [0.5, 0.5, 0.5],
      "visual": { "shape": "sphere", "color": [1, 0.6, 0.2, 1] },
      "body": "dynamic",
      "collider": { "shape": "sphere", "radius": 0.25 }
    },
    {
      "name": "slope",
      "position": [0, 0.5, 0],
      "scale": [2, 1, 2],
      "visual": { "shape": "ramp", "color": [0.2, 0.5, 0.7, 1] }
    },
    {
      "name": "slope_surface",
      "body": "static",
      "position": [0, 0.45528, 0.02236],
      "rotation": [-26.565, 0, 0],
      "halfExtents": [1, 0.05, 1.11803]
    }
  ]
}
```

The ramp rises one meter over two meters of depth. Its sloping face
has length √5. The thin box has the same length and tilts around X by
−arctan(1/2) in degrees. Offset its center half its thickness below the
face along the surface normal. This approximates only the rolling surface.
Use separate colliders for side walls if the prototype needs them.

### Animation and joint attachments

These examples use hypothetical files. Substitute your own project paths,
clip names and joint names. This pair of entities animates a rig and marks
one of its joints with a small cube.

```json
[
  {
    "name": "rig",
    "visual": {
      "shape": "mesh",
      "mesh": "assets/models/rig.glb",
      "animation": { "clip": "Cycle", "speed": 1, "loop": true, "paused": false }
    }
  },
  {
    "name": "marker",
    "attachment": { "parent": "rig", "joint": "Tip" },
    "position": [0, 0.1, 0],
    "scale": [0.05, 0.05, 0.05],
    "visual": { "shape": "cube" }
  }
]
```

Only a mesh accepts `visual.animation`. Omit it for the rest pose or provide
`{}` to play the first embedded clip. An explicit `clip` must match the
imported name exactly. Rates must be nonnegative. See the
[animation guide](../Animation/README.md) for playback, crossfades and limits.

An attachment needs a world visual and cannot have a physics body.
Its position, rotation and scale are local to the named joint. The
parent may appear later in the scene but cannot itself be attached.
Use a unique joint name on its rig. Removing the parent leaves the
child in the scene. Drawing skips it until the link resolves again.

### Texture sheets

Any shape with an explicit `texture` can select a grid of equal-sized
frames. For example, this visual plays eight frames once.

```json
{
  "shape": "sprite",
  "texture": "assets/textures/sheet.png",
  "sheet": { "columns": 4, "rows": 2, "fps": 12, "loop": false }
}
```

Write `columns` and `rows` as integers from 1 to 4096. Frames advance across
each row before moving to the next. `fps` must be nonnegative and defaults
to zero, holding the first frame. Looping defaults to true. A one-shot
holds its last frame.

## Bodies and gravity

Scene `gravity` defaults to `[0, -9.81, 0]` in m/s². Use `[0, 0, 0]` for
zero gravity. A scene can register up to 8192 bodies. Each entity's
`body` defaults to `"none"`. Choose `"static"` or `"dynamic"` to enable
`collider` settings. All dimensions are in meters, centered on the actor,
and must be between 0.001 and 10000 inclusive.

| `collider.shape` | Dimensions |
| --- | --- |
| `box` (default) | Set `halfExtents` **on the entity** for custom half sizes along the local axes. Omit it to use half of `scale`. |
| `sphere` | `collider.radius` defaults to 0.5. |
| `capsule` | `collider.radius` and `collider.halfHeight` each default to 0.5. Total height along local Y is twice their sum. |

Explicit dimensions already include scale. A sensor can omit its visual.
This entity defines a stationary volume for overlap queries.

```json
{
  "name": "volume",
  "body": "static",
  "collider": { "shape": "capsule", "radius": 0.4, "halfHeight": 0.6, "sensor": true }
}
```

The same `collider` object accepts `friction` (0–10) and `restitution`
(0–1). For dynamic bodies, set `mass` in kilograms (0.000001–1000000, zero uses
density), `gravityFactor` (−100 to 100), `lockRotation` to keep orientation
fixed or `continuous` to reduce tunneling through solid surfaces. See
[physics](../Components/Physics/README.md) for simulation and queries.

## C++ integration

`Scene::load` parses data and can throw on invalid input. Pass each visual
and its entity's animator to `Renderer::prepare`. Then call
`validateAttachments()` and `attachBodies` on an empty physics world.
`attachBodies` applies scene gravity before registering colliders.
If attachment fails, clear the partially populated world before discarding
the scene. Keep actor names stable because `find` indexes them at creation.

`spawn` creates a visible entity at the supplied position. It copies the
prototype's visual, rotation, scale, attachment, animation state and body
settings. Each copy has independent playback. Its body starts at rest
and C++ components must be attached separately. `remove` immediately
releases the body and actor. Schedule spawns and removals outside any loop
over `entities()` because both can invalidate iterators. Resolve names again
after a scene reload.

When adding a field, update its allowlist and validation in [Scene.cpp](Scene.cpp),
its default in the owning C++ struct, the schema and these examples together.
Decide whether spawned entities should inherit the field.
