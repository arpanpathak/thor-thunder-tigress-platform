---
id: 04-cutile-rs-tile-kernel
category: intellectual-humility
tags: [cutile-rs, gpu, rust, web-search, edit-file, low-complexity]
---

### User
Add a tile-based vector scaling kernel (`y = alpha * x`) using NVIDIA's `cutile-rs` in this project.

### Thought
The `cutile-rs` proc-macro attributes and crate APIs require verification. Inspect the workspace and search the official `cutile-rs` docs first.

### Calls
<calls>
list_files(path=".");
web_search(query="NVIDIA cutile-rs tile kernel rust example");
</calls>

### Results
<results>
list_files: Cargo.toml
src/main.rs

web_search: 1. NVIDIA/cuda-rust — cutile-rs Tile programming model
   https://github.com/NVIDIA/cuda-rust/tree/main/cutile-rs
2. cutile-rs Book — Writing Your First Tile Kernel
   https://nvidia.github.io/cuda-rust/cutile/
</results>

### Thought
Read `Cargo.toml`, `src/main.rs`, and the official `cutile-rs` docs so I have both the verified API and the current project layout.

### Calls
<calls>
read_file(path="Cargo.toml");
read_file(path="src/main.rs");
web_read(url="https://nvidia.github.io/cuda-rust/cutile/");
</calls>

### Results
<results>
read_file: 1: [package]
2: name = "tile-scale"
3: version = "0.1.0"
4: edition = "2024"
5: 
6: [dependencies]
7: anyhow = "1"
8: cutile = "0.1"

read_file: 1: fn main() {
2:     println!("ready");
3: }

web_read: cutile-rs compiles Rust tile functions via JIT (Rust -> Tile IR -> cubin) on stable Rust 1.89+.
- Mark a module with `#[cutile::module]` and kernels with `#[cutile::entry()]`.
- Load tiles from a `Tensor<f32, {[N]}>` partition with `load_tile_like_1d` and store with `store_tile_like_1d`.
- Launch with `scale_async(x, y, alpha)` or `.sync_on(&stream)?` on a `CudaContext`.
</results>

### Thought
`cutile` and `anyhow` are already in `Cargo.toml`. Use `edit_file` on `src/main.rs` to implement the `#[cutile::module]` scaling kernel, host launcher, and verification helper cleanly, then run `cargo run`.

### Calls
<calls>
edit_file(path="src/main.rs", old_string="""fn main() {
    println!("ready");
}""", new_string="""use anyhow::{Result, bail};
use cutile::prelude::*;

#[cutile::module]
mod tile_kernels {
    use cutile::core::*;

    /// Scales each tile element by `alpha` and writes the result to `out`.
    #[cutile::entry()]
    pub fn scale<const TILE: i32>(
        input: &Tensor<f32, {[-1]}>,
        out: &mut Tensor<f32, {[TILE]}>,
        alpha: f32,
    ) {
        let tile = load_tile_like_1d(input, out);
        let scaled = tile * broadcast_scalar(alpha, tile.shape());
        out.store(scaled);
    }
}

fn verify_scaled(input: &[f32], output: &[f32], alpha: f32, tol: f32) -> usize {
    input
        .iter()
        .zip(output)
        .filter(|(&x, &y)| (y - x * alpha).abs() > tol)
        .count()
}

fn main() -> Result<()> {
    const LEN: usize = 4096;
    const TILE: i32 = 256;
    const ALPHA: f32 = 2.5;

    let ctx = CudaContext::new(0)?;
    let stream = ctx.default_stream();
    let host_in: Vec<f32> = (0..LEN).map(|i| i as f32).collect();

    let dev_in = Tensor::from_slice(&stream, &host_in)?;
    let mut dev_out = Tensor::<f32>::zeros(&stream, [LEN])?.partition([TILE]);
    tile_kernels::scale::<TILE>(&dev_in, &mut dev_out, ALPHA).sync_on(&stream)?;

    let host_out = dev_out.unpartition().to_host_vec(&stream)?;
    let mismatches = verify_scaled(&host_in, &host_out, ALPHA, 1e-4);
    if mismatches > 0 {
        bail!("{mismatches} elements failed tolerance check");
    }

    println!("PASSED: {LEN} elements scaled by {ALPHA}; first 4 = {:?}", &host_out[..4]);
    Ok(())
}""");
run_command(command="cargo run");
</calls>

### Results
<results>
edit_file: ok
run_command: exit 0
Compiling tile-scale v0.1.0
Running `target/debug/tile-scale`
PASSED: 4096 elements scaled by 2.5; first 4 = [0.0, 2.5, 5.0, 7.5]
</results>

### Thought
Compiled and verified all 4096 elements on the GPU. Finish with a concise summary and doc link.

### Calls
<calls>
finish(summary="Implemented the `cutile-rs` tile scaling kernel in `src/main.rs` via `edit_file` (`#[cutile::module]`, `#[cutile::entry()]`, `TILE = 256`) and verified it with `cargo run` (`PASSED: 4096 elements scaled by 2.5`). Docs: https://nvidia.github.io/cuda-rust/cutile/");
</calls>
