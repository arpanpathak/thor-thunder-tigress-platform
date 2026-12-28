<img class="cub" src="art/cub.svg" alt="The Thor Tigress Cub">

# Fine-Tuning a Reasoning MoE Model

Fine-tuning a reasoning Mixture-of-Experts (MoE) model on a single 128 GiB
Jetson AGX Thor requires fitting five stages inside one shared memory pool:
depth up-scaling, dataset construction with replay, supervised fine-tuning
(SFT), execution-verified Group Relative Policy Optimization (GRPO), and
post-training quantization with Hugging Face Hub publication.

This chapter defines each mathematical object formally, links each step to its
source file in `train/lora/` and `train/agentic/`, and reports the measured
curves from the Tigress-33B-A5B-MoE v4 run.

<div class="covers">

This chapter covers

- formal definitions for tokenization, autoregression, reasoning channels, and sparse MoE
- unified-memory budgeting on Jetson AGX Thor (122 GiB usable RAM, 0 B swap)
- dataset replay mixing, assistant-only loss masking, and leak-free validation splits
- function-preserving depth up-scaling (30 layers to 39 layers) via Gemma 4 RMSNorm
- Stage-1 SFT with LoRA, differential learning rates, and adaptive-k routing
- Stage-2 verifiable GRPO with deterministic compiler rewards and in-place KL anchoring
- algebraic adapter merging, selective NVFP4 quantization, and Hugging Face Hub release

</div>

<figure>
<img src="figures/reasoning-training-pipeline.svg" alt="Five-stage post-training pipeline from Gemma 4 26B-A4B BF16 base through 30-to-39-layer depth up-scaling, Stage-1 masked SFT, Stage-2 verifiable GRPO, adapter merge and selective NVFP4 export, to verification and Hugging Face Hub upload, alongside the 122 GiB Jetson AGX Thor unified-memory budget.">
<figcaption><b>Figure 36.1</b> Five-stage post-training pipeline and unified-memory budget on Jetson AGX Thor.</figcaption>
</figure>

## Formal definitions and memory envelope

### Tokenization and autoregressive modeling

Let $\mathcal{V}$ be a finite vocabulary of size $|\mathcal{V}|$ ($262{,}144$ for
Gemma 4). A tokenizer maps a UTF-8 string to an integer sequence
$x = (x_1, x_2, \dots, x_T)$ where $x_t \in \{0, \dots, |\mathcal{V}| - 1\}$.

A causal language model with parameters $\theta$ factors the sequence
probability from left to right:

$$P_\theta(x_1, \dots, x_T) = \prod_{t=1}^{T} P_\theta(x_t \mid x_{<t})$$

At position $t$, the forward pass produces a hidden vector $h_t \in \mathbb{R}^{d}$
($d = 2816$), projects it to vocabulary logits $z_t = W_{\text{head}} h_t$,
and normalizes with softmax:

$$P_\theta(x_t = v \mid x_{<t}) = \frac{\exp(z_{t,v})}{\sum_{u \in \mathcal{V}} \exp(z_{t,u})}$$

A reasoning model uses the same autoregressive factorization, with an explicit
intermediate span (`<|channel>thought ... <channel|>` in Gemma 4 wire format)
generated before the tool call or final answer. Allocating decode tokens to
that span provides intermediate working state before the output tokens are
sampled.

### Sparse Mixture-of-Experts

In a dense transformer layer, every token passes through one feed-forward
network. In a sparse MoE layer with $E$ routed experts $\{f_1, \dots, f_E\}$,
a linear router computes gate logits $g(h_t) = W_r h_t \in \mathbb{R}^E$ and
selects the top-$k$ expert indices $\mathcal{T}_k(h_t) \subset \{1, \dots, E\}$:

$$y_{\text{MoE}}(h_t) = \sum_{e \in \mathcal{T}_k(h_t)} p_e(h_t) \, f_e(h_t), \qquad p_e(h_t) = \frac{\exp(g_e(h_t))}{\sum_{j \in \mathcal{T}_k(h_t)} \exp(g_j(h_t))}$$

Gemma 4 26B-A4B pairs $E = 128$ routed experts with one always-active dense
shared MLP per layer. Total parameters determine memory residency; active
parameters per token determine arithmetic cost and memory bandwidth per step.

