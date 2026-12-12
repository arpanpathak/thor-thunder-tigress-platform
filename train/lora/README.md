# `thor-lora`: Typed Gemma 4 BF16 LoRA & NVFP4 Export Pipeline

Strictly typed Python training and export package used to fine-tune **Tigress Cub** (`google/gemma-4-26B-A4B-it`) on NVIDIA Jetson AGX Thor (128 GiB unified memory) and export vLLM-compatible NVFP4 checkpoints.

## Design Properties

- **Assistant-only loss masking:** Computes loss strictly over `<|turn>model` spans while masking system prompts, user turns, and `<|tool_response>` spans with `-100`.
- **Single-device unified-memory loading:** Loads BF16 base weights directly onto `device_map={"": 0}` to avoid CPU offload thrashing on Jetson unified memory.
- **ModelOpt NVFP4 export:** Applies the same selective-quantization exclusion list as `nvidia/Gemma-4-26B-A4B-NVFP4` (quantizing the 128 routed MoE experts while keeping `self_attn`, dense `mlp`, `router`, vision tower, and `lm_head` in BF16) and preserves `processor_config.json` for vLLM.
- **Low complexity:** Every function maintains strict static typing and McCabe cyclomatic complexity `<= 3`.

## Usage

```bash
cd train/lora
pip install -e ".[quant,dev]"

# Train BF16 LoRA adapter on Jetson AGX Thor
thor-lora train configs/26b-a4b-thor.toml

# Merge into BF16 and export vLLM-ready NVFP4
thor-lora export configs/26b-a4b-thor.toml

# Run unit tests
pytest
```
