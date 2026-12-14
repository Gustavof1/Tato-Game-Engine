#pragma once

#include "../Math.h"
#include <memory>
#include <string>
#include <vector>

struct aiScene;

namespace tato
{
// Shared, immutable data. Import copies everything it needs before Assimp
// releases the scene. Ozz types stay private to the implementation.
class Rig final
{
public:
    static std::shared_ptr<const Rig> import(const aiScene& scene);
    ~Rig();

    // Depth-first preorder including the root and non-deforming helper nodes.
    // A missing, empty or ambiguous name has no safe binding and returns -1.
    int joint(const std::string& name) const;
    const std::vector<std::string>& joints() const;

private:
    Rig();
    struct Data;
    std::unique_ptr<Data> data;
    friend class Animator;
};

// Playback belongs to one entity. Cloning an entity copies its current pose
// and time but gives it an independent sampling context and transition.
class Animator
{
public:
    Animator();
    ~Animator();
    Animator(const Animator& other);
    Animator& operator=(const Animator& other);
    Animator(Animator&&) noexcept;
    Animator& operator=(Animator&&) noexcept;

    // A null rig clears playback. A fresh binding starts in the rest pose.
    void bind(std::shared_ptr<const Rig> rig);
    const Rig* rig() const;
    int joint(const std::string& name) const;
    const std::vector<std::string>& clips() const;

    // Empty name selects the first clip. Invalid arguments leave playback
    // unchanged. Durations and clocks are in seconds.
    bool play(const std::string& name, bool loop = true, float speed = 1.0f,
              float fadeSeconds = 0.0f);
    void update(float dt);
    void seek(float seconds);
    void pause(bool value);
    bool paused() const;
    bool finished() const;
    float time() const;
    float duration() const;
    std::string clip() const;

    // Left-handed model-space joint matrices, before the actor transform
    // and the inverse bind matrices specific to each mesh.
    const std::vector<Matrix4>& pose() const;

private:
    struct State;
    std::unique_ptr<State> state;
};
}
