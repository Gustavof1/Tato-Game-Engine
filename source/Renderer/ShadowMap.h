#pragma once

#include "../Math.h"
#include <GL/glew.h>

namespace tato::graphics
{
// One optional sunlight depth map shared by rigid and animated surfaces.
// The renderer owns this object for the lifetime of its OpenGL context.
class ShadowMap
{
public:
    ShadowMap() = default;
    ~ShadowMap();
    ShadowMap(const ShadowMap&) = delete;
    ShadowMap& operator=(const ShadowMap&) = delete;

    bool begin(Vector3 center, Vector3 sun, float distance);
    const Matrix4& viewProjection() const { return matrix; }
    GLuint texture() const { return depth; }

private:
    bool allocate();
    static constexpr GLsizei size = 2048;
    GLuint framebuffer = 0, depth = 0;
    bool available = false, attempted = false;
    Matrix4 matrix{1.0f};
};
}
