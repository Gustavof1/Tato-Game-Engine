#include "Environment.h"
#include "Renderer.h"
#include "GL.h"
#ifdef __EMSCRIPTEN__
#include <emscripten/html5_webgl.h>
#endif
#include <SDL_log.h>
#include <algorithm>
#include <array>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <utility>

namespace tato
{
namespace
{
// Once attached, the program retains a compiled shader until link cleanup.
// Releasing the temporary handle here also covers a failed second stage.
void attach(GLuint program, GLenum type, const std::filesystem::path& path)
{
    std::ifstream input(path);
    if (!input) throw std::runtime_error("Cannot read shader " + path.u8string());
    std::ostringstream contents;
    contents << input.rdbuf();
    auto source = contents.str();
#ifdef __EMSCRIPTEN__
    // Keep one set of shaders. #line preserves artist-facing error locations.
    if (source.rfind("#version 330 core", 0) == 0)
        source.replace(0, source.find('\n'),
            "#version 300 es\nprecision highp float;\nprecision highp int;\n"
            "precision highp sampler2DShadow;\n#line 2");
#endif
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

// Only allocate an offscreen target when a scene actually needs a display
// transform. Depth is used by world geometry and never sampled by the filter.
struct WorldTarget
{
    GLuint framebuffer = 0, color = 0, depth = 0;
    int width = 0, height = 0;

    ~WorldTarget() { release(); }

    void release()
    {
        glDeleteFramebuffers(1, &framebuffer);
        glDeleteTextures(1, &color);
        glDeleteRenderbuffers(1, &depth);
        framebuffer = color = depth = 0;
    }

    bool bind(int w, int h)
    {
        if (width == w && height == h)
        {
            glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
            return framebuffer != 0;
        }
        release();
        width = w;
        height = h;
        glGenFramebuffers(1, &framebuffer);
        glGenTextures(1, &color);
        glGenRenderbuffers(1, &depth);
        if (framebuffer && color && depth)
        {
            glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
            glBindTexture(GL_TEXTURE_2D, color);
#ifdef __EMSCRIPTEN__
            // Some mobile GPUs can sample float textures but cannot render to
            // them. Keep exposure and the display transform on an LDR target.
            if (!emscripten_webgl_enable_extension(emscripten_webgl_get_current_context(),
                                                   "EXT_color_buffer_float"))
                glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr);
            else
#endif
                glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA16F, w, h, 0, GL_RGBA, GL_HALF_FLOAT, nullptr);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
            glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, color, 0);
            glBindTexture(GL_TEXTURE_2D, 0);
            glBindRenderbuffer(GL_RENDERBUFFER, depth);
            glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT24, w, h);
            glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, depth);
            glBindRenderbuffer(GL_RENDERBUFFER, 0);
            if (glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE) return true;
        }

        // Keep the scene editable if a window size exceeds the GPU's limits.
        // Retry only on resize to avoid flooding the log or driver.
        SDL_Log("Cannot allocate %dx%d HDR buffer. Drawing directly until resize.", w, h);
        glBindFramebuffer(GL_FRAMEBUFFER, 0);
        release();
        return false;
    }
};
}

unsigned int graphics::loadProgram(const std::filesystem::path& vertex,
                                   const std::filesystem::path& fragment)
{
    const GLuint program = glCreateProgram();
    if (!program) throw std::runtime_error("Cannot allocate OpenGL program");
    try
    {
        attach(program, GL_VERTEX_SHADER, vertex);
        attach(program, GL_FRAGMENT_SHADER, fragment);
        glLinkProgram(program);
        GLint success = 0;
        glGetProgramiv(program, GL_LINK_STATUS, &success);
        if (!success)
        {
            char message[4096]{};
            glGetProgramInfoLog(program, static_cast<GLsizei>(sizeof(message)), nullptr, message);
            throw std::runtime_error(fragment.u8string() + ": shader link failed: " + message);
        }
        return program;
    }
    catch (...)
    {
        glDeleteProgram(program);
        throw;
    }
}

struct EnvironmentPass::Impl
{
    GLuint surface = 0, sky = 0, post = 0, screen = 0;
    WorldTarget target;
    bool pending = false;

    ~Impl()
    {
        if (sky) glDeleteProgram(sky);
        if (post) glDeleteProgram(post);
        if (screen) glDeleteVertexArrays(1, &screen);
    }

    // A screen pass overwrites the target completely. Alpha blending is
    // restored for the next draws, which may include transparent sprites.
    void drawScreen() const
    {
        glDisable(GL_DEPTH_TEST);
        glDisable(GL_BLEND);
        glBindVertexArray(screen);
        glDrawArrays(GL_TRIANGLES, 0, 3);
        glBindVertexArray(0);
        glUseProgram(surface);
        glEnable(GL_BLEND);
    }

