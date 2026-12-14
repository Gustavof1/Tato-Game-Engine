#include "Actor.h"

namespace tato
{
Matrix4 Actor::worldTransform() const
{
    // GLM uses column vectors. Scale in local space first, then rotate the
    // scaled geometry before translating its origin into the scene.
    return glm::translate(Matrix4(1.0f), position)
         * glm::mat4_cast(rotation)
         * glm::scale(Matrix4(1.0f), scale);
}

void Actor::update(float dt)
{
    // Appending a component inside update can reallocate the vector. Index
    // into it afresh and start new components on this actor's next tick.
    const auto count = components.size();
    for (std::size_t i = 0; i < count; ++i)
        if (components[i]->enabled)
            components[i]->update(dt);
}
}
