# Fine-Tuning a Reasoning MoE Model from First Principles

This chapter specifies the end-to-end engineering procedure for scaling, fine-tuning, aligning, quantizing, and publishing a sparse Mixture-of-Experts (MoE) reasoning model on a single 128 GiB NVIDIA Jetson AGX Thor. Every concept is defined formally before it is used. Every configuration parameter and learning curve comes directly from the **Tigress-33B-A5B-MoE v4** training run in this repository.

You can use this chapter either as a study reference for modern post-training methods or as an operational runbook to reproduce a full training and release cycle.

![End-to-End 5-Stage Reasoning Model Pipeline](figures/reasoning-training-pipeline.svg)

---

## 1. Fundamental Definitions and System Envelope

Before running a single gradient step, you must define the mathematical objects you are optimizing and the hardware constraints that bound them.

### 1.1 Autoregressive Language Model

**Definition 1.1 (Tokenization and Vocabulary).** Let $\mathcal{V}$ be a finite discrete vocabulary of size $|\mathcal{V}|$ (for Gemma 4, $|\mathcal{V}| = 262{,}144$). A tokenizer maps a UTF-8 character string into an ordered integer sequence $x = (x_1, x_2, \dots, x_T)$ where each $x_t \in \{0, \dots, |\mathcal{V}| - 1\}$.

**Definition 1.2 (Autoregressive Next-Token Distribution).** A causal language model with parameters $\theta$ defines a conditional probability distribution over token sequences by factoring the joint probability from left to right:

$$P_\theta(x_1, \dots, x_T) = \prod_{t=1}^{T} P_\theta(x_t \mid x_{<t})$$

At each position $t$, the decoder computes a hidden state vector $h_t \in \mathbb{R}^{d}$ (here $d = 2816$), projects it to vocabulary logits $z_t = W_{\text{head}} h_t \in \mathbb{R}^{|\mathcal{V}|}$, and applies the softmax function:

$$P_\theta(x_t = v \mid x_{<t}) = \frac{\exp(z_{t,v})}{\sum_{u \in \mathcal{V}} \exp(z_{t,u})}$$

**Definition 1.3 (Reasoning Model).** A reasoning model is an autoregressive model trained to emit an explicit intermediate scratchpad span (in Gemma 4 wire format, `<|channel>thought ... <channel|>`) before emitting a tool call or final answer. During inference, you allocate extra decode tokens to this scratchpad so the model computes multi-step plans before committing to an output token.

### 1.2 Sparse Mixture-of-Experts (MoE)

**Definition 1.4 (Sparse MoE Layer).** In a dense transformer, every token passes through the same feed-forward network (FFN). In a sparse MoE layer with $E$ routed experts $\{f_1, \dots, f_E\}$, a linear router computes gate logits $g(h_t) = W_r h_t \in \mathbb{R}^E$ and selects only the top-$k$ indices $\mathcal{T}_k(h_t) \subset \{1, \dots, E\}$:

$$y_{\text{MoE}}(h_t) = \sum_{e \in \mathcal{T}_k(h_t)} p_e(h_t) \, f_e(h_t), \qquad p_e(h_t) = \frac{\exp(g_e(h_t))}{\sum_{j \in \mathcal{T}_k(h_t)} \exp(g_j(h_t))}$$

Gemma 4 26B-A4B combines this sparse branch ($E = 128$ routed experts) with one always-active dense shared MLP branch per layer.

* **Total parameters** determine memory residency (how many bytes of RAM the checkpoint occupies).
* **Active parameters** (the parameters executed for a single token) determine arithmetic latency (FLOPs and memory bandwidth per generated token).

### 1.3 Hardware Envelope on Jetson AGX Thor

Unlike discrete PCIe GPUs with separate host DRAM and device VRAM, Jetson AGX Thor uses a single **122 GiB usable unified memory pool** shared by Linux, the page cache, CPU tensors, and CUDA kernels, with `0 B` swap configured.

