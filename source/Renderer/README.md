# Renderer

`Renderer.h` defines the scene-facing `Visual` and `Camera` types. One renderer
owns the shader programs, render targets and a cache of models and textures. Keep its lifetime
inside the current SDL2 OpenGL 3.3 or [WebGL 2](../../docs/WEB.md) context.
Initialize SDL_image and, on desktop, GLEW before `initialize(root, error)`.

Call `prepare(visual, error, &entity.animator)` while loading a scene to catch
broken paths, decode assets and bind the requested pose. A new renderer gets a fresh
cache so reloads see edits to shaders and images under the same filenames.
When `beginShadow(camera, environment)` returns true, draw the visible
world geometry from the sun's perspective. Call `begin` for the camera pass,
submit all 3D draws first and sprites last, then call `end`. The host
draws its own tools and swaps the window after `end`.

| Shape | Geometry and coordinates |
| --- | --- |
| `Cube` | Centered unit box with a separate normal and UV square for each face |
| `Plane` | Centered unit square in XZ, lit from the +Y side |
| `Quad` | Centered unit square in XY, facing −Z. The image stays upright for a camera looking along +Z. |
| `Sphere` | Radius 0.5 with smooth normals, 24 longitude slices and 12 latitude bands |
| `Ramp` | Unit wedge. The slope rises from the low end at −Z to the high end at +Z |
| `Cylinder` | Faceted prism along Y with radius 0.5 and height 1 |
| `Cone` | Faceted pyramid from a base at Y = −0.5 to a tip at Y = 0.5, base radius 0.5 |
| `Polygon` | Regular XZ polygon centered at the origin with radius 0.5, lit from +Y |
| `Mesh` | Rigid or skinned triangle model in authored units, transformed about its authored origin |
| `Sprite` | Centered XY quad with a pixel-space transform, drawn in submission order |

The world is left-handed, with +Y up and +Z forward. Positive `orthoHeight`
sets the visible height in world units. Otherwise the camera uses a vertical
`fov` in degrees. Sprites ignore the camera and depth. The top-left drawable
pixel is (0, 0), with +Y down. Position (80, 40) and scale (160, 80, 1) put
a 160 by 80 rectangle against that corner. Use a white tint for an unmodified
sprite image or omit the texture for a solid rectangle.

## Graybox geometry

For `Cylinder`, `Cone` and `Polygon`, set `Visual::sides` to an integer
from 3 to 64 (default 24). The first corner lies on +X. Radius is measured
to a corner, so the distance across flats depends on the side count.
The side faces of a cone or cylinder share one wrap of the image. Their
flat caps use planar UVs. The sphere has a texture seam along +X.

[Resources.cpp](Resources.cpp) creates one GPU model per requested shape
and side count. The cache is local to the renderer and resets on F5.
Bounds are measured from the generated vertices. Scale, position, tint,
texture and sheet animation remain per instance. The visual shape never
selects a physics shape. See [graybox examples](../Scene/README.md#graybox-prototypes)
for matching a sphere or slope with a simple collider.

## Model and image import

Choose linear or nearest filtering independently for each visual. A shared
image can appear on both crisp and smoothly filtered surfaces. Choose
smooth, flat, cel or unlit shading independently of texture filtering.
See [material options](../../docs/KITS.md#materials).

Use project-relative paths such as `assets/models/prop.glb` and
`assets/images/panel.png`. Bundle all companion files within the project,
including any OBJ material libraries. Treat model bundles as trusted input.
Assimp resolves format-specific sidecars while parsing the model.

[ModelData.cpp](ModelData.cpp) imports triangle data through Assimp, generates
missing normals and preserves the hierarchy. Both the [inspection commands](../Tools/README.md)
and live renderer use it. [Resources.cpp](Resources.cpp) uploads the geometry
and reads base color or diffuse maps from UV channel 0. SDL_image decodes embedded
and external images. A visual's texture overrides the imported map and its
RGBA color multiplies the material tint. Materials still need valid texture
references at import. The straightforward depth pass suits opaque and cutout
geometry. Blended 3D surfaces receive no automatic depth sorting.

## Passes and animation

The [animator](../Animation/README.md) produces a model-space pose per entity.
Rigid parts use the placed node matrix. Weighted vertices use up to four
joint matrices multiplied by the corresponding per-mesh inverse binds. The
palette uses an OpenGL texture buffer on desktop. WebGL 2 stores one
matrix per row in a four-column floating-point texture.
The surface shader uses the same pose and transparent cutouts for both passes.
The renderer culls rigid parts by their local bounding boxes. Deforming meshes
skip that optimization because their pose can exceed the bind-pose bounds.

Set a positive `environment.shadowDistance` to request one 2048 × 2048 sun
depth map around the camera target. Smaller regions give finer detail.
World particles receive lighting but do not cast shadows. The [environment
pass](Environment.cpp) resolves optional effects before sprites and UI. See
[shaders](../../shaders/README.md) for light controls and texture units.

To add new material inputs, change the material read in `Resources::import`,
the `Part` data and the corresponding uniforms in `Renderer.cpp` together.

The mesh, vertex array and image upload code adapts the original project's
renderer. See [third-party notices](../../notices/) for SDL2, SDL_image,
GLEW, GLM, Assimp and the foundational code by Sanjay Madhav.
