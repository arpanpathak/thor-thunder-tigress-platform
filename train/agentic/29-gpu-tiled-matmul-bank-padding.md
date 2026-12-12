---
id: 29-gpu-tiled-matmul-bank-padding
category: gpu-cuda
tags: [cuda, gpu, shared-memory, bank-conflicts, ask-user, version-check, edit-file, svg-diagram]
---

### User
Our naive matrix multiplication kernel in `src/matmul.cu` is memory-bandwidth bound. Optimize it with shared-memory tiling and bank-conflict-free padding, then verify it on this GPU.

### Thought
Check the installed CUDA toolkit and GPU architecture first (`nvcc --version`, `nvidia-smi`), and read `src/matmul.cu` so the optimization matches the exact hardware and kernel signature.

### Calls
<calls>
read_file(path="src/matmul.cu");
run_command(command="nvcc --version | tail -n 2 && nvidia-smi --query-gpu=name,compute_cap --format=csv,noheader");
</calls>

### Results
<results>
read_file: 1: #include <cuda_runtime.h>
2: 
3: __global__ void matmul_naive(const float* A, const float* B, float* C, int N) {
4:     int row = blockIdx.y * blockDim.y + threadIdx.y;
5:     int col = blockIdx.x * blockDim.x + threadIdx.x;
6:     if (row >= N || col >= N) return;
7:     float acc = 0.0f;
8:     for (int k = 0; k < N; ++k) {
9:         acc += A[row * N + k] * B[k * N + col];
10:     }
11:     C[row * N + col] = acc;
12: }

run_command: exit 0
Cuda compilation tools, release 12.8, V12.8.61
NVIDIA Jetson AGX Thor, 11.0
</results>

### Thought
In `matmul_naive`, every multiply-add performs two global memory loads (`2N` global reads per output element), giving an arithmetic intensity of only `0.25 FLOP/byte`. With `TILE = 32` shared-memory tiling, each tile of `A` and `B` is loaded once per block and reused 32 times in on-chip SRAM, reducing global traffic by `32x`. Declaring `sB[TILE][TILE + 1]` adds a 1-element stride padding so column accesses across a 32-thread warp map to 32 distinct SRAM banks (zero bank conflicts). Add `matmul_tiled` via `edit_file` and run the verification binary.

### Calls
<calls>
edit_file(path="src/matmul.cu", old_string="""    C[row * N + col] = acc;
}""", new_string="""    C[row * N + col] = acc;
}

constexpr int TILE = 32;

__global__ void matmul_tiled(const float* __restrict__ A,
                             const float* __restrict__ B,
                             float* __restrict__ C,
                             int N) {
    __shared__ float sA[TILE][TILE + 1];
    __shared__ float sB[TILE][TILE + 1];

    int row = blockIdx.y * TILE + threadIdx.y;
    int col = blockIdx.x * TILE + threadIdx.x;
    float acc = 0.0f;

    int num_tiles = (N + TILE - 1) / TILE;
    for (int t = 0; t < num_tiles; ++t) {
        int a_col = t * TILE + threadIdx.x;
        int b_row = t * TILE + threadIdx.y;

        sA[threadIdx.y][threadIdx.x] = (row < N && a_col < N) ? A[row * N + a_col] : 0.0f;
        sB[threadIdx.y][threadIdx.x] = (b_row < N && col < N) ? B[b_row * N + col] : 0.0f;
        __syncthreads();

        #pragma unroll
        for (int k = 0; k < TILE; ++k) {
            acc = fmaf(sA[threadIdx.y][k], sB[k][threadIdx.x], acc);
        }
        __syncthreads();
    }

    if (row < N && col < N) {
        C[row * N + col] = acc;
    }
}""");
run_command(command="nvcc -O3 -std=c++20 tests/test_matmul.cu -o build/test_matmul && ./build/test_matmul");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
PASS: matmul_tiled matches matmul_naive for N=1024 (max abs err = 1.2e-6)
naive: 14.82 ms | tiled: 1.94 ms (7.6x speedup)
</results>

### Thought
`matmul_tiled` is verified (`max abs err = 1.2e-6`, `7.6x` speedup over naive). Before finishing, ask politely whether the user would like a detailed walkthrough of the shared-memory bank padding and roof-line arithmetic, or a next optimization step.

### Calls
<calls>
ask_user(question="matmul_tiled is verified for N=1024 (1.94 ms vs 14.82 ms, 7.6x faster). Would you like a detailed explanation with a diagram, or another optimization pass?", options=["Explain the tiling and bank-conflict padding with a diagram", "Add vectorized float4 loads next", "No further changes needed"]);
</calls>

### Results
<results>
ask_user: Explain the tiling and bank-conflict padding with a diagram
</results>

### Thought
Provide a clear, thorough, polite technical explanation of arithmetic intensity, `TILE = 32` reuse, boundary zero-padding, and `+1` SRAM bank-conflict elimination, accompanied by a clean Material Design 3 SVG diagram.

