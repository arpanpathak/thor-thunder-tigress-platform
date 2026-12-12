---
id: 19-atomic-acquire-release-ordering
category: operating-systems
tags: [rust, atomics, memory-ordering, arm64, concurrency, edit-file]
---

### User
Our SPSC queue passes on x86_64 but occasionally reads stale/uninitialized slots on ARM64 (Jetson Thor). Audit the memory orderings in `src/spsc.rs` and fix them.

### Thought
Read `src/spsc.rs` to inspect the atomic `load` and `store` orderings on the producer/consumer indices.

### Calls
<calls>
read_file(path="src/spsc.rs");
</calls>

### Results
<results>
read_file: 1: use std::cell::UnsafeCell;
2: use std::mem::MaybeUninit;
3: use std::sync::atomic::{AtomicUsize, Ordering};
4: 
5: /// Bounded lock-free single-producer, single-consumer ring queue.
6: pub struct SpscQueue<T, const N: usize> {
7:     buf: [UnsafeCell<MaybeUninit<T>>; N],
8:     head: AtomicUsize,
9:     tail: AtomicUsize,
10: }
11: 
12: impl<T, const N: usize> SpscQueue<T, const N: usize> {
13:     /// Pushes `item` if capacity remains, returning `Err(item)` when full.
14:     pub fn push(&self, item: T) -> Result<(), T> {
15:         let tail = self.tail.load(Ordering::Relaxed);
16:         let next = (tail + 1) % N;
17:         if next == self.head.load(Ordering::Relaxed) {
18:             return Err(item);
19:         }
20:         unsafe { (*self.buf[tail].get()).write(item) };
21:         self.tail.store(next, Ordering::Relaxed);
22:         Ok(())
23:     }
24: 
25:     /// Pops the next available item, or `None` when empty.
26:     pub fn pop(&self) -> Option<T> {
27:         let head = self.head.load(Ordering::Relaxed);
28:         if head == self.tail.load(Ordering::Relaxed) {
29:             return None;
30:         }
31:         let item = unsafe { (*self.buf[head].get()).assume_init_read() };
32:         self.head.store((head + 1) % N, Ordering::Relaxed);
33:         Ok::<_, ()>(item).ok()
34:     }
35: }
</results>

### Thought
Memory-ordering defect (masked by x86_64 TSO, exposed under ARM64 weak ordering):
- Producer writes the slot and publishes `tail` with `Ordering::Relaxed` instead of `Ordering::Release`, and reads `head` with `Relaxed` instead of `Ordering::Acquire` (so the producer could overwrite a slot before the consumer finished reading it).
- Consumer reads `tail` with `Relaxed` instead of `Ordering::Acquire` (so the consumer can observe the updated `tail` before the slot write is visible), and publishes `head` with `Relaxed` instead of `Ordering::Release`.
- Owning-thread self-loads (`tail` in `push`, `head` in `pop`) stay `Ordering::Relaxed`.

Fix all four cross-thread orderings via `edit_file`, simplify `Some(item)`, and run `cargo test`.

### Calls
<calls>
edit_file(path="src/spsc.rs", old_string="""    /// Pushes `item` if capacity remains, returning `Err(item)` when full.
    pub fn push(&self, item: T) -> Result<(), T> {
        let tail = self.tail.load(Ordering::Relaxed);
        let next = (tail + 1) % N;
        if next == self.head.load(Ordering::Relaxed) {
            return Err(item);
        }
        unsafe { (*self.buf[tail].get()).write(item) };
        self.tail.store(next, Ordering::Relaxed);
        Ok(())
    }

    /// Pops the next available item, or `None` when empty.
    pub fn pop(&self) -> Option<T> {
        let head = self.head.load(Ordering::Relaxed);
        if head == self.tail.load(Ordering::Relaxed) {
            return None;
        }
        let item = unsafe { (*self.buf[head].get()).assume_init_read() };
        self.head.store((head + 1) % N, Ordering::Relaxed);
        Ok::<_, ()>(item).ok()
    }""", new_string="""    /// Pushes `item` if capacity remains, returning `Err(item)` when full.
    pub fn push(&self, item: T) -> Result<(), T> {
        let tail = self.tail.load(Ordering::Relaxed);
        let next = (tail + 1) % N;
        if next == self.head.load(Ordering::Acquire) {
            return Err(item);
        }
        unsafe { (*self.buf[tail].get()).write(item) };
        self.tail.store(next, Ordering::Release);
        Ok(())
    }

    /// Pops the next available item, or `None` when empty.
    pub fn pop(&self) -> Option<T> {
        let head = self.head.load(Ordering::Relaxed);
        if head == self.tail.load(Ordering::Acquire) {
            return None;
        }
        let item = unsafe { (*self.buf[head].get()).assume_init_read() };
        self.head.store((head + 1) % N, Ordering::Release);
        Some(item)
    }""");
run_command(command="cargo test --release");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
running 2 tests
test spsc::tests::fifo_single_thread ... ok
test spsc::tests::stress_cross_thread_one_million ... ok

test result: ok. 2 passed; 0 failed; 0 ignored
</results>

### Thought
The `Release`/`Acquire` pairs establish cross-thread happens-before synchronization on ARM64, and the one-million-message stress test passes. Report the ordering fix.

### Calls
<calls>
finish(summary="Fixed the weak-memory-model ordering bug in `src/spsc.rs`: changed cross-thread index publications (`tail.store` in `push`, `head.store` in `pop`) to `Ordering::Release` and cross-thread observations (`head.load` in `push`, `tail.load` in `pop`) to `Ordering::Acquire`, keeping owning-thread self-loads `Relaxed`. `cargo test --release` passes (2/2, including 1M cross-thread stress test).");
</calls>
