#pragma once

namespace tato
{
// Render a trusted scene at a chosen tick, with Lua overlays and temporary saves.
// A hidden window still requires a working OpenGL graphics session.
int capture(int argc, char** argv);
}
