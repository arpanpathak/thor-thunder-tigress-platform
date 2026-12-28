# Fine-Tuning a Sparse MoE Reasoning Model on Unified Edge Memory

**Author:** Arpan Pathak  
**Hardware:** NVIDIA Jetson AGX Thor (128 GiB LPDDR5X Unified Memory, 122 GiB usable, 0 B swap)  
**Target Checkpoint:** Tigress-33B-A5B-MoE v4 (39 layers, 33.2B total parameters, 5.0B peak active parameters)

---

## 1. End-to-End Post-Training Procedure

To adapt a sparse Mixture-of-Experts (MoE) reasoning model on a single 128 GiB Jetson AGX Thor, you execute six sequential stages inside one shared memory pool:

1. Verify the parameter counts, numeric formats, and unified-memory budget of the 26B-A4B base checkpoint.
2. Expand the checkpoint from 30 layers to 39 layers using function-preserving depth up-scaling.
3. Build a mixed dataset (`train_balanced_v4.jsonl`) with 81.0% structured engineering/agentic trajectories and 19.0% general-chat, tech-humor, sarcasm, and banter replay, and partition a leak-free held-out validation split.
4. Run Stage-1 supervised fine-tuning (SFT) with assistant-only loss masking, Low-Rank Adaptation (LoRA), differential learning rates, and adaptive-\\(k\\) routing, retaining the lowest-validation checkpoint (`best-adapter/`).
5. Run Stage-2 execution-verified Group Relative Policy Optimization (GRPO) with deterministic compiler rewards and an in-place Kullback-Leibler (KL) anchor.
6. Merge the winning adapter algebraically into BF16, apply selective NVFP4 quantization to the 128 routed experts, verify inference under `vllm serve`, and publish to Hugging Face Hub.

![Six-stage post-training pipeline and unified-memory budget on Jetson AGX Thor](figures/reasoning-training-pipeline.svg)

---

## 2. Formal Mathematical Definitions

### 2.1 Numeric Formats on Edge Hardware

Every parameter matrix and activation tensor is stored in a finite-precision floating-point format.

| Format | Bits / Value | Layout (Sign / Exp / Mantissa) | Bytes per 1B Params | Usage |
| :--- | ---: | :--- | ---: | :--- |
| FP32 | 32 | 1 / 8 / 23 | 4.00 GB | Master accumulations, per-tensor global scales, loss scalars |
| BF16 | 16 | 1 / 8 / 7 | 2.00 GB | Training weights, attention, shared MLP, routers, vision tower, `lm_head` |
| FP8 (`E4M3`) | 8 | 1 / 4 / 3 | 1.00 GB | Paged KV cache at inference; per-block scales for NVFP4 |
| NVFP4 (`E2M1`) | 4 + block scale | 1 / 2 / 1 (group-16 FP8 scale) | ~0.56 GB | 128 routed MoE expert matrices during vLLM serving |

BF16 has the same 8-bit exponent range as FP32 at half the memory size, so you avoid gradient overflow and underflow during backpropagation. NVFP4 stores each expert weight in 4 bits with one shared FP8 scale factor per 16 weights and one FP32 scale factor per tensor, reducing expert storage by roughly 3.5x relative to BF16.

### 2.2 Tokenization, Logits, and Autoregressive Probability

**Definition 2.1 (Vocabulary and Token Sequence).** Let \\(\mathcal{V}\\) be a finite discrete set of subword symbols with size \\(|\mathcal{V}|\\) (for Gemma 4, \\(|\mathcal{V}| = 262{,}144\\)). Using a tokenizer, you map any UTF-8 byte string to an ordered integer sequence \\(x = (x\_1, x\_2, \dots, x\_T)\\) with \\(x\_t \in \{0, \dots, |\mathcal{V}| - 1\}\\).

**Definition 2.2 (Autoregressive Factorization).** For parameter vector \\(\theta\\), the joint probability of sequence \\(x\\) is factored from left to right:

