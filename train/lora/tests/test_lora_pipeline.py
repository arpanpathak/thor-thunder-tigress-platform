"""Unit tests for ``thor_lora`` configuration, loss masking, and export helpers."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from thor_lora.config import ExportFormat, Precision, load_config
from thor_lora.data import IGNORED, render, tokenize, trained_characters, with_decoded_arguments
from thor_lora.export import UNQUANTIZED_PATTERNS, apply_exclusions, copy_processor_config


class _CharTokenizer:
    """Deterministic character-level tokenizer for testing offset-based loss masking."""

    def apply_chat_template(
        self,
        conversation: Sequence[Mapping[str, Any]],
        *,
        tools: Any = None,
        tokenize: bool = False,
    ) -> str:
        return "".join(f"<|turn>{m['role']}\n{m['content']}<turn|>" for m in conversation)

    def __call__(
        self,
        text: str,
        *,
        add_special_tokens: bool = False,
        truncation: bool = True,
        max_length: int = 4096,
        return_offsets_mapping: bool = True,
    ) -> dict[str, Any]:
        clipped = text[:max_length]
        return {
            "input_ids": [ord(ch) for ch in clipped],
            "attention_mask": [1] * len(clipped),
            "offset_mapping": [(idx, idx + 1) for idx in range(len(clipped))],
        }


def test_load_config_resolves_relative_paths(tmp_path: Path) -> None:
    """Relative ``data_path`` and ``output_dir`` resolve from the TOML directory."""
    cfg_file = tmp_path / "run.toml"
    cfg_file.write_text(
        'data_path = "data/train.jsonl"\n'
        'output_dir = "runs/out"\n'
        'precision = "bf16"\n'
        'export = ["bf16", "nvfp4"]\n',
        encoding="utf-8",
    )
    cfg = load_config(cfg_file)
    assert cfg.data_path == tmp_path / "data/train.jsonl"
    assert cfg.output_dir == tmp_path / "runs/out"
    assert cfg.precision is Precision.BF16
    assert cfg.export == (ExportFormat.BF16, ExportFormat.NVFP4)


def test_load_config_rejects_unknown_keys(tmp_path: Path) -> None:
    """Misspelled settings raise ``ValueError`` immediately."""
    cfg_file = tmp_path / "bad.toml"
    cfg_file.write_text('data_path = "a"\noutput_dir = "b"\ntypo_key = 1\n', encoding="utf-8")
    with pytest.raises(ValueError, match="typo_key"):
        load_config(cfg_file)


def test_loss_mask_covers_model_turns_and_ignores_tool_responses() -> None:
    """Only model-authored spans outside ``<|tool_response>`` receive non-ignored labels."""
    wire = (
        "<|turn>user\nhi<turn|>"
        "<|turn>model\nhello"
        "<|tool_response>raw tool output<tool_response|>"
        "done<turn|>"
    )
    mask = trained_characters(wire)
    assert mask[wire.index("hi")] == 0
    assert mask[wire.index("hello")] == 1
    assert mask[wire.index("raw tool output")] == 0
    assert mask[wire.index("done")] == 1

    tok = tokenize(wire, _CharTokenizer(), max_length=512)
    assert tok["labels"][wire.index("hi")] == IGNORED
    assert tok["labels"][wire.index("hello")] == ord("h")
    assert tok["labels"][wire.index("raw tool output")] == IGNORED


def test_with_decoded_arguments_parses_json_strings() -> None:
    """Stringified JSON tool arguments are decoded into dictionaries."""
    msg = {
        "role": "assistant",
        "tool_calls": [{"function": {"name": "read_file", "arguments": json.dumps({"path": "a.rs"})}}],
    }
    decoded = with_decoded_arguments(msg)
    assert decoded["tool_calls"][0]["function"]["arguments"] == {"path": "a.rs"}
    assert render({"text": "pre-rendered"}, _CharTokenizer()) == "pre-rendered"


def test_apply_exclusions_supports_list_and_dict_schemas() -> None:
    """``apply_exclusions`` handles both ModelOpt >= 0.49 list and legacy dict configs."""
    list_recipe = apply_exclusions({"quant_cfg": [{"quantizer_name": "*", "enable": True}]})
    disabled_names = {entry["quantizer_name"] for entry in list_recipe["quant_cfg"] if not entry["enable"]}
    assert disabled_names == set(UNQUANTIZED_PATTERNS)

    dict_recipe = apply_exclusions({"quant_cfg": {"*": {"enable": True}}})
    assert all(dict_recipe["quant_cfg"][pat] == {"enable": False} for pat in UNQUANTIZED_PATTERNS)


def test_copy_processor_config_copies_missing_file(tmp_path: Path) -> None:
    """``copy_processor_config`` copies ``processor_config.json`` without overwriting."""
    base = tmp_path / "base"
    target = tmp_path / "out"
    base.mkdir()
    target.mkdir()
    (base / "processor_config.json").write_text('{"ok": true}\n', encoding="utf-8")

    copy_processor_config(str(base), target)
    assert (target / "processor_config.json").read_text(encoding="utf-8") == '{"ok": true}\n'
