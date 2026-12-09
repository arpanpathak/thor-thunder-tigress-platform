"""Generates the showcase-quality animated SVG illustration of Seattle, Lake Washington,
and Mount Rainier in a vintage Pacific Northwest travel poster meets Firewatch style.
"""
from pathlib import Path
import math

OUT = Path(__file__).resolve().parent.parent / "src" / "figures" / "seattle-rainier-showcase.svg"


def douglas_fir(x, base_y, h, w, fill, sway_cls="sway-a"):
    """Draws a grounded, multi-tiered, irregular jagged Douglas fir silhouette (never a single triangle)."""
    tiers = 6
    trunk_w = max(3.5, w * 0.14)
    trunk = f'<rect x="{x - trunk_w/2:.1f}" y="{base_y - h*0.18:.1f}" width="{trunk_w:.1f}" height="{h*0.24:.1f}" fill="{fill}"/>'
    pts_left = []
    pts_right = []
    top_y = base_y - h
    for i in range(tiers):
        frac = (i + 1) / tiers
        y_outer = top_y + h * (0.14 + 0.74 * frac)
        y_inner = y_outer - h * 0.085
        span = w * (0.18 + 0.82 * (frac ** 0.88))
        # Subtle asymmetry so trees look organic rather than geometric cones
        l_jag = span * (0.52 + 0.06 * ((i % 2) * 2 - 1))
        r_jag = span * (0.50 - 0.05 * ((i % 2) * 2 - 1))
        pts_left.append((x - l_jag, y_outer))
        if i < tiers - 1:
            pts_left.append((x - l_jag * 0.44, y_inner + h * 0.05))
        pts_right.append((x + r_jag, y_outer))
        if i < tiers - 1:
            pts_right.append((x + r_jag * 0.44, y_inner + h * 0.05))

    d = [f"M{x:.1f},{top_y:.1f}"]
    for px, py in pts_left:
        d.append(f"L{px:.1f},{py:.1f}")
    d.append(f"L{x - trunk_w*0.9:.1f},{base_y - h*0.09:.1f}")
    d.append(f"L{x + trunk_w*0.9:.1f},{base_y - h*0.09:.1f}")
    for px, py in reversed(pts_right):
        d.append(f"L{px:.1f},{py:.1f}")
    d.append("Z")
    return (
        f'  <g class="{sway_cls}" style="transform-origin:{x:.1f}px {base_y:.1f}px">'
        f'{trunk}<path d="{" ".join(d)}" fill="{fill}"/></g>'
    )


def seasonal_tree(x, base_y, h, flip=1, cls_prefix="foliage"):
    """A branching maple/cherry tree whose foliage cycles spring pink -> summer green -> autumn crimson -> winter frost."""
    s = flip
    trunk = (
        f'<path d="M{x:.1f},{base_y + 8:.1f} C{x - 3*s:.1f},{base_y - h*0.28:.1f} '
        f'{x + 2*s:.1f},{base_y - h*0.52:.1f} {x + 5*s:.1f},{base_y - h*0.72:.1f} '
        f'M{x:.1f},{base_y - h*0.42:.1f} Q{x - 22*s:.1f},{base_y - h*0.58:.1f} {x - 38*s:.1f},{base_y - h*0.74:.1f} '
        f'M{x + 2*s:.1f},{base_y - h*0.50:.1f} Q{x + 24*s:.1f},{base_y - h*0.64:.1f} {x + 42*s:.1f},{base_y - h*0.76:.1f} '
        f'M{x - 16*s:.1f},{base_y - h*0.60:.1f} Q{x - 14*s:.1f},{base_y - h*0.78:.1f} {x - 22*s:.1f},{base_y - h*0.90:.1f}" '
        f'fill="none" stroke="#1E1722" stroke-width="5.5" stroke-linecap="round"/>'
    )
    canopy_clusters = [
        (x - 34 * s, base_y - h * 0.78, 28, 20, "a"),
        (x - 12 * s, base_y - h * 0.90, 32, 23, "b"),
        (x + 18 * s, base_y - h * 0.86, 30, 22, "a"),
        (x + 38 * s, base_y - h * 0.74, 25, 19, "c"),
        (x + 2 * s, base_y - h * 0.74, 34, 22, "b"),
    ]
    clusters = []
    for cx, cy, rx, ry, shade in canopy_clusters:
        clusters.append(
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx}" ry="{ry}" class="{cls_prefix}-{shade}" opacity="0.93"/>'
        )
    return (
        f'  <g class="sway-b" style="transform-origin:{x:.1f}px {base_y:.1f}px">'
        f'{trunk}{"".join(clusters)}</g>'
    )


