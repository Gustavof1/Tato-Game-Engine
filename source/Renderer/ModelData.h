#pragma once
#include "../Animation/Animation.h"
#include "Renderer.h"
#include <assimp/Importer.hpp>
#include <assimp/scene.h>
#include <vector>

namespace tato::graphics
{
// Skin matrices are local to a mesh. Two meshes in one file may give the
// same joint different inverse binds, even though they share a single pose.
struct Bone
{
    int joint;
    Matrix4 inverseBind;
};

struct Placement
{
    unsigned mesh = 0;
    int node = -1;
    Matrix4 rest{1.0f};
};

struct Influences
{
    glm::ivec4 indices{0};
    Vector4 weights{0};
};

// The inspector and renderer take exactly the same import path. This type
// needs no graphics context. All Assimp pointers expire with importer.
struct ModelData
{
    explicit ModelData(const std::filesystem::path& path);
    Assimp::Importer importer;
    const aiScene* source;
    std::shared_ptr<const Rig> rig;
    std::vector<Placement> placements;
    std::vector<std::vector<Bone>> bones;
    std::vector<std::vector<Influences>> weights;
};

std::filesystem::path resolveFile(const std::filesystem::path& root, const std::string& name);
void configure(Animator& player, const std::shared_ptr<const Rig>& rig,
               const std::optional<Playback>& playback);
}
