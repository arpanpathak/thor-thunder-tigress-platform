"""Conversation loading, Gemma 4 rendering, and assistant-only loss masking.

Supports both pre-rendered ``{"text": "..."}`` rows and OpenAI-style
``{"messages": [...], "tools": [...]}`` rows. Loss is applied exclusively to
model-authored spans inside ``<|turn>model`` while masking ``<|tool_response>``
blocks, system prompts, and user prompts with ``IGNORED``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol, TypedDict

MODEL_TURN = re.compile(r"<\|turn>model\n.*?(?:<turn\|>|$)", re.DOTALL)
TOOL_RESPONSE = re.compile(r"<\|tool_response>.*?<tool_response\|>", re.DOTALL)
IGNORED = -100


class TokenizedExample(TypedDict):
    """Tokenized training example compatible with ``DataCollatorForSeq2Seq``."""

    input_ids: list[int]
    attention_mask: list[int]
    labels: list[int]


class TokenizerLike(Protocol):
    """Minimal tokenizer contract required by dataset rendering and tokenization."""

    def apply_chat_template(
        self,
        conversation: Sequence[Mapping[str, Any]],
        *,
        tools: Any = None,
        tokenize: bool = False,
    ) -> str: ...

    def __call__(
        self,
        text: str,
        *,
        add_special_tokens: bool = False,
        truncation: bool = True,
        max_length: int = 4096,
        return_offsets_mapping: bool = True,
    ) -> Mapping[str, Any]: ...


def read_conversations(path: Path) -> Iterator[dict[str, Any]]:
    """Yield parsed JSON objects from ``path``, skipping blank lines.

    Args:
        path: Path to a JSONL dataset file.

    Yields:
        Decoded conversation dictionaries.
    """
    with path.open(encoding="utf-8") as handle:
        for line in filter(str.strip, handle):
            yield json.loads(line)


def with_decoded_call(call: Mapping[str, Any]) -> dict[str, Any]:
    """Decode string-encoded JSON tool arguments inside a single tool call.

    Args:
        call: OpenAI-style tool call mapping.

    Returns:
        Copy of ``call`` with ``function.arguments`` parsed into an object.
    """
    function = call["function"]
    raw_args = function["arguments"]
    decoded = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
    return {**call, "function": {**function, "arguments": decoded}}


def with_decoded_arguments(message: Mapping[str, Any]) -> dict[str, Any]:
    """Return ``message`` with all tool-call arguments decoded to objects.

    Args:
        message: Chat message mapping.

    Returns:
        Updated message mapping.
    """
    raw_calls: Sequence[Mapping[str, Any]] = message.get("tool_calls", ())
    if not raw_calls:
        return dict(message)
    return {**message, "tool_calls": [with_decoded_call(call) for call in raw_calls]}


def render(conversation: Mapping[str, Any], tokenizer: TokenizerLike) -> str:
    """Render ``conversation`` into Gemma 4 wire text.

    Args:
        conversation: Pre-rendered ``text`` dict or OpenAI ``messages`` dict.
        tokenizer: Tokenizer implementing ``apply_chat_template``.

    Returns:
        Rendered prompt string.
    """
    if "text" in conversation:
        return str(conversation["text"])
    messages = [with_decoded_arguments(msg) for msg in conversation["messages"]]
    return tokenizer.apply_chat_template(messages, tools=conversation.get("tools"), tokenize=False)


def _fill_spans(mask: bytearray, pattern: re.Pattern[str], text: str, value: int) -> None:
    """Fill every regex match span in ``mask`` with byte ``value``."""
    fill = bytes([value])
    for match in pattern.finditer(text):
        mask[match.start() : match.end()] = fill * (match.end() - match.start())


def trained_characters(text: str) -> bytearray:
    """Build a per-character byte mask: ``1`` for model-authored bytes, ``0`` otherwise.

    Args:
        text: Full Gemma 4 wire-format conversation text.

    Returns:
        Bytearray aligned to character offsets of ``text``.
    """
    mask = bytearray(len(text))
    _fill_spans(mask, MODEL_TURN, text, 1)
    _fill_spans(mask, TOOL_RESPONSE, text, 0)
    return mask


def tokenize(text: str, tokenizer: TokenizerLike, max_length: int) -> TokenizedExample:
    """Tokenize ``text`` and mask non-model tokens with ``IGNORED``.

    Args:
        text: Rendered Gemma 4 conversation text.
        tokenizer: Fast tokenizer supporting ``return_offsets_mapping=True``.
        max_length: Maximum sequence length in tokens.

    Returns:
        ``TokenizedExample`` with aligned ``input_ids``, ``attention_mask``, and ``labels``.
    """
    encoded = tokenizer(
        text,
        add_special_tokens=False,
        truncation=True,
        max_length=max_length,
        return_offsets_mapping=True,
    )
    mask = trained_characters(text)
    input_ids: list[int] = list(encoded["input_ids"])
    offsets: Sequence[tuple[int, int]] = encoded["offset_mapping"]
    labels = [tok if mask[start] else IGNORED for tok, (start, _end) in zip(input_ids, offsets)]
    return {
        "input_ids": input_ids,
        "attention_mask": list(encoded["attention_mask"]),
        "labels": labels,
    }


def load_examples(path: Path, tokenizer: TokenizerLike, max_length: int) -> list[TokenizedExample]:
    """Load, render, and tokenize every conversation in ``path``.

    Args:
        path: JSONL dataset path.
        tokenizer: Fast tokenizer for rendering and encoding.
        max_length: Maximum token length per example.

    Returns:
        List of tokenized training examples.
    """
    return [
        tokenize(render(conversation, tokenizer), tokenizer, max_length)
        for conversation in read_conversations(path)
    ]