    void uploadLights(const Environment& env, const Vector3& eye, const Vector3& sun) const
    {
        glUseProgram(surface);
        glUniform3fv(glGetUniformLocation(surface, "uEye"), 1, glm::value_ptr(eye));
        glUniform3fv(glGetUniformLocation(surface, "uSunDirection"), 1, glm::value_ptr(sun));
        const Vector3 radiance = env.sunColor * env.sunIntensity;
        glUniform3fv(glGetUniformLocation(surface, "uSunRadiance"), 1, glm::value_ptr(radiance));
        glUniform3fv(glGetUniformLocation(surface, "uAmbient"), 1, glm::value_ptr(env.ambient));
        glUniform3fv(glGetUniformLocation(surface, "uFogColor"), 1, glm::value_ptr(env.fogColor));
        glUniform1f(glGetUniformLocation(surface, "uFogDensity"), env.fogDensity);

        // Upload the active prefix in two calls, once for both skinned and
        // rigid surfaces. A C++ application may supply more lights than JSON.
        const auto count = static_cast<GLsizei>(std::min<std::size_t>(env.lights.size(), Environment::MaxLights));
        glUniform1i(glGetUniformLocation(surface, "uLightCount"), count);
        if (!count) return;
        std::array<Vector4, Environment::MaxLights> positions, colors;
        for (int i = 0; i < count; ++i)
        {
            const auto& light = env.lights[i];
            positions[i] = Vector4(light.position, light.radius);
            colors[i] = Vector4(light.color * light.intensity, 0.0f);
        }
        glUniform4fv(glGetUniformLocation(surface, "uPointPositionRadius[0]"), count,
                     glm::value_ptr(positions[0]));
        glUniform4fv(glGetUniformLocation(surface, "uPointRadiance[0]"), count,
                     glm::value_ptr(colors[0]));
    }
};

EnvironmentPass::EnvironmentPass() = default;
EnvironmentPass::~EnvironmentPass() = default;

void EnvironmentPass::initialize(const std::filesystem::path& dir, unsigned int surfaceProgram)
{
    // Link all programs during preparation. A broken optional effect should
    // fail F5 with a shader filename before the host replaces the live scene.
    auto next = std::make_unique<Impl>();
    next->surface = surfaceProgram;
    next->sky = graphics::loadProgram(dir / "screen.vert", dir / "sky.frag");
    next->post = graphics::loadProgram(dir / "screen.vert", dir / "resolve.frag");
    glGenVertexArrays(1, &next->screen);
    if (!next->screen) throw std::runtime_error("Cannot allocate screen vertex array");
    impl = std::move(next);
}

void EnvironmentPass::begin(int width, int height, const Camera& camera,
                            const Matrix4& viewProjection, const Vector3& clearColor,
                            const Environment& env)
{
    auto& state = *impl;
    glActiveTexture(GL_TEXTURE0);
    const bool process = env.fxaa || env.toneMapping || env.exposure != 1.0f ||
                         env.gamma != 1.0f || env.vignette != 0.0f;
    state.pending = process && state.target.bind(width, height);
    if (!state.pending) glBindFramebuffer(GL_FRAMEBUFFER, 0);

    glViewport(0, 0, width, height);
    glDepthMask(GL_TRUE);
    glDisable(GL_CULL_FACE);
    glDisable(GL_SCISSOR_TEST);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glClearColor(clearColor.x, clearColor.y, clearColor.z, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

    // Capture post settings on the GPU rather than retaining a reference to
    // scene data between begin and resolve.
    if (state.pending)
    {
        const auto program = state.post;
        glUseProgram(program);
        glUniform1i(glGetUniformLocation(program, "uScene"), 0);
        glUniform1i(glGetUniformLocation(program, "uFxaa"), env.fxaa);
        glUniform1i(glGetUniformLocation(program, "uToneMapping"), env.toneMapping);
        glUniform1f(glGetUniformLocation(program, "uExposure"), env.exposure);
        glUniform1f(glGetUniformLocation(program, "uInverseGamma"), 1.0f / std::max(env.gamma, 1e-4f));
        glUniform1f(glGetUniformLocation(program, "uVignette"), env.vignette);
    }

    const auto sun = glm::length2(env.sunDirection) > 0.0f
        ? glm::normalize(env.sunDirection) : Vector3(0, 1, 0);
    if (env.sky)
    {
        // Cancel the camera translation before unprojection. The sky stays
        // infinitely distant even when its viewer moves around the world.
        const auto inverse = glm::inverse(viewProjection * glm::translate(Matrix4(1), camera.eye));
        const auto program = state.sky;
        glUseProgram(program);
        glUniformMatrix4fv(glGetUniformLocation(program, "uInverseViewProjection"), 1, GL_FALSE,
                           glm::value_ptr(inverse));
        glUniform1i(glGetUniformLocation(program, "uOrthographic"), camera.orthoHeight > 0.0f);
        glUniform3fv(glGetUniformLocation(program, "uHorizon"), 1, glm::value_ptr(env.horizon));
        glUniform3fv(glGetUniformLocation(program, "uZenith"), 1, glm::value_ptr(env.zenith));
        glUniform3fv(glGetUniformLocation(program, "uSunDirection"), 1, glm::value_ptr(sun));
        const Vector3 radiance = env.sunColor * env.sunIntensity;
        glUniform3fv(glGetUniformLocation(program, "uSunRadiance"), 1, glm::value_ptr(radiance));
        state.drawScreen();
    }
    state.uploadLights(env, camera.eye, sun);
}

void EnvironmentPass::resolve()
{
    auto& state = *impl;
    if (!state.pending) return;
    // Detach the draw destination before sampling it. Unit 1 is reserved for
    // the skin palette and must remain untouched throughout the screen pass.
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
    glActiveTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D, state.target.color);
    glUseProgram(state.post);
    state.drawScreen();
    glBindTexture(GL_TEXTURE_2D, 0);
    state.pending = false;
}
}
