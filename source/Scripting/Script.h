#pragma once
#include <cstdint>
#include <filesystem>
#include <map>
#include <string>
#include <variant>
#include <vector>

struct lua_State;
namespace tato
{
struct Context;

// A reload builds a fresh Lua VM so deleted globals and old callbacks cannot
// leak into the replacement scene.
class Script
{
public:
    Script();
    static std::vector<std::string> bindings();
    ~Script();
    Script(const Script&) = delete;
    Script& operator=(const Script&) = delete;

    void load(const std::filesystem::path& root, const std::string& file,
              bool reserveStdout = false);
    void start(Context& context);
    void update(float dt);
    void draw();
    // Optional, explicitly published game data for replay assertions.
    using Value = std::variant<bool, std::int64_t, double, std::string>;
    std::map<std::string, Value> snapshot();
    const std::string& error() const { return failure; }

private:
    void close();
    void call(const char* name, const float* dt = nullptr);
    Context* live = nullptr;
    lua_State* state = nullptr;
    std::string failure;
};
}
