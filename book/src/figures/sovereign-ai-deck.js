(() => {
    const SLIDES = [
        {
            src: "figures/sovereign-perimeter.svg",
            label: "1 · Sovereign Perimeter",
            note: "<strong>Tailscale Zero-Port Mesh:</strong> 0 inbound router ports. WireGuard P2P (100.x.y.z) for openBatarangs, Funnel Auto-TLS for Thor Tigress Cub, gated by an Argon2id + XChaCha20-Poly1305 local keyring."
        },
        {
            src: "figures/sovereign-thor-cluster.svg",
            label: "2 · 5-Thor 100 GbE Cluster",
            note: "<strong>Five Jetson AGX Thors on 100 GbE QSFP28:</strong> 610 GiB usable unified LPDDR5X on one 15 A circuit. Models stay whole inside 122 GiB per node (273 GB/s); the 100 GbE switch isolates serving, QLoRA training, and eval."
        },
        {
            src: "figures/sovereign-multi-engine.svg",
            label: "3 · Multi-Engine Plane",
            note: "<strong>Six Pluggable Engines Behind One API:</strong> vLLM, TensorRT Edge-LLM, TensorRT-LLM, SGLang, llama.cpp Router, and Ollama all unify behind OpenAI /v1 and Anthropic /v1/messages with upfront memory guarding."
        },
        {
            src: "figures/sovereign-multimodal-art.svg",
            label: "4 · Multimodal & Live SVG",
            note: "<strong>Gemma 4 + MTP Speculative Decoding:</strong> Client-side PDF.js feeds Gemma 4 26B-A4B NVFP4 (~55 tok/s, 262K ctx). rich.js closes open SVG tags per SSE chunk for flicker-free, XSS-safe live art rendering."
        },
        {
            src: "figures/sovereign-agentic-colab.svg",
            label: "5 · openBatarangs & Colab 31B",
            note: "<strong>Two Paths, One Rust Harness:</strong> Linux bubblewrap sandbox + private local SearXNG on Thor, OR 1-command Google Colab A100/G4 burst serving Gemma 4 31B Dense (FP8/NVFP4 + MTP 3-tok draft)."
        },
        {
            src: "figures/sovereign-state-machine.svg",
            label: "6 · Rust State Machine & Gemma 4",
            note: "<strong>Deterministic Rust Enum Harness:</strong> Every failure mode (EmptyTurn, Cut, Runaway, BrokenCall) is an explicit match arm; Gemma 4's thought channel, 262K window, and MTP speculation keep runs on the happy path."
        },
        {
            src: "figures/seattle-rainier-showcase.svg",
            label: "7 · Live Art Showcase (Seattle)",
            note: "<strong>Flagship Animated SVG Benchmark:</strong> Day-to-night sky, aurora, Mount Rainier alpenglow, Space Needle + Great Wheel, Lake Washington reflections, cruising WA State Ferry, afternoon rain + rainbow, and 4-season shoreline trees."
        }
    ];

    const openBtn = document.getElementById("pres-open");
    const overlay = document.getElementById("pres-overlay");
    if (!openBtn || !overlay) return;

    const closeBtn = document.getElementById("pres-close");
    const prevBtn = document.getElementById("pres-prev");
    const nextBtn = document.getElementById("pres-next");
    const tabsWrap = document.getElementById("pres-tabs");
    const stageImg = document.getElementById("pres-stage-img");
    const noteEl = document.getElementById("pres-note");
    const counterEl = document.getElementById("pres-counter");

    let current = 0;

    tabsWrap.innerHTML = SLIDES.map(
        (s, i) => `<button type="button" class="pres-tab" data-idx="${i}" aria-selected="${i === 0}">${s.label}</button>`
    ).join("");
    const tabs = Array.from(tabsWrap.querySelectorAll(".pres-tab"));

    function show(index) {
        current = (index + SLIDES.length) % SLIDES.length;
        const slide = SLIDES[current];
        stageImg.src = slide.src;
        stageImg.alt = slide.label;
        noteEl.innerHTML = slide.note;
        counterEl.textContent = `${current + 1} / ${SLIDES.length} · ←/→ or 1–5 · Esc to exit`;
        tabs.forEach((t, i) => t.setAttribute("aria-selected", String(i === current)));
    }

    function openDeck(startIndex = current) {
        show(startIndex);
        overlay.classList.add("is-open");
        if (overlay.requestFullscreen && !document.fullscreenElement) {
            overlay.requestFullscreen().catch(() => {});
        }
    }

    function closeDeck() {
        overlay.classList.remove("is-open");
        if (document.fullscreenElement === overlay) {
            document.exitFullscreen().catch(() => {});
        }
    }

    openBtn.addEventListener("click", () => openDeck(0));
    closeBtn.addEventListener("click", closeDeck);
    prevBtn.addEventListener("click", () => show(current - 1));
    nextBtn.addEventListener("click", () => show(current + 1));
    tabs.forEach((t) => t.addEventListener("click", () => show(Number(t.dataset.idx))));

    document.querySelectorAll("[data-present-slide]").forEach((btn) => {
        btn.addEventListener("click", () => openDeck(Number(btn.dataset.presentSlide)));
    });

    document.addEventListener("fullscreenchange", () => {
        if (document.fullscreenElement !== overlay && overlay.classList.contains("is-open")) {
            overlay.classList.remove("is-open");
        }
    });

    document.addEventListener("keydown", (event) => {
        const tag = (event.target && event.target.tagName) || "";
        if (tag === "INPUT" || tag === "TEXTAREA" || event.metaKey || event.ctrlKey || event.altKey) {
            return;
        }
        if ((event.key === "f" || event.key === "F") && !overlay.classList.contains("is-open")) {
            openDeck(current);
            return;
        }
        if (!overlay.classList.contains("is-open")) return;

        if (event.key === "Escape") closeDeck();
        else if (event.key === "ArrowRight" || event.key === " ") {
            show(current + 1);
            event.preventDefault();
        } else if (event.key === "ArrowLeft") {
            show(current - 1);
            event.preventDefault();
        } else if (event.key >= "1" && event.key <= String(SLIDES.length)) {
            show(Number(event.key) - 1);
        }
    });

    show(0);
})();
