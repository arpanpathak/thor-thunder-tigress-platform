---
id: 24-swift-actor-reentrancy-fix
category: swift-concurrency
tags: [swift, actor, reentrancy, concurrency, edit-file, svg-diagram]
---

### User
Our Swift `ImageCache` actor downloads the same URL twice when two callers request it concurrently. Fix the actor reentrancy bug and draw the cache state diagram.

### Thought
Read `Sources/ImageCache.swift` first to see how in-flight downloads are tracked.

### Calls
<calls>
read_file(path="Sources/ImageCache.swift");
</calls>

### Results
<results>
read_file: 1: import Foundation
2: 
3: public actor ImageCache {
4:     private var cache: [URL: Data] = [:]
5:     private let download: @Sendable (URL) async throws -> Data
6: 
7:     public init(download: @escaping @Sendable (URL) async throws -> Data) {
8:         self.download = download
9:     }
10: 
11:     public func image(for url: URL) async throws -> Data {
12:         if let cached = cache[url] {
13:             return cached
14:         }
15:         let data = try await download(url)
16:         cache[url] = data
17:         return data
18:     }
19: }
</results>

### Thought
Swift actors are reentrant at `await`: while caller 1 is suspended at `try await download(url)`, caller 2 enters `image(for:)`, sees `cache[url] == nil`, and launches a duplicate download. Store an `enum CacheEntry { case inProgress(Task<Data, Error>); case ready(Data) }` before the first `await`, clean up on failure, and let concurrent callers `await` the shared `Task`. Edit `Sources/ImageCache.swift` and run `swift test`.

### Calls
<calls>
edit_file(path="Sources/ImageCache.swift", old_string="""public actor ImageCache {
    private var cache: [URL: Data] = [:]
    private let download: @Sendable (URL) async throws -> Data

    public init(download: @escaping @Sendable (URL) async throws -> Data) {
        self.download = download
    }

    public func image(for url: URL) async throws -> Data {
        if let cached = cache[url] {
            return cached
        }
        let data = try await download(url)
        cache[url] = data
        return data
    }
}""", new_string="""public actor ImageCache {
    private enum Entry {
        case inProgress(Task<Data, Error>)
        case ready(Data)
    }

    private var entries: [URL: Entry] = [:]
    private let download: @Sendable (URL) async throws -> Data

    public init(download: @escaping @Sendable (URL) async throws -> Data) {
        self.download = download
    }

    public func image(for url: URL) async throws -> Data {
        if let entry = entries[url] {
            switch entry {
            case .ready(let data):
                return data
            case .inProgress(let task):
                return try await task.value
            }
        }

        let task = Task { try await download(url) }
        entries[url] = .inProgress(task)
        do {
            let data = try await task.value
            entries[url] = .ready(data)
            return data
        } catch {
            entries[url] = nil
            throw error
        }
    }
}""");
run_command(command="swift test");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
Test Suite 'ImageCacheTests' passed. Executed 3 tests, with 0 failures (coalescesConcurrentRequests passed).
</results>

### Thought
All three Swift tests pass, including concurrent request coalescing. Report the actor state-machine fix with an SVG transition diagram.

### Calls
<calls>
finish(summary="""Fixed actor reentrancy duplicate downloads in `Sources/ImageCache.swift` by storing `Entry.inProgress(Task<Data, Error>)` before suspending at `await`. Concurrent callers for the same URL share `task.value`, and failed downloads clear the entry so later calls retry cleanly. `swift test` passes (3/3).

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 230" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-blu" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-red" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#EA4335" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="230" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">Swift Actor Coalescing Cache State Machine</text>

  <rect x="28" y="76" width="208" height="60" rx="12" fill="#F1F5F9" stroke="#64748B" stroke-width="1.5"/>
  <text x="132" y="102" text-anchor="middle" font-size="13" font-weight="600" fill="#334155">Absent</text>
  <text x="132" y="121" text-anchor="middle" font-size="11.5" fill="#64748B">entries[url] == nil</text>

  <line x1="242" y1="106" x2="270" y2="106" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-blu)"/>
  <text x="255" y="95" text-anchor="middle" font-size="10.5" font-weight="600" fill="#174EA6">start</text>

  <rect x="276" y="76" width="208" height="60" rx="12" fill="#FEF7E0" stroke="#F9AB00" stroke-width="1.5"/>
  <text x="380" y="102" text-anchor="middle" font-size="13" font-weight="600" fill="#B06000">.inProgress(Task)</text>
  <text x="380" y="121" text-anchor="middle" font-size="11.5" fill="#B06000">Peers await task.value</text>

  <line x1="490" y1="106" x2="518" y2="106" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>
  <text x="503" y="95" text-anchor="middle" font-size="10.5" font-weight="600" fill="#137333">ok</text>

  <rect x="524" y="76" width="208" height="60" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="628" y="102" text-anchor="middle" font-size="13" font-weight="600" fill="#137333">.ready(Data)</text>
  <text x="628" y="121" text-anchor="middle" font-size="11.5" fill="#137333">Immediate cache hit</text>

  <path d="M 380 142 L 380 170 Q 380 176 374 176 L 138 176 Q 132 176 132 170 L 132 142" fill="none" stroke="#EA4335" stroke-width="2" stroke-dasharray="5 4" stroke-linecap="round" stroke-linejoin="round" marker-end="url(#arr-red)"/>
  <text x="256" y="196" text-anchor="middle" font-size="11.5" font-weight="600" fill="#C5221F">error -&gt; clear entry so next caller retries</text>
</svg>
```""");
</calls>
