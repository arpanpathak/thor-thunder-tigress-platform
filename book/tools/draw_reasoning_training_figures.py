#!/usr/bin/env python3
"""Rebuild Chapter 36 reasoning-model training figures with the book's figkit drawing kit."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))

from figkit import (  # noqa: E402
    CARD,
    EDGE,
    INK,
    KINDS,
    MUTED,
    PAPER,
    card,
    cylinder,
    save,
    sheet,
    stacked,
    swatches,
    tag,
    text,
    thor_kit,
    wire,
    zone,
)

OUT = TOOLS_DIR.parent / "src" / "figures"
METRICS_PATH = Path("/tmp/v4_sft_metrics.json")


def draw_pipeline() -> None:
    """Fig 1: End-to-end 5-stage reasoning model training pipeline on Jetson AGX Thor."""
    parts = [
        zone(24, 98, 952, 224, "Five-stage post-training pipeline (26B-A4B to 33B-A5B NVFP4)"),
        # Row 1: Stages 1 -> 2 -> 3
        cylinder(44, 128, 250, 74, "store", "1. Base 26B-A4B", ["30 layers, 128 experts", "52 GiB BF16 weights"]),
        card(372, 128, 256, 74, "client", "2. Depth Up-Scaling", ["Clone 9 layers (30L to 39L)", "Zero post-norm gates"], glyph="stack"),
        card(704, 128, 252, 74, "outside", "3. Stage-1 Masked SFT", ["81% agentic + 19% chat", "Diff LR: 3e-5 / 5e-6"], glyph="gear"),
        wire([(294, 165), (372, 165)], label="BF16"),
        wire([(628, 165), (704, 165)], label="66 GiB"),
        # Wrap down from Stage 3 to Stage 4 -> Stage 5
        wire([(830, 202), (830, 232)]),
        card(704, 232, 252, 74, "service", "4. Stage-2 GRPO", ["G=4 rollouts, rustc checks", "KL beta=0.04, 6 test tasks"], glyph="rust"),
        card(372, 232, 256, 74, "model", "5. Merge + NVFP4", ["merge_and_unload()", "128 experts -> NVFP4"], glyph="nvidia"),
        card(44, 232, 250, 74, "good", "6. Verify + HF Hub", ["vLLM smoke test", "hf upload + model card"], glyph="huggingface"),
        wire([(704, 269), (628, 269)], label="best"),
        wire([(372, 269), (294, 269)], label="22 GiB"),

        # Unified memory envelope bar
        zone(24, 348, 952, 126, "Unified memory envelope on Jetson AGX Thor (122 GiB usable RAM, 0 B swap)"),
        thor_kit(44, 380, 146),
        stacked(
            216,
            378,
            738,
            28,
            [
                (66.3, KINDS["client"][0], "BF16 weights 66.3 GiB"),
                (26.0, KINDS["outside"][0], "8-bit AdamW + grads 26 GiB"),
                (21.7, KINDS["service"][0], "Activations 22 GiB"),
                (8.0, KINDS["idle"][0], ""),
            ],
            total=122.0,
        ),
        swatches(
            216,
            428,
            [
                (KINDS["client"][0], "BF16 shards (66.3 GiB)"),
                (KINDS["outside"][0], "8-bit AdamW (~26 GiB)"),
                (KINDS["service"][0], "Activations (~22 GiB)"),
                (KINDS["idle"][0], "OS (~8 GiB)"),
            ],
        ),
        text(216, 456, "Stop vLLM (~90 GiB) before training; exported NVFP4 occupies ~22 GiB at inference.", "note"),
    ]
    save(
        OUT / "reasoning-training-pipeline.svg",
        1000,
        494,
        "End-to-end 5-stage reasoning model training pipeline and Jetson AGX Thor memory budget.",
        "Reasoning MoE fine-tuning pipeline on Jetson AGX Thor",
        "Five stages from 26B-A4B BF16 base to published 33B-A5B NVFP4 artifact inside 122 GiB unified memory.",
        parts,
    )


def draw_lora_and_masking() -> None:
    """Fig 2: LoRA low-rank matrix decomposition and assistant-only loss masking."""
    parts = [
        # Left zone: LoRA
        zone(24, 98, 464, 356, "Low-rank adaptation: W' = W0 + (alpha / r) * B * A"),
        card(156, 366, 200, 62, "client", "Input vector x", ["x in R^(d_in)"], glyph="chip"),
        card(44, 212, 196, 92, "idle", "Frozen base W0", ["BF16, frozen weights", "Zero optimizer state", "Preserves base weights"]),
        card(272, 266, 196, 66, "outside", "Trainable A (r=32)", ["Kaiming init, r x d_in"]),
        card(272, 174, 196, 66, "outside", "Trainable B (r=32)", ["Zero init, alpha/r = 1.0"]),
        card(156, 114, 200, 44, "good", "h = W0 x + B A x", ["Step 0: B=0 gives W0 x"]),

        # Strictly orthogonal wires in LoRA zone
        wire([(156, 397), (142, 397), (142, 304)]),
        wire([(356, 397), (370, 397), (370, 332)]),
        wire([(370, 266), (370, 240)]),
        wire([(142, 212), (142, 136), (156, 136)]),
        wire([(370, 174), (370, 136), (356, 136)]),

        # Right zone: Assistant-only loss masking
        zone(512, 98, 464, 356, "Assistant-only loss masking (Gemma 4 wire format)"),
        sheet(
            532,
            122,
            424,
            246,
            "service",
            "TOKEN SEQUENCE AND LOSS MASK m_t",
            [
                ("dim", "<|turn>system ... <turn|>           m = 0 (-100)"),
                ("dim", "<|turn>user   ... <turn|>           m = 0 (-100)"),
                ("strong", "<|turn>model <|channel>thought      m = 1 (loss)"),
                ("strong", "  ... reasoning trace <channel|>    m = 1 (loss)"),
                ("strong", "  <calls>...</calls> OR chat reply  m = 1 (loss)"),
                ("dim", "<|tool_response> ... <tool_res|>    m = 0 (-100)"),
            ],
            footer=[
                "Cross-entropy averages strictly over m = 1 tokens.",
                "Non-model spans use label = -100 (PyTorch ignore_index).",
            ],
        ),
        card(532, 384, 202, 54, "danger", "Masked: label = -100", ["System, user, tool stdout"]),
        card(754, 384, 202, 54, "good", "Active: label = id", ["Thought + calls or chat"]),
    ]
    save(
        OUT / "reasoning-lora-and-masking.svg",
        1000,
        476,
        "LoRA matrix decomposition on the left and assistant-only token loss masking on the right.",
        "LoRA weight factorization and assistant-only loss masking",
        "Freeze W0 and train low-rank B*A factors; compute cross-entropy strictly on model-authored spans.",
        parts,
    )


def draw_depth_upscaling() -> None:
    """Fig 3: Function-preserving depth up-scaling (30L to 39L) via Gemma 4 RMSNorm gates."""
    parts = [
        # Left zone: Layer map
        zone(24, 98, 436, 370, "Layer cloning map (30 base -> 39 upscaled)"),
        card(44, 124, 396, 54, "idle", "Block 0: L0..L5 (preserved)", ["6 layers copied 1:1 from base L0..L5"], pill="untouched"),
        card(44, 190, 396, 56, "client", "Block 1: L6..L13 (+2 sliding)", ["Cloned L9 <- L8, L12 <- L10"], pill="+2 layers"),
        card(44, 258, 396, 56, "client", "Block 2: L14..L21 (+2 sliding)", ["Cloned L17 <- L14, L20 <- L16"], pill="+2 layers"),
        card(44, 326, 396, 58, "outside", "Block 3: L22..L30 (+1F, +2S)", ["Cloned L25[Full] <- L17, L27, L29"], pill="+3 layers"),
        card(44, 396, 396, 56, "client", "Block 4: L31..L38 (+2 sliding)", ["Cloned L34 <- L26, L37 <- L28"], pill="+2 layers"),

        # Right zone: Residual identity gate
        zone(484, 98, 492, 370, "Identity gate inside each of the 9 new layers"),
        card(504, 128, 140, 62, "client", "Input h_in", ["[B, S, 2816]"]),
        card(816, 128, 140, 62, "good", "Output h_out", ["h_in at t = 0"]),
        wire([(644, 159), (816, 159)], label="skip path"),

        card(544, 224, 168, 66, "outside", "Cloned sublayer", ["Attn or Shared+MoE", "u = F(h_in) != 0"]),
        card(748, 224, 208, 66, "store", "Post RMSNorm gate", ["y = RMS(u) * w", "Init w = 0, scalar = 1"]),
        wire([(574, 190), (574, 224)]),
        wire([(712, 257), (748, 257)]),
        wire([(886, 224), (886, 190)]),

        sheet(
            504,
            312,
            452,
            138,
            "service",
            "EXACT STEP-0 IDENTITY AND STEP-1 GRADIENT",
            [
                ("", "Forward (t=0):  h_out = h_in + RMS(u) * 0 = h_in"),
                ("strong", "Backward (t=0): dL/dw = (dL/dh_out) * RMS(u) != 0"),
            ],
            footer=[
                "Gemma4RMSNorm multiplies by w (not 1 + w).",
                "Non-zero RMS(u) opens each new layer on step 1.",
            ],
        ),
    ]
    save(
        OUT / "reasoning-depth-upscaling.svg",
        1000,
        490,
        "Depth up-scaling from 30 to 39 layers using zero-initialized Gemma 4 post-sublayer RMSNorm weights.",
        "Function-preserving depth up-scaling (30L to 39L)",
        "Clone 9 layers and zero post-sublayer RMSNorm weights to preserve step-0 logits with non-zero step-1 gradients.",
        parts,
    )


def draw_sft_curves() -> None:
    """Fig 4: Real measured Stage-1 SFT loss, held-out val loss, and adaptive-k curves."""
    raw: dict[str, Any] = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    train_pts: list[dict[str, float]] = raw["train_sample"]
    eval_pts: list[dict[str, float]] = [
        p for i, p in enumerate(raw["eval_pts"]) if not (i > 0 and p["epoch"] == raw["eval_pts"][i - 1]["epoch"])
    ]
    moe_pts: list[dict[str, float]] = raw["moe_sample"]

    # Left chart inside zone(24, 98, 464, 344)
    lx0, lx1, ly0, ly1 = 76.0, 464.0, 134.0, 354.0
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

    left_chart: list[str] = [
        f'  <rect x="{lx0 - 38}" y="{ly0 - 14}" width="{lx1 - lx0 + 48}" height="{ly1 - ly0 + 52}" rx="12" fill="{CARD}" stroke="{EDGE}" stroke-width="1.2" filter="url(#lift)"/>',
    ]
    for tick in (0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
        ty = lpy(tick)
        left_chart.append(f'  <line x1="{lx0}" y1="{ty:.1f}" x2="{lx1}" y2="{ty:.1f}" stroke="#E5E9F0" stroke-width="1" stroke-dasharray="3 3"/>')
        left_chart.append(text(lx0 - 8, ty + 4, f"{tick:.1f}", "sub", "end"))
    for ep_tick in (0.0, 0.5, 1.0, 1.5, 2.0):
        tx = lpx(ep_tick)
        left_chart.append(text(tx, ly1 + 18, f"{ep_tick:.1f}", "sub", "middle"))
    left_chart += [
        f'  <line x1="{lx0}" y1="{ly0}" x2="{lx0}" y2="{ly1}" stroke="#9AA5B4" stroke-width="1.2"/>',
        f'  <line x1="{lx0}" y1="{ly1}" x2="{lx1}" y2="{ly1}" stroke="#9AA5B4" stroke-width="1.2"/>',
        text((lx0 + lx1) / 2, ly1 + 33, "Epoch", "sub", "middle"),
        f'  <polyline fill="none" stroke="#9DBEF2" stroke-width="1.3" opacity="0.65" points="{" ".join(raw_coords)}"/>',
        f'  <polyline fill="none" stroke="{KINDS["client"][0]}" stroke-width="2.4" points="{" ".join(ma_coords)}"/>',
        f'  <polyline fill="none" stroke="{KINDS["good"][0]}" stroke-width="2.4" points="{" ".join(eval_coords)}"/>',
    ]
    for p in eval_pts:
        left_chart.append(f'  <circle cx="{lpx(p["epoch"]):.1f}" cy="{lpy(p["eval_loss"]):.1f}" r="3.2" fill="{KINDS["good"][0]}"/>')
    left_chart += [
        f'  <circle cx="{bx:.1f}" cy="{by:.1f}" r="6" fill="none" stroke="{KINDS["danger"][0]}" stroke-width="2"/>',
        f'  <line x1="{bx:.1f}" y1="{by - 6:.1f}" x2="{bx:.1f}" y2="{ly0 + 18:.1f}" stroke="{KINDS["danger"][0]}" stroke-width="1.2" stroke-dasharray="3 2"/>',
        tag(bx + 6, ly0 + 4, "Best val 1.3264 (step 175)", "danger"),
    ]

    # Right chart inside zone(512, 98, 464, 344)
    rx0, rx1, ry0, ry1 = 564.0, 940.0, 134.0, 354.0
    max_step = max(398, max((p["step"] for p in moe_pts), default=398))
    k_min_y, k_max_y = 6.8, 8.2

    def rpx(step: float) -> float:
        return rx0 + (step / max_step) * (rx1 - rx0)

    def rpy(val: float) -> float:
        clamped = max(k_min_y, min(k_max_y, val))
        return ry1 - ((clamped - k_min_y) / (k_max_y - k_min_y)) * (ry1 - ry0)

    k_coords = [f"{rpx(p['step']):.1f},{rpy(p['mean_k']):.1f}" for p in moe_pts]
    k_start = moe_pts[0]["mean_k"] if moe_pts else 8.0
    k_end = moe_pts[-1]["mean_k"] if moe_pts else 7.4
    ent_end = moe_pts[-1]["entropy"] if moe_pts else 4.5

    right_chart: list[str] = [
        f'  <rect x="{rx0 - 38}" y="{ry0 - 14}" width="{rx1 - rx0 + 48}" height="{ry1 - ry0 + 52}" rx="12" fill="{CARD}" stroke="{EDGE}" stroke-width="1.2" filter="url(#lift)"/>',
    ]
    for ktick in (7.0, 7.2, 7.4, 7.6, 7.8, 8.0):
        ty = rpy(ktick)
        right_chart.append(f'  <line x1="{rx0}" y1="{ty:.1f}" x2="{rx1}" y2="{ty:.1f}" stroke="#E5E9F0" stroke-width="1" stroke-dasharray="3 3"/>')
        right_chart.append(text(rx0 - 8, ty + 4, f"{ktick:.1f}", "sub", "end"))
    for st_tick in (0, 100, 200, 300, 398):
        tx = rpx(st_tick)
        right_chart.append(text(tx, ry1 + 18, f"{st_tick}", "sub", "middle"))
    right_chart += [
        f'  <line x1="{rx0}" y1="{ry0}" x2="{rx0}" y2="{ry1}" stroke="#9AA5B4" stroke-width="1.2"/>',
        f'  <line x1="{rx0}" y1="{ry1}" x2="{rx1}" y2="{ry1}" stroke="#9AA5B4" stroke-width="1.2"/>',
        text((rx0 + rx1) / 2, ry1 + 33, "Optimizer step", "sub", "middle"),
        f'  <polyline fill="none" stroke="{KINDS["outside"][0]}" stroke-width="2.5" points="{" ".join(k_coords)}"/>',
        tag(rx1 - 4, ry0 + 4, f"mean_k {k_start:.2f} -> {k_end:.2f} | H={ent_end:.2f}", "outside", anchor="end"),
    ]

    parts = [
        zone(24, 98, 464, 344, "Train loss vs held-out validation loss"),
        *left_chart,
        swatches(
            42,
            422,
            [
                (KINDS["client"][0], "Train MA"),
                ("#9DBEF2", "Train raw"),
                (KINDS["good"][0], "Held-out val (74 unique)"),
            ],
        ),
        zone(512, 98, 464, 344, "Adaptive-k active experts per token (k in [4, 10])"),
        *right_chart,
        swatches(
            530,
            422,
            [
                (KINDS["outside"][0], "Mean active experts across 39 MoE layers"),
            ],
        ),
    ]
    save(
        OUT / "reasoning-sft-loss-and-moe-curves.svg",
        1000,
        464,
        "Measured Stage-1 SFT training loss, held-out validation loss with step-175 minimum, and adaptive-k curve.",
        "Measured Stage-1 SFT learning curves (Tigress-33B-A5B v4)",
        "Plotted directly from Thor logs (3,181 train rows, 74 unique val rows, 398 steps, 2.0 epochs, LR 3e-5 / 5e-6).",
        parts,
    )


def draw_grpo_and_merge() -> None:
    """Fig 5: Verifiable GRPO loop, algebraic merge, selective NVFP4, and HF Hub publish."""
    parts = [
        # Left zone: GRPO loop
        zone(24, 98, 464, 376, "Stage-2 verifiable GRPO (G = 4, KL beta = 0.04)"),
        card(44, 126, 188, 74, "client", "1. Sample G=4", ["o_1..o_4 ~ pi_old", "T=0.7, max 640 tok"]),
        card(280, 126, 188, 74, "store", "2. Verify code", ["rustc + clippy", "r_i in [0, 1]"], glyph="rust"),
        card(280, 236, 188, 74, "outside", "3. Advantage", ["A_i = (r_i - u)/s", "Skip if std == 0"]),
        card(44, 236, 188, 74, "good", "4. Clipped + KL", ["eps=0.2, beta=0.04", "Ref: disable_adapter"]),

        # Clean orthogonal cycle wires
        wire([(232, 163), (280, 163)]),
        wire([(374, 200), (374, 236)]),
        wire([(280, 273), (232, 273)]),
        wire([(138, 236), (138, 200)]),

        card(44, 338, 424, 114, "service", "Why KL beta = 0.04 preserves chat soul", [
            "Exact KL against Stage-1 SFT via disable_adapter().",
            "Zero duplicate 66 GiB reference model in unified memory.",
            "Evaluates greedy pass@1 on 6 strictly held-out test tasks.",
            "Keeps KL near 0.001-0.002 nats so chat/humor stays intact.",
        ]),

        # Right zone: Merge, NVFP4, Publish
        zone(512, 98, 464, 376, "Algebraic merge, selective NVFP4, and HF publishing"),
        card(532, 126, 424, 78, "client", "1. Algebraic merge (BF16)", [
            "Fold tigress_moe.pt + LoRA via merge_and_unload()",
            "W_merged = W_0 + (alpha / r) B A (zero error)",
        ], glyph="stack"),
        card(532, 238, 424, 96, "outside", "2. Selective NVFP4 (ModelOpt)", [
            "Keep BF16: attn, shared mlp, router, vision, lm_head",
            "Quantize: 128 routed experts -> NVFP4 (66 -> 22 GiB)",
            "Calibrate on 128 mixed v4 rows (code + chat replay)",
        ], glyph="nvidia"),
        card(532, 368, 424, 84, "good", "3. Verify and publish to HF Hub", [
            "Check config, processor_config, tokenizer, vLLM boot",
            "hf upload + model card + immutable version tag",
        ], glyph="huggingface"),

        wire([(744, 204), (744, 238)]),
        wire([(744, 334), (744, 368)]),
    ]
    save(
        OUT / "reasoning-grpo-and-merge-flow.svg",
        1000,
        494,
        "Verifiable GRPO optimization cycle on the left; algebraic merge, selective NVFP4, and Hugging Face Hub publishing on the right.",
        "Verifiable GRPO, adapter merge, NVFP4 export, and publishing",
        "Deterministic execution rewards with in-place KL anchoring, followed by selective expert quantization and Hub release.",
        parts,
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    draw_pipeline()
    draw_lora_and_masking()
    draw_depth_upscaling()
    draw_sft_curves()
    draw_grpo_and_merge()
    print("Generated all 5 figkit figures cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
