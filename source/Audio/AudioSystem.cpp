#include "AudioSystem.h"
#include <algorithm>
#include <cmath>
#include <limits>
#include <optional>
#include <unordered_map>
#include <utility>

// David Reid's miniaudio (https://miniaud.io). Compile the single-header
// implementation here only, so applications linking Tato need no audio glue.
#define MINIAUDIO_IMPLEMENTATION
#include <miniaudio.h>

namespace tato
{
namespace
{
bool finiteVector(const Vector3& v)
{
    return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z);
}
}

struct AudioSystem::Impl
{
    struct Voice
    {
        Voice() = default;
        Voice(const Voice&) = delete;
        Voice& operator=(const Voice&) = delete;

        ma_sound sound{};
        bool initialized = false;
        std::optional<Vector3> position;

        ~Voice()
        {
            if (initialized) ma_sound_uninit(&sound);
        }
    };

    ma_engine engine{};
    // miniaudio retains each sound's address. Map nodes remain in place
    // even when the hash table grows to accommodate more voices.
    std::unordered_map<int, Voice> voices;
    int nextHandle = 1;
    Vector3 eye{0.0f};
    Matrix3 view{1.0f};

    void place(Voice& voice) const
    {
        if (!voice.position) return;
        // Tato looks down +Z, miniaudio down -Z. Transform into listener
        // space here so roll works without rewriting the mixer's world-up
        // configuration from the main thread while audio is playing.
        const Vector3 p = view * (*voice.position - eye);
        ma_sound_set_position(&voice.sound, p.x, p.y, -p.z);
    }
};

AudioSystem::AudioSystem() = default;

AudioSystem::~AudioSystem()
{
    // Sounds must leave the device's graph before the device is destroyed.
    stopAll();
    if (impl) ma_engine_uninit(&impl->engine);
}

bool AudioSystem::initialize(std::string& error)
{
    if (impl) return true;
    auto state = std::make_unique<Impl>();
    const ma_result result = ma_engine_init(nullptr, &state->engine);
    if (result != MA_SUCCESS)
    {
        error = std::string("Could not initialize audio: ") + ma_result_description(result);
        return false;
    }
    impl = std::move(state);
    return true;
}

int AudioSystem::play(const std::filesystem::path& file, float volume, bool loop,
                      const Vector3* position)
{
    // Bound work in case a script accidentally starts a loop every frame.
    if (!impl || impl->voices.size() >= 64 || file.empty() || !std::isfinite(volume)
        || (position && !finiteVector(*position))) return 0;

    // Keep handles increasing across scene reloads. Old handles must not
    // immediately start controlling the next scene's sounds.
    int handle;
    do
    {
        handle = impl->nextHandle;
        impl->nextHandle = handle == (std::numeric_limits<int>::max)() ? 1 : handle + 1;
    } while (impl->voices.count(handle));
    auto& voice = impl->voices[handle];
    const ma_uint32 flags = position ? 0 : MA_SOUND_FLAG_NO_SPATIALIZATION;

    // Pass native path characters to avoid losing non-ASCII filenames.
#ifdef _WIN32
    const ma_result result = ma_sound_init_from_file_w(
#else
    const ma_result result = ma_sound_init_from_file(
#endif
        &impl->engine, file.c_str(), flags, nullptr, nullptr, &voice.sound);
    if (result != MA_SUCCESS)
    {
        impl->voices.erase(handle);
        return 0;
    }
    voice.initialized = true;
    if (position)
    {
        voice.position = *position;
        impl->place(voice);
    }
    ma_sound_set_volume(&voice.sound, std::clamp(volume, 0.0f, 1.0f));
    ma_sound_set_looping(&voice.sound, loop ? MA_TRUE : MA_FALSE);
    if (ma_sound_start(&voice.sound) != MA_SUCCESS)
    {
        impl->voices.erase(handle);
        return 0;
    }
    return handle;
}

void AudioSystem::stop(int handle)
{
    if (impl) impl->voices.erase(handle);
}

void AudioSystem::stopAll()
{
    if (impl) impl->voices.clear();
}

void AudioSystem::setPosition(int handle, const Vector3& position)
{
    if (!impl || !finiteVector(position)) return;
    auto it = impl->voices.find(handle);
    if (it == impl->voices.end() || !it->second.position) return;
    it->second.position = position;
    impl->place(it->second);
}

void AudioSystem::setListener(const Vector3& eye, const Vector3& forward, const Vector3& up)
{
    // A degenerate camera has no right axis. Keep the last valid pose
    // instead of feeding a matrix full of NaNs to the mixer.
    if (!impl || !finiteVector(eye) || !finiteVector(forward) || !finiteVector(up)) return;
    const float forwardLength = glm::length2(forward);
    const float upLength = glm::length2(up);
    if (!std::isfinite(forwardLength) || !std::isfinite(upLength)
        || forwardLength < 1e-12f || upLength < 1e-12f) return;
    const Vector3 f = glm::normalize(forward);
    const Vector3 u = glm::normalize(up);
    if (glm::length2(glm::cross(f, u)) < 1e-12f) return;
    impl->eye = eye;
    impl->view = Matrix3(glm::lookAtLH(Vector3(0.0f), f, u));
    for (auto& entry : impl->voices) impl->place(entry.second);
}

void AudioSystem::setVolume(float volume)
{
    if (impl && std::isfinite(volume))
        ma_engine_set_volume(&impl->engine, std::clamp(volume, 0.0f, 1.0f));
}

void AudioSystem::update()
{
    if (!impl) return;
    // Leave resource destruction on the main thread, outside the mixer.
    auto& voices = impl->voices;
    for (auto it = voices.begin(); it != voices.end(); )
    {
        if (ma_sound_at_end(&it->second.sound)) it = voices.erase(it);
        else ++it;
    }
}
}
