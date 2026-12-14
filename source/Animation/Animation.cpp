// Adapted from the original engine's AnimatedCharacter animation pipeline.
// Assimp 6.0.5 reads the converted left-handed scene. Ozz-animation 0.15.0
// builds, compresses, samples and blends it. See THIRD_PARTY.md for credits.
#include "Animation.h"
#include <assimp/scene.h>
#include <ozz/animation/offline/animation_builder.h>
#include <ozz/animation/offline/raw_animation.h>
#include <ozz/animation/offline/raw_skeleton.h>
#include <ozz/animation/offline/skeleton_builder.h>
#include <ozz/animation/runtime/animation.h>
#include <ozz/animation/runtime/blending_job.h>
#include <ozz/animation/runtime/local_to_model_job.h>
#include <ozz/animation/runtime/sampling_job.h>
#include <ozz/animation/runtime/skeleton.h>
#include <ozz/base/containers/vector.h>
#include <ozz/base/maths/soa_transform.h>
#include <ozz/base/span.h>
#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>
#include <unordered_map>
#include <utility>

namespace tato
{
namespace
{
namespace anim = ozz::animation;
namespace offline = ozz::animation::offline;
namespace math = ozz::math;

Vector4 components(const aiVector3D& v) { return {v.x, v.y, v.z, 0}; }
Vector4 components(const aiQuaternion& q) { return {q.x, q.y, q.z, q.w}; }

math::Float3 vectorValue(const Vector4& v)
{
    // Ozz compresses position and scale components to half precision.
    if (!glm::all(glm::lessThanEqual(glm::abs(Vector3(v)), Vector3(65504.0f))))
        throw std::runtime_error("Translation or scale exceeds the animation range");
    return {v.x, v.y, v.z};
}

math::Quaternion rotationValue(const Vector4& v)
{
    const float norm = glm::length(v);
    if (!std::isfinite(norm) || norm < 1e-8f)
        throw std::runtime_error("Invalid rotation in animation data");
    const Vector4 q = v / norm;
    return {q.x, q.y, q.z, q.w};
}

void importNode(const aiNode& node, offline::RawSkeleton::Joint& joint,
                std::vector<math::Transform>& rest)
{
    // Preserve the entire hierarchy. Dropping an unweighted parent changes
    // the transform of every weighted descendant and rigid attachment.
    if (rest.size() >= anim::Skeleton::kMaxJoints)
        throw std::runtime_error("Animated model exceeds Ozz's 1024-node limit");
    aiVector3D position, scale;
    aiQuaternion rotation;
    node.mTransformation.Decompose(scale, rotation, position);
    joint.name = node.mName.C_Str();
    joint.transform.translation = vectorValue(components(position));
    joint.transform.rotation = rotationValue(components(rotation));
    joint.transform.scale = vectorValue(components(scale));
    rest.push_back(joint.transform);

    joint.children.resize(node.mNumChildren);
    for (unsigned i = 0; i < node.mNumChildren; ++i)
        importNode(*node.mChildren[i], joint.children[i], rest);
}

// Assimp's glTF reader returns cubic keys in triplets (incoming tangent,
// value, outgoing tangent). Bake the Hermite curve at import so the Ozz
// runtime can sample a conventional track without extra per-frame work.
template<class Key, class Track, class Convert>
void importCurve(const Key* keys, unsigned count, double ticksPerSecond,
                 float duration, Track& track, Convert convert)
{
    if (!count) return;
    const bool cubic = keys[0].mInterpolation == aiAnimInterpolation_Cubic_Spline;
    const unsigned stride = cubic ? 3 : 1;
    if (count % stride != 0)
        throw std::runtime_error("Invalid cubic key triplet");
    for (unsigned i = cubic ? 1 : 0; i < count; i += stride)
    {
        const float time = static_cast<float>(keys[i].mTime / ticksPerSecond);
        const auto value = components(keys[i].mValue);
        if (!std::isfinite(time) || time < 0 || time > duration ||
            (!track.empty() && time <= track.back().time))
            throw std::runtime_error("Unordered or out-of-range animation key");
        if (i >= stride)
        {
            const float start = track.back().time;
            const float interval = time - start;
            const auto& previous = keys[i - stride];
            const auto from = components(previous.mValue);
            if (cubic)
            {
                // Tangents are derivatives in seconds. Scale by the length
                // of the segment before evaluating its basis functions.
                const Vector4 out = components(keys[i - 2].mValue) * interval;
                const Vector4 in = components(keys[i - 1].mValue) * interval;
                const float subdivisions = std::ceil(interval * 60.0f);
                if (subdivisions > 65534)
                    throw std::runtime_error("Cubic interval exceeds Ozz's time point capacity");
                const int steps = static_cast<int>(subdivisions);
                for (int step = 1; step < steps; ++step)
                {
                    const float u = static_cast<float>(step) / steps;
                    const float t = start + interval * u;
                    if (t <= track.back().time || t >= time) continue;
                    const float s = 1.0f - u;
                    const Vector4 sample = s * s * ((1 + 2 * u) * from + u * out)
                                         + u * u * ((1 + 2 * s) * value - s * in);
                    track.push_back({t, convert(sample)});
                }
            }
            else if (previous.mInterpolation == aiAnimInterpolation_Step)
            {
                // Hold the previous key until just before the jump. Separate
                // the two times enough to survive Ozz's normalized float clock.
                const float hold = time - 4 * std::numeric_limits<float>::epsilon() * duration;
                if (hold > start) track.push_back({hold, convert(from)});
            }
        }
        track.push_back({time, convert(value)});
    }
}

anim::Animation importClip(const aiAnimation& source, const std::string& name,
                           const Rig& rig, const std::vector<math::Transform>& rest)
{
    // Assimp reports glTF clocks in milliseconds. Keep all Ozz key times
    // in seconds, converting to a 0..1 ratio only during sampling.
    const double rate = source.mTicksPerSecond > 0 ? source.mTicksPerSecond : 24.0;
    offline::RawAnimation raw;
    raw.name = name.c_str();
    // A one-key pose at zero still needs a positive runtime duration.
    raw.duration = source.mDuration == 0 ? 1.0f / 60.0f : static_cast<float>(source.mDuration / rate);
    if (!std::isfinite(raw.duration) || raw.duration <= 0 || !std::isfinite(1.0f / raw.duration))
        throw std::runtime_error("Invalid clip duration");
    raw.tracks.resize(rest.size());
    std::vector<bool> assigned(rest.size());
    for (unsigned i = 0; i < source.mNumChannels; ++i)
    {
        const auto& channel = *source.mChannels[i];
        const std::string target = channel.mNodeName.C_Str();
        const int j = rig.joint(target);
        if (j < 0 || assigned[j])
            throw std::runtime_error("Missing or ambiguous animation target '" + target + "'");
        assigned[j] = true;
        auto& track = raw.tracks[j];
        importCurve(channel.mPositionKeys, channel.mNumPositionKeys, rate, raw.duration,
                    track.translations, vectorValue);
        importCurve(channel.mRotationKeys, channel.mNumRotationKeys, rate, raw.duration,
                    track.rotations, rotationValue);
        importCurve(channel.mScalingKeys, channel.mNumScalingKeys, rate, raw.duration,
                    track.scales, vectorValue);
    }
    // An empty Ozz track means identity. For glTF a missing channel keeps
    // the corresponding local rest transform, including the armature root.
    for (size_t i = 0; i < rest.size(); ++i)
    {
        auto& track = raw.tracks[i];
        if (track.translations.empty()) track.translations.push_back({0, rest[i].translation});
        if (track.rotations.empty()) track.rotations.push_back({0, rest[i].rotation});
        if (track.scales.empty()) track.scales.push_back({0, rest[i].scale});
    }
    auto result = offline::AnimationBuilder{}(raw);
    if (!result) throw std::runtime_error("Ozz rejected the animation tracks");
    return std::move(*result);
}
}

struct Rig::Data
{
    anim::Skeleton skeleton;
    std::vector<std::string> names;
    std::unordered_map<std::string, int> indices;
    std::vector<std::string> clips;
    std::vector<anim::Animation> animations;
};

Rig::Rig() : data(std::make_unique<Data>()) {}
Rig::~Rig() = default;

std::shared_ptr<const Rig> Rig::import(const aiScene& scene)
{
    if (!scene.mRootNode) throw std::runtime_error("Animated model has no root");
    std::shared_ptr<Rig> rig(new Rig());
    auto& data = *rig->data;
    offline::RawSkeleton raw;
    raw.roots.resize(1);
    std::vector<math::Transform> rest;
    importNode(*scene.mRootNode, raw.roots.front(), rest);
    auto skeleton = offline::SkeletonBuilder{}(raw);
    if (!skeleton) throw std::runtime_error("Ozz rejected the skeleton");
    data.skeleton = std::move(*skeleton);

    // Nodes may legitimately share a name. Keep them all for indexed
    // rendering, but never silently bind a named track to the wrong node.
    for (const char* name : data.skeleton.joint_names())
    {
        auto entry = data.indices.emplace(name, static_cast<int>(data.names.size()));
        if (!entry.second || !*name) entry.first->second = -1;
        data.names.emplace_back(name);
    }
    data.animations.reserve(scene.mNumAnimations);
    for (unsigned i = 0; i < scene.mNumAnimations; ++i)
    {
        const auto& source = *scene.mAnimations[i];
        if (!source.mNumChannels) continue; // Morph-only tracks do not drive joint poses.
        std::string base = source.mName.C_Str();
        if (base.empty()) base = "Clip" + std::to_string(i + 1);
        std::string name = base;
        for (unsigned n = 2; std::find(data.clips.begin(), data.clips.end(), name) != data.clips.end(); ++n)
            name = base + "#" + std::to_string(n);
        try
        {
            data.animations.push_back(importClip(source, name, *rig, rest));
        }
        catch (const std::runtime_error& error)
        {
            throw std::runtime_error("Clip '" + name + "': " + error.what());
        }
        data.clips.push_back(name);
    }
    return rig;
}

int Rig::joint(const std::string& name) const
{
    const auto it = data->indices.find(name);
    return it == data->indices.end() ? -1 : it->second;
}

const std::vector<std::string>& Rig::joints() const { return data->names; }

struct Animator::State
{
    std::shared_ptr<const Rig> rig;
    anim::SamplingJob::Context context;
    ozz::vector<math::SoaTransform> locals, snapshot, blended;
    ozz::vector<math::Float4x4> models;
    std::vector<Matrix4> pose;
    int current = -1;
    bool loop = true, paused = false;
    float seconds = 0, speed = 1, fade = 0, elapsed = 0;

