#include "Storage.h"
#include <SDL_filesystem.h>
#include <SDL_log.h>
#include <SDL_stdinc.h>
#include <SDL_timer.h>
#include <exception>
#include <filesystem>
#include <fstream>
#include <memory>
#include <mutex>
#include <string_view>
#include <system_error>
#ifdef _WIN32
#include <windows.h>
#endif

namespace tato
{
namespace
{
namespace fs = std::filesystem;

// Serialize backups and replacements across Storage instances in this process.
std::mutex slotMutex;

std::optional<std::string> slotName(const std::string& slot)
{
    // Normalize case on both platforms and in the temporary slot store.
    if (slot.empty() || slot.size() > Storage::MaxSlotLength) return std::nullopt;
    auto name = slot;
    for (auto& c : name)
    {
        if (c >= 'A' && c <= 'Z') c = static_cast<char>(c - 'A' + 'a');
        if ((c < 'a' || c > 'z') && (c < '0' || c > '9') && c != '-' && c != '_')
            return std::nullopt;
    }

    return name;
}

std::optional<fs::path> slotFile(const std::string& name)
{
    // SDL2 selects the platform's per-user data directory. Use a stable
    // build-time identifier so a translated window title cannot move saves.
    constexpr std::string_view app = TATO_APP_NAME;
    if (app.empty() || app.back() == '.' || app.back() == ' ' ||
        app.find_first_of("/\\:") != std::string_view::npos)
        return std::nullopt;
#ifdef __EMSCRIPTEN__
    // The web host mounts a separate IndexedDB filesystem per game here
    // and restores it before starting the first scene.
    return fs::path("/saves") / ("slot-" + name + ".dat");
#else
    std::unique_ptr<char, decltype(&SDL_free)> root(SDL_GetPrefPath("Tato", app.data()), SDL_free);
    if (!root) return std::nullopt;
    // A prefix prevents device names like CON from being special on Windows.
    return fs::u8path(root.get()) / ("slot-" + name + ".dat");
#endif
}

std::string header(const std::string& text)
{
    // SDL2's CRC catches accidental damage. The length also detects a short
    // or extended file before its contents reach the application's decoder.
    return "TATO1 " + std::to_string(text.size()) + " " +
           std::to_string(SDL_crc32(0, text.data(), text.size())) + "\n";
}

std::optional<std::string> readSlot(const fs::path& path)
{
    std::error_code ec;
    if (!fs::is_regular_file(fs::symlink_status(path, ec))) return std::nullopt;
    std::ifstream input(path, std::ios::binary | std::ios::ate);
    if (!input) return std::nullopt;

    // Bound the allocation even for an externally modified or corrupt file.
    constexpr std::size_t maxHeader = 32;
    const std::streamoff length = input.tellg();
    if (length < 0 || length > static_cast<std::streamoff>(Storage::MaxBytes + maxHeader))
        return std::nullopt;
    std::string bytes(static_cast<std::size_t>(length), '\0');
    input.seekg(0);
    if (!input.read(bytes.data(), static_cast<std::streamsize>(length))) return std::nullopt;

    const auto separator = bytes.find('\n');
    if (separator >= maxHeader || bytes.size() - separator - 1 > Storage::MaxBytes)
        return std::nullopt;
    auto text = bytes.substr(separator + 1);
    if (bytes.compare(0, separator + 1, header(text)) != 0) return std::nullopt;
    return text;
}

// Stage each write beside the final slot on the same filesystem. An exclusive
// directory avoids truncating a stale temporary file or another writer's data.
bool publish(const fs::path& destination, const std::string& text)
{
    const auto staging = destination.parent_path() /
        ("pending-" + std::to_string(SDL_GetPerformanceCounter()));
    std::error_code ec;
    if (!fs::create_directory(staging, ec)) return false;

    const auto file = staging / "data";
    std::ofstream output(file, std::ios::binary);
    output << header(text);
    output.write(text.data(), static_cast<std::streamsize>(text.size()));
    output.close();
    bool success = false;
    if (output.good())
    {
#ifdef _WIN32
        success = MoveFileExW(file.c_str(), destination.c_str(),
                              MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) != 0;
#else
        fs::rename(file, destination, ec);
        success = !ec;
#endif
    }
    if (!success) fs::remove(file, ec);
    fs::remove(staging, ec);
    return success;
}
}

Storage Storage::temporary()
{
    Storage storage;
    storage.memory.emplace();
    return storage;
}

bool Storage::save(const std::string& slot, const std::string& text)
{
    if (text.size() > MaxBytes) return false;
    std::lock_guard<std::mutex> lock(slotMutex);
    try
    {
        const auto name = slotName(slot);
        if (!name) return false;
        // SDL_GetPrefPath can create a directory, so return before resolving it.
        if (memory)
        {
            (*memory)[*name] = text;
            return true;
        }
        const auto path = slotFile(*name);
        if (!path) return false;
        // Never rotate corrupt data over the last usable backup. A failed
        // backup update leaves the primary untouched.
        auto backup = *path;
        backup += ".bak";
        if (auto old = readSlot(*path))
            if (!publish(backup, *old)) return false;
        return publish(*path, text);
    }
    catch (const std::exception& e)
    {
        SDL_Log("Cannot save user data: %s", e.what());
        return false;
    }
}

std::optional<std::string> Storage::load(const std::string& slot) const
{
    std::lock_guard<std::mutex> lock(slotMutex);
    try
    {
        const auto name = slotName(slot);
        if (!name) return std::nullopt;
        if (memory)
        {
            const auto found = memory->find(*name);
            if (found == memory->end()) return std::nullopt;
            return found->second;
        }
        const auto path = slotFile(*name);
        if (!path) return std::nullopt;
        if (auto text = readSlot(*path)) return text;
        auto backup = *path;
        backup += ".bak";
        auto previous = readSlot(backup);
        if (previous) SDL_Log("Recovered slot '%s' from backup", slot.c_str());
        return previous;
    }
    catch (const std::exception& e)
    {
        SDL_Log("Cannot load user data: %s", e.what());
        return std::nullopt;
    }
}
}
