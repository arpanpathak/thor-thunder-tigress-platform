#!/usr/bin/env python3
"""Live browser telemetry dashboard for Gemma 4 26B-A4B LoRA training on Jetson AGX Thor."""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

HOST = "127.0.0.1"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8789
THOR_HOST = "thor"
LOG_PATH = "~/gemma-finetune/runs/train.log"

DICT_LINE_RE = re.compile(r"\{'loss':.*?\}")
STEP_RE = re.compile(r"(\d+)/(\d+)\s+\[")

HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Thor Live Training Telemetry — Gemma 4 26B-A4B LoRA</title>
  <style>
    :root { color-scheme: dark; --bg: #0f1117; --card: #171b24; --border: #2a3142; --text: #e6edf3; --muted: #8b949e; --accent: #58a6ff; --green: #3fb950; --amber: #d29922; --red: #f85149; }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: Inter, system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); padding: 24px 32px; max-width: 1120px; margin-inline: auto; }
    header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border); padding-bottom: 14px; margin-bottom: 20px; }
    h1 { font-size: 18px; margin: 0; }
    .pill { font-size: 12px; font-weight: 600; padding: 4px 12px; border-radius: 999px; border: 1px solid var(--border); background: var(--card); }
    .pill.run { color: var(--green); border-color: var(--green); background: #13231b; }
    .pill.stop { color: var(--amber); border-color: var(--amber); }
    .grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 18px; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; }
    .label { font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
    .val { font-size: 24px; font-weight: 700; margin-top: 6px; }
    .sub { font-size: 12px; color: var(--muted); margin-top: 4px; }
    .chart-card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; margin-bottom: 18px; }
    .bar-bg { height: 8px; background: #222938; border-radius: 999px; overflow: hidden; margin-top: 10px; }
    .bar-fill { height: 100%; background: var(--accent); transition: width 0.3s ease; }
    pre.log { background: #0b0e14; border: 1px solid var(--border); border-radius: 10px; padding: 14px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; line-height: 1.5; max-height: 360px; overflow: auto; white-space: pre-wrap; margin: 10px 0 0; }
    .meta-row { display: flex; gap: 20px; font-size: 13px; color: var(--muted); margin-top: 8px; flex-wrap: wrap; }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Jetson AGX Thor Live Training Telemetry — Gemma 4 26B-A4B BF16 LoRA</h1>
      <div class="sub" id="updated">Connecting to thor...</div>
    </div>
    <span class="pill" id="status">LOADING</span>
  </header>

  <div class="grid">
    <div class="card"><div class="label">GPU Utilization</div><div class="val" id="gpu">--</div><div class="sub" id="power">--</div></div>
    <div class="card"><div class="label">Unified Memory</div><div class="val" id="mem">--</div><div class="sub" id="mem-sub">--</div></div>
    <div class="card"><div class="label">Latest Loss</div><div class="val" id="loss">--</div><div class="sub" id="lr">--</div></div>
    <div class="card"><div class="label">Progress</div><div class="val" id="step">--</div><div class="sub" id="epoch">--</div></div>
  </div>

  <div class="chart-card">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <div class="label">Training Loss Curve (live)</div>
      <div class="sub" id="points-meta">Waiting for first logged step...</div>
    </div>
    <div id="chart" style="margin-top:12px;"></div>
    <div class="bar-bg"><div class="bar-fill" id="pbar" style="width:0%"></div></div>
  </div>

  <div class="chart-card">
    <div class="label">Live Log Tail (thor:~/gemma-finetune/runs/train.log)</div>
    <pre class="log" id="log">Waiting for output...</pre>
  </div>

  <script>
    function renderChart(points) {
      const el = document.getElementById("chart");
      if (!points.length) {
        el.innerHTML = '<div class="sub" style="padding:24px 0;text-align:center;">Model shards are loading or first logging interval (5 steps) has not completed yet.</div>';
        return;
      }
      const W = 1020, H = 220, P = 36;
      const losses = points.map(p => p.loss);
      const minL = Math.min(...losses) * 0.95;
      const maxL = Math.max(...losses) * 1.05 || 1;
      const span = (maxL - minL) || 1;
      const coords = points.map((p, i) => {
        const x = P + (points.length === 1 ? (W - 2*P)/2 : (i / (points.length - 1)) * (W - 2*P));
        const y = H - P - ((p.loss - minL) / span) * (H - 2*P);
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      });
      const dots = points.map((p, i) => {
        const [x, y] = coords[i].split(",");
        return `<circle cx="${x}" cy="${y}" r="3.5" fill="#58a6ff"/>`;
      }).join("");
      el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">
        <rect width="${W}" height="${H}" rx="8" fill="#0b0e14"/>
        <line x1="${P}" y1="${P}" x2="${P}" y2="${H-P}" stroke="#2a3142"/>
        <line x1="${P}" y1="${H-P}" x2="${W-P}" y2="${H-P}" stroke="#2a3142"/>
        <text x="${P-6}" y="${P+4}" text-anchor="end" fill="#8b949e" font-size="11">${maxL.toFixed(2)}</text>
        <text x="${P-6}" y="${H-P}" text-anchor="end" fill="#8b949e" font-size="11">${minL.toFixed(2)}</text>
        <polyline fill="none" stroke="#58a6ff" stroke-width="2.4" stroke-linejoin="round" points="${coords.join(" ")}"/>
        ${dots}
      </svg>`;
    }

    async function refresh() {
      try {
        const res = await fetch("/api/telemetry");
        const d = await res.json();
        document.getElementById("updated").textContent = "Updated " + new Date().toLocaleTimeString() + " (auto-refreshes every 5s)";
        const st = document.getElementById("status");
        st.textContent = d.running ? "TRAINING RUNNING" : "IDLE / STOPPED";
        st.className = "pill " + (d.running ? "run" : "stop");

        document.getElementById("gpu").textContent = d.gpu_util;
        document.getElementById("power").textContent = `${d.power_w} | ${d.temp_c}`;
        document.getElementById("mem").textContent = `${d.mem_used} / ${d.mem_total}`;
        document.getElementById("mem-sub").textContent = `${d.mem_avail} available`;

        const pts = d.metrics || [];
        if (pts.length) {
          const last = pts[pts.length - 1];
          document.getElementById("loss").textContent = last.loss.toFixed(4);
          document.getElementById("lr").textContent = `lr ${last.learning_rate?.toExponential(2) || "--"} | grad ${last.grad_norm?.toFixed(2) || "--"}`;
          document.getElementById("epoch").textContent = `epoch ${last.epoch?.toFixed(2) || "--"}`;
          document.getElementById("points-meta").textContent = `${pts.length} logged points`;
        }
        document.getElementById("step").textContent = d.step_text || "--";
        document.getElementById("pbar").style.width = `${d.progress_pct || 0}%`;
        renderChart(pts);
        const logEl = document.getElementById("log");
        logEl.textContent = d.log_tail || "(log empty — loading model shards...)";
        logEl.scrollTop = logEl.scrollHeight;
      } catch (err) {
        document.getElementById("updated").textContent = "Poll error: " + err;
      }
    }

    refresh();
    setInterval(refresh, 5000);
  </script>
</body>
</html>
"""


def fetch_telemetry() -> dict[str, Any]:
    remote_cmd = (
        "nvidia-smi --query-gpu=utilization.gpu,power.draw,temperature.gpu --format=csv,noheader; "
        "echo ===MEM===; "
        "free -h | grep ^Mem:; "
        "echo ===PROC===; "
        "pgrep -fa gemma-finetune || true; "
        "echo ===LOG===; "
        f"tail -c 32000 {LOG_PATH} 2>/dev/null || true"
    )
    cmd = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", THOR_HOST, remote_cmd]
    out = subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT, timeout=10)

    gpu_sec, rest = out.split("===MEM===", 1)
    mem_sec, rest = rest.split("===PROC===", 1)
    proc_sec, log_sec = rest.split("===LOG===", 1)

    gpu_line = gpu_sec.strip().splitlines()[0] if gpu_sec.strip() else "0 %, 0 W, 0"
    gpu_parts = [p.strip() for p in gpu_line.split(",")]

    mem_parts = mem_sec.strip().split()
    mem_total = mem_parts[1] if len(mem_parts) > 1 else "--"
    mem_used = mem_parts[2] if len(mem_parts) > 2 else "--"
    mem_avail = mem_parts[6] if len(mem_parts) > 6 else "--"

    normalized_log = log_sec.replace("\r", "\n")

    metrics: list[dict[str, float]] = []
    for match in DICT_LINE_RE.finditer(normalized_log):
        try:
            parsed = ast.literal_eval(match.group(0))
            if isinstance(parsed, dict) and "loss" in parsed:
                row: dict[str, float] = {}
                for k, v in parsed.items():
                    try:
                        row[k] = float(v)
                    except (TypeError, ValueError):
                        pass
                if "loss" in row:
                    metrics.append(row)
        except Exception:
            pass

    step_text = "--"
    progress_pct = 0.0
    step_matches = [
        m for m in STEP_RE.finditer(normalized_log) if int(m.group(2)) != 1013
    ]
    if step_matches:
        cur, total = int(step_matches[-1].group(1)), int(step_matches[-1].group(2))
        step_text = f"{cur} / {total}"
        progress_pct = round((cur / total) * 100.0, 1) if total > 0 else 0.0

    clean_lines = [ln for ln in normalized_log.splitlines() if ln.strip() and "Loading weights:" not in ln]
    return {
        "running": "gemma-finetune" in proc_sec,
        "gpu_util": gpu_parts[0] if len(gpu_parts) > 0 else "--",
        "power_w": gpu_parts[1] if len(gpu_parts) > 1 else "--",
        "temp_c": (gpu_parts[2] + " °C") if len(gpu_parts) > 2 else "--",
        "mem_total": mem_total,
        "mem_used": mem_used,
        "mem_avail": mem_avail,
        "metrics": metrics,
        "step_text": step_text,
        "progress_pct": progress_pct,
        "log_tail": "\n".join(clean_lines[-35:]),
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path.startswith("/api/telemetry"):
            try:
                payload = json.dumps(fetch_telemetry()).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
            except Exception as err:
                payload = json.dumps({"error": str(err)}).encode("utf-8")
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        body = HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Serving Thor Live Training Telemetry at http://{HOST}:{PORT}", flush=True)
    server.serve_forever()
