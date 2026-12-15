#!/usr/bin/env python3
"""Build a publication-grade vector PDF of the Tigress Cub v2 engineering report."""

from __future__ import annotations

import html
import re
from pathlib import Path

import weasyprint

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "src" / "ch35-tigress-cub-v2-engineering-report.md"
FIG_DIR = ROOT / "src" / "figures"
PDF_PATH = ROOT / "tigress-cub-v2-engineering-report.pdf"

CSS = """
@page {
  size: letter;
  margin: 0.72in 0.72in 0.78in 0.72in;
  @top-left {
    content: "TTT-ENG-RPT-2026-035 | REV 2.0";
    font-family: ui-monospace, 'SFMono-Regular', Menlo, monospace;
    font-size: 8pt;
    color: #64748B;
  }
  @top-right {
    content: "TIGRESS CUB v2 TECHNICAL ENGINEERING REPORT";
    font-family: 'Inter', system-ui, sans-serif;
    font-size: 8pt;
    font-weight: 600;
    color: #64748B;
  }
  @bottom-left {
    content: "NVIDIA Jetson AGX Thor | Thor Thunder Tigress Platform";
    font-family: 'Inter', system-ui, sans-serif;
    font-size: 8pt;
    color: #64748B;
  }
  @bottom-right {
    content: "Page " counter(page) " of " counter(pages);
    font-family: ui-monospace, 'SFMono-Regular', Menlo, monospace;
    font-size: 8pt;
    color: #475569;
  }
}
@page :first {
  @top-left { content: none; }
  @top-right { content: none; }
}
body {
  font-family: 'Inter', 'DejaVu Sans', system-ui, -apple-system, sans-serif;
  font-size: 9.6pt;
  line-height: 1.48;
  color: #1E293B;
}
h1 {
  font-size: 17.5pt;
  line-height: 1.22;
  color: #0F172A;
  border-bottom: 2.5px solid #1A73E8;
  padding-bottom: 8pt;
  margin: 0 0 10pt 0;
}
h2 {
  font-size: 12.5pt;
  color: #0F172A;
  margin: 16pt 0 6pt 0;
  border-bottom: 1px solid #E2E8F0;
  padding-bottom: 3pt;
  page-break-after: avoid;
}
h3 {
  font-size: 10.5pt;
  color: #1E3A8A;
  margin: 11pt 0 4pt 0;
  page-break-after: avoid;
}
p { margin: 0 0 7pt 0; text-align: justify; }
ul, ol { margin: 3pt 0 8pt 16pt; padding: 0; }
li { margin-bottom: 3pt; }
hr { border: none; border-top: 1px solid #CBD5E1; margin: 10pt 0; }
a { color: #1A73E8; text-decoration: none; }
code {
  font-family: ui-monospace, 'SFMono-Regular', 'DejaVu Sans Mono', Menlo, monospace;
  font-size: 8.4pt;
  background: #F1F5F9;
  padding: 1pt 3pt;
  border-radius: 3pt;
  color: #0F172A;
}
pre {
  background: #F8FAFC;
  border: 1px solid #CBD5E1;
  border-left: 3.5px solid #1A73E8;
  border-radius: 5pt;
  padding: 8pt 10pt;
  margin: 7pt 0 10pt 0;
  overflow-x: hidden;
  white-space: pre-wrap;
  word-break: break-word;
  page-break-inside: avoid;
}
pre code {
  background: transparent;
  padding: 0;
  font-size: 8.1pt;
  line-height: 1.4;
}
table {
  width: 100%;
  border-collapse: collapse;
  margin: 8pt 0 11pt 0;
  font-size: 8.3pt;
  page-break-inside: avoid;
}
th {
  background: #EFF6FF;
  color: #0F172A;
  font-weight: 700;
  text-align: left;
  padding: 5pt 6pt;
  border: 1px solid #BFDBFE;
}
td {
  padding: 4.5pt 6pt;
  border: 1px solid #E2E8F0;
  vertical-align: top;
}
tr:nth-child(even) td { background: #F8FAFC; }
figure {
  margin: 10pt 0 12pt 0;
  padding: 0;
  text-align: center;
  page-break-inside: avoid;
}
figure img {
  width: 100%;
  height: auto;
  display: block;
  border-radius: 8pt;
}
figcaption {
  font-size: 8.2pt;
  color: #475569;
  margin-top: 4pt;
  font-style: italic;
}
.meta-box {
  background: #F8FAFF;
  border: 1px solid #BFDBFE;
  border-left: 4px solid #1A73E8;
  border-radius: 6pt;
  padding: 8pt 11pt;
  margin: 0 0 12pt 0;
  font-size: 8.5pt;
  line-height: 1.45;
}
"""


