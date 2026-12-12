"""Base model loading, processor fallback, and decoder-only LoRA attachment.

Gemma 4 vision-language checkpoints store the text decoder under
``model.language_model`` and the vision encoder under ``model.vision_tower``.
Adapters target only decoder projections so vision weights stay frozen.
"""

from __future__ import annotations

from typing import Any, Protocol

import torch
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForImageTextToText,
    AutoProcessor,
    AutoTokenizer,
    BitsAndBytesConfig,
    PreTrainedModel,
)

from thor_lora.config import Precision, TrainConfig

DECODER_PROJECTIONS = r".*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)$"


class ProcessorLike(Protocol):
    """Minimal saveable processor/tokenizer contract."""

    def save_pretrained(self, save_directory: Any) -> Any: ...


def _nf4_config() -> BitsAndBytesConfig:
    """Build double-quantized NF4 QLoRA configuration with BF16 compute."""
    return BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )


def quantization_config(precision: Precision) -> BitsAndBytesConfig | None:
    """Build the bitsandbytes quantization config for ``precision``.

    Args:
        precision: Requested base-weight storage precision.

    Returns:
        ``BitsAndBytesConfig`` for quantized modes or ``None`` for BF16.
    """
    builders: dict[Precision, Any] = {
        Precision.BF16: lambda: None,
        Precision.INT8: lambda: BitsAndBytesConfig(load_in_8bit=True),
        Precision.NF4: _nf4_config,
    }
    return builders[precision]()


def load_base_model(model_id: str, precision: Precision) -> PreTrainedModel:
    """Load ``model_id`` directly onto GPU 0 at ``precision``.

    Pinning ``device_map={"": 0}`` prevents CPU offload thrashing on Jetson
    unified-memory systems.

    Args:
        model_id: Local checkpoint directory or Hugging Face repo ID.
        precision: Storage precision for frozen base weights.

    Returns:
        Loaded ``PreTrainedModel`` on CUDA device 0.
    """
    return AutoModelForImageTextToText.from_pretrained(
        model_id,
        dtype=torch.bfloat16,
        quantization_config=quantization_config(precision),
        device_map={"": 0},
        attn_implementation="sdpa",
    )


def load_processor(model_id: str) -> Any:
    """Load the multimodal processor, falling back to ``AutoTokenizer`` without torchvision.

    Args:
        model_id: Local checkpoint directory or Hugging Face repo ID.

    Returns:
        Loaded processor or tokenizer instance.
    """
    try:
        return AutoProcessor.from_pretrained(model_id)
    except ImportError:
        return AutoTokenizer.from_pretrained(model_id)


def resolve_tokenizer(processor: Any) -> Any:
    """Extract the underlying tokenizer from a multimodal processor or tokenizer."""
    return getattr(processor, "tokenizer", processor)


def with_adapter(model: PreTrainedModel, config: TrainConfig) -> PeftModel:
    """Attach a trainable decoder-only LoRA adapter to ``model``.

    Args:
        model: Base ``PreTrainedModel``.
        config: Training configuration specifying LoRA rank, alpha, and dropout.

    Returns:
        ``PeftModel`` ready for ``Trainer``.
    """
    prepared = (
        prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
        if config.precision is not Precision.BF16
        else model
    )
    adapter = LoraConfig(
        r=config.lora_rank,
        lora_alpha=config.lora_alpha,
        lora_dropout=config.lora_dropout,
        target_modules=DECODER_PROJECTIONS,
        task_type="CAUSAL_LM",
    )
    return get_peft_model(prepared, adapter)
