# Fine-Tuning a Sparse MoE Reasoning Model on Unified Edge Memory

**Author:** Arpan Pathak  
**Platform:** NVIDIA Jetson AGX Thor (128 GiB LPDDR5X Unified Memory, 122 GiB usable, 0 B swap)  
**Target Checkpoint:** Tigress-33B-A5B-MoE v4 (39 layers, 33.2B total parameters, 5.0B peak active parameters)

---

## 1. Post-Training Architecture on Unified Memory

Training a sparse Mixture-of-Experts (MoE) reasoning model on a single 128 GiB NVIDIA Jetson AGX Thor requires executing six sequential operations inside one 122 GiB shared memory pool with zero swap space. First, you verify the parameter counts, floating-point formats, and memory ceiling of the 26B-A4B base checkpoint. Second, you expand the 30-layer base checkpoint to 39 layers through function-preserving depth up-scaling so that step-0 outputs match the base checkpoint bit for bit. Third, you construct a mixed training corpus (`train_balanced_v4.jsonl`) that pairs 81.0% structured engineering trajectories with 19.0% general-chat, humor, and banter replay, and you separate a leak-free held-out validation set. Fourth, you run Stage-1 supervised fine-tuning (SFT) with assistant-only loss masking, Low-Rank Adaptation (LoRA), differential learning rates, and adaptive-\\(k\\) routing, retaining the checkpoint with the lowest validation loss (`best-adapter/`). Fifth, you run Stage-2 Group Relative Policy Optimization (GRPO) against deterministic compiler and grammar verifiers while anchoring the policy to Stage-1 weights through an in-place Kullback-Leibler (KL) penalty. Finally, you merge the winning adapter algebraically into BF16, apply selective NVFP4 quantization to the 128 routed experts, smoke-test the quantized directory under `vllm serve`, and publish the verified checkpoint to Hugging Face Hub.

![Six-stage post-training pipeline and unified-memory budget on Jetson AGX Thor](figures/reasoning-training-pipeline.svg)

---

## 2. Formal Foundations

### 2.1 Floating-Point Storage Formats

Every weight matrix and intermediate activation vector in a neural network is stored in a finite-precision binary floating-point representation. Selecting the wrong precision during training causes gradient underflow or out-of-memory termination; selecting the wrong precision during export degrades reasoning accuracy or wastes unified memory.

| Format | Bits per Value | Bit Layout (Sign / Exponent / Mantissa) | Memory per 1B Params | Engineering Role |
| :--- | ---: | :--- | ---: | :--- |
| FP32 | 32 | 1 / 8 / 23 | 4.00 GB | Master accumulations, per-tensor global scales, scalar losses |
| BF16 | 16 | 1 / 8 / 7 | 2.00 GB | Training weights, attention, shared MLP, routers, vision tower, `lm_head` |
| FP8 (`E4M3`) | 8 | 1 / 4 / 3 | 1.00 GB | Paged KV cache during serving; per-block scales for NVFP4 |
| NVFP4 (`E2M1`) | 4 + block scale | 1 / 2 / 1 (group-16 FP8 scale) | ~0.56 GB | 128 routed MoE expert weight matrices during vLLM serving |

When you train in BF16 rather than FP16, you preserve the full 8-bit exponent range of FP32 at half the memory footprint, eliminating the loss-scaling instability common in FP16 training. When you export routed experts to NVFP4, you store each weight in 4 bits alongside one FP8 scale factor per 16 consecutive weights and one FP32 scale factor per tensor, reducing expert storage by roughly 3.5x compared to BF16 while preserving far wider dynamic range than uniform INT4 quantization.

### 2.2 Tokenization, Logits, and Autoregressive Probability

Let \\(\mathcal{V}\\) be a finite discrete set of subword symbols with cardinality \\(|\mathcal{V}|\\); for Gemma 4, \\(|\mathcal{V}| = 262{,}144\\). When you run a tokenizer on a UTF-8 byte string, you obtain an ordered integer sequence \\(x = (x\_1, x\_2, \dots, x\_T)\\) where every element satisfies \\(x\_t \in \\{0, \dots, |\mathcal{V}| - 1\\}\\).

Given a parameter vector \\(\theta\\), you factor the joint probability of the sequence from left to right using the chain rule of probability:

