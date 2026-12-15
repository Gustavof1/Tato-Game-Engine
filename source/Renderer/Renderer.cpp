#include "Resources.h"
#include "ShadowMap.h"

#include <SDL.h>
#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <unordered_set>
#include <utility>

namespace tato
{
namespace
{
Matrix4 viewProjection(const Camera& camera, float aspect)
{
    const float y = camera.orthoHeight * 0.5f;
    const float x = y * aspect;
    const Matrix4 projection = y > 0
        ? glm::orthoLH_NO(-x, x, -y, y, camera.nearPlane, camera.farPlane)
        : glm::perspectiveLH_NO(glm::radians(camera.fov), aspect, camera.nearPlane, camera.farPlane);

    // A top-down camera may be looking along the default up vector. Pick a
    // perpendicular reference instead of passing a singular basis to lookAt.
    Vector3 forward = camera.target - camera.eye;
    if (glm::length2(forward) < 1e-10f) forward = Vector3(0, 0, 1);
    forward = glm::normalize(forward);
    Vector3 up = camera.up;
    if (glm::length2(glm::cross(up, forward)) < 1e-10f)
        up = std::abs(forward.y) < 0.9f ? Vector3(0, 1, 0) : Vector3(0, 0, 1);
    return projection * glm::lookAtLH(camera.eye, camera.eye + forward, up);
}

bool outsideView(const graphics::Part& part, const Matrix4& localToClip)
{
    // Express the six clip half-spaces in mesh coordinates. A box is
    // outside if even its most positive corner misses one plane.
    const auto rows = glm::transpose(localToClip);
    for (int axis = 0; axis < 3; ++axis)
        for (float sign : {-1.0f, 1.0f})
        {
            const auto plane = rows[3] + sign * rows[axis];
            const float radius = glm::dot(glm::abs(Vector3(plane)), part.extents);
            if (glm::dot(plane, Vector4(part.center, 1)) + radius < -1e-5f) return true;
        }
    return false;
}
}

std::optional<Vector2> project(const Camera& camera, Vector2 viewport, Vector3 position)
{
    if (viewport.x <= 0 || viewport.y <= 0) return std::nullopt;
    const auto clip = viewProjection(camera, viewport.x / viewport.y) * Vector4(position, 1);
    if (clip.w <= 0 || glm::any(glm::greaterThan(glm::abs(Vector3(clip)), Vector3(clip.w))))
        return std::nullopt;
    return (Vector2(clip) / clip.w * Vector2(0.5f, -0.5f) + Vector2(0.5f)) * viewport;
}

void Visual::advance(float dt)
{
    if (fps <= 0 || (rows == 1 && columns == 1)) return;
    const double count = static_cast<double>(columns) * rows;
    frame += static_cast<double>(dt) * fps;
    frame = repeat ? std::fmod(frame, count) : std::min(frame, count - 1);
}

Vector4 Visual::uvRect() const
{
    if (columns <= 0 || rows <= 0) return {0, 0, 1, 1};
    const int index = static_cast<int>(frame);
    const float w = 1.0f / columns, h = 1.0f / rows;
    return {(index % columns) * w, (index / columns) * h, w, h};
}

struct Renderer::State
{
    graphics::Resources resources;
    EnvironmentPass environment;
    graphics::ShadowMap shadow;
    bool shadowPass = false;
    RenderStats stats;
    GLuint program = 0, palette = 0;
#ifdef __EMSCRIPTEN__
    static constexpr GLenum paletteTarget = GL_TEXTURE_2D;
#else
    static constexpr GLenum paletteTarget = GL_TEXTURE_BUFFER;
    GLuint buffer = 0;
#endif
    GLint meshNode = -1, uvRect = -1, shading = -1, nearest = -1;
    std::vector<Matrix4> matrices;
    GLint viewProj = -1, transform = -1, tint = -1, textured = -1, overlay = -1;
    Matrix4 cameraMatrix{1.0f}, pixelMatrix{1.0f};
    std::unordered_set<std::string> reportedErrors;

    explicit State(const std::filesystem::path& root) : resources(root) {}
    ~State()
    {
        if (program) glDeleteProgram(program);
        if (palette) glDeleteTextures(1, &palette);
#ifndef __EMSCRIPTEN__
        if (buffer) glDeleteBuffers(1, &buffer);
#endif
    }

