#include "Colliders.h"
#include "../Scene/Scene.h"
#include <imgui.h>

namespace tato
{
namespace
{
// Draw actual body dimensions, independent of the mesh's scale and pivot.
// Use ImGui display units here so the outline tracks high-DPI windows too.
struct Outline
{
    ImDrawList* canvas;
    ImVec2 size;
    Matrix4 localToClip;
    ImU32 color;

    ImVec2 pixel(Vector4 point) const
    {
        return {(1 + point.x / point.w) * 0.5f * size.x, (1 - point.y / point.w) * 0.5f * size.y};
    }

    void line(Vector3 from, Vector3 to) const
    {
        auto a = localToClip * Vector4(from, 1);
        auto b = localToClip * Vector4(to, 1);
        // Clip segments before the perspective divide. An edge can cross
        // the camera plane or the screen even if neither endpoint is visible.
        for (int axis = 0; axis < 3; ++axis)
            for (float sign : {-1.0f, 1.0f})
            {
                const float d0 = a.w + sign * a[axis], d1 = b.w + sign * b[axis];
                if (d0 < 0 && d1 < 0) return;
                if (d0 < 0) a = glm::mix(a, b, d0 / (d0 - d1));
                else if (d1 < 0) b = glm::mix(b, a, d1 / (d1 - d0));
            }
        if (a.w > 0 && b.w > 0) canvas->AddLine(pixel(a), pixel(b), color, 1.5f);
    }

    void box(Vector3 half) const
    {
        // Each axis has four parallel edges, one on every pair of faces.
        for (int axis = 0; axis < 3; ++axis)
            for (float u : {-1.0f, 1.0f})
                for (float v : {-1.0f, 1.0f})
                {
                    auto a = half;
                    a[(axis + 1) % 3] *= u;
                    a[(axis + 2) % 3] *= v;
                    auto b = a;
                    b[axis] = -a[axis];
                    line(a, b);
                }
    }

    void arc(Vector3 center, Vector3 right, Vector3 up, int count) const
    {
        auto previous = center + right;
        for (int i = 1; i <= count; ++i)
        {
            const float angle = Math::TwoPi * i / 24.0f;
            auto next = center + right * std::cos(angle) + up * std::sin(angle);
            line(previous, next);
            previous = next;
        }
    }

    void round(float radius, float halfHeight) const
    {
        const Vector3 x(radius, 0, 0), y(0, radius, 0), z(0, 0, radius);
        const Vector3 offset(0, halfHeight, 0);
        arc(offset, x, z, 24);
        if (halfHeight > 0) arc(-offset, x, z, 24);
        for (Vector3 axis : {x, z})
        {
            arc(offset, axis, y, 12);
            arc(-offset, axis, -y, 12);
            if (halfHeight > 0)
            {
                line(axis - offset, axis + offset);
                line(-axis - offset, -axis + offset);
            }
        }
    }
};
}

void drawColliders(const Scene& scene, const Matrix4& worldToClip)
{
    Outline shape{ImGui::GetBackgroundDrawList(), ImGui::GetIO().DisplaySize, Matrix4(1), 0};
    for (const auto& entity : scene.entities())
    {
        if (entity->body == Body::None) continue;
        const auto& body = entity->collider;
        const auto& actor = entity->actor;
        shape.localToClip = glm::translate(worldToClip, actor.position) * glm::mat4_cast(actor.rotation);
        shape.color = body.sensor ? IM_COL32(255, 94, 198, 255)
                    : entity->body == Body::Dynamic ? IM_COL32(154, 255, 103, 255)
                                                    : IM_COL32(78, 195, 255, 255);
        if (body.shape == ColliderShape::Box) shape.box(body.halfExtents);
        else shape.round(body.radius, body.shape == ColliderShape::Capsule ? body.halfHeight : 0.0f);
    }
}
}