\\[
P\_\theta(x\_1, \dots, x\_T) = \prod\_{t=1}^{T} P\_\theta(x\_t \mid x\_{<t})
\\]

At position \\(t\\), you obtain a hidden state vector \\(h\_t \in \mathbb{R}^{d}\\) (\\(d = 2816\\) in Gemma 4 26B-A4B), multiply by the unembedding matrix \\(W\_{\text{head}} \in \mathbb{R}^{|\mathcal{V}| \times d}\\) to obtain logits \\(z\_t = W\_{\text{head}} h\_t \in \mathbb{R}^{|\mathcal{V}|}\\), and apply softmax to obtain probabilities:

\\[
P\_\theta(x\_t = v \mid x\_{<t}) = \frac{\exp(z\_{t,v})}{\sum\_{u \in \mathcal{V}} \exp(z\_{t,u})}
\\]

**Definition 2.3 (Reasoning Model Wire Format).** A reasoning model is a causal language model whose training sequences include an explicit scratchpad span (`<|channel>thought ... <channel|>` in Gemma 4) before the tool call or final answer. At inference time, you allocate decode tokens to this span so intermediate algebraic or planning steps are written into context prior to sampling final output tokens.

### 2.3 Cross-Entropy Loss, Gradients, and AdamW

**Definition 2.4 (Per-Token Cross-Entropy Loss).** For ground-truth token \\(x\_t\\) with predicted probability \\(p\_t = P\_\theta(x\_t \mid x\_{<t}) \in (0, 1]\\), the negative log-likelihood is:

\\[
\ell\_t(\theta) = -\log p\_t
\\]

At \\(p\_t = 1.0\\), \\(\ell\_t = 0\\) (zero error). At \\(p\_t = 0.5\\), \\(\ell\_t \approx 0.693\\) nats. As \\(p\_t \to 0\\), \\(\ell\_t \to +\infty\\). When you minimize the mean of \\(\ell\_t(\theta)\\), you increase the probability assigned to target tokens.

**Definition 2.5 (Gradient and AdamW Update).** The gradient \\(g\_s = \nabla\_\theta \mathcal{L} \in \mathbb{R}^{|\theta|}\\) is the vector of partial derivatives of loss with respect to every trainable parameter at optimizer step \\(s\\). With learning rate \\(\eta\_s\\), weight decay \\(\lambda\\), and exponential decay rates \\(\beta\_1 = 0.9\\), \\(\beta\_2 = 0.999\\), you update running first and second moment estimates \\(m\_s\\) and \\(v\_s\\):

\\[
m\_s = \beta\_1 m\_{s-1} + (1 - \beta\_1) g\_s, \qquad v\_s = \beta\_2 v\_{s-1} + (1 - \beta\_2) g\_s^2
\\]

\\[
\theta\_s = (1 - \eta\_s \lambda)\theta\_{s-1} - \eta\_s \frac{\hat{m}\_s}{\sqrt{\hat{v}\_s} + \epsilon}
\\]

where \\(\hat{m}\_s = m\_s / (1 - \beta\_1^s)\\) and \\(\hat{v}\_s = v\_s / (1 - \beta\_2^s)\\). With `paged_adamw_8bit`, you quantize \\(m\_s\\) and \\(v\_s\\) to 8 bits per element, cutting optimizer RAM by roughly 75% compared to FP32 AdamW.

**Definition 2.6 (Gradient Accumulation and Clipping).** When unified memory fits only micro-batch size \\(B\_\mu = 1\\) sequence of length 4,096, you accumulate gradients over \\(K = 16\\) consecutive micro-batches before applying one optimizer step, giving effective batch size \\(B\_{\text{eff}} = B\_\mu \cdot K = 16\\). Before each update, you compute the global \\(L\_2\\) norm \\(\|g\|\_2\\) and rescale \\(g \leftarrow g \cdot \min(1, \tau / \|g\|\_2)\\) with \\(\tau = 1.0\\) (`max_grad_norm = 1.0`).

### 2.4 Sparse Mixture-of-Experts (MoE)