    void uploadPose(const std::vector<graphics::Bone>& bones, const std::vector<Matrix4>& pose)
    {
        // Matrices differ per mesh even when two parts share an animator.
        // Orphan the previous store to avoid waiting on the preceding draw.
        matrices.resize(bones.size());
        for (size_t i = 0; i < bones.size(); ++i)
            matrices[i] = pose.at(bones[i].joint) * bones[i].inverseBind;
#ifdef __EMSCRIPTEN__
        // One column per texel, one matrix per row. The rig limit (1024)
        // fits even the smallest WebGL 2 texture-size guarantee.
        glActiveTexture(GL_TEXTURE1);
        glBindTexture(paletteTarget, palette);
        glTexImage2D(paletteTarget, 0, GL_RGBA32F, 4, static_cast<GLsizei>(matrices.size()),
                     0, GL_RGBA, GL_FLOAT, matrices.data());
        glActiveTexture(GL_TEXTURE0);
#else
        glBindBuffer(GL_TEXTURE_BUFFER, buffer);
        glBufferData(GL_TEXTURE_BUFFER, static_cast<GLsizeiptr>(matrices.size() * sizeof(Matrix4)),
                     matrices.data(), GL_STREAM_DRAW);
        glBindBuffer(GL_TEXTURE_BUFFER, 0);
#endif
    }