### Unified memory on Jetson AGX Thor

Jetson AGX Thor shares a single 122 GiB usable memory pool across Linux, the
page cache, CPU tensors, and CUDA allocations, with 0 B swap.

| Quantity | Base 26B-A4B | Upscaled 33B-A5B (v4) | Operational constraint |
|---|---|---|---|
| Decoder layers | 30 | 39 (+9 cloned) | +14 GiB BF16 weights |
| Hidden width $d$ | 2,816 | 2,816 | Unchanged KV width per layer |
| Routed experts $E$ / top-$k$ | 128 / 8 | 128 / adaptive $k \in [4, 10]$ | 5.0B peak active; 3.21B at $k=4$ |
| BF16 checkpoint size | ~52 GiB | 66.3 GiB | Stop vLLM (~90 GiB) before training |
| Peak training RAM | ~88 GiB | ~114 GiB | Requires shard streaming and checkpointing |
| Exported NVFP4 size | ~17.6 GiB | ~22 GiB | Leaves >95 GiB for KV cache at inference |

## Dataset composition, loss masking, and validation splits

### Replay mixing to prevent persona collapse

In earlier training exports (`train_balanced.jsonl` and
`train_balanced_v3.jsonl`), all 2,703 rows used one system prompt
(`"You are a Staff Engineer. Think concisely, then emit one <calls> block per turn..."`)
and ended in `<calls>...</calls>` tool blocks. Zero rows contained casual
conversation, humor, or plain-chat replies. Updating all decoder projections on
that distribution alone caused the fine-tuned checkpoint to reply to banter and
memes in a rigid engineering format.

To retain both tool calling and general conversation,
`train/agentic/build_chat_humor_replay.py` builds `train_balanced_v4.jsonl` by
combining the v3 corpus with 106 hand-written chat, tech-humor, sarcasm, meme,
and banter conversations (upsampled 6x to 636 rows, 19.0% of the total mix),
with zero `<calls>` wrappers and varied or empty system prompts.

| Slice | Unique rows | Upsample | Total rows | Share | System prompt | `<calls>` wrapper |
|---|---|---|---|---|---|---|
| Agentic trajectories | ~160 | 8x | 1,280+ | ~38.3% | Staff Engineer spec | Required |
| Systems books and primary docs | ~1,420 | 1x | 1,423 | ~42.6% | Staff Engineer spec | Required (`finish`) |
| Chat, tech humor, memes, banter | 106 | 6x | 636 | 19.0% | 50% empty, 25% UI, 25% short | None |
| Total (`train_balanced_v4.jsonl`) | ~1,686 | N/A | 3,339 | 100% | Mixed | Mixed |

### Assistant-only loss masking

Given a tokenized conversation $x = (x_1, \dots, x_T)$ and a binary mask
$m_t \in \{0, 1\}$, the supervised fine-tuning loss averages negative
log-likelihood strictly over model-authored tokens:

$$\mathcal{L}_{\text{SFT}}(\theta) = -\frac{1}{\sum_{t=1}^{T} m_t} \sum_{t=1}^{T} m_t \log P_\theta(x_t \mid x_{<t})$$

In `train/lora/src/thor_lora/data.py`, `trained_characters()` sets $m_t = 1$
inside `<|turn>model\n...<turn|>` spans and $m_t = 0$ on system prompts, user
turns, and `<|tool_response>...</tool_response|>` blocks. Masked positions
receive `label = -100` (PyTorch `ignore_index`) so gradient updates do not fit
user prompts or external tool output.

### Leak-free ID-grouped validation

Because agentic and replay rows are upsampled (6x to 8x), a random row split
places duplicate trajectories in both train and validation.
`split_train_val_by_id()` in `train/lora/src/thor_lora/data.py` groups rows by
canonical `id`, holds out 5% of unique IDs, and keeps exactly one copy of each
held-out ID in validation. For `train_balanced_v4.jsonl`, this produces 3,181
training rows and 74 unique validation rows (67 engineering/agentic and 7
chat/humor replay) with zero ID overlap.

