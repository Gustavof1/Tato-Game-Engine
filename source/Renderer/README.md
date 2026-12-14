# Renderer

`Renderer.h` defines the scene-facing `Visual` and `Camera` types. One renderer
owns one shader program and a cache of models and textures. Keep its lifetime
inside that of the current SDL2 OpenGL 3.3 core context. Initialize GLEW and
SDL_image before calling `initialize(root, error)`.

Call `prepare(visual, error)` while loading a scene to catch broken paths and
decode assets before publishing the scene. A new renderer gets a fresh
cache so reloads see edits to shaders and images under the same filenames.
Between `begin` and `end`, submit all 3D draws first and sprites last. The host
draws its own tools and swaps the window after `end`.

| Shape | Geometry and coordinates |
| --- | --- |
| `Cube` | Centered unit box with a separate normal and UV square for each face |
| `Plane` | Centered unit square in XZ, lit from the +Y side |
| `Mesh` | Static triangle model in authored units, transformed about its authored origin |
| `Sprite` | Centered XY quad with a pixel-space transform, drawn in submission order |

The world is left-handed, with +Y up and +Z forward. Positive `orthoHeight`
sets the visible height in world units. Otherwise the camera uses a vertical
`fov` in degrees. Sprites ignore the camera and depth. The top-left drawable
pixel is (0, 0), with +Y down. Position (80, 40) and scale (160, 80, 1) put
a 160 by 80 rectangle against that corner. Use a white tint for an unmodified
sprite image or omit the texture for a solid rectangle.

## Model and image import

Use project-relative paths such as `assets/models/prop.glb` and
`assets/images/panel.png`. Bundle all companion files within the project,
including any OBJ material libraries. Treat model bundles as trusted input.
Assimp resolves format-specific sidecars while parsing the model.

`Resources.cpp` bakes node transforms, generates missing normals and reads
base color or diffuse maps from UV channel 0. SDL_image decodes embedded
and external images. A visual's texture overrides the imported map and its
RGBA color multiplies the material tint. Materials still need valid texture
references at import. The straightforward depth pass suits opaque and cutout
geometry. Blended 3D surfaces receive no automatic depth sorting.

To add animation, preserve the imported hierarchy in place of the static
pretransform step and provide skinned vertex data and a matching vertex shader.
To add new material inputs, change the material read in `Resources::import`,
the `Part` data and the corresponding uniforms in `Renderer.cpp` together.

The mesh, vertex array and image upload code adapts the original project's
renderer. See [third-party notices](../../notices/) for SDL2, SDL_image,
GLEW, GLM, Assimp and the foundational code by Sanjay Madhav.
