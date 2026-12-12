---
id: 26-typescript-abortcontroller-race
category: typescript-frontend
tags: [typescript, async, race-condition, abort-controller, edit-file, svg-diagram]
---

### User
Our search client in `src/searchClient.ts` shows stale results when an earlier slow response arrives after a newer fast query. Fix the race with `AbortController` and include a timeline diagram.

### Thought
Read `src/searchClient.ts` to inspect how requests are dispatched and state is updated.

### Calls
<calls>
read_file(path="src/searchClient.ts");
</calls>

### Results
<results>
read_file: 1: export type SearchResult = { id: string; title: string };
2: 
3: export class SearchClient {
4:   private readonly endpoint: string;
5: 
6:   constructor(endpoint: string) {
7:     this.endpoint = endpoint;
8:   }
9: 
10:   async query(term: string, onResults: (items: SearchResult[]) => void): Promise<void> {
11:     const res = await fetch(`${this.endpoint}?q=${encodeURIComponent(term)}`);
12:     if (!res.ok) throw new Error(`HTTP ${res.status}`);
13:     const items = (await res.json()) as SearchResult[];
14:     onResults(items);
15:   }
16: }
</results>

### Thought
Store an `activeController: AbortController | null` on `SearchClient`. When `query` is called, abort the previous controller, create a fresh one, pass `{ signal: controller.signal }` to `fetch`, and ignore `AbortError` (plus check `controller.signal.aborted` before calling `onResults`). Edit `src/searchClient.ts` and run `npm test`.

### Calls
<calls>
edit_file(path="src/searchClient.ts", old_string="""export class SearchClient {
  private readonly endpoint: string;

  constructor(endpoint: string) {
    this.endpoint = endpoint;
  }

  async query(term: string, onResults: (items: SearchResult[]) => void): Promise<void> {
    const res = await fetch(`${this.endpoint}?q=${encodeURIComponent(term)}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const items = (await res.json()) as SearchResult[];
    onResults(items);
  }
}""", new_string="""export class SearchClient {
  private readonly endpoint: string;
  private activeController: AbortController | null = null;

  constructor(endpoint: string) {
    this.endpoint = endpoint;
  }

  async query(term: string, onResults: (items: SearchResult[]) => void): Promise<void> {
    this.activeController?.abort();
    const controller = new AbortController();
    this.activeController = controller;

    try {
      const res = await fetch(`${this.endpoint}?q=${encodeURIComponent(term)}`, {
        signal: controller.signal,
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const items = (await res.json()) as SearchResult[];
      if (!controller.signal.aborted) {
        onResults(items);
      }
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === "AbortError") {
        return;
      }
      throw err;
    }
  }
}""");
run_command(command="npm test");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
✓ src/searchClient.test.ts (3 tests) 14ms
  ✓ delivers results for latest query
  ✓ aborts superseded slow request before state update
  ✓ propagates non-abort HTTP errors
</results>

### Thought
All three Vitest cases pass, confirming superseded requests are aborted before updating state. Present the fix and an SVG request timeline.

### Calls
<calls>
finish(summary="""Fixed the out-of-order search race in `src/searchClient.ts` by tracking `activeController: AbortController | null`, aborting any superseded request before starting the next `fetch(..., { signal })`, checking `!controller.signal.aborted` before `onResults`, and swallowing only `AbortError`. `npm test` passes (3/3).

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 236" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-red" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#EA4335" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="236" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">TypeScript Search Race Prevented With AbortController</text>

  <text x="28" y="94" font-size="12.5" font-weight="600" fill="#475569">Req #1 ("ru")</text>
  <rect x="148" y="72" width="172" height="36" rx="10" fill="#FEF7E0" stroke="#F9AB00" stroke-width="1.5"/>
  <text x="234" y="95" text-anchor="middle" font-size="12" font-weight="600" fill="#B06000">In Flight (slow)</text>
  <line x1="326" y1="90" x2="354" y2="90" stroke="#EA4335" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-red)"/>
  <rect x="360" y="72" width="172" height="36" rx="10" fill="#FCE8E6" stroke="#EA4335" stroke-width="1.5" stroke-dasharray="5 3"/>
  <text x="446" y="95" text-anchor="middle" font-size="12" font-weight="600" fill="#B31412">Aborted by Req #2</text>

  <text x="28" y="160" font-size="12.5" font-weight="600" fill="#475569">Req #2 ("rust")</text>
  <line x1="446" y1="132" x2="446" y2="112" stroke="#EA4335" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-red)"/>
  <rect x="360" y="138" width="172" height="36" rx="10" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="446" y="161" text-anchor="middle" font-size="12" font-weight="600" fill="#174EA6">Fetch ("rust") ok</text>
  <line x1="538" y1="156" x2="564" y2="156" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>
  <rect x="570" y="138" width="162" height="36" rx="10" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="651" y="161" text-anchor="middle" font-size="12" font-weight="600" fill="#137333">onResults("rust")</text>

  <text x="380" y="208" text-anchor="middle" font-size="11.5" fill="#64748B">activeController.abort() cancels Req #1 before dispatching Req #2</text>
</svg>
```""");
</calls>