\\[
P\_\theta(x\_1, \dots, x\_T) = \prod\_{t=1}^{T} P\_\theta(x\_t \mid x\_{\lt t})
\\]

At sequence position \\(t\\), you evaluate the decoder stack to obtain a hidden vector \\(h\_t \in \mathbb{R}^{d}\\) (with hidden width \\(d = 2816\\) in Gemma 4 26B-A4B). You multiply \\(h\_t\\) by the unembedding matrix \\(W\_{\text{head}} \in \mathbb{R}^{|\mathcal{V}| \times d}\\) to obtain unnormalized real-valued scores (logits) \\(z\_t = W\_{\text{head}} h\_t \in \mathbb{R}^{|\mathcal{V}|}\\), and you convert those logits into a valid probability distribution over \\(\mathcal{V}\\) through the softmax function:

\\[
P\_\theta(x\_t = v \mid x\_{\lt t}) = \frac{\exp(z\_{t,v})}{\sum\_{u \in \mathcal{V}} \exp(z\_{t,u})}
\\]

A reasoning model uses this exact autoregressive formulation, except that your training trajectories place an explicit scratchpad delimiter (`<|channel>thought ... <channel|>` in Gemma 4 wire format) ahead of every tool invocation or final reply. At inference time, you allocate decode tokens inside that scratchpad so intermediate planning and verification steps are written into the context before final answer tokens are sampled.

### 2.3 Cross-Entropy Loss, Gradients, and 8-Bit AdamW

For a ground-truth target token \\(x\_t\\) whose predicted probability is \\(p\_t = P\_\theta(x\_t \mid x\_{\lt t}) \in (0, 1]\\), the per-token cross-entropy loss (negative log-likelihood) is:

\\[
\ell\_t(\theta) = -\log p\_t
\\]

The numeric behavior of \\(-\log p\_t\\) is straightforward. If \\(p\_t = 1.0\\), the loss equals \\(0\\). If \\(p\_t = 0.5\\), the loss equals \\(\ln 2 \approx 0.693\\) nats. As \\(p\_t\\) approaches \\(0\\), the penalty grows without bound toward \\(+\infty\\). When you minimize the mean of \\(\ell\_t(\theta)\\) across a training corpus, you push \\(\theta\\) to assign higher probability to the target tokens.

At optimizer step \\(s\\), you compute the gradient vector \\(g\_s = \nabla\_\theta \mathcal{L} \in \mathbb{R}^{|\theta|}\\), whose entries are the partial derivatives of the scalar loss with respect to each trainable parameter. Because a single 122 GiB unified-memory board holds only micro-batch size \\(B\_\mu = 1\\) sequence of length 4,096 during BF16 training, you sum gradients across \\(K = 16\\) consecutive micro-batches before stepping the optimizer, yielding an effective batch size of \\(B\_{\text{eff}} = B\_\mu \cdot K = 16\\). Before applying the update, you compute the global \\(L\_2\\) gradient norm \\(\\|g\_s\\|\_2\\) and rescale \\(g\_s \leftarrow g\_s \cdot \min(1, \tau / \\|g\_s\\|\_2)\\) with threshold \\(\tau = 1.0\\) (`max_grad_norm = 1.0`) so outlier sequences cannot destabilize the weights.

With AdamW at learning rate \\(\eta\_s\\), weight decay \\(\lambda = 0.01\\), and decay constants \\(\beta\_1 = 0.9\\) and \\(\beta\_2 = 0.999\\), you maintain running first-moment (mean) and second-moment (uncentered variance) estimates \\(m\_s\\) and \\(v\_s\\), apply bias correction \\(\hat{m}\_s = m\_s / (1 - \beta\_1^s)\\) and \\(\hat{v}\_s = v\_s / (1 - \beta\_2^s)\\), and update \\(\theta\\):

\\[
m\_s = \beta\_1 m\_{s-1} + (1 - \beta\_1) g\_s, \qquad v\_s = \beta\_2 v\_{s-1} + (1 - \beta\_2) g\_s^2
\\]

\\[
\theta\_s = (1 - \eta\_s \lambda)\theta\_{s-1} - \eta\_s \frac{\hat{m}\_s}{\sqrt{\hat{v}\_s} + \epsilon}
\\]

