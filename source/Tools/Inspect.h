#pragma once

namespace tato
{
// JSON to stdout, diagnostics in the same envelope. Only --simulate runs Lua.
// Its Tato save slots are temporary. All commands skip window and audio setup.
int inspect(int argc, char** argv);
}
