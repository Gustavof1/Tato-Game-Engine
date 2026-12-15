#pragma once

#include "ModelData.h"

#include <GL/glew.h>
#include <map>
#include <unordered_map>
#include <utility>
#include <vector>

namespace tato::graphics
{
// Resources owns the GPU allocations. A model borrows its material textures
// from the same cache for the lifetime of this renderer.
struct Texture
{
    GLuint id = 0;
    Texture() = default;
    ~Texture();
    Texture(const Texture&) = delete;
    Texture& operator=(const Texture&) = delete;
};

struct Part
{
    GLuint vao = 0, vertices = 0, indices = 0;
    GLsizei count = 0;
    Vector3 center{0}, extents{0};
    Vector4 color{1.0f};
    GLuint texture = 0;
    std::vector<Bone> bones;
    Part() = default;
    ~Part();
    Part(const Part&) = delete;
    Part& operator=(const Part&) = delete;
};

struct Model
{
    std::vector<std::unique_ptr<Part>> parts;
    std::vector<Placement> placements;
    std::shared_ptr<const Rig> rig;
    std::vector<Matrix4> restPose;
};

class Resources
{
public:
    explicit Resources(const std::filesystem::path& root);
    const Model& model(const Visual& visual);
    GLuint texture(const std::string& name);

private:
    Model import(const std::string& name);
    std::filesystem::path root;
    std::unordered_map<std::string, Texture> textures;
    std::unordered_map<std::string, Model> models;
    std::map<std::pair<Shape, int>, Model> primitives;
};
}