In standard FP32 AdamW, storing \\(m\_s\\) and \\(v\_s\\) requires 8 bytes per trainable parameter. When you select `paged_adamw_8bit`, you quantize both moment buffers to 8 bits per element, cutting optimizer RAM by roughly 75%.

### 2.4 Sparse Mixture-of-Experts (MoE) and Unified Memory

In a dense transformer layer, you evaluate one feed-forward network on every token. In a sparse MoE layer with \\(E\\) parallel expert networks \\(\\{f\_1, \dots, f\_E\\}\\) and a linear routing matrix \\(W\_r \in \mathbb{R}^{E \times d}\\), you compute routing logits \\(g(h\_t) = W\_r h\_t \in \mathbb{R}^E\\), select the index set \\(\mathcal{T}\_k(h\_t) \subset \\{1, \dots, E\\}\\) of the \\(k\\) largest logits, and evaluate only those \\(k\\) experts:

\\[
y\_{\text{MoE}}(h\_t) = \sum\_{e \in \mathcal{T}\_k(h\_t)} p\_e(h\_t) f\_e(h\_t), \qquad p\_e(h\_t) = \frac{\exp(g\_e(h\_t))}{\sum\_{j \in \mathcal{T}\_k(h\_t)} \exp(g\_j(h\_t))}
\\]

Gemma 4 26B-A4B has \\(E = 128\\) routed experts plus one always-active dense shared MLP in every decoder layer. You track two separate parameter counts because they bound two different hardware resources: total parameters (`26B` base, `33.2B` upscaled) determine RAM residency on disk and in memory, whereas active parameters (`4B` base at \\(k=8\\), `5.0B` peak upscaled at \\(k=10\\), `3.21B` fast-path at \\(k=4\\)) determine arithmetic work and memory bandwidth transferred per generated token.

On Jetson AGX Thor, Linux, page cache, CPU tensors, and CUDA kernels share one 122 GiB pool of LPDDR5X RAM with 0 B swap. Before launching any training job, stop `thor-vllm` and `thor-vllm-cascade` (~90 GiB) so the full 119 GiB free pool is available.

| System Quantity | Base 26B-A4B | Upscaled 33B-A5B (v4) | Operational Requirement |
| :--- | ---: | ---: | :--- |
| Decoder layers | 30 | 39 (+9 cloned) | Allocate +14 GiB for BF16 weights |
| Hidden width \\(d\\) | 2,816 | 2,816 | Identical KV cache width per layer |
| Routed experts \\(E\\) / active \\(k\\) | 128 / 8 | 128 / \\(k \in [4, 10]\\) | 5.0B peak active; 3.21B at \\(k=4\\) |
| BF16 checkpoint on disk | ~52 GiB | 66.3 GiB | Stream shards to avoid mmap double-buffering |
| Peak training RAM (BF16 + 8-bit AdamW) | ~88 GiB | ~114 GiB | Enable `gradient_checkpointing = true` |
| Exported NVFP4 size | ~17.6 GiB | ~22 GiB | Leaves >95 GiB for FP8 KV cache at inference |

---

## 3. Dataset Replay, Loss Masking, and Leak-Free Validation

In earlier exports (`train_balanced.jsonl` with 659 rows and `train_balanced_v3.jsonl` with 2,703 rows), every row used one identical system prompt (`"You are a Staff Engineer. Think concisely, then emit one <calls> block per turn..."`) and ended in `<calls>...</calls>` tool blocks, with zero casual chat, humor, or banter examples. When you update all decoder projections exclusively on rigid tool-calling trajectories without conversational replay, you induce catastrophic forgetting of general chat style: playful insults trigger sterile refusals, and ironic memes are read literally instead of humorously.

To retain both tool-calling discipline and natural human conversation, we created `train_balanced_v4.jsonl` using `train/agentic/build_chat_humor_replay.py`. We combined all 2,703 cleaned v3 agentic and systems rows with 106 hand-written conversations covering tech humor, meme literacy, sarcasm, playful roasts, and everyday chat, upsampled 6x to 636 rows (19.0% of the 3,339-row training mix). Replay rows omit `<calls>` wrappers completely and vary the system prompt (50% empty, 25% plain chat UI prompt, 25% short conversational prompt).