**Definition 2.7 (Top-\\(k\\) Sparse MoE Layer).** In a dense transformer, you evaluate one feed-forward block on every token. In a sparse MoE layer with \\(E\\) expert networks \\(\{f\_1, \dots, f\_E\}\\) and router matrix \\(W\_r \in \mathbb{R}^{E \times d}\\), you compute routing logits \\(g(h\_t) = W\_r h\_t \in \mathbb{R}^E\\), select the index set \\(\mathcal{T}\_k(h\_t) \subset \{1, \dots, E\}\\) of the \\(k\\) largest logits, and evaluate only those \\(k\\) experts:

\\[
y\_{\text{MoE}}(h\_t) = \sum\_{e \in \mathcal{T}\_k(h\_t)} p\_e(h\_t) \, f\_e(h\_t), \qquad p\_e(h\_t) = \frac{\exp(g\_e(h\_t))}{\sum\_{j \in \mathcal{T}\_k(h\_t)} \exp(g\_j(h\_t))}
\\]

In Gemma 4 26B-A4B, each decoder layer has \\(E = 128\\) routed experts alongside one always-active dense shared MLP. **Total parameters** (26B base, 33.2B upscaled) set memory residency; **active parameters** (4B base at \\(k=8\\), 5.0B peak upscaled at \\(k=10\\), 3.21B fast-path at \\(k=4\\)) set FLOPs and memory bandwidth per generated token.

### 2.5 Unified-Memory Budget on Jetson AGX Thor

Jetson AGX Thor has 122 GiB of usable unified LPDDR5X RAM shared by Linux, page cache, CPU tensors, and CUDA kernels, with 0 B swap. You stop `thor-vllm` and `thor-vllm-cascade` (~90 GiB) prior to launching training.

| System Quantity | Base 26B-A4B | Upscaled 33B-A5B (v4) | Operational Requirement |
| :--- | ---: | ---: | :--- |
| Decoder layers | 30 | 39 (+9 cloned) | Budget +14 GiB BF16 weight residency |
| Hidden width \\(d\\) | 2,816 | 2,816 | Identical per-layer KV cache width |
| Routed experts \\(E\\) / active \\(k\\) | 128 / 8 | 128 / \\(k \in [4, 10]\\) | 5.0B peak active; 3.21B at \\(k=4\\) |
| BF16 checkpoint on disk | ~52 GiB | 66.3 GiB | Stream shards to avoid mmap double-buffering |
| Peak training RAM (BF16 + 8-bit AdamW) | ~88 GiB | ~114 GiB | Enable `gradient_checkpointing = true` |
| Exported NVFP4 size | ~17.6 GiB | ~22 GiB | Leaves >95 GiB for FP8 KV cache at inference |

---

## 3. Dataset Replay, Loss Masking, and Validation Splits

### 3.1 Preventing Narrow-Domain Persona Collapse

In `train_balanced.jsonl` (659 rows) and `train_balanced_v3.jsonl` (2,703 rows), 100% of rows carried one identical system prompt (`"You are a Staff Engineer. Think concisely, then emit one <calls> block per turn..."`) and ended in `<calls>...</calls>` tool blocks, with zero casual chat, banter, or meme examples. When you update all decoder projections on 100% structured tool trajectories without conversational replay, you overwrite conversational tone and humor comprehension.

To retain both tool calling and natural conversation, we built `train_balanced_v4.jsonl` with `train/agentic/build_chat_humor_replay.py` by combining all 2,703 cleaned v3 rows with 106 hand-written chat, tech-humor, sarcasm, meme-literacy, and playful banter conversations (upsampled 6x to 636 rows, 19.0% of the corpus). Replay rows have zero `<calls>` wrappers and varied or empty system prompts (50% empty, 25% chat UI, 25% short conversational).

