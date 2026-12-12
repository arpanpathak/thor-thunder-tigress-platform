---
id: 33-gpu-blelloch-prefix-scan
category: gpu-cuda
tags: [cuda, gpu, prefix-scan, parallel-algorithms, edit-file, svg-diagram]
---

### User
Our block-level exclusive prefix scan in `src/scan.cu` uses an $O(n \log n)$ Kogge-Stone loop. Replace it with a work-efficient $O(n)$ Blelloch scan, verify with `nvcc`, and explain the two-phase tree with a diagram.

### Thought
Read `src/scan.cu` first to check the block size and interface.

### Calls
<calls>
read_file(path="src/scan.cu");
</calls>

### Results
<results>
read_file: 1: #include <cuda_runtime.h>
2: 
3: __global__ void scan_block(const float* in, float* out, int n) {
4:     extern __shared__ float s[];
5:     int tid = threadIdx.x;
6:     s[tid] = (tid > 0 && tid < n) ? in[tid - 1] : 0.0f;
7:     __syncthreads();
8:     for (int offset = 1; offset < n; offset <<= 1) {
9:         float v = (tid >= offset) ? s[tid - offset] : 0.0f;
10:         __syncthreads();
11:         s[tid] += v;
12:         __syncthreads();
13:     }
14:     if (tid < n) out[tid] = s[tid];
15: }
</results>

### Thought
Replace the Kogge-Stone loop with a work-efficient Blelloch exclusive scan (up-sweep binary-tree reduction doing `n - 1` adds, zeroing the root `s[n - 1] = 0`, and down-sweep distribution doing `n - 1` adds/swaps — `2(n - 1)` total work instead of `n log2(n)`). Edit `src/scan.cu` and verify with `nvcc`.

### Calls
<calls>
edit_file(path="src/scan.cu", old_string="""__global__ void scan_block(const float* in, float* out, int n) {
    extern __shared__ float s[];
    int tid = threadIdx.x;
    s[tid] = (tid > 0 && tid < n) ? in[tid - 1] : 0.0f;
    __syncthreads();
    for (int offset = 1; offset < n; offset <<= 1) {
        float v = (tid >= offset) ? s[tid - offset] : 0.0f;
        __syncthreads();
        s[tid] += v;
        __syncthreads();
    }
    if (tid < n) out[tid] = s[tid];
}""", new_string="""__global__ void scan_block(const float* __restrict__ in, float* __restrict__ out, int n) {
    extern __shared__ float s[];
    int tid = threadIdx.x;
    int i0 = 2 * tid;
    int i1 = i0 + 1;
    s[i0] = (i0 < n) ? in[i0] : 0.0f;
    s[i1] = (i1 < n) ? in[i1] : 0.0f;

    int offset = 1;
    for (int d = n >> 1; d > 0; d >>= 1) {
        __syncthreads();
        if (tid < d) {
            int ai = offset * (2 * tid + 1) - 1;
            int bi = offset * (2 * tid + 2) - 1;
            s[bi] += s[ai];
        }
        offset <<= 1;
    }

    if (tid == 0) {
        s[n - 1] = 0.0f;
    }

    for (int d = 1; d < n; d <<= 1) {
        offset >>= 1;
        __syncthreads();
        if (tid < d) {
            int ai = offset * (2 * tid + 1) - 1;
            int bi = offset * (2 * tid + 2) - 1;
            float left = s[ai];
            s[ai] = s[bi];
            s[bi] += left;
        }
    }

    __syncthreads();
    if (i0 < n) out[i0] = s[i0];
    if (i1 < n) out[i1] = s[i1];
}""");
run_command(command="nvcc -O3 -std=c++20 tests/test_scan.cu -o build/test_scan && ./build/test_scan");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
PASS: exclusive scan verified for n=512 (max abs err = 0.0)
</results>

### Thought
Verified exact exclusive prefix scan for `n = 512`. Provide a clear explanation of work vs step complexity and a pixel-symmetric Material Design 3 SVG diagram of the three Blelloch phases.

### Calls
<calls>
finish(summary="""Replaced the Kogge-Stone scan in `src/scan.cu` with a work-efficient **Blelloch exclusive prefix scan** (`nvcc -O3` verified for `n = 512`, `max abs err = 0.0`).

### Work Complexity: Blelloch vs. Kogge-Stone
- **Work complexity:** Kogge-Stone performs $O(n \log_2 n)$ additions, saturating ALU/shared-memory throughput as `n` grows. Blelloch performs exactly **$2(n - 1) = O(n)$** additions (matching a sequential CPU scan) while keeping **$O(\log_2 n)$** parallel depth.
- **Two-phase structure:**
  1. **Up-Sweep (Reduce):** Builds partial sums up a balanced binary tree until `s[n - 1]` holds the total sum of the block.
  2. **Clear Root:** Sets `s[n - 1] = 0` to seed the exclusive prefix identity.
  3. **Down-Sweep (Distribute):** Walks back down the tree: each internal node passes its value to its left child and sets its right child to `left_old + root_val`, yielding the exact exclusive prefix sum in every slot.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 224" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-blu" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-amb" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#F9AB00" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="224" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">Work-Efficient Blelloch Exclusive Prefix Scan — O(n) Work, O(log n) Depth</text>

  <rect x="28" y="68" width="208" height="92" rx="12" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="132" y="96" text-anchor="middle" font-size="13" font-weight="600" fill="#174EA6">1. Up-Sweep (Reduce)</text>
  <text x="132" y="118" text-anchor="middle" font-size="11.5" fill="#1967D2">s[bi] += s[ai]</text>
  <text x="132" y="138" text-anchor="middle" font-size="11" fill="#1967D2">n - 1 additions</text>
  <line x1="242" y1="114" x2="270" y2="114" stroke="#1A73E8" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-blu)"/>

  <rect x="276" y="68" width="208" height="92" rx="12" fill="#FEF7E0" stroke="#F9AB00" stroke-width="1.5"/>
  <text x="380" y="96" text-anchor="middle" font-size="13" font-weight="600" fill="#B06000">2. Clear Root</text>
  <text x="380" y="118" text-anchor="middle" font-size="11.5" fill="#B06000">s[n - 1] = 0.0f</text>
  <text x="380" y="138" text-anchor="middle" font-size="11" fill="#B06000">seeds exclusive identity</text>
  <line x1="490" y1="114" x2="518" y2="114" stroke="#F9AB00" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-amb)"/>

  <rect x="524" y="68" width="208" height="92" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="628" y="96" text-anchor="middle" font-size="13" font-weight="600" fill="#137333">3. Down-Sweep</text>
  <text x="628" y="118" text-anchor="middle" font-size="11.5" fill="#137333">swap &amp; add down tree</text>
  <text x="628" y="138" text-anchor="middle" font-size="11" fill="#137333">exact exclusive prefix</text>

  <text x="380" y="196" text-anchor="middle" font-size="11.5" fill="#64748B">Each thread processes 2 elements (2*tid, 2*tid + 1) so 256 threads scan 512 elements per block</text>
</svg>
```""");
</calls>
