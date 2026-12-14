#pragma once

namespace tato
{
// JSON to stdout, diagnostics in the same envelope. No window, audio,
// game callbacks, module execution or writes to the project.
int inspect(int argc, char** argv);
}
