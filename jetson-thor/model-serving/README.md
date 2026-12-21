# Model serving documentation

This document demonstrates the steps to serve multiple open-source models
on an edge GPU platform.

## Purpose and audience

This document is for anyone who deploys these models on a Thor or on similar
hardware. Read it before you change a serving flag. Each task gives the
prerequisites, the procedure, and the expected result.

The other files in this folder give the model history:

- `nemotron-3.5.md`: the Nemotron 3.5 family on llama.cpp and Edge-LLM.
- `qwen3.8.md`: Qwen3.8 on Edge-LLM.
- `thor-tigress-serve`: the command that lists, downloads, loads and unloads
  the llama.cpp and Edge-LLM models.

## How to use this document

| If you want to | Read |
| --- | --- |
| See the system layout | Section 1 |
| Learn the terms | Section 2 |
| Serve the Gemma model | Section 3 |
| Serve the Nemotron-H model | Section 4 |
| Serve GGUF models | Section 5 |
| Fix a serving problem | Section 6 |
| Check that a server works | Section 7 |

## 1. System layout

`thor-tigress-agent` serves the chat page and the API on `127.0.0.1:8080`.
The agent is in front of the model servers. All servers bind to localhost.

| Port | Engine | Container | Model | Notes |
| --- | --- | --- | --- | --- |
| 8000 | vLLM | `thor-vllm` | `tigress_cub` | Gemma 4 26B A4B, NVFP4, MTP draft model |
| 8083 | vLLM | `thor-vllm-cascade` | `nemotron-cascade-3` | Nemotron-H hybrid, NVFP4 |
| 8079 | llama.cpp | Not applicable | GGUF models | Managed by `thor-tigress-serve` |
| 8081, 8082 | Edge-LLM | Not applicable | TensorRT engines | Managed by `thor-tigress-serve` |
| 8888 | SearXNG | Not applicable | Not a model | Web search for the chat page |

The vLLM containers use the host network namespace. They bind
`127.0.0.1:PORT` on the host. They do not use port mapping.

## 2. Terms

| Term | Definition |
| --- | --- |
| Checkpoint | The model weights and configuration files. |
| Container | A Docker container that runs one model server. |
| KV cache | The memory that stores the keys and values of the attention layers. |
| Prefix caching | A feature that reuses the computed state of a prompt prefix. |
| Chunked prefill | A feature that splits a long prompt into chunks before decoding. |
| Speculative decoding | A feature that uses a small draft model to predict tokens, then verifies them with the main model. |
| NVFP4 | A 4-bit quantization format from NVIDIA. |
| Mamba hybrid | A model that mixes Mamba-2 layers with attention layers. |

## 3. Task: serve tigress_cub with vLLM

`tigress_cub` is the fine-tuned Gemma 4 26B A4B model. It is served from a
local NVFP4 export with a Gemma 4 MTP draft model.

### 3.1 Before you begin

Make sure that these conditions are true:

- The NVFP4 export is at
  `/home/arpanpathak/gemma-finetune/runs/gemma4-26b-a4b-sci-sys-v2/merged-nvfp4`.
- The draft model `google/gemma-4-26B-A4B-it-assistant` is in the Hugging
  Face cache.
- Port 8000 is free.
- Docker is installed and the `nvidia` runtime is available.

### 3.2 Procedure

Run the container:

```bash
docker run -d --name thor-vllm \
  --restart unless-stopped \
  --network host \
  --runtime nvidia --gpus all --ipc host --shm-size 64m \
  -v /home/arpanpathak/gemma-finetune/runs/gemma4-26b-a4b-sci-sys-v2/merged-nvfp4:/models/tigress-cub-nvfp4 \
  -v /home/arpanpathak/.cache/huggingface:/root/.cache/huggingface \
  -v /home/arpanpathak/.cache/vllm:/root/.cache/vllm \
  ghcr.io/nvidia-ai-iot/vllm \
  /models/tigress-cub-nvfp4 \
  --host 127.0.0.1 --port 8000 \
  --served-model-name tigress_cub \
  --max-model-len 262144 \
  --gpu-memory-utilization 0.25 \
  --max-num-seqs 2 \
  --enable-prefix-caching \
  --enable-chunked-prefill \
  --reasoning-parser gemma4 \
  --enable-auto-tool-choice \
  --tool-call-parser gemma4 \
  --attention-backend TRITON_ATTN \
  --kv-cache-dtype fp8 \
  --speculative-config '{"method":"mtp","model":"google/gemma-4-26B-A4B-it-assistant","num_speculative_tokens":5}'
```

### 3.3 Expected result

This command returns a container ID. The model appears at
`http://127.0.0.1:8000/v1/models`. The chat page can use the model.

### 3.4 Flag decisions

- The model folder is bind mounted into the container. Keep the folder in
  one place.
- Gemma 4 is an attention-only model. The fp8 KV cache is stable here. If
  the log shows uncalibrated fp8 scales, set `--kv-cache-dtype auto`.
- The MTP draft model must be in the Hugging Face cache. If it is missing,
  vLLM stops at startup.

