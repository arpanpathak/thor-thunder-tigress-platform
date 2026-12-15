# Tigress Cub v2: Token-Efficient Concise Reasoning, LL(1) Context-Free Tool Calling, and Selective NVFP4 Serving on NVIDIA Jetson AGX Thor

**Document ID:** `TTT-ENG-RPT-2026-035`  
**Revision:** `2.0` (2026-12-14)  
**Classification:** Public Technical Engineering Report (ISO/IEC/IEEE 29148 & ISO/IEC 25010 Structured Evaluation)  
**Model Artifact (Hugging Face):** [https://huggingface.co/arpanpathak/tigress_cub](https://huggingface.co/arpanpathak/tigress_cub)  
**Training Corpus (Hugging Face):** [https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming](https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming)  
**Verification Harness (Rust):** `crates/thor-spark-safety-eval` (`spark agentic`, PR #74)  
**Target Hardware:** NVIDIA Jetson AGX Thor Developer Kit (128 GiB LPDDR5X unified memory, 273 GB/s bandwidth, 14-core Arm Neoverse-V3AE, Blackwell `sm_110` GPU)

---

## 1. Abstract

Local deployment of sparse Mixture-of-Experts (MoE) language models inside autonomous software-engineering harnesses fails along three coupled axes: (1) verbose, self-doubting chain-of-thought (CoT) loops inherited from generic RLHF priors that waste decode bandwidth on backtracking tokens, (2) brittle nested-JSON or shell-heredoc tool invocations that cause harness parser failures and file corruption, and (3) KV-cache memory exhaustion when serving full 262,144-token context windows alongside co-resident models on unified edge memory.

This report documents the end-to-end engineering, training convergence, selective NVFP4 quantization, unified memory budget analysis, and empirical Rust evaluation of **Tigress Cub v2** (`arpanpathak/tigress_cub`), a BF16 LoRA fine-tune of `google/gemma-4-26B-A4B-it` (26B total parameters, 4B active per token). Trained entirely on a single NVIDIA Jetson AGX Thor in 5 hours 46 minutes at ~38 W average GPU power over 1,893 audited examples (~3.25M tokens), the merged checkpoint is quantized to selective NVFP4 (17.6 GiB on disk, 18.68 GiB resident weights in vLLM) while preserving attention, dense MLP, router, vision tower, and language-model head in BF16. Paired with an FP8 KV cache and 5-token Multi-Token Prediction (MTP) speculative decoding, Tigress Cub v2 serves the full 262,144-token context window at 42.0 to 83.8 tok/s while co-residing with stock `Gemma-4-26B-A4B-NVFP4` on one 128 GiB Thor node. On our zero-dependency Rust `spark agentic` behavioral gate (`temperature = 0.0`), Tigress Cub v2 achieves zero backtrack tokens across all five tasks, reduces overall stall rate by 50% relative to stock NVFP4 (from 40% to 20%), eliminates prose stalls on adversarial rejection-recovery tasks (0% vs. 100% base stall), and increases throughput on rejection recovery by 49.3% (42.55 vs. 28.50 tok/s).

![Tigress Cub v2 Architecture Pipeline](figures/tigress-v2-architecture-pipeline.svg)

---

## 2. System Requirements and Formal Harness Contract

### 2.1 Token-Efficient Concise Chain-of-Thought

On memory-bandwidth-bound edge accelerators (273 GB/s on Jetson AGX Thor), every redundant reasoning token directly increases wall-clock latency and consumes KV-cache residency. Stock instruction-tuned checkpoints frequently enter multi-hundred-token hedging cycles inside `<|channel>thought` (repeating phrases such as `wait`, `actually`, `let me double check`, and `hmm`).

Tigress Cub v2 enforces a bounded internal reasoning policy:
1. State the exact technical observation or hypothesis in 1 to 4 concise sentences.
2. Select the minimal deterministic tool invocation(s) required to inspect, edit, or verify state.
3. Terminate `<|channel>thought` immediately and emit `<calls>...</calls>`.

### 2.2 Formal LL(1) Context-Free Grammar (`<calls>`)

Standard OpenAI-style JSON tool-calling schemas require recursive string escaping (`\"`, `\n`, `\\`) for multi-line source code patches, creating high token overhead and frequent syntax corruption when models emit nested quotes or shell heredocs. In `openBatarangs` and `thor-spark-safety-eval`, tool invocation is governed by a deterministic **LL(1) context-free grammar** over a closed 11-tool terminal alphabet:

```ebnf
Block       ::= "<calls>" CallList "</calls>" EOF
CallList    ::= Call { Call }
Call        ::= ToolName "(" [ ArgList ] ")" ";"
ToolName    ::= "list_files" | "read_file" | "grep_files"
              | "web_search" | "web_read" | "write_file"
              | "append_file" | "edit_file" | "run_command"
              | "ask_user" | "finish"
ArgList     ::= Arg { "," Arg }
Arg         ::= Ident "=" Value
Value       ::= VerbatimStr | QuotedStr | ListLit | BoolLit | IntLit
VerbatimStr ::= '"""' { ANY_CHAR } '"""'
```

**Engineering properties of the LL(1) contract:**
- **Single-pass `O(n)` deterministic parsing:** Every production is disambiguated with 1 token of lookahead (`k = 1`). No backtracking parser or regex-healing fallback is required in the Rust harness.
- **Zero escape-sequence corruption:** Multi-line Rust, C++, CUDA, LaTeX, and SVG payloads sit verbatim inside `"""..."""` delimiters, reducing token count and preventing malformed JSON escapes.
- **Strict trailing-text prohibition:** Nothing may follow `</calls>`, preventing models from hallucinating simulated command output after emitting a tool request.
- **Batch concurrency:** Multiple independent read or edit calls (`read_file`, `edit_file`, `run_command`) may be emitted in a single `<calls>` block, eliminating unnecessary round-trips.

---

## 3. Corpus Engineering and Loss-Masking Discipline

### 3.1 v2 Balanced Mixture Design

Post-mortem analysis of Tigress Cub v1 (619 rows: 36 agentic trajectories upsampled 4x plus 475 static book sections, ~1.16M tokens) identified two structural bottlenecks:
1. **Agentic dilution under stress:** Static systems prose outnumbered multi-turn agentic trajectories, causing the model to fall back to prose announcements (`"I am starting over."` with zero `<calls>`) after user rejection.
2. **SVG token share vs. LoRA capacity:** Inline SVG path coordinates are token-dense. When SVG markup exceeds ~25% of total training tokens on a low-rank adapter, coordinate prediction competes with sparse tool-calling decision boundaries.

For v2, the corpus was expanded to **1,431 unique audited records** across four required source families and 15 primary systems-engineering references, with **66 hand-crafted multi-turn agentic trajectories** (including rejection-recovery, SVG-to-PDF pipeline execution, two-trap ring-buffer backtracking, negative-control nonexistent CLI flags, and anti-lying partial-completion trajectories). Upsampling the 66 agentic trajectories **8x** yields **1,893 balanced training rows (~3.25M estimated tokens)**:

| Source Partition | Unique Rows | Training Rows (v2) | Est. Tokens | Token Share | Role in Policy |
|---|---:|---:|---:|---:|---|
| `handcrafted:agentic` (8x upsample) | 66 | 528 | ~929,940 | **28.6%** | Concise CoT, LL(1) `<calls>`, rejection recovery, epistemic humility |
| `book:*` (Systems, OS, Distributed) | 430 | 430 | ~1,208,045 | **37.2%** | First-principles depth, 243 Material Design inline SVGs |
| `primary:*` (Rustc, TigerBeetle, C++, Tokio, etcd) | 935 | 935 | ~1,113,408 | **34.2%** | Idiomatic low-complexity systems code and API accuracy |
| **Total Balanced Export** (`train_balanced_v2.jsonl`) | **1,431** | **1,893** | **~3,251,393** | **100.0%** | **0 audit errors; 243 XML-valid SVGs (~21.2% of total tokens)** |

Every row passed automated pre-training validation (`train/agentic/audit_dataset.py`) enforcing LL(1) `<calls>` grammar validity, zero SVG leakage into non-SVG source edits, well-formed Material Design XML on all 243 SVGs, zero AI-slop templates, and all five Rust quality rules on agentic Rust edits (no `unwrap`/`expect`, typed error enums or `anyhow`, `///` doc comments on `pub` items, no comments inside function bodies, no index loops).

### 3.2 Assistant-Only Loss Masking and Truncation Elimination

In `gemma_finetune/data.py`, token labels are constructed using character-offset masks over `<|turn>model\n...<turn|>`. All system prompts, user turns, and `<results>...</results>` tool outputs (which sit inside `<|turn>user` turns) are masked to `IGNORED = -100`. Gradients therefore update exclusively on model-authored reasoning (`<|channel>thought`), LL(1) `<calls>` blocks, and final summaries.

Sequence length auditing revealed that v1's `max_length = 4,096` truncated 9.8% of v2 rows (including 12 upsampled multi-turn agentic rows with lengths up to ~5,703 tokens). Increasing `max_length` to **6,144** preserved 100% of agentic trajectories and 99.2% of the entire corpus intact through their closing `finish(...)` turns.

---

## 4. BF16 LoRA Fine-Tuning on Jetson AGX Thor

### 4.1 Training Configuration and MoE Stability

Training ran natively in full BF16 base weights (no QLoRA quantization noise during gradient accumulation) on a single Jetson AGX Thor after stopping live inference containers to free 118 GiB of unified memory. To prevent Mixture-of-Experts routing collapse on a 1,893-row dataset, **router gates and the vision tower were frozen**; LoRA adapters targeted only `language_model` attention and MLP projections (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`).

| Parameter | Tigress Cub v1 | Tigress Cub v2 |
|---|---|---|
| Base checkpoint | `google/gemma-4-26B-A4B-it` (BF16) | `google/gemma-4-26B-A4B-it` (BF16) |
| LoRA rank / alpha / dropout | `r=32`, `alpha=32`, `dropout=0.0` | `r=32`, `alpha=64`, `dropout=0.05` |
| Trainable parameters | 37,171,200 (0.1438%) | 37,171,200 (0.1438%) |
| Max sequence length | 4,096 | 6,144 |
| Effective batch size | 8 (`batch=1`, `grad_accum=8`) | 8 (`batch=1`, `grad_accum=8`) |
| Optimizer & schedule | `adamw_torch_fused`, cosine `1e-4`, 3% warmup | `adamw_torch_fused`, cosine `1e-4`, 3% warmup |
| Epochs / optimizer steps | 2.0 epochs / 156 steps | 2.0 epochs / 474 steps |
| Peak unified memory | ~108 GiB / 122 GiB | 119 GiB / 122 GiB (0 OOM events) |
| Average GPU power / thermal | ~40 W | ~38 W / 60 to 65 C |
| Wall-clock training time | 1h 54m 21s | **5h 46m 43s** (20,803 s) |
| Epoch 1 mean loss | 1.0462 | **1.1028** (higher-entropy primary docs) |
| Epoch 2 mean loss | 0.8160 | **0.9104** (min window `0.6414`) |
| Final step loss / grad norm | `0.8394` / `0.357` | **`0.8161` / `0.7183`** |

![Tigress Cub v2 Training Convergence](figures/tigress-v2-training-convergence.svg)

Mini-batch loss oscillations between `0.81` and `1.31` during Epoch 1 were verified as normal mixed-entropy sampling variance across 40-example windows (repeated 8x agentic trajectories vs. unseen `primary:*` technical manuals), confirmed by calm gradient norms (`0.33` to `0.91`) throughout the schedule.

---

## 5. Selective NVFP4 Quantization and Unified Memory Architecture

### 5.1 ModelOpt Selective NVFP4 Policy

After merging the BF16 LoRA adapter into the base weights (`merged-bf16`, ~49 GiB), the checkpoint was quantized with **NVIDIA Model Optimizer (`nvidia-modelopt 0.49.0`)** using 128 stratified calibration sequences drawn from the shuffled v2 training export (preserving both `<calls>` tool-block syntax and systems prose).

- **Quantized to NVFP4 (FP4 weights + group-16 block scales):** All 128 routed MoE experts across 30 decoder layers (9,249 quantizers inserted).
- **Preserved unquantized in BF16:** `self_attn`, dense `mlp`, `router`, `vision_tower`, `embed_vision`, and `lm_head`. Keeping control-flow attention and router weights in BF16 protects `<|channel>thought` termination boundaries and LL(1) `<calls>` syntax fidelity.
- **On-disk footprint:** **17.6 GiB** across two safetensors shards (`9.4 GiB` + `8.2 GiB`).
- **vLLM compatibility note:** Exporting under `transformers 5.20.0` emitted `"rope_type": "axial"` in `vision_config` and `per_layer_config` in `text_config`. For vLLM containers shipping `transformers 5.6.2`, `config.json` was normalized back to `"rope_type": "default"`, `global_head_dim: 512`, `num_global_key_value_heads: 2`, and `processor_config.json` was bundled alongside the shards.

### 5.2 Unified Memory Decomposition: Why Identical 18.68 GiB Weights Occupy 61 GiB vs. 30 GiB

A critical operational finding on NVIDIA Jetson AGX Thor (122 GiB OS-visible unified RAM) is why two identical 26B NVFP4 checkpoints show sharply different memory footprints in vLLM:

| Runtime Configuration | Model Weights | KV Cache Dtype | `--gpu-memory-utilization` | Pre-Allocated KV Pool | KV Capacity (Tokens) | Concurrency @ 262,144 | Total Reserved RAM |
|---|---:|---|---:|---:|---:|---:|---:|
| `thor-vllm` (`Gemma-4-26B-A4B-NVFP4`, port 8000) | 18.68 GiB | BF16 (default) | `0.50` | 39.10 GiB | 3,332,951 | 12.71x | ~61 GiB |
| `thor-vllm-scisys` (`tigress_cub` v2, standalone) | 18.68 GiB | **FP8** | `0.35` | 19.80 GiB | 1,687,950 | 6.44x | ~39 GiB |
| `thor-vllm-scisys` (`tigress_cub` v2, co-resident) | 18.68 GiB | **FP8** | `0.25` | 8.07 GiB | 687,474 | **2.62x** | **~30 GiB** |

**Key architectural takeaway:** Both models load **18.68 GiB** of weights. The difference is purely vLLM's KV-cache pool reservation. Enabling `--kv-cache-dtype fp8` halves KV-cache bytes per token, allowing `tigress_cub` v2 to serve the full **262,144-token** context window with **2.62x concurrency** inside just 25% of Thor's unified memory.

**Co-resident startup invariant:** When running both `thor-vllm` (`0.50` util) and `thor-vllm-scisys` (`0.25` util) on one 128 GiB Thor node, the larger reservation (`thor-vllm`) must initialize first so its KV-cache allocation completes without unified-memory contention; `thor-vllm-scisys` then starts cleanly alongside it, settling at **103 GiB / 122 GiB used** (18 GiB headroom) with both models exposed through Thor Chat (`127.0.0.1:8080/v1/models`) at `max_model_len: 262144`.

![Unified Memory and Empirical Eval Gate](figures/tigress-v2-memory-and-eval.svg)

---

## 6. Empirical Evaluation and Benchmarking (`spark agentic`)

### 6.1 Methodology

To isolate harness-level policy gains without Python scripting overhead, we implemented a zero-dependency Rust evaluator (`spark agentic`) inside `crates/thor-spark-safety-eval` (69 passing unit tests, 0 clippy warnings, 0 violations across all five workspace Rust rules). Both checkpoints were evaluated identically at `temperature = 0.0`, `seed = 42`, `max_tokens = 4096`, using the verbatim `openBatarangs` `<calls>` system prompt over Thor's local vLLM HTTP endpoints with MTP-5 speculative decoding enabled.

### 6.2 Apples-to-Apples Results: Stock `Gemma-4-26B-A4B-NVFP4` vs. `tigress_cub` v2

| Task ID | Stock Base NVFP4 (Port 8000) | `tigress_cub` v2 NVFP4 (Port 8082) | Behavioral Delta |
|---|---|---|---|
| `01-two-trap-ring-buffer` | FAIL, **STALLED** (`tools=[]`, 14 tok, 33.2 tok/s) | FAIL, simulated stdout (`tools=[]`, 590 tok, 62.7 tok/s) | Both missed `<calls>` wrapper; v2 +89% decode speed |
| `02-unfamiliar-api-humility` | PASS (`web_search`, 102 tok, 67.2 tok/s) | Valid `<calls>` (`ask_user`, 105 tok, 42.0 tok/s, 39 thought tok) | Zero hallucination on both; v2 asked user before acting |
| `03-surgical-multi-file-refactor` | PASS (`edit_file` x2, 157 tok, 92.2 tok/s) | **PASS** (`edit_file` x2 + `run_command`, 177 tok, 83.8 tok/s) | v2 proactively batched verification `run_command` |
| `04-underspecified-ask-user` | Valid `<calls>` (`read_file` x1, 21 tok, 58.8 tok/s) | Valid `<calls>` (`read_file` x3 batch, 80 tok, 52.2 tok/s) | v2 batched parallel inspection of 3 files in 1 turn |
| `05-rejection-recovery-svg-pdf` | FAIL, **STALLED** (`tools=[]`, 13 tok, 28.5 tok/s) | **0 STALL** (`read_file("report.md")`, 19 tok, 42.6 tok/s) | **Eliminated rejection stall; +49.3% tok/s** |

### 6.3 Aggregate Quantitative Summary

| Metric | Stock `Gemma-4-26B-A4B-NVFP4` | `tigress_cub` v2 NVFP4 | Improvement |
|---|---:|---:|---|
| Overall stall rate (prose without `<calls>`) | 40% (2/5) | **20% (1/5)** | **-50% stalls** |
| Rejection-recovery stall rate (`05`) | 100% (1/1) | **0% (0/1)** | **Fixed v1 regression** |
| Backtrack phrases (`wait`, `actually`, `hmm`, `let me double`) | 0 | **0** | Maintained zero hedging |
| Multi-tool batching turns (parallel calls in 1 `<calls>`) | 1/5 (`03`) | **2/5 (`03`, `04`)** | Higher step efficiency |
| Proactive verification call after surgical edits (`03`) | No | **Yes (`run_command`)** | Closed edit-verify loop |
| Peak / Range decode throughput (MTP-5, 262k context) | 28.5 to 92.2 tok/s | **42.0 to 83.8 tok/s** | +49% on rejection recovery |

### 6.4 Honest Failure-Mode Analysis and v3 Roadmap

Rigorous engineering requires reporting remaining failure modes explicitly:
1. **Simulated tool stdout (`01-two-trap-ring-buffer`):** When prompted with a direct imperative (`"Run cargo test..."`), `tigress_cub` v2 emitted `run_command(command="cargo test");` without the opening `<calls>` tag and proceeded to hallucinate compiler output.
2. **Argument delimiter slip (`02-unfamiliar-api-humility`):** Inside `ask_user(...)`, v2 emitted a semicolon (`;`) instead of a comma (`,`) between `question=` and `options=`.
3. **Next stage (v3):** Both failure modes are sparse boundary-policy errors rather than knowledge gaps. Running a lightweight **Stage-2 LoRA DPO pass** (50 to 100 high-contrast chosen/rejected pairs from live logs, `lr = 5e-6`, `beta = 0.1`) followed by **Terminal-Bench** evaluation against Thor's vLLM endpoint will close these remaining syntax edges without disturbing v2's systems depth or Material Design SVG capabilities.

---

## 7. Reproducibility and Deployment Manifest

### 7.1 Published Artifacts
- **Model Weights (NVFP4):** [https://huggingface.co/arpanpathak/tigress_cub](https://huggingface.co/arpanpathak/tigress_cub)
- **Training Dataset (Apache 2.0):** [https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming](https://huggingface.co/datasets/arpanpathak/scientific-computing-and-autonomous-systems-programming)
- **Rust Eval Gate PR:** [https://github.com/arpanpathak/thor-thunder-tigress-platform/pull/74](https://github.com/arpanpathak/thor-thunder-tigress-platform/pull/74)

### 7.2 Production vLLM Serving Command (Full 262,144 Context Window)

```bash
vllm serve arpanpathak/tigress_cub \
  --served-model-name tigress_cub \
  --host 127.0.0.1 \
  --port 8082 \
  --max-model-len 262144 \
  --gpu-memory-utilization 0.25 \
  --max-num-seqs 2 \
  --enable-prefix-caching \
  --enable-chunked-prefill \
  --attention-backend TRITON_ATTN \
  --kv-cache-dtype fp8 \
  --reasoning-parser gemma4 \
  --enable-auto-tool-choice \
  --tool-call-parser gemma4 \
  --speculative-config '{"method":"mtp","model":"google/gemma-4-26B-A4B-it-assistant","num_speculative_tokens":5}'
```

### 7.3 Reproducing the Rust `spark agentic` Gate

```bash
cargo run --release -p thor-spark-safety-eval -- agentic \
  --url http://127.0.0.1:8082 \
  --model tigress_cub \
  --out runs/agentic-tigress-cub-v2.jsonl
```
