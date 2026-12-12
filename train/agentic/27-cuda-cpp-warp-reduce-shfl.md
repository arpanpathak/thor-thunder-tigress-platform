---
id: 27-cuda-cpp-warp-reduce-shfl
category: gpu-cuda
tags: [cuda, cpp, warp-shuffle, gpu, performance, edit-file, svg-diagram]
---

### User
Optimize `warp_reduce_sum` in `src/reduce.cu` to use `__shfl_down_sync` instead of shared memory + `__syncthreads()`, verify with `nvcc`, and include a diagram of the warp shuffle tree.

### Thought
Read `src/reduce.cu` first to inspect the kernel signature and reduction logic.

### Calls
<calls>
read_file(path="src/reduce.cu");
</calls>

### Results
<results>
read_file: 1: #include <cuda_runtime.h>
2: 
3: __device__ float warp_reduce_sum(float val, float* smem, int lane) {
4:     smem[lane] = val;
5:     __syncthreads();
6:     for (int offset = 16; offset > 0; offset >>= 1) {
7:         if (lane < offset) {
8:             smem[lane] += smem[lane + offset];
9:         }
10:         __syncthreads();
11:     }
12:     return smem[0];
13: }
</results>

### Thought
A 32-thread warp can reduce purely in registers with 5 `__shfl_down_sync(0xFFFFFFFFu, val, offset)` instructions (offsets `16, 8, 4, 2, 1`), eliminating shared-memory traffic, bank conflicts, and `__syncthreads()` barriers. Update `src/reduce.cu` and its call site (check with `grep_files` first to keep every call site consistent).

### Calls
<calls>
grep_files(pattern="warp_reduce_sum", path=".");
</calls>

### Results
<results>
grep_files: src/reduce.cu:3:__device__ float warp_reduce_sum(float val, float* smem, int lane) {
tests/test_reduce.cu:12:    float sum = warp_reduce_sum(val, smem, threadIdx.x);
</results>

### Thought
Update `warp_reduce_sum(float val)` in `src/reduce.cu` and its call in `tests/test_reduce.cu` via `edit_file`, then compile and run with `nvcc`.

### Calls
<calls>
edit_file(path="src/reduce.cu", old_string="""__device__ float warp_reduce_sum(float val, float* smem, int lane) {
    smem[lane] = val;
    __syncthreads();
    for (int offset = 16; offset > 0; offset >>= 1) {
        if (lane < offset) {
            smem[lane] += smem[lane + offset];
        }
        __syncthreads();
    }
    return smem[0];
}""", new_string="""__device__ __forceinline__ float warp_reduce_sum(float val) {
    constexpr unsigned FULL_MASK = 0xFFFFFFFFu;
    for (int offset = 16; offset > 0; offset >>= 1) {
        val += __shfl_down_sync(FULL_MASK, val, offset);
    }
    return val;
}""");
edit_file(path="tests/test_reduce.cu", old_string="""    float sum = warp_reduce_sum(val, smem, threadIdx.x);""", new_string="""    float sum = warp_reduce_sum(val);""");
run_command(command="nvcc -O3 -std=c++20 tests/test_reduce.cu -o build/test_reduce && ./build/test_reduce");
</calls>

### Results
<results>
edit_file: ok
edit_file: ok
run_command: exit 0
PASS: warp_reduce_sum(0..31) = 496.0 (expected 496.0)
</results>

### Thought
The warp-shuffle reduction compiled under `nvcc -O3` and passed GPU verification. Present the optimization summary and an SVG reduction diagram.

### Calls
<calls>
finish(summary="""Replaced shared-memory + `__syncthreads()` reduction in `src/reduce.cu` with register-only `__shfl_down_sync(0xFFFFFFFFu, val, offset)` over offsets `16 → 8 → 4 → 2 → 1` and updated the caller in `tests/test_reduce.cu`. Verified with `nvcc -O3 -std=c++20` (`PASS: warp_reduce_sum(0..31) = 496.0`).

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 252" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-slate" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="252" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">CUDA Register-Only Warp Reduction (__shfl_down_sync)</text>
  <text x="28" y="56" font-size="12" fill="#64748B">Zero shared memory, zero __syncthreads() — 5 register-shuffle steps across 32 lanes</text>

  <rect x="28" y="78" width="120" height="56" rx="10" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="88" y="102" text-anchor="middle" font-size="12.5" font-weight="600" fill="#174EA6">offset = 16</text>
  <text x="88" y="121" text-anchor="middle" font-size="11" fill="#1967D2">32 -&gt; 16 lanes</text>
  <line x1="154" y1="106" x2="168" y2="106" stroke="#64748B" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-slate)"/>

  <rect x="174" y="78" width="120" height="56" rx="10" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="234" y="102" text-anchor="middle" font-size="12.5" font-weight="600" fill="#174EA6">offset = 8</text>
  <text x="234" y="121" text-anchor="middle" font-size="11" fill="#1967D2">16 -&gt; 8 lanes</text>
  <line x1="300" y1="106" x2="314" y2="106" stroke="#64748B" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-slate)"/>

  <rect x="320" y="78" width="120" height="56" rx="10" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="380" y="102" text-anchor="middle" font-size="12.5" font-weight="600" fill="#174EA6">offset = 4</text>
  <text x="380" y="121" text-anchor="middle" font-size="11" fill="#1967D2">8 -&gt; 4 lanes</text>
  <line x1="446" y1="106" x2="460" y2="106" stroke="#64748B" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-slate)"/>

  <rect x="466" y="78" width="120" height="56" rx="10" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="526" y="102" text-anchor="middle" font-size="12.5" font-weight="600" fill="#174EA6">offset = 2, 1</text>
  <text x="526" y="121" text-anchor="middle" font-size="11" fill="#1967D2">4 -&gt; 2 -&gt; 1</text>
  <line x1="592" y1="106" x2="606" y2="106" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>

  <rect x="612" y="78" width="120" height="56" rx="10" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="672" y="102" text-anchor="middle" font-size="12.5" font-weight="600" fill="#137333">Lane 0</text>
  <text x="672" y="121" text-anchor="middle" font-size="11" fill="#137333">Final Sum</text>

  <rect x="28" y="164" width="704" height="56" rx="12" fill="#F1F5F9" stroke="#CBD5E1"/>
  <text x="380" y="189" text-anchor="middle" font-size="12.5" font-weight="600" fill="#334155">Each step exchanges register values directly across lanes in 1 cycle</text>
  <text x="380" y="208" text-anchor="middle" font-size="11.5" fill="#64748B">Lane i accumulates val[i] + val[i + offset] under FULL_MASK (0xFFFFFFFF)</text>
</svg>
```""");
</calls>
