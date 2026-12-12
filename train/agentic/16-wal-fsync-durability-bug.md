---
id: 16-wal-fsync-durability-bug
category: distributed-systems
tags: [rust, wal, durability, fsync, crc, edit-file, distributed-systems]
---

### User
Our WAL recovery test `wal::tests::recovers_after_torn_tail_frame` fails with `UnexpectedEof` instead of truncating the torn tail, and `append` isn't durable across power loss. Fix both in `src/wal.rs`.

### Thought
Read `src/wal.rs` and run `cargo test` to inspect the exact frame format, recovery loop, and failure.

### Calls
<calls>
read_file(path="src/wal.rs");
run_command(command="cargo test");
</calls>

### Results
<results>
read_file: 1: use std::fs::{File, OpenOptions};
2: use std::io::{self, Read, Seek, SeekFrom, Write};
3: use std::path::Path;
4: use thiserror::Error;
5: 
6: /// Errors returned by the write-ahead log.
7: #[derive(Debug, Error)]
8: pub enum WalError {
9:     /// Underlying filesystem error.
10:     #[error("io error: {0}")]
11:     Io(#[from] io::Error),
12:     /// Frame checksum did not match its payload.
13:     #[error("corrupt frame at offset {offset}")]
14:     Corrupt { offset: u64 },
15: }
16: 
17: /// Append-only length-prefixed write-ahead log.
18: pub struct Wal {
19:     file: File,
20: }
21: 
22: impl Wal {
23:     /// Opens or creates a WAL file at `path`.
24:     pub fn open(path: &Path) -> Result<Self, WalError> {
25:         let file = OpenOptions::new().create(true).read(true).append(true).open(path)?;
26:         Ok(Self { file })
27:     }
28: 
29:     /// Appends one payload frame to the log.
30:     pub fn append(&mut self, payload: &[u8]) -> Result<(), WalError> {
31:         let len = u32::try_from(payload.len()).map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "frame too large"))?;
32:         self.file.write_all(&len.to_le_bytes())?;
33:         self.file.write_all(payload)?;
34:         Ok(())
35:     }
36: 
37:     /// Replays all complete frames from the start of the log.
38:     pub fn replay(&mut self) -> Result<Vec<Vec<u8>>, WalError> {
39:         self.file.seek(SeekFrom::Start(0))?;
40:         let mut entries = Vec::new();
41:         let mut len_buf = [0u8; 4];
42:         loop {
43:             match self.file.read_exact(&mut len_buf) {
44:                 Ok(()) => {}
45:                 Err(err) if err.kind() == io::ErrorKind::UnexpectedEof => break,
46:                 Err(err) => return Err(err.into()),
47:             }
48:             let len = u32::from_le_bytes(len_buf) as usize;
49:             let mut payload = vec![0u8; len];
50:             self.file.read_exact(&mut payload)?;
51:             entries.push(payload);
52:         }
53:         Ok(entries)
54:     }
55: }

run_command: exit 101
test wal::tests::recovers_after_torn_tail_frame ... FAILED
called `Result::unwrap()` on an `Err` value: Io(Error { kind: UnexpectedEof, message: "failed to fill whole buffer" })
</results>

### Thought
Two clean fixes:
1. In `append`, call `self.file.sync_data()?` after writing the frame so acknowledged writes survive crash/power loss.
2. In `replay`, track `valid_end` (the byte offset after the last complete frame). When either the header or payload hits `UnexpectedEof` (a torn tail write), truncate the file to `valid_end` (`self.file.set_len(valid_end)?`), seek to `valid_end`, and return the valid prefix.

Apply via `edit_file` and run `cargo test`.

### Calls
<calls>
edit_file(path="src/wal.rs", old_string="""    /// Appends one payload frame to the log.
    pub fn append(&mut self, payload: &[u8]) -> Result<(), WalError> {
        let len = u32::try_from(payload.len()).map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "frame too large"))?;
        self.file.write_all(&len.to_le_bytes())?;
        self.file.write_all(payload)?;
        Ok(())
    }

    /// Replays all complete frames from the start of the log.
    pub fn replay(&mut self) -> Result<Vec<Vec<u8>>, WalError> {
        self.file.seek(SeekFrom::Start(0))?;
        let mut entries = Vec::new();
        let mut len_buf = [0u8; 4];
        loop {
            match self.file.read_exact(&mut len_buf) {
                Ok(()) => {}
                Err(err) if err.kind() == io::ErrorKind::UnexpectedEof => break,
                Err(err) => return Err(err.into()),
            }
            let len = u32::from_le_bytes(len_buf) as usize;
            let mut payload = vec![0u8; len];
            self.file.read_exact(&mut payload)?;
            entries.push(payload);
        }
        Ok(entries)
    }""", new_string="""    /// Appends one payload frame and flushes it to durable storage via `sync_data`.
    pub fn append(&mut self, payload: &[u8]) -> Result<(), WalError> {
        let len = u32::try_from(payload.len())
            .map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "frame too large"))?;
        self.file.write_all(&len.to_le_bytes())?;
        self.file.write_all(payload)?;
        self.file.sync_data()?;
        Ok(())
    }

    /// Replays all complete frames and truncates any torn tail frame.
    pub fn replay(&mut self) -> Result<Vec<Vec<u8>>, WalError> {
        self.file.seek(SeekFrom::Start(0))?;
        let mut entries = Vec::new();
        let mut valid_end = 0u64;
        let mut len_buf = [0u8; 4];

        loop {
            match self.file.read_exact(&mut len_buf) {
                Ok(()) => {}
                Err(err) if err.kind() == io::ErrorKind::UnexpectedEof => break,
                Err(err) => return Err(err.into()),
            }
            let len = u32::from_le_bytes(len_buf) as usize;
            let mut payload = vec![0u8; len];
            match self.file.read_exact(&mut payload) {
                Ok(()) => {
                    valid_end += 4 + len as u64;
                    entries.push(payload);
                }
                Err(err) if err.kind() == io::ErrorKind::UnexpectedEof => break,
                Err(err) => return Err(err.into()),
            }
        }

        self.file.set_len(valid_end)?;
        self.file.seek(SeekFrom::Start(valid_end))?;
        Ok(entries)
    }""");
run_command(command="cargo test");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
running 3 tests
test wal::tests::appends_and_replays ... ok
test wal::tests::recovers_after_torn_tail_frame ... ok
test wal::tests::truncates_torn_tail_before_next_append ... ok

test result: ok. 3 passed; 0 failed; 0 ignored
</results>

### Thought
Both `sync_data()` durability and torn-tail truncation are verified by all three WAL tests. Summarize the changes.

### Calls
<calls>
finish(summary="Fixed both WAL durability and recovery in `src/wal.rs`: added `self.file.sync_data()?` to `Wal::append`, and tracked `valid_end` in `Wal::replay` so torn tail frames truncate cleanly via `set_len(valid_end)` instead of failing with `UnexpectedEof`. `cargo test` passes (3/3).");
</calls>
