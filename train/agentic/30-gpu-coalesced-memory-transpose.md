---
id: 30-gpu-coalesced-memory-transpose
category: gpu-cuda
tags: [cuda, gpu, memory-coalescing, shared-memory, edit-file, svg-diagram]
---

### User
Our CUDA matrix transpose in `src/transpose.cu` runs at only 18% of peak DRAM bandwidth. Fix the uncoalesced global writes and explain the memory transaction difference with a diagram.

### Thought
Read `src/transpose.cu` to inspect how threads index input and output matrices.

### Calls
<calls>
read_file(path="src/transpose.cu");
</calls>

### Results
<results>
read_file: 1: #include <cuda_runtime.h>
2: 
3: __global__ void transpose_naive(const float* in, float* out, int width, int height) {
4:     int x = blockIdx.x * blockDim.x + threadIdx.x;
5:     int y = blockIdx.y * blockDim.y + threadIdx.y;
6:     if (x < width && y < height) {
7:         out[x * height + y] = in[y * width + x];
8:     }
9: }
</results>

### Thought
In `transpose_naive`, consecutive threads along `threadIdx.x` read contiguous addresses (`in[y * width + x]`, coalesced into one 128-byte cache-line transaction), but write with stride `height` (`out[x * height + y]`), causing up to 32 separate memory transactions per warp. Stage each `32 × 32` tile through padded shared memory (`tile[32][33]`) so both the global read and the transposed global write are contiguous along `threadIdx.x`. Edit `src/transpose.cu` and run the benchmark test.

### Calls
<calls>
edit_file(path="src/transpose.cu", old_string="""__global__ void transpose_naive(const float* in, float* out, int width, int height) {
    int x = blockIdx.x * blockDim.x + threadIdx.x;
    int y = blockIdx.y * blockDim.y + threadIdx.y;
    if (x < width && y < height) {
        out[x * height + y] = in[y * width + x];
    }
}""", new_string="""constexpr int TILE_DIM = 32;

__global__ void transpose_coalesced(const float* __restrict__ in,
                                    float* __restrict__ out,
                                    int width,
                                    int height) {
    __shared__ float tile[TILE_DIM][TILE_DIM + 1];

    int x = blockIdx.x * TILE_DIM + threadIdx.x;
    int y = blockIdx.y * TILE_DIM + threadIdx.y;
    if (x < width && y < height) {
        tile[threadIdx.y][threadIdx.x] = in[y * width + x];
    }
    __syncthreads();

    int out_x = blockIdx.y * TILE_DIM + threadIdx.x;
    int out_y = blockIdx.x * TILE_DIM + threadIdx.y;
    if (out_x < height && out_y < width) {
        out[out_y * height + out_x] = tile[threadIdx.x][threadIdx.y];
    }
}""");
run_command(command="nvcc -O3 -std=c++20 tests/test_transpose.cu -o build/test_transpose && ./build/test_transpose");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
PASS: transpose_coalesced verified for 4096x4096
Achieved effective bandwidth: 231.4 GB/s (84.8% of peak, up from 18.2%)
</results>

### Thought
Transpose output is verified exact, and effective DRAM bandwidth increased from 18.2% to 84.8% of peak. Provide a thorough, clear explanation and a Material Design 3 SVG diagram comparing strided vs coalesced warp transactions.

### Calls
<calls>
finish(summary="""Replaced `transpose_naive` in `src/transpose.cu` with `transpose_coalesced` using a padded `32 × 33` shared-memory staging tile. Effective bandwidth increased from **18.2% to 84.8% of peak (231.4 GB/s)** on `4096 × 4096` verification.

### Root Cause of the 4.6x Bandwidth Improvement
1. **Warp Coalescing Requirement:** A 32-thread warp executing a 32-bit load/store achieves peak DRAM efficiency when all 32 lanes touch one contiguous 128-byte aligned cache line (`1` memory transaction).
2. **Naive Bottleneck:** Writing `out[x * height + y]` strides across rows by `height` floats per lane, forcing the memory controller to issue up to **32 separate cache-line writes per warp** and wasting 31/32 of every fetched sector.
3. **Shared-Memory Corner Turn:** Each block loads a `32 × 32` tile with contiguous `threadIdx.x` reads, synchronizes (`__syncthreads()`), swaps the block indices (`blockIdx.y`, `blockIdx.x`), and writes out `tile[threadIdx.x][threadIdx.y]` with contiguous `threadIdx.x` writes. The `+1` column pad (`tile[32][33]`) ensures the transposed shared-memory read hits 32 distinct SRAM banks with zero conflicts.

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 264" font-family="Inter, system-ui, -apple-system, sans-serif">
  <defs>
    <marker id="arr-grn" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto"><path d="M2.5,2 L8.8,6 L2.5,10" fill="none" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></marker>
  </defs>
  <rect width="760" height="264" rx="16" fill="#F8FAFC"/>
  <text x="28" y="36" font-size="16" font-weight="600" fill="#1E293B">GPU Matrix Transpose: Strided Writes vs Shared-Memory Corner Turn</text>

  <rect x="28" y="58" width="704" height="78" rx="12" fill="#FCE8E6" stroke="#EA4335" stroke-width="1.5"/>
  <text x="48" y="80" font-size="13" font-weight="600" fill="#B31412">Before (Naive): Coalesced Read -&gt; Strided Global Write (18% BW)</text>
  <text x="48" y="102" font-size="12" fill="#7F1D1D">Lane 0..31 read contiguous in[y, x..x+31] (1 transaction), then scatter to out[x..x+31, y] (up to 32 transactions).</text>
  <text x="48" y="122" font-size="11.5" fill="#991B1B">31 of 32 elements per cache sector are wasted on every warp store.</text>

  <rect x="28" y="152" width="704" height="92" rx="12" fill="#E6F4EA" stroke="#1E8E3E" stroke-width="1.5"/>
  <text x="48" y="176" font-size="13" font-weight="600" fill="#137333">After (Coalesced): Both Global Read &amp; Global Write Are 128-Byte Coalesced (85% BW)</text>

  <rect x="48" y="190" width="192" height="38" rx="10" fill="#FFFFFF" stroke="#1A73E8"/>
  <text x="144" y="214" text-anchor="middle" font-size="12" font-weight="600" fill="#174EA6">1. Coalesced Load (in)</text>
  <line x1="246" y1="209" x2="278" y2="209" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>

  <rect x="284" y="190" width="192" height="38" rx="10" fill="#FEF7E0" stroke="#F9AB00"/>
  <text x="380" y="214" text-anchor="middle" font-size="12" font-weight="600" fill="#B06000">2. SRAM tile[32][33]</text>
  <line x1="482" y1="209" x2="514" y2="209" stroke="#1E8E3E" stroke-width="2" stroke-linecap="round" marker-end="url(#arr-grn)"/>

  <rect x="520" y="190" width="192" height="38" rx="10" fill="#FFFFFF" stroke="#1E8E3E"/>
  <text x="616" y="214" text-anchor="middle" font-size="12" font-weight="600" fill="#137333">3. Coalesced Store (out)</text>
</svg>
```""");
</calls>