def great_wheel(cx, cy, r):
    """Seattle Waterfront Great Wheel with rotating spokes and gondolas grounded on its support piers."""
    spokes = []
    gondolas = []
    for i in range(16):
        ang = (2 * math.pi * i) / 16
        x2 = cx + r * math.cos(ang)
        y2 = cy + r * math.sin(ang)
        spokes.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#2A263C" stroke-width="1.1"/>')
        gondolas.append(f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="2.2" fill="#FFD17A" class="night-glow"/>')
    legs = (
        f'<path d="M{cx:.1f},{cy:.1f} L{cx - r*0.52:.1f},{cy + r*1.28:.1f} '
        f'M{cx:.1f},{cy:.1f} L{cx + r*0.52:.1f},{cy + r*1.28:.1f}" '
        f'stroke="#1D1B2D" stroke-width="2.6" stroke-linecap="round"/>'
    )
    return (
        f'  <g>{legs}'
        f'<g class="wheel-spin" style="transform-origin:{cx:.1f}px {cy:.1f}px">'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="#262338" stroke-width="2.2"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r*0.72:.1f}" fill="none" stroke="#393452" stroke-width="1"/>'
        f'{"".join(spokes)}{"".join(gondolas)}</g>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" fill="#1D1B2D"/></g>'
    )


def building_lights(x, y, w, h, cols, rows):
    """Warm skyscraper windows that glow gently as night falls."""
    rects = []
    dx = w / (cols + 1)
    dy = h / (rows + 1)
    for r in range(1, rows + 1):
        for c in range(1, cols + 1):
            if (r * 7 + c * 13) % 5 == 0:
                continue
            wx = x + c * dx - 1.4
            wy = y + r * dy - 1.4
            rects.append(f'<rect x="{wx:.1f}" y="{wy:.1f}" width="2.8" height="3.2" rx="0.6" fill="#FFE08A"/>')
    return "".join(rects)


