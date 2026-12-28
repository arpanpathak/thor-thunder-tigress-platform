#!/usr/bin/env python3
"""Generate Google Material Design 3 SVG figures and measured training charts for Chapter 36.

Matches the visual language of sovereign-multi-engine.svg and tigress-v2-training-convergence.svg:
- Subtle cool dot-grid Material 3 canvas (#F4F7FC)
- Pure white (#FFFFFF) elevated cards with colored top accent bars, tinted borders, and soft pill headers
- Multi-panel Epoch-1/Epoch-2 training telemetry charts (loss + val loss, gradient L2 norm, adaptive-k, cosine LR)
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "src" / "figures"
METRICS_PATH = Path("/tmp/v4_sft_metrics.json")

# Material Design 3 accent palette (top_bar, border, pill_bg, text_color)
PALETTE: dict[str, tuple[str, str, str, str]] = {
    "blue": ("#1A73E8", "#93C5FD", "#EFF6FF", "#1D4ED8"),
    "green": ("#15803D", "#86EFAC", "#F0FDF4", "#15803D"),
    "purple": ("#7C3AED", "#C4B5FD", "#F5F3FF", "#6D28D9"),
    "teal": ("#0F766E", "#5EEAD4", "#F0FDFA", "#0F766E"),
    "amber": ("#D97706", "#FCD34D", "#FFFBEB", "#B45309"),
    "cyan": ("#0284C7", "#7DD3FC", "#F0F9FF", "#0369A1"),
    "red": ("#DC2626", "#FCA5A5", "#FEF2F2", "#B91C1C"),
    "slate": ("#475569", "#CBD5E1", "#F1F5F9", "#334155"),
}

M3_HEAD = """  <style>
    text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Inter", "DejaVu Sans", Arial, sans-serif; fill: #0F172A; }
    .kicker { font-size: 10.5px; font-weight: 700; letter-spacing: 0.9px; fill: #1A73E8; }
    .h1 { font-size: 18px; font-weight: 800; fill: #0F172A; }
    .lede { font-size: 11.5px; fill: #475569; }
    .sec { font-size: 10.5px; font-weight: 700; letter-spacing: 0.6px; fill: #475569; }
    .pill-title { font-size: 12px; font-weight: 700; }
    .head { font-size: 12px; font-weight: 700; fill: #0F172A; }
    .body { font-size: 10.6px; fill: #334155; }
    .sub { font-size: 9.8px; fill: #64748B; }
    .mono { font-size: 10px; font-family: "JetBrains Mono", "SF Mono", "DejaVu Sans Mono", ui-monospace, Menlo, monospace; fill: #1E293B; }
    .monob { font-size: 10px; font-weight: 700; font-family: "JetBrains Mono", "SF Mono", "DejaVu Sans Mono", ui-monospace, Menlo, monospace; }
    .wire { fill: none; stroke-width: 2.0; stroke-linecap: round; stroke-linejoin: round; }
    .axis { stroke: #94A3B8; stroke-width: 1.1; fill: none; }
    .grid { stroke: #E2E8F0; stroke-width: 0.9; stroke-dasharray: 3,3; fill: none; }
  </style>
  <defs>
    <pattern id="dot-grid" width="18" height="18" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.0" fill="#CBD5E1" opacity="0.55"/>
    </pattern>
    <linearGradient id="m3-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#F8FAFF"/>
      <stop offset="60%" stop-color="#F3F7FD"/>
      <stop offset="100%" stop-color="#EEF3FA"/>
    </linearGradient>
    <filter id="m3-elev" x="-8%" y="-10%" width="116%" height="126%">
      <feDropShadow dx="0" dy="2" stdDeviation="3.5" flood-color="#0F172A" flood-opacity="0.07"/>
      <feDropShadow dx="0" dy="6" stdDeviation="10" flood-color="#0F172A" flood-opacity="0.05"/>
    </filter>
    <marker id="arr-blue" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#1A73E8"/>
    </marker>
    <marker id="arr-purple" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#7C3AED"/>
    </marker>
    <marker id="arr-green" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#15803D"/>
    </marker>
    <marker id="arr-amber" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#D97706"/>
    </marker>
    <marker id="arr-teal" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#0F766E"/>
    </marker>
    <marker id="arr-slate" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" markerUnits="userSpaceOnUse" orient="auto">
      <path d="M 0 1.2 L 9.5 5 L 0 8.8 z" fill="#475569"/>
    </marker>
  </defs>"""


def m3_card(
    x: float,
    y: float,
    w: float,
    h: float,
    color: str,
    title: str,
    lines: list[tuple[str, str]],
    footer: str | None = None,
) -> str:
    """Pure white Material 3 card with colored top bar, thin tinted border, soft pill header."""
    top_bar, border, pill_bg, txt_col = PALETTE[color]
    out = [
        f'  <g filter="url(#m3-elev)">',
        f'    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#FFFFFF" stroke="{border}" stroke-width="1.3"/>',
        f'    <rect x="{x + 14}" y="{y}" width="{w - 28}" height="4.5" rx="2.2" fill="{top_bar}"/>',
        f'  </g>',
        f'  <rect x="{x + 14}" y="{y + 14}" width="{w - 28}" height="24" rx="12" fill="{pill_bg}"/>',
        f'  <text x="{x + w / 2:.1f}" y="{y + 30}" text-anchor="middle" class="pill-title" fill="{txt_col}">{title}</text>',
    ]
    cy = y + 56
    for cls, body in lines:
        out.append(f'  <text x="{x + 16}" y="{cy}" class="{cls}">{body}</text>')
        cy += 17
    if footer:
        out.append(f'  <text x="{x + 16}" y="{y + h - 12}" class="sub">{footer}</text>')
        out.append(f'  <circle cx="{x + w - 18}" cy="{y + h - 15.5}" r="3.5" fill="{top_bar}"/>')
    return "\n".join(out)


def save_svg(name: str, width: int, height: int, aria: str, body: str) -> None:
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{aria}">\n'
        f"{M3_HEAD}\n"
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16" fill="url(#m3-bg)" stroke="#DCE4F0" stroke-width="1.2"/>\n'
        f'  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="16" fill="url(#dot-grid)"/>\n'
        f"{body}\n"
        f"</svg>\n"
    )
    ET.fromstring(svg)
    path = OUT / name
    path.write_text(svg, encoding="utf-8")
    print(f"Wrote {path} ({len(svg):,} bytes)")


def draw_pipeline() -> None:
    parts = [
        '  <text x="26" y="30" class="kicker">01 · END-TO-END REASONING MOE POST-TRAINING PIPELINE</text>',
        '  <text x="26" y="54" class="h1">Six Stages from 26B-A4B Base to 33B-A5B NVFP4 on Thor</text>',
        '  <text x="26" y="72" class="lede">Every weight load, optimizer state, rollout, and export step runs inside 122 GiB usable unified RAM (0 B swap).</text>',
        # Row 1: 1 -> 2 -> 3
        m3_card(
            26, 92, 282, 114, "slate", "1. Base Checkpoint (26B-A4B)",
            [("monob", "30 layers · 128 experts · k = 8"), ("body", "52 GiB BF16 · vision tower frozen")],
            footer="google/gemma-4-26B-A4B-it",
        ),
        '  <line x1="308" y1="149" x2="352" y2="149" class="wire" stroke="#1A73E8" marker-end="url(#arr-blue)"/>',
        '  <rect x="313" y="128" width="34" height="16" rx="8" fill="#EFF6FF" stroke="#93C5FD" stroke-width="0.9"/>',
        '  <text x="330" y="139.5" text-anchor="middle" font-size="9" font-weight="700" fill="#1D4ED8">BF16</text>',
        m3_card(
            356, 92, 282, 114, "blue", "2. Depth Up-Scaling (30L -> 39L)",
            [("monob", "+9 cloned layers · top_k = 10"), ("body", "Zero post-sublayer RMSNorm weights")],
            footer="Step-0 identity · 66.3 GiB BF16",
        ),
        '  <line x1="638" y1="149" x2="682" y2="149" class="wire" stroke="#7C3AED" marker-end="url(#arr-purple)"/>',
        '  <rect x="641" y="128" width="38" height="16" rx="8" fill="#F5F3FF" stroke="#C4B5FD" stroke-width="0.9"/>',
        '  <text x="660" y="139.5" text-anchor="middle" font-size="9" font-weight="700" fill="#6D28D9">66 GiB</text>',
        m3_card(
            686, 92, 288, 114, "purple", "3. Stage-1 Masked SFT (v4)",
            [("monob", "81% agentic/books + 19% chat mix"), ("body", "Diff LR: 3e-5 adapters / 5e-6 full")],
            footer="Best val step 175 (1.3264) -> BF16",
        ),
        # Vertical connector 3 -> 4
        '  <line x1="830" y1="206" x2="830" y2="238" class="wire" stroke="#D97706" marker-end="url(#arr-amber)"/>',
        # Row 2: 6 <- 5 <- 4
        m3_card(
            686, 242, 288, 114, "amber", "4. Stage-2 Verifiable GRPO",
            [("monob", "G = 4 · rustc + clippy + LL(1)"), ("body", "In-place KL ref (beta = 0.04)")],
            footer="18 train / 6 held-out test tasks",
        ),
        '  <line x1="686" y1="299" x2="642" y2="299" class="wire" stroke="#15803D" marker-end="url(#arr-green)"/>',
        '  <rect x="646" y="278" width="32" height="16" rx="8" fill="#F0FDF4" stroke="#86EFAC" stroke-width="0.9"/>',
        '  <text x="662" y="289.5" text-anchor="middle" font-size="9" font-weight="700" fill="#15803D">best</text>',
        m3_card(
            356, 242, 282, 114, "green", "5. Merge &amp; Selective NVFP4",
            [("monob", "merge_and_unload() + ModelOpt"), ("body", "128 experts NVFP4 · control BF16")],
            footer="Calibrated on 128 v4 mixed rows",
        ),
        '  <line x1="356" y1="299" x2="312" y2="299" class="wire" stroke="#0284C7" marker-end="url(#arr-blue)"/>',
        '  <rect x="314" y="278" width="38" height="16" rx="8" fill="#F0F9FF" stroke="#7DD3FC" stroke-width="0.9"/>',
        '  <text x="333" y="289.5" text-anchor="middle" font-size="9" font-weight="700" fill="#0369A1">22 GiB</text>',
        m3_card(
            26, 242, 282, 114, "cyan", "6. Verify &amp; HF Hub Release",
            [("monob", "vLLM boot check + hf upload"), ("body", "Model card YAML + version tag")],
            footer="Chat, vision, and tool checks",
        ),
        # Unified-memory bar card
        '  <rect x="26" y="376" width="948" height="94" rx="14" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.2" filter="url(#m3-elev)"/>',
        '  <text x="42" y="398" class="sec">UNIFIED-MEMORY BUDGET DURING STAGE-1 SFT (122 GiB USABLE RAM, 0 B SWAP)</text>',
        '  <rect x="42" y="410" width="500" height="26" rx="7" fill="#1A73E8"/>',
        '  <text x="292" y="427" text-anchor="middle" font-size="10.5" font-weight="700" fill="#FFFFFF">Streamed BF16 Weights · 66.3 GiB</text>',
        '  <rect x="546" y="410" width="194" height="26" rx="7" fill="#7C3AED"/>',
        '  <text x="643" y="427" text-anchor="middle" font-size="10.5" font-weight="700" fill="#FFFFFF">8-bit AdamW · ~26 GiB</text>',
        '  <rect x="744" y="410" width="160" height="26" rx="7" fill="#0F766E"/>',
        '  <text x="824" y="427" text-anchor="middle" font-size="10.5" font-weight="700" fill="#FFFFFF">Activations · ~22 GiB</text>',
        '  <rect x="908" y="410" width="50" height="26" rx="7" fill="#94A3B8"/>',
        '  <text x="933" y="427" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">8G</text>',
        '  <text x="42" y="456" class="sub">Stop vLLM (~90 GiB) before training. Exported NVFP4 occupies ~22 GiB at inference, leaving &gt;95 GiB for FP8 KV cache.</text>',
    ]
    save_svg("reasoning-training-pipeline.svg", 1000, 490, "Six-stage reasoning MoE post-training pipeline", "\n".join(parts))


def draw_lora_and_masking() -> None:
    parts = [
        '  <text x="26" y="30" class="kicker">02 · PARAMETER-EFFICIENT ADAPTATION &amp; LOSS MASKING</text>',
        '  <text x="26" y="54" class="h1">LoRA Weight Factorization and Assistant-Only Loss Masking</text>',
        '  <text x="26" y="72" class="lede">Keep base matrix W0 frozen, train rank-32 B*A factors, and average cross-entropy only over model tokens.</text>',
        # Left container
        '  <rect x="26" y="90" width="462" height="352" rx="16" fill="#FFFFFF" stroke="#93C5FD" stroke-width="1.3" filter="url(#m3-elev)"/>',
        '  <rect x="44" y="90" width="426" height="4.5" rx="2.2" fill="#1A73E8"/>',
        '  <text x="44" y="114" class="sec">A. LOW-RANK ADAPTATION: W\' = W0 + (alpha / r) * B * A</text>',
        # Output sum
        '  <rect x="122" y="128" width="270" height="46" rx="12" fill="#F0FDF4" stroke="#86EFAC" stroke-width="1.2"/>',
        '  <text x="257" y="148" text-anchor="middle" class="pill-title" fill="#15803D">h = W0 x + (alpha / r) B A x</text>',
        '  <text x="257" y="164" text-anchor="middle" class="sub">Step 0: B = 0 gives exact W0 x</text>',
        # Frozen W0
        '  <rect x="44" y="214" width="176" height="106" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>',
        '  <text x="132" y="236" text-anchor="middle" class="head">Frozen Base W0</text>',
        '  <text x="132" y="254" text-anchor="middle" class="mono">d_out x d_in (BF16)</text>',
        '  <text x="132" y="274" text-anchor="middle" class="sub">requires_grad = False</text>',
        '  <text x="132" y="290" text-anchor="middle" class="sub">Zero optimizer state</text>',
        '  <text x="132" y="306" text-anchor="middle" class="sub">Vision tower frozen</text>',
        # Trainable B
        '  <rect x="274" y="198" width="194" height="56" rx="12" fill="#F5F3FF" stroke="#C4B5FD" stroke-width="1.2"/>',
        '  <text x="371" y="219" text-anchor="middle" class="pill-title" fill="#6D28D9">Trainable B (Zero Init)</text>',
        '  <text x="371" y="237" text-anchor="middle" class="mono">d_out x r · alpha/r = 1.0</text>',
        # Trainable A
        '  <rect x="274" y="280" width="194" height="56" rx="12" fill="#F5F3FF" stroke="#C4B5FD" stroke-width="1.2"/>',
        '  <text x="371" y="301" text-anchor="middle" class="pill-title" fill="#6D28D9">Trainable A (Kaiming)</text>',
        '  <text x="371" y="319" text-anchor="middle" class="mono">r x d_in · rank r = 32</text>',
        # Input x
        '  <rect x="122" y="372" width="270" height="46" rx="12" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1.2"/>',
        '  <text x="257" y="392" text-anchor="middle" class="pill-title" fill="#1D4ED8">Input Activation x</text>',
        '  <text x="257" y="408" text-anchor="middle" class="mono">x in R^(d_in)</text>',
        # Orthogonal arrows
        '  <path d="M 122 395 L 110 395 L 110 322" class="wire" stroke="#475569" marker-end="url(#arr-slate)"/>',
        '  <path d="M 110 214 L 110 151 L 120 151" class="wire" stroke="#475569" marker-end="url(#arr-slate)"/>',
        '  <path d="M 350 372 L 350 338" class="wire" stroke="#7C3AED" marker-end="url(#arr-purple)"/>',
        '  <path d="M 350 280 L 350 256" class="wire" stroke="#7C3AED" marker-end="url(#arr-purple)"/>',
        '  <path d="M 350 198 L 350 176" class="wire" stroke="#7C3AED" marker-end="url(#arr-purple)"/>',
        # Right container
        '  <rect x="512" y="90" width="462" height="352" rx="16" fill="#FFFFFF" stroke="#5EEAD4" stroke-width="1.3" filter="url(#m3-elev)"/>',
        '  <rect x="530" y="90" width="426" height="4.5" rx="2.2" fill="#0F766E"/>',
        '  <text x="530" y="114" class="sec">B. ASSISTANT-ONLY CROSS-ENTROPY MASK (GEMMA 4)</text>',
        # 5 token span rows
        '  <rect x="530" y="128" width="292" height="38" rx="9" fill="#F8FAFC" stroke="#E2E8F0" stroke-width="1.0"/>',
        '  <text x="542" y="145" class="monob">&lt;|turn&gt;system ... &lt;turn|&gt;</text>',
        '  <text x="542" y="159" class="sub">System prompt (omitted in 50% of chat replay)</text>',
        '  <rect x="830" y="128" width="126" height="38" rx="9" fill="#FEF2F2" stroke="#FCA5A5" stroke-width="1.0"/>',
        '  <text x="893" y="145" text-anchor="middle" class="monob" fill="#B91C1C">m = 0 (-100)</text>',
        '  <text x="893" y="159" text-anchor="middle" class="sub">Ignored</text>',

        '  <rect x="530" y="174" width="292" height="38" rx="9" fill="#F8FAFC" stroke="#E2E8F0" stroke-width="1.0"/>',
        '  <text x="542" y="191" class="monob">&lt;|turn&gt;user ... &lt;turn|&gt;</text>',
        '  <text x="542" y="205" class="sub">User question, code snippet, or banter turn</text>',
        '  <rect x="830" y="174" width="126" height="38" rx="9" fill="#FEF2F2" stroke="#FCA5A5" stroke-width="1.0"/>',
        '  <text x="893" y="191" text-anchor="middle" class="monob" fill="#B91C1C">m = 0 (-100)</text>',
        '  <text x="893" y="205" text-anchor="middle" class="sub">Ignored</text>',

        '  <rect x="530" y="220" width="292" height="42" rx="9" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1.1"/>',
        '  <text x="542" y="238" class="monob" fill="#1D4ED8">&lt;|turn&gt;model &lt;|channel&gt;thought</text>',
        '  <text x="542" y="253" class="sub">Reasoning trace (GrammarPhase.THOUGHT)</text>',
        '  <rect x="830" y="220" width="126" height="42" rx="9" fill="#F0FDF4" stroke="#86EFAC" stroke-width="1.1"/>',
        '  <text x="893" y="238" text-anchor="middle" class="monob" fill="#15803D">m = 1 (loss)</text>',
        '  <text x="893" y="253" text-anchor="middle" class="sub">Active NLL</text>',

        '  <rect x="530" y="270" width="292" height="42" rx="9" fill="#F5F3FF" stroke="#C4B5FD" stroke-width="1.1"/>',
        '  <text x="542" y="288" class="monob" fill="#6D28D9">&lt;calls&gt;...&lt;/calls&gt; OR plain chat</text>',
        '  <text x="542" y="303" class="sub">Tool call (CALLS) or direct reply (FINISH)</text>',
        '  <rect x="830" y="270" width="126" height="42" rx="9" fill="#F0FDF4" stroke="#86EFAC" stroke-width="1.1"/>',
        '  <text x="893" y="288" text-anchor="middle" class="monob" fill="#15803D">m = 1 (loss)</text>',
        '  <text x="893" y="303" text-anchor="middle" class="sub">Active NLL</text>',

        '  <rect x="530" y="320" width="292" height="38" rx="9" fill="#F8FAFC" stroke="#E2E8F0" stroke-width="1.0"/>',
        '  <text x="542" y="337" class="monob">&lt;|tool_response&gt;...&lt;tool_res|&gt;</text>',
        '  <text x="542" y="351" class="sub">External compiler or shell stdout</text>',
        '  <rect x="830" y="320" width="126" height="38" rx="9" fill="#FEF2F2" stroke="#FCA5A5" stroke-width="1.0"/>',
        '  <text x="893" y="337" text-anchor="middle" class="monob" fill="#B91C1C">m = 0 (-100)</text>',
        '  <text x="893" y="351" text-anchor="middle" class="sub">Ignored</text>',

        # Objective callout
        '  <rect x="530" y="370" width="426" height="54" rx="10" fill="#FFFBEB" stroke="#FCD34D" stroke-width="1.1"/>',
        '  <text x="544" y="390" class="pill-title" fill="#B45309">Masked Cross-Entropy Objective</text>',
        '  <text x="544" y="409" class="mono">L_SFT = -(1 / sum(m_t)) * sum(m_t * log P(x_t | x_&lt;t))</text>',
    ]
    save_svg("reasoning-lora-and-masking.svg", 1000, 462, "LoRA factorization and assistant-only loss masking", "\n".join(parts))


def draw_depth_upscaling() -> None:
    parts = [
        '  <text x="26" y="30" class="kicker">03 · FUNCTION-PRESERVING DEPTH UP-SCALING (30L TO 39L)</text>',
        '  <text x="26" y="54" class="h1">Layer Cloning Map and Gemma 4 RMSNorm Identity Gate</text>',
        '  <text x="26" y="72" class="lede">Clone 9 layers and zero post-sublayer RMSNorm weights for exact step-0 identity with non-zero step-1 gradients.</text>',
        # Left container
        '  <rect x="26" y="90" width="434" height="344" rx="16" fill="#FFFFFF" stroke="#93C5FD" stroke-width="1.3" filter="url(#m3-elev)"/>',
        '  <rect x="44" y="90" width="398" height="4.5" rx="2.2" fill="#1A73E8"/>',
        '  <text x="44" y="114" class="sec">A. BLOCK-BY-BLOCK LAYER MAP (30 BASE -&gt; 39 UPSCALED)</text>',

        '  <rect x="44" y="128" width="398" height="48" rx="10" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.1"/>',
        '  <text x="58" y="148" class="head">Block 0 (L0..L5): Preserved Base</text>',
        '  <text x="58" y="165" class="mono">6 layers copied 1:1 from base L0..L5 (Full L5)</text>',

        '  <rect x="44" y="186" width="398" height="50" rx="10" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1.1"/>',
        '  <text x="58" y="206" class="pill-title" fill="#1D4ED8">Block 1 (L6..L13): +2 Sliding Layers</text>',
        '  <text x="58" y="224" class="mono">Cloned L9 &lt;- L8, L12 &lt;- L10 (zero post-norm)</text>',

        '  <rect x="44" y="246" width="398" height="50" rx="10" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1.1"/>',
        '  <text x="58" y="266" class="pill-title" fill="#1D4ED8">Block 2 (L14..L21): +2 Sliding Layers</text>',
        '  <text x="58" y="284" class="mono">Cloned L17 &lt;- L14, L20 &lt;- L16 (zero post-norm)</text>',

        '  <rect x="44" y="306" width="398" height="54" rx="10" fill="#F5F3FF" stroke="#C4B5FD" stroke-width="1.2"/>',
        '  <text x="58" y="326" class="pill-title" fill="#6D28D9">Block 3 (L22..L30): +1 Full, +2 Sliding</text>',
        '  <text x="58" y="344" class="mono">Cloned L25[Full] &lt;- L17, L27 &lt;- L21, L29 &lt;- L22</text>',

        '  <rect x="44" y="370" width="398" height="50" rx="10" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1.1"/>',
        '  <text x="58" y="390" class="pill-title" fill="#1D4ED8">Block 4 (L31..L38): +2 Sliding Layers</text>',
        '  <text x="58" y="408" class="mono">Cloned L34 &lt;- L26, L37 &lt;- L28 (Full L38)</text>',

        # Right container
        '  <rect x="484" y="90" width="490" height="344" rx="16" fill="#FFFFFF" stroke="#86EFAC" stroke-width="1.3" filter="url(#m3-elev)"/>',
        '  <rect x="502" y="90" width="454" height="4.5" rx="2.2" fill="#15803D"/>',
        '  <text x="502" y="114" class="sec">B. IDENTITY GATE INSIDE EACH OF THE 9 NEW LAYERS</text>',

        '  <rect x="502" y="132" width="132" height="54" rx="12" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1.2"/>',
        '  <text x="568" y="155" text-anchor="middle" class="pill-title" fill="#1D4ED8">Input h_in</text>',
        '  <text x="568" y="173" text-anchor="middle" class="mono">[B, S, 2816]</text>',

        '  <line x1="634" y1="159" x2="818" y2="159" class="wire" stroke="#15803D" marker-end="url(#arr-green)"/>',
        '  <rect x="668" y="138" width="114" height="16" rx="8" fill="#F0FDF4" stroke="#86EFAC" stroke-width="0.9"/>',
        '  <text x="725" y="149.5" text-anchor="middle" font-size="9.2" font-weight="700" fill="#15803D">Residual skip path</text>',

        '  <rect x="822" y="132" width="134" height="54" rx="12" fill="#F0FDF4" stroke="#86EFAC" stroke-width="1.2"/>',
        '  <text x="889" y="155" text-anchor="middle" class="pill-title" fill="#15803D">Output h_out</text>',
        '  <text x="889" y="173" text-anchor="middle" class="mono">h_in at step 0</text>',

        '  <line x1="568" y1="186" x2="568" y2="220" class="wire" stroke="#475569" marker-end="url(#arr-slate)"/>',

        '  <rect x="502" y="224" width="186" height="58" rx="12" fill="#F5F3FF" stroke="#C4B5FD" stroke-width="1.2"/>',
        '  <text x="595" y="247" text-anchor="middle" class="pill-title" fill="#6D28D9">Cloned Sublayer F</text>',
        '  <text x="595" y="266" text-anchor="middle" class="mono">u = F(h_in) != 0</text>',

        '  <line x1="688" y1="253" x2="730" y2="253" class="wire" stroke="#475569" marker-end="url(#arr-slate)"/>',

        '  <rect x="734" y="224" width="222" height="58" rx="12" fill="#FFFBEB" stroke="#FCD34D" stroke-width="1.2"/>',
        '  <text x="845" y="244" text-anchor="middle" class="pill-title" fill="#B45309">Post-Sublayer RMSNorm</text>',
        '  <text x="845" y="261" text-anchor="middle" class="mono">y = RMS(u) * w (init w = 0)</text>',
        '  <text x="845" y="275" text-anchor="middle" class="sub">Gemma 4 multiplies by w, not (1+w)</text>',

        '  <line x1="889" y1="224" x2="889" y2="190" class="wire" stroke="#D97706" marker-end="url(#arr-amber)"/>',

        '  <rect x="502" y="302" width="454" height="114" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.1"/>',
        '  <text x="518" y="324" class="head">Step-0 identity and step-1 gradient equations</text>',
        '  <text x="518" y="346" class="mono">Forward (t = 0):   h_out = h_in + RMS(u) * 0 = h_in</text>',
        '  <text x="518" y="366" class="monob" fill="#1D4ED8">Backward (t = 0):  dL / dw = (dL / dh_out) * RMS(u) != 0</text>',
        '  <text x="518" y="390" class="sub">Because u is computed by a cloned trained sublayer, RMS(u) is non-zero</text>',
        '  <text x="518" y="405" class="sub">and dL/dw is non-zero at step 1 with no zero-gradient saddle point.</text>',
    ]
    save_svg("reasoning-depth-upscaling.svg", 1000, 456, "Depth up-scaling from 30 to 39 layers", "\n".join(parts))


def draw_sft_curves() -> None:
    """Multi-panel chart matching tigress-v2-training-convergence.svg."""
    raw: dict[str, Any] = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    train_pts: list[dict[str, float]] = raw["train_sample"]
    eval_pts: list[dict[str, float]] = [
        p for i, p in enumerate(raw["eval_pts"]) if not (i > 0 and p["epoch"] == raw["eval_pts"][i - 1]["epoch"])
    ]
    moe_pts: list[dict[str, float]] = raw["moe_sample"]

    # Left card: Loss & Validation (top) + Grad Norm (bottom)
    lx0, lx1 = 76.0, 472.0
    ly0, ly1 = 128.0, 310.0
    max_ep = 2.0
    y_min, y_max = 0.5, 1.7

    def lpx(ep: float) -> float:
        return lx0 + (ep / max_ep) * (lx1 - lx0)

    def lpy(val: float) -> float:
        c = max(y_min, min(y_max, val))
        return ly1 - ((c - y_min) / (y_max - y_min)) * (ly1 - ly0)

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
    e1_x = lpx(1.0)

    l_grid = []
    for tick in (0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
        ty = lpy(tick)
        l_grid.append(f'  <line x1="{lx0}" y1="{ty:.1f}" x2="{lx1}" y2="{ty:.1f}" class="grid"/>')
        l_grid.append(f'  <text x="{lx0 - 7}" y="{ty + 3.5:.1f}" text-anchor="end" class="sub">{tick:.1f}</text>')
    for ep_tick, lbl in ((0.0, "0"), (0.5, "0.5"), (1.0, "1.0 (E1)"), (1.5, "1.5"), (2.0, "2.0")):
        tx = lpx(ep_tick)
        l_grid.append(f'  <text x="{tx:.1f}" y="{ly1 + 15}" text-anchor="middle" class="sub">{lbl}</text>')
    eval_dots = "\n".join(
        f'  <circle cx="{lpx(p["epoch"]):.1f}" cy="{lpy(p["eval_loss"]):.1f}" r="3.2" fill="#15803D"/>'
        for p in eval_pts
    )

    # Grad norm sub-panel (left bottom): y in [366, 434]
    gy0, gy1 = 368.0, 434.0
    g_max = 12.0
    g_coords = [
        f"{lpx(pt['epoch']):.1f},{gy1 - (min(pt.get('grad_norm', 1.0), g_max) / g_max) * (gy1 - gy0):.1f}"
        for pt in train_pts
    ]

    # Right card: Adaptive-k (top) + Cosine LR (bottom)
    rx0, rx1 = 556.0, 948.0
    ry0, ry1 = 128.0, 310.0
    max_step = 398.0
    k_min_y, k_max_y = 7.0, 8.2

    def rpx(step: float) -> float:
        return rx0 + (step / max_step) * (rx1 - rx0)

    def rpy(val: float) -> float:
        c = max(k_min_y, min(k_max_y, val))
        return ry1 - ((c - k_min_y) / (k_max_y - k_min_y)) * (ry1 - ry0)

    k_coords = [f"{rpx(p['step']):.1f},{rpy(p['mean_k']):.1f}" for p in moe_pts]
    k_start = moe_pts[0]["mean_k"] if moe_pts else 8.0
    k_end = moe_pts[-1]["mean_k"] if moe_pts else 7.59
    ent_end = moe_pts[-1]["entropy"] if moe_pts else 4.51
    r_e1_x = rpx(199.0)

    r_grid = []
    for ktick in (7.0, 7.2, 7.4, 7.6, 7.8, 8.0):
        ty = rpy(ktick)
        r_grid.append(f'  <line x1="{rx0}" y1="{ty:.1f}" x2="{rx1}" y2="{ty:.1f}" class="grid"/>')
        r_grid.append(f'  <text x="{rx0 - 7}" y="{ty + 3.5:.1f}" text-anchor="end" class="sub">{ktick:.1f}</text>')
    for st_tick, lbl in ((0, "0"), (100, "100"), (199, "199 (E1)"), (300, "300"), (398, "398")):
        tx = rpx(st_tick)
        r_grid.append(f'  <text x="{tx:.1f}" y="{ry1 + 15}" text-anchor="middle" class="sub">{lbl}</text>')

    # Cosine LR sub-panel (right bottom): y in [368, 434]
    lry0, lry1 = 368.0, 434.0
    lr_max = 3e-5
    lr_coords = [
        f"{rx0 + (pt['epoch'] / max_ep) * (rx1 - rx0):.1f},{lry1 - (min(pt.get('learning_rate', 0.0), lr_max) / lr_max) * (lry1 - lry0):.1f}"
        for pt in train_pts
    ]

    body = f"""
  <text x="26" y="30" class="kicker">04 · MEASURED STAGE-1 SFT TELEMETRY (398 STEPS, 2.0 EPOCHS)</text>
  <text x="26" y="54" class="h1">Loss Convergence, Early-Best Selection, Adaptive-k, and LR Schedule</text>
  <text x="26" y="72" class="lede">Recorded on Jetson AGX Thor (train_balanced_v4.jsonl: 3,181 train rows, 74 unique val rows, diff LR 3e-5 / 5e-6).</text>

  <!-- Left white Material 3 card -->
  <rect x="26" y="90" width="464" height="368" rx="16" fill="#FFFFFF" stroke="#93C5FD" stroke-width="1.3" filter="url(#m3-elev)"/>
  <rect x="44" y="90" width="428" height="4.5" rx="2.2" fill="#1A73E8"/>
  <text x="44" y="114" class="sec">A. TRAIN LOSS vs HELD-OUT VALIDATION LOSS</text>

  <!-- Shaded E1 / E2 backgrounds -->
  <rect x="{lx0}" y="{ly0}" width="{e1_x - lx0:.1f}" height="{ly1 - ly0}" fill="#F5F8FF"/>
  <rect x="{e1_x:.1f}" y="{ly0}" width="{lx1 - e1_x:.1f}" height="{ly1 - ly0}" fill="#F2FBF5"/>
  <line x1="{e1_x:.1f}" y1="{ly0}" x2="{e1_x:.1f}" y2="{ly1}" stroke="#64748B" stroke-width="1.1" stroke-dasharray="4,3"/>
  {"".join(l_grid)}
  <line x1="{lx0}" y1="{ly0}" x2="{lx0}" y2="{ly1}" class="axis"/>
  <line x1="{lx0}" y1="{ly1}" x2="{lx1}" y2="{ly1}" class="axis"/>

  <polyline fill="none" stroke="#93C5FD" stroke-width="1.2" opacity="0.7" points="{' '.join(raw_coords)}"/>
  <polyline fill="none" stroke="#1A73E8" stroke-width="2.4" points="{' '.join(ma_coords)}"/>
  <polyline fill="none" stroke="#15803D" stroke-width="2.4" points="{' '.join(eval_coords)}"/>
  {eval_dots}

  <circle cx="{bx:.1f}" cy="{by:.1f}" r="5.5" fill="none" stroke="#DC2626" stroke-width="2.1"/>
  <line x1="{bx:.1f}" y1="{by - 6:.1f}" x2="{bx:.1f}" y2="{ly0 + 22:.1f}" stroke="#DC2626" stroke-width="1.2" stroke-dasharray="3,2"/>
  <rect x="{bx + 8:.1f}" y="{ly0 + 6:.1f}" width="186" height="24" rx="7" fill="#FEF2F2" stroke="#FCA5A5" stroke-width="1.0"/>
  <text x="{bx + 16:.1f}" y="{ly0 + 21.5:.1f}" class="monob" fill="#B91C1C">Best val 1.3264 (step 175)</text>

  <!-- Compact floating legend inside Panel A -->
  <rect x="86" y="256" width="128" height="48" rx="8" fill="#FFFFFF" fill-opacity="0.92" stroke="#CBD5E1" stroke-width="0.9"/>
  <line x1="94" y1="268" x2="112" y2="268" stroke="#15803D" stroke-width="2.3"/>
  <text x="118" y="271.5" class="sub">Held-out val (74)</text>
  <line x1="94" y1="281" x2="112" y2="281" stroke="#1A73E8" stroke-width="2.3"/>
  <text x="118" y="284.5" class="sub">Train 5-pt MA</text>
  <line x1="94" y1="294" x2="112" y2="294" stroke="#93C5FD" stroke-width="1.4"/>
  <text x="118" y="297.5" class="sub">Train raw loss</text>

  <!-- Sub-panel: Grad norm -->
  <text x="44" y="356" class="sec">GRADIENT L2 NORM (CLIPPED AT 1.0; SHOWN CAPPED AT 12)</text>
  <rect x="{lx0}" y="{gy0}" width="{lx1 - lx0}" height="{gy1 - gy0}" rx="8" fill="#FFFBEB" stroke="#FDE68A" stroke-width="1.0"/>
  <text x="{lx0 - 7}" y="{gy0 + 8}" text-anchor="end" class="sub">12</text>
  <text x="{lx0 - 7}" y="{gy1}" text-anchor="end" class="sub">0</text>
  <polyline fill="none" stroke="#B45309" stroke-width="1.8" points="{' '.join(g_coords)}"/>

  <!-- Right white Material 3 card -->
  <rect x="510" y="90" width="464" height="368" rx="16" fill="#FFFFFF" stroke="#C4B5FD" stroke-width="1.3" filter="url(#m3-elev)"/>
  <rect x="528" y="90" width="428" height="4.5" rx="2.2" fill="#7C3AED"/>
  <text x="528" y="114" class="sec">B. ADAPTIVE-k ACTIVE EXPERTS (k IN [4, 10])</text>

  <rect x="{rx0}" y="{ry0}" width="{r_e1_x - rx0:.1f}" height="{ry1 - ry0}" fill="#F8F5FF"/>
  <rect x="{r_e1_x:.1f}" y="{ry0}" width="{rx1 - r_e1_x:.1f}" height="{ry1 - ry0}" fill="#F3FAF6"/>
  <line x1="{r_e1_x:.1f}" y1="{ry0}" x2="{r_e1_x:.1f}" y2="{ry1}" stroke="#64748B" stroke-width="1.1" stroke-dasharray="4,3"/>
  {"".join(r_grid)}
  <line x1="{rx0}" y1="{ry0}" x2="{rx0}" y2="{ry1}" class="axis"/>
  <line x1="{rx0}" y1="{ry1}" x2="{rx1}" y2="{ry1}" class="axis"/>

  <polyline fill="none" stroke="#7C3AED" stroke-width="2.5" points="{' '.join(k_coords)}"/>
  <rect x="700" y="138" width="236" height="40" rx="9" fill="#F5F3FF" stroke="#C4B5FD" stroke-width="1.0"/>
  <text x="712" y="155" class="monob" fill="#6D28D9">mean_k: {k_start:.2f} -&gt; {k_end:.2f}</text>
  <text x="712" y="170" class="sub">final router entropy: {ent_end:.2f} nats</text>

  <!-- Sub-panel: Cosine LR -->
  <text x="528" y="356" class="sec">COSINE LR SCHEDULE (PEAK 3e-5 ADAPTERS / 5e-6 FULL-RANK)</text>
  <rect x="{rx0}" y="{lry0}" width="{rx1 - rx0}" height="{lry1 - lry0}" rx="8" fill="#F5F3FF" stroke="#DDD6FE" stroke-width="1.0"/>
  <text x="{rx0 - 7}" y="{lry0 + 8}" text-anchor="end" class="sub">3e-5</text>
  <text x="{rx0 - 7}" y="{lry1}" text-anchor="end" class="sub">0</text>
  <polyline fill="none" stroke="#7C3AED" stroke-width="2.0" points="{' '.join(lr_coords)}"/>
"""
    save_svg("reasoning-sft-loss-and-moe-curves.svg", 1000, 478, "Measured Stage-1 SFT learning curves and telemetry", body)


def draw_grpo_and_merge() -> None:
    parts = [
        '  <text x="26" y="30" class="kicker">05 · EXECUTION-VERIFIED GRPO, MERGE, NVFP4, AND HUB RELEASE</text>',
        '  <text x="26" y="54" class="h1">Stage-2 Verifiable GRPO Loop and Selective NVFP4 Export</text>',
        '  <text x="26" y="72" class="lede">Deterministic compiler rewards with in-place KL anchoring, algebraic BF16 merge, and Hugging Face publication.</text>',
        # Left container: GRPO
        '  <rect x="26" y="90" width="462" height="366" rx="16" fill="#FFFFFF" stroke="#FCD34D" stroke-width="1.3" filter="url(#m3-elev)"/>',
        '  <rect x="44" y="90" width="426" height="4.5" rx="2.2" fill="#D97706"/>',
        '  <text x="44" y="114" class="sec">A. VERIFIABLE GRPO CYCLE (G = 4, KL BETA = 0.04)</text>',

        '  <rect x="44" y="128" width="186" height="68" rx="12" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1.1"/>',
        '  <text x="137" y="150" text-anchor="middle" class="pill-title" fill="#1D4ED8">1. Sample Group</text>',
        '  <text x="137" y="168" text-anchor="middle" class="mono">o_1..o_4 ~ pi_old(.|q)</text>',
        '  <text x="137" y="184" text-anchor="middle" class="sub">T = 0.7 · max 640 tok</text>',

        '  <line x1="230" y1="162" x2="274" y2="162" class="wire" stroke="#1A73E8" marker-end="url(#arr-blue)"/>',

        '  <rect x="278" y="128" width="192" height="68" rx="12" fill="#FFFBEB" stroke="#FCD34D" stroke-width="1.1"/>',
        '  <text x="374" y="150" text-anchor="middle" class="pill-title" fill="#B45309">2. Verify Execution</text>',
        '  <text x="374" y="168" text-anchor="middle" class="mono">rustc + clippy + LL(1)</text>',
        '  <text x="374" y="184" text-anchor="middle" class="sub">Exact scalar r_i in [0, 1]</text>',

        '  <line x1="374" y1="196" x2="374" y2="232" class="wire" stroke="#D97706" marker-end="url(#arr-amber)"/>',

        '  <rect x="278" y="236" width="192" height="68" rx="12" fill="#F5F3FF" stroke="#C4B5FD" stroke-width="1.1"/>',
        '  <text x="374" y="258" text-anchor="middle" class="pill-title" fill="#6D28D9">3. Group Advantage</text>',
        '  <text x="374" y="276" text-anchor="middle" class="monob">A_i = (r_i - u) / (s + e)</text>',
        '  <text x="374" y="292" text-anchor="middle" class="sub">Skip step when std == 0</text>',

        '  <line x1="278" y1="270" x2="234" y2="270" class="wire" stroke="#7C3AED" marker-end="url(#arr-purple)"/>',

        '  <rect x="44" y="236" width="186" height="68" rx="12" fill="#F0FDF4" stroke="#86EFAC" stroke-width="1.1"/>',
        '  <text x="137" y="258" text-anchor="middle" class="pill-title" fill="#15803D">4. Clipped + KL Step</text>',
        '  <text x="137" y="276" text-anchor="middle" class="mono">eps = 0.2 · beta = 0.04</text>',
        '  <text x="137" y="292" text-anchor="middle" class="sub">Ref via disable_adapter()</text>',

        '  <line x1="137" y1="236" x2="137" y2="200" class="wire" stroke="#15803D" marker-end="url(#arr-green)"/>',

        '  <rect x="44" y="324" width="426" height="112" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.1"/>',
        '  <text x="58" y="346" class="head">In-place reference policy and held-out gating</text>',
        '  <text x="58" y="368" class="body">1. Compute exact Stage-1 KL via disable_adapter() (0 extra RAM).</text>',
        '  <text x="58" y="388" class="body">2. Measure greedy pass@1 on 6 disjoint held-out test tasks.</text>',
        '  <text x="58" y="408" class="body">3. Maintain KL near 0.001-0.002 nats so chat and humor stay intact.</text>',

        # Right container: Merge, NVFP4, Publish
        '  <rect x="512" y="90" width="462" height="366" rx="16" fill="#FFFFFF" stroke="#86EFAC" stroke-width="1.3" filter="url(#m3-elev)"/>',
        '  <rect x="530" y="90" width="426" height="4.5" rx="2.2" fill="#15803D"/>',
        '  <text x="530" y="114" class="sec">B. MERGE, SELECTIVE NVFP4, AND HUGGING FACE HUB</text>',

        '  <rect x="530" y="130" width="426" height="78" rx="12" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1.1"/>',
        '  <text x="546" y="152" class="pill-title" fill="#1D4ED8">Step 1 · Algebraic Merge to BF16</text>',
        '  <text x="546" y="172" class="mono">W_merged = W_0 + (alpha / r) B A (exact)</text>',
        '  <text x="546" y="191" class="sub">Fold tigress_moe.pt + LoRA via merge_and_unload()</text>',

        '  <line x1="743" y1="208" x2="743" y2="232" class="wire" stroke="#7C3AED" marker-end="url(#arr-purple)"/>',

        '  <rect x="530" y="236" width="426" height="92" rx="12" fill="#F5F3FF" stroke="#C4B5FD" stroke-width="1.1"/>',
        '  <text x="546" y="258" class="pill-title" fill="#6D28D9">Step 2 · Selective NVFP4 Quantization (ModelOpt)</text>',
        '  <text x="546" y="278" class="mono">BF16:  attn, shared mlp, router, vision, lm_head</text>',
        '  <text x="546" y="296" class="mono">NVFP4: 128 routed experts (66.3 GiB -&gt; ~22 GiB)</text>',
        '  <text x="546" y="314" class="sub">Calibrate on 128 mixed v4 rows (agentic + chat replay)</text>',

        '  <line x1="743" y1="328" x2="743" y2="352" class="wire" stroke="#15803D" marker-end="url(#arr-green)"/>',

        '  <rect x="530" y="356" width="426" height="80" rx="12" fill="#F0FDF4" stroke="#86EFAC" stroke-width="1.1"/>',
        '  <text x="546" y="378" class="pill-title" fill="#15803D">Step 3 · Verify &amp; Publish to Hugging Face Hub</text>',
        '  <text x="546" y="398" class="mono">vLLM boot check -&gt; README.md -&gt; hf upload</text>',
        '  <text x="546" y="417" class="sub">Tag immutable release with hf repo tag create</text>',
    ]
    save_svg("reasoning-grpo-and-merge-flow.svg", 1000, 476, "Stage-2 GRPO, merge, selective NVFP4, and HF Hub release", "\n".join(parts))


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