| Corpus Slice | Unique Rows | Upsample | Total Rows | Share | System Prompt | `<calls>` Block |
| :--- | ---: | ---: | ---: | ---: | :--- | :--- |
| Hand-crafted agentic trajectories | ~160 | 8x | 1,280+ | ~38.3% | Staff Engineer tool spec | Required |
| Systems books and primary docs | ~1,420 | 1x | 1,423 | ~42.6% | Staff Engineer tool spec | Required (`finish`) |
| Chat, tech humor, memes, banter | 106 | 6x | 636 | 19.0% | 50% empty, 25% UI, 25% short | None |
| Total (`train_balanced_v4.jsonl`) | ~1,686 | N/A | 3,339 | 100.0% | Mixed | Mixed |

### 3.2 Assistant-Only Loss Masking

**Definition 3.1 (Masked SFT Cross-Entropy).** Given token sequence \\(x = (x\_1, \dots, x\_T)\\) and binary mask \\(m\_t \in \{0, 1\}\\), you compute supervised fine-tuning loss strictly over model-authored tokens:

\\[
\mathcal{L}\_{\text{SFT}}(\theta) = -\frac{1}{\sum\_{t=1}^{T} m\_t} \sum\_{t=1}^{T} m\_t \log P\_\theta(x\_t \mid x\_{<t})
\\]

In `train/lora/src/thor_lora/data.py` (`trained_characters()`), you set \\(m\_t = 1\\) inside `<|turn>model\n...<turn|>` spans and \\(m\_t = 0\\) on `<|turn>system`, `<|turn>user`, and `<|tool_response>` spans, assigning `label[t] = -100` (PyTorch `ignore_index`) wherever \\(m\_t = 0\\). You therefore spend zero gradient updates fitting user prompts or compiler stdout.

### 3.3 Leak-Free ID-Grouped Validation

Because high-value trajectories are upsampled 6x to 8x, a row-level random split puts copies of identical conversations in both train and validation. In `split_train_val_by_id()` (`train/lora/src/thor_lora/data.py`), you group rows by canonical `id`, hold out 5% of unique IDs, and keep exactly one copy of each held-out ID in validation. On `train_balanced_v4.jsonl`, you get 3,181 training rows and 74 unique validation rows (67 engineering/agentic and 7 chat/humor replay) with zero ID overlap.

![LoRA weight factorization and assistant-only token loss masking](figures/reasoning-lora-and-masking.svg)

---

## 4. Function-Preserving Depth Up-Scaling (30L to 39L)

When you insert randomly initialized layers into a pretrained decoder, you corrupt intermediate hidden states on step 0. With function-preserving depth up-scaling (`train/lora/src/thor_lora/upscale.py`), you expand 30 layers to 39 layers while preserving bit-identical step-0 logits.

### 4.1 Gemma 4 RMSNorm Residual Gate

**Definition 4.1 (Gemma 4 RMSNorm).** For vector \\(u \in \mathbb{R}^d\\) and scale vector \\(w \in \mathbb{R}^d\\), `Gemma4RMSNorm` (verified in `transformers.models.gemma4.modeling_gemma4`) is:

\\[
\mathrm{RMSNorm}(u; w) = \frac{u}{\sqrt{\frac{1}{d}\sum\_{i=1}^{d} u\_i^2 + \epsilon}} \odot w
\\]

Unlike Gemma 1, 2, and 3 (which used \\(1 + w\\)), Gemma 4 multiplies directly by \\(w\\). Setting \\(w = \mathbf{0}\\) therefore zeroes the residual output exactly.

### 4.2 Layer Cloning Map and Non-Zero Step-1 Gradients

With `upscale_checkpoint()`, you keep Block 0 (layers `0..5`) untouched and insert 9 cloned layers across Blocks 1 through 4 (8 sliding-attention layers and 1 full-attention layer at index `25`): indices `9, 12, 17, 20, 25, 27, 29, 34, 37`, with `top_k_experts = 10` in `config.json`. For every new layer, you copy attention, shared MLP, router, and expert weights from the preceding same-type layer, set `layer_scalar = 1.0`, and zero-initialize only `post_attention_layernorm.weight` and `post_feedforward_layernorm.weight`.

