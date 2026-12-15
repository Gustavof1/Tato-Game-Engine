# World and screen shaders

The OpenGL 3.3 core renderer links all GLSL 330 programs when preparing a
scene. Keep all five shader files together when packaging a game. In a
tools build, F5 checks the shaders again, including optional effects. A
compile or link error identifies the failing shader and leaves the previous
scene available.

On [WebGL 2](../docs/WEB.md), the shader loader replaces the desktop
version line with a GLSL ES 3.00 preamble. Preserve the first line in
each shader and keep both paths in sync. The pose sampler uses a 2D float
texture with one matrix per row. If floating-point color attachments are
unavailable, the effects pass falls back to an 8-bit color target.

## Meshes and sprites

[`surface.vert`](surface.vert) and [`surface.frag`](surface.frag) render
static meshes, skinned meshes, primitives and sprites. The vertex inputs
at locations 0 through 4 are position, normal, UV, integer joint IDs and weights.
Keep them aligned with `Vertex` and `upload` in
[`Resources.cpp`](../source/Renderer/Resources.cpp).

| Uniform | Meaning |
| --- | --- |
| `uViewProj` | Light, camera or top-left pixel projection times the appropriate view |
| `uWorldTransform` | Transform supplied for this visual |
| `uMeshNode` | Transform used when a vertex has no joint weights |
| `uPalette` | Vertex `samplerBuffer` on texture unit 1 with four RGBA32F texels per skin matrix |
| `uUVRect` | UV offset and size for the current frame of a texture sheet |
| `uTint` | Material color multiplied by visual color |
| `uImage` and `uTextured` | Base color image on texture unit 0 and a flag for sampling it |
| `uShadowMap` | Fragment `sampler2DShadow` on texture unit 2 |
| `uShadowPass` | Write caster depth using the material's alpha cutout |
| `uShadows` and `uLightMatrix` | Enable sun shadow sampling and project world positions into light space |
| `uOverlay` | Draw sprites unlit and ignore world depth |
| `uShading` | World lighting mode, 0 smooth, 1 face normal, 2 cel, 3 unlit |

### GPU skinning

[`Renderer.cpp`](../source/Renderer/Renderer.cpp) builds each mesh's
palette from its current model-space joint poses multiplied by its inverse
bind matrices. A texture buffer keeps large skeletons within the vertex
uniform budget on GL 3.3. The shader fetches four consecutive columns per
matrix with `texelFetch`. The integer IDs index the mesh palette.

[`ModelData.cpp`](../source/Renderer/ModelData.cpp) limits weights to four
per vertex through Assimp and normalizes their sum. Weighted vertices
use the blended matrix directly. Unweighted vertices follow `uMeshNode`.
Applying both transforms to a weighted vertex would move it twice. The
vertex shader transforms normals with the inverse transpose so lighting
follows nonuniform scale and skinning. See [skeletal animation](../source/Animation/README.md)
for how ozz-animation samples the poses.

## Lighting and atmosphere

Author scene settings under `environment`. [Environment.h](../source/Renderer/Environment.h)
defines the defaults. An example with a warm point light and distant blue fog
fits inside the top-level scene object.

```json
{
  "environment": {
    "ambient": [0.24, 0.28, 0.35],
    "sunDirection": [-0.45, 0.8, -0.55],
    "sunColor": [1, 0.95, 0.83],
    "sunIntensity": 0.75,
    "shadowDistance": 12,
    "lights": [
      { "position": [1, 2, -1], "color": [1, 0.55, 0.25], "intensity": 2, "radius": 4 }
    ],
    "fogDensity": 0.02,
    "fogColor": [0.7, 0.8, 0.95],
    "sky": true,
    "horizon": [0.7, 0.8, 0.95],
    "zenith": [0.12, 0.3, 0.65],
    "toneMapping": true,
    "exposure": 1.1,
    "gamma": 1.5,
    "vignette": 0.12,
    "fxaa": true
  }
}
```

The sun direction points toward the light. Up to eight point lights use
positions and radii in meters. Their contributions fall smoothly to zero
at the radius. Fog follows exponential distance attenuation in inverse
meters. Set density to zero to disable it.

[`screen.vert`](screen.vert) generates a fullscreen triangle for both
screen passes. [`sky.frag`](sky.frag) uses camera rays to shade a gradient
and sun disk in perspective. An orthographic camera gets a vertical
gradient because its rays are parallel. Set `sky` to false to use the
scene clear color. The gradient is inspired by Scratchapixel's
[Simulating the Color of the Sky](https://www.scratchapixel.com/lessons/procedural-generation-virtual-worlds/simulating-sky).

## Directional shadows

Set `shadowDistance` to the half-width in meters of the region around
`camera.target` that needs shadows. Zero disables this pass by default.
A positive value up to 10000 enables it when `sunIntensity` is positive.
[`ShadowMap.cpp`](../source/Renderer/ShadowMap.cpp) allocates one
2048 × 2048, 24-bit depth texture on demand. A smaller region gives
more detail per meter. Outside the map, surfaces receive full sunlight.
If allocation fails, the renderer logs the issue and skips the shadow pass.

[`Scene.cpp`](../source/Scene/Scene.cpp) submits visible world entities
twice when shadows are active. The depth pass uses the same poses, joint
attachments and alpha cutouts as the color pass. Alpha at or below 0.001
discards a texel. Higher alpha casts a solid shadow. Sprites and particles
skip the caster pass. Polygon offset reduces self-shadowing on slopes.

The color pass samples the depth map with linear filtering of comparison
results. Only the sun's diffuse contribution is shadowed. Ambient light
and the eight possible point lights stay independent. See
[rendering references](../THIRD_PARTY.md#rendering-references) for credits.

## Postprocessing

[Environment.cpp](../source/Renderer/Environment.cpp) renders the world
directly to the window at default settings. Enabling a display effect uses
an RGBA16F color texture with a depth buffer. The target resizes in drawable
pixels. If allocation fails, the renderer logs the problem and continues
with direct rendering until the next resize.

[`resolve.frag`](resolve.frag) applies exposure as a linear multiplier.
With `toneMapping` enabled, bright values roll off as `1 - exp(-value)`.
Otherwise they clamp to the display range. Gamma applies the exponent
`1 / gamma` to the result. Optional FXAA smooths display-space edges, then
`vignette` darkens the corners. Sprites, text and the inspector draw after
this pass. They keep their original colors and edge sharpness.

The directional filter adapts the original project's implementation of
[FXAA by Timothy Lottes, NVIDIA, 2011](https://developer.download.nvidia.com/assets/gamedev/files/sdk/11/FXAA_WhitePaper.pdf).
