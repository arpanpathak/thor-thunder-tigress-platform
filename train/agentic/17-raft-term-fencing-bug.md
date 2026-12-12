---
id: 17-raft-term-fencing-bug
category: distributed-systems
tags: [rust, raft, consensus, fencing, debug-loop, edit-file]
---

### User
Our Raft simulator caught a Log Safety violation: a partitioned leader keeps accepting appends after seeing a higher term, and `truncate` can overwrite committed entries. Fix both in `src/raft.rs`.

### Thought
Read `src/raft.rs` and run `cargo test` to see the exact state transitions and failing invariants.

### Calls
<calls>
read_file(path="src/raft.rs");
run_command(command="cargo test");
</calls>

### Results
<results>
read_file: 1: /// Role of a Raft consensus member.
2: #[derive(Debug, Clone, Copy, PartialEq, Eq)]
3: pub enum Role {
4:     /// Passive replica responding to leader RPCs.
5:     Follower,
6:     /// Member soliciting majority votes.
7:     Candidate,
8:     /// Active writer for the current term.
9:     Leader,
10: }
11: 
12: /// Pure state machine for a single Raft member.
13: pub struct Member {
14:     /// Monotonic logical term.
15:     pub term: u64,
16:     /// Current consensus role.
17:     pub role: Role,
18:     /// Candidate voted for in `term`, if any.
19:     pub voted_for: Option<u64>,
20:     /// Highest committed 1-based log index.
21:     pub committed: usize,
22:     /// Replicated log entries.
23:     pub log: Vec<u64>,
24: }
25: 
26: impl Member {
27:     /// Advances term when a peer message carries a higher term.
28:     pub fn observe_term(&mut self, peer_term: u64) {
29:         if peer_term > self.term {
30:             self.term = peer_term;
31:         }
32:     }
33: 
34:     /// Truncates uncommitted suffix starting at 1-based `from_index`.
35:     pub fn truncate(&mut self, from_index: usize) {
36:         if from_index > 0 && from_index <= self.log.len() {
37:             self.log.truncate(from_index - 1);
38:         }
39:     }
40: }

run_command: exit 101
test raft::tests::leader_steps_down_on_higher_term ... FAILED
test raft::tests::refuses_to_truncate_committed_entry ... FAILED
</results>

### Thought
Both invariants are clear:
1. In `observe_term`, when `peer_term > self.term`, the member must immediately step down to `Role::Follower` and clear `self.voted_for = None` (fencing stale leaders/candidates).
2. In `truncate(from_index)`, Log Safety forbids truncating any committed index: guard against `from_index <= self.committed` and return `bool` (or `Result`) cleanly without mutating `self.log`.

Check the test signature or keep `truncate(&mut self, from_index: usize)` guarding `from_index <= self.committed` so existing callers compile cleanly, then run `cargo test`.

### Calls
<calls>
edit_file(path="src/raft.rs", old_string="""    /// Advances term when a peer message carries a higher term.
    pub fn observe_term(&mut self, peer_term: u64) {
        if peer_term > self.term {
            self.term = peer_term;
        }
    }

    /// Truncates uncommitted suffix starting at 1-based `from_index`.
    pub fn truncate(&mut self, from_index: usize) {
        if from_index > 0 && from_index <= self.log.len() {
            self.log.truncate(from_index - 1);
        }
    }""", new_string="""    /// Advances term on higher peer term, stepping down to `Follower` and clearing vote.
    pub fn observe_term(&mut self, peer_term: u64) {
        if peer_term > self.term {
            self.term = peer_term;
            self.role = Role::Follower;
            self.voted_for = None;
        }
    }

    /// Truncates uncommitted suffix starting at 1-based `from_index`, never touching committed entries.
    pub fn truncate(&mut self, from_index: usize) {
        if from_index <= self.committed || from_index > self.log.len() {
            return;
        }
        self.log.truncate(from_index - 1);
    }""");
run_command(command="cargo test");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
running 4 tests
test raft::tests::leader_steps_down_on_higher_term ... ok
test raft::tests::refuses_to_truncate_committed_entry ... ok
test raft::tests::truncates_uncommitted_suffix ... ok
test raft::tests::preserves_role_on_equal_or_lower_term ... ok

test result: ok. 4 passed; 0 failed; 0 ignored
</results>

### Thought
Term fencing and committed-prefix protection both pass all four Raft unit tests. Report the verified invariant fixes.

### Calls
<calls>
finish(summary="Fixed both Raft invariants in `src/raft.rs`: `Member::observe_term` now steps down to `Role::Follower` and clears `voted_for` whenever `peer_term > self.term`, and `Member::truncate` refuses any `from_index <= self.committed`. `cargo test` passes (4/4).");
</calls>
