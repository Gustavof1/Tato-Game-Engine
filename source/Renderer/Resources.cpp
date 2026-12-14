// Mesh, vertex upload and texture handling adapted from the original engine.
// Assimp reads model formats. SDL_image decodes external and embedded images.
#include "Resources.h"

#include <SDL.h>
#include <SDL_image.h>
#include <assimp/Importer.hpp>
#include <assimp/material.h>
#include <assimp/postprocess.h>
#include <assimp/scene.h>
#include <cstddef>
#include <limits>
#include <stdexcept>
#include <utility>

namespace tato::graphics
{
namespace fs = std::filesystem;

Texture::~Texture()
{
    if (id) glDeleteTextures(1, &id);
}

Part::~Part()
{
    if (vao) glDeleteVertexArrays(1, &vao);
    if (vertices) glDeleteBuffers(1, &vertices);
    if (indices) glDeleteBuffers(1, &indices);
}

namespace
{
struct Vertex
{
    Vector3 position;
    Vector3 normal;
    Vector2 uv;
    Influences skin{};
};

// All shapes share a single layout, so a custom mesh uses exactly the same
// draw path as a primitive. Offsets account for alignment in the GLM build.
std::unique_ptr<Part> upload(const std::vector<Vertex>& vertices,
                             const std::vector<GLuint>& indices)
{
    if (indices.size() > static_cast<std::size_t>((std::numeric_limits<GLsizei>::max)()))
        throw std::runtime_error("Mesh exceeds the OpenGL draw count limit");

    auto part = std::make_unique<Part>();
    if (vertices.empty()) throw std::runtime_error("Cannot upload an empty mesh");
    Vector3 lo = vertices.front().position, hi = lo;
    for (const auto& vertex : vertices)
    {
        lo = glm::min(lo, vertex.position);
        hi = glm::max(hi, vertex.position);
    }
    part->center = (hi + lo) * 0.5f;
    part->extents = (hi - lo) * 0.5f;
    part->count = static_cast<GLsizei>(indices.size());
    glGenVertexArrays(1, &part->vao);
    glBindVertexArray(part->vao);
    glGenBuffers(1, &part->vertices);
    glBindBuffer(GL_ARRAY_BUFFER, part->vertices);
    const auto vertexBytes = static_cast<GLsizeiptr>(vertices.size() * sizeof(Vertex));
    glBufferData(GL_ARRAY_BUFFER, vertexBytes, vertices.data(), GL_STATIC_DRAW);
    glGenBuffers(1, &part->indices);
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, part->indices);
    const auto indexBytes = static_cast<GLsizeiptr>(indices.size() * sizeof(GLuint));
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, indexBytes, indices.data(), GL_STATIC_DRAW);
    constexpr auto stride = static_cast<GLsizei>(sizeof(Vertex));
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, nullptr);
    glEnableVertexAttribArray(1);
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, stride,
                          reinterpret_cast<void*>(offsetof(Vertex, normal)));
    glEnableVertexAttribArray(2);
    glVertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, stride,
                          reinterpret_cast<void*>(offsetof(Vertex, uv)));
    // Joint IDs are integer attributes. Normalizing them as colors would
    // silently redirect vertices to the wrong bones on larger rigs.
    glEnableVertexAttribArray(3);
    glVertexAttribIPointer(3, 4, GL_INT, stride,
        reinterpret_cast<void*>(offsetof(Vertex, skin) + offsetof(Influences, indices)));
    glEnableVertexAttribArray(4);
    glVertexAttribPointer(4, 4, GL_FLOAT, GL_FALSE, stride,
        reinterpret_cast<void*>(offsetof(Vertex, skin) + offsetof(Influences, weights)));
    glBindVertexArray(0);
    glBindBuffer(GL_ARRAY_BUFFER, 0);
    return part;
}

