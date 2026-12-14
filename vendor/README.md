# Included headers

| File | Origin | License |
| --- | --- | --- |
| `miniaudio/miniaudio.h` | [David Reid, miniaudio 0.11.25](https://github.com/mackron/miniaudio) | [Terms](../notices/miniaudio.txt) |
| `nlohmann/json.hpp` | [Niels Lohmann, JSON for Modern C++ 3.11.2](https://github.com/nlohmann/json) | [MIT](../notices/nlohmann-json.txt) |

Only [AudioSystem.cpp](../source/Audio/AudioSystem.cpp) defines the miniaudio
implementation. Engine JSON readers use [Json.h](../source/Json.h). The other
libraries are declared in [Dependencies.cmake](../cmake/Dependencies.cmake).
Keep downloaded sources and build products outside this directory.
