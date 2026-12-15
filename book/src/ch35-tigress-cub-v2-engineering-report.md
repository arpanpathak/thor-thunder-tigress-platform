# Token-Efficient Reasoning, LL(1) Context-Free Tool Calling, and Selective NVFP4 Serving of Sparse Mixture-of-Experts Models on Unified Edge Memory

**Arpan Pathak**  
Thor Thunder Tigress Systems Platform, December 2026  
Model Checkpoint: [https://huggingface.co/arpanpathak/tigress_cub](https://huggingface.co/arpanpathak/tigress_cub)  
Training Corpus: [https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming](https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming)  
Typeset Two-Column PDF: `book/tigress-cub-v2-engineering-report.pdf`

---

## Abstract

Autonomous software-engineering agents deployed on memory-bandwidth-constrained edge accelerators suffer from three coupled inefficiencies: verbose chain-of-thought (CoT) hedging induced by generic preference alignment, syntactic fragility in nested JSON or shell-heredoc tool invocations, and key-value (KV) cache exhaustion under long-context co-residency. This paper presents *Tigress Cub v2*, a supervised low-rank adaptation (LoRA) and selective NVFP4 quantization of the sparse Mixture-of-Experts (MoE) model `google/gemma-4-26B-A4B-it` (26B total parameters, 4B active per token), trained and evaluated end-to-end on a single NVIDIA Jetson AGX Thor (128 GiB LPDDR5X unified memory, 273 GB/s bandwidth, Blackwell `sm_110` GPU). We formalize a deterministic LL(1) context-free tool-calling grammar over a closed 11-tool terminal alphabet that admits single-pass `O(n)` parsing and eliminates escape-sequence corruption on multi-line source edits. Using assistant-only cross-entropy loss masking and an 8x upsampled multi-turn agentic mixture (1,893 sequences, ~3.25M tokens, maximum sequence length 6,144), BF16 LoRA adaptation converges cleanly over 474 optimizer steps in 5 h 46 m at ~38 W GPU power (final loss 0.8161, gradient norm 0.7183) while keeping MoE router gates and vision weights frozen. Post-merge selective NVFP4 quantization preserves attention, dense MLP, router, vision, and output-head projections in BF16 (17.6 GiB on disk, 18.68 GiB resident weights). We derive the unified-memory KV-cache budget explaining why identical 18.68 GiB checkpoints occupy 61 GiB under BF16 KV caching versus 30 GiB under FP8 KV caching at a 262,144-token context window, enabling dual-model co-residency with 18 GiB headroom. Under controlled deterministic evaluation (`T = 0.0`) in a zero-dependency Rust harness, Tigress Cub v2 exhibits zero backtracking tokens across all tasks, halves overall stall incidence relative to the unadapted NVFP4 baseline (20% vs. 40%), eliminates rejection-recovery stalls (0% vs. 100%), and increases decode throughput on rejection recovery by 49.3% (42.55 vs. 28.50 tok/s).

![Figure 1: Four-layer sovereign execution architecture](figures/tigress-v2-architecture-pipeline.svg)

## I. Introduction

Local execution of large language models inside autonomous software-engineering harnesses shifts the primary performance bottleneck from floating-point compute to memory bandwidth and deterministic protocol adherence. On unified-memory edge platforms such as the NVIDIA Jetson AGX Thor (128 GiB LPDDR5X at 273 GB/s), autoregressive decode latency scales linearly with the bytes transferred per generated token. Every redundant reasoning token emitted inside an internal thought trace directly increases end-to-end latency and accelerates KV-cache exhaustion.

Standard instruction-tuned checkpoints exhibit three recurring structural failures when placed inside deterministic coding harnesses:
1. *Unbounded chain-of-thought hedging:* Generic alignment priors induce repetitive self-questioning loops (such as "wait", "actually", and "let me double check") prior to issuing deterministic inspection commands.
2. *Syntactic fragility in tool serialization:* Nested JSON schemas require recursive string escaping for multi-line source code patches, elevating token count and causing parser failures when payloads contain quotation marks or shell heredocs.
3. *Policy collapse under user rejection:* When a user rejects a prior artifact, unadapted models frequently revert to conversational prose announcements rather than invoking corrective tools in the same turn.

## II. Architectural Constraints and Bandwidth Model

Autoregressive decoding of a sparse MoE transformer on unified memory is strictly memory-bandwidth-bound. For sustained memory bandwidth `B_mem = 273 GB/s`, active parameter bytes read per decoded token `M_active`, and KV-cache residency `M_KV(s)` at sequence length `s`, batch-1 roofline decode throughput satisfies `TPS_max(s) <= B_mem / (M_active + M_KV(s))`. Quantizing routed experts from BF16 to NVFP4 reduces `M_active`, while 5-token Multi-Token Prediction (MTP-5) amortizes weight reads across accepted draft tokens, raising empirical throughput into the 42 to 92 tok/s regime.

## III. Formal Specification of the LL(1) Grammar

Tool invocation is governed by a context-free grammar `G = (V, Sigma, R, S)` terminating every assistant turn with a single `<calls>...</calls>` block and zero trailing tokens. Every non-terminal with multiple productions has pairwise disjoint `FIRST` and `FOLLOW` sets, establishing strict LL(1) determinism: a single-pass recursive-descent parser processes any emission of length `n` in `O(n)` time and `O(1)` stack depth with one token of lookahead (`k = 1`). Multi-line source payloads reside verbatim inside triple-quoted literals, eliminating backslash escape overhead.

## IV. Supervised Policy Adaptation

Training minimizes the assistant-only masked cross-entropy objective over tokens originating inside `<|turn>model` spans; system, user, and `<results>` blocks receive label `-100` and contribute zero gradient. The v2 corpus comprises 1,893 audited sequences (~3.25M tokens): 66 unique agentic trajectories upsampled 8x (528 rows, 28.6% tokens), 430 systems-book sections (37.2% tokens), and 935 primary engineering specifications (34.2% tokens), containing 243 Material Design SVGs (21.2% tokens). Raising `max_length` from 4,096 to 6,144 preserves 100% of multi-turn agentic trajectories without truncation.

With MoE router gates and vision weights frozen, BF16 LoRA (`r = 32`, `alpha = 64`, dropout `0.05`, 37,171,200 trainable parameters or 0.1438%) trained over 474 optimizer steps (2 epochs) in 5 h 46 m 43 s at ~38 W GPU power and 119 GiB peak unified memory. Epoch 1 mean loss (1.1028) decreased to Epoch 2 mean loss (0.9104, minimum window 0.6414, final step 0.8161, gradient norm 0.7183).

![Figure 2: BF16 LoRA optimization dynamics](figures/tigress-v2-training-convergence.svg)

## V. Selective NVFP4 Quantization and Unified Memory Model

Post-merge quantization with NVIDIA Model Optimizer (`modelopt 0.49.0`, 128 stratified calibration sequences) compresses all 128 routed MoE experts per layer to NVFP4 (group-16 scales, 9,249 quantizers) while preserving `self_attn`, dense `mlp`, `router`, `vision_tower`, `embed_vision`, and `lm_head` in BF16 (17.6 GiB on disk, 18.68 GiB resident weights in vLLM).

Because KV-cache residency `M_KV(S, b_kv) = 2 * L * H_kv * d_h * S * b_kv` scales linearly with bytes per element `b_kv`, FP8 KV caching (`b_kv = 1`) halves residency relative to BF16 (`b_kv = 2`). Consequently, identical 18.68 GiB NVFP4 checkpoints occupy ~61 GiB under 0.50 utilization with BF16 KV cache (39.10 GiB KV pool, 12.71x concurrency at 262,144) versus ~30 GiB under 0.25 utilization with FP8 KV cache (8.07 GiB KV pool, 2.62x concurrency at 262,144). Initializing the 0.50-utilization baseline prior to the 0.25-utilization Tigress Cub v2 peer yields a stable dual-model steady state at 103 / 122 GiB used (18 GiB headroom).

![Figure 3: Unified memory address-space map and behavioral gate](figures/tigress-v2-memory-and-eval.svg)

## VI. Experimental Evaluation

Using `spark agentic` (`crates/thor-spark-safety-eval`, 69 passing unit tests, 0 clippy warnings, 0 violations across all five Rust quality rules), both the unadapted `nvidia/Gemma-4-26B-A4B-NVFP4` baseline and `arpanpathak/tigress_cub` v2 were evaluated at `T = 0.0`, seed 42, MTP-5, and 262,144 context:

| Task ID | Baseline NVFP4 Action | Baseline Stall | Baseline tok/s | Tigress Cub v2 Action | v2 Stall | v2 tok/s |
|---|---|---|---:|---|---|---:|
| `01-ring-buffer` | Prose only (`[]`) | Yes | 33.17 | Simulated stdout (`[]`) | Yes | 62.71 |
| `02-api-humility` | `web_search` | No | 67.21 | `ask_user` | No | 41.96 |
| `03-multi-file` | `edit_file` (x2) | No | 92.18 | `edit_file` (x2), `run_command` | No | 83.78 |
| `04-perf-ask` | `read_file` (x1) | No | 58.79 | `read_file` (x3 parallel) | No | 52.24 |
| `05-svg-reject` | Prose only (`[]`) | Yes | 28.50 | `read_file` (x1) | **No** | **42.55** |

Tigress Cub v2 records zero backtracking tokens across all five tasks, halves overall stall rate (20% vs. 40%), eliminates adversarial rejection-recovery stalls (0% vs. 100%, +49.3% throughput), and increases multi-tool batching and proactive edit verification.

## VII. Error Analysis and Conclusion

Two residual token-boundary defects remain: omitting the `<calls>` delimiter on a direct imperative prompt (`01-ring-buffer`) and substituting a semicolon for a comma inside `ask_user` (`02-api-humility`). Both are low-entropy boundary slips suited to a short Stage-2 KL-regularized DPO pass (50 to 100 preference pairs, `beta = 0.1`, `lr = 5e-6`), followed by containerized multi-step evaluation on Terminal-Bench.

**Artifact Availability:** NVFP4 checkpoint at [https://huggingface.co/arpanpathak/tigress_cub](https://huggingface.co/arpanpathak/tigress_cub) (commit `32da34b9`), Apache-2.0 corpus at [https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming](https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming), and Rust `spark agentic` evaluator in PR #74.
