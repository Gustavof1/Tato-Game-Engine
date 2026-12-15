# Save slots and preferences

`tato::Storage` stores app-defined strings under the current user's data
directory. Use a stable `TATO_APP_NAME` in CMake, unique to each game.
Changing a scene title or moving the install directory keeps the same
slots. Changing `TATO_APP_NAME` selects a different directory. Development
and packaged builds with the same name share data.

[Simulation](../Tools/README.md#headless-simulation) and
[frame capture](../Tools/README.md#capture-a-frame) use
`Storage::temporary()` for a fresh in-memory store per invocation. Slot
names and size limits match normal play. The Tato save and load calls in
these modes never open the per-user directory and discard their data on exit.

| Platform | Typical path selected by [SDL2](../../notices/SDL2.txt) |
| --- | --- |
| Windows | `%APPDATA%\Tato\<TATO_APP_NAME>\` |
| Linux | `$XDG_DATA_HOME/Tato/<TATO_APP_NAME>/` or `~/.local/share/Tato/<TATO_APP_NAME>/` |

The [web build](../../docs/WEB.md) uses `/saves` backed by Emscripten
IDBFS. The game shell restores the database before enabling Start.
Writes persist asynchronously. Keep the origin and the web build's
application name stable between updates. If browser storage is unavailable,
the start screen warns that saves may last only for the current session.

Slot names accept 1–64 ASCII letters, digits, underscores and hyphens.
Names are case-insensitive. Payloads can contain up to 4 MiB of data.
The storage layer never interprets a game's data format. For structured
data, include a version and validate the payload in the game before use.

Use [Lua](../../docs/tato.lua) or native code to access the same slots.
Lua returns `nil` when a load fails and `false` when a save fails.

```lua
local language

function start()
    -- Tato installs the API after loading script definitions.
    language = tato.load("language") or "en"
end

local function rememberLanguage(code)
    if not tato.save("language", code) then return false end
    language = code
    return true
end
```

```cpp
#include "source/Storage/Storage.h"

bool rememberLanguage(tato::Storage& storage, const std::string& language)
{
    return storage.save("language", language);
}
```

A save returns false on invalid input, missing directory access, failed
backup or failed replacement. A load returns an empty optional for an
invalid slot or when neither copy is readable and valid. Saving an empty
string is allowed and loading it returns an engaged optional.

Writes are synchronous. Save on meaningful changes and avoid frequent
writes in the frame loop. A completed write replaces the target by a
same-filesystem rename. A previous valid version is retained as `.bak`.
A load checks the file length and SDL CRC32, then falls back to the
backup when the primary is missing or damaged. Recovery leaves both files
unchanged. Access is serialized within one process. Avoid multiple game
instances writing the same slots.

The checksum detects accidental corruption. Files are readable and
modifiable by the user. Never store passwords, tokens or other secrets.
A rename protects against most interrupted writes, but an unexpected
power loss can still lose data. Keep external backups of valuable saves.
