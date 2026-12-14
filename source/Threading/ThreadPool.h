// ThreadPool — process-wide persistent worker pool used for short-lived
// per-frame parallel jobs (e.g. parallel frustum culling) and one-off
// background tasks (e.g. async file save / asset prefetch).
//
// Workers are spawned lazily on first Instance() call and joined at process
// exit. Machines with more than two logical CPUs use hardware_concurrency-1
// workers; smaller machines use the calling thread. Each job can cap its slices.
//
// USAGE:
//   ThreadPool::Instance().ParallelFor(0, count, [&](size_t i) {
//       // operate on item i — must be thread-safe
//   });
//
//   ThreadPool::Instance().Submit([]() { /* fire-and-forget */ });
//
// Keep jobs independent of the graphics and Lua contexts. Capture input
// data by value for Submit, because the scene may be reloaded before it runs.
//
// Debugging tip: the pool is a singleton — if you need single-threaded
// behaviour (e.g. to bisect a race), call ParallelFor with minPerThread set
// to a huge value, or just iterate directly.

#pragma once

#include <thread>
#include <vector>
#include <queue>
#include <exception>
#include <mutex>
#include <condition_variable>
#include <functional>
#include <cstddef>
#include <algorithm>

class ThreadPool
{
public:
    // Process-wide instance. Lazy-initialized on first call.
    static ThreadPool& Instance();

    // Number of worker threads (does not include the calling thread).
    int NumThreads() const { return mNumThreads; }

    // Fire-and-forget background task. The task runs on a worker as soon as
    // one is free. No future is returned — use this only for tasks whose
    // result feeds back into the engine via thread-safe state.
    void Submit(std::function<void()> task);

    // Run body(i) for every i in [begin, end) across the pool plus the
    // calling thread. Blocks until all chunks complete.
    //
    // minPerThread: don't split a chunk smaller than this. Stops trivial
    // ranges from paying thread-dispatch overhead.
    // maxParallelSlices optionally caps callers + workers for lightweight jobs.
    template <typename Body>
    void ParallelFor(size_t begin, size_t end, Body&& body, size_t minPerThread = 64,
                     size_t maxParallelSlices = 0)
    {
        if (begin >= end) return;
        minPerThread = std::max<size_t>(1, minPerThread);

        const size_t count = end - begin;
        // Bail to single-threaded for tiny ranges or single-CPU machines.
        // Nested parallel work must not block every worker waiting for
        // another slice from this same queue.
        if (count < minPerThread || mNumThreads <= 0 || inWorker)
        {
            for (size_t i = begin; i < end; ++i) body(i);
            return;
        }

        // Total parallel slices = main thread + N workers, capped so each
        // slice carries at least minPerThread items.
        const size_t availableSlices = static_cast<size_t>(mNumThreads) + 1;
        const size_t maxSlices = maxParallelSlices > 0
            ? std::min(availableSlices, maxParallelSlices) : availableSlices;
        const size_t wantSlices = count / minPerThread;
        const size_t numSlices  = std::min(maxSlices, wantSlices);
        if (numSlices <= 1)
        {
            for (size_t i = begin; i < end; ++i) body(i);
            return;
        }
        const size_t chunk      = count / numSlices;
        const size_t extra      = count % numSlices;

        // workers do slices [1 .. numSlices-1], main thread runs slice 0
        size_t pending = 0;
        std::exception_ptr failure;
        std::mutex completionMutex;
        std::condition_variable completionCv;

        // Join every submitted slice even if one job throws. The queued
        // lambdas borrow the caller's stack until all work has completed.
        auto runSlice = [&](size_t lo, size_t hi) {
            try
            {
                for (size_t i = lo; i < hi; ++i) body(i);
            }
            catch (...)
            {
                std::lock_guard<std::mutex> lock(completionMutex);
                if (!failure) failure = std::current_exception();
            }
        };
        for (size_t s = 1; s < numSlices; ++s)
        {
            // Distribute the remainder across the first slices. A ceiling-sized
            // chunk would leave the final slice smaller than minPerThread.
            const size_t lo = begin + s * chunk + std::min(s, extra);
            const size_t hi = lo + chunk + (s < extra ? 1 : 0);

            std::lock_guard<std::mutex> lock(completionMutex);
            try
            {
                Submit([&, lo, hi]() {
                    runSlice(lo, hi);
                    std::lock_guard<std::mutex> done(completionMutex);
                    if (--pending == 0) completionCv.notify_one();
                });
                ++pending;
            }
            catch (...)
            {
                failure = std::current_exception();
                break;
            }
        }

        // Run slice 0 inline on the caller thread to keep the main thread busy.
        const size_t mainHi = begin + chunk + (extra > 0 ? 1 : 0);
        runSlice(begin, mainHi);

        // A spin-yield repeatedly competes for a logical CPU when a weak or
        // busy machine has not scheduled the last worker yet. Sleep only if
        // work is still pending; already-completed jobs take the fast predicate.
        std::unique_lock<std::mutex> done(completionMutex);
        completionCv.wait(done, [&pending]() { return pending == 0; });
        if (failure) std::rethrow_exception(failure);
    }

private:
    ThreadPool();
    ~ThreadPool();
    ThreadPool(const ThreadPool&) = delete;
    ThreadPool& operator=(const ThreadPool&) = delete;

    void WorkerLoop();
    inline static thread_local bool inWorker = false;

    int mNumThreads = 0;
    std::vector<std::thread> mWorkers;

    std::queue<std::function<void()>> mQueue;
    std::mutex mMtx;
    std::condition_variable mCv;
    bool mStop = false;
};