| System Quantity | Base 26B-A4B | Upscaled 33B-A5B (v4) | Operational Consequence |
| :--- | ---: | ---: | :--- |
| Decoder layers | 30 | 39 (+9 expanded) | +14 GB BF16 weights |
| Hidden width $d$ | 2,816 | 2,816 | Identical KV cache width per layer |
| Routed experts $E$ / top-$k$ | 128 / 8 | 128 / adaptive $k \in [4, 10]$ | Peak 5.0B active; fast-path 3.21B active |
| BF16 checkpoint size | ~52 GiB | ~66.3 GiB | Must stop vLLM (~90 GiB) before training |
| Peak training RAM (BF16 + 8-bit AdamW) | ~88 GiB | ~114 GiB | Requires shard streaming + gradient checkpointing |
| Exported NVFP4 size | ~17.6 GiB | ~22 GiB | Leaves >95 GiB for KV cache and concurrent services |

---

## 2. Dataset Engineering and Preventing Persona Collapse

Training data determines both capability and conversational behavior. When you fine-tune on a narrow domain without replay data, you induce **catastrophic forgetting** of general conversation, humor, and multimodal alignment.

### 2.1 Diagnosing Narrow-Domain Collapse

In earlier runs (`train_balanced.jsonl` and `train_balanced_v3.jsonl`), 100% of training rows (2,703 of 2,703) shared one rigid system prompt (`"You are a Staff Engineer. Think concisely, then emit one <calls> block per turn..."`) and ended in `<calls>...</calls>` tool blocks. Because the optimizer updated all decoder projections with zero general-chat examples, the resulting model compressed every plain-chat prompt into terse, literal engineering output and misread ironic or humorous inputs.

To prevent this collapse while preserving tool-calling rigor, you construct a **mixed replay corpus** (`train_balanced_v4.jsonl`) using `train/agentic/build_chat_humor_replay.py`:

| Corpus Slice | Unique Rows | Upsample Factor | Training Rows | Share | System Prompt Format | `<calls>` Wrapper |
| :--- | ---: | ---: | ---: | ---: | :--- | :--- |
| Hand-crafted agentic trajectories | ~160 | 8x | 1,280+ | ~38.3% | Staff Engineer tool spec | Required |
| Primary engineering & systems books | ~1,420 | 1x | 1,423 | ~42.6% | Staff Engineer tool spec | Required (`finish`) |
| General chat, tech humor, memes, banter | 106 | 6x | 636 | **19.0%** | 50% empty, 25% chat UI, 25% concise | **None** |
| **Total (`train_balanced_v4.jsonl`)** | **~1,686** | N/A | **3,339** | **100%** | Mixed | Mixed |

### 2.2 Assistant-Only Loss Masking

**Definition 2.1 (Masked Cross-Entropy Objective).** Given a tokenized conversation $x = (x_1, \dots, x_T)$ and a binary mask $m_t \in \{0, 1\}$, you compute the supervised fine-tuning (SFT) negative log-likelihood loss strictly over model-authored tokens:

$$\mathcal{L}_{\text{SFT}}(\theta) = -\frac{1}{\sum_{t=1}^{T} m_t} \sum_{t=1}^{T} m_t \log P_\theta(x_t \mid x_{<t})$$

In PyTorch, you implement $m_t = 0$ by setting `label[t] = -100` (`IGNORED` in `train/lora/src/thor_lora/data.py`). You set `m_t = 1` strictly inside `<|turn>model\n...<turn|>` spans and set `m_t = 0` on system prompts, user messages, and `<|tool_response>...</tool_response|>` blocks. Masking ensures that gradient updates spend zero capacity memorizing user questions or shell output.

### 2.3 Leak-Free Validation Splitting

When you upsample high-value trajectories (for example, 6x or 8x), a naive random row split places copies of the same trajectory in both the training set and the validation set. Validation loss then measures memorization rather than generalization.

In `split_train_val_by_id()` (`train/lora/src/thor_lora/data.py`), you group all rows by their canonical `id` field before sampling 5% of unique IDs into the validation set, keeping exactly **one copy** of each held-out ID in validation. For `train_balanced_v4.jsonl`, this yields:

* **Training set**: 3,181 rows
* **Validation set**: 74 unique rows (67 engineering/agentic + 7 chat/humor replay), with **zero ID overlap**

![LoRA Decomposition and Assistant-Only Loss Masking](figures/reasoning-lora-and-masking.svg)

