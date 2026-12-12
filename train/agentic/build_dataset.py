#!/usr/bin/env python3
"""Validate hand-crafted agentic CoT markdown trajectories and export HF + Gemma 4 JSONL.

KISS single-file compiler:
- Parses `train/agentic/*.md` (excluding `README.md`).
- Validates every `<calls>` block with an LL(1) recursive-descent parser against
  the closed 11-tool `openbatrangs` set (`enum Tool`).
- Exports `train/agentic/dist/train.jsonl` containing both portable `messages`
  (for Hugging Face) and exact Gemma 4 `<|channel>thought` + `<calls>` `text`
  (directly compatible with `gemma-finetune`).
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DIST_PATH = HERE / "dist" / "train.jsonl"

SYSTEM_PROMPT = """You are a Staff Engineer. Think concisely, then emit one `<calls>` block per turn.

Format: `<calls> name(param="value"); </calls>` (use `\"\"\"...\"\"\"` for multi-line verbatim strings). Write nothing after `</calls>`.

Tools:
list_files(path?) - List files under path.
read_file(path, offset?, limit?) - Read lines of a file.
grep_files(pattern, path?, max_results?) - Regex-search files.
web_search(query) - Search the web.
web_read(url) - Read a web page.
write_file(path, content) - Create a new file.
append_file(path, content) - Append to a file.
edit_file(path, old_string, new_string, replace_all?) - Deterministic exact-match edit.
run_command(command) - Run a shell command.
ask_user(question, options?, multiple?) - Ask the user a concise question.
finish(summary) - End the task with the final summary."""

TOOL_SCHEMAS: dict[str, tuple[set[str], set[str]]] = {
    "list_files": (set(), {"path"}),
    "read_file": ({"path"}, {"offset", "limit", "max_chars"}),
    "grep_files": ({"pattern"}, {"path", "max_results"}),
    "web_search": ({"query"}, set()),
    "web_read": ({"url"}, set()),
    "write_file": ({"path", "content"}, set()),
    "append_file": ({"path", "content"}, set()),
    "edit_file": ({"path", "old_string", "new_string"}, {"replace_all"}),
    "run_command": ({"command"}, set()),
    "ask_user": ({"question"}, {"options", "multiple"}),
    "finish": ({"summary"}, set()),
}


class ParseError(ValueError):
    """Raised when a trajectory or `<calls>` block fails validation."""


@dataclass
class Call:
    name: str
    args: dict[str, Any]


class CallBlockParser:
    """LL(1) recursive-descent parser for `<calls>...</calls>` blocks."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0
        self.n = len(text)

    def skip_ws(self) -> None:
        while self.pos < self.n and self.text[self.pos].isspace():
            self.pos += 1

    def parse_block(self) -> list[Call]:
        self.skip_ws()
        if not self.text.startswith("<calls>", self.pos):
            raise ParseError("block must start with <calls>")
        self.pos += len("<calls>")
        calls: list[Call] = []
        while True:
            self.skip_ws()
            if self.pos >= self.n:
                raise ParseError("unclosed <calls> block (missing </calls>)")
            if self.text.startswith("</calls>", self.pos):
                self.pos += len("</calls>")
                self.skip_ws()
                if self.pos != self.n:
                    raise ParseError("trailing text after </calls>")
                break
            calls.append(self.parse_call())
            self.skip_ws()
            if self.pos < self.n and self.text[self.pos] == ";":
                self.pos += 1
        if not calls:
            raise ParseError("<calls> block holds no call")
        return calls

    def parse_ident(self) -> str:
        self.skip_ws()
        start = self.pos
        while self.pos < self.n and (self.text[self.pos].isalnum() or self.text[self.pos] == "_"):
            self.pos += 1
        if self.pos == start or not (self.text[start].isalpha() or self.text[start] == "_"):
            raise ParseError(f"expected identifier at offset {self.pos}")
        return self.text[start : self.pos]

    def parse_call(self) -> Call:
        name = self.parse_ident()
        self.skip_ws()
        if self.pos >= self.n or self.text[self.pos] != "(":
            raise ParseError(f"expected '(' after {name}")
        self.pos += 1
        args: dict[str, Any] = {}
        while True:
            self.skip_ws()
            if self.pos >= self.n:
                raise ParseError(f"unclosed '(' in {name}")
            if self.text[self.pos] == ")":
                self.pos += 1
                break
            key = self.parse_ident()
            self.skip_ws()
            if self.pos >= self.n or self.text[self.pos] != "=":
                raise ParseError(f"expected '=' after argument {key} in {name}")
            self.pos += 1
            args[key] = self.parse_value()
            self.skip_ws()
            if self.pos < self.n and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < self.n and self.text[self.pos] == ")":
                self.pos += 1
                break
            raise ParseError(f"expected ',' or ')' in {name} at offset {self.pos}")
        return Call(name=name, args=args)

    def parse_value(self) -> Any:
        self.skip_ws()
        if self.pos >= self.n:
            raise ParseError("unexpected end of block while parsing value")
        if self.text.startswith('"""', self.pos):
            return self.parse_verbatim()
        ch = self.text[self.pos]
        if ch == '"':
            return self.parse_string()
        if ch == "[":
            return self.parse_list()
        if self.text.startswith("true", self.pos):
            self.pos += 4
            return True
        if self.text.startswith("false", self.pos):
            self.pos += 5
            return False
        if ch == "-" or ch.isdigit():
            return self.parse_int()
        raise ParseError(f"unexpected value token at offset {self.pos}: {self.text[self.pos : self.pos + 16]!r}")

    def parse_verbatim(self) -> str:
        self.pos += 3
        end = self.text.find('"""', self.pos)
        if end == -1:
            raise ParseError("unterminated triple-quoted verbatim string")
        value = self.text[self.pos : end]
        self.pos = end + 3
        return value

    def parse_string(self) -> str:
        self.pos += 1
        out: list[str] = []
        escapes = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
        while self.pos < self.n:
            ch = self.text[self.pos]
            self.pos += 1
            if ch == '"':
                return "".join(out)
            if ch == "\\":
                if self.pos >= self.n:
                    raise ParseError("unterminated escape in string")
                esc = self.text[self.pos]
                self.pos += 1
                if esc not in escapes:
                    raise ParseError(f"unknown escape \\{esc} in string")
                out.append(escapes[esc])
            else:
                out.append(ch)
        raise ParseError("unterminated string literal")

    def parse_list(self) -> list[Any]:
        self.pos += 1
        items: list[Any] = []
        while True:
            self.skip_ws()
            if self.pos >= self.n:
                raise ParseError("unterminated list")
            if self.text[self.pos] == "]":
                self.pos += 1
                return items
            items.append(self.parse_value())
            self.skip_ws()
            if self.pos < self.n and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < self.n and self.text[self.pos] == "]":
                self.pos += 1
                return items
            raise ParseError(f"expected ',' or ']' in list at offset {self.pos}")

    def parse_int(self) -> int:
        start = self.pos
        if self.text[self.pos] == "-":
            self.pos += 1
        while self.pos < self.n and self.text[self.pos].isdigit():
            self.pos += 1
        return int(self.text[start : self.pos])


