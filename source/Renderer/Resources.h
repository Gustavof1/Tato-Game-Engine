#pragma once

#include "Renderer.h"

#include <GL/glew.h>
#include <unordered_map>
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
    Vector4 color{1.0f};
    GLuint texture = 0;
    Part() = default;
    ~Part();
    Part(const Part&) = delete;
    Part& operator=(const Part&) = delete;
};

using Model = std::vector<std::unique_ptr<Part>>;

class Resources
{
public:
    explicit Resources(const std::filesystem::path& root);
    const Model& model(const Visual& visual);
    GLuint texture(const std::string& name);

private:
    std::filesystem::path resolve(const std::string& name) const;
    Model import(const std::string& name);
    std::filesystem::path root;
    std::unordered_map<std::string, Texture> textures;
    std::unordered_map<std::string, Model> models;
    Model cube, plane, sprite;
};
}
