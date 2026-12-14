#pragma once

#include "../Math.h"

#include <filesystem>
#include <memory>
#include <string>

namespace tato
{
enum class Shape { Cube, Plane, Mesh, Sprite };

struct Visual
{
    Shape shape = Shape::Cube;
    Vector4 color{1.0f};
    std::string mesh;     // Relative to the project root. Required for Mesh.
    std::string texture;  // An empty path keeps the imported base color map.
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
    bool prepare(const Visual& visual, std::string& error);
    void begin(int drawableWidth, int drawableHeight, const Camera& camera, const Vector3& clearColor);
    // Submit sprites after the 3D pass, in back-to-front order.
    void draw(const Visual& visual, const Matrix4& world);
    void end();

private:
    struct State;
    std::unique_ptr<State> state;
};
}
