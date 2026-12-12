---
id: 03-idiomatic-rust-refactor
category: idiomatic-rust
tags: [rust, refactor, low-complexity, thiserror, iterators, no-unwrap]
---

### User
Refactor `src/config.rs` to remove `unwrap()`, replace `String` errors with a typed error enum, and lower its cognitive complexity.

### Thought
Read `src/config.rs` and `Cargo.toml` first to see the current implementation and available crates.

### Calls
<calls>
read_file(path="src/config.rs");
read_file(path="Cargo.toml");
</calls>

### Results
<results>
read_file: 1: use std::collections::HashMap;
2: 
3: pub fn parse_ports(input: &str) -> Result<HashMap<String, u16>, String> {
4:     let mut map = HashMap::new();
5:     let lines: Vec<&str> = input.lines().collect();
6:     for i in 0..lines.len() {
7:         let line = lines[i].trim();
8:         if !line.is_empty() {
9:             if !line.starts_with('#') {
10:                 let parts: Vec<&str> = line.split('=').collect();
11:                 if parts.len() == 2 {
12:                     let name = parts[0].trim().to_string();
13:                     if !name.is_empty() {
14:                         let port: u16 = parts[1].trim().parse().unwrap();
15:                         if port > 0 {
16:                             map.insert(name, port);
17:                         } else {
18:                             return Err(format!("zero port on line {}", i + 1));
19:                         }
20:                     } else {
21:                         return Err(format!("empty name on line {}", i + 1));
22:                     }
23:                 } else {
24:                     return Err(format!("bad syntax on line {}", i + 1));
25:                 }
26:             }
27:         }
28:     }
29:     Ok(map)
30: }

read_file: 1: [package]
2: name = "port-cfg"
3: version = "0.1.0"
4: edition = "2024"
5: 
6: [dependencies]
7: thiserror = "2"
</results>

### Thought
`thiserror` is already in `Cargo.toml`. Extract `parse_line(line_no, raw)` with early returns to flatten the 6-level nesting into linear checks, define `ConfigError` with `thiserror::Error`, use `.lines().enumerate()` instead of an index loop, and propagate `ParseIntError` without `unwrap()`.

### Calls
<calls>
edit_file(path="src/config.rs", old_string="""use std::collections::HashMap;

pub fn parse_ports(input: &str) -> Result<HashMap<String, u16>, String> {
    let mut map = HashMap::new();
    let lines: Vec<&str> = input.lines().collect();
    for i in 0..lines.len() {
        let line = lines[i].trim();
        if !line.is_empty() {
            if !line.starts_with('#') {
                let parts: Vec<&str> = line.split('=').collect();
                if parts.len() == 2 {
                    let name = parts[0].trim().to_string();
                    if !name.is_empty() {
                        let port: u16 = parts[1].trim().parse().unwrap();
                        if port > 0 {
                            map.insert(name, port);
                        } else {
                            return Err(format!("zero port on line {}", i + 1));
                        }
                    } else {
                        return Err(format!("empty name on line {}", i + 1));
                    }
                } else {
                    return Err(format!("bad syntax on line {}", i + 1));
                }
            }
        }
    }
    Ok(map)
}""", new_string="""use std::collections::HashMap;
use std::num::ParseIntError;
use thiserror::Error;

/// Errors returned when parsing a `name = port` configuration.
#[derive(Debug, Error, PartialEq, Eq)]
pub enum ConfigError {
    /// Line did not contain a single `name = port` assignment.
    #[error("bad syntax on line {line}")]
    BadSyntax { line: usize },
    /// Service name before `=` was blank.
    #[error("empty name on line {line}")]
    EmptyName { line: usize },
    /// Port number failed to parse as `u16`.
    #[error("invalid port on line {line}: {source}")]
    InvalidPort { line: usize, source: ParseIntError },
    /// Port number was zero.
    #[error("zero port on line {line}")]
    ZeroPort { line: usize },
}

/// Parses `name = port` lines into a map, skipping blanks and `#` comments.
pub fn parse_ports(input: &str) -> Result<HashMap<String, u16>, ConfigError> {
    input
        .lines()
        .enumerate()
        .filter_map(|(idx, raw)| parse_entry(idx + 1, raw).transpose())
        .collect()
}

fn parse_entry(line: usize, raw: &str) -> Result<Option<(String, u16)>, ConfigError> {
    let trimmed = raw.trim();
    if trimmed.is_empty() || trimmed.starts_with('#') {
        return Ok(None);
    }

    let Some((raw_name, raw_port)) = trimmed.split_once('=') else {
        return Err(ConfigError::BadSyntax { line });
    };
    if raw_port.contains('=') {
        return Err(ConfigError::BadSyntax { line });
    }

    let name = raw_name.trim();
    if name.is_empty() {
        return Err(ConfigError::EmptyName { line });
    }

    let port: u16 = raw_port
        .trim()
        .parse()
        .map_err(|source| ConfigError::InvalidPort { line, source })?;
    if port == 0 {
        return Err(ConfigError::ZeroPort { line });
    }

    Ok(Some((name.to_string(), port)))
}""");
run_command(command="cargo test && cargo clippy --all-targets -- -D warnings");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
running 5 tests
test config::tests::parses_valid_entries ... ok
test config::tests::skips_blanks_and_comments ... ok
test config::tests::rejects_bad_syntax ... ok
test config::tests::rejects_zero_port ... ok
test config::tests::rejects_invalid_port ... ok

test result: ok. 5 passed; 0 failed; 0 ignored
Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.42s
</results>

### Thought
All tests and clippy checks pass cleanly with `-D warnings`. Summarize the refactor and finish.

### Calls
<calls>
finish(summary="Refactored `src/config.rs`: added typed `ConfigError` with `thiserror`, removed `unwrap()`, replaced the index loop with `.lines().enumerate().filter_map(...).collect()`, and flattened parsing into a small `parse_entry` helper with early returns. `cargo test` (5/5) and `cargo clippy --all-targets -- -D warnings` pass.");
</calls>
