"""Command-line interface for ``thor-lora``."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from pathlib import Path

from thor_lora.config import TrainConfig, load_config


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for ``thor-lora``.

    Args:
        argv: Optional argument list; defaults to ``sys.argv[1:]``.

    Returns:
        Parsed ``argparse.Namespace`` with ``step`` and ``config`` attributes.
    """
    parser = argparse.ArgumentParser(prog="thor-lora", description="Train and export Gemma 4 LoRA adapters.")
    parser.add_argument("step", choices=("train", "export", "all"), help="Pipeline stage to execute.")
    parser.add_argument("config", type=Path, help="Path to TOML configuration file.")
    return parser.parse_args(argv)


def _step_actions(step: str) -> tuple[Callable[[TrainConfig], None], ...]:
    """Resolve ``step`` into the ordered callable pipeline stages."""
    from thor_lora.export import export
    from thor_lora.train import train

    dispatch: dict[str, tuple[Callable[[TrainConfig], None], ...]] = {
        "train": (train,),
        "export": (export,),
        "all": (train, export),
    }
    return dispatch[step]


def main(argv: Sequence[str] | None = None) -> None:
    """Execute the requested training or export stage.

    Args:
        argv: Optional CLI argument sequence for programmatic testing.
    """
    args = parse_args(argv)
    config = load_config(args.config)
    for action in _step_actions(args.step):
        action(config)
