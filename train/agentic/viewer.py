#!/usr/bin/env python3
"""Minimal zero-dependency browser viewer for `train/agentic/dist/corpus_full.jsonl`."""

from __future__ import annotations

import html
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

HERE = Path(__file__).resolve().parent
FULL_PATH = HERE / "dist" / "corpus_full.jsonl"
AGENTIC_PATH = HERE / "dist" / "train.jsonl"
HOST = "127.0.0.1"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8788

CSS = """
:root { color-scheme: dark; --bg: #0f1117; --card: #171b24; --border: #2a3142; --text: #e6edf3; --muted: #8b949e; --accent: #58a6ff; --thought: #1f2433; --call: #13231b; --res: #1b1d24; }
* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); display: flex; min-height: 100vh; }
nav { width: 320px; border-right: 1px solid var(--border); padding: 14px; position: sticky; top: 0; height: 100vh; overflow-y: auto; flex-shrink: 0; }
nav h1 { font-size: 15px; margin: 0 0 10px; color: var(--accent); }
.filters { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
.filters a { font-size: 11.5px; padding: 4px 8px; border-radius: 6px; text-decoration: none; color: var(--muted); border: 1px solid var(--border); background: var(--card); }
.filters a.active { color: var(--text); border-color: var(--accent); background: #182336; }
form.search { margin-bottom: 10px; }
form.search input { width: 100%; padding: 7px 10px; border-radius: 6px; border: 1px solid var(--border); background: var(--card); color: var(--text); font-size: 13px; }
nav a.item { display: block; padding: 9px 10px; margin-bottom: 6px; border-radius: 8px; text-decoration: none; color: var(--text); border: 1px solid var(--border); background: var(--card); font-size: 13px; }
nav a.item.active { border-color: var(--accent); background: #182336; }
nav .meta { font-size: 11.5px; color: var(--muted); margin-top: 3px; }
main { flex: 1; padding: 24px 32px; max-width: 1020px; }
header { display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid var(--border); padding-bottom: 12px; margin-bottom: 20px; gap: 16px; }
.tags { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 6px; }
.tag { font-size: 11px; padding: 2px 8px; border-radius: 999px; background: #222938; color: var(--accent); }
.tabs a { color: var(--muted); text-decoration: none; margin-left: 10px; font-size: 13px; padding: 4px 10px; border-radius: 6px; border: 1px solid var(--border); }
.tabs a.active { color: var(--text); border-color: var(--accent); background: #182336; }
.turn { margin-bottom: 16px; border: 1px solid var(--border); border-radius: 10px; overflow: hidden; background: var(--card); }
.turn-head { font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; padding: 8px 14px; border-bottom: 1px solid var(--border); color: var(--muted); }
.turn-body { padding: 14px; white-space: pre-wrap; font-size: 14px; line-height: 1.55; }
.thought { background: var(--thought); border-left: 3px solid #d29922; padding: 12px 14px; margin: 0; white-space: pre-wrap; font-size: 14px; line-height: 1.5; }
.calls { background: var(--call); border-left: 3px solid #3fb950; padding: 12px 14px; margin: 0; white-space: pre-wrap; font-family: ui-monospace, SFMono-Regular, monospace; font-size: 13px; overflow-x: auto; }
.results { background: var(--res); border-left: 3px solid #8b949e; padding: 12px 14px; margin: 0; white-space: pre-wrap; font-family: ui-monospace, SFMono-Regular, monospace; font-size: 12.5px; overflow-x: auto; }
.svg-preview { background: #ffffff; border-radius: 8px; padding: 12px; margin: 12px 14px; overflow-x: auto; text-align: center; }
.svg-preview svg { max-width: 100%; height: auto; }
details summary { cursor: pointer; padding: 8px 14px; font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }
pre.raw { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 16px; white-space: pre-wrap; font-family: ui-monospace, SFMono-Regular, monospace; font-size: 12.5px; line-height: 1.5; }
"""

FILTERS: list[tuple[str, str]] = [
    ("all", "All"),
    ("handcrafted:agentic", "Agentic"),
    ("svg", "With SVG"),
    ("book:cracking-the-systems-programming-interview", "Systems Prog"),
    ("book:operating-systems", "OS"),
    ("book:distributed-systems-from-the-ground-up", "Distributed"),
]

SVG_FENCE_RE = re.compile(r"```svg\n(<svg\b.*?)</svg>\n```", re.DOTALL)


def load_rows() -> list[dict[str, Any]]:
    path = FULL_PATH if FULL_PATH.exists() else AGENTIC_PATH
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            row.setdefault("source", "handcrafted:agentic")
            rows.append(row)
    return rows


def link(params: dict[str, str]) -> str:
    clean = {k: v for k, v in params.items() if v}
    return "/?" + urlencode(clean)


