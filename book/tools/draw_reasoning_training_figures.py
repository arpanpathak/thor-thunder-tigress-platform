#!/usr/bin/env python3
"""Generate Google Material Design 3 OS-book SVG figures and real training graphs for Chapter 36."""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "src" / "figures"
METRICS_PATH = Path("/tmp/v4_sft_metrics.json")

M3_STYLE = """  <style>
    text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "DejaVu Sans", Arial, sans-serif; fill: #1B1F27; }
    .frame { fill: #FFFFFF; stroke: #DCE0E7; stroke-width: 1.2; }
    .panel { fill: #F8FAFC; stroke: #DCE0E7; stroke-width: 1.1; }
    .card { fill: #FFFFFF; stroke: #DCE0E7; stroke-width: 1.0; }
    .title { font-size: 14px; font-weight: 700; }
    .sec { font-size: 10.6px; font-weight: 700; letter-spacing: 0.4px; fill: #475569; }
    .head { font-size: 12px; font-weight: 700; }
    .body { font-size: 10.8px; fill: #334155; }
    .sub { font-size: 10px; fill: #566070; }
    .mono { font-size: 9.8px; font-family: "SF Mono", "DejaVu Sans Mono", ui-monospace, Menlo, monospace; fill: #1E293B; }
    .monob { font-size: 9.8px; font-weight: 700; font-family: "SF Mono", "DejaVu Sans Mono", ui-monospace, Menlo, monospace; }
    .c-blue { fill: #E6EFFD; }
    .m-blue { fill: #C7DBFA; }
    .t-blue { fill: #1A5FC4; }
    .c-purple { fill: #EFE8FD; }
    .m-purple { fill: #DAC9FA; }
    .t-purple { fill: #6B35C9; }
    .c-green { fill: #E2F4E7; }
    .m-green { fill: #BEE5C9; }
    .t-green { fill: #1B7A3A; }
    .c-amber { fill: #FFF1D9; }
    .m-amber { fill: #FCE0AD; }
    .t-amber { fill: #A65E00; }
    .c-red { fill: #FDE8E8; }
    .m-red { fill: #F8C9C9; }
    .t-red { fill: #B91C1C; }
    .c-slate { fill: #F1F5F9; }
    .m-slate { fill: #DCE3EC; }
    .wire { stroke: #475569; stroke-width: 1.6; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .wire-blue { stroke: #1A5FC4; stroke-width: 1.7; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .wire-purple { stroke: #6B35C9; stroke-width: 1.7; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .wire-green { stroke: #1B7A3A; stroke-width: 1.7; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .wire-amber { stroke: #A65E00; stroke-width: 1.7; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .axis { stroke: #94A3B8; stroke-width: 1.2; fill: none; }
    .grid { stroke: #E2E8F0; stroke-width: 0.9; stroke-dasharray: 3,3; fill: none; }
  </style>
  <defs>
    <filter id="lift" x="-8%" y="-12%" width="116%" height="130%">
      <feDropShadow dx="0" dy="1" stdDeviation="1.1" flood-color="#1B2430" flood-opacity="0.13"/>
      <feDropShadow dx="0" dy="2.5" stdDeviation="3.2" flood-color="#1B2430" flood-opacity="0.08"/>
    </filter>
    <marker id="arr-dark" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
    <marker id="arr-blue" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1A5FC4"/>
    </marker>
    <marker id="arr-purple" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#6B35C9"/>
    </marker>
    <marker id="arr-green" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1B7A3A"/>
    </marker>
    <marker id="arr-amber" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#A65E00"/>
    </marker>
  </defs>"""

# Material Design 24x24 icon paths
ICONS = {
    "layers": "M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5",
    "tune": "M3 17v2h6v-2H3zM3 5v2h10V5H3zm10 16v-2h8v-2h-8v-2h-2v6h2zM7 9v2H3v2h4v2h2V9H7zm14 4v-2H11v2h10zm-6-4h2V7h4V5h-4V3h-2v6z",
    "check": "M9 16.2L4.8 12l-1.4 1.4L9 19 21 7l-1.4-1.4L9 16.2z",
    "memory": "M15 9H9v6h6V9zm-2 4h-2v-2h2v2zm8-2V9h-2V7c0-1.1-.9-2-2-2h-2V3h-2v2h-2V3H9v2H7c-1.1 0-2 .9-2 2v2H3v2h2v2H3v2h2v2c0 1.1.9 2 2 2h2v2h2v-2h2v2h2v-2h2c1.1 0 2-.9 2-2v-2h2v-2h-2v-2h2zm-4 6H7V7h10v10z",
    "cloud": "M19.35 10.04A7.49 7.49 0 0 0 12 4C9.11 4 6.6 5.64 5.35 8.04A5.994 5.994 0 0 0 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM14 13v4h-4v-4H7l5-5 5 5h-3z",
    "db": "M12 3C7.58 3 4 4.79 4 7v10c0 2.21 3.58 4 8 4s8-1.79 8-4V7c0-2.21-3.58-4-8-4zm0 2c3.87 0 6 1.5 6 2s-2.13 2-6 2-6-1.5-6-2 2.13-2 6-2zM6 17v-2.34c1.49.84 3.63 1.34 6 1.34s4.51-.5 6-1.34V17c0 .5-2.13 2-6 2s-6-1.5-6-2z",
}


