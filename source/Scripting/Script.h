#pragma once
#include <filesystem>
#include <string>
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

    void load(const std::filesystem::path& root, const std::string& file);
    void start(Context& context);
    void update(float dt);
    void draw();
    const std::string& error() const { return failure; }

private:
    void close();
    void call(const char* name, const float* dt = nullptr);
    Context* live = nullptr;
    lua_State* state = nullptr;
    std::string failure;
};
}