---

## 3. Function-Preserving Depth Up-Scaling (30L to 39L)

Depth up-scaling increases a transformer's sequential reasoning depth without pretraining from scratch. If you insert randomly initialized layers into a pretrained network, the intermediate activations become corrupted immediately and training diverges. Instead, you construct an **exact identity-map initialization**.

### 3.1 Gemma 4 RMSNorm Residual Gate

**Definition 3.1 (Root Mean Square Layer Normalization).** For a vector $u \in \mathbb{R}^d$ and learnable scale parameter $w \in \mathbb{R}^d$, Gemma 4 defines `Gemma4RMSNorm` as:

$$\mathrm{RMSNorm}(u; w) = \frac{u}{\sqrt{\frac{1}{d}\sum_{i=1}^{d} u_i^2 + \epsilon}} \odot w$$

Note a critical implementation detail verified directly against `transformers.models.gemma4.modeling_gemma4.Gemma4RMSNorm`: unlike earlier Gemma 1/2/3 variants that used $(1 + w)$, Gemma 4 multiplies directly by $w$. Therefore, setting $w = \mathbf{0}$ produces an exact zero output.

### 3.2 Exact Step-0 Identity with Non-Zero Step-1 Gradients

In `train/lora/src/thor_lora/upscale.py`, you expand the 30-layer base checkpoint to 39 layers by cloning 9 layers across blocks 1 through 4 (8 sliding-attention layers and 1 full-attention layer at index 25) and keeping block 0 (layers 0–5) untouched. For every newly inserted layer $\ell \in \{9, 12, 17, 20, 25, 27, 29, 34, 37\}$, you copy all attention, shared MLP, router, and expert weights from the preceding same-type layer, set `layer_scalar = 1.0`, and zero-initialize only:

* `post_attention_layernorm.weight` $= \mathbf{0}$
* `post_feedforward_layernorm.weight` $= \mathbf{0}$

Let $h_{\text{in}}$ be the residual stream entering a new sublayer and $u = F(h_{\text{in}})$ be the output of the cloned attention or MoE block. The sublayer update is:

$$h_{\text{out}} = h_{\text{in}} + \mathrm{RMS}(u) \odot w$$

At optimizer step $t = 0$, $w = \mathbf{0}$ implies $h_{\text{out}} = h_{\text{in}}$, so the 39-layer network produces bit-identical logits to the 30-layer network. During the very first backward pass:

$$\frac{\partial \mathcal{L}}{\partial w} = \frac{\partial \mathcal{L}}{\partial h_{\text{out}}} \odot \mathrm{RMS}(u) \neq \mathbf{0}$$

Because $u = F(h_{\text{in}})$ comes from a trained cloned sublayer rather than a zeroed matrix, $\mathrm{RMS}(u)$ is non-zero and $w$ receives a clean, non-zero gradient immediately at step 1 without stalling in a zero-gradient saddle point.

![Function-Preserving Depth Up-Scaling from 30 to 39 Layers](figures/reasoning-depth-upscaling.svg)

### 3.3 Shard-by-Shard Streaming on Unified Memory

A 33.2B BF16 checkpoint occupies 66.3 GiB on disk. Standard `from_pretrained()` memory-maps all shards simultaneously, which can hold 66 GiB of Linux page cache alongside 66 GiB of CUDA allocations and trigger the kernel OOM killer on a 122 GiB unified-memory board.

In `_load_sharded_bf16_low_mem()` (`train/lora/src/thor_lora/model.py`), you instantiate the model on the PyTorch `meta` device, stream one `.safetensors` shard at a time directly to `cuda:0`, and invoke `os.posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED)` after every 64 tensors to evict the file from Linux page cache. Peak memory during load stays bounded at `weights + 1 shard`.

---

## 4. Stage-1 SFT: LoRA, Differential Learning Rates, and Adaptive-k MoE

### 4.1 Low-Rank Adaptation (LoRA)

