---
id: 21-c-ring-buffer-posix-mmap
category: c-systems
tags: [c, systems-programming, memory-safety, ubsan, edit-file, svg-diagram]
---

### User
`test_slab` fails under UBSan with a misaligned pointer store and an integer overflow in `slab_alloc.c`. Fix both and include a diagram of the aligned slab layout.

### Thought
Build and run `test_slab` with ASan/UBSan and read `src/slab_alloc.c` to inspect the exact alignment and size calculation.

### Calls
<calls>
read_file(path="src/slab_alloc.c");
run_command(command="cc -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined -g src/slab_alloc.c tests/test_slab.c -o build/test_slab && ./build/test_slab");
</calls>

### Results
<results>
read_file: 1: #include <stddef.h>
2: #include <stdint.h>
3: #include <stdlib.h>
4: 
5: typedef struct {
6:     uint8_t *base;
7:     size_t capacity;
8:     size_t offset;
9: } BumpArena;
10: 
11: void *arena_alloc(BumpArena *a, size_t size, size_t align) {
12:     size_t aligned = (a->offset + align) & ~(align - 1);
13:     if (aligned + size > a->capacity) {
14:         return NULL;
15:     }
16:     void *ptr = a->base + aligned;
17:     a->offset = aligned + size;
18:     return ptr;
19: }

run_command: exit 1
src/slab_alloc.c:13:17: runtime error: unsigned integer overflow: 18446744073709551600 + 64 cannot be represented in type 'size_t'
FAIL: alignment wasted 16 bytes when offset was already aligned, and non-power-of-two align was accepted
</results>

### Thought
Three concrete bugs in `arena_alloc`:
1. `align` must be validated as a non-zero power of two (`align == 0 || (align & (align - 1)) != 0`).
2. Rounding up uses `(a->offset + (align - 1)) & ~(align - 1)`, not `+ align` (which wastes a full stride when already aligned), and must check for overflow before adding `align - 1`.
3. Bounds check `aligned + size > a->capacity` overflows for large `size` values; use `size > a->capacity - aligned` instead.

Fix via `edit_file` and re-run with ASan/UBSan.

### Calls
<calls>
edit_file(path="src/slab_alloc.c", old_string="""void *arena_alloc(BumpArena *a, size_t size, size_t align) {
    size_t aligned = (a->offset + align) & ~(align - 1);
    if (aligned + size > a->capacity) {
        return NULL;
    }
    void *ptr = a->base + aligned;
    a->offset = aligned + size;
    return ptr;
}""", new_string="""static int is_power_of_two(size_t n) {
    return n != 0 && (n & (n - 1)) == 0;
}

void *arena_alloc(BumpArena *a, size_t size, size_t align) {
    if (a == NULL || !is_power_of_two(align)) {
        return NULL;
    }
    size_t mask = align - 1;
    if (a->offset > SIZE_MAX - mask) {
        return NULL;
    }
    size_t aligned = (a->offset + mask) & ~mask;
    if (aligned > a->capacity || size > a->capacity - aligned) {
        return NULL;
    }
    void *ptr = a->base + aligned;
    a->offset = aligned + size;
    return ptr;
}""");
run_command(command="cc -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined -g src/slab_alloc.c tests/test_slab.c -o build/test_slab && ./build/test_slab");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
PASS: all 6 arena alignment and overflow tests passed
</results>

### Thought
All 6 tests pass cleanly under ASan + UBSan with `-Werror`. Return a clear summary with a Material Design 3 SVG diagram showing the aligned bump-arena layout.

### Calls
<calls>
finish(summary="""Fixed all three bugs in `src/slab_alloc.c` (`arena_alloc`):
- Validated `align` is a non-zero power of two via `is_power_of_two(align)`.
- Replaced `(a->offset + align) & ~(align - 1)` with overflow-checked `(a->offset + (align - 1)) & ~(align - 1)` so already-aligned offsets waste zero bytes.
- Replaced `aligned + size > a->capacity` with `aligned > a->capacity || size > a->capacity - aligned` to eliminate `size_t` wraparound.

Verified with `cc -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined` (`PASS: all 6 tests`).

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 230" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-slate" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-blu" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="230" rx="16" fill="#F8FAFC"/>
  <text x="28" y="38" font-size="16" font-weight="600" fill="#1E293B">Aligned Bump-Arena Allocation Layout</text>
  <text x="28" y="58" font-size="12" fill="#64748B">aligned = (offset + align - 1) &amp; ~(align - 1)   |   bounds check: size &lt;= capacity - aligned</text>

  <rect x="28" y="84" width="170" height="64" rx="12" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="113" y="112" text-anchor="middle" font-size="13" font-weight="600" fill="#174EA6">Previous Allocs</text>
  <text x="113" y="132" text-anchor="middle" font-size="11.5" fill="#1967D2">[0 .. offset)</text>

  <rect x="206" y="84" width="84" height="64" rx="12" fill="#FEF7E0" stroke="#F9AB00" stroke-width="1.5" stroke-dasharray="5 3"/>
  <text x="248" y="112" text-anchor="middle" font-size="12.5" font-weight="600" fill="#B06000">Pad</text>
  <text x="248" y="132" text-anchor="middle" font-size="11" fill="#B06000">&lt; align</text>

  <rect x="298" y="84" width="230" height="64" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="413" y="112" text-anchor="middle" font-size="13" font-weight="600" fill="#137333">New Allocation (ptr)</text>
  <text x="413" y="132" text-anchor="middle" font-size="11.5" fill="#137333">[aligned .. aligned + size)</text>

  <rect x="536" y="84" width="196" height="64" rx="12" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="1.5"/>
  <text x="634" y="112" text-anchor="middle" font-size="13" font-weight="600" fill="#475569">Free Capacity</text>
  <text x="634" y="132" text-anchor="middle" font-size="11.5" fill="#64748B">[new offset .. capacity)</text>

  <line x1="202" y1="180" x2="202" y2="154" stroke="#64748B" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-slate)"/>
  <text x="202" y="198" text-anchor="middle" font-size="11.5" font-weight="600" fill="#334155">old offset</text>

  <line x1="298" y1="180" x2="298" y2="154" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>
  <text x="298" y="198" text-anchor="middle" font-size="11.5" font-weight="600" fill="#137333">aligned (return ptr)</text>

  <line x1="528" y1="180" x2="528" y2="154" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-blu)"/>
  <text x="528" y="198" text-anchor="middle" font-size="11.5" font-weight="600" fill="#174EA6">new offset</text>
</svg>
```""");
</calls>