def badge(x: float, y: float, color: str, icon_name: str) -> str:
    fill_cls = f"m-{color}"
    icon_cls = f"t-{color}" if color != "slate" else "body"
    path = ICONS[icon_name]
    return (
        f'  <rect x="{x}" y="{y}" width="34" height="34" rx="9" class="{fill_cls}"/>\n'
        f'  <g transform="translate({x + 5} {y + 5})"><path d="{path}" class="{icon_cls}"/></g>'
    )


def save_svg(name: str, width: int, height: int, aria: str, body: str) -> None:
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{aria}">\n'
        f"{M3_STYLE}\n"
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" class="frame"/>\n'
        f"{body}\n"
        f"</svg>\n"
    )
    ET.fromstring(svg)
    path = OUT / name
    path.write_text(svg, encoding="utf-8")
    print(f"Wrote {path} ({len(svg):,} bytes)")


def draw_pipeline() -> None:
    body = f"""
  <text x="20" y="30" class="title"><tspan class="t-blue">Fig. 1.</tspan> End-to-End Post-Training Pipeline and Unified-Memory Budget on Jetson AGX Thor</text>
  <text x="20" y="48" class="sub">Six deterministic stages from Gemma 4 26B-A4B BF16 base to published 33B-A5B NVFP4 artifact inside 122 GiB unified RAM</text>

  <!-- Row 1: Stages 1 -> 2 -> 3 -->
  <rect x="20" y="68" width="276" height="92" rx="12" class="c-slate" filter="url(#lift)"/>
{badge(32, 97, "slate", "db")}
  <text x="76" y="92" class="head">1. Base Checkpoint (26B-A4B)</text>
  <text x="76" y="110" class="mono">30L | 128 experts | k = 8</text>
  <text x="76" y="128" class="sub">52 GiB BF16 | vision tower frozen</text>
  <text x="76" y="144" class="sub">google/gemma-4-26B-A4B-it</text>

  <line x1="296" y1="114" x2="340" y2="114" class="wire-blue" marker-end="url(#arr-blue)"/>
  <text x="318" y="106" text-anchor="middle" class="monob t-blue">BF16</text>

  <rect x="342" y="68" width="276" height="92" rx="12" class="c-blue" filter="url(#lift)"/>
{badge(354, 97, "blue", "layers")}
  <text x="398" y="92" class="head t-blue">2. Depth Up-Scaling (30L-&gt;39L)</text>
  <text x="398" y="110" class="mono">+9 cloned layers | top_k = 10</text>
  <text x="398" y="128" class="sub">Zero post-sublayer RMSNorm weights</text>
  <text x="398" y="144" class="sub">Bit-identical step-0 logits (66.3 GiB)</text>

  <line x1="618" y1="114" x2="662" y2="114" class="wire-purple" marker-end="url(#arr-purple)"/>
  <text x="640" y="106" text-anchor="middle" class="monob t-purple">66 GiB</text>

  <rect x="664" y="68" width="276" height="92" rx="12" class="c-purple" filter="url(#lift)"/>
{badge(676, 97, "purple", "tune")}
  <text x="720" y="92" class="head t-purple">3. Stage-1 Masked SFT</text>
  <text x="720" y="110" class="mono">81% agentic/books + 19% chat</text>
  <text x="720" y="128" class="sub">Diff LR: 3e-5 adapters / 5e-6 full</text>
  <text x="720" y="144" class="sub">Best val step 175 (1.3264) -&gt; BF16</text>

  <!-- Vertical drop Stage 3 -> Stage 4 -->
  <line x1="802" y1="160" x2="802" y2="196" class="wire-amber" marker-end="url(#arr-amber)"/>

  <!-- Row 2: Stages 6 <- 5 <- 4 -->
  <rect x="664" y="198" width="276" height="92" rx="12" class="c-amber" filter="url(#lift)"/>
{badge(676, 227, "amber", "check")}
  <text x="720" y="222" class="head t-amber">4. Stage-2 Verifiable GRPO</text>
  <text x="720" y="240" class="mono">G = 4 | rustc + clippy + LL(1)</text>
  <text x="720" y="258" class="sub">In-place KL ref (beta = 0.04)</text>
  <text x="720" y="274" class="sub">18 train / 6 strictly held-out tasks</text>

  <line x1="664" y1="244" x2="620" y2="244" class="wire-green" marker-end="url(#arr-green)"/>
  <text x="642" y="236" text-anchor="middle" class="monob t-green">best</text>

  <rect x="342" y="198" width="276" height="92" rx="12" class="c-green" filter="url(#lift)"/>
{badge(354, 227, "green", "memory")}
  <text x="398" y="222" class="head t-green">5. Merge &amp; Selective NVFP4</text>
  <text x="398" y="240" class="mono">merge_and_unload() + ModelOpt</text>
  <text x="398" y="258" class="sub">128 experts -&gt; NVFP4 | control -&gt; BF16</text>
  <text x="398" y="274" class="sub">Calibrated on 128 v4 mixed rows</text>

  <line x1="342" y1="244" x2="298" y2="244" class="wire-green" marker-end="url(#arr-green)"/>
  <text x="320" y="236" text-anchor="middle" class="monob t-green">22 GiB</text>

  <rect x="20" y="198" width="276" height="92" rx="12" class="c-blue" filter="url(#lift)"/>
{badge(32, 227, "blue", "cloud")}
  <text x="76" y="222" class="head t-blue">6. Verify &amp; HF Hub Release</text>
  <text x="76" y="240" class="mono">vLLM smoke test + hf upload</text>
  <text x="76" y="258" class="sub">Model card YAML + immutable tag</text>
  <text x="76" y="274" class="sub">Chat, vision, and tool-call checks</text>

  <!-- Unified Memory Bar -->
  <rect x="20" y="312" width="920" height="96" rx="12" class="panel"/>
  <text x="34" y="334" class="sec">UNIFIED-MEMORY ALLOCATION DURING STAGE-1 SFT (JETSON AGX THOR: 122 GiB USABLE, 0 B SWAP)</text>

  <rect x="34" y="346" width="484" height="26" rx="6" fill="#1A5FC4"/>
  <text x="276" y="363" text-anchor="middle" font-size="10.5" font-weight="700" fill="#FFFFFF">Streamed BF16 Weights (66.3 GiB)</text>

  <rect x="522" y="346" width="190" height="26" rx="6" fill="#6B35C9"/>
  <text x="617" y="363" text-anchor="middle" font-size="10.5" font-weight="700" fill="#FFFFFF">8-bit AdamW (~26 GiB)</text>

  <rect x="716" y="346" width="156" height="26" rx="6" fill="#1B7A3A"/>
  <text x="794" y="363" text-anchor="middle" font-size="10.5" font-weight="700" fill="#FFFFFF">Activations (~22 GiB)</text>

  <rect x="876" y="346" width="50" height="26" rx="6" fill="#94A3B8"/>
  <text x="901" y="363" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">8G</text>

  <text x="34" y="394" class="sub">Stop vLLM (~90 GiB) before launching SFT or GRPO. Exported NVFP4 occupies ~22 GiB at inference, leaving &gt;95 GiB for FP8 KV cache.</text>
"""
    save_svg(
        "reasoning-training-pipeline.svg",
        960,
        426,
        "Six-stage post-training pipeline and unified-memory budget on Jetson AGX Thor",
        body,
    )


