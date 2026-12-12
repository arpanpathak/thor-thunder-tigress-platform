---
id: 02-rust-debug-loop
category: debug-loop
tags: [rust, debugging, cargo-test, minimal-edit, low-complexity]
---

### User
`cargo test` is failing in `src/ring.rs` with a borrow error and a failing wrap-around test. Fix both.

### Thought
Read `src/ring.rs` and run `cargo test` to see the exact compiler and test errors before editing anything.

### Calls
<calls>
read_file(path="src/ring.rs");
run_command(command="cargo test");
</calls>

### Results
<results>
read_file: 1: /// Fixed-capacity ring buffer that overwrites the oldest entry when full.
2: pub struct Ring<T> {
3:     buf: Vec<T>,
4:     cap: usize,
5:     head: usize,
6: }
7: 
8: impl<T> Ring<T> {
9:     /// Creates an empty ring buffer with capacity `cap`.
10:     #[must_use]
11:     pub fn with_capacity(cap: usize) -> Self {
12:         Self {
13:             buf: Vec::with_capacity(cap),
14:             cap,
15:             head: 0,
16:         }
17:     }
18: 
19:     /// Pushes `item`, returning the displaced oldest item if full.
20:     pub fn push(&mut self, item: T) -> Option<T> {
21:         if self.cap == 0 {
22:             return Some(item);
23:         }
24:         if self.buf.len() < self.cap {
25:             self.buf.push(item);
26:             return None;
27:         }
28:         let slot = &mut self.buf[self.head];
29:         self.head = (self.head + 1) % self.cap;
30:         Some(std::mem::replace(slot, item))
31:     }
32: 
33:     /// Iterates items from oldest to newest.
34:     pub fn iter(&self) -> impl Iterator<Item = &T> {
35:         let (left, right) = self.buf.split_at(self.head);
36:         left.iter().chain(right.iter())
37:     }
38: }

run_command: exit 101
error[E0506]: cannot assign to `self.head` because it is borrowed
  --> src/ring.rs:29:9
   |
28 |         let slot = &mut self.buf[self.head];
   |                    ------------------------ `self.buf` is borrowed here
29 |         self.head = (self.head + 1) % self.cap;
   |         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ assignment to `self.head` occurs here
30 |         Some(std::mem::replace(slot, item))
   |                                ---- borrow later used here
</results>

### Thought
Two clear bugs:
1. In `push`, `std::mem::replace(&mut self.buf[self.head], item)` must happen before advancing `self.head` (or advance `self.head` after `replace`), avoiding simultaneous borrow and assignment.
2. In `iter`, `split_at(self.head)` puts older items in `right` (`self.head..`) and newer wrapped items in `left` (`0..self.head`), so chaining `left` then `right` yields the wrong order. It should be `right.iter().chain(left.iter())`.

Apply both minimal edits and re-run `cargo test`.

### Calls
<calls>
edit_file(path="src/ring.rs", old_string="""        let slot = &mut self.buf[self.head];
        self.head = (self.head + 1) % self.cap;
        Some(std::mem::replace(slot, item))""", new_string="""        let replaced = std::mem::replace(&mut self.buf[self.head], item);
        self.head = (self.head + 1) % self.cap;
        Some(replaced)""");
edit_file(path="src/ring.rs", old_string="""    pub fn iter(&self) -> impl Iterator<Item = &T> {
        let (left, right) = self.buf.split_at(self.head);
        left.iter().chain(right.iter())
    }""", new_string="""    pub fn iter(&self) -> impl Iterator<Item = &T> {
        let (wrapped, oldest) = self.buf.split_at(self.head);
        oldest.iter().chain(wrapped.iter())
    }""");
run_command(command="cargo test");
</calls>

### Results
<results>
edit_file: ok
edit_file: ok
run_command: exit 0
running 4 tests
test ring::tests::empty_and_zero_cap ... ok
test ring::tests::fills_without_overwrite ... ok
test ring::tests::overwrites_oldest_and_preserves_order ... ok
test ring::tests::multiple_wraps ... ok

test result: ok. 4 passed; 0 failed; 0 ignored
</results>

### Thought
All four unit tests pass with zero compiler warnings. Report the borrow-checker and slice-ordering fixes via finish.

### Calls
<calls>
finish(summary="Fixed both issues in `src/ring.rs`: replaced `&mut self.buf[self.head]` before advancing `self.head` to clear `E0506`, and swapped the `split_at` slice order in `Ring::iter` to `oldest.iter().chain(wrapped.iter())`. `cargo test` passes (4/4).");
</calls>
