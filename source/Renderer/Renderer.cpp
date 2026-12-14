#include "Resources.h"

#include <SDL.h>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <unordered_set>
#include <utility>

namespace tato
{
namespace
{
// Once attached, the program keeps the compiled shader alive until the
// program is deleted. This also handles an error in the following stage.
void attach(GLuint program, GLenum type, const std::filesystem::path& path)
{
    std::ifstream input(path);
    if (!input) throw std::runtime_error("Cannot read shader " + path.u8string());
    std::ostringstream contents;
    contents << input.rdbuf();
    const auto source = contents.str();
    const char* text = source.c_str();
    const GLuint shader = glCreateShader(type);
    if (!shader) throw std::runtime_error("Cannot allocate shader " + path.u8string());
    glShaderSource(shader, 1, &text, nullptr);
    glCompileShader(shader);
    GLint success = 0;
    glGetShaderiv(shader, GL_COMPILE_STATUS, &success);
    if (!success)
    {
        char message[4096]{};
        glGetShaderInfoLog(shader, static_cast<GLsizei>(sizeof(message)), nullptr, message);
        glDeleteShader(shader);
        throw std::runtime_error(path.u8string() + ": " + message);
    }
    glAttachShader(program, shader);
    glDeleteShader(shader);
}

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
}

struct Renderer::State
{
    graphics::Resources resources;
    GLuint program = 0;
    GLint viewProj = -1, transform = -1, tint = -1, textured = -1, overlay = -1;
    Matrix4 cameraMatrix{1.0f}, pixelMatrix{1.0f};
    std::unordered_set<std::string> reportedErrors;

    explicit State(const std::filesystem::path& root) : resources(root) {}
    ~State() { if (program) glDeleteProgram(program); }

    void loadShaders(const std::filesystem::path& directory)
    {
        program = glCreateProgram();
        if (!program) throw std::runtime_error("Cannot allocate OpenGL program");
        attach(program, GL_VERTEX_SHADER, directory / "surface.vert");
        attach(program, GL_FRAGMENT_SHADER, directory / "surface.frag");
        glLinkProgram(program);
        GLint success = 0;
        glGetProgramiv(program, GL_LINK_STATUS, &success);
        if (!success)
        {
            char message[4096]{};
            glGetProgramInfoLog(program, static_cast<GLsizei>(sizeof(message)), nullptr, message);
            throw std::runtime_error(std::string("Shader link failed: ") + message);
        }

        // Uniform locations stay valid until the next program link.
        viewProj = glGetUniformLocation(program, "uViewProj");
        transform = glGetUniformLocation(program, "uWorldTransform");
        tint = glGetUniformLocation(program, "uTint");
        textured = glGetUniformLocation(program, "uTextured");
        overlay = glGetUniformLocation(program, "uOverlay");
        glUseProgram(program);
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

bool Renderer::prepare(const Visual& visual, std::string& error)
{
    if (!state)
    {
        error = "Initialize the renderer before preparing a visual";
        return false;
    }
    try
    {
        state->resources.model(visual);
        state->resources.texture(visual.texture);
        return true;
    }
    catch (const std::exception& exception)
    {
        error = exception.what();
        return false;
    }
}

void Renderer::begin(int width, int height, const Camera& camera, const Vector3& clearColor)
{
    // A minimized window may report a zero drawable size.
    if (width < 1) width = 1;
    if (height < 1) height = 1;
    glViewport(0, 0, width, height);
    glDepthMask(GL_TRUE);
    glDisable(GL_CULL_FACE);
    glDisable(GL_SCISSOR_TEST);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glClearColor(clearColor.x, clearColor.y, clearColor.z, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    glUseProgram(state->program);
    glActiveTexture(GL_TEXTURE0);

    state->cameraMatrix = viewProjection(camera, static_cast<float>(width) / static_cast<float>(height));
    state->pixelMatrix = glm::orthoLH_NO(0.0f, static_cast<float>(width),
                                        static_cast<float>(height), 0.0f, -1.0f, 1.0f);
}

void Renderer::draw(const Visual& visual, const Matrix4& world)
{
    try
    {
        // Lazy lookup also handles visuals added by game code after scene load.
        const auto& parts = state->resources.model(visual);
        const GLuint overrideMap = state->resources.texture(visual.texture);
        const bool sprite = visual.shape == Shape::Sprite;
        if (sprite) glDisable(GL_DEPTH_TEST);
        else glEnable(GL_DEPTH_TEST);
        glUniform1i(state->overlay, sprite);
        const Matrix4& projection = sprite ? state->pixelMatrix : state->cameraMatrix;
        glUniformMatrix4fv(state->viewProj, 1, GL_FALSE, glm::value_ptr(projection));
        glUniformMatrix4fv(state->transform, 1, GL_FALSE, glm::value_ptr(world));

        for (const auto& part : parts)
        {
            const auto image = overrideMap ? overrideMap : part->texture;
            const Vector4 color = visual.color * part->color;
            glUniform4fv(state->tint, 1, glm::value_ptr(color));
            glUniform1i(state->textured, image != 0);
            glBindTexture(GL_TEXTURE_2D, image);
            glBindVertexArray(part->vao);
            glDrawElements(GL_TRIANGLES, part->count, GL_UNSIGNED_INT, nullptr);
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
    glBindVertexArray(0);
    glBindTexture(GL_TEXTURE_2D, 0);
    glUseProgram(0);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_BLEND);
}
}
