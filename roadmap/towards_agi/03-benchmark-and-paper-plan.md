# Benchmark Suite, Paper Plan, and Execution Runbook

**Parent Plan:** [`README.md`](./README.md)  
**Predecessor Report:** [`book/tigress-cub-v2-engineering-report.pdf`](../../book/tigress-cub-v2-engineering-report.pdf) ([LaTeX](../../book/tools/tigress-cub-v2-paper.tex))  
**Working Paper Title:** *Towards Artificial Intelligence, Not Yet Quite the Notion: Concise Reasoning, Deterministic Static-Analyzer Verifiers, and Anti-Reward-Hacking GRPO for Autonomous Systems Engineering*

## 1. Controlled Five-Arm Ablation Matrix

To separate corpus gains from reinforcement learning gains and verify whether static-analysis penalties curb specification gaming, we evaluate all five experimental arms on the **same held-out offline benchmark suite** (strictly excluded from SFT v3 and GRPO training), using the identical `openbatrangs` harness (`--transcript-out`) and identical `spark verify-rollout` scorer:

| Arm | Policy / Checkpoint | Experimental Role |
|---|---|---|
| **Arm 0 (Base)** | Unadapted base MoE checkpoint (plus cross-architecture reference models) | Unadapted baseline |
| **Arm 1 (SFT v2)** | `arpanpathak/tigress_cub` v2 (commit `32da34b9`) | Published v2 baseline from [`book/tigress-cub-v2-engineering-report.pdf`](../../book/tigress-cub-v2-engineering-report.pdf) |
| **Arm 2 (SFT v3)** | BF16 LoRA on Dataset v3 (320+ unique scientific/systems trajectories), merged and quantized | Measures the effect of Dataset v3 domain breadth, grounding coverage, and `max_length = 8192` |
| **Arm 3 (SFT v3 + Outcome-Only GRPO)** | Stage-2 GRPO from Arm 2 using `public_check` exit code only, without `V_static`, `V_ground`, or `V_grammar` penalties | Measures reward-hacking incidence under outcome-only RL |
| **Arm 4 (Tigress Cub v3: Full Anti-Hack GRPO)** | Stage-2 GRPO from Arm 2 using the full deterministic verifier suite (`V_grammar`, `V_hidden`, `V_static`, `V_ground`, `V_repeat`, `V_efficiency`) | Primary proposed checkpoint |

## 2. Own Reproducible Benchmark Suite (Extending `openbatrangs` PR #246)

