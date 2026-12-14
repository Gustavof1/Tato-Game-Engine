#include "Bindings.h"

namespace tato::lua_api
{
namespace
{
int list(lua_State* L, const std::vector<std::string>& names)
{
    lua_createtable(L, static_cast<int>(names.size()), 0);
    lua_Integer i = 1;
    for (const auto& name : names)
    {
        lua_pushstring(L, name.c_str());
        lua_rawseti(L, -2, i++);
    }
    return 1;
}
}

const luaL_Reg motion[] = {
    {"clips", [](lua_State* L) { return list(L, entity(L).animator.clips()); }},
    {"joints", [](lua_State* L) {
        const auto* rig = entity(L).animator.rig();
        if (rig) return list(L, rig->joints());
        lua_newtable(L);
        return 1;
    }},
    {"animate", [](lua_State* L) {
        auto& player = entity(L).animator;
        const char* clip = luaL_optstring(L, 2, "");
        const bool loop = lua_isnoneornil(L, 3) || lua_toboolean(L, 3);
        const float speed = lua_isnoneornil(L, 4) ? 1 : number(L, 4);
        const float fade = lua_isnoneornil(L, 5) ? 0 : number(L, 5);
        lua_pushboolean(L, player.play(clip, loop, speed, fade));
        return 1;
    }},
    {"animation", [](lua_State* L) {
        const auto& player = entity(L).animator;
        lua_createtable(L, 0, 5);
        lua_pushstring(L, player.clip().c_str()); lua_setfield(L, -2, "clip");
        lua_pushnumber(L, player.time()); lua_setfield(L, -2, "time");
        lua_pushnumber(L, player.duration()); lua_setfield(L, -2, "duration");
        lua_pushboolean(L, player.paused()); lua_setfield(L, -2, "paused");
        lua_pushboolean(L, player.finished()); lua_setfield(L, -2, "finished");
        return 1;
    }},
    {"pause_animation", [](lua_State* L) {
        entity(L).animator.pause(lua_toboolean(L, 2)); return 0;
    }},
    {"seek_animation", [](lua_State* L) {
        entity(L).animator.seek(number(L, 2)); return 0;
    }},
    {"joint_position", [](lua_State* L) {
        auto& item = entity(L);
        const int id = item.animator.joint(luaL_checkstring(L, 2));
        const auto transform = host(L).scene.world(item);
        if (id < 0 || !transform) { lua_pushnil(L); return 1; }
        const auto matrix = *transform * item.animator.pose().at(id);
        return push(L, Vector3(matrix[3]));
    }},
    {"set_frame", [](lua_State* L) {
        auto& item = entity(L);
        const auto frame = luaL_checkinteger(L, 2);
        if (!item.visual || frame < 1 || frame > item.visual->columns * item.visual->rows)
            return luaL_error(L, "Frame outside the texture sheet");
        item.visual->frame = static_cast<double>(frame - 1);
        return 0;
    }},
    {"touching", [](lua_State* L) {
        lua_pushboolean(L, host(L).physics.touching(entity(L).actor, entity(L, 2).actor));
        return 1;
    }},
    {"impulse", [](lua_State* L) {
        auto& item = entity(L);
        if (item.body != Body::Dynamic) return luaL_error(L, "Expected a dynamic body");
        host(L).physics.impulse(item.actor, xyz(L, 2));
        return 0;
    }},
    {"gravity", [](lua_State* L) { return push(L, host(L).physics.gravity()); }},
    {"set_gravity", [](lua_State* L) {
        const auto value = xyz(L, 1);
        if (!std::isfinite(glm::length2(value))) return luaL_error(L, "Gravity out of range");
        host(L).scene.gravity = value;
        host(L).physics.setGravity(value);
        return 0;
    }},
    {nullptr, nullptr}
};
}