def validate_calls(block: str) -> list[Call]:
    calls = CallBlockParser(block).parse_block()
    for call in calls:
        if call.name not in TOOL_SCHEMAS:
            raise ParseError(f"unknown tool: {call.name}")
        required, optional = TOOL_SCHEMAS[call.name]
        allowed = required | optional
        keys = set(call.args)
        missing = required - keys
        extra = keys - allowed
        if missing:
            raise ParseError(f"{call.name} missing required args: {sorted(missing)}")
        if extra:
            raise ParseError(f"{call.name} has unknown args: {sorted(extra)}")
    return calls


def parse_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.DOTALL)
    if not match:
        raise ParseError("missing YAML frontmatter")
    meta: dict[str, Any] = {}
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value.startswith("[") and value.endswith("]"):
            meta[key] = [item.strip() for item in value[1:-1].split(",") if item.strip()]
        else:
            meta[key] = value
    return meta, match.group(2)


def parse_sections(body: str) -> list[tuple[str, str]]:
    pattern = re.compile(r"^### (User|Thought|Calls|Results)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(body))
    if not matches:
        raise ParseError("no ### User / Thought / Calls / Results sections found")
    sections: list[tuple[str, str]] = []
    for idx, match in enumerate(matches):
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        sections.append((match.group(1), body[start:end].strip()))
    return sections


def build_example(path: Path) -> tuple[dict[str, Any], int]:
    meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    sections = parse_sections(body)

    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    gemma_parts: list[str] = [f"<bos><|turn>system\n{SYSTEM_PROMPT}<turn|>\n"]

    total_calls = 0
    i = 0
    while i < len(sections):
        kind, content = sections[i]
        if kind == "User":
            messages.append({"role": "user", "content": content})
            gemma_parts.append(f"<|turn>user\n{content}<turn|>\n")
            i += 1
        elif kind == "Results":
            if not (content.startswith("<results>") and content.endswith("</results>")):
                raise ParseError(f"{path.name}: Results block must be wrapped in <results>...</results>")
            messages.append({"role": "user", "content": content})
            gemma_parts.append(f"<|turn>user\n{content}<turn|>\n")
            i += 1
        elif kind == "Thought":
            if i + 1 >= len(sections) or sections[i + 1][0] != "Calls":
                raise ParseError(f"{path.name}: Thought must be immediately followed by Calls")
            calls_text = sections[i + 1][1]
            calls = validate_calls(calls_text)
            total_calls += len(calls)
            messages.append({"role": "assistant", "thought": content, "content": calls_text})
            gemma_parts.append(f"<|turn>model\n<|channel>thought\n{content}\n<channel|>{calls_text}<turn|>\n")
            i += 2
        else:
            raise ParseError(f"{path.name}: unexpected {kind} without preceding Thought")

    example = {
        "id": meta.get("id", path.stem),
        "category": meta.get("category", "uncategorized"),
        "tags": meta.get("tags", []),
        "messages": messages,
        "text": "".join(gemma_parts),
    }
    return example, total_calls


def main() -> int:
    md_files = sorted(p for p in HERE.glob("*.md") if p.name != "README.md")
    if not md_files:
        print("No trajectory markdown files found.", file=sys.stderr)
        return 1

    examples: list[dict[str, Any]] = []
    total_calls = 0
    for path in md_files:
        try:
            example, call_count = build_example(path)
        except ParseError as err:
            print(f"ERROR in {path.name}: {err}", file=sys.stderr)
            return 1
        examples.append(example)
        total_calls += call_count
        print(f"OK  {path.name}: {len(example['messages'])} messages, {call_count} validated calls")

    DIST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with DIST_PATH.open("w", encoding="utf-8") as out:
        for example in examples:
            out.write(json.dumps(example, ensure_ascii=False) + "\n")

    print(f"\nWrote {len(examples)} trajectories ({total_calls} typed tool calls) -> {DIST_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
