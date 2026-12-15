# Third-party credits

Tato's original code uses the [BSD Zero Clause license](LICENSE). Other
authors' work retains the terms in the notices below. The website fonts
have their own OFL files and stay outside game exports.

Tato adapts the actor/component design from Sanjay Madhav's
[Game Programming in C++](https://github.com/gameprogcpp/code).
The [BSD terms](notices/game-programming-in-cpp.txt) accompany the adapted code.
The engine also reuses the project's GLM math helpers, localization manager and
thread pool. The preview uses procedural geometry and solid colors.

## Direct dependencies

The checkout includes two headers. CMake verifies eight common archives
and a ninth for the desktop OpenGL loader. No system-wide install of these
libraries is required. The web target uses [Emscripten](https://emscripten.org/)
to compile the same sources and package their data. The web command copies
the SDK license into the site's notices folder when provided by the SDK.

The [portable preview](docs/PREVIEW.md) includes compiled versions of
the web dependencies in `runtime/tato-web.zip`, alongside their notices
and the Emscripten SDK license. The offline HTML offers these credits as
a download. Node.js can run local checks and is installed separately.

| Library | Version | Integration | Notice |
| --- | --- | --- | --- |
| [SDL2](https://github.com/libsdl-org/SDL) | 2.32.2 | Sam Lantinga and contributors, window, events, controllers, user data paths and CRC32 | [zlib](notices/SDL2.txt) |
| [SDL_image](https://github.com/libsdl-org/SDL_image) | 2.8.8 | Sam Lantinga and contributors, image decoding and PNG capture | [zlib](notices/SDL2_image.txt) |
| [GLEW](https://github.com/nigels-com/glew) | 2.2.0 | OpenGL extension loader | [GLEW, Mesa and Khronos](notices/GLEW.txt) |
| [GLM](https://github.com/g-truc/glm) | 1.0.1 | G-Truc Creation, transforms and vector math | [MIT option](notices/glm.txt) |
| [Assimp](https://github.com/assimp/assimp) | 6.0.5 | Assimp team, glTF and OBJ import. Tato adapts glTF skin loading for optional inverse binds, joint IDs, packed weights and shared meshes in `cmake/AssimpSkin.cmake`. | [BSD terms](notices/assimp.txt) |
| [ozz-animation](https://github.com/guillaumeblanc/ozz-animation) | 0.15.0 | Guillaume Blanc, skeleton and clip construction, compression, sampling and blending | [MIT](notices/ozz-animation.txt) |
| [Jolt Physics](https://github.com/jrouwe/JoltPhysics) | 5.3.0 | Jorrit Rouwe and contributors, rigid bodies | [MIT](notices/Jolt.txt) |
| [Lua](https://www.lua.org/) | 5.4.7 | Lua.org and PUC-Rio, script VM | [MIT](notices/lua.txt) |
| [Dear ImGui](https://github.com/ocornut/imgui) | 1.91.8 | Omar Cornut and contributors, inspector, overlay and backends | [MIT](notices/imgui.txt) |
| [miniaudio](https://miniaud.io/) | 0.11.25 | David Reid, audio engine, included header | [License options](notices/miniaudio.txt) |
| [JSON for Modern C++](https://github.com/nlohmann/json) | 3.11.2 | Niels Lohmann, JSON parsing, included header | [MIT](notices/nlohmann-json.txt) |

SDL_image includes Sean Barrett's [stb_image](notices/stb_image.txt),
Mikko Mononen's [NanoSVG](notices/nanosvg.txt) and Dominic Szablewski's
[QOI](notices/qoi.txt). PNG captures use the bundled public-domain
[miniz 1.15](https://github.com/libsdl-org/SDL_image/blob/release-2.8.8/src/miniz.h)
by Rich Geldreich, with PNG writer by Alex Evans.
The [notices directory](notices/) also includes
Assimp dependency notices for zlib, RapidJSON, earcut.hpp, pugixml, utf8cpp,
OpenDDL Parser and zip. Additional model formats and codecs may introduce
more dependencies. Include their notices when enabling them.

## Rendering references

The renderer implements these techniques in GLSL for OpenGL 3.3 and WebGL 2.

- Timothy Lottes, NVIDIA, [FXAA](https://developer.download.nvidia.com/assets/gamedev/files/sdk/11/FXAA_WhitePaper.pdf)
  (2011) informed the directional edge filter in `resolve.frag`.
- Scratchapixel's [Simulating the Color of the Sky](https://www.scratchapixel.com/lessons/procedural-generation-virtual-worlds/simulating-sky)
  inspired the procedural gradient in `sky.frag`.
- Joey de Vries, [LearnOpenGL](https://learnopengl.com), covers directional
  shadow mapping and exposure tone mapping. William Reeves, David Salesin
  and Robert Cook introduced percentage-closer filtering (1987), used to
  soften shadow edges.

## Distribution

Keep this file and the notices directory with distributed builds. Check that
any models, textures, fonts, sounds and scripts you add have the appropriate
permissions and credits. Each notice applies to its listed third-party work.
