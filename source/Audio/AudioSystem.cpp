#include "AudioSystem.h"
#include "../Json.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <fstream>
#include <limits>
#include <optional>
#include <stdexcept>
#include <string_view>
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
namespace fs = std::filesystem;
constexpr std::array<std::string_view, 5> buses{"sfx", "music", "ambient", "ui", "voice"};

std::size_t busIndex(const std::string& name)
{
    const auto bus = std::find(buses.begin(), buses.end(), std::string_view(name));
    return static_cast<std::size_t>(bus - buses.begin());
}

bool validGain(double value) { return value >= 0 && value <= 1; }

fs::path assetFile(const fs::path& root, const std::string& name)
{
    // Keep cue files portable and under the directory copied by deployment.
    // Resolve symbolic links too, since a lexical prefix alone can escape it.
    const auto path = fs::u8path(name);
    if (name.rfind("assets/", 0) != 0 || !path.has_filename()
        || name.find_first_of("\\:\r\n\0", 0, 5) != std::string::npos
        || std::find(path.begin(), path.end(), "..") != path.end())
        throw std::runtime_error("Expected a project-relative path under assets/: " + name);
    const auto file = fs::canonical(root / path);
    const auto relative = file.lexically_relative(root);
    if (relative.empty() || *relative.begin() != "assets" || !fs::is_regular_file(file))
        throw std::runtime_error("Expected an asset file: " + name);
    return file;
}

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
    bool engineReady = false;
    std::array<ma_sound_group, buses.size()> groups{};
    std::size_t groupCount = 0;
    // miniaudio retains each sound's address. Map nodes remain in place
    // even when the hash table grows to accommodate more voices.
    std::unordered_map<int, Voice> voices;
    int nextHandle = 1;
    Vector3 eye{0.0f};
    Matrix3 view{1.0f};

    ~Impl()
    {
        // Unwind the audio graph from the leaves inwards, including when
        // only some of the groups could be initialized at startup.
        voices.clear();
        while (groupCount) ma_sound_group_uninit(&groups[--groupCount]);
        if (engineReady) ma_engine_uninit(&engine);
    }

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
AudioSystem::~AudioSystem() = default;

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
    state->engineReady = true;
    for (auto& group : state->groups)
    {
        // A shared gain stage updates existing voices and future plays.
        // Master gain remains on the engine, above all of these groups.
        const auto status = ma_sound_group_init(&state->engine, 0, nullptr, &group);
        if (status != MA_SUCCESS)
        {
            error = std::string("Could not initialize audio bus: ") + ma_result_description(status);
            return false;
        }
        ++state->groupCount;
    }
    impl = std::move(state);
    return true;
}

AudioSystem::CueBank AudioSystem::loadCues(const std::filesystem::path& root)
{
    CueBank bank;
    if (!fs::exists(root / "assets/sounds.json")) return bank;
    std::string context = "assets/sounds.json";
    try
    {
        const auto project = fs::canonical(root);
        std::ifstream input(assetFile(project, context));
        if (!input) throw std::runtime_error("Cannot open file");
        const auto doc = nlohmann::json::parse(input);
        if (!doc.is_object() || !doc.contains("sounds") || !doc.at("sounds").is_object())
            throw std::runtime_error("Expected a sounds object");
        for (const auto& item : doc.items())
            if (item.key() != "sounds" && !(item.key() == "$schema" && item.value().is_string()))
                throw std::runtime_error("Invalid field " + item.key());

        for (const auto& item : doc.at("sounds").items())
        {
            const auto& data = item.value();
            context = "assets/sounds.json, cue '" + item.key() + "'";
            if (item.key().empty() || item.key().find('\0') != std::string::npos || !data.is_object())
                throw std::runtime_error("Expected a named cue object");
            for (const auto& field : data.items())
            {
                const auto& key = field.key();
                if (key != "file" && key != "bus" && key != "volume" && key != "loop")
                    throw std::runtime_error("Unknown field " + key);
            }

            Cue cue;
            cue.file = assetFile(project, data.at("file").get<std::string>());
            cue.bus = data.value("bus", cue.bus);
            if (busIndex(cue.bus) == buses.size()) throw std::runtime_error("Unknown bus " + cue.bus);
            cue.loop = data.value("loop", cue.loop);
            if (data.contains("volume") && !data.at("volume").is_number())
                throw std::runtime_error("Expected numeric volume");
            const double volume = data.value("volume", 1.0);
            if (!validGain(volume)) throw std::runtime_error("Volume must be between 0 and 1");
            cue.volume = static_cast<float>(volume);
            bank.emplace(item.key(), std::move(cue));
        }
    }
    catch (const std::exception& e)
    {
        throw std::runtime_error(context + ": " + e.what());
    }
    return bank;
}

void AudioSystem::setCues(CueBank bank) { cues = std::move(bank); }

int AudioSystem::playCue(const std::string& name, const Vector3* position)
{
    const auto found = cues.find(name);
    if (found == cues.end()) return 0;
    const auto& cue = found->second;
    return playOnBus(cue.file, cue.volume, cue.loop, position, cue.bus);
}

int AudioSystem::play(const std::filesystem::path& file, float volume, bool loop,
                      const Vector3* position)
{
    return playOnBus(file, volume, loop, position, "sfx");
}

int AudioSystem::playOnBus(const std::filesystem::path& file, float volume, bool loop,
                           const Vector3* position, const std::string& bus)
{
    // Bound work in case a script accidentally starts a loop every frame.
    if (!impl || impl->voices.size() >= 64 || file.empty() || !std::isfinite(volume)
        || (position && !finiteVector(*position))) return 0;
    const auto index = busIndex(bus);
    if (index == buses.size()) return 0;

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
        &impl->engine, file.c_str(), flags, &impl->groups[index], nullptr, &voice.sound);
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

bool AudioSystem::pause(int handle, bool paused)
{
    if (!impl) return false;
    const auto it = impl->voices.find(handle);
    if (it == impl->voices.end() || ma_sound_at_end(&it->second.sound)) return false;
    // miniaudio stop retains the cursor. Destroying a voice here would make
    // resuming a loop from the same point impossible.
    auto* sound = &it->second.sound;
    return (paused ? ma_sound_stop(sound) : ma_sound_start(sound)) == MA_SUCCESS;
}

bool AudioSystem::fade(int handle, float gain, float seconds)
{
    if (!impl || !validGain(gain) || !(seconds >= 0 && seconds <= 3600)) return false;
    const auto it = impl->voices.find(handle);
    if (it == impl->voices.end() || ma_sound_at_end(&it->second.sound)) return false;
    // The mixer interpolates in sample time, even when the render loop stalls.
    // -1 begins at the current fade gain so retargeting a ramp stays smooth.
    ma_sound_set_fade_in_milliseconds(&it->second.sound, -1.0f, gain,
        static_cast<ma_uint64>(seconds * 1000.0f + 0.5f));
    return true;
}

bool AudioSystem::setBusVolume(const std::string& bus, float gain)
{
    const auto index = busIndex(bus);
    if (!impl || !validGain(gain) || index == buses.size()) return false;
    ma_sound_group_set_volume(&impl->groups[index], gain);
    return true;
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
