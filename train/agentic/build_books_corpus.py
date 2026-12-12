#!/usr/bin/env python3
"""Extract rich, generous systems explanations (with inline SVG diagrams + resolved code)
from the user's three books (strictly excluding gpu-accelerated-kubernetes):

1. Cracking the Systems Programming Interview
2. Operating Systems: A Hands-On Approach
3. Distributed Systems from the Ground Up

Quality gates:
- Resolves mdBook `{{#include ...}}` directives (full files, anchors, line ranges).
- Inlines clean `<svg>...</svg>` diagrams from `<figure><img src="...svg">` as ```svg blocks.
- Rejects mechanical/junk headings (`The complete files`, `Exercises`, `Summary`, etc.).
- Rejects thin or code-only dumps (requires generous narrative prose >= 600 chars).
- Validates every output through the LL(1) `CallBlockParser`.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_dataset import SYSTEM_PROMPT, validate_calls  # noqa: E402

BOOKS_ROOT = Path("/home/jetson/Projects/nvidia-cloud-software-engineer-interview")
BOOKS: list[tuple[str, str, str]] = [
    (
        "cracking-the-systems-programming-interview",
        "systems-programming",
        "Cracking the Systems Programming Interview",
    ),
    (
        "operating-systems",
        "operating-systems",
        "Operating Systems: A Hands-On Approach",
    ),
    (
        "distributed-systems-from-the-ground-up",
        "distributed-systems",
        "Distributed Systems from the Ground Up",
    ),
]

SKIP_STEMS = {
    "SUMMARY",
    "cover",
    "preface",
    "toc",
    "about-this-book",
    "about-the-cover",
    "index",
}

BAD_HEADING_SUBSTRINGS = (
    "complete files",
    "complete file",
    "exercises",
    "exercise",
    "summary",
    "references",
    "further reading",
    "checklist",
    "appendix",
    "table of contents",
    "acknowledg",
    "errata",
    "changelog",
    "glossary",
    "what we built",
    "source files",
    "file listing",
    "full code",
    "project layout",
    "directory structure",
)

INCLUDE_RE = re.compile(r"\{\{#(?:rustdoc_)?include\s+([^}]+)\}\}")
FIGURE_RE = re.compile(r"<figure\b([^>]*)>(.*?)</figure>", re.DOTALL | re.IGNORECASE)
IMG_SRC_RE = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"[^>]*>', re.IGNORECASE)
FIGCAPTION_RE = re.compile(r"<figcaption[^>]*>(.*?)</figcaption>", re.DOTALL | re.IGNORECASE)
HTML_TAG_RE = re.compile(r"<[^>]+>")
COVERS_RE = re.compile(r'<div class="covers">.*?</div>', re.DOTALL | re.IGNORECASE)
LISTING_P_RE = re.compile(r'<p class="listing">.*?</p>', re.DOTALL | re.IGNORECASE)
CALLOUT_OPEN_RE = re.compile(r'<div\b[^>]*class="callout[^"]*"[^>]*>\s*(?:<span class="label">([^<]+)</span>)?', re.IGNORECASE)
DIV_OPEN_RE = re.compile(r"<div\b[^>]*>", re.IGNORECASE)
DIV_CLOSE_RE = re.compile(r"</div>", re.IGNORECASE)
SPAN_LABEL_RE = re.compile(r'<span\b[^>]*class="label"[^>]*>([^<]+)</span>', re.IGNORECASE)
IMG_RE = re.compile(r"<img\b[^>]*/?>", re.IGNORECASE)
ANCHOR_LINE_RE = re.compile(r"^\s*(?://|#|/\*|--)\s*ANCHOR(?:_END)?:\s*\S+.*$")
FENCED_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)

MIN_PROSE_CHARS = 650
MAX_TOTAL_CHARS = 26000
MAX_SVG_BYTES = 14000


def resolve_include(base_dir: Path, spec: str) -> str:
    parts = spec.strip().split(":")
    rel_path = parts[0]
    target = (base_dir / rel_path).resolve()
    if not target.is_file():
        return ""

    try:
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""

    if len(parts) == 1:
        selected = lines
    elif len(parts) == 2 and not parts[1].isdigit():
        selected = extract_anchor(lines, parts[1].strip())
    else:
        start = int(parts[1]) - 1 if parts[1].isdigit() else 0
        end = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else len(lines)
        selected = lines[max(0, start) : end]

    cleaned = [line for line in selected if not ANCHOR_LINE_RE.match(line)]
    return "\n".join(cleaned).strip()


def extract_anchor(lines: list[str], anchor: str) -> list[str]:
    start_marker = f"ANCHOR: {anchor}"
    end_marker = f"ANCHOR_END: {anchor}"
    out: list[str] = []
    inside = False
    for line in lines:
        if start_marker in line:
            inside = True
            continue
        if end_marker in line:
            inside = False
            continue
        if inside:
            out.append(line)
    return out


def inline_figure(match: re.Match[str], md_dir: Path) -> str:
    attrs = match.group(1) or ""
    inner = match.group(2) or ""
    if "anim" in attrs:
        return ""

    img_match = IMG_SRC_RE.search(inner)
    if not img_match:
        return ""
    src = img_match.group(1)
    if not src.lower().endswith(".svg"):
        return ""

    svg_path = (md_dir / src).resolve()
    if not svg_path.is_file() or svg_path.stat().st_size > MAX_SVG_BYTES:
        return ""

    svg_text = svg_path.read_text(encoding="utf-8", errors="replace").strip()
    if "<script" in svg_text.lower() or not svg_text.lstrip().startswith("<svg"):
        # Strip XML declaration if present before <svg
        svg_start = svg_text.find("<svg")
        if svg_start == -1 or "<script" in svg_text.lower():
            return ""
        svg_text = svg_text[svg_start:].strip()

    cap_match = FIGCAPTION_RE.search(inner)
    caption = HTML_TAG_RE.sub("", cap_match.group(1)).strip() if cap_match else ""
    cap_line = f"\n*{caption}*\n" if caption else ""
    return f"\n```svg\n{svg_text}\n```{cap_line}\n"


def clean_markdown(raw: str, md_dir: Path) -> str:
    text = INCLUDE_RE.sub(lambda m: resolve_include(md_dir, m.group(1)), raw)
    text = FIGURE_RE.sub(lambda m: inline_figure(m, md_dir), text)
    text = COVERS_RE.sub("", text)
    text = LISTING_P_RE.sub("", text)
    text = CALLOUT_OPEN_RE.sub(lambda m: f"\n**{m.group(1).strip()}:** " if m.group(1) else "\n", text)
    text = SPAN_LABEL_RE.sub(lambda m: f"**{m.group(1).strip()}:** ", text)
    text = DIV_OPEN_RE.sub("", text)
    text = DIV_CLOSE_RE.sub("", text)
    text = IMG_RE.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_heading(heading: str) -> str:
    return re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", heading).strip()


def is_bad_heading(title: str) -> bool:
    low = title.lower()
    return any(bad in low for bad in BAD_HEADING_SUBSTRINGS)


def prose_length(body: str) -> int:
    stripped = FENCED_BLOCK_RE.sub("", body)
    return len(stripped.strip())


def split_h2_sections(text: str) -> list[tuple[str, str]]:
    h1_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    chapter_title = clean_heading(h1_match.group(1)) if h1_match else ""

    matches = list(re.finditer(r"^##\s+(.+)$", text, re.MULTILINE))
    if not matches:
        return []

    sections: list[tuple[str, str]] = []
    for idx, match in enumerate(matches):
        sec_title = clean_heading(match.group(1))
        if is_bad_heading(sec_title):
            continue
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        if not body:
            continue
        topic = (
            f"{sec_title} ({chapter_title})"
            if chapter_title and chapter_title.lower() not in sec_title.lower()
            else sec_title
        )
        sections.append((topic, body))
    return sections


def make_prompt(topic: str, has_svg: bool, has_code: bool) -> str:
    if has_svg and has_code:
        return f"Walk me through {topic} in depth. Include an SVG diagram illustrating the architecture/flow and a clean implementation."
    if has_svg:
        return f"Explain {topic} thoroughly, including an SVG diagram that visualizes the core mechanism and invariants."
    if has_code:
        return f"Explain {topic} in depth with a clean reference implementation and the key engineering invariants."
    return f"Give a deep, thorough systems-level explanation of {topic}, covering the underlying mechanics and tradeoffs."


def format_verbatim_safe(text: str) -> str:
    return text.replace('"""', '"\\"\\""')


