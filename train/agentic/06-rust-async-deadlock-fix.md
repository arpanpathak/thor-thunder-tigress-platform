---
id: 06-rust-async-deadlock-fix
category: debug-loop
tags: [rust, tokio, async, concurrency, deadlock, edit-file]
---

### User
`cargo test` hangs on `cache::tests::concurrent_refresh` and `cargo clippy` warns about a mutex guard held across await. Fix it cleanly.

### Thought
Read `src/cache.rs` and run `cargo clippy --tests` to see the exact lock scope and warning.

### Calls
<calls>
read_file(path="src/cache.rs");
run_command(command="cargo clippy --tests");
</calls>

### Results
<results>
read_file: 1: use std::collections::HashMap;
2: use std::sync::{Arc, Mutex};
3: 
4: /// Async cache that refreshes missing keys via a fetcher closure.
5: #[derive(Clone, Default)]
6: pub struct AsyncCache {
7:     inner: Arc<Mutex<HashMap<String, String>>>,
8: }
9: 
10: impl AsyncCache {
11:     /// Returns the cached value for `key`, or fetches and stores it.
12:     pub async fn get_or_fetch<F, Fut>(&self, key: &str, fetch: F) -> String
13:     where
14:         F: FnOnce(String) -> Fut,
15:         Fut: std::future::Future<Output = String>,
16:     {
17:         let mut guard = self.inner.lock().unwrap_or_else(|e| e.into_inner());
18:         if let Some(val) = guard.get(key) {
19:             return val.clone();
20:         }
21:         let fresh = fetch(key.to_string()).await;
22:         guard.insert(key.to_string(), fresh.clone());
23:         fresh
24:     }
25: }

run_command: exit 0
warning: this `MutexGuard` is held across an `await` point
  --> src/cache.rs:17:13
   |
17 |         let mut guard = self.inner.lock().unwrap_or_else(|e| e.into_inner());
   |             ^^^^^^^^^
   |
note: these are all the `await` points this lock is held through
  --> src/cache.rs:21:44
   |
21 |         let fresh = fetch(key.to_string()).await;
   |                                            ^^^^^
</results>

### Thought
Holding `std::sync::MutexGuard` across `fetch(...).await` blocks the Tokio worker thread and deadlocks when another task on the same runtime tries to lock `self.inner`. Split lock acquisition into two short synchronous helpers (`get_cached` and `insert_cached`) so the guard is always dropped before `.await`.

### Calls
<calls>
edit_file(path="src/cache.rs", old_string="""    /// Returns the cached value for `key`, or fetches and stores it.
    pub async fn get_or_fetch<F, Fut>(&self, key: &str, fetch: F) -> String
    where
        F: FnOnce(String) -> Fut,
        Fut: std::future::Future<Output = String>,
    {
        let mut guard = self.inner.lock().unwrap_or_else(|e| e.into_inner());
        if let Some(val) = guard.get(key) {
            return val.clone();
        }
        let fresh = fetch(key.to_string()).await;
        guard.insert(key.to_string(), fresh.clone());
        fresh
    }""", new_string="""    /// Returns the cached value for `key`, or fetches and stores it.
    pub async fn get_or_fetch<F, Fut>(&self, key: &str, fetch: F) -> String
    where
        F: FnOnce(String) -> Fut,
        Fut: std::future::Future<Output = String>,
    {
        if let Some(val) = self.get_cached(key) {
            return val;
        }
        let fresh = fetch(key.to_string()).await;
        self.insert_cached(key.to_string(), fresh.clone());
        fresh
    }

    fn get_cached(&self, key: &str) -> Option<String> {
        let guard = self.inner.lock().unwrap_or_else(|e| e.into_inner());
        guard.get(key).cloned()
    }

    fn insert_cached(&self, key: String, value: String) {
        let mut guard = self.inner.lock().unwrap_or_else(|e| e.into_inner());
        guard.insert(key, value);
    }""");
run_command(command="cargo test && cargo clippy --all-targets -- -D warnings");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
running 3 tests
test cache::tests::returns_cached_hit ... ok
test cache::tests::fetches_on_miss ... ok
test cache::tests::concurrent_refresh ... ok

test result: ok. 3 passed; 0 failed; 0 ignored
Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.35s
</results>

### Thought
Both `concurrent_refresh` and `cargo clippy --all-targets -- -D warnings` pass. Summarize the lock-scoping change and test results.

### Calls
<calls>
finish(summary="Fixed the async deadlock in `src/cache.rs` by moving lock acquisition into short synchronous helpers (`get_cached`, `insert_cached`) so the `MutexGuard` is dropped before `fetch(...).await`. `cargo test` (3/3, including `concurrent_refresh`) and `cargo clippy --all-targets -- -D warnings` pass.");
</calls>