| Corpus Slice | Unique Rows | Upsample | Total Rows | Share | System Prompt | `<calls>` Block |
| :--- | ---: | ---: | ---: | ---: | :--- | :--- |
| Hand-crafted agentic trajectories | ~160 | 8x | 1,280+ | ~38.3% | Staff Engineer tool spec | Required |
| Systems books and primary docs | ~1,420 | 1x | 1,423 | ~42.6% | Staff Engineer tool spec | Required (`finish`) |
| Chat, tech humor, memes, banter | 106 | 6x | 636 | 19.0% | 50% empty, 25% UI, 25% short | None |
| Total (`train_balanced_v4.jsonl`) | ~1,686 | N/A | 3,339 | 100.0% | Mixed | Mixed |

During tokenization in `train/lora/src/thor_lora/data.py` (`trained_characters()`), you compute supervised fine-tuning loss strictly over assistant-authored tokens by introducing a binary mask \\(m\_t \in \\{0, 1\\}\\):

\\[
\mathcal{L}\_{\text{SFT}}(\theta) = -\frac{1}{\sum\_{t=1}^{T} m\_t} \sum\_{t=1}^{T} m\_t \log P\_\theta(x\_t \mid x\_{\lt t})
\\]

You set \\(m\_t = 1\\) strictly inside `<|turn>model\n...<turn|>` spans and set \\(m\_t = 0\\) (`label[t] = -100`, PyTorch `ignore_index`) on `<|turn>system`, `<|turn>user`, and `<|tool_response>` spans. By masking non-model spans, you ensure that gradient updates never waste capacity memorizing user questions or shell output.

Because high-value trajectories are upsampled 6x to 8x, splitting rows randomly at training time leaks duplicate conversations into validation and turns validation loss into a memorization score. In `split_train_val_by_id()` (`train/lora/src/thor_lora/data.py`), you group all rows by their canonical `id`, hold out 5% of unique IDs, and retain exactly one copy of each held-out ID in validation. On `train_balanced_v4.jsonl`, you obtain 3,181 training rows and 74 unique validation rows (67 engineering/agentic and 7 chat/humor replay) with zero ID overlap.

![LoRA weight factorization and assistant-only token loss masking](figures/reasoning-lora-and-masking.svg)

---

## 4. Function-Preserving Depth Up-Scaling (30L to 39L)

Inserting randomly initialized layers into a pretrained decoder corrupts intermediate hidden states on step 0 and destabilizes fine-tuning. Using `upscale_checkpoint()` in `train/lora/src/thor_lora/upscale.py`, you expand the 30-layer base checkpoint to 39 layers while preserving bit-identical logits at step 0.

For a hidden vector \\(u \in \mathbb{R}^d\\) and scale vector \\(w \in \mathbb{R}^d\\), `Gemma4RMSNorm` (verified directly in `transformers.models.gemma4.modeling_gemma4`) is defined as:

\\[
\mathrm{RMSNorm}(u; w) = \frac{u}{\sqrt{\frac{1}{d}\sum\_{i=1}^{d} u\_i^2 + \epsilon}} \odot w
\\]

Unlike Gemma 1, 2, and 3 (where the scale term was \\(1 + w\\)), Gemma 4 multiplies directly by \\(w\\), so initializing \\(w = \mathbf{0}\\) produces an exact zero output. You keep Block 0 (layers `0..5`) untouched and insert 9 cloned layers across Blocks 1 through 4 (8 sliding-attention layers and 1 full-attention layer at index `25`): indices `9, 12, 17, 20, 25, 27, 29, 34, 37`, while raising `top_k_experts` to `10` in `config.json`. For every new layer, you copy attention, shared MLP, router, and expert weights from the preceding same-type layer, set `layer_scalar = 1.0`, and zero-initialize only `post_attention_layernorm.weight` and `post_feedforward_layernorm.weight`.

For residual input \\(h\_{\text{in}}\\) and cloned sublayer output \\(u = F(h\_{\text{in}})\\), the residual update is \\(h\_{\text{out}} = h\_{\text{in}} + \mathrm{RMS}(u) \odot w\\). At step \\(t = 0\\), \\(w = \mathbf{0}\\) gives \\(h\_{\text{out}} = h\_{\text{in}}\\), so the 39-layer network matches the 30-layer network bit for bit. During the very first backward pass:

\\[
\frac{\partial \mathcal{L}}{\partial w} = \frac{\partial \mathcal{L}}{\partial h\_{\text{out}}} \odot \mathrm{RMS}(u) \neq \mathbf{0}
\\]