def inline_md(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)",
        r'<a href="\2">\1</a>',
        escaped,
    )
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


def md_to_html(md_text: str) -> str:
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    in_meta = False
    meta_lines: list[str] = []

    while i < len(lines):
        line = lines[i]

        if line.startswith("# "):
            out.append(f"<h1>{inline_md(line[2:].strip())}</h1>")
            in_meta = True
            i += 1
            continue

        if in_meta:
            if line.strip() == "---":
                out.append('<div class="meta-box">' + "<br/>".join(meta_lines) + "</div>")
                meta_lines = []
                in_meta = False
                i += 1
                continue
            if line.strip():
                meta_lines.append(inline_md(line.strip()))
            i += 1
            continue

        if line.startswith("```"):
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(html.escape(lines[i]))
                i += 1
            out.append("<pre><code>" + "\n".join(code_lines) + "</code></pre>")
            i += 1
            continue

        img_match = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", line.strip())
        if img_match:
            alt, rel = img_match.group(1), img_match.group(2)
            fig_uri = (ROOT / "src" / rel).resolve().as_uri()
            out.append(
                f'<figure><img src="{fig_uri}" alt="{html.escape(alt)}"/>'
                f"<figcaption>{html.escape(alt)}</figcaption></figure>"
            )
            i += 1
            continue

        if line.startswith("## "):
            out.append(f"<h2>{inline_md(line[3:].strip())}</h2>")
            i += 1
            continue
        if line.startswith("### "):
            out.append(f"<h3>{inline_md(line[4:].strip())}</h3>")
            i += 1
            continue
        if line.strip() == "---":
            out.append("<hr/>")
            i += 1
            continue

        if line.strip().startswith("|"):
            tbl: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl.append(lines[i].strip())
                i += 1
            headers = [c.strip() for c in tbl[0].strip("|").split("|")]
            rows = [[c.strip() for c in r.strip("|").split("|")] for r in tbl[2:]]
            th_html = "".join(f"<th>{inline_md(h)}</th>" for h in headers)
            body_html = "".join(
                "<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            out.append(f"<table><thead><tr>{th_html}</tr></thead><tbody>{body_html}</tbody></table>")
            continue

        if re.match(r"^\s*[-*]\s+", line):
            items: list[str] = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[i]))
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline_md(it)}</li>" for it in items) + "</ul>")
            continue

        if re.match(r"^\s*\d+\.\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+\.\s+", "", lines[i]))
                i += 1
            out.append("<ol>" + "".join(f"<li>{inline_md(it)}</li>" for it in items) + "</ol>")
            continue

        if not line.strip():
            i += 1
            continue

        para: list[str] = []
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].startswith(("#", "```", "|", "---", "!["))
            and not re.match(r"^\s*(?:[-*]|\d+\.)\s+", lines[i])
        ):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline_md(' '.join(para))}</p>")

    return "\n".join(out)


def main() -> None:
    md_text = MD_PATH.read_text(encoding="utf-8")
    body = md_to_html(md_text)
    doc = f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"
    weasyprint.HTML(string=doc, base_url=str((ROOT / "src").resolve())).write_pdf(str(PDF_PATH))
    print(f"Wrote {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
