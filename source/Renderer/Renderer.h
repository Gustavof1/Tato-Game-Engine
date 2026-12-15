#pragma once

#include "../Math.h"
#include "Environment.h"

#include <filesystem>
#include <memory>
#include <optional>
#include <string>

namespace tato
{
enum class Shape { Cube, Plane, Mesh, Sprite, Sphere, Ramp, Cylinder, Cone, Polygon, Quad };
// Keep values in sync with shaders/surface.frag. Smooth uses the model's
// own vertex normals, which may already contain artist-authored hard edges.
enum class Shading { Smooth = 0, Flat = 1, Cel = 2, Unlit = 3 };
class Animator;

struct Playback
{
    std::string clip;
    bool loop = true;
    float speed = 1;
    bool paused = false;
};

struct Visual
{
    Shape shape = Shape::Cube;
    Vector4 color{1.0f};
    std::string mesh;     // Relative to the project root. Required for Mesh.
    std::string texture;  // An empty path keeps the imported base color map.
    std::optional<Playback> animation;
    Shading shading = Shading::Smooth;
    bool nearest = false; // Sample the original texels, including on shared sheets.

    // The sheet clock belongs to this instance. Geometry and texture caches
    // stay shared when several actors use the same image at different rates.
    int columns = 1, rows = 1;
    float fps = 0;
    bool repeat = true;
    double frame = 0;

    // Only these shapes vary their geometry by side count. Bounding this
    // range also bounds the number of primitive variants in a renderer.
    static constexpr int MinSides = 3, MaxSides = 64;
    int sides = 24;
    bool usesSides() const
    {
        return shape == Shape::Cylinder || shape == Shape::Cone || shape == Shape::Polygon;
    }

    void advance(float dt);
    Vector4 uvRect() const;
};

struct Camera
{
    Vector3 eye{3, 2, -5};
    Vector3 target{0};
    Vector3 up{0, 1, 0};
    float fov = 60.0f;        // Vertical field of view in degrees.
    float nearPlane = 0.05f;
    float farPlane = 1000.0f;
    float orthoHeight = 0.0f; // Positive values select orthographic world units.
};

// Project a world-space label into drawable pixels using the renderer's camera.
std::optional<Vector2> project(const Camera& camera, Vector2 viewport, Vector3 position);

struct RenderStats
{
    unsigned draws = 0, shadowDraws = 0, culled = 0;
};

// Create, use and destroy this object with the same GL context current.
// Keeping GL types private lets scene code include Visual without including GLEW.
class Renderer
{
public:
    Renderer();
    ~Renderer();
    Renderer(Renderer&&) noexcept;
    Renderer& operator=(Renderer&&) noexcept;

    bool initialize(const std::filesystem::path& root, std::string& error);
    bool prepare(const Visual& visual, std::string& error, Animator* animator = nullptr);
    // When enabled, submit the 3D scene once here and again after begin().
    bool beginShadow(const Camera& camera, const Environment& environment);
    const RenderStats& stats() const;
    // The current camera projection remains available for diagnostic overlays.
    const Matrix4& worldToClip() const;
    void begin(int drawableWidth, int drawableHeight, const Camera& camera, const Vector3& clearColor,
               const Environment& environment = {});
    // Submit sprites after the 3D pass, in back-to-front order.
    void draw(const Visual& visual, const Matrix4& world, const Animator* animator = nullptr);
    void end();

private:
    struct State;
    std::unique_ptr<State> state;
};
}
