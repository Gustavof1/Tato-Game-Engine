#pragma once

#include "../Math.h"
#include <filesystem>
#include <memory>
#include <string>

namespace tato
{
// Call from the main thread. Losing access to an audio device at startup
// should never prevent a project from opening or reloading.
class AudioSystem
{
public:
    AudioSystem();
    ~AudioSystem();
    AudioSystem(const AudioSystem&) = delete;
    AudioSystem& operator=(const AudioSystem&) = delete;

    bool initialize(std::string& error);
    // Omit position for stereo/UI playback. A supplied position is copied,
    // so callers never have to keep an actor or a script object alive.
    // Returns a positive handle on success, zero on failure.
    int play(const std::filesystem::path& file, float volume, bool loop,
             const Vector3* position = nullptr);
    void stop(int handle);
    void stopAll();
    void setPosition(int handle, const Vector3& position);
    void setListener(const Vector3& eye, const Vector3& forward, const Vector3& up);
    void setVolume(float volume);
    void update();

private:
    // Keep the audio backend and its platform headers out of client code.
    struct Impl;
    std::unique_ptr<Impl> impl;
};
}