// A face has its own four vertices so normals stay sharp along cube edges.
Model primitive(Shape shape)
{
    std::vector<Vertex> vertices;
    std::vector<GLuint> indices;
    auto face = [&](Vector3 center, Vector3 right, Vector3 down, Vector3 normal)
    {
        const auto first = static_cast<GLuint>(vertices.size());
        right *= 0.5f;
        down *= 0.5f;
        vertices.push_back({center - right - down, normal, {0, 0}});
        vertices.push_back({center + right - down, normal, {1, 0}});
        vertices.push_back({center + right + down, normal, {1, 1}});
        vertices.push_back({center - right + down, normal, {0, 1}});
        indices.insert(indices.end(), {first, first + 1, first + 2, first, first + 2, first + 3});
    };
    const Vector3 x{1, 0, 0}, y{0, 1, 0}, z{0, 0, 1};
    if (shape == Shape::Sprite)
        face(Vector3(0), x, y, z);
    else if (shape == Shape::Plane)
        face(Vector3(0), x, -z, y);
    else
    {
        face(-0.5f * z,  x, -y, -z);
        face( 0.5f * z, -x, -y,  z);
        face(-0.5f * x, -z, -y, -x);
        face( 0.5f * x,  z, -y,  x);
        face( 0.5f * y,  x, -z,  y);
        face(-0.5f * y,  x,  z, -y);
    }
    Model result;
    result.parts.push_back(upload(vertices, indices));
    result.placements.emplace_back();
    return result;
}

GLuint loadImage(SDL_Surface* image, const std::string& name)
{
    using Surface = std::unique_ptr<SDL_Surface, decltype(&SDL_FreeSurface)>;
    Surface source(image, SDL_FreeSurface);
    if (!source) throw std::runtime_error(name + ": " + IMG_GetError());
    Surface rgba(SDL_ConvertSurfaceFormat(source.get(), SDL_PIXELFORMAT_RGBA32, 0), SDL_FreeSurface);
    if (!rgba) throw std::runtime_error(name + ": " + SDL_GetError());

    GLint limit = 0;
    glGetIntegerv(GL_MAX_TEXTURE_SIZE, &limit);
    if (rgba->w > limit || rgba->h > limit)
        throw std::runtime_error(name + ": image exceeds GPU texture size limit");

    GLuint id = 0;
    glGenTextures(1, &id);
    glBindTexture(GL_TEXTURE_2D, id);
    // SDL surfaces may have padding after each row. OpenGL expects a stride
    // expressed in pixels, whereas SDL reports the stride in bytes.
    glPixelStorei(GL_UNPACK_ROW_LENGTH, rgba->pitch / 4);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, rgba->w, rgba->h, 0, GL_RGBA,
                 GL_UNSIGNED_BYTE, rgba->pixels);
    glPixelStorei(GL_UNPACK_ROW_LENGTH, 0);
    glGenerateMipmap(GL_TEXTURE_2D);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    return id;
}

SDL_Surface* embeddedImage(const aiTexture& image)
{
    // Assimp uses height zero for a compressed file blob. Nonzero height
    // means a raw BGRA texel array, valid only while the importer is alive.
    constexpr unsigned int limit = (std::numeric_limits<int>::max)();
    if (!image.pcData || !image.mWidth || image.mWidth > limit || image.mHeight > limit)
        throw std::runtime_error("Invalid embedded image dimensions");
    if (image.mHeight == 0)
    {
        SDL_RWops* bytes = SDL_RWFromConstMem(image.pcData, static_cast<int>(image.mWidth));
        return bytes ? IMG_Load_RW(bytes, 1) : nullptr;
    }
    if (image.mWidth > limit / 4) throw std::runtime_error("Embedded image row too wide");
    return SDL_CreateRGBSurfaceWithFormatFrom(image.pcData, static_cast<int>(image.mWidth),
        static_cast<int>(image.mHeight), 32, static_cast<int>(image.mWidth * 4), SDL_PIXELFORMAT_BGRA32);
}
}