For residual input \\(h\_{\text{in}}\\) and cloned sublayer output \\(u = F(h\_{\text{in}})\\):

\\[
h\_{\text{out}} = h\_{\text{in}} + \mathrm{RMS}(u) \odot w
\\]

At step \\(t = 0\\), \\(w = \mathbf{0}\\) yields \\(h\_{\text{out}} = h\_{\text{in}}\\). On the first backward pass:

\\[
\frac{\partial \mathcal{L}}{\partial w} = \frac{\partial \mathcal{L}}{\partial h\_{\text{out}}} \odot \mathrm{RMS}(u) \neq \mathbf{0}
\\]

Because \\(u = F(h\_{\text{in}})\\) is computed from a cloned trained sublayer, \\(\mathrm{RMS}(u)\\) is non-zero, so you obtain a non-zero gradient on \\(w\\) at step 1 without stalling at a saddle point.

![Function-preserving depth up-scaling from 30L to 39L](figures/reasoning-depth-upscaling.svg)

### 4.3 Shard-by-Shard Streaming on Unified Memory

The upscaled 33.2B BF16 checkpoint is 66.3 GiB on disk. Standard `from_pretrained()` can keep 66 GiB of mmap page cache alongside 66 GiB of CUDA allocations and trigger an OOM kill on 122 GiB unified memory. In `_load_sharded_bf16_low_mem()` (`train/lora/src/thor_lora/model.py`), you instantiate the model on PyTorch's `meta` device, stream one `.safetensors` shard at a time to `cuda:0`, and call `os.posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED)` every 64 tensors to evict page cache, capping peak load memory at weights plus one shard.

---

## 5. Stage-1 SFT: LoRA, Differential Learning Rates, and Adaptive-k MoE

### 5.1 Low-Rank Adaptation (LoRA)

**Definition 5.1 (LoRA Parameterization).** For frozen matrix \\(W\_0 \in \mathbb{R}^{d\_{\text{out}} \times d\_{\text{in}}}\\), you constrain the update \\(\Delta W\\) to rank \\(r \ll \min(d\_{\text{out}}, d\_{\text{in}})\\) via \\(\Delta W = B A\\) with \\(A \in \mathbb{R}^{r \times d\_{\text{in}}}\\) (Kaiming uniform init) and \\(B \in \mathbb{R}^{d\_{\text{out}} \times r}\\) (zero init):

\\[
h = W\_0 x + \frac{\alpha}{r} B A x
\\]

