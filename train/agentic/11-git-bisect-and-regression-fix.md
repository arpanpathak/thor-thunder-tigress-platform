---
id: 11-git-bisect-and-regression-fix
category: debug-loop
tags: [git, debugging, regression, rust, edit-file]
---

### User
`chunk_lines` started dropping the last line after a recent commit. Find the regression in git history and fix it.

### Thought
Run `cargo test` and inspect the recent git log for `src/chunk.rs` to pinpoint the regression commit.

### Calls
<calls>
run_command(command="cargo test && git log -n 5 --oneline");
</calls>

### Results
<results>
run_command: exit 101
test chunk::tests::keeps_trailing_line ... FAILED
assertion `left == right` failed
  left: [["a", "b"]]
 right: [["a", "b"], ["c"]]
</results>

### Thought
`cargo test` exited non-zero, so the chained `git log` command did not execute. Check `git log -n 5 --oneline -- src/chunk.rs` and read `src/chunk.rs`.

### Calls
<calls>
run_command(command="git log -n 5 --oneline -- src/chunk.rs");
read_file(path="src/chunk.rs");
</calls>

### Results
<results>
run_command: exit 0
9f31c2a perf: avoid extra vec allocation in chunk_lines
4b10e81 feat: add chunk_lines helper

read_file: 1: /// Splits `lines` into chunks of at most `size` items.
2: #[must_use]
3: pub fn chunk_lines<'a>(lines: &[&'a str], size: usize) -> Vec<Vec<&'a str>> {
4:     if size == 0 {
5:         return Vec::new();
6:     }
7:     lines
8:         .chunks_exact(size)
9:         .map(<[&str]>::to_vec)
10:         .collect()
11: }
</results>

### Thought
Commit `9f31c2a` switched to `chunks_exact(size)`, which silently drops the trailing remainder (`["c"]`). Replace `chunks_exact` with `chunks(size)` via `edit_file` and re-run `cargo test`.

### Calls
<calls>
edit_file(path="src/chunk.rs", old_string="""    lines
        .chunks_exact(size)
        .map(<[&str]>::to_vec)
        .collect()""", new_string="""    lines
        .chunks(size)
        .map(<[&str]>::to_vec)
        .collect()""");
run_command(command="cargo test");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
running 3 tests
test chunk::tests::handles_zero_size ... ok
test chunk::tests::splits_even_chunks ... ok
test chunk::tests::keeps_trailing_line ... ok

test result: ok. 3 passed; 0 failed; 0 ignored
</results>

### Thought
Replacing `chunks_exact` with `chunks` resolved the trailing-element regression and all three tests pass. Report the commit hash and fix.

### Calls
<calls>
finish(summary="Found the regression in commit `9f31c2a`: `chunk_lines` in `src/chunk.rs` used `slice::chunks_exact(size)`, which drops any trailing partial chunk. Switched it to `slice::chunks(size)` via `edit_file`; `cargo test` now passes (3/3).");
</calls>