def draw_lora_and_masking() -> None:
    body = """
  <text x="20" y="30" class="title"><tspan class="t-blue">Fig. 2.</tspan> Low-Rank Adaptation (LoRA) Factorization and Assistant-Only Loss Masking</text>
  <text x="20" y="48" class="sub">Left: parallel frozen W0 and rank-32 B*A update. Right: token-level cross-entropy masking over Gemma 4 wire turns.</text>

  <!-- Panel A: LoRA -->
  <rect x="20" y="64" width="444" height="332" rx="12" class="panel"/>
  <text x="34" y="84" class="sec">A. LOW-RANK ADAPTATION: W' = W0 + (alpha / r) * B * A</text>

  <!-- Output sum card -->
  <rect x="132" y="98" width="220" height="44" rx="10" class="c-green" filter="url(#lift)"/>
  <text x="242" y="117" text-anchor="middle" class="head t-green">h = W0 x + (alpha / r) B A x</text>
  <text x="242" y="133" text-anchor="middle" class="sub">Step 0: B = 0 yields exact W0 x</text>

  <!-- Frozen W0 -->
  <rect x="38" y="184" width="168" height="100" rx="10" class="c-slate" filter="url(#lift)"/>
  <text x="122" y="206" text-anchor="middle" class="head">Frozen Base W0</text>
  <text x="122" y="224" text-anchor="middle" class="mono">d_out x d_in (BF16)</text>
  <text x="122" y="244" text-anchor="middle" class="sub">requires_grad = False</text>
  <text x="122" y="260" text-anchor="middle" class="sub">Zero optimizer memory</text>
  <text x="122" y="276" text-anchor="middle" class="sub">Vision tower also frozen</text>

  <!-- Trainable B -->
  <rect x="258" y="168" width="188" height="54" rx="10" class="c-purple" filter="url(#lift)"/>
  <text x="352" y="189" text-anchor="middle" class="head t-purple">Trainable B (Zero Init)</text>
  <text x="352" y="207" text-anchor="middle" class="mono">d_out x r | alpha/r = 1.0</text>

  <!-- Trainable A -->
  <rect x="258" y="248" width="188" height="54" rx="10" class="c-purple" filter="url(#lift)"/>
  <text x="352" y="269" text-anchor="middle" class="head t-purple">Trainable A (Kaiming)</text>
  <text x="352" y="287" text-anchor="middle" class="mono">r x d_in | r = 32</text>

  <!-- Input x -->
  <rect x="132" y="334" width="220" height="44" rx="10" class="c-blue" filter="url(#lift)"/>
  <text x="242" y="353" text-anchor="middle" class="head t-blue">Input Activation x</text>
  <text x="242" y="369" text-anchor="middle" class="mono">x in R^(d_in)</text>

  <!-- Strictly orthogonal wires -->
  <path d="M 132 356 L 122 356 L 122 286" class="wire" marker-end="url(#arr-dark)"/>
  <path d="M 330 334 L 330 304" class="wire-purple" marker-end="url(#arr-purple)"/>
  <path d="M 330 248 L 330 224" class="wire-purple" marker-end="url(#arr-purple)"/>
  <path d="M 122 184 L 122 120 L 130 120" class="wire" marker-end="url(#arr-dark)"/>
  <path d="M 330 168 L 330 144" class="wire-purple" marker-end="url(#arr-purple)"/>

  <!-- Panel B: Assistant-only loss masking -->
  <rect x="480" y="64" width="460" height="332" rx="12" class="panel"/>
  <text x="494" y="84" class="sec">B. ASSISTANT-ONLY CROSS-ENTROPY MASKING (GEMMA 4)</text>

  <!-- Row 1 -->
  <rect x="494" y="98" width="296" height="36" rx="8" class="card"/>
  <text x="506" y="114" class="monob">&lt;|turn&gt;system ... &lt;turn|&gt;</text>
  <text x="506" y="128" class="sub">System prompt (or omitted in chat replay)</text>
  <rect x="798" y="98" width="128" height="36" rx="8" class="c-red"/>
  <text x="862" y="114" text-anchor="middle" class="monob t-red">m = 0 (-100)</text>
  <text x="862" y="128" text-anchor="middle" class="sub">Ignored</text>

  <!-- Row 2 -->
  <rect x="494" y="142" width="296" height="36" rx="8" class="card"/>
  <text x="506" y="158" class="monob">&lt;|turn&gt;user ... &lt;turn|&gt;</text>
  <text x="506" y="172" class="sub">User prompt, code snippet, or chat turn</text>
  <rect x="798" y="142" width="128" height="36" rx="8" class="c-red"/>
  <text x="862" y="158" text-anchor="middle" class="monob t-red">m = 0 (-100)</text>
  <text x="862" y="172" text-anchor="middle" class="sub">Ignored</text>

  <!-- Row 3 -->
  <rect x="494" y="186" width="296" height="40" rx="8" class="c-blue" filter="url(#lift)"/>
  <text x="506" y="203" class="monob t-blue">&lt;|turn&gt;model &lt;|channel&gt;thought</text>
  <text x="506" y="218" class="sub">Reasoning trace (GrammarPhase.THOUGHT)</text>
  <rect x="798" y="186" width="128" height="40" rx="8" class="c-green"/>
  <text x="862" y="203" text-anchor="middle" class="monob t-green">m = 1 (loss)</text>
  <text x="862" y="218" text-anchor="middle" class="sub">Active NLL</text>

  <!-- Row 4 -->
  <rect x="494" y="234" width="296" height="40" rx="8" class="c-purple" filter="url(#lift)"/>
  <text x="506" y="251" class="monob t-purple">&lt;calls&gt;...&lt;/calls&gt; OR plain chat</text>
  <text x="506" y="266" class="sub">Tool call (CALLS) or direct reply (FINISH)</text>
  <rect x="798" y="234" width="128" height="40" rx="8" class="c-green"/>
  <text x="862" y="251" text-anchor="middle" class="monob t-green">m = 1 (loss)</text>
  <text x="862" y="266" text-anchor="middle" class="sub">Active NLL</text>

  <!-- Row 5 -->
  <rect x="494" y="282" width="296" height="36" rx="8" class="card"/>
  <text x="506" y="298" class="monob">&lt;|tool_response&gt;...&lt;tool_res|&gt;</text>
  <text x="506" y="312" class="sub">External compiler or shell output</text>
  <rect x="798" y="282" width="128" height="36" rx="8" class="c-red"/>
  <text x="862" y="298" text-anchor="middle" class="monob t-red">m = 0 (-100)</text>
  <text x="862" y="312" text-anchor="middle" class="sub">Ignored</text>

  <!-- Summary card -->
  <rect x="494" y="330" width="432" height="52" rx="8" class="c-amber"/>
  <text x="506" y="349" class="head t-amber">Loss normalization over active tokens only</text>
  <text x="506" y="367" class="mono">L_SFT = -(1 / sum(m_t)) * sum(m_t * log P(x_t | x_&lt;t))</text>
"""
    save_svg(
        "reasoning-lora-and-masking.svg",
        960,
        412,
        "LoRA weight factorization and assistant-only token loss masking",
        body,
    )


