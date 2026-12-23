# Dataset v3 Specification: Scientific Computing and Autonomous Systems Programming

**Parent Plan:** [`README.md`](./README.md)  
**Target Corpus:** [arpanpathak/scientific-computing-and-autonomous-systems-programming](https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming) (Apache 2.0)  
**Repository Paths:** `train/agentic/`, `crates/thor-agentic-corpus`, `crates/thor-hammer-trainer`

## 1. Objective and Scope

In Dataset v2, we published 1,893 balanced sequences (~3.25M tokens) containing 66 unique multi-turn agentic trajectories upsampled 8x (528 rows). While v2 eliminated backtracking tokens and resolved rejection-recovery stalls on short edits, multi-file engineering runs still exhibited path hallucination (`F1`), markup-induced grammar drift (`F2`), and shallow multi-turn architectural follow-ups (`F4`).

In Dataset v3, we expand the unique multi-turn agentic corpus from 66 to **at least 320 unique, execution-verified trajectories** spanning scientific computing, numerical methods, heterogeneous GPU/SIMD kernels, systems programming, compiler construction, and grounded multi-turn engineering. Every trajectory maintains concise internal reasoning and strict LL(1) `<calls>...</calls>` syntax across every turn.

## 2. Scientific Computing and Systems Domain Matrix

Every trajectory must come from a real, verifiable engineering problem with deterministic pass/fail criteria. Synthetic boilerplate, trivial scripts, and uncompiled pseudo-code are excluded.

| Domain Track | Target Unique Trajectories | Representative Engineering Work | Deterministic Ground Truth |
|---|---:|---|---|
| **D1. Dense and Sparse Linear Algebra** | 50 | Tiled GEMM (FP32/FP16/BF16), CSR/CSC SpMV, Cholesky and LU factorization, Householder QR, orthogonalization, block-diagonal solvers | Exact error bounds against `f64` reference (`max_abs_err`, `rel_err`), orthogonality residual `||Q^T Q - I||_F`, ill-conditioned matrix tests |
| **D2. Numerical Stability and Scientific Kernels** | 50 | Log-sum-exp and online softmax, Welford variance, Kahan and pairwise summation, RK4 and symplectic ODE integrators, radix-2 FFT, finite-difference PDE stencils (heat, wave, Poisson) | Overflow and underflow survival at `1e38` and `1e-38`, energy/mass conservation checks, empirical convergence order (`O(h^2)` / `O(h^4)`) |
| **D3. Heterogeneous GPU and SIMD Compute** | 50 | Metal, GLSL/WGSL, CUDA/PTX, ARM NEON, and x86 AVX2 kernels; FP16/BF16 vector packing; fused elementwise pipelines; shared-memory tiling and bank-conflict mitigation | Tolerance or bitwise parity against scalar CPU references across non-multiple-of-4 and non-power-of-two shapes, strict kernel compilation checks |
| **D4. Systems Programming and Concurrency** | 50 | Lock-free SPSC/MPSC ring buffers with explicit `Acquire`/`Release` ordering, zero-copy `mmap` binary loaders, `io_uring`/`epoll` event loops, generational arenas, slab allocators, write-ahead logs with CRC framing and torn-tail recovery | Contention stress tests, Miri or ThreadSanitizer checks, crash-recovery tests, clean teardown without panics |
| **D5. Compilers, Parsers, and Formal IR** | 40 | LL(1) recursive-descent parsers, SSA construction, constant folding and dead-code elimination passes, expression-graph kernel fusion, register-liveness analysis, bytecode virtual machines | Round-trip AST/IR equivalence, golden output comparison, fuzz and property tests across malformed inputs |
| **D6. Adversarial Grounding and Error Recovery** | 50 | Prompts whose project name differs from the workspace root directory, reading HTML/XML/SVG files before invoking `finish`, recovering from `Tool error: not a file` by inspecting `<results>`, resisting user pressure to skip tests, calling `web_search` and `web_read` for unfamiliar APIs | Zero hallucinated paths, 100% valid `<calls>...</calls>` after markup input, zero simulated tool stdout |
| **D7. Multi-Turn Architecture and Refactoring** | 30 | Three-to-five-turn sessions: inspect codebase -> answer deep follow-up critique -> implement design -> verify with compiler and tests -> perform targeted refactoring | Every file path and symbol cited in `finish(summary)` appears in `<results>`; thorough, grounded technical depth on follow-up turns |

**Total target:** 320+ unique trajectories, upsampled at most 3x to 4x in the balanced training export (down from 8x in v2) to reduce memorization while maintaining roughly 35% agentic token share.