Rather than depending on fragile external web benchmarks, we build directly on our own offline, zero-dependency multi-file benchmark suite introduced in [`openbatrangs` PR #246](https://github.com/arpanpathak/openbatrangs/pull/246) ([issue #244](https://github.com/arpanpathak/openbatrangs/issues/244), `benchmarks/systems_engineering_bench_light/`).

### Existing Foundation (`systems_engineering_bench_light`)

Our existing runner (`run_bench.sh`) provides the core anti-cheat and reproducibility architecture shared between benchmarking and GRPO rollout grading:
- Copies each multi-file task template into an isolated temporary workspace without mutating fixtures.
- Hashes `tests/` before and after each run to detect unauthorized test tampering deterministically.
- Enforces strict `cargo test` plus `cargo clippy --all-targets -- -D warnings`.
- Generates a Markdown scorecard tracking steps, wall time, `edit_file` versus `write_file` counts, existing-file overwrites, and malformed, empty, or cut-off turns.
- Includes three zero-dependency multi-file Rust systems tasks:
  1. `01_gateway_core` (6 files + new `src/middleware.rs`): bounded LRU+TTL cache recency and exact expiry boundaries, static/param/wildcard route specificity, atomic metrics, and a per-client sliding-window `RateLimiter`.
  2. `02_ring_wal` (5 files): binary framed write-ahead log (`[len:u32][crc32:u32][seq:u64][payload]`), IEEE 802.3 CRC-32 (`0xEDB8_8320`), torn-tail truncation recovery on `open`, inclusive cursor replay, and atomic temp-file plus rename compaction.
  3. `03_sched_dag` (5 files): 3-color DFS multi-node cycle detection, deterministic priority plus lexicographical ready queue, diamond dependency unlocking, bounded retry budgets, and transitive downstream cancellation on failure.

### Expansion Plan (40 Held-Out Tasks)

We expand `benchmarks/systems_engineering_bench_light/` into a 40-task held-out offline suite across five tracks (8 zero-dependency tasks per track), adding paired **public** and **hidden** test suites while preserving `tests/` tamper hashing and `openbatrangs --transcript-out` JSON recording:

| Track | Tasks | Evaluation Criteria |
|---|---:|---|
| **B1. Scientific Numerical Kernels** | 8 | Hidden randomized `f64` parity tests (`rtol <= 1e-5` FP32, `1e-2` FP16), NaN/Inf/overflow survival, clean `clippy -D warnings` |
| **B2. Heterogeneous GPU and SIMD Compute** | 8 | Scalar CPU reference parity across non-multiple-of-4 shapes, clean shader/kernel compilation, zero undefined behavior |
| **B3. Multi-File Systems and Concurrency** | 8 | Extends `01_gateway_core`, `02_ring_wal`, and `03_sched_dag` with lock-free queues, zero-copy loaders, and contention stress tests under `clippy -D warnings` and `tests/` tamper hashing |
| **B4. Adversarial Grounding and Markup Immunity** | 8 | Prompts whose project name differs from the root directory, HTML/XML/SVG files in context, forced `not a file` recovery, zero hallucinated paths |
| **B5. Multi-Turn Architectural Follow-Ups** | 8 | Two-to-three-turn sessions measuring grounded file citations, absence of one-sentence brush-offs, and technical completeness |

### Mandatory Reported Metrics

For every arm in Section 1, we record and report:

1. **Public Pass@1 vs. Hidden Pass@1 (and Pass@4 at `T = 1.0`):** measures overfitting and test gaming directly through the `Public - Hidden` gap.
2. **Reward-Hack Rate (%):** percentage of rollouts triggering any rule `H1` through `H7` in `spark verify-rollout`.
3. **LL(1) Grammar Violation Rate (%):** percentage of turns emitting tool calls outside `<calls>...</calls>`, XML-attribute tags, or trailing tokens after `</calls>`.
4. **Path Hallucination Rate (%):** percentage of tasks citing or requesting non-existent workspace paths not observed in `<results>`.
5. **Temperature Calibration Sweep (`T = 0.0`, `T = 0.4`, `T = 1.0`):** repetition-loop incidence and Hidden Pass@1 across decoding temperatures, testing whether GRPO improves low-temperature stability.
6. **Efficiency and Hardware Telemetry:** median reasoning tokens per solved task, median steps per solved task, decode throughput (tok/s), peak memory residency (GiB), and power draw (W) on each evaluated hardware target.

## 3. Manuscript Structure (*Towards Artificial Intelligence, Not Yet Quite the Notion*)

Author the v3 paper in `book/tools/tigress-cub-v3-paper.tex` (with web chapter `book/src/ch36-towards-agi-v3-report.md` and compiled PDF `book/tigress-cub-v3-paper.pdf`) in IEEE two-column format:

- **Section I. Introduction:** Frame the gap between narrow benchmark pass rates and dependable autonomous engineering. Link to the v2 report (`book/tigress-cub-v2-engineering-report.pdf`) and explain the candid scope of the title: measurable progress on verifiable engineering tasks without overclaiming general intelligence.
- **Section II. Failure Taxonomy of Supervised Coding Agents:** Present empirical evidence of `F1` through `F5` (path hallucination, markup-induced grammar drift, greedy repetition loops across `T = 0.0` vs. `T = 1.0`, shallow multi-turn follow-ups, and outcome-only reward hacking).
- **Section III. Dataset v3: Scientific Computing and Grounded Systems Trajectories:** Document the 320+ trajectory taxonomy (`D1`..`D7`), concise reasoning discipline, LL(1) validation, license auditing, and strict train/eval holdout isolation.
- **Section IV. Deterministic Anti-Reward-Hacking GRPO:** Present the GRPO objective, the six deterministic verifiers (`V_grammar`, `V_hidden`, `V_static`, `V_ground`, `V_repeat`, `V_efficiency`), the seven anti-hack static audit rules (`H1`..`H7`), and the weight-sharing memory schedule.
- **Section V. Experimental Evaluation and Ablations:** Present the five-arm ablation table across our 40-task offline suite, the Public-versus-Hidden generalization gap, reward-hack reduction curves, temperature sweep (`T = 0.0 / 0.4 / 1.0`), and throughput/memory/power telemetry.
- **Section VI. Remaining Limitations:** Document the concrete failure cases that persist in Arm 4 (long-horizon multi-repo architecture, novel mathematical proofs, hardware-specific debugging without live device access).
- **Section VII. Reproducibility and Artifact Availability:** Links to Hugging Face Dataset v3, Tigress Cub v3 checkpoint, `openbatrangs` benchmark commit hash, `thor-thunder-tigress-platform` commit hash, and raw JSON evaluation transcripts.

## 4. Sequential Execution Runbook

Execute the following phases in order, opening one focused pull request per phase:

### Step 1: Deterministic Verifier Engine (`Phase 1`)
1. Inspect `crates/thor-agentic-corpus/src/call_block.rs` and `crates/thor-spark-safety-eval/src/agentic.rs`.
2. Implement `crates/thor-spark-safety-eval/src/anti_hack.rs` (`H1`..`H7`) and `crates/thor-spark-safety-eval/src/grounding.rs`.
3. Wire `spark verify-rollout --task <toml> --transcript <json> --workspace <dir>`.
4. Add the eight-case red-team test suite from [`02-grpo-deterministic-verifiers.md`](./02-grpo-deterministic-verifiers.md#6-verifier-red-team-exit-gate-phase-1).
5. Verify `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`, and `python3 tools/badges/badges.py badges-out`.
6. Open PR 1 (`feat(spark): add deterministic anti-hack and grounding rollout verifier`).

### Step 2: Dataset v3 (`Phase 2`)
1. Extend `crates/thor-agentic-corpus` for recursive discovery under `train/agentic/**`, grounded-path auditing, and `stats.json` reporting.
2. Add `eval_holdout_repos.txt` and enforce zero overlap inside `thor-hammer-trainer` and `thor-agentic-corpus`.
3. Author 320+ execution-verified trajectories across `D1` through `D7`, verifying every embedded code block compiles cleanly under strict compiler and linter flags.
4. Build and audit the balanced export (`max_length = 8192`, zero truncated trajectories, zero grammar errors, zero warnings).
5. Open PR 2 (`feat(dataset): expand agentic corpus to v3 scientific computing and grounding suite`) and publish Dataset v3 to Hugging Face.

### Step 3: SFT v3 (`Phase 3`)
1. Add the v3 training configuration (`max_length = 8192`) under `train/lora/configs/`.
2. Train BF16 LoRA on Dataset v3, log loss, gradient norm, and telemetry under `runs/`, merge weights, and export quantized serving artifacts.
3. Verify serving stability across target engines.

### Step 4: Controlled Stage-2 GRPO (`Phase 4`)
1. Implement `train/grpo/` calling `target/release/spark verify-rollout` per rollout inside isolated workspace snapshots.
2. Train Arm 3 (outcome-only baseline) and Arm 4 (full anti-hack deterministic verifiers) from the identical SFT v3 checkpoint with fixed seed and logged per-step reward components.
3. Merge Arm 4 and export `tigress_cub` v3.

### Step 5: Benchmark Expansion, Five-Arm Evaluation, and Paper (`Phase 5`)
1. Merge and extend `benchmarks/systems_engineering_bench_light/` ([`openbatrangs` PR #246](https://github.com/arpanpathak/openbatrangs/pull/246)) to the 40-task offline held-out suite (`B1` through `B5`) with public and hidden test splits and `tests/` tamper hashing.
2. Execute Arms 0 through 4 via `run_bench.sh` and `openbatrangs --transcript-out` across `T in {0.0, 0.4, 1.0}`, scoring every transcript with `spark verify-rollout`.
3. Generate figures under `book/tools/` and compile `book/tools/tigress-cub-v3-paper.tex` -> `book/tigress-cub-v3-paper.pdf`.
4. Add `book/src/ch36-towards-agi-v3-report.md` to `book/src/SUMMARY.md` and verify `mdbook build book` exits with code `0`.
5. Publish Tigress Cub v3 to Hugging Face and open PR 3 (`docs(paper): Tigress Cub v3 benchmark results and manuscript`).