## 4. Task: serve nemotron-cascade-3 with vLLM

`nemotron-cascade-3` is the Xylolabs NVFP4 export of
NVIDIA Nemotron-Labs Cascade-3 30B A3B. The architecture is a Nemotron-H
hybrid: Mamba-2 layers, attention layers and MoE layers.

### 4.1 Before you begin

Make sure that these conditions are true:

- The parser plugin is at
  `/home/arpanpathak/models/hf/cascade3-parser/nano_v3_reasoning_parser.py`.
- The checkpoint is in the Hugging Face cache.
- Port 8083 is free.
- Docker is installed and the `nvidia` runtime is available.

### 4.2 Procedure

Run the container:

```bash
docker run -d --name thor-vllm-cascade \
  --restart unless-stopped \
  --network host \
  --runtime nvidia --gpus all --ipc host --shm-size 64m \
  -v /home/arpanpathak/.cache/huggingface:/root/.cache/huggingface \
  -v /home/arpanpathak/.cache/vllm:/root/.cache/vllm \
  -v /home/arpanpathak/models/hf/cascade3-parser:/parsers \
  vllm/vllm-openai:nightly \
  Xylolabs/Nemotron-Labs-Cascade-3-30B-A3B-NVFP4 \
  --host 127.0.0.1 --port 8083 \
  --served-model-name nemotron-cascade-3 \
  --trust-remote-code \
  --quantization modelopt_fp4 \
  --dtype bfloat16 \
  --max-model-len 1048576 \
  --gpu-memory-utilization 0.5 \
  --max-num-seqs 4 \
  --enable-prefix-caching \
  --enable-chunked-prefill \
  --max-num-batched-tokens 32768 \
  --kv-cache-dtype auto \
  --reasoning-parser nano_v3 \
  --reasoning-parser-plugin /parsers/nano_v3_reasoning_parser.py \
  --enable-auto-tool-choice \
  --tool-call-parser qwen3_coder
```

### 4.3 Expected result

This command returns a container ID. The model appears at
`http://127.0.0.1:8083/v1/models`. The startup log contains this line:

```
Chunked prefill is enabled with max_num_batched_tokens=32768.
```

The startup log does not contain an uncalibrated fp8 scale warning.

### 4.4 Flag decisions

- `--kv-cache-dtype auto` is the correct setting. The checkpoint has no
  calibrated fp8 KV scales. With `fp8`, the engine logs an uncalibrated
  scale warning and long context output degrades. See section 6.
- `--max-num-batched-tokens 32768` follows the Nemotron-H recipe. The
  default of 8192 makes long prompts cross many chunk boundaries.
- `--quantization modelopt_fp4` is necessary. The model card states that
  only the routed MoE expert matrices are FP4. The Mamba-2, attention,
  embedding and output layers stay BF16.
- `--dtype bfloat16` makes the activation dtype explicit.
- Prefix caching remains enabled, as in the NVIDIA recipe. If upstream vLLM
  corrupts long contexts with prefix caching on, use NVIDIA's image with
  `--mamba-cache-mode align`.
- The parser plugin is bind mounted to `/parsers` in the container.

## 5. Task: serve GGUF models with llama.cpp

`thor-tigress-serve` manages GGUF models with the file
`~/.config/thor-chat/models.ini`. The file gives each model a GGUF path,
a context size, sampling parameters and an optional draft model.

### 5.1 Before you begin

Make sure that `thor-tigress-serve` is on the PATH and the GGUF files are on
disk.

### 5.2 Procedure

```bash
thor-tigress-serve list            # models on disk, with memory cost
thor-tigress-serve load NAME       # load one model
thor-tigress-serve context 32768 4 # set context and users, then reload
thor-tigress-serve logs            # follow the serving logs
```

### 5.3 Expected result

`llama-server` listens on `127.0.0.1:8079`. The loaded model appears in the
chat page.

### 5.4 Memory note

The KV cache reservation is the important llama.cpp setting on the Thor.
`thor-tigress-serve context` shows the cost. A 30B model at four users and
one million tokens of context reserves about 24 GB of KV cache. The
reservation is made even when no user chats.

## 6. Troubleshooting

### 6.1 Problem: long-context output becomes garbage

Symptom: the chat model answers short prompts correctly. It collapses into
multilingual text and literal `<SPECIAL_nnn>` tokens when a web search
injects a long context. The model generates hundreds of kilobytes of
incorrect text for minutes.

Cause: the Nemotron-H checkpoint ran with `--kv-cache-dtype fp8`. The
startup log contained:

```
Using uncalibrated q_scale 1.0 and/or prob_scale 1.0 with fp8 attention.
This may cause accuracy issues.
```

The checkpoint has no calibrated fp8 KV scales. The fp8 KV cache degrades
the long context path. On a Mamba hybrid, a degraded state can corrupt the
output. The second cause was the 8192 token prefill chunk size. Long search
prompts crossed many chunk boundaries.

Solution:

1. Set `--kv-cache-dtype auto`.
2. Set `--max-num-batched-tokens 32768`.
3. Set `--dtype bfloat16`.
4. Restart the container.
5. Run the smoke test in section 7.2.

Prefix caching remains enabled, as in the NVIDIA recipe.

Open item: the NVIDIA recipe also passes `--mamba-cache-mode align`. This
flag replays Mamba state correctly under prefix caching. The flag is only in
NVIDIA's vLLM image. The Thor could not reach `nvcr.io` when this document
was written. If the problem returns, use NVIDIA's image with this flag, or
cap the size of injected search results.

## 7. Health checks

### 7.1 Server checks

```bash
# Containers
docker ps --format 'table {{.Names}}\t{{.Status}}'

# Ports
ss -tln | grep -E ':8000|:8083|:8079|:8080'

# Served models
curl -s http://127.0.0.1:8000/v1/models
curl -s http://127.0.0.1:8083/v1/models

# Engine warnings
docker logs thor-vllm-cascade 2>&1 | grep -iE 'uncalibrated|q_scale|accuracy|mamba'
```

### 7.2 Smoke test with a long context

```bash
python3 - <<'EOF'
import json, urllib.request
filler = 'The quick brown fox jumps over the lazy dog. ' * 1600
payload = {
  'model': 'nemotron-cascade-3',
  'messages': [{'role': 'user', 'content': filler + '\n\nWhat is 7 times 8? Answer in one sentence.'}],
  'max_tokens': 256,
  'temperature': 0.7,
}
req = urllib.request.Request('http://127.0.0.1:8083/v1/chat/completions',
  data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
out = json.loads(urllib.request.urlopen(req, timeout=300).read().decode())
print(out['usage'])
print(out['choices'][0]['message'])
EOF
```

A healthy response has `finish_reason: stop` and no `<SPECIAL` tokens.

## 8. Retired configuration: Nemotron 3.5 Bolt 74B on vLLM

Port 8083 first ran `cloudnathan5/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-NVFP4`
with a dflash draft model. This configuration was retired after the failure
in section 6.1.

```bash
# Retired configuration. See section 6.1.
vllm serve cloudnathan5/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-NVFP4 \
  --served-model-name nemotron-3.5-bolt-74b-a9b-nvfp4 \
  --trust-remote-code --language-model-only --tensor-parallel-size 1 \
  --max-model-len 262144 --gpu-memory-utilization 0.55 --max-num-seqs 2 \
  --enable-chunked-prefill --kv-cache-dtype fp8 \
  --enable-auto-tool-choice --tool-call-parser qwen3_coder \
  --reasoning-parser-plugin /parsers/ultra_v3_reasoning_parser.py \
  --reasoning-parser ultra_v3 \
  --speculative-config '{"method":"dflash","model":"nvidia/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-24GB-LiLiCorr","num_speculative_tokens":7,"rejection_sample_method":"standard","draft_load_config":{"load_format":"auto"}}'
```

This configuration had three problems:

- `--kv-cache-dtype fp8` on a checkpoint without calibrated fp8 KV scales.
- The default prefill chunk size of 8192 tokens on a Mamba hybrid.
- No `--dtype bfloat16` and no `--max-num-batched-tokens` override.

The same model runs correctly with the rules from section 4.

## 9. Hardware notes

### 9.1 Jetson AGX Thor, 128 GB unified memory

- The CPU and the GPU share one 128 GB pool. Several servers run at the same
  time. Each vLLM server must leave memory for the other servers. This
  deployment uses 0.25 for the 26B model and 0.5 for the 30B model.
- `nvidia-smi` does not show memory usage on the Thor. Use `free -h` and the
  vLLM startup log to monitor memory.
- The Blackwell GPU on the Thor has no native FP4 compute. NVFP4 models run
  through the Marlin kernel as weight-only FP4. This configuration is
  correct. It is slower than FP4 on a datacenter Blackwell GPU.
- FlashInfer fused SSD scan for Mamba-2 prefill requires SM100 or SM103.
  The Thor uses the Triton Mamba backend.

### 9.2 Datacenter GPUs, H100 or newer

The Nemotron-H model cards give a recipe for datacenter GPUs. The recipe
uses these flags: `--gpu-memory-utilization 0.85`, `--max-num-seqs 512`,
`--attention-backend FLASH_ATTN`, `--moe-backend flashinfer_cutlass`, and
`--mamba-cache-mode align`. The last flag is only in NVIDIA's vLLM image.
Use NVIDIA's image on datacenter GPUs when it is available.

### 9.3 Other Jetsons, 16 GB or less

NVFP4 vLLM serving does not fit in 16 GB. Use llama.cpp with GGUF files.
`thor-tigress-serve` shows the memory cost of a model before it loads.

## 10. References

- Xylolabs Nemotron-Labs Cascade-3 NVFP4 model card:
  https://huggingface.co/Xylolabs/Nemotron-Labs-Cascade-3-30B-A3B-NVFP4
- tigress_cub model card:
  https://huggingface.co/arpanpathak/tigress_cub
- vLLM Mamba configuration:
  `vllm serve --help=MambaConfig`