In `train/lora/configs/tigress-v3-33b-a5b-v4-sft-thor.toml`, you attach \\(r = 32\\), \\(\alpha = 32\\) (\\(\alpha / r = 1.0\\)), and dropout `0.05` to all decoder linear projections (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`) while keeping `vision_tower` frozen.

### 5.2 Differential Learning Rates

Alongside LoRA adapters, you unfreeze full-rank attention, shared MLP, router, and norm weights on the 9 expanded layers plus all MoE routers (~601M full-rank parameters), while leaving all 128 routed expert matrices frozen. Using one shared adapter learning rate (`5e-5` or `1e-4`) across both groups caused severe router gradient spikes (`grad_norm = 384.8` in an earlier single-LR run).

In `build_param_groups()` (`train/lora/src/thor_lora/train.py`), you assign two learning rates:

| Parameter Group | Included Modules | Learning Rate | Weight Decay |
| :--- | :--- | ---: | ---: |
| Adapters and MoE gates | `lora_A`, `lora_B`, `phase_scale`, `router_a/b`, `compute_gate` | `3e-5` | `0.01` (`0.0` on biases and norms) |
| Full-rank architectural | Expanded layers (`self_attn`, `mlp`, `router`, norms) and all routers | `5e-6` | `0.01` (`0.0` on biases and norms) |

You train with `paged_adamw_8bit`, micro-batch size `1`, gradient accumulation `16` (effective batch size `16`, 398 steps over 2.0 epochs), 5% linear warmup, cosine decay to `0`, and `max_grad_norm = 1.0`.

### 5.3 Grammar-Phase Shared LoRA and Adaptive-k Auxiliary Losses

In `train/lora/src/thor_lora/tigress_moe.py`, you attach two modules:

1. **O(1) Grammar-Phase Shared LoRA**: You tag each token deterministically as `THOUGHT` (0), `CALLS` (1), or `FINISH` (2) from wire delimiters. Plain chat replay turns without `<calls>` take phase `FINISH`.
2. **Adaptive-\\(k\\) Compute Gate**: You add a per-layer linear gate selecting \\(k\_t \in [4, 10]\\) active experts per token under:

\\[
\mathcal{L}\_{\text{total}} = \mathcal{L}\_{\text{SFT}} + \lambda\_{\text{bal}} \mathcal{L}\_{\text{balance}} + \lambda\_{\text{sp}} \mathcal{L}\_{\text{sparsity}}
\\]

with \\(\lambda\_{\text{bal}} = 0.01\\) and \\(\lambda\_{\text{sp}} = 0.005\\).

### 5.4 Measured Stage-1 Curves and Early-Best Checkpoint Selection

Measured telemetry from the 11 h 58 m Stage-1 SFT run (`runs/tigress-v3-33b-a5b-v4-sft/sft_v4.log`) is plotted below.

![Measured Stage-1 SFT learning curves on Tigress-33B-A5B v4](figures/reasoning-sft-loss-and-moe-curves.svg)

| Evaluation | Step | Epoch | Held-Out `eval_loss` | Checkpoint Action |
| :--- | ---: | ---: | ---: | :--- |
| Eval 1 | 25 | 0.13 | 1.4693 | Saved to `best-adapter/` |
| Eval 3 | 75 | 0.38 | 1.3675 | Saved to `best-adapter/` |
| Eval 5 | 125 | 0.63 | 1.3388 | Saved to `best-adapter/` |
| **Eval 7 (Selected)** | **175** | **0.88** | **1.3264** | **Retained in `best-adapter/`** |
| Eval 8 | 200 | 1.01 | 1.3280 | Epoch-2 overfitting begins |
| Eval 16 (Final) | 398 | 2.00 | 1.3433 | Discarded in favor of step 175 |

During Epoch 2, training loss dropped from `0.91` to `0.75` while held-out validation loss reached its global minimum at **step 175 (`1.3264`)** and drifted up to `1.3433`. Because you evaluate on the deduplicated 74-row validation split every 25 steps and persist only the lowest-validation checkpoint to `best-adapter/`, you merge step 175 into `merged-bf16` rather than the final epoch. Across 398 steps, `mean_k` converged smoothly from `8.00` to `7.59` with final router entropy `4.51` nats.

---

## 6. Stage-2 Verifiable GRPO

With SFT alone, you maximize token likelihood on reference trajectories without verifying whether generated code compiles or passes tests. In Stage 2 (`train/lora/src/thor_lora/grpo.py`), you apply Group Relative Policy Optimization (GRPO) against deterministic execution verifiers.

### 6.1 Group-Relative Advantage and Clipped Objective

**Definition 6.1 (Group-Relative Advantage).** For each task prompt \\(q\\), you sample \\(G = 4\\) candidate completions \\(\{o\_1, \dots, o\_G\}\\) from \\(\pi\_{\theta\_{\text{old}}}(\cdot \mid q)\\) at temperature \\(T = 0.7\\) (up to 640 new tokens). You verify each completion with `rustc`, `cargo test`, `clippy`, and the LL(1) grammar parser to obtain an exact scalar reward \\(r\_i \in [0, 1]\\), and you normalize rewards within the group without a critic network:

\\[
\hat{A}\_i = \frac{r\_i - \mu\_r}{\sigma\_r + \epsilon}, \qquad \mu\_r = \frac{1}{G}\sum\_{j=1}^{G} r\_j, \qquad \sigma\_r = \sqrt{\frac{1}{G}\sum\_{j=1}^{G}(r\_j - \mu\_r)^2}
\\]

When all \\(G\\) completions earn identical reward (\\(\sigma\_r = 0\\)), \\(\hat{A}\_i = 0\\) for all \\(i\\) and you skip the gradient update (`[skip:zero-var]`).

**Definition 6.2 (Clipped GRPO Objective with KL Anchor).** With token probability ratio \\(\rho\_{i,t}(\theta) = \frac{\pi\_\theta(o\_{i,t} \mid q, o\_{i,<t})}{\pi\_{\theta\_{\text{old}}}(o\_{i,t} \mid q, o\_{i,<t})}\\), you maximize:

\\[
\mathcal{J}\_{\text{GRPO}}(\theta) = \frac{1}{G} \sum\_{i=1}^{G} \frac{1}{|o\_i|} \sum\_{t=1}^{|o\_i|} \left[ \min\big(\rho\_{i,t}(\theta)\hat{A}\_i,\; \mathrm{clip}(\rho\_{i,t}(\theta), 1-\varepsilon, 1+\varepsilon)\hat{A}\_i\big) - \beta \, D\_{\text{KL}}\big(\pi\_\theta \,\|\, \pi\_{\text{ref}}\big) \right]
\\]

with clip threshold \\(\varepsilon = 0.2\\) and KL coefficient \\(\beta = 0.04\\).

### 6.2 In-Place Reference Policy and Disjoint Evaluation

Loading a second frozen 66.3 GiB reference model would exceed 122 GiB unified memory. Instead, you attach a fresh rank-16 LoRA adapter (`lora_rank = 16`, `lora_alpha = 32`, `lr = 1e-5`) to Stage-1 `merged-bf16` and compute \\(\log \pi\_{\text{ref}}\\) in place by calling `model.disable_adapter()` under `torch.no_grad()`, using zero duplicate base weights.

You partition the 24 compiler-verified tasks into 18 training tasks (`tigress-v3-grpo-train.jsonl`) and 6 strictly held-out test tasks (`tigress-v3-grpo-test.jsonl`), and you measure greedy `pass@1` on the 6 held-out tasks at epochs 0, 1, and 2, retaining only the highest-scoring held-out adapter. With \\(\beta = 0.04\\), measured KL stays near `0.001` to `0.002` nats so the Stage-1 chat and humor distribution remains intact.

![Stage-2 verifiable GRPO loop, algebraic BF16 merge, selective NVFP4 quantization, and HF Hub publishing](figures/reasoning-grpo-and-merge-flow.svg)

---

## 7. Merging Adapters and Selective NVFP4 Quantization

### 7.1 Algebraic Merge to BF16

For every LoRA-adapted projection, you fold the adapter matrices directly into the base weight matrix with zero approximation error:

\\[
W\_{\text{merged}} = W\_0 + \frac{\alpha}{r} B A
\\]

In `merged_model()` (`train/lora/src/thor_lora/export.py`), you stream the base BF16 shards onto `cuda:0`, load `best-adapter/` and `tigress_moe.pt`, fold phase-conditioned shared adapters via `merge_static_track()`, call `adapter.merge_and_unload()`, and write the merged BF16 safetensors shards alongside `config.json`, `processor_config.json`, `chat_template.jinja`, and `tokenizer.json`:

```bash
python -u -m thor_lora.cli export configs/tigress-v3-33b-a5b-v4-sft-thor.toml
```

### 7.2 Selective NVFP4 Quantization

With NVIDIA Model Optimizer (`modelopt`) in `train/lora/src/thor_lora/export.py`, you exclude precision-sensitive modules from 4-bit quantization and quantize only the 128 routed MoE experts per layer:

| Module Pattern | Export Precision | Rationale |
| :--- | :--- | :--- |
| `*vision_tower*`, `*embed_vision*` | BF16 | Image feature and OCR precision |
| `*.self_attn*` | BF16 | Attention score accuracy across 262k context |
| `*.mlp*` (shared dense MLP) | BF16 | Always-active per token; small memory share |
| `*.router*` | BF16 | Small matrix; quantization noise flips top-\\(k\\) routing |
| `*lm_head*` | BF16 | Output vocabulary logits are sensitive to 4-bit rounding |
| `*.experts.*` (128 routed experts) | NVFP4 | >85% of parameters; compresses ~66.3 GiB to ~22 GiB |

For calibration (`calibration_batches()`), you run 128 forward passes on `train_balanced_v4.jsonl` so NVFP4 block scales cover both `<calls>` tool trajectories and general chat prose.

---

## 8. Verification and Publishing to Hugging Face Hub

### 8.1 Pre-Publish File Checklist

Verify that `runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4/` contains every required file before upload:

| File | Required Contents | Failure if Omitted |
| :--- | :--- | :--- |
| `config.json` | 39-layer dimensions, `layer_types`, `quantization_config` | vLLM fails to detect NVFP4 or layer count |
| `model-*.safetensors` + `model.safetensors.index.json` | Quantized tensors and shard map | Incomplete weight load |
| `tokenizer.json`, `tokenizer_config.json`, `chat_template.jinja` | Gemma 4 `<|turn>` and `<|channel>thought` tokens | Broken chat formatting or missing thinking channel |
| `processor_config.json` | Multimodal vision processor metadata | vLLM multimodal warmup failure on image input |
| `README.md` | Model Card with YAML frontmatter, recipe, evals, and license | Missing Hub indexing and `pipeline_tag` |

### 8.2 Local vLLM Verification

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

### 8.3 Publishing to Hugging Face Hub

1. Authenticate with a write-scoped Hugging Face token (never commit tokens to git):

```bash
hf auth login
```

2. Write `merged-nvfp4/README.md` with YAML frontmatter:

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

39-layer depth-upscaled Gemma 4 MoE (`33.2B` total parameters, `5.0B` peak active),
trained with assistant-masked Stage-1 SFT (`81%` systems/agentic + `19%` chat and
tech-humor replay), Stage-2 execution-verified GRPO (`KL beta = 0.04`), and
selective NVFP4 quantization.
```

3. Create the repository, upload the verified directory, and tag an immutable release revision:

```bash
hf repo create arpanpathak/tigress-33b-a5b-v4-nvfp4 --repo-type model --exist-ok

hf upload arpanpathak/tigress-33b-a5b-v4-nvfp4 \
  ~/Projects/thor-thunder-tigress-platform/runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4 \
  . \
  --commit-message "Release Tigress-33B-A5B-MoE v4 (SFT step-175 best-val + GRPO + selective NVFP4)"

hf repo tag create arpanpathak/tigress-33b-a5b-v4-nvfp4 v4.0-nvfp4 --repo-type model
```

---

## 9. End-to-End Command Reference

| Stage | Command | Output Artifact |
| :--- | :--- | :--- |
| Build v4 mixed corpus | `python3 train/agentic/build_chat_humor_replay.py` | `train/agentic/dist/train_balanced_v4.jsonl` |
| Depth up-scale 30L to 39L | `python -m thor_lora.upscale --src ... --dst ~/models/hf/tigress-v3-33b-a5b-init-bf16` | `~/models/hf/tigress-v3-33b-a5b-init-bf16` |
| Stage-1 SFT and BF16 merge | `bash train/lora/scripts/launch_33b_v4_sft_thor.sh` | `runs/tigress-v3-33b-a5b-v4-sft/merged-bf16` |
| Live telemetry dashboard | `python3 train/agentic/train_dashboard.py 8789` | `http://127.0.0.1:8789` |
| Stage-2 GRPO and NVFP4 export | `bash train/lora/scripts/launch_33b_v4_grpo_thor.sh` | `runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4` |
| Publish to Hugging Face | `hf upload arpanpathak/tigress-33b-a5b-v4-nvfp4 <dir> .` | `huggingface.co/arpanpathak/tigress-33b-a5b-v4-nvfp4` |
