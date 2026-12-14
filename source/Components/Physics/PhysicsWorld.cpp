// Jolt Physics by Jorrit Rouwe and contributors (MIT).
// https://github.com/jrouwe/JoltPhysics
// The umbrella header configures the platform before other Jolt headers.
#include <Jolt/Jolt.h>
#include <Jolt/RegisterTypes.h>
#include <Jolt/Core/Factory.h>
#include <Jolt/Core/JobSystemThreadPool.h>
#include <Jolt/Core/TempAllocator.h>
#include <Jolt/Physics/Body/BodyCreationSettings.h>
#include <Jolt/Physics/Body/BodyFilter.h>
#include <Jolt/Physics/Collision/BroadPhase/BroadPhaseLayerInterfaceTable.h>
#include <Jolt/Physics/Collision/BroadPhase/ObjectVsBroadPhaseLayerFilterTable.h>
#include <Jolt/Physics/Collision/CastResult.h>
#include <Jolt/Physics/Collision/ObjectLayerPairFilterTable.h>
#include <Jolt/Physics/Collision/RayCast.h>
#include <Jolt/Physics/Collision/Shape/BoxShape.h>
#include <Jolt/Physics/PhysicsSystem.h>

#include "PhysicsWorld.h"
#include "../../Actors/Actor.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <exception>
#include <thread>
#include <unordered_map>

namespace tato
{
namespace
{
constexpr unsigned MaxBodies = 8192;
constexpr JPH::ObjectLayer StaticLayer = 0;
constexpr JPH::ObjectLayer DynamicLayer = 1;

// Jolt's type registry is process-wide. Construct this first so allocator
// hooks exist before any Jolt object and unregister only after the world dies.
struct Registration
{
    Registration()
    {
        JPH::RegisterDefaultAllocator();
        JPH::Factory::sInstance = new JPH::Factory();
        JPH::RegisterTypes();
    }

    ~Registration()
    {
        JPH::UnregisterTypes();
        delete JPH::Factory::sInstance;
        JPH::Factory::sInstance = nullptr;
    }
};

int workerCount()
{
    // The calling thread also runs jobs. Leave room for rendering and audio
    // on large machines, and allow zero workers on a single-core machine.
    const unsigned cpus = std::thread::hardware_concurrency();
    return cpus > 1 ? static_cast<int>(std::min(cpus - 1, 4u)) : 0;
}

bool validVector(const Vector3& v)
{
    // Catch finite coordinates whose squared length overflows, too.
    return std::isfinite(glm::dot(v, v));
}

bool validPose(const Actor& actor)
{
    const float norm2 = glm::dot(actor.rotation, actor.rotation);
    return validVector(actor.position) && std::isfinite(norm2) && norm2 > 1e-12f;
}

JPH::RVec3 toPosition(const Vector3& p) { return JPH::RVec3(p.x, p.y, p.z); }
JPH::Vec3 toVector(const Vector3& v) { return JPH::Vec3(v.x, v.y, v.z); }
JPH::Quat toRotation(const Quaternion& q) { return JPH::Quat(q.x, q.y, q.z, q.w); }
}

struct PhysicsWorld::Impl
{
    Registration registration;
    JPH::TempAllocatorImplWithMallocFallback scratch{10 * 1024 * 1024};
    JPH::JobSystemThreadPool jobs{JPH::cMaxPhysicsJobs, JPH::cMaxPhysicsBarriers, workerCount()};
    JPH::BroadPhaseLayerInterfaceTable layers{2, 2};
    JPH::ObjectLayerPairFilterTable pairs{2};
    std::optional<JPH::ObjectVsBroadPhaseLayerFilterTable> filter;
    JPH::PhysicsSystem system;

    // Actor lookup uses the full ID, including Jolt's sequence number. For
    // ray hits the live body index directly identifies the actor to return.
    struct Binding
    {
        JPH::BodyID id;
        bool dynamic;
    };
    std::unordered_map<const Actor*, Binding> bodies;
    std::array<Actor*, MaxBodies> owners{};
    bool warnedAboutContacts = false;

    Impl()
    {
        // Separate the static and moving trees. Only pairs involving a
        // moving body need contact generation, even in a large static scene.
        layers.MapObjectToBroadPhaseLayer(StaticLayer, JPH::BroadPhaseLayer(0));
        layers.MapObjectToBroadPhaseLayer(DynamicLayer, JPH::BroadPhaseLayer(1));
        pairs.EnableCollision(StaticLayer, DynamicLayer);
        pairs.EnableCollision(DynamicLayer, DynamicLayer);
        filter.emplace(layers, 2, pairs, 2);
        system.Init(MaxBodies, 0, 32768, 16384, layers, *filter, pairs);
        system.SetGravity(JPH::Vec3(0.0f, -9.81f, 0.0f));
    }

    JPH::BodyID find(const Actor* actor) const
    {
        const auto it = bodies.find(actor);
        return it == bodies.end() ? JPH::BodyID{} : it->second.id;
    }