def render_page(all_rows: list[dict[str, Any]], selected_id: str | None, mode: str, src: str, query: str) -> str:
    if not all_rows:
        return "<html><body><h2>No data found. Run build_dataset.py first.</h2></body></html>"

    counts = {
        key: sum(
            1
            for r in all_rows
            if key == "all"
            or (key == "svg" and "svg-diagram" in r.get("tags", []))
            or r["source"] == key
        )
        for key, _ in FILTERS
    }
    filtered = [
        r
        for r in all_rows
        if (src == "all" or (src == "svg" and "svg-diagram" in r.get("tags", [])) or r["source"] == src)
        and (not query or query.lower() in r["id"].lower() or query.lower() in r["text"].lower())
    ]

    filter_links = "".join(
        f'<a class="{"active" if src == key else ""}" href="{html.escape(link({"src": key, "mode": mode, "q": query}))}">'
        f"{html.escape(label)} ({counts[key]})</a>"
        for key, label in FILTERS
    )

    if not filtered:
        body_html = "<p>No matching examples.</p>"
        header_html = "<h2>No matches</h2>"
        nav_items = []
        title = "No matches"
    else:
        current = next((r for r in filtered if r["id"] == selected_id), filtered[0])
        title = current["id"]
        nav_items = [
            f'<a class="item {"active" if row["id"] == current["id"] else ""}" '
            f'href="{html.escape(link({"id": row["id"], "src": src, "mode": mode, "q": query}))}">'
            f'<strong>{html.escape(row["id"])}</strong>'
            f'<div class="meta">{html.escape(row["category"])} &middot; {len(row["messages"]) - 1} turns</div>'
            f"</a>"
            for row in filtered[:150]
        ]
        if len(filtered) > 150:
            nav_items.append(f'<div class="meta">Showing first 150 of {len(filtered)} matches. Narrow with search.</div>')

        tags_html = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in current.get("tags", []))
        pretty_href = html.escape(link({"id": current["id"], "src": src, "mode": "pretty", "q": query}))
        raw_href = html.escape(link({"id": current["id"], "src": src, "mode": "raw", "q": query}))
        header_html = (
            f'<div><h2 style="margin:0">{html.escape(current["id"])}</h2><div class="tags">{tags_html}</div></div>'
            f'<div class="tabs">'
            f'<a class="{"active" if mode != "raw" else ""}" href="{pretty_href}">Pretty</a>'
            f'<a class="{"active" if mode == "raw" else ""}" href="{raw_href}">Raw Gemma 4</a>'
            f"</div>"
        )

        if mode == "raw":
            body_html = f'<pre class="raw">{html.escape(current["text"])}</pre>'
        else:
            parts: list[str] = []
            for msg in current["messages"]:
                role = msg["role"]
                content = msg["content"]
                if role == "system":
                    parts.append(
                        f'<div class="turn"><details><summary>System Prompt (click to expand)</summary>'
                        f'<div class="turn-body">{html.escape(content)}</div></details></div>'
                    )
                elif role == "user" and content.startswith("<results>"):
                    parts.append(
                        f'<div class="turn"><details open><summary>Tool Results (&lt;results&gt;)</summary>'
                        f'<pre class="results">{html.escape(content)}</pre></details></div>'
                    )
                elif role == "user":
                    parts.append(
                        f'<div class="turn"><div class="turn-head">User</div>'
                        f'<div class="turn-body">{html.escape(content)}</div></div>'
                    )
                else:
                    thought = msg.get("thought", "")
                    thought_block = (
                        f'<div class="turn-head">Model &middot; Thought (&lt;|channel&gt;thought)</div>'
                        f'<div class="thought">{html.escape(thought)}</div>'
                        if thought
                        else ""
                    )
                    svgs = [f"{m.group(1)}</svg>" for m in SVG_FENCE_RE.finditer(content)]
                    svg_blocks = "".join(f'<div class="svg-preview">{s}</div>' for s in svgs)
                    parts.append(
                        f'<div class="turn">{thought_block}'
                        f"{svg_blocks}"
                        f'<div class="turn-head">Model &middot; Typed Calls (&lt;calls&gt;)</div>'
                        f'<pre class="calls">{html.escape(content)}</pre></div>'
                    )
            body_html = "\n".join(parts)

    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>{html.escape(title)} — Sovereign Agent Corpus</title><style>{CSS}</style></head>
<body>
  <nav>
    <h1>Sovereign Corpus ({len(all_rows)})</h1>
    <div class="filters">{filter_links}</div>
    <form class="search" method="get" action="/">
      <input type="hidden" name="src" value="{html.escape(src)}">
      <input type="hidden" name="mode" value="{html.escape(mode)}">
      <input type="search" name="q" value="{html.escape(query)}" placeholder="Search id, topic, code...">
    </form>
    {"".join(nav_items)}
  </nav>
  <main>
    <header>{header_html}</header>
    {body_html}
  </main>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        params = parse_qs(urlparse(self.path).query)
        selected_id = params.get("id", [None])[0]
        mode = params.get("mode", ["pretty"])[0]
        src = params.get("src", ["all"])[0]
        query = params.get("q", [""])[0].strip()
        page = render_page(load_rows(), selected_id, mode, src, query).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, format: str, *args: object) -> None:
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Serving Sovereign Corpus viewer at http://{HOST}:{PORT}", flush=True)
    server.serve_forever()