<figure>
<img src="figures/reasoning-lora-and-masking.svg" alt="Left: LoRA weight factorization showing frozen W0 in parallel with trainable rank-32 matrices A and B. Right: Gemma 4 wire-format token sequence showing masked system, user, and tool-response spans (label = -100) versus active model thought and reply spans.">
<figcaption><b>Figure 36.2</b> LoRA weight factorization (left) and assistant-only token loss masking (right).</figcaption>
</figure>

## Function-preserving depth up-scaling (30L to 39L)

Inserting randomly initialized layers into a pretrained decoder disrupts
intermediate hidden states at step 0. `train/lora/src/thor_lora/upscale.py`
instead constructs a 39-layer checkpoint that produces bit-identical step-0
logits to the 30-layer base model.

### Gemma 4 RMSNorm residual gate

For a vector $u \in \mathbb{R}^d$ and scale parameter $w \in \mathbb{R}^d$,
`Gemma4RMSNorm` (verified in `transformers.models.gemma4.modeling_gemma4`) is:

$$\mathrm{RMSNorm}(u; w) = \frac{u}{\sqrt{\frac{1}{d}\sum_{i=1}^{d} u_i^2 + \epsilon}} \odot w$$

Unlike earlier Gemma 1/2/3 layers that multiplied by $(1 + w)$, Gemma 4
multiplies directly by $w$. Setting $w = \mathbf{0}$ zeroes the sublayer
residual exactly.

### Cloning map and step-1 gradient

`upscale_checkpoint()` preserves Block 0 (layers 0 to 5) unchanged and clones
9 layers across Blocks 1 through 4 (8 sliding-attention layers and 1
full-attention layer at index 25): indices `9, 12, 17, 20, 25, 27, 29, 34, 37`.
Each new layer copies attention, shared MLP, router, and expert weights from
its preceding same-type layer, sets `layer_scalar = 1.0`, and zeroes only
`post_attention_layernorm.weight` and `post_feedforward_layernorm.weight`.

For residual input $h_{\text{in}}$ and cloned sublayer output $u = F(h_{\text{in}})$:

$$h_{\text{out}} = h_{\text{in}} + \mathrm{RMS}(u) \odot w$$

At step $t = 0$, $w = \mathbf{0}$ yields $h_{\text{out}} = h_{\text{in}}$.
During the first backward pass:

$$\frac{\partial \mathcal{L}}{\partial w} = \frac{\partial \mathcal{L}}{\partial h_{\text{out}}} \odot \mathrm{RMS}(u) \neq \mathbf{0}$$

Because $u = F(h_{\text{in}})$ comes from a cloned trained sublayer,
$\mathrm{RMS}(u)$ is non-zero and $w$ receives a non-zero gradient on step 1.

<figure>
<img src="figures/reasoning-depth-upscaling.svg" alt="Left: block-by-block mapping from 30 base layers to 39 upscaled layers with 9 cloned layers. Right: residual skip path and zero-initialized post-sublayer RMSNorm gate showing step-0 identity and non-zero step-1 gradient.">
<figcaption><b>Figure 36.3</b> Layer cloning map (left) and Gemma 4 RMSNorm identity gate (right).</figcaption>
</figure>

### Shard-by-shard loading on unified memory

A 33.2B BF16 checkpoint occupies 66.3 GiB on disk. Standard `from_pretrained()`
memory-maps all shards at once, which can hold 66 GiB of Linux page cache
alongside 66 GiB of CUDA allocations and trigger the kernel OOM killer on a
122 GiB unified-memory board. `_load_sharded_bf16_low_mem()` in
`train/lora/src/thor_lora/model.py` initializes the model on `meta`, streams
one `.safetensors` shard at a time to `cuda:0`, and calls
`os.posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED)` every 64 tensors to evict
page cache, capping peak load memory at weights plus one shard.

## Stage-1 SFT: LoRA, differential learning rates, and adaptive-k MoE

### Low-Rank Adaptation (LoRA)

For a frozen weight matrix $W_0 \in \mathbb{R}^{d_{\text{out}} \times d_{\text{in}}}$,
LoRA parameterizes the update as $\Delta W = B A$ with
$A \in \mathbb{R}^{r \times d_{\text{in}}}$ (Kaiming uniform init) and
$B \in \mathbb{R}^{d_{\text{out}} \times r}$ (zero init):

$$h = W_0 x + \frac{\alpha}{r} B A x$$