def build_svg():
    # Stars distributed naturally across upper sky
    star_coords = [
        (68, 44, 1.5, 0), (142, 72, 1.1, 0.7), (218, 38, 1.7, 1.4), (294, 86, 1.2, 2.1),
        (376, 50, 1.4, 0.4), (452, 78, 1.8, 1.1), (534, 40, 1.2, 1.8), (618, 66, 1.6, 2.5),
        (704, 34, 1.5, 0.9), (792, 62, 1.2, 1.6), (866, 42, 1.7, 2.3), (944, 78, 1.3, 0.2),
        (112, 118, 1.1, 1.2), (258, 128, 1.3, 2.0), (412, 116, 1.1, 0.5), (586, 108, 1.4, 1.5),
        (748, 104, 1.2, 2.4), (904, 116, 1.5, 0.8), (186, 82, 1.0, 1.9), (664, 92, 1.1, 0.3),
    ]
    stars_svg = "".join(
        f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="#FFF9E6" class="twinkle" style="animation-delay:{sd}s"/>'
        for sx, sy, sr, sd in star_coords
    )

    # Afternoon passing diagonal rain streaks
    rain_lines = "".join(
        f'<line x1="{rx}" y1="{ry}" x2="{rx - 14}" y2="{ry + 36}" stroke="#CFE8FF" stroke-width="1.2" opacity="0.65"/>'
        for rx in range(90, 960, 34)
        for ry in (80 + (rx * 17) % 140, 200 + (rx * 29) % 110)
    )

    # Drifting petals and autumn leaves across foreground
    drifters = [
        (120, 400, 0), (240, 440, 4), (780, 415, 8), (860, 455, 12), (460, 470, 16), (620, 430, 20),
    ]
    petals_svg = "".join(
        f'<ellipse cx="{px}" cy="{py}" rx="4.2" ry="2.2" fill="#F9A8D4" class="petal-drift" style="animation-delay:{d}s"/>'
        for px, py, d in drifters
    )

    # Skyline buildings grounded strictly on horizon y=356
    windows_svg = (
        building_lights(152, 260, 34, 90, 4, 8)
        + building_lights(252, 224, 46, 126, 5, 11)
        + building_lights(306, 268, 34, 82, 4, 7)
        + building_lights(346, 286, 26, 64, 3, 6)
        + building_lights(414, 276, 36, 74, 4, 6)
    )

    # Foreground grounded trees (left & right shoreline hills)
    trees_left = "\n".join([
        douglas_fir(38, 520, 175, 62, "#0E1620", "sway-a"),
        douglas_fir(84, 530, 145, 52, "#13202C", "sway-b"),
        douglas_fir(132, 535, 118, 44, "#172734", "sway-a"),
        seasonal_tree(182, 528, 122, flip=1),
    ])
    trees_right = "\n".join([
        douglas_fir(966, 524, 182, 64, "#0E1620", "sway-b"),
        douglas_fir(918, 532, 152, 54, "#13202C", "sway-a"),
        douglas_fir(870, 536, 124, 46, "#172734", "sway-b"),
        seasonal_tree(816, 528, 118, flip=-1),
    ])

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 540" width="1000" height="540" role="img" aria-label="Animated Pacific Northwest travel-poster illustration of Seattle, Lake Washington, and Mount Rainier cycling smoothly from sunrise through afternoon rain and rainbow, sunset alpenglow, to starlit aurora night with a cruising Washington State Ferry and seasonal shoreline trees">
  <defs>
    <!-- Sky phase gradients (28s cycle: Sunrise -> Day -> Sunset -> Night) -->
    <linearGradient id="sky-sunrise" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#5E6E9E"/><stop offset="48%" stop-color="#E5987E"/><stop offset="100%" stop-color="#FFD8A8"/>
    </linearGradient>
    <linearGradient id="sky-day" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2D6DB8"/><stop offset="55%" stop-color="#6EB0DF"/><stop offset="100%" stop-color="#CFE8F7"/>
    </linearGradient>
    <linearGradient id="sky-sunset" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2D235A"/><stop offset="46%" stop-color="#A84A76"/><stop offset="82%" stop-color="#E87D4B"/><stop offset="100%" stop-color="#F7BA63"/>
    </linearGradient>
    <linearGradient id="sky-night" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#070B19"/><stop offset="58%" stop-color="#111C38"/><stop offset="100%" stop-color="#1E3052"/>
    </linearGradient>

    <!-- Water gradients synchronized with sky -->
    <linearGradient id="lake-sunrise" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F6BE8F"/><stop offset="45%" stop-color="#B97B84"/><stop offset="100%" stop-color="#4A4D6D"/>
    </linearGradient>
    <linearGradient id="lake-day" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#8BC4E6"/><stop offset="50%" stop-color="#3E7FA9"/><stop offset="100%" stop-color="#1F4A6D"/>
    </linearGradient>
    <linearGradient id="lake-sunset" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F09A59"/><stop offset="45%" stop-color="#8B456F"/><stop offset="100%" stop-color="#2A214A"/>
    </linearGradient>
    <linearGradient id="lake-night" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1A2B4C"/><stop offset="55%" stop-color="#0D172E"/><stop offset="100%" stop-color="#060A15"/>
    </linearGradient>

    <!-- Aurora Borealis ribbon gradient -->
    <linearGradient id="aurora-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#22D3EE" stop-opacity="0"/>
      <stop offset="28%" stop-color="#34D399" stop-opacity="0.62"/>
      <stop offset="55%" stop-color="#6EE7B7" stop-opacity="0.72"/>
      <stop offset="80%" stop-color="#A78BFA" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#22D3EE" stop-opacity="0"/>
    </linearGradient>

    <!-- Rainier snow & alpenglow gradients -->
    <linearGradient id="rainier-body" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#6F86A8"/><stop offset="65%" stop-color="#4B5F82"/><stop offset="100%" stop-color="#344564"/>
    </linearGradient>
    <linearGradient id="rainier-snow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#D7E6F5"/>
    </linearGradient>
    <linearGradient id="rainier-alpenglow" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFB4C6" stop-opacity="0.88"/><stop offset="100%" stop-color="#FF8C69" stop-opacity="0.58"/>
    </linearGradient>

    <!-- Soft Rainbow Arc -->
    <linearGradient id="rainbow-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#FF6B6B" stop-opacity="0.38"/>
      <stop offset="25%" stop-color="#FFD166" stop-opacity="0.36"/>
      <stop offset="50%" stop-color="#6EE7B7" stop-opacity="0.34"/>
      <stop offset="75%" stop-color="#60A5FA" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="#C084FC" stop-opacity="0.34"/>
    </linearGradient>

    <!-- Volumetric Cloud Multi-Stop Gradients (Light Scattering + Depth) -->
    <linearGradient id="cloud-vol-a" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.92"/>
      <stop offset="55%" stop-color="#FDE2C8" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#94A3B8" stop-opacity="0.38"/>
    </linearGradient>
    <linearGradient id="cloud-vol-b" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#F8FAFC" stop-opacity="0.80"/>
      <stop offset="60%" stop-color="#CBD5E1" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#64748B" stop-opacity="0.25"/>
    </linearGradient>

    <!-- Dynamic Water Specular Highlight Path -->
    <radialGradient id="lake-specular" cx="0.5" cy="0.15" r="0.65">
      <stop offset="0%" stop-color="#FFF7D6" stop-opacity="0.55"/>
      <stop offset="48%" stop-color="#FDE68A" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </radialGradient>

    <filter id="soft-blur" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="5"/>
    </filter>
    <filter id="glow-sun" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="10" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <!-- Vintage Lithograph Poster Grain Texture -->
    <filter id="poster-grain" x="0%" y="0%" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.78" numOctaves="3" stitchTiles="stitch" result="noise"/>
      <feColorMatrix type="saturate" values="0" in="noise" result="gray"/>
    </filter>
    <clipPath id="clip-sky"><rect x="0" y="0" width="1000" height="356"/></clipPath>
    <clipPath id="clip-lake"><rect x="0" y="356" width="1000" height="184"/></clipPath>
  </defs>

  <style>
    /* 28-second living day-to-night cycle */
    .phase-day     {{ animation: ph-day 28s linear infinite; }}
    .phase-sunset  {{ animation: ph-sunset 28s linear infinite; }}
    .phase-night   {{ animation: ph-night 28s linear infinite; }}
    .alpenglow     {{ animation: ph-alpen 28s linear infinite; }}
    .night-glow    {{ animation: ph-night-lights 28s linear infinite; }}
    .aurora-wave   {{ animation: ph-aurora 28s ease-in-out infinite; }}
    .rain-shower   {{ animation: ph-rain 28s linear infinite; }}
    .rain-drop     {{ animation: rain-fall 0.85s linear infinite; }}
    .rainbow-arc   {{ animation: ph-rainbow 28s ease-in-out infinite; }}
    .twinkle       {{ animation: star-twink 3.4s ease-in-out infinite; }}
    .beacon-blink  {{ animation: beacon 1.6s ease-in-out infinite; }}
    .wheel-spin    {{ animation: spin 36s linear infinite; }}
    .cloud-a       {{ animation: drift-a 44s linear infinite; }}
    .cloud-b       {{ animation: drift-b 60s linear infinite; }}
    .ferry-cruise  {{ animation: ferry 34s linear -14s infinite; }}
    .shimmer       {{ animation: shim 6s ease-in-out infinite; }}
    .sway-a        {{ animation: sway 6.5s ease-in-out infinite; }}
    .sway-b        {{ animation: sway 7.8s ease-in-out 1.4s infinite; }}
    .parallax-fg   {{ animation: fg-breathe 9s ease-in-out infinite; transform-origin: 500px 540px; }}
    .specular-shift {{ animation: spec-move 28s linear infinite; }}

    /* Seasonal foliage cycle (Spring pink -> Summer green -> Autumn orange/crimson -> Winter frost) */
    .foliage-a {{ animation: season-a 28s linear infinite; }}
    .foliage-b {{ animation: season-b 28s linear infinite; }}
    .foliage-c {{ animation: season-c 28s linear infinite; }}
    .petal-drift {{ animation: petal-move 12s linear infinite, season-a 28s linear infinite; }}

    @keyframes ph-day    {{ 0%,14% {{ opacity:0; }} 24%,52% {{ opacity:1; }} 64%,100% {{ opacity:0; }} }}
    @keyframes ph-sunset {{ 0%,50% {{ opacity:0; }} 60%,72% {{ opacity:1; }} 82%,100% {{ opacity:0; }} }}
    @keyframes ph-night  {{ 0%,70% {{ opacity:0; }} 78%,94% {{ opacity:1; }} 100% {{ opacity:0; }} }}
    @keyframes ph-alpen  {{ 0%,12% {{ opacity:0.85; }} 24%,54% {{ opacity:0; }} 62%,72% {{ opacity:0.92; }} 82%,100% {{ opacity:0; }} }}
    @keyframes ph-night-lights {{ 0%,60% {{ opacity:0.1; }} 74%,95% {{ opacity:0.95; }} 100% {{ opacity:0.15; }} }}
    @keyframes ph-aurora {{ 0%,72% {{ opacity:0; transform:translateX(-18px); }} 82% {{ opacity:0.85; transform:translateX(8px); }} 92% {{ opacity:0.65; transform:translateX(22px); }} 100% {{ opacity:0; transform:translateX(-18px); }} }}
    @keyframes ph-rain   {{ 0%,30% {{ opacity:0; }} 34%,43% {{ opacity:0.85; }} 47%,100% {{ opacity:0; }} }}
    @keyframes rain-fall {{ from {{ transform:translate(0,0); }} to {{ transform:translate(-14px,36px); }} }}
    @keyframes ph-rainbow {{ 0%,42% {{ opacity:0; }} 47%,54% {{ opacity:0.75; }} 60%,100% {{ opacity:0; }} }}
    @keyframes star-twink {{ 0%,100% {{ opacity:0.35; }} 50% {{ opacity:1; }} }}
    @keyframes beacon {{ 0%,45%,100% {{ opacity:0.25; }} 55%,85% {{ opacity:1; }} }}
    @keyframes spin {{ from {{ transform:rotate(0deg); }} to {{ transform:rotate(360deg); }} }}
    @keyframes drift-a {{ from {{ transform:translateX(-160px); }} to {{ transform:translateX(1160px); }} }}
    @keyframes drift-b {{ from {{ transform:translateX(1120px); }} to {{ transform:translateX(-220px); }} }}
    @keyframes ferry {{ from {{ transform:translateX(-170px); }} to {{ transform:translateX(1120px); }} }}
    @keyframes shim {{ 0%,100% {{ opacity:0.22; transform:translateX(-6px); }} 50% {{ opacity:0.55; transform:translateX(8px); }} }}
    @keyframes sway {{ 0%,100% {{ transform:rotate(-1.2deg); }} 50% {{ transform:rotate(1.4deg); }} }}
    @keyframes fg-breathe {{ 0%,100% {{ transform:scale(1) translateY(0px); }} 50% {{ transform:scale(1.008) translateY(-1.5px); }} }}
    @keyframes spec-move {{ 0% {{ transform:translateX(-220px); opacity:0.65; }} 38% {{ transform:translateX(0px); opacity:0.8; }} 72% {{ transform:translateX(220px); opacity:0.75; }} 85% {{ transform:translateX(0px); opacity:0.35; }} 100% {{ transform:translateX(-220px); opacity:0.65; }} }}
    @keyframes season-a {{ 0%,18% {{ fill:#F9A8D4; }} 28%,48% {{ fill:#2D8A56; }} 58%,76% {{ fill:#E85D2A; }} 84%,96% {{ fill:#CBD5E1; }} 100% {{ fill:#F9A8D4; }} }}
    @keyframes season-b {{ 0%,18% {{ fill:#F472B6; }} 28%,48% {{ fill:#1E6F43; }} 58%,76% {{ fill:#C9381E; }} 84%,96% {{ fill:#E2E8F0; }} 100% {{ fill:#F472B6; }} }}
    @keyframes season-c {{ 0%,18% {{ fill:#FBCFE8; }} 28%,48% {{ fill:#3DA368; }} 58%,76% {{ fill:#F59E0B; }} 84%,96% {{ fill:#94A3B8; }} 100% {{ fill:#FBCFE8; }} }}
    @keyframes petal-move {{ 0% {{ transform:translate(0,0) rotate(0deg); opacity:0; }} 15% {{ opacity:0.85; }} 85% {{ opacity:0.75; }} 100% {{ transform:translate(160px,55px) rotate(180deg); opacity:0; }} }}
  </style>

  <!-- 1. LIVING DAY-TO-NIGHT SKY -->
  <g clip-path="url(#clip-sky)">
    <rect width="1000" height="356" fill="url(#sky-sunrise)"/>
    <rect width="1000" height="356" fill="url(#sky-day)" class="phase-day"/>
    <rect width="1000" height="356" fill="url(#sky-sunset)" class="phase-sunset"/>
    <rect width="1000" height="356" fill="url(#sky-night)" class="phase-night"/>

    <!-- Stars & Shimmering Night Aurora Ribbons -->
    <g class="phase-night">
      {stars_svg}
      <path class="aurora-wave" d="M80,96 Q240,36 420,82 T760,62 T960,94 L960,148 Q760,112 540,138 T80,142 Z" fill="url(#aurora-grad)" filter="url(#soft-blur)"/>
      <path class="aurora-wave" d="M160,128 Q340,74 530,116 T890,98 L890,140 Q680,152 460,148 T160,162 Z" fill="url(#aurora-grad)" opacity="0.65" filter="url(#soft-blur)"/>
    </g>

    <!-- Arcing Glowing Sun (Sunrise -> Afternoon -> Sunset) -->
    <g filter="url(#glow-sun)">
      <circle r="24" fill="#FFF1B8">
        <animateMotion dur="28s" repeatCount="indefinite" path="M90,340 Q500,26 910,340" keyTimes="0;0.74;1" keyPoints="0;1;1" calcMode="linear"/>
        <animate attributeName="opacity" dur="28s" repeatCount="indefinite" values="0.9;1;1;0.95;0;0;0.7" keyTimes="0;0.15;0.55;0.70;0.76;0.96;1"/>
      </circle>
    </g>

    <!-- Arcing Crescent Moon (Night) -->
    <g class="phase-night">
      <g>
        <path d="M0,-16 A16,16 0 1 0 12,11 A12.5,12.5 0 1 1 0,-16 Z" fill="#FFF6D6"/>
        <animateMotion dur="28s" repeatCount="indefinite" path="M160,150 Q500,40 840,150" keyTimes="0;0.72;0.96;1" keyPoints="0;0;1;1" calcMode="linear"/>
      </g>
    </g>

    <!-- Faint Translucent Rainbow Arching Near Mount Rainier After Afternoon Rain -->
    <path class="rainbow-arc" d="M480,356 A215,195 0 0 1 890,356" fill="none" stroke="url(#rainbow-grad)" stroke-width="18" filter="url(#soft-blur)"/>

    <!-- Volumetric Multi-Stop Layered Clouds -->
    <g class="cloud-a" opacity="0.82">
      <path d="M0,104 C18,90 48,88 68,98 C86,84 122,86 138,104 C156,104 168,116 164,126 L-12,126 C-16,114 -10,104 0,104 Z" fill="url(#cloud-vol-a)"/>
      <path d="M18,112 C38,100 72,99 98,110 C118,102 142,108 152,122 L6,122 Z" fill="#FFFFFF" opacity="0.35"/>
    </g>
    <g class="cloud-b" opacity="0.70">
      <path d="M0,152 C22,138 56,136 80,148 C102,134 140,138 156,154 C174,156 184,166 178,176 L-16,176 C-20,164 -12,154 0,152 Z" fill="url(#cloud-vol-b)"/>
    </g>

    <!-- 2. MOUNT RAINIER MASSIF (Broad-Shouldered Volcanic Silhouette, Jagged Summit, Layered Glaciers) -->
    <g id="mount-rainier">
      <!-- Distant hazy Cascade ridge -->
      <path d="M350,356 L458,284 L544,296 L654,242 L772,272 L898,256 L1000,308 L1000,356 Z" fill="#6E7FA3" opacity="0.45"/>
      <!-- Massive broad-shouldered Mount Rainier body grounded cleanly on horizon -->
      <path d="M404,356 C462,318 518,266 566,222 L598,194 L624,180 L646,164 L668,158 L692,163 L714,154 L736,162 L758,178 L784,186 L824,228 C868,274 924,318 986,356 Z" fill="url(#rainier-body)"/>
      <!-- Upper snowcap & jagged summit ridge (Liberty Cap, Columbia Crest, Little Tahoma) -->
      <path d="M566,222 L598,194 L624,180 L646,164 L668,158 L692,163 L714,154 L736,162 L758,178 L784,186 L814,220 L788,236 L764,218 L742,240 L718,224 L694,248 L666,228 L636,246 L608,228 L586,242 Z" fill="url(#rainier-snow)"/>
      <!-- Layered glacier shadow facets -->
      <path d="M668,158 L684,196 L662,228 L636,246 L652,192 Z" fill="#8EA6C9" opacity="0.58"/>
      <path d="M714,154 L732,194 L718,224 L694,248 L706,192 Z" fill="#7D96BC" opacity="0.52"/>
      <path d="M758,178 L784,186 L814,220 L788,236 L768,208 Z" fill="#6A83AA" opacity="0.46"/>
      <!-- Sunrise / Sunset Pink Alpenglow -->
      <path class="alpenglow" d="M566,222 L598,194 L624,180 L646,164 L668,158 L692,163 L714,154 L736,162 L758,178 L784,186 L814,220 L788,236 L764,218 L742,240 L718,224 L694,248 L666,228 L636,246 L608,228 L586,242 Z" fill="url(#rainier-alpenglow)"/>
      <!-- Misty layered foothills grounding Mount Rainier -->
      <path d="M290,356 Q410,298 528,318 T764,306 T1000,326 L1000,356 Z" fill="#3B4968" opacity="0.72"/>
      <path d="M430,356 Q560,318 690,334 T1000,336 L1000,356 Z" fill="#27324C" opacity="0.88"/>
    </g>

    <!-- Passing Afternoon Diagonal Rain Shower -->
    <g class="rain-shower"><g class="rain-drop">{rain_lines}</g></g>

    <!-- 3. SEATTLE SKYLINE (Firmly Grounded on Horizon y=356) -->
    <g id="seattle-skyline">
      <!-- Waterfront Great Wheel -->
      {great_wheel(498, 326, 23)}

      <!-- Iconic Space Needle: curved hourglass tripod legs, saucer deck, spire & blinking red beacon -->
      <g id="space-needle">
        <!-- Curved hourglass tripod silhouette -->
        <path d="M188,356 C198,320 202,286 196,252 L202,252 C207,286 204,320 198,356 Z" fill="#1D1F33"/>
        <path d="M234,356 C224,320 220,286 226,252 L220,252 C215,286 218,320 224,356 Z" fill="#1D1F33"/>
        <rect x="208.5" y="252" width="5" height="104" fill="#2A2D46"/>
        <!-- Cross-bracing rings -->
        <rect x="200" y="294" width="22" height="3" fill="#2A2D46"/>
        <!-- Flying-saucer observation deck & halo -->
        <ellipse cx="211" cy="249" rx="28" ry="5.5" fill="#1D1F33"/>
        <ellipse cx="211" cy="246" rx="23" ry="4" fill="#3C4363"/>
        <ellipse cx="211" cy="244" rx="16" ry="3" fill="#FFDFA0" class="night-glow"/>
        <path d="M196,243 L211,234 L226,243 Z" fill="#1D1F33"/>
        <!-- Tall spire + blinking red aviation beacon -->
        <rect x="210" y="206" width="2.2" height="30" fill="#1D1F33"/>
        <circle cx="211.1" cy="205" r="3" fill="#FF3B30" class="beacon-blink"/>
      </g>

      <!-- Overlapping Downtown Skyscrapers (grounded to y=356) -->
      <path d="M98,356 V318 H122 V302 H148 V254 H188 V294 H238 V264 H250 V218 L272,208 L298,218 V260 H342 V282 H376 V258 L389,232 L402,258 V272 H454 V308 H484 V356 Z" fill="#181C2E"/>
      <!-- Midground building depth silhouettes -->
      <path d="M118,356 V310 H144 V356 Z M250,356 V218 L274,206 L298,218 V356 Z" fill="#121626"/>
      <!-- Smith Tower pyramidal spire accent -->
      <path d="M380,258 L389,224 L398,258 Z" fill="#2B314C"/>
      <rect x="388.2" y="213" width="1.6" height="12" fill="#2B314C"/>
      <!-- Warm glowing night windows -->
      <g class="night-glow">{windows_svg}</g>
    </g>
  </g>

  <!-- 4. LAKE WASHINGTON (Synced Sky Colors, Mirrored Reflections, Shimmers & WA State Ferry) -->
  <g clip-path="url(#clip-lake)">
    <rect y="356" width="1000" height="184" fill="url(#lake-sunrise)"/>
    <rect y="356" width="1000" height="184" fill="url(#lake-day)" class="phase-day"/>
    <rect y="356" width="1000" height="184" fill="url(#lake-sunset)" class="phase-sunset"/>
    <rect y="356" width="1000" height="184" fill="url(#lake-night)" class="phase-night"/>

    <!-- Soft mirrored reflections of Mount Rainier & Seattle Skyline -->
    <g transform="translate(0, 712) scale(1, -0.45)" opacity="0.28" filter="url(#soft-blur)">
      <path d="M404,356 C462,318 518,266 566,222 L668,158 L714,154 L784,186 C868,274 924,318 986,356 Z" fill="#D7E6F5"/>
      <path d="M98,356 V318 H148 V254 H188 V294 H250 V218 L272,208 L298,218 V260 H376 V258 L389,232 L402,258 V272 H484 V356 Z" fill="#0F1424"/>
    </g>

    <!-- Dynamic Water Specular Highlight Responding to Sun / Moon Phase -->
    <ellipse cx="500" cy="396" rx="230" ry="52" fill="url(#lake-specular)" class="specular-shift"/>

    <!-- Subtle Drifting Water Shimmers -->
    <g class="shimmer">
      <rect x="140" y="374" width="120" height="2.4" rx="1.2" fill="#FFF4D6" opacity="0.5"/>
      <rect x="320" y="392" width="170" height="2.6" rx="1.3" fill="#FFF4D6" opacity="0.45"/>
      <rect x="590" y="380" width="150" height="2.4" rx="1.2" fill="#FFF4D6" opacity="0.48"/>
      <rect x="460" y="426" width="190" height="2.8" rx="1.4" fill="#FFF4D6" opacity="0.38"/>
      <rect x="240" y="458" width="140" height="2.4" rx="1.2" fill="#FFF4D6" opacity="0.35"/>
      <rect x="640" y="448" width="160" height="2.5" rx="1.2" fill="#FFF4D6" opacity="0.38"/>
    </g>

    <!-- Classic White-and-Green Washington State Ferry Cruising Across Lake Washington -->
    <g class="ferry-cruise">
      <!-- Wake line -->
      <path d="M-46,423 H16" stroke="#E0F2FE" stroke-width="2" stroke-linecap="round" opacity="0.55"/>
      <!-- Double-ended green hull -->
      <path d="M8,415 H122 L116,424 H14 Z" fill="#0F6B43"/>
      <!-- White car deck & passenger superstructure -->
      <rect x="16" y="405" width="98" height="10" rx="2" fill="#F8FAFC"/>
      <rect x="26" y="396" width="78" height="9" rx="2" fill="#FFFFFF"/>
      <!-- Green Washington State Ferries stripe -->
      <rect x="16" y="411" width="98" height="3" fill="#15803D"/>
      <!-- Twin pilot houses & funnel -->
      <rect x="34" y="389" width="16" height="7" rx="1.5" fill="#F8FAFC"/>
      <rect x="80" y="389" width="16" height="7" rx="1.5" fill="#F8FAFC"/>
      <rect x="61" y="386" width="8" height="10" rx="1" fill="#0F6B43"/>
      <!-- Warm glowing passenger cabin windows -->
      <g fill="#FFE08A" opacity="0.92">
        <rect x="32" y="399" width="6" height="3.2" rx="0.6"/><rect x="42" y="399" width="6" height="3.2" rx="0.6"/>
        <rect x="52" y="399" width="6" height="3.2" rx="0.6"/><rect x="62" y="399" width="6" height="3.2" rx="0.6"/>
        <rect x="72" y="399" width="6" height="3.2" rx="0.6"/><rect x="82" y="399" width="6" height="3.2" rx="0.6"/>
        <rect x="92" y="399" width="6" height="3.2" rx="0.6"/>
      </g>
    </g>

    <!-- Clean Horizon Line -->
    <line x1="0" y1="356" x2="1000" y2="356" stroke="#1E293B" stroke-width="1.2" opacity="0.45"/>
  </g>

  <!-- 5. GROUNDED PACIFIC NORTHWEST SHORELINE HILLSIDES & SEASONAL TREES (Subtle Parallax Breathing) -->
  <g id="shoreline" class="parallax-fg">
    <!-- Left grounded hillside -->
    <path d="M0,456 Q110,454 218,496 T334,540 L0,540 Z" fill="#111A24"/>
    <path d="M0,486 Q95,484 188,518 L244,540 L0,540 Z" fill="#0A1018"/>
    {trees_left}

    <!-- Right grounded hillside -->
    <path d="M1000,452 Q884,454 780,496 T668,540 L1000,540 Z" fill="#111A24"/>
    <path d="M1000,484 Q905,484 812,518 L756,540 L1000,540 Z" fill="#0A1018"/>
    {trees_right}

    <!-- Drifting seasonal cherry petals / autumn leaves across foreground -->
    {petals_svg}
  </g>

  <!-- 6. SUBTLE LITHOGRAPH POSTER GRAIN OVERLAY -->
  <rect width="1000" height="540" filter="url(#poster-grain)" opacity="0.065" style="mix-blend-mode:overlay" pointer-events="none"/>
</svg>
"""
    OUT.write_text(svg)
    print(f"Wrote {OUT} ({len(svg)} bytes)")


if __name__ == "__main__":
    build_svg()