def build_book_example(
    example_id: str,
    category: str,
    book_slug: str,
    topic: str,
    body: str,
) -> dict[str, Any]:
    has_svg = "```svg" in body
    non_svg_code = FENCED_BLOCK_RE.findall(body)
    has_code = any(not block.startswith("```svg") for block in non_svg_code)

    user_prompt = make_prompt(topic, has_svg, has_code)
    parts_note = []
    if has_svg:
        parts_note.append("an SVG diagram")
    if has_code:
        parts_note.append("reference code")
    suffix = f" including {' and '.join(parts_note)}" if parts_note else ""
    thought = f"Conceptual question on {topic}. No workspace tools needed; explain directly via finish{suffix}."
    safe_body = format_verbatim_safe(body)
    calls_text = f'<calls>\nfinish(summary="""{safe_body}""");\n</calls>'
    validate_calls(calls_text)

    tags = [category, "systems-prose", book_slug]
    if has_svg:
        tags.append("svg-diagram")
    if has_code:
        tags.append("reference-code")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
        {"role": "assistant", "thought": thought, "content": calls_text},
    ]
    gemma_text = (
        f"<bos><|turn>system\n{SYSTEM_PROMPT}<turn|>\n"
        f"<|turn>user\n{user_prompt}<turn|>\n"
        f"<|turn>model\n<|channel>thought\n{thought}\n<channel|>{calls_text}<turn|>\n"
    )

    return {
        "id": example_id,
        "source": f"book:{book_slug}",
        "category": category,
        "tags": tags,
        "messages": messages,
        "text": gemma_text,
    }


