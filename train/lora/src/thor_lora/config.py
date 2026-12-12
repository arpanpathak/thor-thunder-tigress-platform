"""TOML-backed configuration for a single LoRA training and export run.

``precision`` controls how frozen base weights reside in GPU memory during
training; ``export`` declares the post-training merged checkpoint formats.
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import dataclass, fields
from enum import Enum
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


class Precision(str, Enum):
    """Storage precision for frozen base weights during LoRA training."""

    BF16 = "bf16"
    INT8 = "int8"
    NF4 = "nf4"


class ExportFormat(str, Enum):
    """Merged checkpoint format written after training completes."""

    BF16 = "bf16"
    FP8 = "fp8"
    NVFP4 = "nvfp4"


@dataclass(frozen=True, slots=True)
class TrainConfig:
    """Immutable settings describing one fine-tuning and export run."""

    data_path: Path
    output_dir: Path
    model_id: str = "google/gemma-4-26B-A4B-it"
    precision: Precision = Precision.BF16
    max_length: int = 4096
    lora_rank: int = 32
    lora_alpha: int = 32
    lora_dropout: float = 0.0
    learning_rate: float = 1e-4
    epochs: float = 2.0
    batch_size: int = 1
    gradient_accumulation: int = 8
    export: tuple[ExportFormat, ...] = (ExportFormat.BF16,)
    calibration_samples: int = 128


def reject_unknown_settings(values: Mapping[str, Any], path: Path) -> None:
    """Raise ``ValueError`` if ``values`` contains keys unknown to ``TrainConfig``.

    Args:
        values: Raw TOML key-value mapping.
        path: Source configuration path for error reporting.

    Raises:
        ValueError: If any key does not match a ``TrainConfig`` field.
    """
    allowed = {field.name for field in fields(TrainConfig)}
    unknown = sorted(set(values) - allowed)
    if unknown:
        raise ValueError(f"unknown settings in {path}: {unknown}")


def _resolve_exports(raw: Any) -> tuple[ExportFormat, ...]:
    """Convert a TOML list of export format names into ``ExportFormat`` values."""
    names: list[str] = list(raw) if raw is not None else ["bf16"]
    return tuple(ExportFormat(name) for name in names)


def load_config(path: Path) -> TrainConfig:
    """Load and validate a ``TrainConfig`` from ``path``.

    Relative ``data_path`` and ``output_dir`` entries are resolved against
    ``path.parent``.

    Args:
        path: Path to a TOML configuration file.

    Returns:
        Validated immutable ``TrainConfig``.

    Raises:
        ValueError: On unknown settings or invalid enum values.
    """
    raw: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))
    reject_unknown_settings(raw, path)

    base = path.parent
    raw["data_path"] = base / str(raw["data_path"])
    raw["output_dir"] = base / str(raw["output_dir"])
    raw["precision"] = Precision(raw.get("precision", Precision.BF16.value))
    raw["export"] = _resolve_exports(raw.get("export"))
    return TrainConfig(**raw)
