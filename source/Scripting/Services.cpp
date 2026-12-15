#include "Bindings.h"
#include <imgui.h>

namespace tato::lua_api
{
const luaL_Reg services[] = {
    {"cue", [](lua_State* L) {
        const char* name = luaL_checkstring(L, 1);
        const bool spatial = lua_gettop(L) > 1;
        const auto pos = spatial ? xyz(L, 2) : Vector3(0);
        lua_pushinteger(L, host(L).audio.playCue(name, spatial ? &pos : nullptr));
        return 1;
    }},
    {"bus_volume", [](lua_State* L) {
        const char* name = luaL_checkstring(L, 1);
        const float gain = number(L, 2);
        lua_pushboolean(L, host(L).audio.setBusVolume(name, gain)); return 1;
    }},
    {"pause_sound", [](lua_State* L) {
        const int handle = static_cast<int>(luaL_checkinteger(L, 1));
        lua_pushboolean(L, host(L).audio.pause(handle, lua_toboolean(L, 2))); return 1;
    }},
    {"fade", [](lua_State* L) {
        const int handle = static_cast<int>(luaL_checkinteger(L, 1));
        lua_pushboolean(L, host(L).audio.fade(handle, number(L, 2), number(L, 3))); return 1;
    }},
    {"save", [](lua_State* L) {
        size_t count, bytes;
        const auto* slot = luaL_checklstring(L, 1, &count);
        const auto* value = luaL_checklstring(L, 2, &bytes);
        lua_pushboolean(L, count <= Storage::MaxSlotLength && bytes <= Storage::MaxBytes
            && host(L).storage.save(std::string(slot, count), std::string(value, bytes)));
        return 1;
    }},
    {"load", [](lua_State* L) {
        size_t count;
        const auto* slot = luaL_checklstring(L, 1, &count);
        if (count > Storage::MaxSlotLength) { lua_pushnil(L); return 1; }
        const auto value = host(L).storage.load(std::string(slot, count));
        if (value) lua_pushlstring(L, value->data(), value->size());
        else lua_pushnil(L);
        return 1;
    }},
    {"project", [](lua_State* L) {
        const auto& c = host(L);
        const auto point = project(c.scene.camera, c.input.size(), xyz(L, 1));
        if (point) return push(L, *point);
        lua_pushnil(L);
        return 1;
    }},
    {"rect", [](lua_State* L) {
        host(L); // Reject finalizers after the scene has been detached.
        if (!ImGui::GetCurrentContext()) return 0; // Headless logic checks have no UI.
        // Match the pixel origin of text(), mouse() and projected labels.
        const auto scale = ImGui::GetIO().DisplayFramebufferScale;
        if (scale.x <= 0 || scale.y <= 0) return 0;
        const float x = number(L, 1) / scale.x, y = number(L, 2) / scale.y;
        const float w = number(L, 3) / scale.x, h = number(L, 4) / scale.y;
        const auto color = ImGui::ColorConvertFloat4ToU32(
            ImVec4(number(L, 5), number(L, 6), number(L, 7), number(L, 8)));
        ImGui::GetBackgroundDrawList()->AddRectFilled(ImVec2(x, y), ImVec2(x + w, y + h), color);
        return 0;
    }},
    {"emit", [](lua_State* L) {
        host(L).scene.particles.emit(xyz(L, 1), xyz(L, 4), Vector4(xyz(L, 7), number(L, 10)),
                                     number(L, 11), number(L, 12), lua_toboolean(L, 13));
        return 0;
    }},
    {"clear_particles", [](lua_State* L) { host(L).scene.particles.clear(); return 0; }},
    {"set_light", [](lua_State* L) {
        auto& lights = host(L).scene.environment.lights;
        const auto index = luaL_checkinteger(L, 1);
        if (index < 1 || index > static_cast<lua_Integer>(lights.size()))
            return luaL_error(L, "Expected an existing point light index");
        PointLight light{xyz(L, 2), xyz(L, 5), number(L, 8), number(L, 9)};
        if (light.intensity < 0 || light.radius <= 0 || glm::any(glm::lessThan(light.color, Vector3(0))))
            return luaL_error(L, "Invalid light settings");
        lights[index - 1] = light;
        return 0;
    }},
    {"set_sun", [](lua_State* L) {
        const auto dir = xyz(L, 1), color = xyz(L, 4);
        const float intensity = number(L, 7);
        const float len = glm::length(dir);
        if (!std::isfinite(len) || len == 0 || intensity < 0 || glm::any(glm::lessThan(color, Vector3(0))))
            return luaL_error(L, "Invalid sun settings");
        auto& env = host(L).scene.environment;
        env.sunDirection = dir;
        env.sunColor = color;
        env.sunIntensity = intensity;
        return 0;
    }},
    {nullptr, nullptr}
};
}
