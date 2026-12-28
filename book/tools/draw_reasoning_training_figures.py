#!/usr/bin/env python3
"""Generate Material Design OS-book SVG figures and real training graphs for Chapter 36."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
FIG_DIR = HERE.parent / "src" / "figures"
METRICS_PATH = Path("/tmp/v4_sft_metrics.json")

COMMON_STYLE = """
  <style>
    text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "DejaVu Sans", Arial, sans-serif; fill: #1B1F27; }
    .frame { fill: #FFFFFF; stroke: #DCE0E7; stroke-width: 1.2; }
    .panel { fill: #F8FAFC; stroke: #CBD5E1; stroke-width: 1.1; }
    .card { fill: #FFFFFF; stroke: #CBD5E1; stroke-width: 1.1; }
    .title { font-size: 13.5px; font-weight: 700; }
    .sec-head { font-size: 10.8px; font-weight: 700; letter-spacing: 0.35px; fill: #475569; }
    .head { font-size: 11.2px; font-weight: 700; }
    .body { font-size: 10.2px; fill: #334155; }
    .sub { font-size: 9.4px; fill: #566070; }
    .mono { font-size: 9.4px; font-family: "SF Mono", "DejaVu Sans Mono", ui-monospace, Menlo, monospace; fill: #1E293B; }
    .monob { font-size: 9.4px; font-weight: 700; font-family: "SF Mono", "DejaVu Sans Mono", ui-monospace, Menlo, monospace; }
    .c-blue { fill: #E6EFFD; stroke: #93B8F4; stroke-width: 1.1; }
    .h-blue { fill: #CFE0FC; stroke: none; }
    .t-blue { fill: #1A5FC4; }
    .c-purple { fill: #EFE8FD; stroke: #C4A9F7; stroke-width: 1.1; }
    .h-purple { fill: #DDD0FA; stroke: none; }
    .t-purple { fill: #6B35C9; }
    .c-green { fill: #E2F4E7; stroke: #9AD5AA; stroke-width: 1.1; }
    .h-green { fill: #C5E9CF; stroke: none; }
    .t-green { fill: #1B7A3A; }
    .c-amber { fill: #FFF1D9; stroke: #F2C472; stroke-width: 1.1; }
    .h-amber { fill: #FCE0AD; stroke: none; }
    .t-amber { fill: #9A5600; }
    .c-red { fill: #FCE8E6; stroke: #F4A59D; stroke-width: 1.1; }
    .h-red { fill: #F8CFC8; stroke: none; }
    .t-red { fill: #B3261E; }
    .c-slate { fill: #EEF2F7; stroke: #CBD5E1; stroke-width: 1.0; }
    .wire { stroke: #475569; stroke-width: 1.5; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .wire-blue { stroke: #1A5FC4; stroke-width: 1.6; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .wire-purple { stroke: #6B35C9; stroke-width: 1.6; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .wire-green { stroke: #1B7A3A; stroke-width: 1.6; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .wire-amber { stroke: #9A5600; stroke-width: 1.6; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .axis { stroke: #94A3B8; stroke-width: 1.1; fill: none; }
    .grid { stroke: #E2E8F0; stroke-width: 0.9; stroke-dasharray: 3,3; fill: none; }
  </style>
  <defs>
    <filter id="lift" x="-6%" y="-10%" width="112%" height="124%">
      <feDropShadow dx="0" dy="1" stdDeviation="1.2" flood-color="#0F172A" flood-opacity="0.11"/>
      <feDropShadow dx="0" dy="2.2" stdDeviation="2.6" flood-color="#0F172A" flood-opacity="0.06"/>
    </filter>
    <marker id="arr-dark" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
    <marker id="arr-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1A5FC4"/>
    </marker>
    <marker id="arr-purple" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#6B35C9"/>
    </marker>
    <marker id="arr-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1B7A3A"/>
    </marker>
    <marker id="arr-amber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#9A5600"/>
    </marker>
  </defs>
"""


def write_svg(name: str, width: int, height: int, aria: str, body: str) -> None:
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{aria}">\n'
        f"{COMMON_STYLE}\n"
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" class="frame"/>\n'
        f"{body}\n"
        f"</svg>\n"
    )
    ET.fromstring(svg)
    out = FIG_DIR / name
    out.write_text(svg, encoding="utf-8")
    print(f"Wrote {out} ({len(svg):,} bytes)")


def draw_pipeline() -> None:
    body = """
  <text x="20" y="29" class="title"><tspan class="t-blue">Fig. 1.</tspan> End-to-End Reasoning Model Fine-Tuning Pipeline on Unified-Memory Edge Hardware</text>
  <text x="20" y="46" class="sub">Five deterministic stages from base 26B-A4B checkpoint to published 33B-A5B NVFP4 artifact on Jetson AGX Thor (128 GiB)</text>

  <!-- Stage 1 -->
  <rect x="20" y="68" width="166" height="194" rx="10" class="c-slate" filter="url(#lift)"/>
  <rect x="20" y="68" width="166" height="26" rx="10" fill="#DDE3EC"/>
  <text x="30" y="85" class="head">1. Base Checkpoint</text>
  <text x="30" y="112" class="monob">Gemma 4 26B-A4B</text>
  <text x="30" y="130" class="body">30 decoder layers</text>
  <text x="30" y="146" class="body">128 routed experts</text>
  <text x="30" y="162" class="body">k = 8 active / token</text>
  <text x="30" y="178" class="body">1 shared dense MLP</text>
  <rect x="30" y="196" width="146" height="52" rx="7" class="card"/>
  <text x="38" y="213" class="sub">Input precision:</text>
  <text x="38" y="229" class="mono">BF16 (~52 GB)</text>
  <text x="38" y="243" class="sub">Vision tower frozen</text>

  <path d="M 186 165 L 208 165" class="wire-blue" marker-end="url(#arr-blue)"/>

  <!-- Stage 2 -->
  <rect x="210" y="68" width="166" height="194" rx="10" class="c-blue" filter="url(#lift)"/>
  <rect x="210" y="68" width="166" height="26" rx="10" class="h-blue"/>
  <text x="220" y="85" class="head t-blue">2. Depth Up-Scaling</text>
  <text x="220" y="112" class="monob t-blue">30L -&gt; 39L (33.2B)</text>
  <text x="220" y="130" class="body">+9 cloned layers</text>
  <text x="220" y="146" class="body">top_k_experts = 10</text>
  <text x="220" y="162" class="body">Zero post-norm gates</text>
  <text x="220" y="178" class="body">Exact identity step 0</text>
  <rect x="220" y="196" width="146" height="52" rx="7" class="card"/>
  <text x="228" y="213" class="sub">Output artifact:</text>
  <text x="228" y="229" class="mono">init-bf16 (66 GB)</text>
  <text x="228" y="243" class="sub">Streamed shard load</text>

  <path d="M 376 165 L 398 165" class="wire-purple" marker-end="url(#arr-purple)"/>

  <!-- Stage 3 -->
  <rect x="400" y="68" width="166" height="194" rx="10" class="c-purple" filter="url(#lift)"/>
  <rect x="400" y="68" width="166" height="26" rx="10" class="h-purple"/>
  <text x="410" y="85" class="head t-purple">3. Stage-1 SFT</text>
  <text x="410" y="112" class="monob t-purple">LoRA + Adaptive-k</text>
  <text x="410" y="130" class="body">81% agentic + books</text>
  <text x="410" y="146" class="body">19% chat/humor mix</text>
  <text x="410" y="162" class="body">Diff LR: 3e-5 / 5e-6</text>
  <text x="410" y="178" class="body">Assistant-only loss</text>
  <rect x="410" y="196" width="146" height="52" rx="7" class="card"/>
  <text x="418" y="213" class="sub">Best val selection:</text>
  <text x="418" y="229" class="mono">step 175 (1.3264)</text>
  <text x="418" y="243" class="sub">Merged -&gt; BF16</text>

  <path d="M 566 165 L 588 165" class="wire-amber" marker-end="url(#arr-amber)"/>

  <!-- Stage 4 -->
  <rect x="590" y="68" width="166" height="194" rx="10" class="c-amber" filter="url(#lift)"/>
  <rect x="590" y="68" width="166" height="26" rx="10" class="h-amber"/>
  <text x="600" y="85" class="head t-amber">4. Stage-2 GRPO</text>
  <text x="600" y="112" class="monob t-amber">Execution RLVR</text>
  <text x="600" y="130" class="body">G = 4 rollouts / task</text>
  <text x="600" y="146" class="body">rustc / clippy checks</text>
  <text x="600" y="162" class="body">KL anchor beta=0.04</text>
  <text x="600" y="178" class="body">6 held-out test tasks</text>
  <rect x="600" y="196" width="146" height="52" rx="7" class="card"/>
  <text x="608" y="213" class="sub">Reference policy:</text>
  <text x="608" y="229" class="mono">disable_adapter()</text>
  <text x="608" y="243" class="sub">Zero duplicate RAM</text>

  <path d="M 756 165 L 778 165" class="wire-green" marker-end="url(#arr-green)"/>

  <!-- Stage 5 -->
  <rect x="780" y="68" width="160" height="194" rx="10" class="c-green" filter="url(#lift)"/>
  <rect x="780" y="68" width="160" height="26" rx="10" class="h-green"/>
  <text x="790" y="85" class="head t-green">5. Merge &amp; Publish</text>
  <text x="790" y="112" class="monob t-green">NVFP4 + HF Hub</text>
  <text x="790" y="130" class="body">merge_and_unload()</text>
  <text x="790" y="146" class="body">Selective NVFP4</text>
  <text x="790" y="162" class="body">v4 mix calibration</text>
  <text x="790" y="178" class="body">vLLM smoke test</text>
  <rect x="790" y="196" width="140" height="52" rx="7" class="card"/>
  <text x="798" y="213" class="sub">Published artifact:</text>
  <text x="798" y="229" class="mono">~22 GiB NVFP4</text>
  <text x="798" y="243" class="sub">HF repo + model card</text>

  <!-- Bottom memory envelope bar -->
  <rect x="20" y="278" width="920" height="44" rx="9" class="panel"/>
  <text x="34" y="297" class="head">Unified-Memory Operating Envelope (Jetson AGX Thor, 122 GiB usable RAM, 0 B swap)</text>
  <text x="34" y="313" class="mono">Stop vLLM (~90 GiB) -&gt; Stream BF16 shards (66.3 GiB) -&gt; paged_adamw_8bit + grad checkpointing (~114 GiB peak) -&gt; Export NVFP4</text>
"""
    write_svg(
        "reasoning-training-pipeline.svg",
        960,
        338,
        "End-to-End 5-Stage Reasoning Model Fine-Tuning Pipeline on Jetson AGX Thor",
        body,
    )


def draw_lora_and_masking() -> None:
    body = """
  <text x="20" y="29" class="title"><tspan class="t-blue">Fig. 2.</tspan> Low-Rank Adaptation (LoRA) Decomposition and Assistant-Only Loss Masking</text>
  <text x="20" y="46" class="sub">Left: factorized weight update with differential learning rates. Right: token-level cross-entropy masking across Gemma 4 turns.</text>

  <!-- Panel A: LoRA -->
  <rect x="18" y="60" width="446" height="312" rx="12" class="panel"/>
  <text x="32" y="80" class="sec-head">A. LOW-RANK ADAPTATION (W' = W0 + (alpha / r) * B * A)</text>

  <!-- Input x -->
  <rect x="166" y="318" width="150" height="36" rx="8" class="card" filter="url(#lift)"/>
  <text x="241" y="334" text-anchor="middle" class="head">Input Vector x</text>
  <text x="241" y="348" text-anchor="middle" class="mono">x in R^(d_in)</text>

  <!-- Frozen W0 branch -->
  <rect x="38" y="164" width="160" height="104" rx="10" class="c-slate" filter="url(#lift)"/>
  <rect x="38" y="164" width="160" height="24" rx="10" fill="#DDE3EC"/>
  <text x="118" y="180" text-anchor="middle" class="head">Frozen Base W0</text>
  <text x="118" y="205" text-anchor="middle" class="mono">d_out x d_in</text>
  <text x="118" y="222" text-anchor="middle" class="body">BF16, requires_grad=False</text>
  <text x="118" y="239" text-anchor="middle" class="sub">Preserves base knowledge</text>
  <text x="118" y="255" text-anchor="middle" class="sub">Zero optimizer state</text>

  <!-- LoRA A and B branch -->
  <rect x="266" y="232" width="176" height="52" rx="8" class="c-purple" filter="url(#lift)"/>
  <text x="354" y="250" text-anchor="middle" class="head t-purple">Trainable A (Kaiming)</text>
  <text x="354" y="266" text-anchor="middle" class="mono">r x d_in (r = 32)</text>
  <text x="354" y="279" text-anchor="middle" class="sub">Down-projects to rank r</text>

  <rect x="266" y="152" width="176" height="54" rx="8" class="c-purple" filter="url(#lift)"/>
  <text x="354" y="170" text-anchor="middle" class="head t-purple">Trainable B (Zero Init)</text>
  <text x="354" y="186" text-anchor="middle" class="mono">d_out x r (r = 32)</text>
  <text x="354" y="199" text-anchor="middle" class="sub">Scale factor: alpha / r = 1.0</text>

  <!-- Sum node -->
  <circle cx="241" cy="116" r="18" class="c-blue" filter="url(#lift)"/>
  <text x="241" y="121" text-anchor="middle" class="title t-blue">+</text>
  <text x="348" y="112" text-anchor="middle" class="monob t-blue">h = W0 x + (alpha/r) B A x</text>
  <text x="348" y="128" text-anchor="middle" class="sub">Step 0: B = 0 =&gt; h = W0 x exactly</text>

  <!-- Wires in Panel A -->
  <path d="M 200 318 L 118 318 L 118 268" class="wire" marker-end="url(#arr-dark)"/>
  <path d="M 282 318 L 354 318 L 354 284" class="wire-purple" marker-end="url(#arr-purple)"/>
  <path d="M 354 232 L 354 206" class="wire-purple" marker-end="url(#arr-purple)"/>
  <path d="M 118 164 L 118 116 L 223 116" class="wire" marker-end="url(#arr-dark)"/>
  <path d="M 354 152 L 354 136 L 259 116" class="wire-purple" marker-end="url(#arr-purple)"/>

  <!-- Panel B: Assistant-Only Loss Masking -->
  <rect x="480" y="60" width="462" height="312" rx="12" class="panel"/>
  <text x="494" y="80" class="sec-head">B. ASSISTANT-ONLY LOSS MASKING (GEMMA 4 WIRE FORMAT)</text>

  <!-- Row 1: System -->
  <rect x="494" y="96" width="290" height="34" rx="7" class="c-slate"/>
  <text x="504" y="111" class="monob">&lt;|turn&gt;system ... &lt;turn|&gt;</text>
  <text x="504" y="124" class="sub">Role instructions or empty in chat replay</text>
  <rect x="794" y="96" width="134" height="34" rx="7" class="c-red"/>
  <text x="861" y="111" text-anchor="middle" class="monob t-red">label = -100</text>
  <text x="861" y="124" text-anchor="middle" class="sub">Loss ignored</text>

  <!-- Row 2: User -->
  <rect x="494" y="138" width="290" height="34" rx="7" class="c-slate"/>
  <text x="504" y="153" class="monob">&lt;|turn&gt;user ... &lt;turn|&gt;</text>
  <text x="504" y="166" class="sub">User prompt, code snippet, or meme text</text>
  <rect x="794" y="138" width="134" height="34" rx="7" class="c-red"/>
  <text x="861" y="153" text-anchor="middle" class="monob t-red">label = -100</text>
  <text x="861" y="166" text-anchor="middle" class="sub">Loss ignored</text>

  <!-- Row 3: Model thought -->
  <rect x="494" y="180" width="290" height="38" rx="7" class="c-blue" filter="url(#lift)"/>
  <text x="504" y="196" class="monob t-blue">&lt;|turn&gt;model &lt;|channel&gt;thought ... &lt;channel|&gt;</text>
  <text x="504" y="211" class="sub">Reasoning trace (GrammarPhase.THOUGHT)</text>
  <rect x="794" y="180" width="134" height="38" rx="7" class="c-green"/>
  <text x="861" y="196" text-anchor="middle" class="monob t-green">label = tok_id</text>
  <text x="861" y="211" text-anchor="middle" class="sub">Active NLL loss</text>

  <!-- Row 4: Model output -->
  <rect x="494" y="226" width="290" height="38" rx="7" class="c-purple" filter="url(#lift)"/>
  <text x="504" y="242" class="monob t-purple">&lt;calls&gt;...&lt;/calls&gt; OR plain chat &lt;turn|&gt;</text>
  <text x="504" y="257" class="sub">Tool call (CALLS) or direct reply (FINISH)</text>
  <rect x="794" y="226" width="134" height="38" rx="7" class="c-green"/>
  <text x="861" y="242" text-anchor="middle" class="monob t-green">label = tok_id</text>
  <text x="861" y="257" text-anchor="middle" class="sub">Active NLL loss</text>

  <!-- Row 5: Tool response -->
  <rect x="494" y="272" width="290" height="34" rx="7" class="c-slate"/>
  <text x="504" y="287" class="monob">&lt;|tool_response&gt; ... &lt;tool_response|&gt;</text>
  <text x="504" y="300" class="sub">External compiler or shell stdout</text>
  <rect x="794" y="272" width="134" height="34" rx="7" class="c-red"/>
  <text x="861" y="287" text-anchor="middle" class="monob t-red">label = -100</text>
  <text x="861" y="300" text-anchor="middle" class="sub">Loss ignored</text>

  <!-- Explanation footer -->
  <rect x="494" y="316" width="434" height="44" rx="8" class="c-amber"/>
  <text x="504" y="333" class="head t-amber">Why you mask non-model spans:</text>
  <text x="504" y="349" class="body">Prevents gradient budget from memorizing user questions or tool stdout.</text>
"""
    write_svg(
        "reasoning-lora-and-masking.svg",
        960,
        388,
        "LoRA Matrix Decomposition and Assistant-Only Loss Masking",
        body,
    )


def draw_depth_upscaling() -> None:
    body = """
  <text x="20" y="29" class="title"><tspan class="t-blue">Fig. 3.</tspan> Function-Preserving Depth Up-Scaling (30L -&gt; 39L) via Gemma 4 RMSNorm Residual Gates</text>
  <text x="20" y="46" class="sub">Cloning 9 reasoning layers and zero-initializing post-sublayer RMSNorm weights preserves exact step-0 logits while enabling immediate gradients</text>

  <!-- Left: Layer Insertion Map -->
  <rect x="18" y="60" width="414" height="296" rx="12" class="panel"/>
  <text x="32" y="80" class="sec-head">A. LAYER CLONING MAP (30 BASE -&gt; 39 UPSCALED)</text>

  <rect x="32" y="94" width="386" height="38" rx="8" class="c-slate"/>
  <text x="44" y="110" class="head">Block 0 (L0..L5) — Untouched Early Layers</text>
  <text x="44" y="124" class="mono">6 layers copied 1:1 from base L0..L5 (full attn at L5)</text>

  <rect x="32" y="140" width="386" height="42" rx="8" class="c-blue" filter="url(#lift)"/>
  <text x="44" y="156" class="head t-blue">Block 1 (L6..L13) — +2 Sliding Layers</text>
  <text x="44" y="172" class="mono">New L9 &lt;- L8, New L12 &lt;- L10 (zeroed post-norms)</text>

  <rect x="32" y="190" width="386" height="42" rx="8" class="c-blue" filter="url(#lift)"/>
  <text x="44" y="206" class="head t-blue">Block 2 (L14..L21) — +2 Sliding Layers</text>
  <text x="44" y="222" class="mono">New L17 &lt;- L14, New L20 &lt;- L16 (zeroed post-norms)</text>

  <rect x="32" y="240" width="386" height="46" rx="8" class="c-purple" filter="url(#lift)"/>
  <text x="44" y="256" class="head t-purple">Block 3 (L22..L30) — +1 Full + 2 Sliding Layers</text>
  <text x="44" y="272" class="mono">New L25[Full] &lt;- L17, L27 &lt;- L21, L29 &lt;- L22</text>

  <rect x="32" y="294" width="386" height="46" rx="8" class="c-blue" filter="url(#lift)"/>
  <text x="44" y="310" class="head t-blue">Block 4 (L31..L38) — +2 Sliding Layers</text>
  <text x="44" y="326" class="mono">New L34 &lt;- L26, New L37 &lt;- L28 | Full attn at L38</text>

  <!-- Right: Identity Gate Inside Expanded Layer -->
  <rect x="448" y="60" width="494" height="296" rx="12" class="panel"/>
  <text x="462" y="80" class="sec-head">B. IDENTITY INITIALIZATION INSIDE EACH NEW LAYER</text>

  <!-- Residual highway -->
  <rect x="466" y="102" width="110" height="44" rx="8" class="card" filter="url(#lift)"/>
  <text x="521" y="121" text-anchor="middle" class="head">Input h_in</text>
  <text x="521" y="136" text-anchor="middle" class="mono">[B, S, 2816]</text>

  <path d="M 576 124 L 800 124" class="wire-green" marker-end="url(#arr-green)"/>
  <text x="688" y="114" text-anchor="middle" class="monob t-green">Skip connection (unchanged)</text>

  <!-- Output node -->
  <rect x="802" y="102" width="124" height="44" rx="8" class="c-green" filter="url(#lift)"/>
  <text x="864" y="121" text-anchor="middle" class="head t-green">h_out = h_in</text>
  <text x="864" y="136" text-anchor="middle" class="mono">at step t = 0</text>

  <!-- Sublayer branch -->
  <path d="M 521 146 L 521 182 L 548 182" class="wire"/>
  <rect x="550" y="160" width="144" height="46" rx="8" class="c-blue" filter="url(#lift)"/>
  <text x="622" y="178" text-anchor="middle" class="head t-blue">Cloned Sublayer</text>
  <text x="622" y="194" text-anchor="middle" class="mono">Attn or Shared+MoE</text>

  <path d="M 694 183 L 722 183" class="wire" marker-end="url(#arr-dark)"/>

  <rect x="724" y="156" width="198" height="54" rx="8" class="c-amber" filter="url(#lift)"/>
  <text x="823" y="174" text-anchor="middle" class="head t-amber">Post-Sublayer RMSNorm</text>
  <text x="823" y="190" text-anchor="middle" class="mono">y = RMS(u) * w, w = 0</text>
  <text x="823" y="203" text-anchor="middle" class="sub">Gemma4RMSNorm uses * w (not 1+w)</text>

  <path d="M 864 156 L 864 146" class="wire-amber" marker-end="url(#arr-amber)"/>

  <!-- Gradient proof card -->
  <rect x="466" y="232" width="458" height="108" rx="10" class="card"/>
  <text x="480" y="252" class="head">Why zeroing RMSNorm weight avoids a dead saddle point:</text>
  <text x="480" y="272" class="mono">Forward at t=0:   h_out = h_in + RMS(u) * 0 = h_in</text>
  <text x="480" y="290" class="mono">Backward at t=0:  dL / dw = (dL / dh_out) * RMS(u) != 0</text>
  <text x="480" y="310" class="body">Because RMS(u) is non-zero from the cloned sublayer, w receives a</text>
  <text x="480" y="325" class="body">clean non-zero gradient on step 1 and opens the new layer smoothly.</text>
"""
    write_svg(
        "reasoning-depth-upscaling.svg",
        960,
        372,
        "Function-Preserving Depth Up-Scaling from 30 to 39 Layers",
        body,
    )


def draw_sft_curves() -> None:
    raw: dict[str, Any] = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    train_pts: list[dict[str, float]] = raw["train_sample"]
    eval_pts: list[dict[str, float]] = [
        p for i, p in enumerate(raw["eval_pts"]) if not (i > 0 and p["epoch"] == raw["eval_pts"][i - 1]["epoch"])
    ]
    moe_pts: list[dict[str, float]] = raw["moe_sample"]

    # Left chart box: x in [62, 460], y in [88, 300]
    lx0, lx1, ly0, ly1 = 64.0, 456.0, 92.0, 296.0
    max_ep = 2.0
    y_min, y_max = 0.5, 1.7

    def lpx(ep: float) -> float:
        return lx0 + (ep / max_ep) * (lx1 - lx0)

    def lpy(val: float) -> float:
        clamped = max(y_min, min(y_max, val))
        return ly1 - ((clamped - y_min) / (y_max - y_min)) * (ly1 - ly0)

    # Moving average over train_sample (window=5 -> ~50 steps smoothing)
    ma_coords: list[str] = []
    raw_coords: list[str] = []
    for idx, pt in enumerate(train_pts):
        raw_coords.append(f"{lpx(pt['epoch']):.1f},{lpy(pt['loss']):.1f}")
        s = max(0, idx - 4)
        avg = sum(train_pts[k]["loss"] for k in range(s, idx + 1)) / (idx - s + 1)
        ma_coords.append(f"{lpx(pt['epoch']):.1f},{lpy(avg):.1f}")

    eval_coords = [f"{lpx(p['epoch']):.1f},{lpy(p['eval_loss']):.1f}" for p in eval_pts]
    best_eval = min(eval_pts, key=lambda p: p["eval_loss"])
    bx, by = lpx(best_eval["epoch"]), lpy(best_eval["eval_loss"])

    # Gridlines for left chart
    l_grid = []
    for tick in (0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
        ty = lpy(tick)
        l_grid.append(f'  <line x1="{lx0}" y1="{ty:.1f}" x2="{lx1}" y2="{ty:.1f}" class="grid"/>')
        l_grid.append(f'  <text x="{lx0 - 6}" y="{ty + 3.5:.1f}" text-anchor="end" class="sub">{tick:.1f}</text>')
    for ep_tick in (0.0, 0.5, 1.0, 1.5, 2.0):
        tx = lpx(ep_tick)
        l_grid.append(f'  <text x="{tx:.1f}" y="{ly1 + 16}" text-anchor="middle" class="sub">{ep_tick:.1f}</text>')

    eval_dots = "\n".join(
        f'  <circle cx="{lpx(p["epoch"]):.1f}" cy="{lpy(p["eval_loss"]):.1f}" r="3.1" fill="#1B7A3A"/>'
        for p in eval_pts
    )

    # Right chart box: x in [536, 928], y in [92, 296] -> mean_k in [6.8, 8.2]
    rx0, rx1, ry0, ry1 = 536.0, 928.0, 92.0, 296.0
    max_step = max((p["step"] for p in moe_pts), default=398)
    k_min_y, k_max_y = 6.8, 8.2

    def rpx(step: float) -> float:
        return rx0 + (step / max_step) * (rx1 - rx0)

    def rpy(val: float) -> float:
        clamped = max(k_min_y, min(k_max_y, val))
        return ry1 - ((clamped - k_min_y) / (k_max_y - k_min_y)) * (ry1 - ry0)

    k_coords = [f"{rpx(p['step']):.1f},{rpy(p['mean_k']):.1f}" for p in moe_pts]
    r_grid = []
    for ktick in (7.0, 7.2, 7.4, 7.6, 7.8, 8.0):
        ty = rpy(ktick)
        r_grid.append(f'  <line x1="{rx0}" y1="{ty:.1f}" x2="{rx1}" y2="{ty:.1f}" class="grid"/>')
        r_grid.append(f'  <text x="{rx0 - 6}" y="{ty + 3.5:.1f}" text-anchor="end" class="sub">{ktick:.1f}</text>')
    for st_tick in (0, 100, 200, 300, 398):
        tx = rpx(st_tick)
        r_grid.append(f'  <text x="{tx:.1f}" y="{ry1 + 16}" text-anchor="middle" class="sub">{st_tick}</text>')

    k_start = moe_pts[0]["mean_k"] if moe_pts else 8.0
    k_end = moe_pts[-1]["mean_k"] if moe_pts else 7.4
    ent_end = moe_pts[-1]["entropy"] if moe_pts else 4.5

    body = f"""
  <text x="20" y="29" class="title"><tspan class="t-blue">Fig. 4.</tspan> Measured Stage-1 SFT Learning Curves on Tigress-33B-A5B v4 (398 Steps, 2.0 Epochs)</text>
  <text x="20" y="46" class="sub">Plotted directly from Thor training logs (train_balanced_v4.jsonl: 3,181 train rows, 74 unique held-out validation rows, differential LR 3e-5 / 5e-6)</text>

  <!-- Left panel -->
  <rect x="18" y="60" width="456" height="292" rx="12" class="panel"/>
  <text x="32" y="80" class="sec-head">A. TRAIN LOSS vs HELD-OUT VALIDATION LOSS</text>
  {"".join(l_grid)}
  <line x1="{lx0}" y1="{ly0}" x2="{lx0}" y2="{ly1}" class="axis"/>
  <line x1="{lx0}" y1="{ly1}" x2="{lx1}" y2="{ly1}" class="axis"/>
  <text x="{(lx0 + lx1)/2:.1f}" y="{ly1 + 32}" text-anchor="middle" class="sub">Epoch</text>

  <polyline fill="none" stroke="#93B8F4" stroke-width="1.2" opacity="0.6" points="{' '.join(raw_coords)}"/>
  <polyline fill="none" stroke="#1A5FC4" stroke-width="2.3" points="{' '.join(ma_coords)}"/>
  <polyline fill="none" stroke="#1B7A3A" stroke-width="2.3" points="{' '.join(eval_coords)}"/>
  {eval_dots}

  <!-- Best val callout -->
  <circle cx="{bx:.1f}" cy="{by:.1f}" r="5.5" fill="none" stroke="#B3261E" stroke-width="2.0"/>
  <line x1="{bx:.1f}" y1="{by - 6:.1f}" x2="{bx + 20:.1f}" y2="{by - 32:.1f}" stroke="#B3261E" stroke-width="1.2"/>
  <rect x="{bx + 18:.1f}" y="{by - 56:.1f}" width="166" height="32" rx="6" class="c-red"/>
  <text x="{bx + 26:.1f}" y="{by - 42:.1f}" class="monob t-red">Best Val: 1.3264</text>
  <text x="{bx + 26:.1f}" y="{by - 29:.1f}" class="sub">Step 175 (epoch 0.88)</text>

  <!-- Legend Left -->
  <line x1="34" y1="338" x2="54" y2="338" stroke="#1A5FC4" stroke-width="2.3"/>
  <text x="60" y="341" class="sub">Train MA</text>
  <line x1="122" y1="338" x2="142" y2="338" stroke="#93B8F4" stroke-width="1.4"/>
  <text x="148" y="341" class="sub">Train raw</text>
  <line x1="214" y1="338" x2="234" y2="338" stroke="#1B7A3A" stroke-width="2.3"/>
  <text x="240" y="341" class="sub">Held-out val (74 unique rows)</text>

  <!-- Right panel -->
  <rect x="488" y="60" width="454" height="292" rx="12" class="panel"/>
  <text x="502" y="80" class="sec-head">B. ADAPTIVE-k ACTIVE EXPERTS PER TOKEN (k in [4, 10])</text>
  {"".join(r_grid)}
  <line x1="{rx0}" y1="{ry0}" x2="{rx0}" y2="{ry1}" class="axis"/>
  <line x1="{rx0}" y1="{ry1}" x2="{rx1}" y2="{ry1}" class="axis"/>
  <text x="{(rx0 + rx1)/2:.1f}" y="{ry1 + 32}" text-anchor="middle" class="sub">Optimizer Step</text>

  <polyline fill="none" stroke="#6B35C9" stroke-width="2.4" points="{' '.join(k_coords)}"/>

  <!-- Callout card right -->
  <rect x="650" y="106" width="262" height="58" rx="8" class="c-purple" filter="url(#lift)"/>
  <text x="662" y="124" class="head t-purple">Smooth Compute-Gate Convergence</text>
  <text x="662" y="140" class="mono">mean_k: {k_start:.2f} -&gt; {k_end:.2f} experts/token</text>
  <text x="662" y="155" class="mono">final router entropy: {ent_end:.2f} nats (healthy)</text>

  <!-- Legend Right -->
  <line x1="504" y1="338" x2="524" y2="338" stroke="#6B35C9" stroke-width="2.4"/>
  <text x="530" y="341" class="sub">Mean active experts k across all 39 MoE layers (no router collapse)</text>
"""
    write_svg(
        "reasoning-sft-loss-and-moe-curves.svg",
        960,
        366,
        "Measured Stage-1 SFT Training Loss, Validation Loss, and Adaptive-k Curves",
        body,
    )


def draw_grpo_and_merge() -> None:
    body = """
  <text x="20" y="29" class="title"><tspan class="t-blue">Fig. 5.</tspan> Deterministic Verifiable GRPO Loop, Adapter Merge, Selective NVFP4, and HF Publishing</text>
  <text x="20" y="46" class="sub">Left: execution-verified RL without a learned reward model. Right: algebraic merge and selective quantization for vLLM deployment.</text>

  <!-- Panel A: GRPO -->
  <rect x="18" y="60" width="454" height="314" rx="12" class="panel"/>
  <text x="32" y="80" class="sec-head">A. VERIFIABLE GRPO (GROUP SIZE G = 4, KL BETA = 0.04)</text>

  <rect x="34" y="96" width="176" height="54" rx="8" class="c-blue" filter="url(#lift)"/>
  <text x="122" y="114" text-anchor="middle" class="head t-blue">1. Sample Group</text>
  <text x="122" y="130" text-anchor="middle" class="mono">o_1..o_4 ~ pi_old(.|q)</text>
  <text x="122" y="143" text-anchor="middle" class="sub">T = 0.7, max 640 tok</text>

  <path d="M 210 123 L 240 123" class="wire-blue" marker-end="url(#arr-blue)"/>

  <rect x="242" y="96" width="214" height="54" rx="8" class="c-amber" filter="url(#lift)"/>
  <text x="349" y="114" text-anchor="middle" class="head t-amber">2. Deterministic Verifier</text>
  <text x="349" y="130" text-anchor="middle" class="mono">cargo test + clippy + LL(1)</text>
  <text x="349" y="143" text-anchor="middle" class="sub">Returns exact r_i in [0, 1]</text>

  <path d="M 349 150 L 349 178" class="wire-amber" marker-end="url(#arr-amber)"/>

  <rect x="242" y="180" width="214" height="58" rx="8" class="c-purple" filter="url(#lift)"/>
  <text x="349" y="198" text-anchor="middle" class="head t-purple">3. Group Advantage</text>
  <text x="349" y="215" text-anchor="middle" class="monob">A_i = (r_i - mean) / (std + e)</text>
  <text x="349" y="229" text-anchor="middle" class="sub">Skip update if std == 0</text>

  <path d="M 242 209 L 212 209" class="wire-purple" marker-end="url(#arr-purple)"/>

  <rect x="34" y="180" width="176" height="58" rx="8" class="c-green" filter="url(#lift)"/>
  <text x="122" y="198" text-anchor="middle" class="head t-green">4. Clipped + KL Step</text>
  <text x="122" y="215" text-anchor="middle" class="mono">eps=0.2, beta=0.04</text>
  <text x="122" y="229" text-anchor="middle" class="sub">Ref via disable_adapter()</text>

  <path d="M 122 180 L 122 150" class="wire-green" marker-end="url(#arr-green)"/>

  <rect x="34" y="256" width="422" height="102" rx="9" class="card"/>
  <text x="46" y="275" class="head">Why KL anchoring preserves conversational soul:</text>
  <text x="46" y="294" class="body">Without a KL penalty against pi_ref (the Stage-1 SFT model), RL</text>
  <text x="46" y="309" class="body">reward hacking collapses style into rigid tool-only templates.</text>
  <text x="46" y="326" class="body">Setting beta = 0.04 and checking pass@1 on 6 held-out tasks</text>
  <text x="46" y="341" class="body">keeps coding gains while retaining the v4 chat/humor replay.</text>

  <!-- Panel B: Merge, Quantize, Publish -->
  <rect x="488" y="60" width="454" height="314" rx="12" class="panel"/>
  <text x="502" y="80" class="sec-head">B. MERGE, SELECTIVE NVFP4, AND HUGGING FACE PUBLISH</text>

  <rect x="504" y="96" width="422" height="54" rx="8" class="c-blue" filter="url(#lift)"/>
  <text x="516" y="114" class="head t-blue">Step 1: Algebraic Merge (BF16)</text>
  <text x="516" y="130" class="mono">W_merged = W_base + (alpha/r) B A   via merge_and_unload()</text>
  <text x="516" y="143" class="sub">Also fold tigress_moe.pt weights before unloading PEFT wrapper</text>

  <path d="M 715 150 L 715 170" class="wire-blue" marker-end="url(#arr-blue)"/>

  <rect x="504" y="172" width="422" height="84" rx="8" class="c-purple" filter="url(#lift)"/>
  <text x="516" y="190" class="head t-purple">Step 2: Selective NVFP4 Quantization (ModelOpt)</text>
  <text x="516" y="207" class="mono">Keep BF16:  self_attn, shared mlp, router, vision_tower, lm_head</text>
  <text x="516" y="223" class="mono">Quantize:   128 routed MoE experts -&gt; NVFP4 (~66 GB -&gt; ~22 GB)</text>
  <text x="516" y="239" class="sub">Calibrate on 128 mixed v4 samples (agentic + chat/humor replay)</text>

  <path d="M 715 256 L 715 276" class="wire-green" marker-end="url(#arr-green)"/>

  <rect x="504" y="278" width="422" height="80" rx="8" class="c-green" filter="url(#lift)"/>
  <text x="516" y="296" class="head t-green">Step 3: Verify &amp; Publish to Hugging Face Hub</text>
  <text x="516" y="313" class="mono">1. Verify config.json, processor_config.json, tokenizer, vLLM boot</text>
  <text x="516" y="329" class="mono">2. Write README.md model card (dataset, evals, license, recipe)</text>
  <text x="516" y="345" class="mono">3. hf upload &lt;user&gt;/&lt;repo&gt; ./merged-nvfp4 --commit-message ...</text>
"""
    write_svg(
        "reasoning-grpo-and-merge-flow.svg",
        960,
        390,
        "Verifiable GRPO Loop, Adapter Merge, Selective NVFP4 Quantization, and Hugging Face Publishing",
        body,
    )


def main() -> int:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    draw_pipeline()
    draw_lora_and_masking()
    draw_depth_upscaling()
    draw_sft_curves()
    draw_grpo_and_merge()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