Because \\(u\\) comes from a cloned trained sublayer rather than a zeroed linear matrix, \\(\mathrm{RMS}(u)\\) is non-zero and you get a clean non-zero gradient on \\(w\\) at step 1 with no zero-gradient saddle point.

![Function-preserving depth up-scaling from 30L to 39L](figures/reasoning-depth-upscaling.svg)

Because the 33.2B BF16 checkpoint occupies 66.3 GiB on disk, calling standard `from_pretrained()` on a 122 GiB unified-memory board can hold 66 GiB of Linux mmap page cache alongside 66 GiB of CUDA tensor allocations and trigger the kernel OOM killer. In `_load_sharded_bf16_low_mem()` (`train/lora/src/thor_lora/model.py`), you instantiate the model on PyTorch's `meta` device, stream one `.safetensors` shard at a time directly to `cuda:0`, and invoke `os.posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED)` every 64 tensors to evict file pages from cache, bounding peak load memory at weights plus one shard.

---

## 5. Stage-1 SFT: LoRA, Differential Learning Rates, and Adaptive-k MoE

For a frozen pretrained matrix \\(W\_0 \in \mathbb{R}^{d\_{\text{out}} \times d\_{\text{in}}}\\), Low-Rank Adaptation (LoRA) restricts the learned weight delta \\(\Delta W\\) to rank \\(r \ll \min(d\_{\text{out}}, d\_{\text{in}})\\) by factoring \\(\Delta W = B A\\) with \\(A \in \mathbb{R}^{r \times d\_{\text{in}}}\\) (Kaiming uniform initialization) and \\(B \in \mathbb{R}^{d\_{\text{out}} \times r}\\) (zero initialization):

\\[
h = W\_0 x + \frac{\alpha}{r} B A x
\\]