def main() -> int:
    dist_dir = HERE / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    books_out = dist_dir / "books_systems.jsonl"
    agentic_in = dist_dir / "train.jsonl"
    merged_out = dist_dir / "corpus_full.jsonl"

    book_rows: list[dict[str, Any]] = []
    svg_count = 0

    for slug, category, _book_title in BOOKS:
        src_dir = BOOKS_ROOT / slug / "src"
        if not src_dir.is_dir():
            print(f"WARN: missing {src_dir}", file=sys.stderr)
            continue

        count = 0
        book_svgs = 0
        for md_path in sorted(src_dir.glob("*.md")):
            if md_path.stem in SKIP_STEMS:
                continue
            cleaned = clean_markdown(md_path.read_text(encoding="utf-8", errors="replace"), md_path.parent)
            for idx, (topic, body) in enumerate(split_h2_sections(cleaned), start=1):
                if prose_length(body) < MIN_PROSE_CHARS or len(body) > MAX_TOTAL_CHARS:
                    continue
                if "```" in body and body.count("```") % 2 != 0:
                    continue
                example_id = f"{slug[:8]}-{md_path.stem}-s{idx:02d}"
                row = build_book_example(example_id, category, slug, topic, body)
                book_rows.append(row)
                count += 1
                if "svg-diagram" in row["tags"]:
                    book_svgs += 1
                    svg_count += 1
        print(f"OK  {slug}: {count} rich sections ({book_svgs} with inline SVG diagrams)")

    with books_out.open("w", encoding="utf-8") as fout:
        for row in book_rows:
            fout.write(json.dumps(row, ensure_ascii=False) + "\n")

    agentic_rows: list[dict[str, Any]] = []
    if agentic_in.exists():
        for line in agentic_in.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                row.setdefault("source", "handcrafted:agentic")
                agentic_rows.append(row)

    with merged_out.open("w", encoding="utf-8") as fout:
        for row in agentic_rows + book_rows:
            fout.write(json.dumps(row, ensure_ascii=False) + "\n")

    total_chars = sum(len(r["text"]) for r in agentic_rows + book_rows)
    est_tokens = total_chars // 4
    print(
        f"\nWrote {len(book_rows)} rich book sections ({svg_count} with inline SVGs) -> {books_out}\n"
        f"Merged {len(agentic_rows)} agentic + {len(book_rows)} book = "
        f"{len(agentic_rows) + len(book_rows)} examples (~{est_tokens:,} est. tokens) -> {merged_out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
