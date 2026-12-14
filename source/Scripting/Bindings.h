#pragma once
#include "../Engine.h"
#include <lua.hpp>

namespace tato::lua_api
{
// Binding groups share one scene context and the same argument checks.
// The lightweight Lua layer delegates all simulation to the owning system.
Context& host(lua_State* L);
Entity& entity(lua_State* L, int index = 1);
float number(lua_State* L, int index);
Vector3 xyz(lua_State* L, int first);
int push(lua_State* L, const Vector3& v);
int push(lua_State* L, const Vector2& v);
extern const luaL_Reg motion[];
extern const luaL_Reg services[];
}
