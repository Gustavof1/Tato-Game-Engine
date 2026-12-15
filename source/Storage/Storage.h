#pragma once

#include <cstddef>
#include <optional>
#include <string>
#include <unordered_map>

namespace tato
{
// The app decides what a slot contains. A missing slot and a deliberately
// empty payload have different meanings, so load returns an optional.
class Storage
{
public:
    static constexpr std::size_t MaxSlotLength = 64;
    static constexpr std::size_t MaxBytes = 4 * 1024 * 1024;

    // Start with isolated, empty save slots for a headless logic check.
    static Storage temporary();
    bool save(const std::string& slot, const std::string& text);
    std::optional<std::string> load(const std::string& slot) const;

private:
    std::optional<std::unordered_map<std::string, std::string>> memory;
};
}