**Definition 4.1 (LoRA Weight Parameterization).** Given a frozen pretrained weight matrix $W_0 \in \mathbb{R}^{d_{\text{out}} \times d_{\text{in}}}$, you constrain its update $\Delta W$ to have rank at most $r \ll \min(d_{\text{out}}, d_{\text{in}})$ by factoring $\Delta W = B A$, where $A \in \mathbb{R}^{r \times d_{\text{in}}}$ and $B \in \mathbb{R}^{d_{\text{out}} \times r}$:

$$h = W_0 x + \frac{\alpha}{r} B A x$$

You initialize $A$ with Kaiming uniform noise and $B = \mathbf{0}$ so that $\Delta W = \mathbf{0}$ at step 0. The constant $\alpha / r$ scales the effective update magnitude. In v4 (`train/lora/configs/tigress-v3-33b-a5b-v4-sft-thor.toml`), you set $r = 32$ and $\alpha = 32$ ($\alpha / r = 1.0$) across all decoder attention and MLP projections (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`) while keeping `vision_tower` frozen.

### 4.2 Differential Learning Rates for Hybrid Adaptation

When you unfreeze the 9 newly expanded layers (attention, shared MLP, norms, and routers, totaling ~601M full-rank parameters) alongside the LoRA adapters, applying a single adapter learning rate (`5e-5` or `1e-4`) to both groups destabilizes the full-rank routers and causes severe gradient spikes (observed up to `grad_norm = 384.8` in early un-split runs).

To achieve smooth convergence, you split trainable parameters into two optimizer groups in `build_param_groups()` (`train/lora/src/thor_lora/train.py`):

| Parameter Group | Parameters Included | Learning Rate | Weight Decay | Rationale |
| :--- | :--- | ---: | ---: | :--- |
| Adapters & MoE gates | `lora_A`, `lora_B`, `phase_scale`, `router_a/b`, `compute_gate` | `3e-5` | `0.01` (0 on biases/norms) | Low-rank updates tolerate higher step sizes |
| Full-rank architectural | Expanded layers (`self_attn`, `mlp`, `router`, norms) + all routers | `5e-6` | `0.01` (0 on biases/norms) | Prevents router oscillation and gradient spikes |

You pair this with:

* **Optimizer**: `paged_adamw_8bit` (stores first and second moments in 8-bit quantized states, cutting optimizer RAM by ~75%).
* **Effective batch size**: micro-batch `1` $\times$ gradient accumulation `16` $= 16$ sequences per optimizer step (398 total steps over 2 epochs).
* **Schedule**: linear warmup over the first 5% of steps, followed by cosine decay to `0`, with global gradient norm clipping at `max_grad_norm = 1.0`.

### 4.3 Phase-Conditioned Shared MLP and Adaptive-k Auxiliary Losses

In `train/lora/src/thor_lora/tigress_moe.py`, you attach two lightweight mechanisms:

1. **O(1) Grammar-Phase Shared LoRA**: Every token is deterministically tagged with a phase $\phi_t \in \{\text{THOUGHT}, \text{CALLS}, \text{FINISH}\}$ from the wire format. Plain chat replies (no `<calls>` tag) map cleanly to `FINISH`, separating conversational phrasing from tool-syntax tokens.
2. **Epistemic Adaptive-k Gate**: A linear gate selects $k_t \in [4, 10]$ active experts per token. You add two small regularization terms to the cross-entropy loss:

$$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{SFT}} + \lambda_{\text{bal}} \mathcal{L}_{\text{balance}} + \lambda_{\text{sp}} \mathcal{L}_{\text{sparsity}}$$

with $\lambda_{\text{bal}} = 0.01$ (keeps expert routing uniform and prevents dead experts) and $\lambda_{\text{sp}} = 0.005$ (encourages using fewer experts on easy tokens while keeping $k = 10$ available for hard reasoning).

### 4.4 Measured Learning Curves and Early-Best Checkpoint Selection

Figure 4 plots the actual measured telemetry recorded during the 11h 58m Stage-1 SFT run on Jetson AGX Thor.

![Measured Stage-1 SFT Learning Curves](figures/reasoning-sft-loss-and-moe-curves.svg)

| Checkpoint | Step | Epoch | Held-Out `eval_loss` | Decision |
| :--- | ---: | ---: | ---: | :--- |
| Eval 1 | 25 | 0.13 | 1.4693 | New best |
| Eval 3 | 75 | 0.38 | 1.3675 | New best |
| Eval 5 | 125 | 0.63 | 1.3388 | New best |
| **Eval 7 (Selected)** | **175** | **0.88** | **1.3264** | **Saved to `best-adapter/`** |
| Eval 8 | 200 | 1.01 | 1.3280 | Overfitting begins |
| Eval 16 (Final) | 398 | 2.00 | 1.3433 | Discarded in favor of step 175 |

**Engineering takeaway**: Training loss continued falling across Epoch 2 (`0.91 → 0.75`), while held-out validation loss reached its global minimum at **step 175 (epoch 0.88)** and rose monotonically from `1.3264` to `1.3433`. Because the trainer evaluates on a deduplicated, leak-free split every 25 steps and writes the lowest-validation checkpoint to `best-adapter/`, Stage-1 export automatically merges step 175 rather than the overfitted final epoch.

---

## 5. Stage-2 Verifiable GRPO (Execution-Verified RL)

Supervised fine-tuning teaches format and style, but next-token likelihood does not directly optimize whether generated code actually compiles and passes unit tests. Stage 2 applies **Group Relative Policy Optimization (GRPO)** against deterministic execution verifiers.

### 5.1 Formal Definition of Verifiable GRPO

**Definition 5.1 (Group-Relative Advantage).** For each programming task $q$, you sample a group of $G$ candidate completions $\{o_1, \dots, o_G\}$ from the current policy $\pi_{\theta_{\text{old}}}(\cdot \mid q)$ at temperature $T = 0.7$. A deterministic verifier executes the candidate against `rustc`, `cargo test`, `clippy`, and the LL(1) tool grammar parser, producing a scalar reward $r_i \in [0, 1]$. You normalize rewards within the group without training a separate critic network:

$$\hat{A}_i = \frac{r_i - \mu_r}{\sigma_r + \epsilon}, \qquad \mu_r = \frac{1}{G}\sum_{j=1}^{G} r_j, \qquad \sigma_r = \sqrt{\frac{1}{G}\sum_{j=1}^{G}(r_j - \mu_r)^2}$$

When all $G$ completions receive the identical reward ($\sigma_r = 0$), $\hat{A}_i = 0$ for all $i$ and you skip the gradient step (`[skip:zero-var]`).

**Definition 5.2 (Clipped Surrogate Objective with KL Anchor).** Let $\rho_{i,t}(\theta) = \frac{\pi_\theta(o_{i,t} \mid q, o_{i,<t})}{\pi_{\theta_{\text{old}}}(o_{i,t} \mid q, o_{i,<t})}$ be the token importance ratio. You maximize:

$$\mathcal{J}_{\text{GRPO}}(\theta) = \frac{1}{G} \sum_{i=1}^{G} \frac{1}{|o_i|} \sum_{t=1}^{|o_i|} \left[ \min\big(\rho_{i,t}(\theta)\hat{A}_i,\; \mathrm{clip}(\rho_{i,t}(\theta), 1-\varepsilon, 1+\varepsilon)\hat{A}_i\big) - \beta \, D_{\text{KL}}\big(\pi_\theta \,\|\, \pi_{\text{ref}}\big) \right]$$

with clip ratio $\varepsilon = 0.2$ and KL coefficient $\beta = 0.04$.

### 5.2 Zero-Duplicate-Memory Reference Policy

A naive GRPO implementation loads a second frozen copy of the 66.3 GiB reference model $\pi_{\text{ref}}$, which immediately exceeds 122 GiB unified memory. In `train/lora/src/thor_lora/grpo.py`, you attach a fresh rank-16 LoRA adapter (`lora_rank = 16`, `lora_alpha = 32`, `lr = 1e-5`) to the Stage-1 `merged-bf16` base model. To compute $\log \pi_{\text{ref}}$, you call `model.disable_adapter()` in place and run a forward pass under `torch.no_grad()`. This computes the exact KL divergence against Stage-1 SFT with **zero duplicate base weights**.

### 5.3 Disjoint Train/Test Evaluation

You split the 24 execution-verified tasks into 18 training tasks (`tigress-v3-grpo-train.jsonl`) and 6 strictly held-out test tasks (`tigress-v3-grpo-test.jsonl`). The trainer evaluates greedy `pass@1` on the 6 held-out tasks at epoch 0 (baseline), epoch 1, and epoch 2, and saves only the highest-scoring held-out adapter. The KL anchor (`beta = 0.04`) keeps KL divergence tightly bounded (~`0.001–0.002` nats), preventing RL reward hacking from erasing the conversational personality learned in Stage 1.

![Verifiable GRPO Loop, Merge, Selective NVFP4, and HF Publishing](figures/reasoning-grpo-and-merge-flow.svg)

---

## 6. Merging Adapters and Selective NVFP4 Quantization

LoRA adapters add runtime latency if left unmerged, and BF16 weights (66.3 GiB) consume too much memory for long-context concurrent serving. Before deployment, you perform an **algebraic merge** followed by **selective NVFP4 post-training quantization**.

### 6.1 Algebraic Merge (`BF16`)

For every LoRA-adapted projection, merging folds the adapter directly into the base weight matrix with zero mathematical approximation error:

$$W_{\text{merged}} = W_0 + \frac{\alpha}{r} B A$$

In `merged_model()` (`train/lora/src/thor_lora/export.py`), you execute three steps in strict order:

1. Load the base BF16 model via shard streaming.
2. Load `best-adapter/` (PEFT LoRA weights) and, if present, load `tigress_moe.pt` (expanded full-rank weights + phase-conditioned shared adapters) and fold the phase adapters (`merge_static_track()`).
3. Call `adapter.merge_and_unload()`, save the merged BF16 safetensors shards, and verify that `processor_config.json`, `chat_template.jinja`, and `tokenizer.json` are copied alongside `config.json`.

Command:

```bash
python -u -m thor_lora.cli export configs/tigress-v3-33b-a5b-v4-sft-thor.toml
```

### 6.2 Selective NVFP4 Quantization

**Definition 6.1 (Block-Scaled NVFP4 Quantization).** NVFP4 represents weights in 4-bit floating-point (`E2M1`: 1 sign bit, 2 exponent bits, 1 mantissa bit) paired with fine-grained FP8 (`E4M3`) per-block scale factors (16 elements per block) and a per-tensor FP32 global scale. Compared to BF16 (16 bits/weight), NVFP4 reduces weight footprint by ~3.5x while preserving dynamic range far better than uniform INT4.

Not all layers tolerate 4-bit quantization equally. Following the selective policy in `train/lora/src/thor_lora/export.py`, you **exclude** sensitive components and quantize only the 128 routed MoE expert matrices:

| Module Pattern | Export Precision | Reason |
| :--- | :--- | :--- |
| `*vision_tower*`, `*embed_vision*` | **BF16** | Preserves fine-grained OCR and image feature alignment |
| `*.self_attn*` | **BF16** | Protects long-context attention scores (up to 262k tokens) |
| `*.mlp*` (shared dense MLP) | **BF16** | Runs on every token; small footprint, high accuracy leverage |
| `*.router*` | **BF16** | Small matrix; quantization noise flips top-$k$ expert selection |
| `*lm_head*` | **BF16** | Output vocabulary projection is sensitive to logit distortion |
| `*.experts.*` (128 routed experts) | **NVFP4** | Holds >85% of total parameters; compresses ~66 GiB → ~22 GiB |

**Calibration rule**: In `calibration_batches()`, you run 128 forward passes through `train_balanced_v4.jsonl` (not a code-only dataset) so that NVFP4 activation and weight scales cover both structured `<calls>` trajectories and natural chat/humor prose.

---

## 7. Verification and Publishing to Hugging Face Hub

Never push an unverified checkpoint. Before uploading, you verify file completeness, load the quantized artifact in `vllm serve`, and test both agentic `<calls>` tasks and casual chat/humor prompts.

### 7.1 Pre-Publish Artifact Checklist

Verify that the exported directory (`runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4/`) contains every required file:

| File | Purpose | Common Failure if Missing |
| :--- | :--- | :--- |
| `config.json` | 39-layer architecture, `layer_types`, `quantization_config` | vLLM fails to detect NVFP4 or layer count |
| `model-*.safetensors` + `model.safetensors.index.json` | Quantized weights and shard map | Incomplete weight load |
| `tokenizer.json`, `tokenizer_config.json`, `chat_template.jinja` | Exact Gemma 4 `<|turn>` and `<|channel>thought` wire tokens | Broken chat formatting or missing thinking panel |
| `processor_config.json` | Multimodal vision processor metadata | vLLM multimodal warmup crash on image upload |
| `README.md` | Model Card (YAML frontmatter + recipe + eval metrics + license) | Missing Hub metadata and pipeline tag |

### 7.2 Local vLLM Smoke Test

Start the exported NVFP4 checkpoint locally on Thor and verify both `/v1/chat/completions` (casual humor + image input) and coding tool calls:

```bash
vllm serve ~/Projects/thor-thunder-tigress-platform/runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4 \
  --host 127.0.0.1 --port 8000 \
  --served-model-name tigress-33b-a5b-v4 \
  --max-model-len 131072 \
  --kv-cache-dtype fp8 \
  --reasoning-parser gemma4 \
  --enable-auto-tool-choice \
  --tool-call-parser gemma4
```

### 7.3 Publishing to Hugging Face Hub

1. **Authenticate** once using a write-scoped Hugging Face token (never commit tokens to git):

```bash
hf auth login
```

2. **Write a minimal, reproducible Model Card** (`merged-nvfp4/README.md`) with YAML frontmatter so Hugging Face indexes the model under `image-text-to-text` and links the base model and dataset:

```markdown
---
license: gemma
base_model: google/gemma-4-26B-A4B-it
datasets:
  - arpanpathak/scientific-computing-and-autonomous-systems-programming
pipeline_tag: image-text-to-text
tags:
  - moe
  - depth-upscaling
  - grpo
  - nvfp4
  - vllm
---

# Tigress-33B-A5B-MoE v4 (NVFP4)

39-layer depth-upscaled Gemma 4 MoE (33.2B total, 5.0B peak active), trained with
assistant-masked Stage-1 SFT (81% systems/agentic + 19% general chat & tech humor replay),
Stage-2 execution-verified GRPO (KL beta=0.04), and selective NVFP4 export.
```

3. **Create the repository and upload** with resumable Xet/LFS chunking:

```bash
hf repo create arpanpathak/tigress-33b-a5b-v4-nvfp4 --repo-type model --exist-ok

hf upload arpanpathak/tigress-33b-a5b-v4-nvfp4 \
  ~/Projects/thor-thunder-tigress-platform/runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4 \
  . \
  --commit-message "Release Tigress-33B-A5B-MoE v4 (SFT step-175 best-val + Stage-2 GRPO + selective NVFP4)"
```

4. **Tag the release** so downstream serving scripts can pin an immutable revision hash rather than tracking a moving `main` branch:

```bash
hf repo tag create arpanpathak/tigress-33b-a5b-v4-nvfp4 v4.0-nvfp4 --repo-type model
```

---

## 8. Quick Reference: End-to-End Commands

| Stage | Command | Output Directory |
| :--- | :--- | :--- |
| Build v4 mixed corpus | `python3 train/agentic/build_chat_humor_replay.py` | `train/agentic/dist/train_balanced_v4.jsonl` |
| Depth up-scale 30L → 39L | `python -m thor_lora.upscale --src ... --dst ~/models/hf/tigress-v3-33b-a5b-init-bf16` | `~/models/hf/tigress-v3-33b-a5b-init-bf16` |
| Stage-1 SFT + BF16 merge | `bash train/lora/scripts/launch_33b_v4_sft_thor.sh` | `runs/tigress-v3-33b-a5b-v4-sft/merged-bf16` |
| Live telemetry dashboard | `python3 train/agentic/train_dashboard.py 8789` | `http://127.0.0.1:8789` |
| Stage-2 GRPO + NVFP4 export | `bash train/lora/scripts/launch_33b_v4_grpo_thor.sh` | `runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4` |
| Publish to Hugging Face | `hf upload arpanpathak/tigress-33b-a5b-v4-nvfp4 <dir> .` | `huggingface.co/arpanpathak/tigress-33b-a5b-v4-nvfp4` |
