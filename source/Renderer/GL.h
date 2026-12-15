#pragma once

// WebGL 2 exposes the OpenGL ES 3 API directly. On desktop, GLEW resolves
// function pointers after SDL creates the context.
#ifdef __EMSCRIPTEN__
#include <GLES3/gl3.h>
#else
#include <GL/glew.h>
#endif
