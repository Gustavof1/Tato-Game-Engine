#include "ShadowMap.h"
#include <SDL.h>

namespace tato::graphics
{
ShadowMap::~ShadowMap()
{
    if (framebuffer) glDeleteFramebuffers(1, &framebuffer);
    if (depth) glDeleteTextures(1, &depth);
}

bool ShadowMap::allocate()
{
    attempted = true;
    glGenFramebuffers(1, &framebuffer);
    glGenTextures(1, &depth);
    if (!framebuffer || !depth) return false;
    glBindTexture(GL_TEXTURE_2D, depth);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT24, size, size, 0,
                 GL_DEPTH_COMPONENT, GL_UNSIGNED_INT, nullptr);
    // Linear filtering of comparison results softens one-texel edges.
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
#ifdef __EMSCRIPTEN__
    // WebGL has no border color. The shader rejects out-of-bounds samples.
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
#else
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_BORDER);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_BORDER);
    constexpr GLfloat outside[] = {1, 1, 1, 1};
    glTexParameterfv(GL_TEXTURE_2D, GL_TEXTURE_BORDER_COLOR, outside);
#endif
    glBindTexture(GL_TEXTURE_2D, 0);
    glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, depth, 0);
    constexpr GLenum noColor = GL_NONE;
    glDrawBuffers(1, &noColor);
    glReadBuffer(GL_NONE);
    const bool complete = glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE;
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
    return complete;
}

bool ShadowMap::begin(Vector3 center, Vector3 sun, float distance)
{
    if (distance <= 0 || glm::length2(sun) <= 0) return false;
    // Never sample the depth attachment while it's being written.
    glActiveTexture(GL_TEXTURE2);
    glBindTexture(GL_TEXTURE_2D, 0);
    glActiveTexture(GL_TEXTURE0);
    if (!attempted && !(available = allocate()))
        SDL_Log("Sun shadow target unavailable. Continuing without shadows.");
    if (!available) return false;

    // Build the view relative to the target to preserve precision far from
    // the origin. A vertical sun needs a different reference axis.
    sun = glm::normalize(sun);
    const Vector3 up = std::abs(sun.y) > 0.99f ? Vector3(0, 0, 1) : Vector3(0, 1, 0);
    const float d = glm::max(distance, 0.001f);
    const auto view = glm::lookAtLH(sun * (2.0f * d), Vector3(0), up);
    matrix = glm::orthoLH_NO(-d, d, -d, d, 0.0f, 4.0f * d) * glm::translate(view, -center);

    glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
    glViewport(0, 0, size, size);
    glDisable(GL_BLEND);
    glDisable(GL_CULL_FACE);
    glDisable(GL_SCISSOR_TEST);
    glEnable(GL_DEPTH_TEST);
    glDepthMask(GL_TRUE);
    // Offset the caster in light space to avoid self-shadowing on slopes.
    glEnable(GL_POLYGON_OFFSET_FILL);
    glPolygonOffset(1.5f, 2.0f);
    glClear(GL_DEPTH_BUFFER_BIT);
    return true;
}
}
