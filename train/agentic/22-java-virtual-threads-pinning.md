---
id: 22-java-virtual-threads-pinning
category: java-concurrency
tags: [java, virtual-threads, concurrency, locking, edit-file, svg-diagram]
---

### User
Our Java 21 virtual-thread HTTP proxy stalls under load and logs carrier-thread pinning in `TokenClient.java`. Fix it and explain the fix with a diagram.

### Thought
Read `src/main/java/com/acme/TokenClient.java` and run Maven tests with `-Djdk.tracePinnedThreads=short` to confirm the exact pinned frame.

### Calls
<calls>
read_file(path="src/main/java/com/acme/TokenClient.java");
run_command(command="mvn -q test -DargLine=-Djdk.tracePinnedThreads=short");
</calls>

### Results
<results>
read_file: 1: package com.acme;
2: 
3: import java.time.Instant;
4: 
5: public final class TokenClient {
6:     private final TokenFetcher fetcher;
7:     private String cachedToken;
8:     private Instant expiresAt = Instant.EPOCH;
9: 
10:     public TokenClient(TokenFetcher fetcher) {
11:         this.fetcher = fetcher;
12:     }
13: 
14:     public synchronized String getToken() {
15:         if (cachedToken == null || Instant.now().isAfter(expiresAt)) {
16:             TokenResponse res = fetcher.fetchBlocking();
17:             cachedToken = res.token();
18:             expiresAt = res.expiresAt();
19:         }
20:         return cachedToken;
21:     }
22: }

run_command: exit 0
Thread[#42,ForkJoinPool-1-worker-1,5,CarrierThreads]
    com.acme.TokenClient.getToken(TokenClient.java:16) <== monitors:1
</results>

### Thought
In Java 21, calling blocking I/O (`fetcher.fetchBlocking()`) inside a `synchronized` monitor pins the virtual thread to its OS carrier thread, starving the ForkJoinPool under concurrency. Replace `synchronized` with a `java.util.concurrent.locks.ReentrantLock` (which allows the virtual thread to unmount while parked or doing I/O) via `edit_file`, and re-run `mvn test` with `-Djdk.tracePinnedThreads=short` to verify zero pinning.

### Calls
<calls>
edit_file(path="src/main/java/com/acme/TokenClient.java", old_string="""import java.time.Instant;

public final class TokenClient {
    private final TokenFetcher fetcher;
    private String cachedToken;
    private Instant expiresAt = Instant.EPOCH;

    public TokenClient(TokenFetcher fetcher) {
        this.fetcher = fetcher;
    }

    public synchronized String getToken() {
        if (cachedToken == null || Instant.now().isAfter(expiresAt)) {
            TokenResponse res = fetcher.fetchBlocking();
            cachedToken = res.token();
            expiresAt = res.expiresAt();
        }
        return cachedToken;
    }
}""", new_string="""import java.time.Instant;
import java.util.concurrent.locks.ReentrantLock;

public final class TokenClient {
    private final TokenFetcher fetcher;
    private final ReentrantLock lock = new ReentrantLock();
    private String cachedToken;
    private Instant expiresAt = Instant.EPOCH;

    public TokenClient(TokenFetcher fetcher) {
        this.fetcher = fetcher;
    }

    public String getToken() {
        lock.lock();
        try {
            if (cachedToken == null || Instant.now().isAfter(expiresAt)) {
                TokenResponse res = fetcher.fetchBlocking();
                cachedToken = res.token();
                expiresAt = res.expiresAt();
            }
            return cachedToken;
        } finally {
            lock.unlock();
        }
    }
}""");
run_command(command="mvn -q test -DargLine=-Djdk.tracePinnedThreads=short");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
</results>

### Thought
Tests pass with zero pinned-thread warnings. Return a concise explanation with a Material Design 3 SVG diagram contrasting `synchronized` pinning vs `ReentrantLock` unmounting.

### Calls
<calls>
finish(summary="""Fixed virtual-thread carrier pinning in `TokenClient.java`: replaced the `synchronized` monitor around `fetcher.fetchBlocking()` with a `ReentrantLock` (`try / finally` unlock). Re-ran `mvn test -DargLine=-Djdk.tracePinnedThreads=short` with zero pinning warnings.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 276" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-red" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#EA4335" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-blu" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="276" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">Java 21 Virtual Threads: synchronized Pinning vs ReentrantLock</text>

  <rect x="28" y="56" width="704" height="92" rx="12" fill="#FCE8E6" stroke="#EA4335" stroke-width="1.5"/>
  <text x="48" y="78" font-size="13" font-weight="600" fill="#B31412">Before: synchronized + blocking I/O (Carrier Pinned)</text>
  <rect x="48" y="92" width="192" height="40" rx="10" fill="#FFFFFF" stroke="#EA4335"/>
  <text x="144" y="116" text-anchor="middle" font-size="12" font-weight="600" fill="#334155">Virtual Thread #1</text>
  <line x1="246" y1="112" x2="278" y2="112" stroke="#EA4335" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-red)"/>
  <rect x="284" y="92" width="192" height="40" rx="10" fill="#FAD2CF" stroke="#EA4335"/>
  <text x="380" y="116" text-anchor="middle" font-size="12" font-weight="600" fill="#A50E0E">OS Carrier Blocked</text>
  <line x1="482" y1="112" x2="514" y2="112" stroke="#EA4335" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-red)"/>
  <rect x="520" y="92" width="192" height="40" rx="10" fill="#FFFFFF" stroke="#EA4335" stroke-dasharray="5 3"/>
  <text x="616" y="116" text-anchor="middle" font-size="12" font-weight="600" fill="#B31412">Peer VTs Starve</text>

  <rect x="28" y="164" width="704" height="92" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="48" y="186" font-size="13" font-weight="600" fill="#137333">After: ReentrantLock (Virtual Thread Unmounts Cleanly)</text>
  <rect x="48" y="200" width="192" height="40" rx="10" fill="#FFFFFF" stroke="#1E8E3E"/>
  <text x="144" y="224" text-anchor="middle" font-size="12" font-weight="600" fill="#334155">Virtual Thread #1</text>
  <line x1="246" y1="220" x2="278" y2="220" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>
  <rect x="284" y="200" width="192" height="40" rx="10" fill="#CEEAD6" stroke="#1E8E3E"/>
  <text x="380" y="224" text-anchor="middle" font-size="12" font-weight="600" fill="#137333">Unmounted to Heap</text>
  <line x1="482" y1="220" x2="514" y2="220" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-blu)"/>
  <rect x="520" y="200" width="192" height="40" rx="10" fill="#E8F0FE" stroke="#1A73E8"/>
  <text x="616" y="224" text-anchor="middle" font-size="12" font-weight="600" fill="#174EA6">Carrier Runs VT #2</text>
</svg>
```""");
</calls>