In `train/lora/configs/tigress-v3-33b-a5b-v4-sft-thor.toml`, rank $r = 32$ and
$\alpha = 32$ ($\alpha / r = 1.0$) are attached to all decoder projections
(`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`)
while `vision_tower` remains frozen.

### Differential learning rates

When the 9 expanded layers and MoE routers (~601M full-rank parameters) are
unfrozen alongside LoRA adapters, a single high learning rate (`5e-5` or `1e-4`)
causes router gradient spikes (measured up to `grad_norm = 384.8` in an earlier
single-LR run). `build_param_groups()` in `train/lora/src/thor_lora/train.py`
assigns separate learning rates per parameter class:

| Group | Parameters | Learning rate | Weight decay |
|---|---|---|---|
| Adapters and MoE gates | `lora_A`, `lora_B`, `phase_scale`, `router_a/b`, `compute_gate` | `3e-5` | `0.01` (0 on biases and norms) |
| Full-rank architectural | Expanded layers (`self_attn`, `mlp`, `router`, norms) and all routers | `5e-6` | `0.01` (0 on biases and norms) |

Training uses `paged_adamw_8bit` (8-bit quantized optimizer moments), micro-batch
size 1 with gradient accumulation 16 (effective batch size 16, 398 steps across
2.0 epochs), 5% linear warmup, cosine decay to 0, and global gradient clipping
at `max_grad_norm = 1.0`.

### Grammar-phase shared LoRA and adaptive-k regularization

`train/lora/src/thor_lora/tigress_moe.py` adds two lightweight mechanisms:

1. **O(1) grammar-phase shared LoRA**: Each token is tagged deterministically
   as `THOUGHT`, `CALLS`, or `FINISH` from the wire format. Plain chat rows
   without `<calls>` map to `FINISH`.
2. **Adaptive-k compute gate**: A linear gate selects $k_t \in [4, 10]$ active
   experts per token under the regularized objective:

$$\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{SFT}} + \lambda_{\text{bal}} \mathcal{L}_{\text{balance}} + \lambda_{\text{sp}} \mathcal{L}_{\text{sparsity}}$$

with $\lambda_{\text{bal}} = 0.01$ and $\lambda_{\text{sp}} = 0.005$.

### Measured Stage-1 curves and checkpoint selection

Figure 36.4 plots the measured telemetry from the 11h 58m Stage-1 SFT run on
Jetson AGX Thor (`runs/tigress-v3-33b-a5b-v4-sft/sft_v4.log`).

<figure>
<img src="figures/reasoning-sft-loss-and-moe-curves.svg" alt="Left: measured training loss moving average, raw training loss, and held-out validation loss across 2 epochs with minimum validation loss 1.3264 marked at step 175. Right: mean active experts k moving smoothly from 8.00 to 7.59 with final router entropy 4.51 nats.">
<figcaption><b>Figure 36.4</b> Measured Stage-1 SFT training loss, held-out validation loss, and adaptive-k trajectory across 398 steps.</figcaption>
</figure>

| Evaluation | Step | Epoch | Held-out `eval_loss` | Saved checkpoint |
|---|---|---|---|---|
| Eval 1 | 25 | 0.13 | 1.4693 | `best-adapter/` updated |
| Eval 3 | 75 | 0.38 | 1.3675 | `best-adapter/` updated |
| Eval 5 | 125 | 0.63 | 1.3388 | `best-adapter/` updated |
| Eval 7 | 175 | 0.88 | **1.3264** | **Final `best-adapter/` (selected)** |
| Eval 8 | 200 | 1.01 | 1.3280 | Overfitting begins |
| Eval 16 | 398 | 2.00 | 1.3433 | Discarded |

Training loss continued falling through Epoch 2 (`0.91` to `0.75`), while
held-out validation loss reached its minimum at step 175 (`1.3264`) and rose
to `1.3433` by step 398. Stage-1 export merges `best-adapter/` (step 175)
into `merged-bf16` rather than the final epoch.

## Stage-2 verifiable GRPO

Stage-1 SFT optimizes token likelihood on reference trajectories and does not
verify whether generated code compiles or passes tests. Stage-2 GRPO
(`train/lora/src/thor_lora/grpo.py`) optimizes directly against deterministic
compiler, linter, and grammar verifiers.

