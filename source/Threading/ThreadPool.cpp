// ThreadPool.cpp — see ThreadPool.h for the worker lifetime and usage notes.

#include "ThreadPool.h"
#include <SDL.h>
#include <system_error>

ThreadPool& ThreadPool::Instance()
{
    static ThreadPool sInstance;
    return sInstance;
}

ThreadPool::ThreadPool()
{
    // Reserve one core for the main thread (input + GL submit + audio
    // callback dispatch). On a 1- or 2-core machine, run zero workers and
    // ParallelFor will degrade to single-threaded.
#ifdef __EMSCRIPTEN__
    // A static-hosted web build cannot assume SharedArrayBuffer support.
    constexpr unsigned hw = 1;
#else
    unsigned hw = std::thread::hardware_concurrency();
#endif
    if (hw <= 2)
        mNumThreads = 0;
    else
        mNumThreads = static_cast<int>(hw) - 1;

    mWorkers.reserve(mNumThreads);
    for (int i = 0; i < mNumThreads; ++i)
    {
        try
        {
            mWorkers.emplace_back(&ThreadPool::WorkerLoop, this);
        }
        catch (const std::system_error&)
        {
            // Keep the workers the OS allowed. Zero workers runs inline.
            mNumThreads = static_cast<int>(mWorkers.size());
            break;
        }
    }

    SDL_Log("ThreadPool: started with %d worker thread(s) (hardware_concurrency=%u)",
            mNumThreads, hw);
}

ThreadPool::~ThreadPool()
{
    {
        std::unique_lock<std::mutex> lk(mMtx);
        mStop = true;
    }
    mCv.notify_all();
    for (auto& w : mWorkers)
    {
        if (w.joinable()) w.join();
    }
}

void ThreadPool::Submit(std::function<void()> task)
{
    // No workers? Run inline so callers can rely on the task actually
    // executing (e.g. async save fallback on a 1-core box).
    if (mNumThreads == 0)
    {
        task();
        return;
    }

    {
        std::unique_lock<std::mutex> lk(mMtx);
        mQueue.push(std::move(task));
    }
    mCv.notify_one();
}

void ThreadPool::WorkerLoop()
{
    inWorker = true;
    while (true)
    {
        std::function<void()> task;
        {
            std::unique_lock<std::mutex> lk(mMtx);
            mCv.wait(lk, [this]() { return mStop || !mQueue.empty(); });
            if (mStop && mQueue.empty()) return;
            task = std::move(mQueue.front());
            mQueue.pop();
        }
        // Fire-and-forget jobs have no waiting caller to catch exceptions.
        try { task(); }
        catch (const std::exception& e) { SDL_Log("Background task: %s", e.what()); }
        catch (...) { SDL_Log("Unknown exception in background task"); }
    }
}
