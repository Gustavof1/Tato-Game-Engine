#include "ModelData.h"
#include <assimp/config.h>
#include <assimp/postprocess.h>
#include <cmath>
#include <stdexcept>

namespace tato::graphics
{
namespace fs = std::filesystem;
namespace
{
// Assimp uses row-indexed matrices. GLM takes columns. Assimp has already
// converted both the skeleton and mesh to Tato's left-handed convention.
Matrix4 convert(const aiMatrix4x4& m)
{
    return Matrix4(m.a1, m.b1, m.c1, m.d1, m.a2, m.b2, m.c2, m.d2,
                   m.a3, m.b3, m.c3, m.d3, m.a4, m.b4, m.c4, m.d4);
}

void visit(const aiNode& node, const Matrix4& parent, int& next, ModelData& data)
{
    const auto rest = parent * convert(node.mTransformation);
    const int index = next++;
    for (unsigned i = 0; i < node.mNumMeshes; ++i)
    {
        const auto mesh = node.mMeshes[i];
        if (mesh >= data.source->mNumMeshes) throw std::runtime_error("Invalid node mesh index");
        data.placements.push_back({mesh, data.rig ? index : -1, rest});
    }
    for (unsigned i = 0; i < node.mNumChildren; ++i)
        visit(*node.mChildren[i], rest, next, data);
}

void readSkin(const aiMesh& mesh, const Rig& rig, std::vector<Bone>& bones,
              std::vector<Influences>& weights)
{
    weights.resize(mesh.mNumVertices);
    for (unsigned i = 0; i < mesh.mNumBones; ++i)
    {
        const auto& bone = *mesh.mBones[i];
        const int joint = rig.joint(bone.mName.C_Str());
        if (joint < 0) throw std::runtime_error(std::string("Missing or ambiguous joint: ") + bone.mName.C_Str());
        bones.push_back({joint, convert(bone.mOffsetMatrix)});
        for (unsigned j = 0; j < bone.mNumWeights; ++j)
        {
            const auto& w = bone.mWeights[j];
            if (w.mVertexId >= weights.size() || !std::isfinite(w.mWeight) || w.mWeight < 0)
                throw std::runtime_error("Invalid skin weight");
            if (w.mWeight == 0) continue;
            auto& influence = weights[w.mVertexId];
            int slot = 0;
            while (slot < 4 && influence.weights[slot] > 0) ++slot;
            if (slot == 4) throw std::runtime_error("More than four weights after Assimp reduction");
            influence.indices[slot] = static_cast<int>(i);
            influence.weights[slot] = w.mWeight;
        }
    }
    for (auto& influence : weights)
    {
        // A zero sum means the vertex stays rigid on its mesh node.
        const float sum = glm::dot(influence.weights, Vector4(1));
        if (sum > 0) influence.weights /= sum;
    }
}
}

fs::path resolveFile(const fs::path& root, const std::string& name)
{
    const fs::path file = fs::u8path(name);
    if (name.empty() || file.has_root_path() || name.find('\0') != std::string::npos)
        throw std::runtime_error("Expected a project-relative asset path: " + name);
    const auto path = fs::canonical(root / file);
    const auto relative = path.lexically_relative(root);
    if (relative.empty() || *relative.begin() == ".." || !fs::is_regular_file(path))
        throw std::runtime_error("Asset must be a file inside the project: " + name);
    return path;
}

ModelData::ModelData(const fs::path& path)
{
    // PreTransformVertices discards the hierarchy and animation channels.
    // Keep all node placements, including repeated instances of one mesh.
    importer.SetPropertyInteger(AI_CONFIG_PP_LBW_MAX_WEIGHTS, 4);
    source = importer.ReadFile(path.u8string(), aiProcess_Triangulate | aiProcess_GenSmoothNormals |
        aiProcess_LimitBoneWeights | aiProcess_ConvertToLeftHanded);
    if (!source || !source->mRootNode)
        throw std::runtime_error(path.u8string() + ": " + importer.GetErrorString());
    bool animated = source->HasAnimations();
    for (unsigned i = 0; i < source->mNumMeshes; ++i)
        animated = animated || source->mMeshes[i]->HasBones();
    if (animated) rig = Rig::import(*source);

    int index = 0;
    visit(*source->mRootNode, Matrix4(1), index, *this);
    // A skinned mesh and a rigid instance of the same mesh cannot share
    // one vertex palette. Separate actors can still share the whole model.
    std::vector<bool> placed(source->mNumMeshes);
    for (const auto& placement : placements)
    {
        if (placed[placement.mesh] && source->mMeshes[placement.mesh]->HasBones())
            throw std::runtime_error("Export a distinct mesh for each skinned node");
        placed[placement.mesh] = true;
    }
    if (rig && rig->joints().size() != static_cast<size_t>(index))
        throw std::runtime_error("Skeleton does not match the imported hierarchy");
    bones.resize(source->mNumMeshes);
    weights.resize(source->mNumMeshes);
    bool triangles = false;
    for (unsigned i = 0; i < source->mNumMeshes; ++i)
    {
        const auto& mesh = *source->mMeshes[i];
        if (mesh.HasBones()) readSkin(mesh, *rig, bones[i], weights[i]);
        for (unsigned f = 0; f < mesh.mNumFaces; ++f)
            if (mesh.mFaces[f].mNumIndices == 3) { triangles = true; break; }
    }
    if (!triangles || placements.empty()) throw std::runtime_error(path.u8string() + ": no triangle geometry");
}

void configure(Animator& player, const std::shared_ptr<const Rig>& rig,
               const std::optional<Playback>& playback)
{
    player.bind(rig);
    if (!playback) return;
    if (!rig || !player.play(playback->clip, playback->loop, playback->speed))
        throw std::runtime_error("No matching embedded animation for '" + playback->clip + "'");
    player.pause(playback->paused);
}
}