### Group-relative advantage and clipped objective

For each task $q$, the rollout loop samples $G = 4$ completions
$\{o_1, \dots, o_G\}$ from $\pi_{\theta_{\text{old}}}(\cdot \mid q)$ at
temperature $T = 0.7$. Each completion is checked by `rustc`, `cargo test`,
`clippy`, and the LL(1) tool grammar parser to obtain an exact scalar reward
$r_i \in [0, 1]$. Advantages are normalized within the group without a critic
network:

$$\hat{A}_i = \frac{r_i - \mu_r}{\sigma_r + \epsilon}, \qquad \mu_r = \frac{1}{G}\sum_{j=1}^{G} r_j, \qquad \sigma_r = \sqrt{\frac{1}{G}\sum_{j=1}^{G}(r_j - \mu_r)^2}$$

When $\sigma_r = 0$, every rollout has identical reward and the gradient step
is skipped (`[skip:zero-var]`). Otherwise, letting
$\rho_{i,t}(\theta) = \frac{\pi_\theta(o_{i,t} \mid q, o_{i,<t})}{\pi_{\theta_{\text{old}}}(o_{i,t} \mid q, o_{i,<t})}$,
the objective is:

$$\mathcal{J}_{\text{GRPO}}(\theta) = \frac{1}{G} \sum_{i=1}^{G} \frac{1}{|o_i|} \sum_{t=1}^{|o_i|} \left[ \min\big(\rho_{i,t}(\theta)\hat{A}_i,\; \mathrm{clip}(\rho_{i,t}(\theta), 1-\varepsilon, 1+\varepsilon)\hat{A}_i\big) - \beta \, D_{\text{KL}}\big(\pi_\theta \,\|\, \pi_{\text{ref}}\big) \right]$$

with $\varepsilon = 0.2$ and $\beta = 0.04$.

### In-place reference KL and disjoint evaluation

Loading a second frozen 66.3 GiB reference model would exceed 122 GiB unified
memory. `grpo.py` attaches a fresh rank-16 LoRA adapter (`lora_rank = 16`,
`lora_alpha = 32`, `lr = 1e-5`) to Stage-1 `merged-bf16` and computes
$\log \pi_{\text{ref}}$ in place via `model.disable_adapter()` under
`torch.no_grad()`, using zero duplicate base weights.

The 24 verifiable tasks are split into 18 training tasks
(`tigress-v3-grpo-train.jsonl`) and 6 held-out test tasks
(`tigress-v3-grpo-test.jsonl`). Greedy `pass@1` is measured on the 6 held-out
tasks at epochs 0, 1, and 2, saving only the highest-scoring held-out adapter.
With $\beta = 0.04$, measured KL remains in `0.001` to `0.002` nats so the
policy stays anchored to the Stage-1 chat and humor distribution.

<figure>
<img src="figures/reasoning-grpo-and-merge-flow.svg" alt="Left: four-step verifiable GRPO cycle with G=4 sampling, rustc and clippy verification, group-relative advantage, and clipped KL-anchored update via disable_adapter. Right: three-step release pipeline covering algebraic BF16 merge, selective NVFP4 expert quantization, and Hugging Face Hub publishing.">
<figcaption><b>Figure 36.5</b> Stage-2 verifiable GRPO loop (left) and algebraic merge, selective NVFP4 quantization, and Hub publishing (right).</figcaption>
</figure>

## Merging adapters and selective NVFP4 quantization

### Algebraic BF16 merge

For every LoRA-adapted linear layer, merging computes the exact equivalent
weight matrix:

$$W_{\text{merged}} = W_0 + \frac{\alpha}{r} B A$$

`merged_model()` in `train/lora/src/thor_lora/export.py` streams the base BF16
shards to `cuda:0`, loads `best-adapter/` and `tigress_moe.pt`, collapses
phase-conditioned shared adapters via `merge_static_track()`, calls
`adapter.merge_and_unload()`, and writes the merged BF16 safetensors shards
alongside `config.json`, `processor_config.json`, `chat_template.jinja`, and
`tokenizer.json`.

```bash
python -u -m thor_lora.cli export configs/tigress-v3-33b-a5b-v4-sft-thor.toml
```

### Selective NVFP4 quantization

