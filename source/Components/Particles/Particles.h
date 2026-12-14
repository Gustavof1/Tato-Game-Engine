#pragma once

#include "../../Math.h"
#include <cstddef>
#include <vector>

namespace tato
{
class Renderer;

// A scene owns one pool. Emitted particles copy their initial data and can
// outlive the emitter without retaining actor or script pointers.
class Particles
{
public:
    static constexpr std::size_t Capacity = 4096;

    void emit(const Vector3& pos, const Vector3& velocity, const Vector4& color,
              float size, float seconds, bool screenSpace = false);
    void update(float dt);
    void draw(Renderer& renderer, bool screenSpace) const;
    void clear() { live.clear(); }

private:
    struct Particle
    {
        Vector3 position;
        Vector3 velocity;
        Vector4 color;
        float size;
        float lifetime;
        float remaining;
        bool screenSpace;
    };

    std::vector<Particle> live;
};
}
