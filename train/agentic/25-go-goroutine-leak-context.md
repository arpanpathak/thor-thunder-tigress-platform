---
id: 25-go-goroutine-leak-context
category: go-concurrency
tags: [go, goroutines, context, channels, race-detector, edit-file, svg-diagram]
---

### User
`fetchFirst` in `pkg/fanout/fanout.go` leaks goroutines whenever a caller cancels the context or after the fastest backend replies. Fix it and draw the cancellation flow.

### Thought
Read `pkg/fanout/fanout.go` and run `go test -race ./...` to verify the leak test.

### Calls
<calls>
read_file(path="pkg/fanout/fanout.go");
run_command(command="go test -race ./...");
</calls>

### Results
<results>
read_file: 1: package fanout
2: 
3: import "context"
4: 
5: type Fetcher func(ctx context.Context) (string, error)
6: 
7: func FetchFirst(ctx context.Context, backends []Fetcher) (string, error) {
8: 	type result struct {
9: 		val string
10: 		err error
11: 	}
12: 	ch := make(chan result)
13: 	for _, fn := range backends {
14: 		go func(f Fetcher) {
15: 			v, err := f(ctx)
16: 			ch <- result{val: v, err: err}
17: 		}(fn)
18: 	}
19: 	select {
20: 	case res := <-ch:
21: 		return res.val, res.err
22: 	case <-ctx.Done():
23: 		return "", ctx.Err()
24: 	}
25: }

run_command: exit 1
--- FAIL: TestFetchFirstNoGoroutineLeak (0.05s)
    fanout_test.go:34: leaked 2 goroutines after fastest backend returned
</results>

### Thought
Two bugs cause the leak:
1. `ch` is unbuffered (`make(chan result)`), so every losing goroutine blocks indefinitely on `ch <- result{...}` after the first result is read or `ctx` cancels.
2. `FetchFirst` does not derive a cancellable child context (`ctx, cancel := context.WithCancel(ctx); defer cancel()`), so slower backends are never signaled to abort once the winner finishes.

Fix both: derive `childCtx, cancel := context.WithCancel(ctx); defer cancel()`, guard the send with `select { case ch <- ...: case <-childCtx.Done(): }`, and handle empty `backends`. Edit `pkg/fanout/fanout.go` and run `go test -race ./...`.

### Calls
<calls>
edit_file(path="pkg/fanout/fanout.go", old_string="""func FetchFirst(ctx context.Context, backends []Fetcher) (string, error) {
	type result struct {
		val string
		err error
	}
	ch := make(chan result)
	for _, fn := range backends {
		go func(f Fetcher) {
			v, err := f(ctx)
			ch <- result{val: v, err: err}
		}(fn)
	}
	select {
	case res := <-ch:
		return res.val, res.err
	case <-ctx.Done():
		return "", ctx.Err()
	}
}""", new_string="""func FetchFirst(ctx context.Context, backends []Fetcher) (string, error) {
	if len(backends) == 0 {
		return "", context.Canceled
	}
	childCtx, cancel := context.WithCancel(ctx)
	defer cancel()

	type result struct {
		val string
		err error
	}
	ch := make(chan result, 1)
	for _, fn := range backends {
		go func(f Fetcher) {
			v, err := f(childCtx)
			select {
			case ch <- result{val: v, err: err}:
			case <-childCtx.Done():
			}
		}(fn)
	}

	select {
	case res := <-ch:
		return res.val, res.err
	case <-childCtx.Done():
		return "", childCtx.Err()
	}
}""");
run_command(command="go test -race ./...");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
ok  	acme/pkg/fanout	0.112s
</results>

### Thought
`go test -race ./...` passes with zero data races and zero leaked goroutines. Present the cancellation fix and an SVG flow diagram.

### Calls
<calls>
finish(summary="""Fixed the goroutine leak in `pkg/fanout/fanout.go`: derived a cancellable child context (`defer cancel()`), buffered `ch` with capacity 1, and guarded every goroutine send with `select { case ch <- ...: case <-childCtx.Done(): }` so losing workers exit immediately once the winner returns or the caller cancels. `go test -race ./...` passes.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 252" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-amb" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#F9AB00" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-slate" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="252" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">Go Fan-Out With Leak-Free Context Cancellation</text>

  <rect x="28" y="100" width="208" height="60" rx="12" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="132" y="126" text-anchor="middle" font-size="13" font-weight="600" fill="#174EA6">FetchFirst</text>
  <text x="132" y="145" text-anchor="middle" font-size="11.5" fill="#1967D2">childCtx + defer cancel()</text>

  <path d="M 242 120 L 250 120 Q 256 120 256 114 L 256 90 Q 256 84 262 84 L 270 84" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" marker-end="url(#arr-grn)"/>
  <path d="M 242 140 L 250 140 Q 256 140 256 146 L 256 170 Q 256 176 262 176 L 270 176" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" marker-end="url(#arr-slate)"/>

  <rect x="276" y="54" width="208" height="60" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="380" y="80" text-anchor="middle" font-size="12.5" font-weight="600" fill="#137333">Goroutine A (Fastest)</text>
  <text x="380" y="99" text-anchor="middle" font-size="11" fill="#137333">sends to ch (cap 1)</text>

  <rect x="276" y="146" width="208" height="60" rx="12" fill="#FEF7E0" stroke="#F9AB00" stroke-width="1.5"/>
  <text x="380" y="172" text-anchor="middle" font-size="12.5" font-weight="600" fill="#B06000">Goroutine B / C (Slower)</text>
  <text x="380" y="191" text-anchor="middle" font-size="11" fill="#B06000">select on &lt;-childCtx.Done()</text>

  <line x1="490" y1="84" x2="518" y2="84" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>
  <rect x="524" y="54" width="208" height="60" rx="12" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="628" y="80" text-anchor="middle" font-size="12.5" font-weight="600" fill="#174EA6">defer cancel() fires</text>
  <text x="628" y="99" text-anchor="middle" font-size="11" fill="#1967D2">signals remaining workers</text>

  <line x1="490" y1="176" x2="518" y2="176" stroke="#F9AB00" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-amb)"/>
  <rect x="524" y="146" width="208" height="60" rx="12" fill="#F1F5F9" stroke="#64748B" stroke-width="1.5"/>
  <text x="628" y="172" text-anchor="middle" font-size="12.5" font-weight="600" fill="#334155">Exits Cleanly</text>
  <text x="628" y="191" text-anchor="middle" font-size="11" fill="#64748B">0 blocked sends, 0 leaks</text>
</svg>
```""");
</calls>