def draw_depth_upscaling() -> None:
    body = """
  <text x="20" y="30" class="title"><tspan class="t-blue">Fig. 3.</tspan> Function-Preserving Depth Up-Scaling (30L to 39L) via Gemma 4 RMSNorm Gates</text>
  <text x="20" y="48" class="sub">Cloning 9 reasoning layers with zeroed post-sublayer RMSNorm weights preserves step-0 logits while providing non-zero step-1 gradients</text>

  <!-- Left panel: Block cloning map -->
  <rect x="20" y="64" width="414" height="312" rx="12" class="panel"/>
  <text x="34" y="84" class="sec">A. LAYER CLONING MAP (30 BASE TO 39 UPSCALED)</text>

  <rect x="34" y="98" width="386" height="44" rx="9" class="c-slate"/>
  <text x="46" y="116" class="head">Block 0 (L0..L5): Preserved Base</text>
  <text x="46" y="132" class="mono">6 layers copied 1:1 from base L0..L5 (Full L5)</text>

  <rect x="34" y="150" width="386" height="46" rx="9" class="c-blue" filter="url(#lift)"/>
  <text x="46" y="168" class="head t-blue">Block 1 (L6..L13): +2 Sliding Layers</text>
  <text x="46" y="185" class="mono">New L9 &lt;- L8, New L12 &lt;- L10 (zero post-norm)</text>

  <rect x="34" y="204" width="386" height="46" rx="9" class="c-blue" filter="url(#lift)"/>
  <text x="46" y="222" class="head t-blue">Block 2 (L14..L21): +2 Sliding Layers</text>
  <text x="46" y="239" class="mono">New L17 &lt;- L14, New L20 &lt;- L16 (zero post-norm)</text>

  <rect x="34" y="258" width="386" height="50" rx="9" class="c-purple" filter="url(#lift)"/>
  <text x="46" y="276" class="head t-purple">Block 3 (L22..L30): +1 Full, +2 Sliding</text>
  <text x="46" y="294" class="mono">New L25[Full] &lt;- L17, L27 &lt;- L21, L29 &lt;- L22</text>

  <rect x="34" y="316" width="386" height="46" rx="9" class="c-blue" filter="url(#lift)"/>
  <text x="46" y="334" class="head t-blue">Block 4 (L31..L38): +2 Sliding Layers</text>
  <text x="46" y="351" class="mono">New L34 &lt;- L26, New L37 &lt;- L28 (Full L38)</text>

  <!-- Right panel: Residual identity gate -->
  <rect x="450" y="64" width="490" height="312" rx="12" class="panel"/>
  <text x="464" y="84" class="sec">B. IDENTITY INITIALIZATION INSIDE EACH NEW LAYER</text>

  <rect x="468" y="102" width="124" height="50" rx="10" class="c-blue" filter="url(#lift)"/>
  <text x="530" y="123" text-anchor="middle" class="head t-blue">Input h_in</text>
  <text x="530" y="140" text-anchor="middle" class="mono">[B, S, 2816]</text>

  <line x1="592" y1="127" x2="788" y2="127" class="wire-green" marker-end="url(#arr-green)"/>
  <text x="690" y="118" text-anchor="middle" class="monob t-green">Residual skip path</text>

  <rect x="790" y="102" width="132" height="50" rx="10" class="c-green" filter="url(#lift)"/>
  <text x="856" y="123" text-anchor="middle" class="head t-green">Output h_out</text>
  <text x="856" y="140" text-anchor="middle" class="mono">h_in at step 0</text>

  <!-- Sublayer path -->
  <line x1="530" y1="152" x2="530" y2="188" class="wire" marker-end="url(#arr-dark)"/>

  <rect x="468" y="190" width="184" height="56" rx="10" class="c-purple" filter="url(#lift)"/>
  <text x="560" y="211" text-anchor="middle" class="head t-purple">Cloned Sublayer F</text>
  <text x="560" y="229" text-anchor="middle" class="mono">u = F(h_in) != 0</text>

  <line x1="652" y1="218" x2="700" y2="218" class="wire" marker-end="url(#arr-dark)"/>

  <rect x="702" y="190" width="220" height="56" rx="10" class="c-amber" filter="url(#lift)"/>
  <text x="812" y="210" text-anchor="middle" class="head t-amber">Post-Sublayer RMSNorm</text>
  <text x="812" y="227" text-anchor="middle" class="mono">y = RMS(u) * w  (init w = 0)</text>
  <text x="812" y="241" text-anchor="middle" class="sub">Gemma 4 uses * w, not * (1 + w)</text>

  <line x1="856" y1="190" x2="856" y2="154" class="wire-amber" marker-end="url(#arr-amber)"/>

  <!-- Mathematical proof card -->
  <rect x="468" y="264" width="454" height="98" rx="10" class="card"/>
  <text x="482" y="284" class="head">Exact step-0 identity with non-zero step-1 gradient</text>
  <text x="482" y="304" class="mono">Forward (t = 0):   h_out = h_in + RMS(u) * 0 = h_in</text>
  <text x="482" y="322" class="monob t-blue">Backward (t = 0):  dL / dw = (dL / dh_out) * RMS(u) != 0</text>
  <text x="482" y="344" class="sub">Because u comes from a cloned trained sublayer, RMS(u) is non-zero and w</text>
  <text x="482" y="356" class="sub">receives a non-zero update on step 1 without stalling in a saddle point.</text>
"""
    save_svg(
        "reasoning-depth-upscaling.svg",
        960,
        392,
        "Function-preserving depth up-scaling from 30 to 39 layers via Gemma 4 RMSNorm gates",
        body,
    )