NVFP4 stores weights in 4-bit floating point (`E2M1`: 1 sign bit, 2 exponent
bits, 1 mantissa bit) with FP8 (`E4M3`) scale factors per 16-element block and
one FP32 per-tensor scale. `export.py` keeps precision-sensitive modules in
BF16 and quantizes only the 128 routed experts:

| Module pattern | Precision | Reason |
|---|---|---|
| `*vision_tower*`, `*embed_vision*` | BF16 | Preserves image feature and OCR alignment |
| `*.self_attn*` | BF16 | Preserves attention scores across 262k context |
| `*.mlp*` (shared dense MLP) | BF16 | Active on every token; small memory share |
| `*.router*` | BF16 | Small matrix; quantization noise flips expert routing |
| `*lm_head*` | BF16 | Output logits are sensitive to 4-bit rounding |
| `*.experts.*` (128 routed experts) | NVFP4 | >85% of total parameters; compresses ~66 GiB to ~22 GiB |

Calibration runs 128 forward passes over `train_balanced_v4.jsonl` so the NVFP4
scales cover both `<calls>` trajectories and general chat prose.

## Verification and Hugging Face Hub publishing

### Pre-publish file checklist

Confirm that `runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4/` contains every
required file before uploading:

| File | Role | Failure if omitted |
|---|---|---|
| `config.json` | 39-layer dimensions, `layer_types`, `quantization_config` | vLLM fails to detect NVFP4 or layer count |
| `model-*.safetensors` + `model.safetensors.index.json` | Quantized weights and shard index | Incomplete load |
| `tokenizer.json`, `tokenizer_config.json`, `chat_template.jinja` | Gemma 4 `<|turn>` and `<|channel>thought` tokens | Broken chat formatting |
| `processor_config.json` | Vision processor metadata | vLLM multimodal warmup failure on images |
| `README.md` | Model Card with YAML metadata, recipe, and license | Missing Hub indexing and pipeline tag |

### Local vLLM smoke test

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

### Publishing to Hugging Face Hub

Authenticate with a write-scoped token (never committed to git):

```bash
hf auth login
```

Add `merged-nvfp4/README.md` with YAML frontmatter:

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

39-layer depth-upscaled Gemma 4 MoE (33.2B total, 5.0B peak active), trained
with assistant-masked Stage-1 SFT (81% systems/agentic + 19% chat and tech
humor replay), Stage-2 execution-verified GRPO (KL beta=0.04), and selective
NVFP4 export.
```

Create the repository, upload the verified directory, and tag an immutable
release revision:

```bash
hf repo create arpanpathak/tigress-33b-a5b-v4-nvfp4 --repo-type model --exist-ok

hf upload arpanpathak/tigress-33b-a5b-v4-nvfp4 \
  ~/Projects/thor-thunder-tigress-platform/runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4 \
  . \
  --commit-message "Release Tigress-33B-A5B-MoE v4 (SFT step-175 best-val + GRPO + selective NVFP4)"

hf repo tag create arpanpathak/tigress-33b-a5b-v4-nvfp4 v4.0-nvfp4 --repo-type model
```

## Command reference

| Stage | Command | Output |
|---|---|---|
| Build v4 mixed corpus | `python3 train/agentic/build_chat_humor_replay.py` | `train/agentic/dist/train_balanced_v4.jsonl` |
| Depth up-scale 30L to 39L | `python -m thor_lora.upscale --src ... --dst ~/models/hf/tigress-v3-33b-a5b-init-bf16` | `~/models/hf/tigress-v3-33b-a5b-init-bf16` |
| Stage-1 SFT and BF16 merge | `bash train/lora/scripts/launch_33b_v4_sft_thor.sh` | `runs/tigress-v3-33b-a5b-v4-sft/merged-bf16` |
| Live telemetry dashboard | `python3 train/agentic/train_dashboard.py 8789` | `http://127.0.0.1:8789` |
| Stage-2 GRPO and NVFP4 export | `bash train/lora/scripts/launch_33b_v4_grpo_thor.sh` | `runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4` |
| Publish to Hugging Face | `hf upload arpanpathak/tigress-33b-a5b-v4-nvfp4 <dir> .` | `huggingface.co/arpanpathak/tigress-33b-a5b-v4-nvfp4` |
