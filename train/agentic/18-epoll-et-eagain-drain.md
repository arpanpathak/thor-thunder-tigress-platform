---
id: 18-epoll-et-eagain-drain
category: operating-systems
tags: [rust, linux, epoll, networking, non-blocking, edit-file]
---

### User
Our edge-triggered `EPOLLET` echo server stalls when a client sends more than 512 bytes in one write. Find the bug in `src/reactor.rs` and fix it.

### Thought
Read `src/reactor.rs` to inspect how readable events are drained on non-blocking sockets.

### Calls
<calls>
read_file(path="src/reactor.rs");
</calls>

### Results
<results>
read_file: 1: use std::io::{self, Read};
2: 
3: /// Result of draining a non-blocking stream after an `EPOLLET` wakeup.
4: #[derive(Debug, PartialEq, Eq)]
5: pub enum DrainOutcome {
6:     /// Socket is still open; buffered bytes returned.
7:     Open(Vec<u8>),
8:     /// Peer closed the connection after sending the buffered bytes.
9:     Closed(Vec<u8>),
10: }
11: 
12: /// Drains available bytes from a non-blocking reader on an edge-triggered event.
13: pub fn drain_readable<R: Read>(reader: &mut R) -> io::Result<DrainOutcome> {
14:     let mut buf = [0u8; 512];
15:     let n = reader.read(&mut buf)?;
16:     if n == 0 {
17:         return Ok(DrainOutcome::Closed(Vec::new()));
18:     }
19:     Ok(DrainOutcome::Open(buf[..n].to_vec()))
20: }
</results>

### Thought
With `EPOLLET` (edge-triggered epoll), the kernel only notifies once when the socket transitions from empty to readable. Doing a single 512-byte `read()` leaves unread bytes queued in the kernel receive buffer indefinitely without another edge notification. Loop `read()` until `io::ErrorKind::WouldBlock` (`EAGAIN`) or `Ok(0)` (EOF), retrying on `Interrupted`.

### Calls
<calls>
edit_file(path="src/reactor.rs", old_string="""/// Drains available bytes from a non-blocking reader on an edge-triggered event.
pub fn drain_readable<R: Read>(reader: &mut R) -> io::Result<DrainOutcome> {
    let mut buf = [0u8; 512];
    let n = reader.read(&mut buf)?;
    if n == 0 {
        return Ok(DrainOutcome::Closed(Vec::new()));
    }
    Ok(DrainOutcome::Open(buf[..n].to_vec()))
}""", new_string="""/// Drains available bytes from a non-blocking reader until `WouldBlock` or EOF.
pub fn drain_readable<R: Read>(reader: &mut R) -> io::Result<DrainOutcome> {
    let mut out = Vec::new();
    let mut chunk = [0u8; 512];

    loop {
        match reader.read(&mut chunk) {
            Ok(0) => return Ok(DrainOutcome::Closed(out)),
            Ok(n) => out.extend_from_slice(&chunk[..n]),
            Err(err) if err.kind() == io::ErrorKind::WouldBlock => {
                return Ok(DrainOutcome::Open(out));
            }
            Err(err) if err.kind() == io::ErrorKind::Interrupted => continue,
            Err(err) => return Err(err),
        }
    }
}""");
run_command(command="cargo test");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
running 3 tests
test reactor::tests::drains_multi_chunk_until_would_block ... ok
test reactor::tests::handles_eof_after_payload ... ok
test reactor::tests::retries_eintr ... ok

test result: ok. 3 passed; 0 failed; 0 ignored
</results>

### Thought
The non-blocking drain loop handles multi-chunk payloads, `WouldBlock`, `Interrupted`, and EOF, and all three tests pass. Report the fix.

### Calls
<calls>
finish(summary="Fixed the `EPOLLET` stall in `src/reactor.rs`: replaced the single 512-byte `read()` in `drain_readable` with a non-blocking drain loop that accumulates chunks until `ErrorKind::WouldBlock` (`EAGAIN`) or `Ok(0)` (EOF), retrying on `EINTR`. `cargo test` passes (3/3).");
</calls>
