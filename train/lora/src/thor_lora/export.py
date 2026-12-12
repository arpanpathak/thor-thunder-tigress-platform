"""Merge trained LoRA adapters into BF16 and export vLLM-ready FP8/NVFP4 checkpoints.

Follows the selective-quantization policy of ``nvidia/Gemma-4-26B-A4B-NVFP4``:
the 128 routed MoE experts are quantized to NVFP4 while ``self_attn``, dense
``mlp``, ``router``, vision tower, and ``lm_head`` remain in BF16.
"""

from __future__ import annotations

import copy
import shutil
from collections.abc import Sequence
from itertools import islice
from pathlib import Path
from typing import TYPE_CHECKING, Any

from thor_lora.config import ExportFormat, Precision, TrainConfig
from thor_lora.data import read_conversations, render

if TYPE_CHECKING:
    import torch
    from transformers import PreTrainedModel

UNQUANTIZED_PATTERNS: tuple[str, ...] = (
    "*vision_tower*",
    "*embed_vision*",
    "*.mlp*",
    "*.self_attn*",
    "*.router*",
    "*lm_head*",
)
CALIBRATION_TOKENS = 4096


def _list_exclusions(patterns: Sequence[str]) -> list[dict[str, Any]]:
    """Build ModelOpt >= 0.49 list-schema exclusion entries."""
    return [{"quantizer_name": pat, "enable": False} for pat in patterns]


def _dict_exclusions(patterns: Sequence[str]) -> dict[str, dict[str, bool]]:
    """Build legacy ModelOpt dict-schema exclusion entries."""
    return {pat: {"enable": False} for pat in patterns}


def apply_exclusions(
    recipe: dict[str, Any],
    patterns: Sequence[str] = UNQUANTIZED_PATTERNS,
) -> dict[str, Any]:
    """Return a deep copy of ``recipe`` with ``patterns`` disabled in ``quant_cfg``.

    Handles both list-based (ModelOpt >= 0.49) and dict-based ``quant_cfg`` schemas.

    Args:
        recipe: Base ModelOpt quantization recipe dictionary.
        patterns: Wildcard module patterns excluded from quantization.

    Returns:
        Updated recipe copy ready for ``mtq.quantize``.
    """
    updated: dict[str, Any] = copy.deepcopy(recipe)
    quant_cfg = updated["quant_cfg"]
    if isinstance(quant_cfg, list):
        quant_cfg.extend(_list_exclusions(patterns))
        return updated
    quant_cfg.update(_dict_exclusions(patterns))
    return updated


def copy_processor_config(model_id: str, target: Path) -> None:
    """Copy ``processor_config.json`` from a local base checkpoint when missing.

    Ensures vLLM multimodal warmup succeeds even when ``export`` ran with the
    ``AutoTokenizer`` fallback (no ``torchvision`` installed).

    Args:
        model_id: Local base checkpoint path or Hugging Face repo ID.
        target: Destination exported checkpoint directory.
    """
    source = Path(model_id) / "processor_config.json"
    destination = target / "processor_config.json"
    if source.is_file() and not destination.exists():
        shutil.copy2(source, destination)


def merged_model(config: TrainConfig) -> PreTrainedModel:
    """Load an existing ``merged-bf16`` checkpoint or merge ``adapter`` into BF16 base.

    Args:
        config: Validated ``TrainConfig``.

    Returns:
        Merged BF16 ``PreTrainedModel``.
    """
    from peft import PeftModel

    from thor_lora.model import load_base_model

    bf16_dir = config.output_dir / "merged-bf16"
    if bf16_dir.is_dir():
        return load_base_model(str(bf16_dir), Precision.BF16)
    base = load_base_model(config.model_id, Precision.BF16)
    adapter = PeftModel.from_pretrained(base, config.output_dir / "adapter")
    return adapter.merge_and_unload()


def calibration_batches(
    processor: Any,
    config: TrainConfig,
    device: torch.device,
) -> list[dict[str, torch.Tensor]]:
    """Tokenize the first ``config.calibration_samples`` conversations on ``device``."""
    from thor_lora.model import resolve_tokenizer

    tokenizer = resolve_tokenizer(processor)
    subset = islice(read_conversations(config.data_path), config.calibration_samples)
    texts = [render(conversation, tokenizer) for conversation in subset]
    return [
        tokenizer(
            text,
            add_special_tokens=False,
            truncation=True,
            max_length=CALIBRATION_TOKENS,
            return_tensors="pt",
        ).to(device)
        for text in texts
    ]


def _run_calibration(calibrated: torch.nn.Module, batches: Sequence[dict[str, torch.Tensor]]) -> None:
    """Forward every calibration batch under ``torch.no_grad``."""
    import torch

    with torch.no_grad():
        for batch in batches:
            calibrated(**batch)


def quantize(
    model: PreTrainedModel,
    processor: Any,
    config: TrainConfig,
    format_name: ExportFormat,
) -> PreTrainedModel:
    """Quantize ``model`` to FP8 or NVFP4 with NVIDIA Model Optimizer."""
    import modelopt.torch.quantization as mtq

    base_cfg = mtq.NVFP4_DEFAULT_CFG if format_name is ExportFormat.NVFP4 else mtq.FP8_DEFAULT_CFG
    recipe = apply_exclusions(base_cfg)
    batches = calibration_batches(processor, config, model.device)
    quantized: PreTrainedModel = mtq.quantize(
        model,
        recipe,
        lambda mod: _run_calibration(mod, batches),
    )
    return quantized


def save_quantized(model: PreTrainedModel, processor: Any, config: TrainConfig, target: Path) -> None:
    """Export a quantized model in Hugging Face format alongside its processor files."""
    import torch
    from modelopt.torch.export import export_hf_checkpoint

    with torch.inference_mode():
        export_hf_checkpoint(model, export_dir=str(target))
    processor.save_pretrained(str(target))
    copy_processor_config(config.model_id, target)


def _write_bf16(model: PreTrainedModel, processor: Any, config: TrainConfig, target: Path) -> None:
    """Write ``merged-bf16`` unless it already exists on disk."""
    if target.is_dir():
        return
    model.save_pretrained(str(target))
    processor.save_pretrained(str(target))
    copy_processor_config(config.model_id, target)


def write_checkpoint(
    model: PreTrainedModel,
    processor: Any,
    config: TrainConfig,
    format_name: ExportFormat,
    target: Path,
    *,
    in_place: bool = False,
) -> None:
    """Write ``model`` to ``target`` in ``format_name``.

    Args:
        model: Merged BF16 model.
        processor: Model processor or tokenizer.
        config: Validated ``TrainConfig``.
        format_name: Target export format (BF16, FP8, or NVFP4).
        target: Destination directory.
        in_place: When ``True``, quantize ``model`` without cloning 49 GB in RAM.
    """
    if format_name is ExportFormat.BF16:
        _write_bf16(model, processor, config, target)
        return
    source = model if in_place else copy.deepcopy(model)
    quantized = quantize(source, processor, config, format_name)
    save_quantized(quantized, processor, config, target)


def export(config: TrainConfig) -> None:
    """Export every checkpoint listed in ``config.export`` under ``config.output_dir``.

    Args:
        config: Validated ``TrainConfig``.
    """
    from thor_lora.model import load_processor

    processor = load_processor(config.model_id)
    model = merged_model(config)
    last_idx = len(config.export) - 1

    for idx, format_name in enumerate(config.export):
        target = config.output_dir / f"merged-{format_name.value}"
        write_checkpoint(model, processor, config, format_name, target, in_place=idx == last_idx)
        print(f"wrote {target}")
