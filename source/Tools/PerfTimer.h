#pragma once

#include <SDL.h>

namespace tato
{
// Accumulate all fixed ticks in a frame. Closing the inspector avoids even
// the clock reads. Restrict these diagnostic counters to the main thread.
class PerfTimer
{
public:
    PerfTimer(float& milliseconds, bool enabled)
        : total(milliseconds), start(enabled ? SDL_GetPerformanceCounter() : 0), active(enabled) {}
    ~PerfTimer()
    {
        if (!active) return;
        static const double toMilliseconds = 1000.0 / SDL_GetPerformanceFrequency();
        total += static_cast<float>((SDL_GetPerformanceCounter() - start) * toMilliseconds);
    }
    PerfTimer(const PerfTimer&) = delete;
    PerfTimer& operator=(const PerfTimer&) = delete;

private:
    float& total;
    Uint64 start;
    bool active;
};
}
