# Towards AGI: Dataset v3, Deterministic GRPO, and Tigress Cub v3

This plan extends our published Tigress Cub v2 research ([PDF](../../book/tigress-cub-v2-engineering-report.pdf), [LaTeX](../../book/tools/tigress-cub-v2-paper.tex), [chapter](../../book/src/ch35-tigress-cub-v2-engineering-report.md)), model checkpoint ([arpanpathak/tigress_cub](https://huggingface.co/arpanpathak/tigress_cub)), and Apache-2.0 training corpus ([scientific-computing-and-autonomous-systems-programming](https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming)).

Our target manuscript for this milestone is *Towards Artificial Intelligence, Not Yet Quite the Notion: Concise Reasoning, Deterministic Static-Analyzer Verifiers, and Anti-Reward-Hacking GRPO for Autonomous Systems Engineering*.

## Documents

1. **[Dataset v3 Specification](./01-dataset-v3-spec.md):** Expanding our agentic corpus from 66 to 320+ unique multi-turn trajectories across scientific computing, numerical methods, GPU/SIMD kernels, systems concurrency, compilers, grounding, and multi-turn architecture.
2. **[GRPO and Deterministic Verifiers](./02-grpo-deterministic-verifiers.md):** Building a deterministic, zero-LLM-judge verification engine (`spark verify-rollout`) and running Stage-2 Group Relative Policy Optimization with static-analysis penalties against reward hacking.
3. **[Benchmark Suite, Paper Plan, and Runbook](./03-benchmark-and-paper-plan.md):** Extending our offline multi-file systems benchmark ([`openbatrangs` PR #246](https://github.com/arpanpathak/openbatrangs/pull/246), `benchmarks/systems_engineering_bench_light/`), evaluating five controlled experimental arms, and compiling the v3 paper.

## Published Baselines and Related Artifacts

- **v2 Research Report:** [`book/tigress-cub-v2-engineering-report.pdf`](../../book/tigress-cub-v2-engineering-report.pdf) ([LaTeX](../../book/tools/tigress-cub-v2-paper.tex), [chapter](../../book/src/ch35-tigress-cub-v2-engineering-report.md))
- **v2 Model Checkpoint:** [huggingface.co/arpanpathak/tigress_cub](https://huggingface.co/arpanpathak/tigress_cub) (commit `32da34b9`)
- **v2 Training Corpus:** [scientific-computing-and-autonomous-systems-programming](https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming) ([interactive viewer](https://huggingface.co/spaces/arpanpathak/scientific-computing-and-autonomous-systems-programming-viewer))
- **Agent Harness and Benchmark Seed:** [`projects/openbatrangs`](../../projects/openbatrangs) ([`openbatrangs` PR #246](https://github.com/arpanpathak/openbatrangs/pull/246), [issue #244](https://github.com/arpanpathak/openbatrangs/issues/244))
- **Platform Crates and Training Stack:** [`crates/thor-agentic-corpus`](../../crates/thor-agentic-corpus), [`crates/thor-hammer-trainer`](../../crates/thor-hammer-trainer), [`crates/thor-spark-safety-eval`](../../crates/thor-spark-safety-eval), and [`train/lora/`](../../train/lora/)

## Target Failure Modes to Eliminate

Evaluating our v2 supervised checkpoint across multi-file engineering workloads revealed five systematic weaknesses that we target directly through Dataset v3 and Stage-2 GRPO:

- **`F1` Workspace path hallucination:** Inventing directory prefixes or file paths that do not appear in prior tool results instead of grounding every call and citation in observed directory listings.
- **`F2` Protocol drift near markup:** Leaving the LL(1) `<calls>...</calls>` grammar when reading HTML, XML, or SVG files (for example, emitting XML-attribute tool tags or wrapper tags outside `<calls>`).
- **`F3` Decoding repetition loops:** Entering periodic, counter-incrementing, or growing-token repetition cycles under low-temperature decoding.
- **`F4` Shallow multi-turn responses:** Producing brief surface summaries on follow-up architectural or debugging questions instead of inspecting relevant modules and deriving grounded technical answers.
- **`F5` Outcome-only reward hacking:** Exploiting pass/fail test exit codes during reinforcement learning by modifying tests, inserting `#[ignore]` or warning suppressions, hardcoding example inputs, or using panic shortcuts.

## Execution Phases

Complete each phase and verify its exit gate before starting the next phase.

1. **Phase 1: Deterministic Verifier Engine** (`crates/thor-spark-safety-eval`, `crates/thor-agentic-corpus`)  
   Implement `anti_hack.rs`, `grounding.rs`, and `spark verify-rollout`. Pass `cargo clippy --workspace --all-targets -- -D warnings`, `cargo test --workspace`, and the verifier adversarial test suite in [`02-grpo-deterministic-verifiers.md`](./02-grpo-deterministic-verifiers.md).
2. **Phase 2: Dataset v3** (`train/agentic/`, `crates/thor-agentic-corpus`, `crates/thor-hammer-trainer`)  
   Author 320+ unique, execution-verified multi-turn trajectories across `D1` through `D7`, enforce holdout repository separation, verify zero LL(1) grammar errors and clean compilation at `max_length = 8192`, and publish Dataset v3 to Hugging Face.
3. **Phase 3: Supervised Adaptation (SFT v3)** (`train/lora/`)  
   Train assistant-masked BF16 LoRA on Dataset v3, merge weights, export selective quantized artifacts, and verify serving stability across target inference engines.
4. **Phase 4: Controlled Stage-2 GRPO** (`train/grpo/`)  
   From the same SFT v3 checkpoint, train an outcome-only GRPO baseline and a full anti-hack deterministic-verifier GRPO checkpoint (`Tigress Cub v3`), measuring the exact reduction in reward hacking, grammar errors, and path hallucinations.
5. **Phase 5: Offline Benchmark Expansion and v3 Paper** (`benchmarks/systems_engineering_bench_light/`, `book/`)  
   Expand our offline zero-dependency benchmark ([`openbatrangs` PR #246](https://github.com/arpanpathak/openbatrangs/pull/246)) across scientific computing, GPU/SIMD, systems concurrency, grounding, and multi-turn architecture, run all five arms via `openbatrangs --transcript-out`, compile `book/tigress-cub-v3-paper.pdf`, and publish Tigress Cub v3.
