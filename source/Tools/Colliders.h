#pragma once

#include "../Math.h"

namespace tato
{
class Scene;

// Draw between world rendering and the HUD. Invisible sensors are included.
void drawColliders(const Scene& scene, const Matrix4& worldToClip);
}
