#include "Script.h"
#include "../Engine.h"
#include <imgui.h>
#include <SDL_log.h>
#include <lua.hpp>
#include <cmath>
#include <fstream>
#include <iterator>
#include <stdexcept>

namespace tato
{
namespace
{
// Lua stores one borrowed Context pointer per binding. The VM is closed
// before its owning scene and the host services are released.
Context& host(lua_State* L)
{
    return *static_cast<Context*>(lua_touserdata(L, lua_upvalueindex(1)));
}

Entity& entity(lua_State* L, int index = 1)
{
    const char* name = luaL_checkstring(L, index);
    auto* item = host(L).scene.find(name);
    if (!item) luaL_error(L, "Unknown entity '%s'", name);
    return *item;
}

float number(lua_State* L, int index)
{
    const float value = static_cast<float>(luaL_checknumber(L, index));
    luaL_argcheck(L, std::isfinite(value), index, "expected a finite number");
    return value;
}

Vector3 xyz(lua_State* L, int first)
{
    return {number(L, first), number(L, first + 1), number(L, first + 2)};
}

int push(lua_State* L, const Vector3& v)
{
    lua_pushnumber(L, v.x);
    lua_pushnumber(L, v.y);
    lua_pushnumber(L, v.z);
    return 3;
}

int push(lua_State* L, const Vector2& v)
{
    lua_pushnumber(L, v.x);
    lua_pushnumber(L, v.y);
    return 2;
}

int spawn(lua_State* L)
{
    auto& c = host(L);
    const auto& source = entity(L);
    const char* name = luaL_checkstring(L, 2);
    const auto position = xyz(L, 3);
    std::string error;
    const bool ok = c.scene.spawn(source, name, position, c.physics, error);
    lua_pushboolean(L, ok);
    if (ok) return 1;
    lua_pushstring(L, error.c_str());
    return 2;
}

int play(lua_State* L)
{
    const char* file = luaL_checkstring(L, 1);
    const float volume = lua_isnoneornil(L, 2) ? 1.0f : number(L, 2);
    const bool loop = lua_toboolean(L, 3);
    const bool spatial = lua_gettop(L) >= 4;
    const auto pos = spatial ? xyz(L, 4) : Vector3(0);
    auto& c = host(L);
    const auto path = std::filesystem::u8path(file);
    lua_pushinteger(L, relativePath(path)
        ? c.audio.play(c.root / path, volume, loop, spatial ? &pos : nullptr) : 0);
    return 1;
}

// Keep each operation beside its Lua name. The binding list also serves as
// the checklist for the editor hints in docs/tato.lua.
const luaL_Reg api[] = {
    {"exists", [](lua_State* L) {
        lua_pushboolean(L, host(L).scene.find(luaL_checkstring(L, 1)) != nullptr); return 1;
    }},
    {"spawn", spawn},
    {"remove", [](lua_State* L) {
        host(L).scene.remove(entity(L), host(L).physics); return 0;
    }},
    {"position", [](lua_State* L) { return push(L, entity(L).actor.position); }},
    {"set_position", [](lua_State* L) {
        auto& a = entity(L).actor;
        a.position = xyz(L, 2);
        host(L).physics.teleport(a);
        return 0;
    }},
    {"rotation", [](lua_State* L) { return push(L, glm::degrees(glm::eulerAngles(entity(L).actor.rotation))); }},
    {"set_rotation", [](lua_State* L) {
        auto& a = entity(L).actor;
        a.rotation = glm::normalize(Quaternion(glm::radians(xyz(L, 2))));
        host(L).physics.teleport(a);
        return 0;
    }},
    {"set_scale", [](lua_State* L) {
        auto& item = entity(L);
        const auto scale = xyz(L, 2);
        if (glm::any(glm::lessThanEqual(scale, Vector3(0)))) return luaL_error(L, "Expected positive scale");
        item.actor.scale = scale;
        return 0;
    }},
    {"set_color", [](lua_State* L) {
        auto& item = entity(L);
        if (!item.visual) return luaL_error(L, "Entity has no visual");
        item.visual->color = Vector4(xyz(L, 2), lua_isnoneornil(L, 5) ? 1.0f : number(L, 5));
        return 0;
    }},
    {"set_visible", [](lua_State* L) {
        entity(L).visible = lua_toboolean(L, 2); return 0;
    }},
    {"velocity", [](lua_State* L) { return push(L, host(L).physics.velocity(entity(L).actor)); }},
    {"set_velocity", [](lua_State* L) {
        auto& item = entity(L);
        if (item.body != Body::Dynamic) return luaL_error(L, "Expected a dynamic body");
        host(L).physics.setVelocity(item.actor, xyz(L, 2)); return 0;
    }},
    {"raycast", [](lua_State* L) {
        const auto* ignored = lua_isnoneornil(L, 7) ? nullptr : &entity(L, 7).actor;
        const auto hit = host(L).physics.raycast(xyz(L, 1), xyz(L, 4), ignored);
        if (!hit || !hit->actor) { lua_pushnil(L); return 1; }
        lua_pushstring(L, hit->actor->name.c_str());
        push(L, hit->position);
        lua_pushnumber(L, hit->fraction);
        return 5;
    }},
    {"set_camera", [](lua_State* L) {
        auto camera = host(L).scene.camera;
        camera.eye = xyz(L, 1);
        camera.target = xyz(L, 4);
        if (!lua_isnoneornil(L, 7)) camera.orthoHeight = number(L, 7);
        if (!validCamera(camera)) return luaL_error(L, "Invalid camera pose or projection");
        host(L).scene.camera = camera;
        return 0;
    }},
    {"down", [](lua_State* L) {
        lua_pushboolean(L, host(L).input.down(luaL_checkstring(L, 1))); return 1;
    }},
    {"pressed", [](lua_State* L) {
        lua_pushboolean(L, host(L).input.pressed(luaL_checkstring(L, 1))); return 1;
    }},
    {"axis", [](lua_State* L) {
        lua_pushnumber(L, host(L).input.axis(luaL_checkstring(L, 1))); return 1;
    }},
    {"mouse", [](lua_State* L) { return push(L, host(L).input.mouse()); }},
    {"size", [](lua_State* L) { return push(L, host(L).input.size()); }},
    {"play", play},
    {"stop", [](lua_State* L) {
        host(L).audio.stop(static_cast<int>(luaL_checkinteger(L, 1))); return 0;
    }},
    {"move_sound", [](lua_State* L) {
        host(L).audio.setPosition(static_cast<int>(luaL_checkinteger(L, 1)), xyz(L, 2)); return 0;
    }},
    {"volume", [](lua_State* L) { host(L).audio.setVolume(number(L, 1)); return 0; }},
    {"language", [](lua_State* L) {
        host(L).localization.SetLanguage(luaL_checkstring(L, 1)); return 0;
    }},
    {"translate", [](lua_State* L) {
        lua_pushstring(L, host(L).localization.Get(luaL_checkstring(L, 1)).c_str()); return 1;
    }},
    {"text", [](lua_State* L) {
        const auto& io = ImGui::GetIO();
        const auto x = number(L, 1) / io.DisplayFramebufferScale.x;
        const auto y = number(L, 2) / io.DisplayFramebufferScale.y;
        const char* text = luaL_checkstring(L, 3);
        ImGui::GetBackgroundDrawList()->AddText(ImVec2(x, y), IM_COL32_WHITE, text);
        return 0;
    }},
    {"load_scene", [](lua_State* L) {
        host(L).nextScene = luaL_checkstring(L, 1); return 0;
    }},
    {"quit", [](lua_State* L) { host(L).quit = true; return 0; }},
    {nullptr, nullptr}
};

std::string stackError(lua_State* L)
{
    const char* message = lua_tostring(L, -1);
    std::string result = message ? message : "Lua raised a non-string error";
    lua_pop(L, 1);
    return result;
}
}

Script::Script() = default;
Script::~Script() { if (state) lua_close(state); }

void Script::load(const std::filesystem::path& root, const std::string& file)
{
    if (file.empty()) return;
    state = luaL_newstate();
    if (!state) throw std::runtime_error("Failed to create Lua state");
    luaL_openlibs(state);
    // Trusted local scripts can share modules regardless of the launch folder.
    lua_getglobal(state, "package");
    const auto modules = (root / "assets/scripts/?.lua").generic_u8string();
    lua_pushstring(state, modules.c_str());
    lua_setfield(state, -2, "path");
    lua_pop(state, 1);

    std::ifstream input(root / std::filesystem::u8path(file), std::ios::binary);
    if (!input) throw std::runtime_error("Cannot open " + file);
    const std::string code(std::istreambuf_iterator<char>{input}, std::istreambuf_iterator<char>{});
    // Load definitions before exposing any live world. A syntax error or
    // failed require() therefore leaves the previous scene in place.
    if (luaL_loadbufferx(state, code.data(), code.size(), ("@" + file).c_str(), "t") != LUA_OK ||
        lua_pcall(state, 0, 0, 0) != LUA_OK)
        throw std::runtime_error(stackError(state));
    for (const char* name : {"start", "update", "draw"})
    {
        lua_getglobal(state, name);
        if (!lua_isnil(state, -1) && !lua_isfunction(state, -1))
            throw std::runtime_error(std::string(name) + " must be a Lua function");
        lua_pop(state, 1);
    }
}

void Script::start(Context& context)
{
    if (!state) return;
    lua_newtable(state);
    lua_pushlightuserdata(state, &context);
    luaL_setfuncs(state, api, 1);
    lua_setglobal(state, "tato");
    call("start");
}

void Script::update(float dt) { call("update", &dt); }
void Script::draw() { call("draw"); }

void Script::call(const char* name, const float* dt)
{
    if (!state || !failure.empty()) return;
    lua_getglobal(state, name);
    if (lua_isnil(state, -1)) { lua_pop(state, 1); return; }
    if (dt) lua_pushnumber(state, *dt);
    if (lua_pcall(state, dt ? 1 : 0, 0, 0) != LUA_OK)
    {
        // Stop invoking a broken callback each tick. The inspector and F5
        // stay available so authors can fix the script without restarting.
        failure = stackError(state);
        SDL_Log("Lua: %s", failure.c_str());
    }
}
}
