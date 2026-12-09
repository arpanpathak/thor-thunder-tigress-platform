# Sovereign Multi-Modal AI: Systems Architecture Specification

<link rel="stylesheet" href="figures/sovereign-ai-deck.css">

<div class="pres-bar" role="region" aria-label="Presentation controls">
  <div class="pres-bar-meta">
    <span class="pres-bar-kicker">
      <span class="pres-dots" aria-hidden="true"><i style="background:#4285F4"></i><i style="background:#EA4335"></i><i style="background:#FBBC04"></i><i style="background:#34A853"></i></span>
      <span>GDG Technical Reference · Arpan Pathak, Systems Software Engineer</span>
    </span>
    <span class="pres-bar-title">Multi-Modal Sovereign AI: Local Gemma 4, Private Agentic Chat &amp; Live Art Generation</span>
  </div>
  <div class="pres-bar-actions">
    <button type="button" class="pres-btn" data-present-slide="0">1. Perimeter</button>
    <button type="button" class="pres-btn" data-present-slide="1">2. 100 GbE Cluster</button>
    <button type="button" class="pres-btn" data-present-slide="2">3. Multi-Engine</button>
    <button type="button" class="pres-btn" data-present-slide="3">4. Multimodal &amp; Art</button>
    <button type="button" class="pres-btn" data-present-slide="4">5. Agentic &amp; Colab 31B</button>
    <button type="button" class="pres-btn" data-present-slide="5">6. State Machine</button>
    <button type="button" class="pres-btn" data-present-slide="6">7. Seattle SVG</button>
    <button type="button" id="pres-open" class="pres-btn pres-btn-primary">Present Fullscreen (F)</button>
  </div>
</div>
<div id="pres-overlay" class="pres-overlay" role="dialog" aria-modal="true" aria-label="Architecture slide presenter">
  <div class="pres-overlay-top">
    <div id="pres-tabs" class="pres-tabs" role="tablist"></div>
    <div class="pres-bar-actions">
      <button type="button" id="pres-prev" class="pres-btn">← Prev</button>
      <button type="button" id="pres-next" class="pres-btn">Next →</button>
      <button type="button" id="pres-close" class="pres-btn pres-btn-primary">Exit (Esc)</button>
    </div>
  </div>
  <div class="pres-stage-body">
    <img id="pres-stage-img" class="pres-stage-img" src="figures/sovereign-perimeter.svg" alt="Architecture slide">
  </div>
  <div class="pres-overlay-foot">
    <span id="pres-note"></span>
    <span id="pres-counter"></span>
  </div>
</div>

<div class="covers">

This specification defines

- The four normative invariants of a **sovereign multi-modal AI** deployment
- The zero-port **Tailscale** network perimeter and **Argon2id / XChaCha20-Poly1305** access gate (Figure 34.1)
- The **five-node NVIDIA Jetson AGX Thor cluster** interconnected over a **100 GbE QSFP28 switch** (Figure 34.2)
- The **Gemma 4 + MTP speculative decoding** inference path and flicker-free **live streaming SVG art** renderer (Figures 34.4 and 34.5)
- The OS-sandboxed **openBatarangs** coding harness, local **SearXNG** grounding, and reproducible **Google Colab Gemma 4 31B Dense** deployment (Figure 34.6)
- A technical **FAQ** addressing challenging security, networking, memory-bandwidth, and economic objections

</div>

---

## 1. Scope, System Thesis, and Sovereignty Invariants

Modern AI assistants couple three logically independent concerns (model weights, inference hardware, and user-facing orchestration) into a single proprietary SaaS boundary. That coupling forces source code, internal documents, images, and search queries to traverse third-party APIs whose retention policies, rate limits, and availability lie outside the operator's control.

This chapter specifies a complete, reproducible **sovereign multi-modal AI architecture** spanning two operational profiles:

1. **On-Premises Sovereign Cluster (Thor Thunder Tigress Platform):** Five NVIDIA Jetson AGX Thor developer kits interconnected by a 100 GbE QSFP28 switch, serving open-weight multi-modal models (**Gemma 4**, **Qwen3.6**, **Nemotron 3**) behind a Rust gateway (`thor-tigress-agent`), an invited-user web client (**Thor Tigress Cub**), a local metasearch engine (**SearXNG**), and a terminal coding agent (**openBatarangs**).
2. **Ephemeral Cloud Burst Reference (Google Colab A100 / G4):** A single-command deployment executing **Gemma 4 31B Dense** under vLLM with Multi-Token Prediction (MTP) speculative decoding and the identical `openbatrangs` Rust harness for environments without dedicated local hardware.

Throughout this specification, a deployment qualifies as **sovereign** if and only if it satisfies four verifiable invariants:

| Invariant | Normative Requirement | Enforcement Mechanism in This Architecture |
|---|---|---|
| **I-1: Compute Residency** | Prompt text, source files, images, PDFs, and KV-cache tensors remain exclusively on operator-controlled hardware. | Local inference via vLLM, TensorRT Edge-LLM, and llama.cpp bound to `127.0.0.1` or internal cluster RFC 1918 addresses. |
| **I-2: Zero-Port Perimeter** | No inbound TCP or UDP ports are exposed on the residential or office NAT firewall. | Outbound-only **Tailscale** WireGuard tunnels (`100.x.y.z`) for private clients; **Tailscale Funnel** for TLS-terminated browser access. |
| **I-3: Local Cryptographic Identity** | Authentication does not depend on external OAuth providers, cloud databases, or third-party identity brokers. | `thor-tigress-keyring` seals per-user revocable bearer keys on disk with **Argon2id** and **XChaCha20-Poly1305** AEAD. |
| **I-4: Zero Third-Party Telemetry** | Neither conversation histories nor web-search queries are aggregated by external AI or search profiles. | Chat history persists exclusively in browser `localStorage`; web grounding routes through self-hosted **SearXNG** on `127.0.0.1:8888`. |

---

## 2. Sovereign Access Perimeter and Zero-Trust Identity

Exposing a home GPU server via traditional router port forwarding leaks the operator's residential IP address, expands the public attack surface to automated port scanners, and requires manual reverse-proxy and certificate lifecycle management. Figure 34.1 separates external transport into two distinct security tiers while keeping every application daemon bound strictly to localhost.

<figure>
<img src="figures/sovereign-perimeter.svg" alt="Sovereign access perimeter: browser users, terminal developers, and invited peers connect through Tailscale Funnel HTTPS or private WireGuard Tailnet with zero open router ports, verified against an encrypted Argon2id and XChaCha20 keyring before reaching thor-tigress-agent on localhost.">
<figcaption><b>Figure 34.1</b> Sovereign access perimeter and zero-trust identity. All external paths terminate inside Tailscale with zero inbound ports on the home router; every request is verified against the locally encrypted keyring before entering <code>thor-tigress-agent</code>.</figcaption>
</figure>

### 2.1 Dual-Tier Tailscale Transport

- **Private WireGuard Tailnet (`100.x.y.z`):** Developer workstations executing `openbatrangs --thor`, SSH administration, and `thor-sync` repository replication establish direct peer-to-peer WireGuard tunnels using `Noise_IK` key exchange and ChaCha20-Poly1305 packet encryption. The Tailscale coordination plane distributes public keys and NAT traversal candidates; it never possesses peer private keys and cannot decrypt tunnel payloads.
- **Tailscale Funnel (Public HTTPS Edge):** Invited browser and mobile users reach **Thor Tigress Cub** through a memorable redirect (`voltforge.tech/thor-tigress-cub` → `arpanpathak.taildb9a39.ts.net`). `tailscaled` on `thor-1` provisions and renews its own Let's Encrypt TLS certificate locally, terminates TLS on the Thor itself, and proxies plaintext HTTP exclusively over loopback (`127.0.0.1`) into `thor-tigress-agent`.

### 2.2 Local Cryptographic Keyring (`thor-tigress-keyring`)