    explicit State(std::shared_ptr<const Rig> asset)
        : rig(std::move(asset)), context(rig->data->skeleton.num_joints()),
          locals(rig->data->skeleton.num_soa_joints()),
          models(rig->data->skeleton.num_joints()), pose(models.size())
    {
        evaluate();
    }

    // Ozz contexts cache pointers and cannot be copied. Recreate the cache
    // and resample from the same clock, including an in-progress transition.
    State(const State& other) : rig(other.rig), context(rig->data->skeleton.num_joints()),
        locals(other.locals.size()), snapshot(other.snapshot), blended(other.blended.size()),
        models(other.models.size()), pose(other.pose.size()), current(other.current),
        loop(other.loop), paused(other.paused), seconds(other.seconds), speed(other.speed),
        fade(other.fade), elapsed(other.elapsed)
    {
        evaluate();
    }

    void evaluate()
    {
        const auto& skeleton = rig->data->skeleton;
        if (current < 0)
        {
            const auto rest = skeleton.joint_rest_poses();
            std::copy(rest.begin(), rest.end(), locals.begin());
        }
        else
        {
            anim::SamplingJob job;
            job.animation = &rig->data->animations[current];
            job.context = &context;
            job.ratio = seconds / job.animation->duration();
            job.output = ozz::make_span(locals);
            if (!job.Run()) throw std::runtime_error("Ozz could not sample the animation");
        }

        if (elapsed < fade)
        {
            anim::BlendingJob::Layer layers[2];
            layers[0].transform = ozz::make_span(snapshot);
            layers[0].weight = 1.0f - elapsed / fade;
            layers[1].transform = ozz::make_span(locals);
            layers[1].weight = elapsed / fade;
            anim::BlendingJob blend;
            blend.layers = ozz::make_span(layers);
            blend.rest_pose = skeleton.joint_rest_poses();
            blend.output = ozz::make_span(blended);
            if (!blend.Run()) throw std::runtime_error("Ozz could not blend the poses");
            locals.swap(blended);
        }

        anim::LocalToModelJob job;
        job.skeleton = &skeleton;
        job.input = ozz::make_span(locals);
        job.output = ozz::make_span(models);
        if (!job.Run()) throw std::runtime_error("Ozz could not compute model transforms");
        // Both matrix types store columns. Explicit unaligned stores avoid
        // aliasing SIMD data as GLM objects or assuming an aligned GLM build.
        for (size_t j = 0; j < pose.size(); ++j)
            for (int column = 0; column < 4; ++column)
                math::StorePtrU(models[j].cols[column], glm::value_ptr(pose[j][column]));
    }
};

Animator::Animator() = default;
Animator::~Animator() = default;
Animator::Animator(Animator&&) noexcept = default;
Animator& Animator::operator=(Animator&&) noexcept = default;
Animator::Animator(const Animator& other)
    : state(other.state ? std::make_unique<State>(*other.state) : nullptr) {}

Animator& Animator::operator=(const Animator& other)
{
    if (this != &other) *this = Animator(other);
    return *this;
}

void Animator::bind(std::shared_ptr<const Rig> rig)
{
    state = rig ? std::make_unique<State>(std::move(rig)) : nullptr;
}

const Rig* Animator::rig() const { return state ? state->rig.get() : nullptr; }
int Animator::joint(const std::string& name) const { return state ? state->rig->joint(name) : -1; }

const std::vector<std::string>& Animator::clips() const
{
    static const std::vector<std::string> empty;
    return state ? state->rig->data->clips : empty;
}

bool Animator::play(const std::string& name, bool loop, float speed, float fadeSeconds)
{
    if (clips().empty() || !std::isfinite(speed) || speed < 0 ||
        !std::isfinite(fadeSeconds) || fadeSeconds < 0) return false;
    const auto it = name.empty() ? clips().begin() : std::find(clips().begin(), clips().end(), name);
    if (it == clips().end()) return false;

    if (fadeSeconds > 0)
    {
        // Start at the exact displayed pose, even when the previous fade
        // was interrupted. The outgoing pose stays fixed during the fade.
        state->snapshot = state->locals;
        state->blended.resize(state->locals.size());
    }
    state->current = static_cast<int>(it - clips().begin());
    state->loop = loop;
    state->speed = speed;
    state->fade = fadeSeconds;
    state->seconds = state->elapsed = 0;
    state->paused = false;
    state->evaluate();
    return true;
}

void Animator::update(float dt)
{
    if (!state || state->current < 0 || state->paused || !std::isfinite(dt) || dt <= 0) return;
    if ((finished() || state->speed == 0) && state->elapsed >= state->fade) return;
    // Use double for the product so even large finite time scales wrap
    // without overflowing the sampling ratio or dropping entire loops.
    const double next = state->seconds + static_cast<double>(dt) * state->speed;
    if (state->speed > 0)
        state->seconds = state->loop ? static_cast<float>(std::fmod(next, duration()))
                                     : static_cast<float>(std::min(next, static_cast<double>(duration())));
    state->elapsed = std::min(state->fade, state->elapsed + dt);
    state->evaluate();
}

void Animator::seek(float seconds)
{
    if (!state || state->current < 0 || !std::isfinite(seconds)) return;
    state->seconds = std::clamp(seconds, 0.0f, duration());
    state->fade = 0;
    state->evaluate();
}

void Animator::pause(bool value) { if (state) state->paused = value; }
bool Animator::paused() const { return state && state->paused; }
bool Animator::finished() const
{
    return state && state->current >= 0 && !state->loop && state->seconds >= duration();
}
float Animator::time() const { return state ? state->seconds : 0.0f; }
float Animator::duration() const
{
    return state && state->current >= 0 ? state->rig->data->animations[state->current].duration() : 0.0f;
}
std::string Animator::clip() const
{
    return state && state->current >= 0 ? clips()[state->current] : std::string{};
}

const std::vector<Matrix4>& Animator::pose() const
{
    static const std::vector<Matrix4> empty;
    return state ? state->pose : empty;
}
}