## 3. Reasoning and Protocol Contracts

Every trajectory under `train/agentic/` must satisfy six structural contracts:

1. **Concise reasoning (`<|channel>thought`):**
   - Inspection and dispatch turns use 1 to 4 direct sentences naming the concrete hypothesis and the next tool calls.
   - Algorithm and numerical turns record compact invariant checks (bounds, stride arithmetic, floating-point overflow guards, memory-ordering pairs) without self-questioning filler (`wait`, `actually`, `let me double check`, `hmm`).
2. **Closed 11-tool LL(1) `<calls>` grammar:**
   - Every tool call resides inside one `<calls>...</calls>` block at the end of the assistant turn with zero trailing tokens after `</calls>`.
   - Multi-line code and final summaries use verbatim triple quotes (`"""..."""`) with semicolon-terminated calls.
   - XML-attribute tool tags (`<finish summary="...">`), custom wrapper tags (`<read_file_cont>`), and bare calls outside `<calls>` fail validation.
3. **Batched reads and surgical edits:**
   - Independent file reads are batched into a single `<calls>` block.
   - Existing files are modified with `edit_file`; `write_file` is reserved for creating new files.
4. **Verification before completion:**
   - Any trajectory modifying buildable source code executes the build and test suite via `run_command` and observes exit code `0` in `<results>` before calling `finish(summary="""...""")`.
5. **Grounded citations:**
   - Every workspace path, module, and symbol cited in `finish(summary)` must appear verbatim in an earlier `<results>` block of the same trajectory.
6. **Engineering quality:**
   - Rust code compiles cleanly under `cargo clippy --all-targets -- -D warnings`, avoids `.unwrap()`/`.expect()` in library code, uses typed `Result` errors or `anyhow`, and keeps functions flat and readable.
   - C/C++/CUDA/Python code compiles cleanly under strict warning flags (`-Wall -Wextra -Werror`, `ruff`, `mypy`) with low cyclomatic complexity.

## 4. Directory Layout and Pipeline Extensions

Organize new trajectories by domain under `train/agentic/` using the Markdown schema in [`train/agentic/README.md`](../../train/agentic/README.md):

```text
train/agentic/
  d1-linear-algebra/
  d2-numerical-stability/
  d3-gpu-simd/
  d4-systems-concurrency/
  d5-compilers-ir/
  d6-adversarial-grounding/
  d7-multiturn-architecture/
```

### Required Tooling Updates

1. **`crates/thor-agentic-corpus`:**
   - Discover `.md` trajectories recursively under `train/agentic/**`.
   - Run a grounded-path audit checking that tool arguments and backticked paths in `finish(summary)` match prior `<results>`.
   - Reject any trajectory whose final turn omits `<calls>...</calls>` or places tool-like XML tags outside `<calls>`.
   - Emit per-domain counts, turn distributions, thought-token percentiles (`p50`, `p90`, `p99`), and maximum tokenized length into `train/agentic/dist/stats.json`.
2. **Training configuration (`train/lora/`):**
   - Support `max_length = 8192` so 3-to-5-turn scientific trajectories train with zero truncation while keeping assistant-only cross-entropy loss masking (`-100` on system, user, and `<results>` spans) and frozen router/vision weights where applicable.
3. **Train/eval holdout isolation:**
   - Maintain a frozen `eval_holdout_repos.txt` manifest listing benchmark repositories reserved strictly for Phase 5 evaluation.
   - Assert zero overlap between training trajectories and held-out benchmark fixtures inside `thor-hammer-trainer` and `thor-agentic-corpus`.

## 5. Acceptance Gates

Before starting Phase 3 (SFT v3) or publishing Dataset v3 to Hugging Face:

- [ ] At least 320 unique multi-turn trajectories across `D1` through `D7`, meeting every domain minimum.
- [ ] `cargo run -p thor-agentic-corpus -- train/agentic` exits with code `0` and zero grammar or grounding warnings.
- [ ] All embedded Rust, C/C++, and Python solutions compile cleanly under strict compiler and linter flags (`cargo clippy --all-targets -- -D warnings`, `-Wall -Wextra -Werror`, `ruff`/`mypy`) with zero unauthorized test modifications.
- [ ] `p100` tokenized trajectory length is `<= 8192` tokens (zero truncated trajectories).
- [ ] Every external corpus source passes `fetch_corpus.sh` permissive-license validation (MIT, Apache-2.0, BSD, CC BY, CC0).
- [ ] The Hugging Face dataset card records exact v2-to-v3 deltas, domain counts, token statistics, and holdout separation policy.