def draw_sft_curves() -> None:
    raw: dict[str, Any] = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    train_pts: list[dict[str, float]] = raw["train_sample"]
    eval_pts: list[dict[str, float]] = [
        p for i, p in enumerate(raw["eval_pts"]) if not (i > 0 and p["epoch"] == raw["eval_pts"][i - 1]["epoch"])
    ]
    moe_pts: list[dict[str, float]] = raw["moe_sample"]

    # Left chart
    lx0, lx1, ly0, ly1 = 68.0, 456.0, 102.0, 304.0
    max_ep = 2.0
    y_min, y_max = 0.5, 1.7

    def lpx(ep: float) -> float:
        return lx0 + (ep / max_ep) * (lx1 - lx0)

    def lpy(val: float) -> float:
        clamped = max(y_min, min(y_max, val))
        return ly1 - ((clamped - y_min) / (y_max - y_min)) * (ly1 - ly0)

    raw_coords: list[str] = []
    ma_coords: list[str] = []
    for idx, pt in enumerate(train_pts):
        raw_coords.append(f"{lpx(pt['epoch']):.1f},{lpy(pt['loss']):.1f}")
        s = max(0, idx - 4)
        avg = sum(train_pts[k]["loss"] for k in range(s, idx + 1)) / (idx - s + 1)
        ma_coords.append(f"{lpx(pt['epoch']):.1f},{lpy(avg):.1f}")

    eval_coords = [f"{lpx(p['epoch']):.1f},{lpy(p['eval_loss']):.1f}" for p in eval_pts]
    best_eval = min(eval_pts, key=lambda p: p["eval_loss"])
    bx, by = lpx(best_eval["epoch"]), lpy(best_eval["eval_loss"])

    l_grid = []
    for tick in (0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
        ty = lpy(tick)
        l_grid.append(f'  <line x1="{lx0}" y1="{ty:.1f}" x2="{lx1}" y2="{ty:.1f}" class="grid"/>')
        l_grid.append(f'  <text x="{lx0 - 6}" y="{ty + 3.5:.1f}" text-anchor="end" class="sub">{tick:.1f}</text>')
    for ep_tick in (0.0, 0.5, 1.0, 1.5, 2.0):
        tx = lpx(ep_tick)
        l_grid.append(f'  <text x="{tx:.1f}" y="{ly1 + 16}" text-anchor="middle" class="sub">{ep_tick:.1f}</text>')

    eval_dots = "\n".join(
        f'  <circle cx="{lpx(p["epoch"]):.1f}" cy="{lpy(p["eval_loss"]):.1f}" r="3.2" fill="#1B7A3A"/>'
        for p in eval_pts
    )

    # Right chart
    rx0, rx1, ry0, ry1 = 538.0, 922.0, 102.0, 304.0
    max_step = 398.0
    k_min_y, k_max_y = 6.8, 8.2

    def rpx(step: float) -> float:
        return rx0 + (step / max_step) * (rx1 - rx0)

    def rpy(val: float) -> float:
        clamped = max(k_min_y, min(k_max_y, val))
        return ry1 - ((clamped - k_min_y) / (k_max_y - k_min_y)) * (ry1 - ry0)

    k_coords = [f"{rpx(p['step']):.1f},{rpy(p['mean_k']):.1f}" for p in moe_pts]
    k_start = moe_pts[0]["mean_k"] if moe_pts else 8.0
    k_end = moe_pts[-1]["mean_k"] if moe_pts else 7.59
    ent_end = moe_pts[-1]["entropy"] if moe_pts else 4.51

    r_grid = []
    for ktick in (7.0, 7.2, 7.4, 7.6, 7.8, 8.0):
        ty = rpy(ktick)
        r_grid.append(f'  <line x1="{rx0}" y1="{ty:.1f}" x2="{rx1}" y2="{ty:.1f}" class="grid"/>')
        r_grid.append(f'  <text x="{rx0 - 6}" y="{ty + 3.5:.1f}" text-anchor="end" class="sub">{ktick:.1f}</text>')
    for st_tick in (0, 100, 200, 300, 398):
        tx = rpx(st_tick)
        r_grid.append(f'  <text x="{tx:.1f}" y="{ry1 + 16}" text-anchor="middle" class="sub">{st_tick}</text>')

    body = f"""
  <text x="20" y="30" class="title"><tspan class="t-blue">Fig. 4.</tspan> Measured Stage-1 SFT Learning Curves on Tigress-33B-A5B v4 (398 Steps, 2.0 Epochs)</text>
  <text x="20" y="48" class="sub">Plotted directly from Thor logs (3,181 train rows, 74 unique held-out validation rows, differential LR 3e-5 / 5e-6)</text>

  <!-- Left panel -->
  <rect x="20" y="64" width="454" height="304" rx="12" class="panel"/>
  <text x="34" y="84" class="sec">A. TRAIN LOSS vs HELD-OUT VALIDATION LOSS</text>
  <rect x="32" y="92" width="432" height="244" rx="10" class="card" filter="url(#lift)"/>
  {"".join(l_grid)}
  <line x1="{lx0}" y1="{ly0}" x2="{lx0}" y2="{ly1}" class="axis"/>
  <line x1="{lx0}" y1="{ly1}" x2="{lx1}" y2="{ly1}" class="axis"/>
  <text x="{(lx0 + lx1)/2:.1f}" y="{ly1 + 29}" text-anchor="middle" class="sub">Epoch</text>

  <polyline fill="none" stroke="#93B8F4" stroke-width="1.2" opacity="0.65" points="{' '.join(raw_coords)}"/>
  <polyline fill="none" stroke="#1A5FC4" stroke-width="2.4" points="{' '.join(ma_coords)}"/>
  <polyline fill="none" stroke="#1B7A3A" stroke-width="2.4" points="{' '.join(eval_coords)}"/>
  {eval_dots}

  <circle cx="{bx:.1f}" cy="{by:.1f}" r="5.5" fill="none" stroke="#B91C1C" stroke-width="2.0"/>
  <line x1="{bx:.1f}" y1="{by - 6:.1f}" x2="{bx:.1f}" y2="{ly0 + 18:.1f}" stroke="#B91C1C" stroke-width="1.2" stroke-dasharray="3,2"/>
  <rect x="{bx + 8:.1f}" y="{ly0 + 4:.1f}" width="184" height="26" rx="6" class="c-red"/>
  <text x="{bx + 16:.1f}" y="{ly0 + 21:.1f}" class="monob t-red">Best val 1.3264 (step 175)</text>

  <line x1="36" y1="353" x2="56" y2="353" stroke="#1A5FC4" stroke-width="2.4"/>
  <text x="62" y="356" class="sub">Train MA</text>
  <line x1="126" y1="353" x2="146" y2="353" stroke="#93B8F4" stroke-width="1.5"/>
  <text x="152" y="356" class="sub">Train raw</text>
  <line x1="218" y1="353" x2="238" y2="353" stroke="#1B7A3A" stroke-width="2.4"/>
  <text x="244" y="356" class="sub">Held-out val (74 unique rows)</text>

  <!-- Right panel -->
  <rect x="488" y="64" width="452" height="304" rx="12" class="panel"/>
  <text x="502" y="84" class="sec">B. ADAPTIVE-k ACTIVE EXPERTS PER TOKEN (k in [4, 10])</text>
  <rect x="500" y="92" width="430" height="244" rx="10" class="card" filter="url(#lift)"/>
  {"".join(r_grid)}
  <line x1="{rx0}" y1="{ry0}" x2="{rx0}" y2="{ry1}" class="axis"/>
  <line x1="{rx0}" y1="{ry1}" x2="{rx1}" y2="{ry1}" class="axis"/>
  <text x="{(rx0 + rx1)/2:.1f}" y="{ry1 + 29}" text-anchor="middle" class="sub">Optimizer step</text>

  <polyline fill="none" stroke="#6B35C9" stroke-width="2.5" points="{' '.join(k_coords)}"/>

  <rect x="686" y="106" width="232" height="40" rx="8" class="c-purple"/>
  <text x="698" y="123" class="monob t-purple">mean_k: {k_start:.2f} -&gt; {k_end:.2f}</text>
  <text x="698" y="138" class="sub">final router entropy: {ent_end:.2f} nats</text>

  <line x1="504" y1="353" x2="524" y2="353" stroke="#6B35C9" stroke-width="2.5"/>
  <text x="530" y="356" class="sub">Mean active experts across 39 MoE layers (no router collapse)</text>
"""
    save_svg(
        "reasoning-sft-loss-and-moe-curves.svg",
        960,
        384,
        "Measured Stage-1 SFT training loss, held-out validation loss, and adaptive-k curves",
        body,
    )


def draw_grpo_and_merge() -> None:
    body = f"""
  <text x="20" y="30" class="title"><tspan class="t-blue">Fig. 5.</tspan> Stage-2 Verifiable GRPO Loop, Algebraic Merge, Selective NVFP4, and HF Publishing</text>
  <text x="20" y="48" class="sub">Left: deterministic execution rewards with in-place KL anchor. Right: exact BF16 merge, expert-only NVFP4, and Hub upload.</text>

  <!-- Panel A: GRPO -->
  <rect x="20" y="64" width="452" height="334" rx="12" class="panel"/>
  <text x="34" y="84" class="sec">A. VERIFIABLE GRPO LOOP (G = 4, KL BETA = 0.04)</text>

  <rect x="34" y="100" width="184" height="64" rx="10" class="c-blue" filter="url(#lift)"/>
  <text x="126" y="122" text-anchor="middle" class="head t-blue">1. Sample Group</text>
  <text x="126" y="139" text-anchor="middle" class="mono">o_1..o_4 ~ pi_old(.|q)</text>
  <text x="126" y="154" text-anchor="middle" class="sub">T = 0.7, max 640 tok</text>

  <line x1="218" y1="132" x2="262" y2="132" class="wire-blue" marker-end="url(#arr-blue)"/>

  <rect x="264" y="100" width="194" height="64" rx="10" class="c-amber" filter="url(#lift)"/>
  <text x="361" y="122" text-anchor="middle" class="head t-amber">2. Verify Execution</text>
  <text x="361" y="139" text-anchor="middle" class="mono">rustc + clippy + LL(1)</text>
  <text x="361" y="154" text-anchor="middle" class="sub">Exact scalar r_i in [0, 1]</text>

  <line x1="361" y1="164" x2="361" y2="198" class="wire-amber" marker-end="url(#arr-amber)"/>

  <rect x="264" y="200" width="194" height="64" rx="10" class="c-purple" filter="url(#lift)"/>
  <text x="361" y="222" text-anchor="middle" class="head t-purple">3. Group Advantage</text>
  <text x="361" y="239" text-anchor="middle" class="monob">A_i = (r_i - u) / (s + e)</text>
  <text x="361" y="254" text-anchor="middle" class="sub">Skip update when std == 0</text>

  <line x1="264" y1="232" x2="220" y2="232" class="wire-purple" marker-end="url(#arr-purple)"/>

  <rect x="34" y="200" width="184" height="64" rx="10" class="c-green" filter="url(#lift)"/>
  <text x="126" y="222" text-anchor="middle" class="head t-green">4. Clipped + KL Step</text>
  <text x="126" y="239" text-anchor="middle" class="mono">eps = 0.2, beta = 0.04</text>
  <text x="126" y="254" text-anchor="middle" class="sub">Ref via disable_adapter()</text>

  <line x1="126" y1="200" x2="126" y2="166" class="wire-green" marker-end="url(#arr-green)"/>

  <rect x="34" y="284" width="424" height="100" rx="10" class="card"/>
  <text x="48" y="304" class="head">In-place reference policy and held-out gating</text>
  <text x="48" y="324" class="body">1. disable_adapter() computes exact Stage-1 KL with zero extra RAM.</text>
  <text x="48" y="342" class="body">2. Evaluates greedy pass@1 on 6 disjoint held-out test tasks.</text>
  <text x="48" y="360" class="body">3. Keeps KL near 0.001-0.002 nats so chat and humor stay intact.</text>

  <!-- Panel B: Merge, NVFP4, Publish -->
  <rect x="488" y="64" width="452" height="334" rx="12" class="panel"/>
  <text x="502" y="84" class="sec">B. MERGE, SELECTIVE NVFP4, AND HUGGING FACE HUB</text>

  <rect x="504" y="100" width="420" height="72" rx="10" class="c-blue" filter="url(#lift)"/>
{badge(516, 119, "blue", "layers")}
  <text x="560" y="121" class="head t-blue">Step 1: Algebraic Merge (BF16)</text>
  <text x="560" y="139" class="mono">W_merged = W_0 + (alpha / r) B A</text>
  <text x="560" y="156" class="sub">Fold tigress_moe.pt + LoRA via merge_and_unload()</text>

  <line x1="714" y1="172" x2="714" y2="196" class="wire-purple" marker-end="url(#arr-purple)"/>

  <rect x="504" y="198" width="420" height="86" rx="10" class="c-purple" filter="url(#lift)"/>
{badge(516, 224, "purple", "memory")}
  <text x="560" y="219" class="head t-purple">Step 2: Selective NVFP4 (ModelOpt)</text>
  <text x="560" y="237" class="mono">BF16:  attn, shared mlp, router, vision, lm_head</text>
  <text x="560" y="253" class="mono">NVFP4: 128 routed experts (66 GiB -&gt; 22 GiB)</text>
  <text x="560" y="269" class="sub">Calibrated on 128 mixed v4 rows (agentic + chat)</text>

  <line x1="714" y1="284" x2="714" y2="308" class="wire-green" marker-end="url(#arr-green)"/>

  <rect x="504" y="310" width="420" height="74" rx="10" class="c-green" filter="url(#lift)"/>
{badge(516, 330, "green", "cloud")}
  <text x="560" y="331" class="head t-green">Step 3: Verify &amp; Publish to HF Hub</text>
  <text x="560" y="349" class="mono">vLLM boot check -&gt; README.md -&gt; hf upload</text>
  <text x="560" y="366" class="sub">Pin immutable release with hf repo tag create</text>
"""
    save_svg(
        "reasoning-grpo-and-merge-flow.svg",
        960,
        414,
        "Stage-2 verifiable GRPO loop, algebraic BF16 merge, selective NVFP4 quantization, and HF Hub publishing",
        body,
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    draw_pipeline()
    draw_lora_and_masking()
    draw_depth_upscaling()
    draw_sft_curves()
    draw_grpo_and_merge()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
