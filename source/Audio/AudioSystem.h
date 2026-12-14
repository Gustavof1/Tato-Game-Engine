#pragma once

#include "../Math.h"
#include <filesystem>
#include <memory>
#include <string>
#include <unordered_map>

namespace tato
{
// Call from the main thread. Losing access to an audio device at startup
// should never prevent a project from opening or reloading.
class AudioSystem
{
public:
    struct Cue
    {
        std::filesystem::path file;
        std::string bus = "sfx";
        bool loop = false;
        float volume = 1.0f;
    };
    using CueBank = std::unordered_map<std::string, Cue>;

    AudioSystem();
    ~AudioSystem();
    AudioSystem(const AudioSystem&) = delete;
    AudioSystem& operator=(const AudioSystem&) = delete;

    bool initialize(std::string& error);
    // Reading the optional assets/sounds.json is independent of the device.
    // Stage this result with the incoming scene, then publish on success.
    static CueBank loadCues(const std::filesystem::path& root);
    void setCues(CueBank bank);
    int playCue(const std::string& name, const Vector3* position = nullptr);
    // Omit position for stereo/UI playback. A supplied position is copied,
    // so callers never have to keep an actor or a script object alive.
    // Returns a positive handle on success, zero on failure.
    int play(const std::filesystem::path& file, float volume, bool loop,
             const Vector3* position = nullptr);
    void stop(int handle);
    void stopAll();
    bool pause(int handle, bool paused);
    // Gain scales the authored volume. Fading to zero leaves the voice alive.
    bool fade(int handle, float gain, float seconds);
    bool setBusVolume(const std::string& bus, float gain);
    void setPosition(int handle, const Vector3& position);
    void setListener(const Vector3& eye, const Vector3& forward, const Vector3& up);
    void setVolume(float volume);
    void update();

private:
    CueBank cues;
    int playOnBus(const std::filesystem::path& file, float volume, bool loop,
                  const Vector3* position, const std::string& bus);
    // Keep the audio backend and its platform headers out of client code.
    struct Impl;
    std::unique_ptr<Impl> impl;
};
}
