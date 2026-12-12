---
id: 28-cpp20-jthread-stop-token
category: cpp-concurrency
tags: [cpp, cpp20, jthread, stop-token, raii, edit-file, svg-diagram]
---

### User
Refactor `Worker` in `include/worker.hpp` from raw `std::thread` + `std::atomic<bool>` to C++20 `std::jthread` and `std::stop_token` so destruction always joins cleanly without polling.

### Thought
Read `include/worker.hpp` first to inspect the current thread lifecycle and shutdown logic.

### Calls
<calls>
read_file(path="include/worker.hpp");
</calls>

### Results
<results>
read_file: 1: #pragma once
2: #include <atomic>
3: #include <chrono>
4: #include <functional>
5: #include <thread>
6: 
7: class Worker {
8: public:
9:     explicit Worker(std::function<void()> tick)
10:         : thread_([this, fn = std::move(tick)] {
11:               while (running_.load(std::memory_order_relaxed)) {
12:                   fn();
13:                   std::this_thread::sleep_for(std::chrono::milliseconds(50));
14:               }
15:           }) {}
16: 
17:     ~Worker() {
18:         running_.store(false, std::memory_order_relaxed);
19:         if (thread_.joinable()) {
20:             thread_.join();
21:         }
22:     }
23: 
24: private:
25:     std::atomic<bool> running_{true};
26:     std::thread thread_;
27: };
</results>

### Thought
`std::this_thread::sleep_for(50ms)` delays shutdown by up to 50 ms even after `running_` flips false, and `std::thread` requires manual `join()` in `~Worker()`. Use `std::jthread` with `std::stop_token` and `std::condition_variable_any::wait_for(lock, token, 50ms, ...)` so destruction immediately requests stop, wakes the sleeping worker in microseconds, and auto-joins via RAII. Edit `include/worker.hpp` and run `ctest`.

### Calls
<calls>
edit_file(path="include/worker.hpp", old_string="""#pragma once
#include <atomic>
#include <chrono>
#include <functional>
#include <thread>

class Worker {
public:
    explicit Worker(std::function<void()> tick)
        : thread_([this, fn = std::move(tick)] {
              while (running_.load(std::memory_order_relaxed)) {
                  fn();
                  std::this_thread::sleep_for(std::chrono::milliseconds(50));
              }
          }) {}

    ~Worker() {
        running_.store(false, std::memory_order_relaxed);
        if (thread_.joinable()) {
            thread_.join();
        }
    }

private:
    std::atomic<bool> running_{true};
    std::thread thread_;
};""", new_string="""#pragma once
#include <chrono>
#include <condition_variable>
#include <functional>
#include <mutex>
#include <stop_token>
#include <thread>

class Worker {
public:
    explicit Worker(std::function<void()> tick)
        : thread_([this, fn = std::move(tick)](std::stop_token token) {
              std::unique_lock lock(mu_);
              while (!token.stop_requested()) {
                  lock.unlock();
                  fn();
                  lock.lock();
                  cv_.wait_for(lock, token, std::chrono::milliseconds(50), [&] {
                      return token.stop_requested();
                  });
              }
          }) {}

private:
    std::mutex mu_;
    std::condition_variable_any cv_;
    std::jthread thread_;
};""");
run_command(command="cmake --build build && ctest --test-dir build --output-on-failure");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
1/1 Test #1: worker_shutdown_test .............   Passed    0.01 sec
</results>

### Thought
`worker_shutdown_test` passes in 10 ms, confirming immediate cooperative wakeup and RAII join on destruction. Present the refactor and an SVG lifecycle diagram.

### Calls
<calls>
finish(summary="""Refactored `include/worker.hpp` to C++20 `std::jthread` + `std::stop_token` + `std::condition_variable_any::wait_for`. Destruction now requests stop, wakes the sleeping thread immediately, and auto-joins via RAII (with `thread_` declared last so `mu_` and `cv_` outlive it). `ctest` passes in 0.01s.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 212" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-blu" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-amb" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#F9AB00" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="212" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">C++20 std::jthread Cooperative RAII Shutdown</text>

  <rect x="28" y="76" width="152" height="64" rx="12" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="104" y="103" text-anchor="middle" font-size="12.5" font-weight="600" fill="#174EA6">~Worker()</text>
  <text x="104" y="122" text-anchor="middle" font-size="11" fill="#1967D2">destroys thread_ 1st</text>
  <line x1="186" y1="108" x2="206" y2="108" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-blu)"/>

  <rect x="212" y="76" width="152" height="64" rx="12" fill="#FEF7E0" stroke="#F9AB00" stroke-width="1.5"/>
  <text x="288" y="103" text-anchor="middle" font-size="12.5" font-weight="600" fill="#B06000">request_stop()</text>
  <text x="288" y="122" text-anchor="middle" font-size="11" fill="#B06000">wakes wait_for()</text>
  <line x1="370" y1="108" x2="390" y2="108" stroke="#F9AB00" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-amb)"/>

  <rect x="396" y="76" width="152" height="64" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="472" y="103" text-anchor="middle" font-size="12.5" font-weight="600" fill="#137333">Loop Exits</text>
  <text x="472" y="122" text-anchor="middle" font-size="11" fill="#137333">auto join()</text>
  <line x1="554" y1="108" x2="574" y2="108" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>

  <rect x="580" y="76" width="152" height="64" rx="12" fill="#F1F5F9" stroke="#64748B" stroke-width="1.5"/>
  <text x="656" y="103" text-anchor="middle" font-size="12.5" font-weight="600" fill="#334155">mu_ / cv_</text>
  <text x="656" y="122" text-anchor="middle" font-size="11" fill="#64748B">destroyed last</text>
</svg>
```""");
</calls>