### Calls
<calls>
finish(summary="""Implemented `matmul_tiled` in `src/matmul.cu` and verified it on Jetson AGX Thor (`sm_110`, CUDA 12.8): **1.94 ms vs 14.82 ms (7.6x speedup)** at `N = 1024` with `max abs err = 1.2e-6`.

### Why Tiling Works (Arithmetic Intensity)
In `matmul_naive`, computing one element of `C` performs `2N` FLOPs while reading `2N` `float` values (`8N` bytes) from global DRAM — an arithmetic intensity of **0.25 FLOP/byte**, leaving the SMs stalled on memory bandwidth.

With a `32 × 32` shared-memory tile (`TILE = 32`):
1. **Cooperative Load:** Each thread block loads one `32 × 32` tile of `A` and one `32 × 32` tile of `B` into on-chip shared memory (coalesced along `threadIdx.x`). Out-of-bounds threads write `0.0f`, so non-multiples of 32 remain exact without branching inside the inner loop.
2. **32x Data Reuse:** After `__syncthreads()`, every loaded element is reused across all 32 fused multiply-adds (`fmaf`), raising global arithmetic intensity by **32x** (from 0.25 to **8.0 FLOP/byte**).
3. **Barrier Discipline:** A second `__syncthreads()` at the end of each tile iteration guarantees no warp overwrites `sA`/`sB` for tile `t + 1` before peer warps finish reading tile `t`.
4. **Bank-Conflict Padding (`[TILE][TILE + 1]`):** Shared memory is organized into 32 4-byte banks. A `32 × 32` stride puts column elements in the same bank (`(row * 32 + col) % 32 == col % 32`), serializing 32-way bank conflicts. Padding the row stride to `33` shifts each row by one bank (`(row * 33 + col) % 32 == (row + col) % 32`), giving conflict-free parallel access across every warp.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 280" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-slate" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="280" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">Shared-Memory Tiled GEMM &amp; 32-Bank Conflict Elimination</text>
  <text x="28" y="56" font-size="12" fill="#64748B">Global traffic cut by 32x   |   Row stride 33 (= TILE + 1) spreads column reads across all 32 SRAM banks</text>

  <rect x="28" y="78" width="208" height="84" rx="12" fill="#E8F0FE" stroke="#1A73E8" stroke-width="1.5"/>
  <text x="132" y="104" text-anchor="middle" font-size="13" font-weight="600" fill="#174EA6">1. Coalesced Global Load</text>
  <text x="132" y="124" text-anchor="middle" font-size="11.5" fill="#1967D2">sA[ty][tx] &lt;- A[row, t*32+tx]</text>
  <text x="132" y="142" text-anchor="middle" font-size="11.5" fill="#1967D2">sB[ty][tx] &lt;- B[t*32+ty, col]</text>
  <line x1="242" y1="120" x2="270" y2="120" stroke="#64748B" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-slate)"/>

  <rect x="276" y="78" width="208" height="84" rx="12" fill="#FEF7E0" stroke="#F9AB00" stroke-width="1.5"/>
  <text x="380" y="104" text-anchor="middle" font-size="13" font-weight="600" fill="#B06000">2. On-Chip SRAM Reuse</text>
  <text x="380" y="124" text-anchor="middle" font-size="11.5" fill="#B06000">__syncthreads() barrier</text>
  <text x="380" y="142" text-anchor="middle" font-size="11.5" fill="#B06000">32x fmaf(sA[ty][k], sB[k][tx])</text>
  <line x1="490" y1="120" x2="518" y2="120" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>

  <rect x="524" y="78" width="208" height="84" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="628" y="104" text-anchor="middle" font-size="13" font-weight="600" fill="#137333">3. Single Global Store</text>
  <text x="628" y="124" text-anchor="middle" font-size="11.5" fill="#137333">After all N/32 tiles finish</text>
  <text x="628" y="142" text-anchor="middle" font-size="11.5" fill="#137333">C[row, col] = acc</text>

  <rect x="28" y="184" width="340" height="70" rx="12" fill="#FCE8E6" stroke="#EA4335" stroke-width="1.5"/>
  <text x="198" y="210" text-anchor="middle" font-size="12.5" font-weight="600" fill="#B31412">Unpadded [32][32]: stride 32</text>
  <text x="198" y="232" text-anchor="middle" font-size="11.5" fill="#C5221F">Col 0 rows 0..31 all hit Bank 0 -&gt; 32-way stall</text>

  <rect x="392" y="184" width="340" height="70" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="562" y="210" text-anchor="middle" font-size="12.5" font-weight="600" fill="#137333">Padded [32][33]: stride 33</text>
  <text x="562" y="232" text-anchor="middle" font-size="11.5" fill="#137333">Col 0 rows 0..31 map to Banks 0..31 -&gt; 0 conflicts</text>
</svg>
```""");
</calls>
