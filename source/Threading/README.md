# Thread pool

The optional `ThreadPool` helper starts workers on first use. Use it for
independent CPU work, for example filling separate entries of a preallocated
array. Jolt manages its own workers. Keep SDL window, GL, Lua and scene edits
on the main thread.

On the [web](../../docs/WEB.md) both this helper and Jolt run their jobs
inline. Break long tasks into short steps to keep browser frames responsive.

```cpp
#include "source/Threading/ThreadPool.h"

void square(std::vector<float>& values)
{
    ThreadPool::Instance().ParallelFor(0, values.size(), [&](size_t i) {
        values[i] *= values[i];
    });
}
```

`ParallelFor` waits for submitted slices before returning or rethrowing an
exception. A worker calling it uses the serial path to avoid queue deadlock.
`Submit` queues an independent task and returns no result. Capture data by
value and handle errors inside the job. Jobs can outlive the current scene.
On machines with at most two logical CPUs both paths execute inline.