In `train/lora/configs/tigress-v3-33b-a5b-v4-sft-thor.toml`, you attach \\(r = 32\\), \\(\alpha = 32\\) (\\(\alpha / r = 1.0\\)), and dropout `0.05` to all decoder linear projections (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`) while leaving `vision_tower` frozen. Alongside the LoRA adapters, you unfreeze full-rank weights on the 9 newly expanded layers (`self_attn`, shared `mlp`, `router`, norms) and all MoE routers (~601M full-rank parameters), while leaving all 128 routed expert matrices frozen so optimizer states fit inside 122 GiB. Training both low-rank adapters and 601M full-rank weights at a single high learning rate (`5e-5` or `1e-4`) caused severe router gradient spikes (`grad_norm = 384.8` in an earlier single-LR run). In `build_param_groups()` (`train/lora/src/thor_lora/train.py`), you therefore split trainable parameters into two learning-rate groups:

| Parameter Group | Included Modules | Learning Rate | Weight Decay |
| :--- | :--- | ---: | ---: |
| Adapters and MoE gates | `lora_A`, `lora_B`, `phase_scale`, `router_a/b`, `compute_gate` | `3e-5` | `0.01` (`0.0` on biases and norms) |
| Full-rank architectural | Expanded layers (`self_attn`, `mlp`, `router`, norms) and all routers | `5e-6` | `0.01` (`0.0` on biases and norms) |

You train with `paged_adamw_8bit`, micro-batch size `1`, gradient accumulation `16` (effective batch size `16`, 398 optimizer steps over 2.0 epochs), 5% linear warmup, cosine decay to `0`, and `max_grad_norm = 1.0`. In `train/lora/src/thor_lora/tigress_moe.py`, you attach two additional training mechanisms: O(1) grammar-phase shared LoRA (tagging every token deterministically as `THOUGHT`, `CALLS`, or `FINISH` from wire delimiters, with plain chat replay taking `FINISH`) and an adaptive-\\(k\\) compute gate selecting \\(k\_t \in [4, 10]\\) active experts per token under the regularized objective:

\\[
\mathcal{L}\_{\text{total}} = \mathcal{L}\_{\text{SFT}} + \lambda\_{\text{bal}} \mathcal{L}\_{\text{balance}} + \lambda\_{\text{sp}} \mathcal{L}\_{\text{sparsity}}
\\]

with \\(\lambda\_{\text{bal}} = 0.01\\) to keep expert load uniform and \\(\lambda\_{\text{sp}} = 0.005\\) to reward lower active \\(k\_t\\) on straightforward tokens.

Measured telemetry from the 11 h 58 m Stage-1 SFT run (`runs/tigress-v3-33b-a5b-v4-sft/sft_v4.log`) is plotted below.

![Measured Stage-1 SFT learning curves on Tigress-33B-A5B v4](figures/reasoning-sft-loss-and-moe-curves.svg)

| Evaluation | Step | Epoch | Held-Out `eval_loss` | Checkpoint Action |
| :--- | ---: | ---: | ---: | :--- |
| Eval 1 | 25 | 0.13 | 1.4693 | Saved to `best-adapter/` |
| Eval 3 | 75 | 0.38 | 1.3675 | Saved to `best-adapter/` |
| Eval 5 | 125 | 0.63 | 1.3388 | Saved to `best-adapter/` |
| **Eval 7 (Selected)** | **175** | **0.88** | **1.3264** | **Retained in `best-adapter/`** |
| Eval 8 | 200 | 1.01 | 1.3280 | Mild Epoch-2 overfitting begins |
| Eval 16 (Final) | 398 | 2.00 | 1.3433 | Discarded in favor of step 175 |

Across Epoch 2, training loss continued falling (`0.91` down to `0.75`), whereas held-out validation loss reached its global minimum at **step 175 (`1.3264`)** and drifted upward to `1.3433`. Because you evaluate on the deduplicated 74-row validation set every 25 steps and persist only the lowest-validation checkpoint to `best-adapter/`, you merge step 175 into `merged-bf16` instead of the overfitted final epoch. Across all 398 steps, `mean_k` converged smoothly from `8.00` to `7.59` with final router entropy `4.51` nats.

---

## 6. Stage-2 Verifiable GRPO

Supervised fine-tuning maximizes next-token likelihood on reference text without verifying whether generated code compiles or passes tests. In Stage 2 (`train/lora/src/thor_lora/grpo.py`), you run Group Relative Policy Optimization (GRPO) against deterministic execution verifiers.

For each task prompt \\(q\\), you sample a group of \\(G = 4\\) candidate completions \\(\\{o\_1, \dots, o\_G\\}\\) from \\(\pi\_{\theta\_{\text{old}}}(\cdot \mid q)\\) at temperature \\(T = 0.7\\) (up to 640 new tokens). You verify each completion with `rustc`, `cargo test`, `clippy`, and the LL(1) grammar parser to obtain an exact scalar reward \\(r\_i \in [0, 1]\\), and you compute group-relative advantages without training a separate critic network:

\\[
\hat{A}\_i = \frac{r\_i - \mu\_r}{\sigma\_r + \epsilon}, \qquad \mu\_r = \frac{1}{G}\sum\_{j=1}^{G} r\_j, \qquad \sigma\_r = \sqrt{\frac{1}{G}\sum\_{j=1}^{G}(r\_j - \mu\_r)^2}
\\]

When all \\(G\\) completions earn the same reward (\\(\sigma\_r = 0\\)), \\(\hat{A}\_i = 0\\) for all \\(i\\) and you skip the gradient step (`[skip:zero-var]`). Otherwise, with token importance ratio \\(\rho\_{i,t}(\theta) = \frac{\pi\_\theta(o\_{i,t} \mid q, o\_{i,\lt t})}{\pi\_{\theta\_{\text{old}}}(o\_{i,t} \mid q, o\_{i,\lt t})}\\), clip threshold \\(\varepsilon = 0.2\\), and KL coefficient \\(\beta = 0.04\\), you maximize:

\\[
\mathcal{J}\_{\text{GRPO}}(\theta) = \frac{1}{G} \sum\_{i=1}^{G} \frac{1}{|o\_i|} \sum\_{t=1}^{|o\_i|} \left[ \min\big(\rho\_{i,t}(\theta)\hat{A}\_i, \mathrm{clip}(\rho\_{i,t}(\theta), 1-\varepsilon, 1+\varepsilon)\hat{A}\_i\big) - \beta D\_{\text{KL}}\big(\pi\_\theta \Vert \pi\_{\text{ref}}\big) \right]
\\]

Loading a second frozen 66.3 GiB reference model would exceed 122 GiB unified memory. Instead, you attach a fresh rank-16 LoRA adapter (`lora_rank = 16`, `lora_alpha = 32`, `lr = 1e-5`) to Stage-1 `merged-bf16` and compute \\(\log \pi\_{\text{ref}}\\) in place by calling `model.disable_adapter()` under `torch.no_grad()`, using zero duplicate base weights. You split the 24 compiler-verified tasks into 18 training tasks (`tigress-v3-grpo-train.jsonl`) and 6 strictly held-out test tasks (`tigress-v3-grpo-test.jsonl`), and you measure greedy `pass@1` on the 6 held-out tasks at epochs 0, 1, and 2, keeping only the highest-scoring held-out adapter. With \\(\beta = 0.04\\), measured KL remains near `0.001` to `0.002` nats so the Stage-1 chat and humor distribution stays intact.

![Stage-2 verifiable GRPO loop, algebraic BF16 merge, selective NVFP4 quantization, and HF Hub publishing](figures/reasoning-grpo-and-merge-flow.svg)

---

## 7. Merging Adapters and Selective NVFP4 Quantization

For every LoRA-adapted projection, you fold the adapter matrices directly into the base weight matrix with zero approximation error:

\\[
W\_{\text{merged}} = W\_0 + \frac{\alpha}{r} B A
\\]

In `merged_model()` (`train/lora/src/thor_lora/export.py`), you stream the base BF16 shards onto `cuda:0`, load `best-adapter/` and `tigress_moe.pt`, collapse phase-conditioned shared adapters via `merge_static_track()`, call `adapter.merge_and_unload()`, and write the merged BF16 safetensors shards alongside `config.json`, `processor_config.json`, `chat_template.jinja`, and `tokenizer.json`:

```bash
python -u -m thor_lora.cli export configs/tigress-v3-33b-a5b-v4-sft-thor.toml
```

After merging into BF16, you quantize the 128 routed MoE experts per layer to NVFP4 with NVIDIA Model Optimizer (`modelopt`) in `train/lora/src/thor_lora/export.py` while excluding precision-sensitive layers from 4-bit quantization:

| Module Pattern | Export Precision | Engineering Rationale |
| :--- | :--- | :--- |
| `*vision_tower*`, `*embed_vision*` | BF16 | Image feature and OCR precision |
| `*.self_attn*` | BF16 | Attention score accuracy across 262k context |
| `*.mlp*` (shared dense MLP) | BF16 | Always-active per token; small memory share |
| `*.router*` | BF16 | Small matrix; quantization noise flips top-\\(k\\) routing |
| `*lm_head*` | BF16 | Output vocabulary logits are sensitive to 4-bit rounding |
| `*.experts.*` (128 routed experts) | NVFP4 | >85% of parameters; compresses 66.3 GiB to ~22 GiB |

During calibration (`calibration_batches()`), you run 128 forward passes through `train_balanced_v4.jsonl` so the NVFP4 block scales cover both `<calls>` tool trajectories and general chat prose.

---

## 8. Verification and Publishing to Hugging Face Hub

Before uploading `runs/tigress-v3-33b-a5b-v4-grpo/merged-nvfp4/`, verify every required file on disk:

| File | Required Contents | Failure if Omitted |
| :--- | :--- | :--- |
| `config.json` | 39-layer dimensions, `layer_types`, `quantization_config` | vLLM fails to detect NVFP4 or layer count |
| `model-*.safetensors` + `model.safetensors.index.json` | Quantized tensors and shard map | Incomplete weight load |
| `tokenizer.json`, `tokenizer_config.json`, `chat_template.jinja` | Gemma 4 `<|turn>` and `<|channel>thought` tokens | Broken chat formatting or missing thinking channel |
| `processor_config.json` | Multimodal vision processor metadata | vLLM multimodal warmup failure on image input |
| `README.md` | Model Card with YAML frontmatter, recipe, evals, and license | Missing Hub indexing and `pipeline_tag` |

Start `vllm serve` locally on Thor and verify casual chat, humor/meme input, image attachments, and coding tool calls:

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

Once local serving passes, authenticate with a write-scoped Hugging Face token (never commit tokens to git) and add `merged-nvfp4/README.md` with YAML frontmatter so Hugging Face indexes the repository under `image-text-to-text`:

```bash
hf auth login
```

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

Create the Hub repository, upload the verified checkpoint directory, and tag an immutable release revision:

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
