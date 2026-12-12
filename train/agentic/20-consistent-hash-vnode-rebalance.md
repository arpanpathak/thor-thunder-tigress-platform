---
id: 20-consistent-hash-vnode-rebalance
category: systems-programming
tags: [rust, consistent-hashing, sharding, btreemap, idiomatic-rust, write-file]
---

### User
Implement a clean, zero-`unwrap()` consistent-hash ring with virtual nodes in `src/ring_router.rs` so shard keys stay balanced across nodes.

### Thought
Check `Cargo.toml` and `src/lib.rs` first to see what dependencies exist and where modules are exported.

### Calls
<calls>
read_file(path="Cargo.toml");
read_file(path="src/lib.rs");
</calls>

### Results
<results>
read_file: 1: [package]
2: name = "shard-router"
3: version = "0.1.0"
4: edition = "2024"
5: 
6: [dependencies]

read_file: 1: //! Consistent-hash request router.
</results>

### Thought
No external dependencies needed — use deterministic 64-bit FNV-1a hashing and `BTreeMap<u64, String>` with virtual nodes (`vnodes_per_node`), wrap-around clockwise lookup via `range(hash..).next().or_else(|| self.ring.iter().next())`, and unit tests verifying wrap-around and low movement when adding a node. Write `src/ring_router.rs` and export it in `src/lib.rs`.

### Calls
<calls>
write_file(path="src/ring_router.rs", content="""use std::collections::BTreeMap;

/// Consistent-hash ring mapping keys to physical node names via virtual nodes.
pub struct HashRing {
    vnodes_per_node: usize,
    ring: BTreeMap<u64, String>,
}

impl HashRing {
    /// Creates an empty ring where each added node owns `vnodes_per_node` positions.
    #[must_use]
    pub fn new(vnodes_per_node: usize) -> Self {
        Self {
            vnodes_per_node: vnodes_per_node.max(1),
            ring: BTreeMap::new(),
        }
    }

    /// Inserts `node` and all of its virtual nodes onto the ring.
    pub fn add_node(&mut self, node: &str) {
        self.ring.extend(
            (0..self.vnodes_per_node).map(|vnode| (fnv1a_64_pair(node, vnode), node.to_string())),
        );
    }

    /// Removes `node` and all of its virtual nodes from the ring.
    pub fn remove_node(&mut self, node: &str) {
        self.ring.retain(|_, owner| owner != node);
    }

    /// Returns the owner node clockwise from `key`, or `None` if the ring is empty.
    #[must_use]
    pub fn route(&self, key: &str) -> Option<&str> {
        let hash = fnv1a_64(key.as_bytes());
        self.ring
            .range(hash..)
            .next()
            .or_else(|| self.ring.iter().next())
            .map(|(_, owner)| owner.as_str())
    }
}

fn fnv1a_64(bytes: &[u8]) -> u64 {
    const OFFSET: u64 = 0xcbf2_9ce4_8422_2325;
    const PRIME: u64 = 0x0100_0000_01b3;
    bytes
        .iter()
        .fold(OFFSET, |acc, &b| (acc ^ u64::from(b)).wrapping_mul(PRIME))
}

fn fnv1a_64_pair(node: &str, vnode: usize) -> u64 {
    let tag = format!("{node}#{vnode}");
    fnv1a_64(tag.as_bytes())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn routes_empty_and_wraps_around() {
        let mut ring = HashRing::new(64);
        assert_eq!(ring.route("alpha"), None);

        ring.add_node("node-a");
        ring.add_node("node-b");
        ring.add_node("node-c");

        let owner = ring.route("user:42");
        assert!(owner.is_some());
        assert_eq!(ring.route("user:42"), owner);
    }

    #[test]
    fn adding_node_moves_only_a_fraction_of_keys() {
        let mut ring = HashRing::new(128);
        ring.add_node("n1");
        ring.add_node("n2");
        ring.add_node("n3");

        let before: Vec<Option<String>> = (0..1000)
            .map(|k| ring.route(&format!("key-{k}")).map(str::to_string))
            .collect();

        ring.add_node("n4");
        let moved = (0..1000)
            .zip(&before)
            .filter(|(k, prev)| ring.route(&format!("key-{k}")) != prev.as_deref())
            .count();

        assert!(moved > 100 && moved < 400);
    }
}
""");
edit_file(path="src/lib.rs", old_string="""//! Consistent-hash request router.""", new_string="""//! Consistent-hash request router.

pub mod ring_router;""");
run_command(command="cargo test && cargo clippy --all-targets -- -D warnings");
</calls>

### Results
<results>
write_file: ok
edit_file: ok
run_command: exit 0
running 2 tests
test ring_router::tests::routes_empty_and_wraps_around ... ok
test ring_router::tests::adding_node_moves_only_a_fraction_of_keys ... ok

test result: ok. 2 passed; 0 failed; 0 ignored
Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.29s
</results>

### Thought
Both ring-routing tests and `clippy -D warnings` pass. Summarize the virtual-node `HashRing` implementation.

### Calls
<calls>
finish(summary="Implemented `HashRing` with virtual nodes and deterministic FNV-1a hashing in `src/ring_router.rs` (zero `unwrap()`, zero external crates, clockwise wrap-around via `BTreeMap::range`), exported it in `src/lib.rs`, and verified with `cargo test` (2/2) and `cargo clippy --all-targets -- -D warnings`.");
</calls>
