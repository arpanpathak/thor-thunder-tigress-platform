---
id: 13-cpp-asan-use-after-free
category: debug-loop
tags: [cpp, asan, memory-safety, debugging, edit-file]
---

### User
`ctest` crashes with a segfault in `event_bus_test`. Find the memory bug and fix it.

### Thought
Run the ASan build/test target first to get the exact fault address and stack trace.

### Calls
<calls>
run_command(command="cmake --build build && ctest --test-dir build --output-on-failure");
</calls>

### Results
<results>
run_command: exit 8
1/1 Test #1: event_bus_test ...................***Failed    0.12 sec
==9184==ERROR: AddressSanitizer: heap-use-after-free on address 0x604000000050
READ of size 4 at 0x604000000050 thread T0
    #0 EventBus::publish(int) src/event_bus.cpp:24
    #1 main tests/event_bus_test.cpp:19
freed by thread T0 here:
    #1 std::vector<Handler>::push_back(...)
    #2 EventBus::subscribe(...) src/event_bus.cpp:14
</results>

### Thought
ASan pinpoints the bug: a handler calls `subscribe()` during `publish()`, which calls `std::vector::push_back()` and reallocates `handlers_`, invalidating the iterator/reference in `publish()`. Read `src/event_bus.cpp` to confirm.

### Calls
<calls>
read_file(path="src/event_bus.cpp");
</calls>

### Results
<results>
read_file: 1: #include "event_bus.hpp"
2: 
3: void EventBus::subscribe(Handler fn) {
4:     handlers_.push_back(std::move(fn));
5: }
6: 
7: void EventBus::publish(int event) {
8:     for (const auto& fn : handlers_) {
9:         fn(event);
10:     }
11: }
</results>

### Thought
Snapshot `handlers_` (or iterate over a local copy `const auto snapshot = handlers_;`) before invoking callbacks so re-entrant `subscribe()` calls never invalidate the active loop. Apply the minimal `edit_file` and re-run `ctest`.

### Calls
<calls>
edit_file(path="src/event_bus.cpp", old_string="""void EventBus::publish(int event) {
    for (const auto& fn : handlers_) {
        fn(event);
    }
}""", new_string="""void EventBus::publish(int event) {
    const auto snapshot = handlers_;
    for (const auto& fn : snapshot) {
        fn(event);
    }
}""");
run_command(command="cmake --build build && ctest --test-dir build --output-on-failure");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
1/1 Test #1: event_bus_test ...................   Passed    0.04 sec
100% tests passed, 0 tests failed out of 1
</results>

### Thought
AddressSanitizer reports zero errors and `event_bus_test` passes. Summarize the root cause and snapshot fix.

### Calls
<calls>
finish(summary="Fixed the ASan `heap-use-after-free` in `src/event_bus.cpp`: re-entrant `subscribe()` calls inside `publish()` reallocated `handlers_` while iterating. Snapshotted `handlers_` into a local copy before invoking callbacks; `cmake --build build && ctest` now passes cleanly under ASan.");
</calls>
