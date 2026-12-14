#include "Particles.h"
#include "../../Renderer/Renderer.h"
#include <algorithm>
#include <cmath>

namespace tato
{
void Particles::emit(const Vector3& pos, const Vector3& velocity, const Vector4& color,
                     float size, float seconds, bool screenSpace)
{
    // Drop excess work instead of interrupting a previous burst. A runaway
    // emitter cannot keep allocating more particles on every simulation tick.
    if (live.size() >= Capacity || !std::isfinite(size) || size <= 0 ||
        !std::isfinite(seconds) || seconds <= 0 || !std::isfinite(glm::dot(pos, pos)) ||
        !std::isfinite(glm::dot(velocity, velocity)) || !std::isfinite(glm::dot(color, color)))
        return;
    live.push_back({pos, velocity, color, size, seconds, seconds, screenSpace});
}

void Particles::update(float dt)
{
    if (!std::isfinite(dt) || dt <= 0) return;
    for (auto& p : live)
    {
        p.remaining -= dt;
        p.position += p.velocity * dt;
    }

    // Stable compaction retains layering for transparent sprites. Reuse the
    // vector's capacity on subsequent bursts, just like a fixed particle pool.
    live.erase(std::remove_if(live.begin(), live.end(), [](const Particle& p) {
        return p.remaining <= 0 || !std::isfinite(glm::dot(p.position, p.position));
    }), live.end());
}

void Particles::draw(Renderer& renderer, bool screenSpace) const
{
    // World particles must finish before the first screen-space draw, which
    // resolves the HDR target. Reuse the existing unit meshes for both passes.
    Visual visual;
    visual.shape = screenSpace ? Shape::Sprite : Shape::Cube;
    for (const auto& p : live)
    {
        if (p.screenSpace != screenSpace) continue;
        visual.color = p.color;
        visual.color.a *= p.remaining / p.lifetime;
        const Vector3 scale(p.size, p.size, screenSpace ? 1.0f : p.size);
        renderer.draw(visual, glm::scale(glm::translate(Matrix4(1), p.position), scale));
    }
}
}