Every invited user is issued an individual bearer key recorded in `~/.config/thor-chat/keyring`. The keyring file is encrypted at rest using **Argon2id** (memory-hard key derivation from the operator's passphrase) feeding an **XChaCha20-Poly1305** authenticated encryption cipher. Compromising the underlying filesystem without the passphrase yields an unreadable authenticated ciphertext; revoking an individual user invalidates only that user's bearer key over SSH without affecting other peers.

| Security Dimension | Cloud LLM SaaS | Port-Forwarded Home Box | Thor + Tailscale & Local Keyring |
|---|---|---|---|
| Prompt & source-code custody | Vendor infrastructure | Operator host | **Operator host** |
| Inbound home firewall ports | N/A | ≥ 1 public port exposed | **0 inbound ports** |
| Developer agent transport | Public TLS to vendor | Public SSH / HTTPS | **P2P WireGuard (`100.x.y.z`)** |
| Browser authentication | Vendor OAuth / account | Self-managed login DB | **Argon2id + XChaCha20 local keyring** |
| Web-search query privacy | Vendor-linked telemetry | External search API | **Self-hosted SearXNG (`127.0.0.1:8888`)** |

---

## 3. Five-Node NVIDIA Jetson AGX Thor 100 GbE Cluster Topology

A single Jetson AGX Thor developer kit provides **128 GB unified LPDDR5X** (~122 GiB OS-visible, ~115 GiB practical headroom after system buffers) at **273 GB/s** memory bandwidth, paired with a 14-core Arm Neoverse-V3AE CPU and a Blackwell GPU (`sm_110`, 2,560 CUDA cores, 96 Tensor cores) within a **40–130 W** power envelope. Because CPU and GPU share one physical address space, model weights loaded from NVMe are directly readable by GPU kernels with zero PCIe host-to-device copy overhead.

When a single node must concurrently serve multi-modal chat, host secondary coding models, run QLoRA fine-tuning, and execute batch distillation, workloads contend for the same 273 GB/s memory bus and 122 GiB pool. Figure 34.2 scales the platform horizontally across five Jetson AGX Thor nodes interconnected by a **100 GbE QSFP28 switch fabric**.

<figure>
<img src="figures/sovereign-thor-cluster.svg" alt="Five-node NVIDIA Jetson AGX Thor cluster connected via 100 GbE QSFP28 bonded links to a cluster switch. Each node has a distinct cub mascot and dedicated role: thor-1 Volt front door and Gemma 4, thor-2 Ember TensorRT Edge-LLM, thor-3 Frost llama.cpp, thor-4 Leaf QLoRA training, thor-5 Nova distillation and spark evaluation.">
<figcaption><b>Figure 34.2</b> Five-node Jetson AGX Thor cluster over a 100 GbE QSFP28 switch. Each Thor bonds all four 25 GbE lanes (<code>mgbe0_0</code>–<code>mgbe3_0</code>) via LACP for 100 GbE node-to-switch bandwidth while retaining its RJ45 interface (<code>enP2p1s0</code>) for control-plane LAN and Tailscale access.</figcaption>
</figure>

### 3.1 Dual-Plane Physical Networking

Each Jetson AGX Thor exposes two physically distinct Ethernet subsystems:

| Interface | Physical Port | Aggregate Rate | Cluster Role |
|---|---|---|---|
| `enP2p1s0` | RJ45 (Cat 6) | Up to 5 GbE | Control plane: home LAN, SSH administration, Tailscale Tailnet & Funnel on `thor-1` |
| `mgbe0_0`–`mgbe3_0` | QSFP28 (4 × 25 GbE DAC) | **100 GbE** (LACP bonded) | Data plane: internal API routing between `thor-1` and worker engines, dataset/checkpoint transfer, evaluation bursts |

Connecting each Thor's QSFP28 socket through a 1-3 m passive copper DAC breakout (QSFP28 → 4 × SFP28) into a 20+ port SFP28/QSFP28 LACP switch yields 100 GbE aggregate bandwidth per node (twenty times the RJ45 port) while keeping inter-node traffic completely off the residential router. Matching Forward Error Correction (`ethtool --show-fec mgbe0_0`) on both switch and Thor ends is required for link-up at 25 GbE per lane.

### 3.2 Memory-Bandwidth Arithmetic and Horizontal Role Isolation

Five Thors provide **610 GiB usable unified memory (640 GB raw)** while drawing at most **650 W** combined (plus switch overhead), fitting comfortably within a single North American **15 A / 120 V (1,800 W)** household circuit.

Critically, **every served model remains whole within a single Thor's 122 GiB memory pool**. Autoregressive token generation is strictly memory-bandwidth-bound: local LPDDR5X delivers **273 GB/s** per node, whereas a 100 GbE Ethernet link transfers at most **12.5 GB/s** (~22× slower) with microsecond Ethernet/TCP synchronization latency. Splitting a single model across nodes via Ethernet tensor parallelism stalls every transformer layer on inter-node all-reduce barriers. Instead, the 100 GbE cluster scales **throughput, model diversity, and workload isolation**:

| Node | Mascot | Primary Responsibility | Engine & Measured Throughput |
|---|---|---|---|
| `thor-1` | **Volt** | Public/Tailscale front door, `thor-tigress-agent`, local SearXNG, primary multi-modal chat | vLLM (`:8000`): `nvidia/Gemma-4-26B-A4B-NVFP4` + MTP draft (**~55 tok/s** @ 262,144 ctx) |
| `thor-2` | **Ember** | High-speed secondary coding & reasoning model | TensorRT Edge-LLM (`:8082`): Qwen3.6 35B-A3B NVFP4 (**~79.4 tok/s**) |
| `thor-3` | **Frost** | GGUF router & long-context fallback models | llama.cpp (`:8080`): Nemotron 3 Nano GGUF (**~53.1 tok/s**) |
| `thor-4` | **Leaf** | Isolated QLoRA / LoRA fine-tuning (Unsloth + TRL) | Full 122 GiB dedicated to training; zero contention with live inference |
| `thor-5` | **Nova** | Teacher distillation (`lasso`) & static evaluation (`spark`) | Automated grading against AI prose slop and the 5 Rust engineering rules |

### 3.3 Multi-Engine Serving Plane and Protocol Abstraction

No single inference engine dominates every hardware target, quantization format, and model family. TensorRT Edge-LLM delivers the highest Blackwell `sm_110` throughput on compiled NVFP4 engines, vLLM leads on rapid new-architecture bring-up (such as Gemma 4 + MTP speculative draft models and FP8 on Colab A100), llama.cpp excels at flexible GGUF hot-swapping, SGLang provides RadixAttention prefix caching, and Ollama offers zero-configuration laptop execution.

Figure 34.3 shows how `thor-tigress-agent`, `thor-tigress-serve`, and `openbatrangs` decouple clients from backend engines entirely over OpenAI `/v1/chat/completions` and Anthropic `/v1/messages`.

<figure>
<img src="figures/sovereign-multi-engine.svg" alt="Multi-engine serving architecture: Thor Tigress Cub, openBatarangs, and external coding agents route through thor-tigress-agent and thor-tigress-serve to six pluggable inference engines: vLLM, TensorRT Edge-LLM, TensorRT-LLM, SGLang, llama.cpp Router, and Ollama.">
<figcaption><b>Figure 34.3</b> Multi-engine inference plane and unified protocol router. Clients query <code>/v1/models</code> and dispatch by model name without knowing which backend engine or cluster node executes the forward pass.</figcaption>
</figure>

---

## 4. Multi-Modal Inference, Speculative Decoding, and Live SVG Art Pipeline

Figure 34.4 details the end-to-end data path from a multi-modal user prompt in **Thor Tigress Cub** through Gemma 4 inference with Multi-Token Prediction (MTP) speculative decoding to flicker-free, XSS-isolated progressive rendering in the browser.

<figure>
<img src="figures/sovereign-multimodal-art.svg" alt="Multi-modal vision, PDF, and live streaming SVG art pipeline: browser user attaches images or PDFs parsed locally by PDF.js, thor-tigress-agent streams SSE chunks from Gemma 4 NVFP4 with MTP 3-token speculative decoding on thor-1, and rich.js incrementally closes SVG tags for flicker-free rendering inside XSS-safe image elements alongside KaTeX and Mermaid.">
<figcaption><b>Figure 34.4</b> Multi-modal input processing, Gemma 4 MTP speculative decoding, and flicker-free live SVG rendering. Attachments are parsed in-browser; model output never enters raw HTML DOM sinks.</figcaption>
</figure>

### 4.1 Gemma 4 NVFP4 + MTP Speculative Decoding

On `thor-1`, `nvidia/Gemma-4-26B-A4B-NVFP4` is paired with its dedicated Multi-Token Prediction assistant model (`google/gemma-4-26B-A4B-it-assistant`) drafting **3 speculative tokens** per decode step. Because the active target model verifies all candidate tokens in a single parallel forward pass (reading model weights from LPDDR5X once instead of three times), structured outputs such as Rust code, LaTeX equations, and SVG XML syntax achieve substantial speedup, reaching **~55 tok/s** at a full **262,144-token** context window.

### 4.2 Client-Side Multi-Modal Ingestion and Flicker-Free Live SVG Rendering

1. **Local Document Parsing:** When a user attaches a multi-page PDF or image via the composer paperclip, `attachments.js` executes **PDF.js** entirely within the client browser to extract reading-order text and rendered page images before transmitting the standard multi-modal OpenAI payload over Tailscale Funnel.
2. **Progressive Live SVG Closure (`rich.js`):** Rather than waiting for a multi-kilobyte ` ```svg ` code block to finish generating, `markdown.js` and `rich.js` recognize an open SVG fence on every Server-Sent Event (SSE) chunk. `closeSvg()` truncates after the last complete XML tag, synthesizes closing tags for any unclosed container elements (`<g>`, `<defs>`, `<svg>`), and preloads the resulting SVG blob into an off-screen `Image` object. Only after the browser validates the frame does `rich.js` swap it onto the single visible `<img>` node, guaranteeing zero flicker and graceful fallback to the last valid frame if an intermediate chunk is syntactically incomplete.
3. **XSS Isolation Invariant:** All prose, code blocks, KaTeX math formulas, and Mermaid diagrams are built via safe DOM APIs (never `innerHTML`). Rendering generated SVG exclusively through `<img src="blob:...">` enforces the browser's native image sandbox: inline `<script>` elements, external resource loads, and parent-document DOM access are categorically disabled by the rendering engine (verified in CI by `jetson-thor/web/tests/attachments.mjs` against an injected `<script>parent.HACKED=1</script>` test fixture).

### 4.3 Sovereign Browser Chat Prompt Playbook (Private Web Search, Think & Paper-to-SVG)

With **Think** enabled and **Web** routed through self-hosted `127.0.0.1:8888` SearXNG, **Thor Tigress Cub** turns a private home GPU into a zero-tracking research, career, and visual-learning workbench. Every prompt below is ready to paste verbatim during live demos or daily work.

#### 1. Live Career & Job Search Radar (Ranked Table + Direct Career Links + Match Score)
Toggle **Web ON** and **Think ON** (optionally attach your resume PDF via the paperclip so Gemma 4 scores against your exact background, never sending your resume to a third-party cloud):

```text
Search live official company career pages and ATS boards (Greenhouse, Lever, Workday, Google Careers, NVIDIA Careers, Meta Careers, AWS) for open Senior / Staff AI Infrastructure, LLM Inference Systems, or Agentic Systems Engineer roles in Seattle, WA or Remote (US) posted recently.

Rules:
- Use ONLY real URLs returned by web search; never invent or guess a career URL.
- Score every role from 0 to 100 against this profile (or my attached resume PDF): Rust / Python / C++, vLLM / TensorRT-LLM / CUDA inference optimization, distributed GPU clusters, and agentic coding harnesses.
- Return a single ranked Markdown table sorted highest Match % first with columns:
  | Rank | Match % | Company & Role | Location / Comp (if listed) | Direct Career Link | Key Match & Gap |
- Format every link as a direct clickable Markdown link (`[Career Page](https://...)`).
- Finish with 3 concise bullets recommending the top 2 roles to prioritize today and one targeted resume tweak for each.
```

#### 2. Research Paper Explainer + Live Material Design 3 SVG Diagram (Attach Any PDF)
Attach a research paper PDF via the paperclip (extracted locally in-browser by PDF.js), turn **Think ON**, and paste:

```text
Read the attached research paper carefully.

Part 1 - Executive Synthesis (concise):
- Summarize in 4 sharp bullets: (1) Core Problem, (2) Key Algorithmic Mechanism, (3) Primary Mathematical Objective or Complexity Bound (use LaTeX `$$...$$`), and (4) Headline Empirical Result.

Part 2 - Live Material Design 3 Visual Architecture (` ```svg ` block, `viewBox="0 0 1000 540"`):
Draw a clean, publication-grade visual diagram explaining the paper's core pipeline so a reader grasps it in 10 seconds. Adhere strictly to Material Design 3 tokens and layout hygiene:
- Canvas & Surfaces: Light tonal background `#F8FAFD`, elevated rounded cards (`rx="16"`, fill `#FFFFFF`, stroke `#DCE3EE`, subtle `<feDropShadow>`), clear header bar (`y=0..68`) with title + pill badges.
- Color Roles: Primary `#1A73E8` (core compute / model blocks), Secondary `#0F9D58` (verified outputs / metrics), Tertiary `#E37400` (attention / routing / memory bottleneck), Neutral Ink `#1F2937` (titles) and `#4B5563` (subtitles).
- Layout & Connectors: Strict 3-column or left-to-right grid with >= 24px gutters, crisp orthogonal connectors with `<marker id="arrow">` arrowheads, clean sans-serif font stack (`Inter, Roboto, system-ui, sans-serif`), and short wrapped labels (`<= 32` chars per line so text NEVER overflows a card or collides with arrows).
- Include one compact bottom callout strip summarizing the paper's key speedup or theoretical bound.
```

#### 3. Live Tech Stack & Release Benchmark Comparison (Web ON + Think ON)
Everyday engineering research (framework versions, quantization flags, breaking changes) with live citations instead of stale training-cutoff guesses:

```text
Search current official GitHub releases and documentation to compare vLLM, SGLang, TensorRT-LLM, and llama.cpp for serving Gemma 4 with speculative decoding (MTP) and 4-bit/FP8 quantization.

Return:
1. A ranked Markdown table:
   | Engine | Latest Release | Gemma 4 + MTP Support | Quantization (NVFP4/FP8/GGUF) | Best Hardware Target | Official Source |
2. Direct clickable links to the verified release notes or docs for every row.
3. A 3-bullet decision rule explaining which engine to pick for Jetson/Blackwell, Colab A100, and MacBook Apple Silicon.
```

#### 4. Private Hardware / Shopping Price-vs-Spec Audit (Web ON + Think ON)
Everyday consumer or workstation buying research without feeding your purchase intent into ad-retargeting profiles:

```text
Search current retail listings and independent technical reviews for the top 5 portable NVMe SSDs or USB4 enclosures (2 TB to 4 TB) for fast local LLM weight transfers and backups.

Return a ranked Markdown table sorted by Value Score (0-100):
| Rank | Score | Model | Sustained Write / Interface | Street Price (USD) | Known Gotchas (Thermal / Controller) | Verified Link |

Follow with a 2-sentence bottom-line pick for (a) lowest cost per TB and (b) highest sustained throughput for 30+ GB model weights.
```

#### 5. Local Tech Events, Meetups & Conference CFP Radar (Web ON + Think ON)
Live community discovery grounded in current web listings:

```text
Search for upcoming AI, Systems Engineering, Rust, Kubernetes, and Google Developer Group (GDG) meetups, hackathons, or conference CFPs in Seattle / Bellevue / Eastside (or virtual) over the next 60 days.

Return a chronological Markdown table:
| Date | Event / Conference | Topic Focus | Location / Cost | CFP or RSVP Deadline | Direct Clickable Link |

Include only verified upcoming events returned by web search (no expired dates), and highlight the top 2 highest-signal events for engineers building local AI systems.
```

---

## 5. Art Generation Benchmark & Live Animated SVG Showcase

Unlike raster diffusion pipelines (which require swapping multi-gigabyte U-Net/DiT weights into GPU memory and produce static bitmaps), generating animated SVG directly through Gemma 4 reuses the **same resident LLM weights**, emits inspectable and infinitely scalable vector source code, and streams progressively onto the canvas as tokens arrive.

Figure 34.5 demonstrates the target visual standard rendered cleanly in-browser as a single self-contained, animated SVG that synchronizes a 28-second living day-to-night cycle, aurora borealis ribbons, Mount Rainier alpenglow, downtown Seattle landmarks, Lake Washington reflections, a cruising Washington State Ferry, passing rain and rainbow, and four-season shoreline foliage.

<figure>
<img src="figures/seattle-rainier-showcase.svg" alt="Animated vintage Pacific Northwest travel poster illustration of Seattle, Lake Washington, and Mount Rainier with a living day-to-night sky, aurora borealis, Space Needle with blinking red beacon, rotating Great Wheel, cruising green-and-white Washington State Ferry, passing afternoon rain and rainbow, and grounded Douglas firs beside seasonal maple and cherry trees.">
<figcaption><b>Figure 34.5</b> Reference live-animated SVG artwork: <i>Seattle, Lake Washington, and Mount Rainier</i> (vintage Pacific Northwest travel poster meets Firewatch). All celestial arcs, weather transitions, ferry motion, Great Wheel rotation, and four-season foliage cycles run natively in CSS and SMIL with zero JavaScript.</figcaption>
</figure>

### 5.1 Reproducible Art Generation Prompts

#### Option A: Direct Live Streaming SVG in Thor Tigress Cub (enable **Think**)

Turn **Think** on so Gemma 4 plans coordinates before emitting XML, then paste:

```text
Write a quick one-sentence intro, then create a rich, showcase-quality animated SVG (`viewBox="0 0 1000 540"`) of Seattle, Lake Washington, and Mount Rainier in the bold, atmospheric, layered vector art style of a vintage Pacific Northwest travel poster meets Firewatch.

Strict composition & craft rules (no placeholders, no shortcuts):
- Use `<clipPath id="clip-sky">` (`y=0..356`) and `<clipPath id="clip-lake">` (`y=356..540`), grounding Mount Rainier and the entire Seattle skyline cleanly on `y="356"`. Place the Washington State Ferry strictly ON the lake around `y="386..424"` (never at `y=0`).
- Palette & 28s day-to-night cycle: Place Sunrise (`#5E6E9E -> #E5987E -> #FFD8A8`) as the always-visible base rect, then stack three `<linearGradient>` rects on top with non-overlapping `28s linear infinite` opacity `@keyframes`: Day (`#2D6DB8 -> #6EB0DF -> #CFE8F7`, visible 24%-52%), Sunset (`#2D235A -> #A84A76 -> #E87D4B -> #F7BA63`, visible 60%-72%), and Night (`#070B19 -> #111C38 -> #1E3052`, visible 78%-94%). Never animate CSS `--var` variables, never hide layers with static `opacity: 0`, and never add an opaque black rect.
- Composition left-to-right: Seattle skyline on the left (`x=98..515`) in deep slate-indigo (`#181C2E`, `#121626`) with Columbia Center setbacks, Smith Tower pyramid, curved cubic-Bezier hourglass Space Needle (`x=211`) with double-deck saucer, tall spire, and blinking `#FF3B30` beacon, rotating 16-spoke Great Wheel (`cx=498, cy=326, r=23`) on A-frame piers, and crisp `#FFE08A` night windows strictly inside each building (`top_y < y < 350`).
- Mount Rainier on the right (`x=404..986`): Distant hazy Cascade ridge behind, broad-shouldered volcanic massif (`#6F86A8 -> #344564`) rising to a jagged 3-peak summit (`y=154..164`), serrated snowcap (`#FFFFFF -> #D7E6F5`) with 3 angled slate-blue glacier shadow facets (`#8EA6C9`, `#7D96BC`, `#6A83AA`), sunrise/sunset pink alpenglow (`#FFB4C6 -> #FF8C69`), and two curved misty foothills (`#3B4968`, `#27324C`) grounding the base.
- Sky atmosphere & weather: Arcing glowing sun (`<feGaussianBlur>`), night crescent moon, twinkling stars, soft blurred green-violet aurora ribbons (`#34D399 -> #6EE7B7 -> #A78BFA`), multi-stop shaded volumetric clouds (`#FFFFFF -> #FDE2C8 -> #94A3B8`), brief afternoon diagonal rain, and a soft blurred translucent rainbow arching over Rainier.
- Lake Washington (`y=356..540`): Four sky-synced lake gradients, a soft vertically flipped blurred reflection (`transform="translate(0,712) scale(1,-0.45)" opacity="0.28"`) of Rainier and the skyline, a drifting radial specular glow, horizontal water shimmers, and a detailed green-and-white double-ended Washington State Ferry (`#0F6B43`, `#F8FAFC`, `#15803D`, twin pilot houses, funnel, glowing `#FFE08A` windows, wake line) cruising slowly across.
- Foreground framing (`y=452..540`): Dark sloped left (`x=0..334`) and right (`x=668..1000`) hillsides (`#111A24`, `#0A1018`) lined with swaying 6-tier jagged dark evergreen-slate Douglas firs (`#0E1620`, `#13202C`, `#172734`, no single triangles) beside branching maple/cherry trees whose 5 layered canopy ellipses cycle Spring pink (`#F9A8D4`), Summer green (`#2D8A56`), Autumn orange/crimson (`#E85D2A`), and Winter frost (`#CBD5E1`) with drifting petals, finished with subtle `feTurbulence` lithograph grain (`opacity="0.06"`, `mix-blend-mode:overlay`).
```

#### Option B: Agentic Interactive Art Studio in `openBatarangs` (Algorithmic Procedural Generation + Verification)

Instead of asking an LLM to guess 400 blind coordinates from visual adjectives (*"volumetric clouds"*, *"jagged mountain"*), give **Gemma 4 inside `openBatarangs`** a compact **5-stage procedural art algorithm** to implement in Python, verify with a strict SVG integrity test suite (`unittest`), and render live:

```text
Build a self-contained, zero-dependency, gallery-grade Seattle & Mount Rainier Art Studio in this folder with two Python files (`generate_seattle_art.py` and `test_studio.py`). Implement the 5-Stage Procedural Art Algorithm below in Python to emit BOTH `seattle_poster.svg` (must look complete and animate live standalone with ZERO JavaScript) AND `index.html` (embeds `<svg id="poster-svg" ...>` inline with zero `fetch()` / `DOMParser`).

STAGE 1 - PAINTER'S DEPTH STACK & NON-OVERLAPPING 28s TEMPORAL CYCLE (`viewBox="0 0 1000 540"`, `HORIZON_Y = 356`):
- Define EVERY `<linearGradient>`, `<radialGradient>`, `<filter>`, and `<clipPath>` (`clip-sky`: `0..356`, `clip-lake`: `356..540`) inside `<defs>` BEFORE referencing any `url(#id)`. Never reference an undefined gradient ID.
- Sky & Lake cross-fade: Place Sunrise as the always-visible base rect (`opacity: 1`). Stack Day, Sunset, and Night rects on top using 3 distinct non-overlapping `28s linear infinite` CSS `@keyframes`:
  * `ph-day`: `0%,14%{opacity:0} 24%,52%{opacity:1} 64%,100%{opacity:0}`
  * `ph-sunset`: `0%,50%{opacity:0} 60%,72%{opacity:1} 82%,100%{opacity:0}`
  * `ph-night`: `0%,70%{opacity:0} 78%,94%{opacity:1} 100%{opacity:0}`
- Palette stops:
  * Sky: Sunrise `#5E6E9E -> #E5987E -> #FFD8A8`; Day `#2D6DB8 -> #6EB0DF -> #CFE8F7`; Sunset `#2D235A -> #A84A76 -> #E87D4B -> #F7BA63`; Night `#070B19 -> #111C38 -> #1E3052`.
  * Lake: Sunrise `#F6BE8F -> #B97B84 -> #4A4D6D`; Day `#8BC4E6 -> #3E7FA9 -> #1F4A6D`; Sunset `#F09A59 -> #8B456F -> #2A214A`; Night `#1A2B4C -> #0D172E -> #060A15`.
- NEVER set static `opacity: 0` on `.reveal-layer` inside `seattle_poster.svg`. Keep progressive "Live Draw" reveal CSS strictly inside `index.html`'s outer `<style>` using `@keyframes layerReveal` with `animation-fill-mode: both`.

STAGE 2 - FRACTAL RIDGE SYNTHESIS FOR MOUNT RAINIER (`x=404..986`, grounded at `y=356`):
- Do NOT draw Rainier as a smooth flat-topped Bezier blob. Sample `N = 28` x-coordinates across `[404, 986]` using a broad volcanic Gaussian envelope perturbed by deterministic multi-octave harmonic ridge noise:
  `y_ridge(x) = 356 - 202 * exp(-((x - 700) / 145)^2) - 9*sin(0.06*x) - 5*cos(0.14*x)`
- Derive ALL four mountain layers mathematically from that SAME `(x, y_ridge)` vertex array:
  1. Distant hazy Cascade ridge behind (`#6E7FA3`, `opacity="0.45"`, solid hex fill).
  2. Rainier massif body (`url(#rainier-body)`: `#6F86A8 -> #4B5F82 -> #344564`) closed cleanly down to `y=356`.
  3. Serrated glacier snowcap (`url(#rainier-snow)`: `#FFFFFF -> #D7E6F5`) following the upper vertices down to a jagged sawtooth snowline `y_snow(x) = y_ridge(x) + 46 + 14*sin(0.11*x)` where `y_ridge(x) < 238`, plus 3 angled cool-blue shadow facet polygons (`#8EA6C9`, `#7D96BC`, `#6A83AA`, solid hex fills at `opacity="0.52"`) projecting down-right from the 3 highest peaks, plus a pink-coral alpenglow overlay (`url(#rainier-alpenglow)`: `#FFB4C6 -> #FF8C69`) animated at sunrise/sunset (`0-12%` and `62-72%`).
  4. Two curved misty foothills in front (`#3B4968` at `opacity="0.72"`, `#27324C` at `opacity="0.88"`) grounding Rainier cleanly at `y=356`.

STAGE 3 - SINGLE-PATH CUMULUS CLOUDS, ATMOSPHERE & OPTICALLY CORRECT REFLECTIONS:
- CLOUDS RULE (CRITICAL): NEVER stack multiple ellipses to fake clouds, and NEVER draw circles/ovals wider than `rx=40` in the sky. Draw ONLY 2 compact, flat-bottomed cumulus cloud `<path>` silhouettes (width ~165px, height ~38px, flat base + 4 smooth top cubic-Bezier puffs), filled with vertical gradients `url(#cloud-vol-a)` (`#FFFFFF -> #FDE2C8 -> #94A3B8`) and `url(#cloud-vol-b)` (`#F8FAFC -> #CBD5E1 -> #64748B`), drifting horizontally via CSS `@keyframes translateX(-180px -> 1160px)`.
- Celestial & Weather: 20 twinkling stars (`#FFF9E6`, `r=1.0..1.8`) + 2 soft blurred aurora ribbon `<path>` shapes filled with `url(#aurora-grad)` (`#22D3EE -> #34D399 -> #6EE7B7 -> #A78BFA -> #22D3EE`, NEVER comma-separated hex strings in `stroke=`!) inside `.phase-night`; glowing sun (`r=24`, `#FFF1B8`, `filter="url(#glow-sun)"`) arcing `M90,340 Q500,26 910,340`; night crescent moon `<path>` arcing `M160,150 Q500,40 840,150`; animated afternoon diagonal rain shower (`@keyframes ph-rain` 34%-47%, 35 crisp diagonal `<line>` strokes falling via `@keyframes rain-fall`); and an animated soft blurred translucent rainbow arc (`stroke="url(#rainbow-grad)" stroke-width="18" filter="url(#soft-blur)"`, `@keyframes ph-rainbow` 42%-60%, stops strictly `0%, 25%, 50%, 75%, 100%`).
- Lake Washington (`<g clip-path="url(#clip-lake)">`):
  * Four sky-synced lake gradient rects.
  * Mirrored reflection: ONE inner `<g transform="translate(0, 712) scale(1, -0.45)" opacity="0.28" filter="url(#soft-blur)">` containing ONLY simple silhouette `<path>`s of Rainier and the skyline (NEVER put `clip-path="url(#clip-sky)"` inside this flipped group!).
  * Water specular highlight: ONE soft radial-gradient `<ellipse cx="500" cy="396" rx="230" ry="52" fill="url(#lake-specular)">` shifting horizontally with the sun (NEVER animate a large white circle along the sky path!). Plus 6 thin horizontal `#FFF4D6` shimmer bars (`height="2.4"`).
  * Double-ended Washington State Ferry (`y=386..424`, `@keyframes ferry` `translateX(-170px -> 1120px)`): `#0F6B43` hull, `#F8FAFC` car deck, `#FFFFFF` upper cabin, `#15803D` stripe, twin pilot houses, center green funnel, 7 glowing `#FFE08A` windows, and soft `#E0F2FE` wake line.

STAGE 4 - ORTHOGONAL ARCHITECTURAL SKYLINE (Left `x=98..520`, grounded strictly at `y=356`):
- SKYLINE RULE (CRITICAL): Draw downtown skyscrapers strictly with rectangular `<rect>` towers or orthogonal vertical/horizontal (`V`/`H`) stepped paths (NEVER diagonal triangle mountains for buildings!) in two depth shades (`#181C2E` foreground + `#121626` midground), including Columbia Center's stepped silhouette (`x=250..298, top=208`) and Smith Tower (narrow vertical rectangular shaft topped by a small pyramid roof `#2B314C` + short spire).
- Space Needle (`cx=211`): Draw two symmetric inward-curving cubic-Bezier hourglass tripod legs (`M188,356 C198,320 202,286 196,252 L202,252 C207,286 204,320 198,356 Z` and mirrored right leg) + vertical center core (`x=208.5, y=252, width=5, height=104`) + cross-brace + layered flying-saucer observation deck (`cy=249, rx=28, ry=5.5` + glowing night rim touching the core directly with zero gap!) + tall spire (`y=206`) + blinking `#FF3B30` beacon.
- Waterfront Great Wheel (`cx=498, cy=326, r=23`): Draw DIRECTLY in world coordinates at `(498, 326)` (NEVER wrap in `transform="translate(498, 326)"` which double-offsets `transform-origin`!). Draw static grounded A-frame support legs + ONE rotating `<g class="wheel-spin" style="transform-origin: 498px 326px">` containing outer/inner rim circles, 16 spokes via `math.cos`/`math.sin`, and 16 glowing `#FFD17A` gondola circles.
- Night window grids: `#FFE08A` `2.8x3.2` rects inside `.night-glow`, strictly bounded inside each rectangular tower `[top_y + 6, 350]`.

STAGE 5 - BOTANICAL SILHOUETTES, SEASONAL CYCLING & REFERENTIAL INTEGRITY:
- Grounded dark left (`x=0..334`) and right (`x=668..1000`) shoreline hillsides (`#111A24`, `#0A1018`, base `y=540`).
- Procedural `douglas_fir(x, base_y, h, w, fill)`: 6 asymmetric zig-zag branch tiers per side (apex -> left tips/notches -> trunk base -> right tips/notches -> `Z`, >= 20 vertices) in deep slate-evergreen (`#0E1620`, `#13202C`, `#172734`), placed 3 on left flank (`x=38, 84, 132`) and 3 on right flank (`x=966, 918, 870`, heights `118..182px`). Wrap each fir in `<g class="sway" style="transform-origin:{x}px {base_y}px">` (NEVER generic `transform-origin: bottom`!).
- Procedural `seasonal_tree(x, base_y, h, flip)`: Place ONLY 2 framing trees (one left `x=182`, one right `x=816`) with curved dark `#1E1722` branching trunks and 5 canopy ellipses using CSS classes `.foliage-a`, `.foliage-b`, `.foliage-c` animated smoothly across 28s (`Spring #F9A8D4/#F472B6/#FBCFE8 -> Summer #2D8A56/#1E6F43/#3DA368 -> Autumn #E85D2A/#C9381E/#F59E0B -> Winter #CBD5E1/#E2E8F0/#94A3B8`) + 6 gently drifting petals.
- Subtle lithograph paper grain overlay (`<feTurbulence type="fractalNoise" baseFrequency="0.78" numOctaves="3"/>` + `feColorMatrix saturate 0`, `opacity="0.06"`, `mix-blend-mode:overlay`, `pointer-events="none"`).

Interactive Material Design 3 Studio in `index.html`:
- Clean dark-slate card framing `#poster-svg` at full crisp 1000:540 aspect ratio, with progressive "Live Draw" reveal in `index.html`'s outer CSS only.
- Controls below toggling classes on `#poster-svg`: Time of Day (`Auto Cycle`, `Sunrise`, `Afternoon`, `Sunset`, `Aurora Night`), Season (`Auto`, `Spring`, `Summer`, `Autumn`, `Winter`), `Rain + Rainbow` toggle, `Play / Pause`, `Replay Live Draw`, and `Download SVG`.

2. `test_studio.py`: Automated unittest suite running `generate_seattle_art.py` and strictly asserting:
   - `seattle_poster.svg` parses via `xml.etree.ElementTree`, has `viewBox="0 0 1000 540"`, and contains `@keyframes ph-day`, `@keyframes ph-sunset`, `@keyframes ph-night`, `@keyframes ph-rain`, `@keyframes ph-rainbow`.
   - **Referential & color integrity gate:** Every `url(#id)` referenced anywhere in `seattle_poster.svg` MUST have a matching `id="..."` defined inside `<defs>`, and NO attribute contains comma-separated hex colors (regex `#[0-9A-Fa-f]{6},#`).
   - **Anti-oval / anti-blank / pivot gate:** NO `.reveal-layer` static `opacity: 0` inside `seattle_poster.svg`; NO `<ellipse>` inside the sky (`cy < 356`) with `rx > 40`; NO `transform-origin: bottom` on swaying trees; and the rotating Great Wheel group is NOT nested inside `translate(498, 326)` while also using `transform-origin: 498px 326px`.
   - **Geometric bounds gate:** Ferry sits strictly on Lake Washington (`356 <= y <= 500`), every night building window rect sits strictly inside `[160, 356]`, every Douglas fir path has >= 18 vertices, and rainbow gradient stops are monotonically non-decreasing.
   - `index.html` embeds `<svg id="poster-svg"` inline, contains NO `fetch(` and NO `DOMParser`, and includes `Replay Live Draw` and `Download SVG`.

Run `python3 generate_seattle_art.py` and `python3 -m unittest test_studio.py` until every test passes, then print both the local server command (`python3 -m http.server 8090`) and the Google Colab inline-preview & download snippet.
```

Then view or download the generated studio:

```bash
# On Jetson Thor / laptop: serve live and open http://127.0.0.1:8090
python3 -m http.server 8090
```

```python
# Inside a Google Colab cell: render the interactive studio inline OR download both files
from IPython.display import HTML, display
display(HTML(open("index.html").read()))

from google.colab import files
files.download("seattle_poster.svg")
files.download("index.html")
```

### 5.2 Algorithmic Prompt Engineering: The 5-Stage Creative Art Pipeline

A key practical lesson from benchmarking local Gemma 4 on generative art is that **adjectives fail where compact procedural algorithms succeed**. Telling a model *"draw volumetric clouds, a jagged mountain with glacier shadows, and swaying Douglas firs"* leaves every curve unconstrained, producing predictable visual artifacts: wall-to-wall overlapping oval clouds, flat-topped mountain blobs, undefined `url(#id)` gradients that render solid black, and CSS `transform-origin: bottom` pivots that swing trees sideways across the viewport.

Replacing prose adjectives with a **high-level 5-stage procedural algorithm** gives the model deterministic mathematical structure while keeping creative freedom over lighting and detail:

```text
Algorithm: Procedural Atmospheric Vector Scene (Canvas W x H, Horizon Y_h)
--------------------------------------------------------------------------
Stage 1 (Depth & Temporal Stack):
  Register all <defs> gradients/filters first; stack Base(opacity=1) + 3
  non-overlapping trapezoidal @keyframes envelopes (day, sunset, night)
  so scene luminance never drops to zero.

Stage 2 (Fractal Ridge Synthesis):
  Sample N points along a Gaussian volcanic profile + harmonic ridge noise:
    y(x) = Y_h - A * exp(-((x - x0)/sigma)^2) - sum_k a_k * sin(w_k*x + phi_k)
  Derive body, serrated snow skirt, directional glacier shadow polygons,
  and alpenglow overlay from the SAME vertex array.

Stage 3 (Atmospheric Optics & Single-Path Primitives):
  Render cumulus clouds as ONE closed flat-bottom Bezier <path> per cloud
  with a single vertical scattering gradient (never stacked solid ovals).
  Mirror skyline/mountain into Lake clip via translate(0, 2*Y_h) scale(1, -0.45).

Stage 4 (Parametric Landmarks):
  Express architectural geometry via equations: hyperbolic hourglass tripod
  Beziers (Space Needle), polar spoke loops (cx + r*cos(theta), cy + r*sin(theta)),
  and bounded skyscraper window matrices (top_y + 6 <= y <= Y_h - 6).

Stage 5 (Botanical Silhouettes & Referential Verification Gate):
  Generate 6-tier asymmetric fir polygons with explicit numeric pivots
  (transform-origin: x_i base_y), animate shared seasonal trees via CSS
  palette keyframes, and assert 100% url(#id) referential integrity in unittest.
```

| Observed LLM Art Failure | Why Prose Prompting Causes It | Algorithmic Primitive & Automated Test Fix |
|---|---|---|
| **Giant static ovals plastered across the sky** | *"Volumetric clouds"* triggers loops of 3 stacked `<ellipse>` primitives + invalid `<animate attributeName="cx">` on `<g>`. | Specify a **single flat-bottom Bezier `<path>`** per cloud + CSS `translateX`, and assert `no sky <ellipse> has rx > 40`. |
| **Solid black mountain patches** | Model references `url(#grad-rainier-shadows)` or `url(#grad-rainier-ridge)` without defining them in `<defs>`. | Add a **referential integrity regex test**: every `url(#id)` in the SVG must exist in `<defs>`. |
| **Flat-topped blob mountain** | 4 guessed cubic-Bezier control points flatten the peak. | **Gaussian + harmonic ridge equation** sampled at `N=28` points, driving body, snowline, and glacier facets from one vertex array. |
| **Trees swinging sideways across the screen** | CSS `transform-origin: bottom` in SVG pivots around the entire canvas center `(500, 540)` instead of each trunk base. | Emit per-tree `style="transform-origin:{x}px {base_y}px"` and forbid `transform-origin: bottom` in `test_studio.py`. |
| **Standalone downloaded SVG opens solid black** | Static `.reveal-layer { opacity: 0; }` waits on JS from `index.html`. | Keep progressive reveal strictly in `index.html`'s outer CSS (`animation-fill-mode: both`) and assert zero static `opacity: 0` on reveal layers inside the SVG. |

### 5.3 Why Browser Chat Alone Is Not Fully Reliable (Single-Shot Chat vs. Agentic Harness)

Comparing Option A (Thor Tigress Cub browser chat) against Option B (`openBatarangs` agentic execution) exposes a fundamental boundary in local LLM systems engineering: **an autoregressive text stream has no runtime feedback loop**.

| Failure Mode | Browser Chat (Single-Shot SVG Stream) | `openBatarangs` Agentic Procedural Harness |
|---|---|---|
| **Spatial & coordinate drift** | Model must hold dozens of raw pixel coordinates in attention; objects routinely detach from the horizon (for example, drawing a ferry at `y=0` in the sky). | Shared constants (`HORIZON_Y = 355`, `FERRY_Y = 420`) enforce geometric alignment mathematically in Python. |
| **Geometric shortcutting** | Under token pressure, models emit single-triangle pines (`<!-- Simple tree -->`) and sparse window counts. | Procedural loops (`for tier in range(6)`, `math.cos`/`math.sin` spokes, window grids) generate hundreds of precise vertices cleanly in ~150 lines of code. |
| **Silent syntax & CSS bugs** | Broken XML tags, un-interpolated CSS `--var` keyframes, or unclosed elements fail silently in chat with no verification pass. | Sandboxed execution runs the script, parses the output via `xml.etree.ElementTree`, and blocks completion at the **Finish Gate** until verification exits `0`. |
| **Live user experience** | Instant progressive stroke-by-stroke rendering via `rich.js`; ideal for quick diagrams and interactive ideation. | Deterministic, repeatable, version-controlled artifact generation suited for production assets and engineering work. |

> **Key presentation takeaway:** Browser chat is the right interface for rapid multi-modal ideation, Q&A, PDF reading, and live progressive sketches. Reliable engineering artifacts require an **agentic state-machine harness** (`openBatarangs`) that turns generation into **code + sandboxed execution + deterministic verification**.

> **Why this prompt is a rigorous engineering benchmark:** Generating a coherent scene of this complexity stresses five distinct capabilities simultaneously: (1) geometric grounding along a shared horizon coordinate, (2) organic multi-vertex path synthesis (curved Space Needle tripod legs, jagged multi-tiered Douglas firs, glacier facets), (3) coordinated multi-layer keyframe timing across sky, lake reflections, rain, rainbow, and night windows, (4) clean XML tag closure compatible with incremental live rendering, and (5) sustained token throughput under MTP speculative decoding.

---

## 6. Sandboxed Agentic Execution and Private Web Grounding

Figure 34.6 illustrates how **openBatarangs**, a single static Rust 2024 terminal coding agent, operates identically across both the on-premises Jetson Thor cluster (Path A) and an ephemeral Google Colab A100/G4 runtime (Path B).

<figure>
<img src="figures/sovereign-agentic-colab.svg" alt="Two execution paths for openBatarangs: Path A connects over Tailscale WireGuard with Linux bubblewrap OS sandboxing to thor-tigress-agent, local SearXNG, and the 100 GbE Thor cluster; Path B launches Gemma 4 31B Dense in FP8 or NVFP4 with MTP speculative decoding on Google Colab via a single command.">
<figcaption><b>Figure 34.6</b> Dual execution paths sharing one Rust agent harness: sovereign desk execution with OS sandboxing and private SearXNG (Path A), and zero-hardware Google Colab cloud burst with Gemma 4 31B Dense (Path B).</figcaption>
</figure>

### 6.1 OS-Level Execution Containment (`openBatarangs`)

Autonomous coding agents execute arbitrary shell commands (`cargo test`, `pytest`, `git diff`). Relying solely on prompt-level instructions to prevent unintended filesystem damage is insufficient. `openbatrangs` enforces deterministic operating-system isolation:

- **Kernel Sandbox (`minimal-harness.pdf`):** On Linux, every shell invocation runs inside **`bubblewrap` (`bwrap`)** Linux namespaces without root, mounting the host read-only with no network and no secrets while restricting writes exclusively inside the project folder (macOS uses `sandbox-exec`). A startup probe (`run_sandboxed("true")`) halts the harness if isolation is unavailable, plain filename validation rejects traversal paths such as `../../.bashrc`, and benchmark measurements show **~15 ms** added overhead with **0 of 12 escape attempts** leaving the sandbox.
- **Isolated State & Confirmation Gates:** `$HOME` and package caches are redirected into `.agent/` inside the project folder; standard input is closed; commands execute under strict wall-clock timeouts; destructive commands (`rm`, `git reset --hard`) always require interactive human confirmation, and `--read-only` / `/mode plan` disables all writes and shell execution completely.
- **Hardware Observability:** When connected to `thor-tigress-agent`, `openbatrangs` polls `/v1/system` to render live Blackwell GPU utilization, wattage, temperature, memory occupancy, and decode speed (`tok/s`) directly inside the terminal UI alongside folded reasoning steps (`<|channel>thought`).

### 6.2 Private Web Grounding (`SearXNG`)

When live technical documentation, crate versions, or recent release notes are required, both Thor Tigress Cub (`Web` toggle) and `openbatrangs` (`web_search`, `web_read`) query a self-hosted **SearXNG** instance bound strictly to `127.0.0.1:8888`. The gateway supports recency filtering (`day`, `week`, `month`, `year`) and up to eight autonomous search-and-fetch rounds (`fetch_page_content_recursive`), returning grounded citations without associating user queries with any commercial AI account.

### 6.3 Deterministic Agent State Machine (`enum State`) & Gemma 4 Fit

<figure>
<img src="figures/sovereign-state-machine.svg" alt="openBatarangs deterministic Rust enum State machine diagram showing Ask, Stream, Reply, RunTools, four self-healing guards (EmptyTurn, Cut, Runaway, BrokenCall), the Finish Gate, the Rust enum definition, and four reasons Gemma 4 excels inside this harness.">
<figcaption><b>Figure 34.7</b> The <code>openbatrangs</code> state machine and why Gemma 4 aligns with its transition invariants.</figcaption>
</figure>

```rust
enum State {
    Ask,
    Stream,
    Reply(Turn),
    RunTools(Turn),
    EmptyTurn,
    Cut,
    Runaway,
    BrokenCall,
    Answer(String),
    Finish(String),
    AskUser(Question),
    GiveUp,
}
```

### 6.4 Programming-Language Function-Call Blocks (`<calls>`) and Typed Soundness

In the `openbatrangs` call-block design (`obr-exp/src/agent/call_block.rs` and `format-bench/FORMAL.md`), the model receives **no JSON tool definitions**. Instead, it invokes tools exactly like a programming language, writing function calls with named parameters and optional triple-quoted `"""..."""` verbatim strings inside one plain-text `<calls>` block:

```text
<calls>
read_file(path="src/lib.rs");
edit_file(path="src/lib.rs", old="""fn f() {}""", new="""fn f() -> i32 { 1 }""");
run_command(command="cargo test");
</calls>
```

Because `<calls>` and `</calls>` are plain text rather than model-specific special tokens, server-side tool parsers never strip them and the harness remains independent of backend engine quirks. Its EBNF grammar over strings, verbatim blocks, lists, integers, and booleans is compact and unambiguous:

```ebnf
block    = "<calls>" , call , { call } , ( "</calls>" | end of reply ) ;
call     = name , "(" , [ argument , { "," , argument } , [ "," ] ] , ")" , [ ";" ] ;
argument = name , "=" , value ;
value    = string | verbatim | list | integer | boolean ;
list     = "[" , [ value , { "," , value } , [ "," ] ] , "]" ;
```

Four formal properties hold by construction over the closed 11-tool set \\(T\\) (9 environment tools \\(T_E\\) plus `ask_user` and `finish`):

1. **Shell Simulation & Completeness (Proposition 1):** Every environment tool \\(t \in T_E\\) can be simulated by `run_command` inside the same sandbox, so \\(R\_{T\_E}(s\_0) = R\_{\\{\mathsf{run\\_command}\\}}(s\_0)\\). The remaining 8 typed tools exist for precision, safety, and lower error cost rather than extra reachability.
2. **LL(1) Linear-Time Parsing (Proposition 2):** Over a longest-match lexer, the `<calls>` grammar is **LL(1)**, unambiguous, and recognized in **\\(O(n)\\)** time by a recursive-descent parser (`call_block.rs`).
3. **Exact Encoding Size Savings (Proposition 3):** Compared against compact JSON \\(J(c)\\) for a call \\(c\\) with \\(m \ge 1\\) arguments:

   \\[
   |J(c)| - |B(c)| = 24 + m + \sum_{i=1}^{m} \bigl(|e_J(v_i)| - |e_B(v_i)|\bigr)
   \\]

   With `"""..."""` verbatim strings, file contents require zero escaping of newlines, quotes, or backslashes, saving at least \\(L - 1\\) characters on an \\(L\\)-line source file and shrinking syntax token count \\(\ell\\) under \\(\Pr[\text{well formed}] = (1 - p)^{\ell} \approx e^{-p\ell}\\).
4. **Typed Boundary Soundness (Proposition 4):** Every parsed call passes through `Tool::from_call` into a closed Rust `enum Tool` with zero `unwrap`/`expect`/`panic!` on the runtime path. Unlike CodeAct, **model text is never executed directly as code**; an exhaustive Rust `match` guarantees every accepted call denotes exactly one typed action.

Runtime guards and compatibility layers complete the harness (`ch01_agent_loop.md` and `gemma_call.rs`):

- **Dynamic Output Budget (`State::Cut`):** Computes \\(\mathsf{max\\_tokens} = \operatorname{clamp}\bigl(W - \lceil P / 4 \rceil - 128,\ 1024,\ 16384\bigr)\\) from context window \\(W\\) and prompt character length \\(P\\); replies cut at `finish_reason: "length"` are dropped rather than partially run.
- **Stream-Time Runaway Watchdog (`State::Runaway`):** Monitors the trailing 400 bytes during `State::Stream` and aborts immediately if any substring of \\(\le 32\\) bytes repeats consecutively.
- **Gemma 4 Native Recovery & Repeat Guard:** When running against engines using Gemma 4's native `<|tool_call>call:f{k:<|"|>v<|"|>}<tool_call|>` format, `gemma_call.rs` recovers complete calls that leak into plaintext; identical consecutive calls warn on the 3rd repeat and stop on the 5th. Small checkpoints used zero-shot on `<calls>` can blend native and block syntax (observed on Gemma 4 12B), motivating targeted fine-tuning on the block grammar.

---

## 7. Reproducible Deployment: Google Colab Gemma 4 31B Dense

Readers who do not own a Jetson AGX Thor can reproduce the full agentic coding workflow with **Gemma 4 31B Dense** on a Google Colab **A100 80 GB** or **G4 (RTX PRO 6000 96 GB)** runtime using a single command.

### 7.1 Why Gemma 4 31B Dense for Cloud-Burst Agentic Coding

Whereas the Jetson Thor favors **Gemma 4 26B-A4B (MoE)** to maximize decode speed on a 273 GB/s unified memory bus, a Colab A100 80 GB provides ~2,000 GB/s HBM2e bandwidth (~7.3× higher). That headroom allows **Gemma 4 31B Dense**, where all 31 billion parameters participate in every generated token, to execute rapidly while maintaining tighter adherence to complex multi-file edits, tool-call JSON schemas, and long-horizon reasoning across a full **262,144-token** context window.

### 7.2 Single-Command Installation and Startup (Pure vLLM on Any Colab GPU)

Open Google Colab with **any** NVIDIA GPU runtime (**T4 16 GB free tier**, **L4 24 GB**, **A100 40 GB / 80 GB**, **H100 80 GB**, or **G4 96 GB**), open Colab's integrated terminal (bottom-left toolbar), and execute:

```bash
curl -fsSL https://raw.githubusercontent.com/arpanpathak/openbatrangs/main/colab/gdg_gemma31b_demo.sh | bash
```

The launcher queries `nvidia-smi` (VRAM + CUDA compute capability) and serves **native vLLM** with prefix caching, chunked prefill, and Gemma 4's native reasoning/tool-call parsers on **every** GPU tier (no slow Ollama fallback):

| Detected Colab GPU | VRAM | vLLM Gemma 4 Checkpoint & Quantization | Speculative MTP / Context |
|---|---|---|---|
| **Free T4 / V100 / P100** | 16 GB | `google/gemma-4-12B-it-qat-w4a16-ct` (9.6 GiB QAT W4A16, `--dtype half` on `sm_75`) | 16,384 ctx |
| **L4 / RTX 4090** | 24 GB | `cyankiwi/gemma-4-26B-A4B-it-AWQ-4bit` (16.0 GiB MoE W4A16 Marlin + FP8 KV) | MTP 3-tok draft / 32,768 ctx |
| **A100 40 GB / A6000** | 40-48 GB | `google/gemma-4-31B-it-qat-w4a16-ct` (21.7 GiB QAT W4A16 Marlin + FP8 KV) | MTP 3-tok draft / 65,536 ctx |
| **A100 / H100 80 GB** | 80 GB | `google/gemma-4-31B-it` (`--quantization fp8`, 31 GB) | MTP 3-tok draft / 262,144 ctx |
| **G4 (RTX PRO 6000)** | 96 GB | `nvidia/Gemma-4-31B-IT-NVFP4` (30.4 GiB native Blackwell NVFP4) | MTP 3-tok draft / 262,144 ctx |

*(The dedicated A100-only vLLM script also remains at `colab/gemma31b.sh`.)*

### 7.3 vLLM Serving Flags and Architectural Rationale

| Flag | Purpose in Agentic & Multi-Modal Loops |
|---|---|
| `--quantization fp8` *(A100 80 GB)* | Converts 16-bit weights (~62 GB) to FP8 (~31 GB) at load time, halving per-token memory reads and leaving ~45+ GB for KV cache. *(G4 96 GB loads `nvidia/Gemma-4-31B-IT-NVFP4` natively.)* |
| `--speculative-config '{"method":"mtp","model":"google/gemma-4-31B-it-assistant","num_speculative_tokens":3}'` | Activates Multi-Token Prediction speculative decoding: drafts 3 tokens ahead and verifies in a single parallel pass. |
| `--max-model-len 262144` | Unlocks Gemma 4's full 262K-token context for large codebases and multi-page PDFs. |
| `--enable-chunked-prefill --enable-prefix-caching` | Reuses the KV cache of the system prompt, tool definitions, and prior conversation turns across multi-step agent loops so each step processes only the newly appended tool output. |
| `--reasoning-parser gemma4 --enable-auto-tool-choice --tool-call-parser gemma4` | Separates <code>&lt;&#124;channel&gt;thought</code> reasoning tokens from final answers and emits structured OpenAI tool-call deltas consumed natively by `openbatrangs`. |
| `setsid nohup ...` | Detaches vLLM into its own process session so closing or restarting the `openbatrangs` TUI reconnects to the warm server in `< 1 s`. |

---

## 8. Live Demonstration Protocol (15-Minute GDG Runbook: 11 Min Demo + 4 Min Q&A)

> **Pre-talk warm-up (T - 15 min):** Open three browser tabs before taking the stage: **Tab 1** = this chapter in fullscreen slide mode (`F`), **Tab 2** = Thor Tigress Cub (`https://voltforge.tech/thor-tigress-cub`, Gemma 4, **Think** ON), **Tab 3** = Google Colab with `vllm-gemma4` warm, `openbatrangs --no-sandbox` open in `/content/project` with `/yolo` toggled on, and the left notebook cell pre-filled with `display(HTML(open("index.html").read()))`. Overlapping generation in Tab 3 with live chat in Tab 2 eliminates all dead airtime.

1. **0:00 - 2:30 | Sovereign Architecture Hook (Tab 1, Slides 1-3):** Narrate zero cloud APIs, zero open home firewall ports, 5 Jetson AGX Thors on 100 GbE + Tailscale WireGuard, the 6-engine plane, and Gemma 4 26B-A4B NVFP4 + MTP 3-tok draft (~55 tok/s at 262K context).
2. **2:30 - 3:00 | Kick Off Autonomous Agent Early (Tab 3, Colab `openBatarangs` in `/yolo`):** Paste the **Stage 1 - Stage 5 Algorithmic Option B prompt** from Section 5.1 into `openbatrangs` (running Gemma 4 31B QAT + MTP at ~85 tok/s on A100). Point out live `drafting write_file` + GPU wattage/tok/s telemetry, then let it build and run `unittest` in the background while you demo browser chat.
3. **3:00 - 6:00 | Sovereign Browser Chat: Live Web Search, PDF-to-SVG & Streaming Art (Tab 2, Thor Tigress Cub):**
   - **Private Web Search (60s):** Toggle **Web ON** (`127.0.0.1:8888` SearXNG) and run the **Job Search Radar** prompt (Section 4.3) to stream a ranked table with Match % and direct clickable career links.
   - **Paper-to-Material-SVG or Live Streaming Art (120s):** Attach a research paper PDF with the **Material Design 3 SVG** prompt (Section 4.3) or paste **Option A** (Section 5.1) so the audience watches `rich.js` paint vector paths live inside XSS-safe `<img src="blob:...">`. Call out the limit: raw browser chat has no runtime verification loop.
4. **6:00 - 8:30 | The Reveal: Verified Interactive Art Studio (Tab 3, Colab `openBatarangs`):** Switch back to Colab where `openbatrangs` has passed `test_studio.py` (XML validity, 100% `url(#id)` integrity, zero sky ovals, grounded horizon) and cleared the **Finish Gate**. Click **Run** on the left `display(HTML(open("index.html").read()))` cell (or serve locally via `python3 -m http.server 8090`), click **Replay Live Draw**, and toggle **Sunrise / Sunset / Aurora Night**, **Spring / Autumn**, and **Rain + Rainbow** live on stage.
5. **8:30 - 11:00 | Under the Hood: Rust Harness + Algorithmic Prompting (Tab 1, Slides 5-6):** Close on the deterministic Rust `enum State` machine, `bubblewrap` OS containment (~15 ms overhead, 0/12 escapes), LL(1) `<calls>` blocks, and Section 5.2's core takeaway: **adjectives fail on LLM art; compact 5-stage procedural algorithms + `unittest` gates turn local Gemma 4 into a reliable engineering engine.**
6. **11:00 - 15:00 | Q&A (4 Minutes):** Address audience questions using Section 9's FAQ (Tailscale WireGuard vs Headscale, horizontal cluster isolation vs 100 GbE tensor sharding, `blob:` XSS isolation, and local hardware economics).

---

## 9. Frequently Asked Questions (FAQ) & Engineering Objections

<details class="iso-faq" open>
<summary>1. Doesn't Tailscale rely on a third-party coordination server? How is that genuinely sovereign, and can Tailscale read my prompts?</summary>
<p><strong>Short answer:</strong> Tailscale coordinates WireGuard public keys and NAT traversal endpoints only; it never holds your private keys and cannot inspect peer-to-peer WireGuard payloads (<code>Noise_IK</code> + ChaCha20-Poly1305).</p>
<p>For <strong>Tailscale Funnel</strong> (public browser access to Thor Tigress Cub), traffic is TLS-encrypted end-to-end from the user's browser directly to <code>tailscaled</code> running on <code>thor-1</code>, which provisions and holds its own Let's Encrypt private key locally on the Jetson. Tailscale's Funnel ingress forwards opaque TLS ciphertext without terminating it. Operators requiring zero external coordination plane whatsoever can substitute <strong>Headscale</strong> (self-hosted open-source control server) using the exact same WireGuard client stack.</p>
</details>

<details class="iso-faq">
<summary>2. Five Jetson AGX Thors hold 610 GiB of usable unified memory over 100 GbE. Why not shard a 400B parameter model across all five nodes with tensor parallelism?</summary>
<p><strong>Arithmetic dictates horizontal role isolation over Ethernet tensor parallelism.</strong> Each Thor reads local LPDDR5X at <strong>273 GB/s</strong>. A 100 GbE (4 × 25 GbE LACP) link delivers at most <strong>12.5 GB/s</strong> (~22× slower) plus microsecond Ethernet/TCP latency on every layer's all-reduce barrier. Sharding a single forward pass across Ethernet turns GPU compute idle while waiting on network synchronization.</p>
<p>Keeping every model whole inside one node's 122 GiB unified pool preserves full 273 GB/s local decode speed while the 100 GbE switch scales what actually matters in practice: serving multiple distinct models concurrently (<code>thor-1</code> Gemma 4, <code>thor-2</code> Qwen3.6, <code>thor-3</code> Nemotron), isolating QLoRA fine-tuning on <code>thor-4</code> so training never degrades chat latency, and running fast multi-gigabyte model/checkpoint syncs across nodes.</p>
</details>

<details class="iso-faq">
<summary>3. Why run Gemma 4 26B-A4B (MoE) on the Jetson Thor but Gemma 4 31B Dense on Google Colab?</summary>
<p>Decode latency on any single-user LLM server is governed by <code>active_weight_bytes / memory_bandwidth</code>. On a Jetson Thor (273 GB/s), <strong>Gemma 4 26B-A4B</strong> activates only ~4B parameters per token, yielding interactive <strong>~55 tok/s</strong> with MTP speculative decoding at 262K context. On a Google Colab <strong>A100 80 GB</strong> (~2,000 GB/s HBM2e, 7.3× higher bandwidth) or <strong>G4 96 GB</strong>, <strong>Gemma 4 31B Dense</strong> (31 GB in FP8) runs smoothly while engaging every parameter on every token, producing stronger multi-step reasoning and tool-calling reliability on long agentic coding sessions.</p>
</details>

<details class="iso-faq">
<summary>4. Why does Multi-Token Prediction (MTP) speculative decoding deliver such high gains on code and SVG art generation?</summary>
<p>Both systems code (Rust/Python) and SVG vector markup exhibit high local predictability: XML tags, attribute syntax, closing brackets, indentation, and repeated geometric motifs. The lightweight draft head (<code>google/gemma-4-*-it-assistant</code>) proposes 3 candidate tokens at negligible memory cost, and the target model verifies all 3 in a single parallel matrix pass while reading its weights from memory once. When acceptance rates are high (as in code and SVG), effective tokens per second scale sharply without altering the exact output distribution.</p>
</details>

<details class="iso-faq">
<summary>5. Security critique: If the model streams raw SVG into a browser and executes shell commands in openBatarangs, what prevents XSS or destructive RCE from prompt injection?</summary>
<p>Two orthogonal defense-in-depth boundaries enforce containment independent of model alignment:</p>
<ul>
<li><strong>Browser XSS Isolation (Thor Tigress Cub):</strong> Formatted chat output is constructed purely through DOM node creation (never <code>innerHTML</code>). Live SVGs are loaded exclusively via <code>&lt;img src="blob:..."&gt;</code>, where browsers strictly prohibit script execution, external network fetches, and parent DOM access. Automated browser tests in <code>jetson-thor/web/tests/attachments.mjs</code> explicitly assert that an injected <code>&lt;script&gt;parent.HACKED=1&lt;/script&gt;</code> inside an SVG block cannot execute.</li>
<li><strong>OS Execution Sandbox (openBatarangs):</strong> Shell commands execute inside Linux <code>bubblewrap</code> (<code>bwrap</code>) or macOS <code>sandbox-exec</code> with writes restricted exclusively to the project folder, <code>$HOME</code> redirected to <code>.agent/</code>, closed stdin, strict timeouts, and mandatory interactive confirmation before destructive commands (<code>rm</code>, <code>git reset --hard</code>) or file writes when <code>--confirm</code> is enabled.</li>
</ul>
</details>

<details class="iso-faq">
<summary>6. Economics: A Jetson AGX Thor costs thousands upfront. When does local hardware actually beat cloud API subscriptions?</summary>
<p>Be honest about the break-even curve. For light, occasional chat, metered cloud APIs cost less. Local sovereign hardware wins decisively under four common engineering conditions: (1) <strong>Confidential IP / regulated data</strong> where sending code, legal documents, or medical/enterprise PDFs to third-party APIs is prohibited; (2) <strong>Long-context agentic loops</strong> where 40 steps at 100K-262K context quickly accumulate significant per-task token charges; (3) <strong>Unthrottled batch evaluation, distillation, and fine-tuning</strong> with zero rate limits; and (4) <strong>Low operating power</strong>: one Thor draws 40-130 W (~$0.01-$0.02/hr in the Pacific Northwest) and serves an entire invited team with fixed capex.</p>
</details>

<details class="iso-faq">
<summary>7. Because CPU and GPU share 128 GB unified LPDDR5X on the Thor, what prevents a 262K KV cache from causing a Linux OOM crash?</summary>
<p><code>thor-tigress-serve</code> computes explicit memory budgets (<code>model_weights + pre-allocated KV cache for max_ctx × concurrent_slots</code>) prior to spawning an engine and refuses allocations that breach safe headroom beneath the ~122 GiB OS-visible ceiling. In the five-node cluster, heavy memory-spike workloads such as QLoRA training (<code>thor-4</code>) and batch distillation (<code>thor-5</code>) run on physically isolated nodes so user-facing inference on <code>thor-1</code> maintains predictable latency and memory stability.</p>
</details>

<details class="iso-faq">
<summary>8. Why generate animated SVG vector art through Gemma 4 instead of running a local raster diffusion model like Flux or SDXL?</summary>
<p>They solve different problems, and SVG offers unique systems advantages for a unified sovereign assistant: (1) <strong>Zero VRAM eviction:</strong> Gemma 4 is already resident in memory, avoiding 15-30 second weight swaps to load a separate diffusion checkpoint; (2) <strong>Progressive live feedback:</strong> users watch vector paths materialize live as SSE tokens stream; and (3) <strong>Editable, animated, resolution-independent output:</strong> CSS/SMIL animations, crisp typography, technical diagrams, and clean diffs are impossible with flat raster PNGs.</p>
</details>

<details class="iso-faq">
<summary>9. Why build a static rule checker (spark) and fine-tuning forge (hammer, lasso) instead of relying on system prompts to prevent AI slop?</summary>
<p>System prompts consume context tokens on every request and decay in adherence over multi-turn coding sessions. Baseline measurements recorded in this book's <code>runs/</code> directory show un-tuned local models scoring <strong>0%</strong> across all five Rust engineering rules (no <code>unwrap()</code>, typed error enums, doc comments on <code>pub</code> items, no body comments, iterator loops) while falsely claiming compliance. Static analysis via <code>spark</code> converts code and prose quality into deterministic, reproducible metrics before and after QLoRA training.</p>
</details>

<details class="iso-faq">
<summary>10. Can I adopt this architecture today without buying a Jetson AGX Thor?</summary>
<p>Yes. Every layer communicates over standard OpenAI <code>/v1/chat/completions</code> and Anthropic <code>/v1/messages</code> HTTP interfaces. You can install <code>openbatrangs</code> in one command on Linux (x86_64/ARM64) or macOS (Apple Silicon/Intel) against local Ollama or llama.cpp, or launch <strong>Gemma 4 31B Dense</strong> on Google Colab A100/G4 in one command using Section 7 without owning any local GPU hardware.</p>
</details>

<script src="figures/sovereign-ai-deck.js"></script>
