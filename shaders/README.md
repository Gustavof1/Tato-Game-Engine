# Surface shaders

`surface.vert` and `surface.frag` form the OpenGL 3.3 program loaded by
[`Renderer.cpp`](../source/Renderer/Renderer.cpp). F5 rebuilds the program
with the scene. Shader compilation errors include the failing file's path.

The vertex inputs at locations 0, 1 and 2 are position, normal and UV.
Keep them aligned with `Vertex` and `upload` in
[`Resources.cpp`](../source/Renderer/Resources.cpp).

| Uniform | Meaning |
| --- | --- |
| `uViewProj` | Camera projection times view, or the top-left pixel projection |
| `uWorldTransform` | Transform supplied for this visual |
| `uTint` | Material color multiplied by visual color |
| `uImage` and `uTextured` | Base color image on unit zero and a flag for sampling it |
| `uOverlay` | Draw sprites unlit and ignore world depth |

Edit the directional light and ambient term in `surface.frag` to change the
default look. The vertex shader handles nonuniform scales. Both stages use
the same overlay flag so a sprite never picks up directional shading.