    void loadShaders(const std::filesystem::path& directory)
    {
        program = graphics::loadProgram(directory / "surface.vert", directory / "surface.frag");
        environment.initialize(directory, program);

        // A texture buffer sidesteps the small vertex uniform budget on
        // GL 3.3. Four RGBA texels store the columns of each joint matrix.
        const Matrix4 identity(1);
        glGenTextures(1, &palette);
        glActiveTexture(GL_TEXTURE1);
        glBindTexture(paletteTarget, palette);
#ifdef __EMSCRIPTEN__
        glTexImage2D(paletteTarget, 0, GL_RGBA32F, 4, 1, 0, GL_RGBA, GL_FLOAT, glm::value_ptr(identity));
        glTexParameteri(paletteTarget, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
        glTexParameteri(paletteTarget, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
#else
        glGenBuffers(1, &buffer);
        glBindBuffer(GL_TEXTURE_BUFFER, buffer);
        glBufferData(GL_TEXTURE_BUFFER, sizeof(identity), glm::value_ptr(identity), GL_STREAM_DRAW);
        glTexBuffer(GL_TEXTURE_BUFFER, GL_RGBA32F, buffer);
        glBindBuffer(GL_TEXTURE_BUFFER, 0);
#endif
        glActiveTexture(GL_TEXTURE0);

        // Uniform locations stay valid until the next program link.
        viewProj = glGetUniformLocation(program, "uViewProj");
        transform = glGetUniformLocation(program, "uWorldTransform");
        tint = glGetUniformLocation(program, "uTint");
        textured = glGetUniformLocation(program, "uTextured");
        overlay = glGetUniformLocation(program, "uOverlay");
        meshNode = glGetUniformLocation(program, "uMeshNode");
        uvRect = glGetUniformLocation(program, "uUVRect");
        shading = glGetUniformLocation(program, "uShading");
        nearest = glGetUniformLocation(program, "uNearest");
        glUseProgram(program);
        glUniform1i(glGetUniformLocation(program, "uPalette"), 1);
        glUniform1i(glGetUniformLocation(program, "uShadowMap"), 2);
        glUniform1i(glGetUniformLocation(program, "uImage"), 0);
        glUseProgram(0);
    }
};

Renderer::Renderer() = default;
Renderer::~Renderer() = default;
Renderer::Renderer(Renderer&&) noexcept = default;
Renderer& Renderer::operator=(Renderer&&) noexcept = default;

bool Renderer::initialize(const std::filesystem::path& root, std::string& error)
{
    try
    {
        auto candidate = std::make_unique<State>(root);
        candidate->loadShaders(root / "shaders");
        state = std::move(candidate);
        return true;
    }
    catch (const std::exception& exception)
    {
        error = exception.what();
        return false;
    }
}

bool Renderer::prepare(const Visual& visual, std::string& error, Animator* animator)
{
    if (!state)
    {
        error = "Initialize the renderer before preparing a visual";
        return false;
    }
    try
    {
        const auto& model = state->resources.model(visual);
        if (visual.animation && !animator)
            throw std::runtime_error("Preparing animation requires a per-entity animator");
        if (animator) graphics::configure(*animator, model.rig, visual.animation);
        state->resources.texture(visual.texture);
        return true;
    }
    catch (const std::exception& exception)
    {
        error = exception.what();
        return false;
    }
}

const RenderStats& Renderer::stats() const { return state->stats; }
const Matrix4& Renderer::worldToClip() const { return state->cameraMatrix; }

bool Renderer::beginShadow(const Camera& camera, const Environment& environment)
{
    if (environment.sunIntensity <= 0 || !state->shadow.begin(
            camera.target, environment.sunDirection, environment.shadowDistance)) return false;
    state->stats = {};
    state->shadowPass = true;
    state->cameraMatrix = state->shadow.viewProjection();
    glUseProgram(state->program);
    glUniform1i(glGetUniformLocation(state->program, "uShadowPass"), GL_TRUE);
    glUniform1i(glGetUniformLocation(state->program, "uShadows"), GL_FALSE);
    return true;
}

void Renderer::begin(int width, int height, const Camera& camera, const Vector3& clearColor,
                     const Environment& environment)
{
    // A minimized window may report a zero drawable size.
    if (width < 1) width = 1;
    if (height < 1) height = 1;
    state->cameraMatrix = viewProjection(camera, static_cast<float>(width) / static_cast<float>(height));
    if (!state->shadowPass) state->stats = {};
    glDisable(GL_POLYGON_OFFSET_FILL);
    state->environment.begin(width, height, camera, state->cameraMatrix, clearColor, environment);
    glUniform1i(glGetUniformLocation(state->program, "uShadowPass"), GL_FALSE);
    glUniform1i(glGetUniformLocation(state->program, "uShadows"), state->shadowPass);
    if (state->shadowPass)
    {
        glActiveTexture(GL_TEXTURE2);
        glBindTexture(GL_TEXTURE_2D, state->shadow.texture());
        glActiveTexture(GL_TEXTURE0);
        glUniformMatrix4fv(glGetUniformLocation(state->program, "uLightMatrix"), 1, GL_FALSE,
                           glm::value_ptr(state->shadow.viewProjection()));
        state->shadowPass = false;
    }
    state->pixelMatrix = glm::orthoLH_NO(0.0f, static_cast<float>(width),
                                        static_cast<float>(height), 0.0f, -1.0f, 1.0f);
}

void Renderer::draw(const Visual& visual, const Matrix4& world, const Animator* animator)
{
    try
    {
        // Lazy lookup also handles visuals added by game code after scene load.
        if (visual.shape == Shape::Sprite) state->environment.resolve();
        const auto& model = state->resources.model(visual);
        const auto& pose = animator && model.rig && animator->rig() == model.rig.get()
            ? animator->pose() : model.restPose;
        const GLuint overrideMap = state->resources.texture(visual.texture);
        const bool sprite = visual.shape == Shape::Sprite;
        if (sprite) glDisable(GL_DEPTH_TEST);
        else glEnable(GL_DEPTH_TEST);
        glUniform1i(state->overlay, sprite);
        glUniform1i(state->shading, static_cast<GLint>(visual.shading));
        glUniform1i(state->nearest, visual.nearest);
        const Matrix4& projection = sprite ? state->pixelMatrix : state->cameraMatrix;
        glUniformMatrix4fv(state->viewProj, 1, GL_FALSE, glm::value_ptr(projection));
        glUniformMatrix4fv(state->transform, 1, GL_FALSE, glm::value_ptr(world));

        const Vector4 uv = visual.uvRect();
        glUniform4fv(state->uvRect, 1, glm::value_ptr(uv));
        if (model.rig)
        {
            glActiveTexture(GL_TEXTURE1);
            glBindTexture(State::paletteTarget, state->palette);
            glActiveTexture(GL_TEXTURE0);
        }
        for (const auto& placement : model.placements)
        {
            const auto& part = model.parts.at(placement.mesh);
            if (!part) continue; // Ignore line and point primitives.
            const auto& node = placement.node < 0 ? placement.rest : pose.at(placement.node);
            // Skinning can move vertices beyond their rest bounds.
            if (!sprite && part->bones.empty() && outsideView(*part, projection * world * node))
            {
                ++state->stats.culled;
                continue;
            }
            glUniformMatrix4fv(state->meshNode, 1, GL_FALSE, glm::value_ptr(node));
            if (!part->bones.empty()) state->uploadPose(part->bones, pose);
            const auto image = overrideMap ? overrideMap : part->texture;
            const Vector4 color = visual.color * part->color;
            glUniform4fv(state->tint, 1, glm::value_ptr(color));
            glUniform1i(state->textured, image != 0);
            glBindTexture(GL_TEXTURE_2D, image);
            glBindVertexArray(part->vao);
            glDrawElements(GL_TRIANGLES, part->count, GL_UNSIGNED_INT, nullptr);
            if (state->shadowPass) ++state->stats.shadowDraws;
            else ++state->stats.draws;
        }
    }
    catch (const std::exception& exception)
    {
        if (state->reportedErrors.insert(exception.what()).second)
            SDL_Log("Skipping visual: %s", exception.what());
    }
}

void Renderer::end()
{
    state->environment.resolve();
    glBindVertexArray(0);
    glBindTexture(GL_TEXTURE_2D, 0);
    glUseProgram(0);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_BLEND);
}
}
