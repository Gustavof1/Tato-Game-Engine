// Math.h — Thin GLM wrapper providing engine type aliases and utility helpers

#pragma once

#include <cmath>
#include <limits>

// GLM configuration — must be defined before any GLM include
#define GLM_FORCE_LEFT_HANDED
// The renderer uses OpenGL 3.3's default clip volume: NDC depth [-1,1]
// becomes window depth [0,1]. Forcing GLM's zero-to-one projection without
// glClipControl wasted half of the depth buffer and worsened Z-fighting.
#define GLM_FORCE_CTOR_INIT
#define GLM_ENABLE_EXPERIMENTAL

#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <glm/gtc/type_ptr.hpp>
#include <glm/gtc/quaternion.hpp>
#include <glm/gtx/quaternion.hpp>
#include <glm/gtx/norm.hpp>
#include <glm/ext/matrix_clip_space.hpp>
#include <glm/ext/matrix_transform.hpp>

// Type aliases — keeps all existing engine code readable
using Vector2 = glm::vec2;
using Vector3 = glm::vec3;
using Vector4 = glm::vec4;
using Matrix3 = glm::mat3;
using Matrix4 = glm::mat4;
using Quaternion = glm::quat;

// ---------------------------------------------------------------------------
// Math utilities
// ---------------------------------------------------------------------------
namespace Math
{
    constexpr float Pi = 3.1415926535f;
    constexpr float TwoPi = Pi * 2.0f;
    constexpr float PiOver2 = Pi / 2.0f;
    constexpr float Infinity = std::numeric_limits<float>::infinity();
    constexpr float NegInfinity = -std::numeric_limits<float>::infinity();

    inline bool NearlyZero(float val, float epsilon = 0.001f)
    {
        return std::abs(val) <= epsilon;
    }

    inline bool NearlyEqual(float a, float b, float epsilon = 0.001f)
    {
        return std::abs(a - b) <= epsilon;
    }

    // Extract scale from matrix column lengths
    inline Vector3 GetScale(const Matrix4& m)
    {
        return Vector3(
            glm::length(Vector3(m[0])),
            glm::length(Vector3(m[1])),
            glm::length(Vector3(m[2]))
        );
    }

    // Get the forward (X) axis from a matrix, normalized
    inline Vector3 GetXAxis(const Matrix4& m)
    {
        return glm::normalize(Vector3(m[0]));
    }

    // Simple orthographic view-projection for 2D/UI rendering
    inline Matrix4 CreateSimpleViewProj(float width, float height)
    {
        Matrix4 m(0.0f);
        m[0][0] = 2.0f / width;
        m[1][1] = 2.0f / height;
        m[2][2] = 1.0f;
        m[3][2] = 1.0f;
        m[3][3] = 1.0f;
        return m;
    }
}

// ---------------------------------------------------------------------------
// Predefined colors
// ---------------------------------------------------------------------------
namespace Color
{
    inline const Vector3 Black(0.0f, 0.0f, 0.0f);
    inline const Vector3 White(1.0f, 1.0f, 1.0f);
    inline const Vector3 Red(1.0f, 0.0f, 0.0f);
    inline const Vector3 Green(0.0f, 1.0f, 0.0f);
    inline const Vector3 Blue(0.0f, 0.0f, 1.0f);
    inline const Vector3 Yellow(1.0f, 1.0f, 0.0f);
    inline const Vector3 LightYellow(1.0f, 1.0f, 0.88f);
    inline const Vector3 LightBlue(0.68f, 0.85f, 0.9f);
    inline const Vector3 LightPink(1.0f, 0.71f, 0.76f);
    inline const Vector3 LightGreen(0.56f, 0.93f, 0.56f);
}