Resources::Resources(const fs::path& project)
    : root(fs::canonical(project)), cube(primitive(Shape::Cube)),
      plane(primitive(Shape::Plane)), sprite(primitive(Shape::Sprite))
{
}

const Model& Resources::model(const Visual& visual)
{
    switch (visual.shape)
    {
        case Shape::Cube: return cube;
        case Shape::Plane: return plane;
        case Shape::Sprite: return sprite;
        case Shape::Mesh: break;
    }
    auto found = models.find(visual.mesh);
    if (found != models.end()) return found->second;
    // Publish only complete models. A failed import must be possible to retry.
    return models.emplace(visual.mesh, import(visual.mesh)).first->second;
}

GLuint Resources::texture(const std::string& name)
{
    if (name.empty()) return 0;
    auto& entry = textures[name];
    if (!entry.id) entry.id = loadImage(IMG_Load(resolveFile(root, name).u8string().c_str()), name);
    return entry.id;
}

Model Resources::import(const std::string& name)
{
    const auto path = resolveFile(root, name);
    ModelData data(path);
    const auto* scene = data.source;
    Model result;
    result.rig = data.rig;
    result.placements = std::move(data.placements);
    result.parts.resize(scene->mNumMeshes);
    if (result.rig)
    {
        Animator rest;
        rest.bind(result.rig);
        result.restPose = rest.pose();
    }
    for (unsigned int i = 0; i < scene->mNumMeshes; ++i)
    {
        const aiMesh& mesh = *scene->mMeshes[i];
        std::vector<Vertex> vertices;
        std::vector<GLuint> indices;
        vertices.reserve(mesh.mNumVertices);
        for (unsigned int v = 0; v < mesh.mNumVertices; ++v)
        {
            const auto p = mesh.mVertices[v];
            const auto n = mesh.HasNormals() ? mesh.mNormals[v] : aiVector3D(0, 1, 0);
            const auto uv = mesh.HasTextureCoords(0) ? mesh.mTextureCoords[0][v] : aiVector3D();
            vertices.push_back({{p.x, p.y, p.z}, {n.x, n.y, n.z}, {uv.x, uv.y}});
            if (mesh.HasBones()) vertices.back().skin = data.weights[i][v];
        }
        for (unsigned int f = 0; f < mesh.mNumFaces; ++f)
        {
            const auto& face = mesh.mFaces[f];
            if (face.mNumIndices == 3)
                indices.insert(indices.end(), face.mIndices, face.mIndices + 3);
        }
        if (indices.empty()) continue;
        auto part = upload(vertices, indices);
        if (mesh.mMaterialIndex < scene->mNumMaterials)
        {
            // glTF uses base color. Older formats expose the diffuse material.
            const aiMaterial& material = *scene->mMaterials[mesh.mMaterialIndex];
            aiColor4D color;
            if (material.Get(AI_MATKEY_BASE_COLOR, color) == AI_SUCCESS ||
                material.Get(AI_MATKEY_COLOR_DIFFUSE, color) == AI_SUCCESS)
                part->color = Vector4(color.r, color.g, color.b, color.a);

            aiString reference;
            if (material.GetTexture(aiTextureType_BASE_COLOR, 0, &reference) == AI_SUCCESS ||
                material.GetTexture(aiTextureType_DIFFUSE, 0, &reference) == AI_SUCCESS)
            {
                if (const aiTexture* embedded = scene->GetEmbeddedTexture(reference.C_Str()))
                {
                    // Embedded indices are local to one file. A NUL separates
                    // this key from any directly loadable filename.
                    auto& entry = textures[name + '\0' + reference.C_Str()];
                    if (!entry.id) entry.id = loadImage(embeddedImage(*embedded), name);
                    part->texture = entry.id;
                }
                else
                {
                    const auto relative = path.parent_path().lexically_relative(root);
                    part->texture = texture((relative / fs::u8path(reference.C_Str())).generic_u8string());
                }
            }
        }
        part->bones = std::move(data.bones[i]);
        result.parts[i] = std::move(part);
    }
    return result;
}
}