    void destroy(JPH::BodyID id)
    {
        // Jolt can recycle this index on the next add, including a reload.
        owners[id.GetIndex()] = nullptr;
        system.GetBodyInterface().RemoveBody(id);
        system.GetBodyInterface().DestroyBody(id);
    }
};

PhysicsWorld::PhysicsWorld() = default;
PhysicsWorld::~PhysicsWorld() { clear(); }

bool PhysicsWorld::initialize(std::string& error)
{
    if (impl) return true;
    if (JPH::Factory::sInstance)
    {
        error = "Another physics world already owns the Jolt registry";
        return false;
    }
    try
    {
        impl = std::make_unique<Impl>();
        return true;
    }
    catch (const std::exception& e)
    {
        error = std::string("Failed to initialize Jolt: ") + e.what();
        return false;
    }
}

bool PhysicsWorld::addBox(Actor& actor, bool dynamic, const Vector3& halfExtents, std::string& error)
{
    if (!impl)
    {
        error = "Initialize PhysicsWorld before adding bodies";
        return false;
    }
    if (!impl->find(&actor).IsInvalid())
    {
        error = "Duplicate body for " + actor.name;
        return false;
    }
    if (!validPose(actor) || !validVector(halfExtents)
        || glm::any(glm::lessThan(halfExtents, Vector3(0.001f)))
        || glm::any(glm::greaterThan(halfExtents, Vector3(10000.0f))))
    {
        error = "Invalid pose or box half extents (expected 0.001 to 10000 m) for " + actor.name;
        return false;
    }

    // Shrink the rounding radius for thin shapes so the authored dimensions
    // remain exact and the inner box still has a positive volume.
    const auto size = toVector(halfExtents);
    const float radius = std::min(JPH::cDefaultConvexRadius, 0.5f * size.ReduceMin());
    actor.rotation = glm::normalize(actor.rotation);
    JPH::BodyCreationSettings settings(new JPH::BoxShape(size, radius), toPosition(actor.position),
        toRotation(actor.rotation), dynamic ? JPH::EMotionType::Dynamic : JPH::EMotionType::Static,
        dynamic ? DynamicLayer : StaticLayer);
    const auto id = impl->system.GetBodyInterface().CreateAndAddBody(settings,
        dynamic ? JPH::EActivation::Activate : JPH::EActivation::DontActivate);
    if (id.IsInvalid())
    {
        error = "Jolt body capacity exhausted while adding " + actor.name;
        return false;
    }
    impl->bodies.emplace(&actor, Impl::Binding{id, dynamic});
    impl->owners[id.GetIndex()] = &actor;
    return true;
}

void PhysicsWorld::remove(Actor& actor)
{
    if (!impl) return;
    const auto it = impl->bodies.find(&actor);
    if (it == impl->bodies.end()) return;
    impl->destroy(it->second.id);
    impl->bodies.erase(it);
}

void PhysicsWorld::clear()
{
    if (!impl) return;
    for (const auto& entry : impl->bodies)
        impl->destroy(entry.second.id);
    impl->bodies.clear();
    impl->warnedAboutContacts = false;
}

void PhysicsWorld::step(float dt)
{
    if (!impl || impl->bodies.empty() || !std::isfinite(dt) || dt <= 0.0f) return;
    const auto status = impl->system.Update(dt, 1, &impl->scratch, &impl->jobs);
    if (status != JPH::EPhysicsUpdateError::None && !impl->warnedAboutContacts)
    {
        std::fprintf(stderr, "Jolt dropped contacts (error bits %u). Check PhysicsWorld capacity.\n",
                     static_cast<unsigned>(status));
        impl->warnedAboutContacts = true;
    }

    // Copy the final resting pose too, even for bodies that fell asleep
    // this tick. GLM's quaternion constructor takes the scalar first.
    const auto& bodies = impl->system.GetBodyInterface();
    for (const auto& entry : impl->bodies)
    {
        // Static actors never move on their own. Avoid locking their bodies.
        if (!entry.second.dynamic) continue;
        const auto id = entry.second.id;
        JPH::RVec3 p;
        JPH::Quat q;
        bodies.GetPositionAndRotation(id, p, q);
        Actor& actor = *impl->owners[id.GetIndex()];
        actor.position = Vector3(p.GetX(), p.GetY(), p.GetZ());
        actor.rotation = Quaternion(q.GetW(), q.GetX(), q.GetY(), q.GetZ());
    }
}

void PhysicsWorld::teleport(Actor& actor)
{
    if (!impl || !validPose(actor)) return;
    const auto id = impl->find(&actor);
    if (id.IsInvalid()) return;
    actor.rotation = glm::normalize(actor.rotation);
    impl->system.GetBodyInterface().SetPositionAndRotation(id, toPosition(actor.position),
        toRotation(actor.rotation), JPH::EActivation::Activate);
}

void PhysicsWorld::setVelocity(Actor& actor, const Vector3& velocity)
{
    if (!impl || !validVector(velocity)) return;
    const auto id = impl->find(&actor);
    if (!id.IsInvalid())
        impl->system.GetBodyInterface().SetLinearVelocity(id, toVector(velocity));
}

Vector3 PhysicsWorld::velocity(const Actor& actor) const
{
    if (!impl) return Vector3(0.0f);
    const auto id = impl->find(&actor);
    if (id.IsInvalid()) return Vector3(0.0f);
    const auto v = impl->system.GetBodyInterface().GetLinearVelocity(id);
    return Vector3(v.GetX(), v.GetY(), v.GetZ());
}

std::optional<RayHit> PhysicsWorld::raycast(const Vector3& origin, const Vector3& displacement,
                                            const Actor* ignore) const
{
    if (!impl || !validVector(origin) || !validVector(displacement)
        || glm::dot(displacement, displacement) == 0.0f) return std::nullopt;

    // A missing actor maps to an invalid ID, which matches no live body.
    const JPH::IgnoreSingleBodyFilter filter(impl->find(ignore));
    const JPH::RRayCast ray(toPosition(origin), toVector(displacement));
    JPH::RayCastResult hit;
    if (!impl->system.GetNarrowPhaseQuery().CastRay(ray, hit, {}, {}, filter))
        return std::nullopt;
    return RayHit{impl->owners[hit.mBodyID.GetIndex()], origin + displacement * hit.mFraction,
                  hit.mFraction};
}
}
