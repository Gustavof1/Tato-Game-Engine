#pragma once

#include "../Math.h"
#include <filesystem>
#include <memory>
#include <vector>

namespace tato
{
struct Camera;

struct PointLight
{
    Vector3 position{0};
    Vector3 color{1};
    float intensity = 1.0f;
    float radius = 10.0f;
};

// World-space distances are meters. Neutral defaults preserve the appearance
// of scenes authored before the environment block was added.
struct Environment
{
    static constexpr int MaxLights = 8;
    Vector3 sunDirection{-0.45f, 0.8f, -0.55f};  // From the scene towards the sun.
    Vector3 sunColor{1};
    Vector3 ambient{0.38f};
    float sunIntensity = 0.62f;
    float shadowDistance = 0;  // Half-width around the target, zero disables shadows.
    std::vector<PointLight> lights;
    float fogDensity = 0.0f;
    Vector3 fogColor{0.6f, 0.7f, 0.8f};
    bool sky = false;
    Vector3 horizon{0.75f, 0.84f, 0.93f};
    Vector3 zenith{0.12f, 0.3f, 0.65f};
    float exposure = 1.0f;
    float gamma = 1.0f;
    float vignette = 0.0f;
    bool toneMapping = false;
    bool fxaa = false;
};

namespace graphics
{
// All shader paths use this loader so failed F5 reloads report the same
// diagnostics. The caller owns the linked program.
unsigned int loadProgram(const std::filesystem::path& vertex,
                         const std::filesystem::path& fragment);
}

// The renderer owns the surface program and GL context. This pass owns
// the sky, the optional floating-point render target and the resolve shader.
class EnvironmentPass
{
public:
    EnvironmentPass();
    ~EnvironmentPass();
    EnvironmentPass(const EnvironmentPass&) = delete;
    EnvironmentPass& operator=(const EnvironmentPass&) = delete;

    void initialize(const std::filesystem::path& shaderDirectory, unsigned int surfaceProgram);
    void begin(int width, int height, const Camera& camera, const Matrix4& viewProjection,
               const Vector3& clearColor, const Environment& environment);
    // Resolve before the first sprite or at end of frame, whichever comes first.
    void resolve();

private:
    struct Impl;
    std::unique_ptr<Impl> impl;
};
}
