"""Bespoke Google Material Design 3 editorial architecture illustrations for Chapter 34.
Crafted from scratch (zero figkit boxes): authentic UI mockups (Thor Tigress Cub,
openBatarangs TUI, Google Colab), shaded editorial half-body characters, sculpted
isometric 5-node Jetson AGX Thor 100 GbE rack, firewall bounce visualization, and
smooth animated data flows.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "figures"

# Shared Material Design 3 Typography, Elevation Shadows, and Brand Symbols
M3_DEFS = """  <defs>
    <filter id="m3-elev-1" x="-8%" y="-8%" width="118%" height="124%">
      <feDropShadow dx="0" dy="2" stdDeviation="4" flood-color="#1E293B" flood-opacity="0.08"/>
      <feDropShadow dx="0" dy="8" stdDeviation="14" flood-color="#1E293B" flood-opacity="0.06"/>
    </filter>
    <filter id="m3-elev-2" x="-10%" y="-10%" width="124%" height="130%">
      <feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#0F172A" flood-opacity="0.10"/>
      <feDropShadow dx="0" dy="14" stdDeviation="22" flood-color="#0F172A" flood-opacity="0.09"/>
    </filter>
    <filter id="m3-glow-blue" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>

    <linearGradient id="m3-canvas-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#F8FAFF"/>
      <stop offset="55%" stop-color="#F3F6FC"/>
      <stop offset="100%" stop-color="#EEF3FA"/>
    </linearGradient>
    <linearGradient id="m3-gemma-grad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#4285F4"/>
      <stop offset="50%" stop-color="#9B72CB"/>
      <stop offset="100%" stop-color="#34A853"/>
    </linearGradient>
    <linearGradient id="m3-blue-pill" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#1A73E8"/><stop offset="100%" stop-color="#4285F4"/>
    </linearGradient>
    <linearGradient id="m3-purple-pill" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#7C3AED"/><stop offset="100%" stop-color="#9B72CB"/>
    </linearGradient>
    <linearGradient id="m3-nvidia-grad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#5E9400"/><stop offset="100%" stop-color="#76B900"/>
    </linearGradient>
    <linearGradient id="m3-metal-top" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#E2E8F0"/><stop offset="100%" stop-color="#CBD5E1"/>
    </linearGradient>
    <linearGradient id="m3-metal-front" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#94A3B8"/><stop offset="100%" stop-color="#64748B"/>
    </linearGradient>
    <linearGradient id="m3-switch-chassis" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#283548"/><stop offset="100%" stop-color="#141C28"/>
    </linearGradient>
    <linearGradient id="m3-dome" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#DBEAFE" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#EFF6FF" stop-opacity="0.18"/>
    </linearGradient>
    <linearGradient id="m3-obr-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0B0F1A"/><stop offset="100%" stop-color="#1A1440"/>
    </linearGradient>
    <linearGradient id="m3-obr-blade" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#00DCFF"/><stop offset="50%" stop-color="#9664FF"/><stop offset="100%" stop-color="#FF50B4"/>
    </linearGradient>

    <pattern id="m3-dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="12" cy="12" r="1.15" fill="#CBD5E1" opacity="0.55"/>
    </pattern>

    <!-- Official Brand Symbols -->
    <symbol id="s-tailscale" viewBox="0 0 24 24">
      <path fill="currentColor" d="M24 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0zm-9 9a3 3 0 1 1-6 0 3 3 0 0 1 6 0zm0-9a3 3 0 1 1-6 0 3 3 0 0 1 6 0zm6-6a3 3 0 1 1 0-6 3 3 0 0 1 0 6zm0-.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM3 24a3 3 0 1 1 0-6 3 3 0 0 1 0 6zm0-.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zm18 .5a3 3 0 1 1 0-6 3 3 0 0 1 0 6zm0-.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM6 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0zm9-9a3 3 0 1 1-6 0 3 3 0 0 1 6 0zm-3 2.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM6 3a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM3 5.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z"/>
    </symbol>
    <symbol id="s-nvidia" viewBox="0 0 24 24">
      <path fill="currentColor" d="M8.948 8.798v-1.43a6.7 6.7 0 0 1 .424-.018c3.922-.124 6.493 3.374 6.493 3.374s-2.774 3.851-5.75 3.851c-.398 0-.787-.062-1.158-.185v-4.346c1.528.185 1.837.857 2.747 2.385l2.04-1.714s-1.492-1.952-4-1.952a6.016 6.016 0 0 0-.796.035m0-4.735v2.138l.424-.027c5.45-.185 9.01 4.47 9.01 4.47s-4.08 4.964-8.33 4.964c-.37 0-.733-.035-1.095-.097v1.325c.3.035.61.062.91.062 3.957 0 6.82-2.023 9.593-4.408.459.371 2.34 1.263 2.73 1.652-2.633 2.208-8.772 3.984-12.253 3.984-.335 0-.653-.018-.971-.053v1.864H24V4.063zm0 10.326v1.131c-3.657-.654-4.673-4.46-4.673-4.46s1.758-1.944 4.673-2.262v1.237H8.94c-1.528-.186-2.73 1.245-2.73 1.245s.68 2.412 2.739 3.11M2.456 10.9s2.164-3.197 6.5-3.533V6.201C4.153 6.59 0 10.653 0 10.653s2.35 6.802 8.948 7.42v-1.237c-4.84-.6-6.492-5.936-6.492-5.936z"/>
    </symbol>
    <symbol id="s-rust" viewBox="0 0 24 24">
      <path fill="currentColor" d="M23.8346 11.7033l-1.0073-.6236a13.7268 13.7268 0 00-.0283-.2936l.8656-.8069a.3483.3483 0 00-.1154-.578l-1.1066-.414a8.4958 8.4958 0 00-.087-.2856l.6904-.9587a.3462.3462 0 00-.2257-.5446l-1.1663-.1894a9.3574 9.3574 0 00-.1407-.2622l.49-1.0761a.3437.3437 0 00-.0274-.3361.3486.3486 0 00-.3006-.154l-1.1845.0416a6.7444 6.7444 0 00-.1873-.2268l.2723-1.153a.3472.3472 0 00-.417-.4172l-1.1532.2724a14.0183 14.0183 0 00-.2278-.1873l.0415-1.1845a.3442.3442 0 00-.49-.328l-1.076.491c-.0872-.0476-.1742-.0952-.2623-.1407l-.1903-1.1673A.3483.3483 0 0016.256.955l-.9597.6905a8.4867 8.4867 0 00-.2855-.086l-.414-1.1066a.3483.3483 0 00-.5781-.1154l-.8069.8666a9.2936 9.2936 0 00-.2936-.0284L12.2946.1683a.3462.3462 0 00-.5892 0l-.6236 1.0073a13.7383 13.7383 0 00-.2936.0284L9.9803.3374a.3462.3462 0 00-.578.1154l-.4141 1.1065c-.0962.0274-.1903.0567-.2855.086L7.744.955a.3483.3483 0 00-.5447.2258L7.009 2.348a9.3574 9.3574 0 00-.2622.1407l-1.0762-.491a.3462.3462 0 00-.49.328l.0416 1.1845a7.9826 7.9826 0 00-.2278.1873L3.8413 3.425a.3472.3472 0 00-.4171.4171l.2713 1.1531c-.0628.075-.1255.1509-.1863.2268l-1.1845-.0415a.3462.3462 0 00-.328.49l.491 1.0761a9.167 9.167 0 00-.1407.2622l-1.1662.1894a.3483.3483 0 00-.2258.5446l.6904.9587a13.303 13.303 0 00-.087.2855l-1.1065.414a.3483.3483 0 00-.1155.5781l.8656.807a9.2936 9.2936 0 00-.0283.2935l-1.0073.6236a.3442.3442 0 000 .5892l1.0073.6236c.008.0982.0182.1964.0283.2936l-.8656.8079a.3462.3462 0 00.1155.578l1.1065.4141c.0273.0962.0567.1914.087.2855l-.6904.9587a.3452.3452 0 00.2268.5447l1.1662.1893c.0456.088.0922.1751.1408.2622l-.491 1.0762a.3462.3462 0 00.328.49l1.1834-.0415c.0618.0769.1235.1528.1873.2277l-.2713 1.1541a.3462.3462 0 00.4171.4161l1.153-.2713c.075.0638.151.1255.2279.1863l-.0415 1.1845a.3442.3442 0 00.49.327l1.0761-.49c.087.0486.1741.0951.2622.1407l.1903 1.1662a.3483.3483 0 00.5447.2268l.9587-.6904a9.299 9.299 0 00.2855.087l.414 1.1066a.3452.3452 0 00.5781.1154l.8079-.8656c.0972.0111.1954.0203.2936.0294l.6236 1.0073a.3472.3472 0 00.5892 0l.6236-1.0073c.0982-.0091.1964-.0183.2936-.0294l.8069.8656a.3483.3483 0 00.578-.1154l.4141-1.1066a8.4626 8.4626 0 00.2855-.087l.9587.6904a.3452.3452 0 00.5447-.2268l.1903-1.1662c.088-.0456.1751-.0931.2622-.1407l1.0762.49a.3472.3472 0 00.49-.327l-.0415-1.1845a6.7267 6.7267 0 00.2267-.1863l1.1531.2713a.3472.3472 0 00.4171-.416l-.2713-1.1542c.0628-.0749.1255-.1508.1863-.2278l1.1845.0415a.3442.3442 0 00.328-.49l-.49-1.076c.0475-.0872.0951-.1742.1407-.2623l1.1662-.1893a.3483.3483 0 00.2258-.5447l-.6904-.9587.087-.2855 1.1066-.414a.3462.3462 0 00.1154-.5781l-.8656-.8079c.0101-.0972.0202-.1954.0283-.2936l1.0073-.6236a.3442.3442 0 000-.5892zm-6.7413 8.3551a.7138.7138 0 01.2986-1.396.714.714 0 11-.2997 1.396zm-.3422-2.3142a.649.649 0 00-.7715.5l-.3573 1.6685c-1.1035.501-2.3285.7795-3.6193.7795a8.7368 8.7368 0 01-3.6951-.814l-.3574-1.6684a.648.648 0 00-.7714-.499l-1.473.3158a8.7216 8.7216 0 01-.7613-.898h7.1676c.081 0 .1356-.0141.1356-.088v-2.536c0-.074-.0536-.0881-.1356-.0881h-2.0966v-1.6077h2.2677c.2065 0 1.1065.0587 1.394 1.2088.0901.3533.2875 1.5044.4232 1.8729.1346.413.6833 1.2381 1.2685 1.2381h3.5716a.7492.7492 0 00.1296-.0131 8.7874 8.7874 0 01-.8119.9526zM6.8369 20.024a.714.714 0 11-.2997-1.396.714.714 0 01.2997 1.396zM4.1177 8.9972a.7137.7137 0 11-1.304.5791.7137.7137 0 011.304-.579zm-.8352 1.9813l1.5347-.6824a.65.65 0 00.33-.8585l-.3158-.7147h1.2432v5.6025H3.5669a8.7753 8.7753 0 01-.2834-3.348zm6.7343-.5437V8.7836h2.9601c.153 0 1.0792.1772 1.0792.8697 0 .575-.7107.7815-1.2948.7815zm10.7574 1.4862c0 .2187-.008.4363-.0243.651h-.9c-.09 0-.1265.0586-.1265.1477v.413c0 .973-.5487 1.1846-1.0296 1.2382-.4576.0517-.9648-.1913-1.0275-.4717-.2704-1.5186-.7198-1.8436-1.4305-2.4034.8817-.5599 1.799-1.386 1.799-2.4915 0-1.1936-.819-1.9458-1.3769-2.3153-.7825-.5163-1.6491-.6195-1.883-.6195H5.4682a8.7651 8.7651 0 014.907-2.7699l1.0974 1.151a.648.648 0 00.9182.0213l1.227-1.1743a8.7753 8.7753 0 016.0044 4.2762l-.8403 1.8982a.652.652 0 00.33.8585l1.6178.7188c.0283.2875.0425.577.0425.8717zm-9.3006-9.5993a.7128.7128 0 11.984 1.0316.7137.7137 0 01-.984-1.0316zm8.3389 6.71a.7107.7107 0 01.9395-.3625.7137.7137 0 11-.9405.3635z"/>
    </symbol>
    <symbol id="s-searxng" viewBox="0 0 24 24">
      <path fill="currentColor" d="m13.716 17.261 6.873 6.582L24 20.282l-6.824-6.536a9.11 9.11 0 0 0 1.143-4.43c0-5.055-4.105-9.159-9.16-9.159S0 4.261 0 9.316c0 5.055 4.104 9.159 9.159 9.159a9.11 9.11 0 0 0 4.557-1.214ZM9.159 2.773a6.546 6.546 0 0 1 6.543 6.543 6.545 6.545 0 0 1-6.543 6.542 6.545 6.545 0 0 1-6.542-6.542 6.545 6.545 0 0 1 6.542-6.543ZM7.26 5.713a4.065 4.065 0 0 1 4.744.747 4.064 4.064 0 0 1 .707 4.749l1.157.611a5.376 5.376 0 0 0-.935-6.282 5.377 5.377 0 0 0-6.274-.987l.601 1.162Z"/>
    </symbol>
    <symbol id="s-gemma" viewBox="0 0 48 48">
      <path fill="url(#m3-gemma-grad)" d="M24 3 C25.8 15 33 22.2 45 24 C33 25.8 25.8 33 24 45 C22.2 33 15 25.8 3 24 C15 22.2 22.2 15 24 3 Z"/>
      <circle cx="38" cy="10" r="3.4" fill="#4285F4"/>
      <circle cx="10" cy="38" r="2.6" fill="#34A853"/>
    </symbol>
    <symbol id="s-colab" viewBox="0 0 48 48">
      <rect width="48" height="48" rx="12" fill="#FEF7E0"/>
      <path fill="none" stroke="#F9AB00" stroke-width="5.2" stroke-linecap="round" d="M20.5 16.5 A8.5 8.5 0 1 0 20.5 31.5"/>
      <path fill="none" stroke="#FBBC04" stroke-width="5.2" stroke-linecap="round" d="M27.5 31.5 A8.5 8.5 0 1 0 27.5 16.5"/>
      <path fill="none" stroke="#E37400" stroke-width="5.2" stroke-linecap="round" d="M18 24 C21 19 27 29 30 24"/>
    </symbol>
    <symbol id="s-obr" viewBox="0 0 512 512">
      <rect width="512" height="512" rx="112" fill="url(#m3-obr-bg)"/>
      <path fill="url(#m3-obr-blade)" fill-rule="evenodd" d="M22.2,263.9 L99.4,255.4 L174,245.4 L204.3,229.2 L204.8,188.4 L230,220.7 L246.7,218.7 L262.3,212.6 L269.4,172.3 L289.1,208.1 L323.4,208.1 L394,181.9 L466.2,153.2 L434.4,180.4 L414.2,219.8 L381.9,219.3 L370.3,258.6 L341,253 L329.9,294.4 L307.7,282.8 L287.5,305 L274.9,331.7 L251.2,314 L222.9,303.9 L208.8,324.6 L179.5,293.3 L156.3,311.9 L127.6,282.7 L99.3,298.3 L63,273 Z M274.8,263.1 A17,17 0 1 0 240.8,263.1 A17,17 0 1 0 274.8,263.1 Z"/>
    </symbol>

    <!-- Sleek Minimalist Material Open-Chevron Tips (Zero Clunky Triangles) -->
    <marker id="ma-blue" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="9" markerHeight="9" orient="auto">
      <path d="M3,2.2 L8.8,6 L3,9.8" fill="none" stroke="#1A73E8" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
    <marker id="ma-purple" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="9" markerHeight="9" orient="auto">
      <path d="M3,2.2 L8.8,6 L3,9.8" fill="none" stroke="#7C3AED" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
    <marker id="ma-green" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="9" markerHeight="9" orient="auto">
      <path d="M3,2.2 L8.8,6 L3,9.8" fill="none" stroke="#1E8E3E" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
    <marker id="ma-amber" viewBox="0 0 12 12" refX="9" refY="6" markerWidth="9" markerHeight="9" orient="auto">
      <path d="M3,2.2 L8.8,6 L3,9.8" fill="none" stroke="#E37400" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>
    </marker>
  </defs>
  <style>
    text { font-family: "Google Sans", "Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    .h1 { font-size: 23px; font-weight: 700; fill: #0F172A; letter-spacing: -0.02em; }
    .sub { font-size: 13.5px; font-weight: 500; fill: #475569; }
    .kicker { font-size: 11px; font-weight: 800; letter-spacing: 0.09em; text-transform: uppercase; fill: #1A73E8; }
    .card-t { font-size: 16.5px; font-weight: 700; fill: #0F172A; }
    .card-s { font-size: 12.5px; font-weight: 500; fill: #475569; }
    .mono { font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace; }
    .pill-t { font-size: 11.5px; font-weight: 700; }
    .pipe { fill: none; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
    .pipe-glow { fill: none; stroke-width: 8; stroke-linecap: round; stroke-linejoin: round; opacity: 0.14; }
    .led-pulse { animation: led-p 2s ease-in-out infinite; }
    @keyframes led-p { 0%,100% { opacity: 0.45; } 50% { opacity: 1; } }
    .sketch-1 { stroke-dasharray: 180; stroke-dashoffset: 180; animation: sk 4.5s ease-in-out infinite; }
    .sketch-2 { stroke-dasharray: 120; stroke-dashoffset: 120; animation: sk 4.5s ease-in-out 0.6s infinite; }
    @keyframes sk { 0% { stroke-dashoffset: 180; opacity: 0.2; } 45%,82% { stroke-dashoffset: 0; opacity: 1; } 100% { stroke-dashoffset: 0; opacity: 0.2; } }
    .mtp-1 { animation: mtp 2.2s ease-in-out 0s infinite; }
    .mtp-2 { animation: mtp 2.2s ease-in-out 0.25s infinite; }
    .mtp-3 { animation: mtp 2.2s ease-in-out 0.5s infinite; }
    @keyframes mtp { 0%,100% { opacity: 0.4; transform: translateY(0); } 40%,65% { opacity: 1; transform: translateY(-2px); } }
    .probe-bounce { animation: pb 3.2s ease-in-out infinite; }
    @keyframes pb { 0% { transform: translateX(-34px); opacity: 0; } 30% { opacity: 1; } 50% { transform: translateX(0px); opacity: 1; } 75% { transform: translateX(-22px) translateY(14px); opacity: 0.5; } 100% { transform: translateX(-34px) translateY(20px); opacity: 0; } }
    .xss-deflect { animation: xd 3.6s ease-in-out infinite; }
    @keyframes xd { 0%,15% { transform: translateX(-28px); opacity: 0; } 45% { transform: translateX(0px); opacity: 1; } 75% { transform: translateX(-18px) translateY(-14px); opacity: 0.35; } 100% { transform: translateX(-28px) translateY(-18px); opacity: 0; } }
  </style>"""


def editorial_engineer(x, y, scale=1.0):
    """Editorial Material You half-body illustration: Systems engineer with layered hair,
    tailored dark-blue hoodie, headphones around neck, seated cleanly behind a sleek silver laptop."""
    return f"""  <g transform="translate({x},{y}) scale({scale})">
    <!-- Subtle editorial backdrop halo -->
    <ellipse cx="64" cy="96" rx="54" ry="14" fill="#DBEAFE" opacity="0.7"/>
    <!-- Shoulders & tailored pullover with depth shading -->
    <path d="M18,100 C20,72 34,62 64,62 C94,62 108,72 110,100 Z" fill="#1E3A8A"/>
    <path d="M64,62 C86,62 102,70 107,100 L76,100 C74,80 68,68 64,62 Z" fill="#172554" opacity="0.45"/>
    <!-- Collar & inner white tee -->
    <path d="M51,62 Q64,74 77,62 L73,58 L55,58 Z" fill="#F8FAFC"/>
    <!-- Headphones resting around neck -->
    <path d="M46,64 C46,76 82,76 82,64" fill="none" stroke="#334155" stroke-width="4" stroke-linecap="round"/>
    <rect x="40" y="61" width="9" height="14" rx="4.5" fill="#0F172A"/>
    <rect x="79" y="61" width="9" height="14" rx="4.5" fill="#0F172A"/>
    <!-- Neck with realistic chin shadow -->
    <path d="M56,48 H72 V62 C72,66 56,66 56,62 Z" fill="#D99B72"/>
    <path d="M56,51 Q64,57 72,51 V56 Q64,60 56,56 Z" fill="#B5744B" opacity="0.55"/>
    <!-- Head & Jawline (realistic proportions, subtle ear + cheekbone shading) -->
    <ellipse cx="47" cy="36" rx="3.8" ry="5.5" fill="#D99B72"/>
    <ellipse cx="81" cy="36" rx="3.8" ry="5.5" fill="#C98A61"/>
    <path d="M48,26 C48,14 80,14 80,26 V37 C80,48 72,54 64,54 C56,54 48,48 48,37 Z" fill="#E4A982"/>
    <path d="M68,20 C76,22 80,28 80,37 C80,47 72,53 64,54 C70,51 74,44 74,36 C74,28 72,23 68,20 Z" fill="#C98A61" opacity="0.42"/>
    <!-- Layered natural hair -->
    <path d="M46,32 C44,16 54,8 66,9 C78,10 84,18 82,32 C80,23 74,19 64,20 C56,21 50,24 46,32 Z" fill="#1E1B24"/>
    <path d="M52,14 C60,11 70,11 76,16" fill="none" stroke="#3F3B4A" stroke-width="2" stroke-linecap="round"/>
    <!-- Subtle beard / stubble contour -->
    <path d="M49,39 C50,49 57,54 64,54 C71,54 78,49 79,39 C76,45 71,47 64,47 C57,47 52,45 49,39 Z" fill="#2A242D" opacity="0.72"/>
    <!-- Natural eyebrows, eyes, nose bridge & calm smile -->
    <path d="M53,31 Q57,29.5 60,31 M68,31 Q71,29.5 75,31" fill="none" stroke="#1E1B24" stroke-width="1.8" stroke-linecap="round"/>
    <circle cx="57" cy="35" r="1.7" fill="#1E1B24"/><circle cx="71" cy="35" r="1.7" fill="#1E1B24"/>
    <path d="M64,34 L63,40 L66,40.5" fill="none" stroke="#B5744B" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M59,44.5 Q64,47.2 69,44.5" fill="none" stroke="#F8FAFC" stroke-width="1.5" stroke-linecap="round"/>
    <!-- Sleek modern aluminum laptop in foreground -->
    <path d="M22,74 L106,74 L102,102 L26,102 Z" fill="#E2E8F0" stroke="#94A3B8" stroke-width="1.4"/>
    <circle cx="64" cy="88" r="4.2" fill="#94A3B8" opacity="0.75"/>
    <rect x="14" y="100" width="100" height="5" rx="2.5" fill="#CBD5E1"/>
  </g>"""


def editorial_designer(x, y, scale=1.0):
    """Editorial Material You half-body illustration: Creative researcher/designer with glasses,
    flowing dark hair, warm terracotta cardigan, holding a modern smartphone/tablet."""
    return f"""  <g transform="translate({x},{y}) scale({scale})">
    <ellipse cx="64" cy="96" rx="54" ry="14" fill="#F3E8FD" opacity="0.8"/>
    <!-- Back flowing hair volume -->
    <path d="M40,26 C35,44 36,68 42,78 L86,78 C92,68 93,44 88,26 C84,12 44,12 40,26 Z" fill="#23192D"/>
    <!-- Shoulders & warm terracotta cardigan over cream top -->
    <path d="M20,100 C22,73 36,63 64,63 C92,63 106,73 108,100 Z" fill="#C2410C"/>
    <path d="M52,63 L64,98 L76,63 Z" fill="#FFF7ED"/>
    <path d="M64,63 C86,63 102,71 106,100 L78,100 C77,82 72,70 64,63 Z" fill="#9A3412" opacity="0.42"/>
    <!-- Neck & head -->
    <path d="M57,48 H71 V64 C71,68 57,68 57,64 Z" fill="#F1C29B"/>
    <path d="M57,51 Q64,57 71,51 V56 Q64,60 57,56 Z" fill="#D49A70" opacity="0.5"/>
    <path d="M49,27 C49,15 79,15 79,27 V37 C79,48 72,53 64,53 C56,53 49,48 49,37 Z" fill="#F6CCA8"/>
    <!-- Side-swept bangs -->
    <path d="M47,30 C48,14 62,10 74,14 C82,17 83,26 81,32 C76,22 66,19 56,22 C52,24 49,27 47,30 Z" fill="#23192D"/>
    <path d="M55,15 C64,13 72,14 78,19" fill="none" stroke="#4C3B5C" stroke-width="1.8" stroke-linecap="round"/>
    <!-- Modern thin-frame glasses & features -->
    <circle cx="57" cy="35" r="5.5" fill="rgba(255,255,255,0.28)" stroke="#334155" stroke-width="1.5"/>
    <circle cx="71" cy="35" r="5.5" fill="rgba(255,255,255,0.28)" stroke="#334155" stroke-width="1.5"/>
    <line x1="62.5" y1="35" x2="65.5" y2="35" stroke="#334155" stroke-width="1.5"/>
    <circle cx="57" cy="35" r="1.6" fill="#1E293B"/><circle cx="71" cy="35" r="1.6" fill="#1E293B"/>
    <path d="M64,35 L63.2,40 L65.4,40.4" fill="none" stroke="#C68B63" stroke-width="1.3" stroke-linecap="round"/>
    <path d="M59.5,44.5 Q64,47.5 68.5,44.5" fill="none" stroke="#9A3412" stroke-width="1.6" stroke-linecap="round"/>
    <!-- Modern tablet held cleanly in foreground -->
    <rect x="76" y="68" width="38" height="32" rx="6" fill="#1E293B" stroke="#64748B" stroke-width="1.2"/>
    <rect x="80" y="72" width="30" height="24" rx="3" fill="#F3E8FD"/>
    <path d="M84,92 L91,81 L96,87 L102,78 L107,92 Z" fill="#7C3AED" opacity="0.8"/>
  </g>"""


def original_thunder_tigress(x, y, scale=1.0):
    """Original, bespoke modern editorial vector mascot: sleek winged-helm Thunder Tigress
    guardian crafted from scratch in crisp geometric Material layers (zero reused repo art)."""
    return f"""  <g transform="translate({x},{y}) scale({scale})">
    <!-- Radiant Material shield backdrop -->
    <circle cx="52" cy="54" r="46" fill="#EFF6FF" stroke="#BFDBFE" stroke-width="1.6"/>
    <circle cx="52" cy="54" r="38" fill="url(#m3-gemma-grad)" opacity="0.14"/>
    <!-- Sculpted Norse winged helm plumes -->
    <path d="M22,42 C8,34 4,18 14,8 C18,18 24,24 31,28 C25,18 26,8 34,4 C36,16 37,26 38,34 Z" fill="#E2E8F0" stroke="#1E293B" stroke-width="2" stroke-linejoin="round"/>
    <path d="M82,42 C96,34 100,18 90,8 C86,18 80,24 73,28 C79,18 78,8 70,4 C68,16 67,26 66,34 Z" fill="#E2E8F0" stroke="#1E293B" stroke-width="2" stroke-linejoin="round"/>
    <!-- Heroic royal-indigo shoulder cape -->
    <path d="M22,86 C26,68 38,62 52,62 C66,62 78,68 82,86 C72,94 32,94 22,86 Z" fill="#1E3A8A" stroke="#0F172A" stroke-width="2"/>
    <path d="M40,66 L52,88 L64,66 Z" fill="#38BDF8" opacity="0.85"/>
    <!-- Tiger ears & angular snow-tiger head -->
    <path d="M28,36 L22,22 L38,28 Z" fill="#CBD5E1" stroke="#0F172A" stroke-width="2" stroke-linejoin="round"/>
    <path d="M76,36 L82,22 L66,28 Z" fill="#CBD5E1" stroke="#0F172A" stroke-width="2" stroke-linejoin="round"/>
    <path d="M24,48 C24,28 80,28 80,48 C80,64 68,74 52,74 C36,74 24,64 24,48 Z" fill="#F1F5F9" stroke="#0F172A" stroke-width="2.2"/>
    <!-- Sleek cheek tufts -->
    <path d="M24,48 L16,54 L26,57 L20,64 L32,63" fill="#E2E8F0" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
    <path d="M80,48 L88,54 L78,57 L84,64 L72,63" fill="#E2E8F0" stroke="#0F172A" stroke-width="1.8" stroke-linejoin="round"/>
    <!-- Steel helm brow crown with glowing cyan lightning gem -->
    <path d="M26,40 C36,24 68,24 78,40 L74,45 C62,38 42,38 30,45 Z" fill="#94A3B8" stroke="#0F172A" stroke-width="2" stroke-linejoin="round"/>
    <path d="M52,27 L58,36 L52,44 L46,36 Z" fill="#38BDF8" stroke="#0F172A" stroke-width="1.5"/>
    <!-- Crisp dark slate tiger stripes -->
    <path d="M28,49 L38,51 M29,56 L37,56 M76,49 L66,51 M75,56 L67,56" stroke="#334155" stroke-width="2.4" stroke-linecap="round"/>
    <!-- Fierce, bright golden amber eyes with crisp catchlights -->
    <path d="M34,49 Q41,44 47,50 Q41,55 34,49 Z" fill="#F59E0B" stroke="#0F172A" stroke-width="1.6"/>
    <circle cx="41" cy="49.5" r="2.6" fill="#0F172A"/><circle cx="42.2" cy="48.2" r="1" fill="#FFFFFF"/>
    <path d="M70,49 Q63,44 57,50 Q63,55 70,49 Z" fill="#F59E0B" stroke="#0F172A" stroke-width="1.6"/>
    <circle cx="63" cy="49.5" r="2.6" fill="#0F172A"/><circle cx="64.2" cy="48.2" r="1" fill="#FFFFFF"/>
    <!-- Muzzle & confident feline grin -->
    <ellipse cx="52" cy="62" rx="14" ry="9.5" fill="#FFFFFF"/>
    <path d="M47,58 Q52,55 57,58 L52,63 Z" fill="#0F172A"/>
    <path d="M52,63 V66 M46,66 Q49,69 52,66 Q55,69 58,66" fill="none" stroke="#0F172A" stroke-width="1.7" stroke-linecap="round"/>
    <!-- Glowing electric bolt spark floating by crest -->
    <path d="M88,16 L81,27 L87,27 L83,37 L95,24 L89,24 Z" fill="#38BDF8" stroke="#0284C7" stroke-width="1" class="led-pulse"/>
  </g>"""


def sculpted_thor_iso(x, y, w=156, accent="#76B900", tag_text="thor-1", role_text="Gemma 4 + Gateway", metric_text="~55 tok/s · 262K"):
    """Sculpted 3D isometric NVIDIA Jetson AGX Thor developer kit with aluminum chassis,
    ribbed top cooling grille, glowing NVIDIA green power LED, and crisp Material role card."""
    s = w / 180.0
    return f"""  <g transform="translate({x},{y})">
    <g transform="scale({s:.4f})">
      <!-- Ground shadow -->
      <ellipse cx="90" cy="70" rx="88" ry="8" fill="#0F172A" opacity="0.14"/>
      <!-- Dark matte lower heatsink base -->
      <path d="M4,44 H146 V63 H126 V58 H96 V63 H4 Z" fill="#1E293B"/>
      <path d="M146,44 L180,22 V41 L146,63 Z" fill="#0F172A"/>
      <!-- Side I/O ports (QSFP28 + RJ45) -->
      <g transform="matrix(1,-0.64,0,1,146,44)">
        <rect x="5" y="5" width="9" height="7" rx="1.2" fill="#38BDF8"/>
        <rect x="17" y="5" width="7" height="7" rx="1.2" fill="#94A3B8"/>
        <circle cx="29" cy="8.5" r="2.2" fill="#84CC16" class="led-pulse"/>
      </g>
      <!-- Brushed aluminum top slab -->
      <rect x="4" y="25" width="142" height="19" rx="2" fill="url(#m3-metal-front)"/>
      <path d="M146,25 L180,3 V22 L146,44 Z" fill="#475569"/>
      <path d="M4,25 L38,3 H180 L146,25 Z" fill="url(#m3-metal-top)"/>
      <!-- Ribbed black intake grille -->
      <path d="M18,22 L44,6 H104 L78,22 Z" fill="#0F172A"/>
      <path d="M25,19 L49,8 M35,19 L59,8 M45,19 L69,8 M55,19 L79,8 M65,19 L89,8 M75,19 L99,8" stroke="#334155" stroke-width="1.3"/>
      <!-- Glowing power strip & NVIDIA mark -->
      <rect x="12" y="33" width="38" height="3.2" rx="1.6" fill="{accent}" class="led-pulse"/>
      <use href="#s-nvidia" x="122" y="28" width="14" height="14" color="#76B900"/>
    </g>
    <!-- Clean Material 3 Role Badge Card directly beneath hardware -->
    <rect x="-4" y="76" width="{w + 8:.0f}" height="86" rx="16" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.4" filter="url(#m3-elev-1)"/>
    <rect x="-4" y="76" width="{w + 8:.0f}" height="5" rx="2.5" fill="{accent}"/>
    <text x="10" y="102" font-size="14" font-weight="800" fill="#0F172A">{tag_text}</text>
    <text x="10" y="122" font-size="12" font-weight="600" fill="#334155">{role_text}</text>
    <rect x="10" y="132" width="{w - 20:.0f}" height="22" rx="11" fill="#F1F5F9"/>
    <text x="{w / 2:.0f}" y="147" text-anchor="middle" font-size="10.8" font-weight="700" fill="#1E293B" class="mono">{metric_text}</text>
  </g>"""


def save_svg(filename, width, height, label, body):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{label}">
{M3_DEFS}
  <rect width="{width}" height="{height}" rx="24" fill="url(#m3-canvas-bg)"/>
  <rect width="{width}" height="{height}" rx="24" fill="url(#m3-dots)"/>
{body}
</svg>
"""
    (OUT / filename).write_text(svg)
    print(f"Wrote {OUT / filename} ({len(svg)} bytes)")


def build_fig1_perimeter():
    """Figure 34.1: Editorial Material 3 Sovereign Perimeter Scene.
    Real illustrated users with Cub UI + openBatarangs TUI -> Blocked Home Firewall Shield ->
    Tailscale WireGuard & Funnel Glass Channels -> Argon2id/XChaCha20 Vault -> Rust Gateway."""
    body = f"""
  <!-- Header -->
  <text x="36" y="42" class="kicker">01 · SOVEREIGN ACCESS PERIMETER &amp; ZERO-TRUST IDENTITY</text>
  <text x="36" y="70" class="h1">Zero Open Home Ports: Tailscale WireGuard, Auto-TLS Funnel &amp; Local Keyring</text>
  <text x="36" y="92" class="sub">External port scans bounce off a closed residential firewall while authenticated devices tunnel directly to thor-1.</text>

  <!-- LEFT: REAL USERS & ACTUAL UX MOCKUPS -->
  <!-- User 1: Browser/Mobile Creative User + Mini Thor Tigress Cub UI -->
  <rect x="32" y="118" width="328" height="196" rx="22" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.4" filter="url(#m3-elev-1)"/>
  {editorial_designer(40, 146, 0.98)}
  <!-- Mini Cub Material 3 Chat UI Screen -->
  <rect x="164" y="136" width="180" height="160" rx="14" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.2"/>
  <rect x="164" y="136" width="180" height="26" rx="14" fill="#FFFFFF"/>
  <circle cx="178" cy="149" r="4" fill="#22C55E"/>
  <text x="188" y="153" font-size="10.5" font-weight="700" fill="#0F172A">Thor Tigress Cub</text>
  <rect x="292" y="142" width="44" height="14" rx="7" fill="#F3E8FD"/>
  <text x="314" y="152" text-anchor="middle" font-size="8.5" font-weight="700" fill="#7C3AED">Gemma 4</text>
  <!-- Prompt + Live SVG preview inside Cub UI -->
  <rect x="174" y="170" width="160" height="24" rx="8" fill="#E8F0FE"/>
  <text x="182" y="185" font-size="9.5" font-weight="600" fill="#174EA6">📎 PDF + "Draw Seattle SVG"</text>
  <rect x="174" y="200" width="160" height="62" rx="10" fill="#0F172A"/>
  <path class="sketch-1" d="M186,252 L212,216 L232,238 L256,210 L292,252 Z" fill="none" stroke="url(#m3-gemma-grad)" stroke-width="2.6" stroke-linejoin="round"/>
  <path class="sketch-2" d="M202,252 V226 M195,226 H209" stroke="#F8FAFC" stroke-width="1.8" stroke-linecap="round"/>
  <rect x="282" y="206" width="46" height="13" rx="6.5" fill="#7C3AED"/>
  <text x="305" y="215.5" text-anchor="middle" font-size="7.8" font-weight="800" fill="#FFFFFF">LIVE SVG</text>
  <rect x="174" y="268" width="160" height="20" rx="10" fill="#E6F4EA"/>
  <text x="254" y="281" text-anchor="middle" font-size="8.6" font-weight="700" fill="#137333">Browser-Only History · 0 Cloud DB</text>

  <!-- User 2: Systems Engineer + Mini openBatarangs TUI Screen -->
  <rect x="32" y="336" width="328" height="196" rx="22" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.4" filter="url(#m3-elev-1)"/>
  {editorial_engineer(40, 366, 0.98)}
  <!-- Mini openBatarangs Terminal Window -->
  <rect x="164" y="354" width="180" height="160" rx="14" fill="#0B1120" stroke="#334155" stroke-width="1.2"/>
  <circle cx="178" cy="367" r="3.5" fill="#EF4444"/><circle cx="190" cy="367" r="3.5" fill="#F59E0B"/><circle cx="202" cy="367" r="3.5" fill="#22C55E"/>
  <use href="#s-obr" x="318" y="359" width="18" height="18"/>
  <text x="174" y="390" font-size="10" fill="#38BDF8" class="mono">$ openbatrangs --thor</text>
  <text x="174" y="408" font-size="9.5" fill="#94A3B8" class="mono">▸ thought (1.1s)</text>
  <rect x="174" y="418" width="160" height="44" rx="8" fill="#1E293B"/>
  <text x="182" y="434" font-size="9" fill="#86EFAC" class="mono">+ fn verify_key() ...</text>
  <text x="182" y="450" font-size="9" fill="#FDE047" class="mono">✓ bwrap cargo test ok</text>
  <rect x="174" y="472" width="160" height="28" rx="8" fill="#111827" stroke="#22C55E" stroke-opacity="0.45"/>
  <text x="182" y="490" font-size="9.5" font-weight="700" fill="#4ADE80" class="mono">GPU 55 t/s · 68W · 54°C</text>

  <!-- CENTER: HOME NAT FIREWALL SHIELD (0 PORTS OPEN) + TAILSCALE PORTALS -->
  <!-- Firewall Vertical Glass Wall (labels placed cleanly away from pipe crossings) -->
  <rect x="430" y="118" width="38" height="414" rx="19" fill="#FEE2E2" stroke="#EF4444" stroke-width="1.8" stroke-dasharray="7 5"/>
  <text x="449" y="170" text-anchor="middle" font-size="9.8" font-weight="800" fill="#B91C1C" transform="rotate(-90 449 170)" letter-spacing="0.06em">FIREWALL</text>
  <text x="449" y="428" text-anchor="middle" font-size="9.8" font-weight="800" fill="#B91C1C" transform="rotate(-90 449 428)" letter-spacing="0.06em">0 INBOUND PORTS</text>

  <!-- Animated Blocked External Probe Bouncing Off Firewall -->
  <g class="probe-bounce">
    <rect x="372" y="294" width="54" height="22" rx="11" fill="#DC2626"/>
    <text x="399" y="309" text-anchor="middle" font-size="9.5" font-weight="800" fill="#FFFFFF">✗ Scan</text>
  </g>

  <!-- Tailscale Sovereign Mesh Portal Card (Piercing Safely Outbound-Only) -->
  <rect x="502" y="118" width="268" height="254" rx="24" fill="#FFFFFF" stroke="#BFDBFE" stroke-width="1.8" filter="url(#m3-elev-2)"/>
  <rect x="518" y="134" width="44" height="44" rx="14" fill="#E8F0FE"/>
  <use href="#s-tailscale" x="526" y="142" width="28" height="28" color="#1A73E8"/>
  <text x="574" y="154" class="card-t">Tailscale Mesh</text>
  <text x="574" y="172" class="card-s">Outbound-only WireGuard</text>

  <!-- Channel 1: Funnel Auto-TLS -->
  <rect x="518" y="192" width="236" height="72" rx="14" fill="#F5F3FF" stroke="#DDD6FE"/>
  <text x="532" y="213" font-size="12.5" font-weight="800" fill="#6D28D9">Tailscale Funnel (HTTPS)</text>
  <text x="532" y="231" font-size="11" fill="#4C1D95" class="mono">voltforge.tech → ts.net</text>
  <text x="532" y="250" font-size="11" fill="#5B21B6">TLS terminates locally on Thor</text>

  <!-- Channel 2: Private WireGuard Tailnet -->
  <rect x="518" y="278" width="236" height="76" rx="14" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="532" y="299" font-size="12.5" font-weight="800" fill="#1D4ED8">Private Tailnet (P2P)</text>
  <text x="532" y="317" font-size="11" fill="#1E40AF" class="mono">100.x.y.z · Noise_IK</text>
  <text x="532" y="336" font-size="11" fill="#1E3A8A">Direct E2E · No vendor decryption</text>

  <!-- Cryptographic Local Keyring Vault -->
  <rect x="502" y="392" width="268" height="140" rx="22" fill="#FFFFFF" stroke="#FDE68A" stroke-width="1.8" filter="url(#m3-elev-1)"/>
  <rect x="518" y="408" width="42" height="42" rx="13" fill="#FEF3C7"/>
  <path d="M542,418 a6.5,6.5 0 0,0 -6.2,8.4 l-4.8,4.8 v4.5 h4.5 v-2.2 h2.2 v-2.2 h2.2 l0.8,-0.8 a6.5,6.5 0 1,0 1.3,-12.5 z m1.9,3.8 a1.8,1.8 0 1,1 0,3.6 a1.8,1.8 0 0,1 0,-3.6 z" fill="#D97706"/>
  <text x="572" y="427" class="card-t">Encrypted Keyring</text>
  <text x="572" y="445" class="card-s">thor-tigress-keyring</text>
  <rect x="518" y="462" width="236" height="30" rx="10" fill="#FFFBEB" stroke="#FCD34D"/>
  <text x="636" y="481" text-anchor="middle" font-size="11.5" font-weight="800" fill="#B45309" class="mono">Argon2id → XChaCha20</text>
  <text x="636" y="514" text-anchor="middle" font-size="11.5" fill="#64748B">Per-user revocable keys · Zero OAuth</text>

  <!-- RIGHT: THOR-1 RUST GATEWAY (LOCALHOST ONLY) -->
  <rect x="822" y="118" width="262" height="414" rx="26" fill="#FFFFFF" stroke="#BBF7D0" stroke-width="2" filter="url(#m3-elev-2)"/>
  <rect x="822" y="118" width="262" height="8" rx="4" fill="url(#m3-nvidia-grad)"/>
  <rect x="842" y="142" width="46" height="46" rx="14" fill="#FFF7ED"/>
  <use href="#s-rust" x="850" y="150" width="30" height="30" color="#C2410C"/>
  <text x="898" y="162" class="card-t">thor-tigress-agent</text>
  <text x="898" y="180" class="card-s">Rust / Axum · 127.0.0.1</text>

  <rect x="842" y="206" width="222" height="48" rx="14" fill="#EFF6FF"/>
  <text x="854" y="227" font-size="12" font-weight="800" fill="#1D4ED8">OpenAI + Anthropic API</text>
  <text x="854" y="244" font-size="9.6" fill="#3B82F6" class="mono">/v1/chat/completions · /v1/messages</text>

  <rect x="842" y="266" width="222" height="48" rx="14" fill="#F0FDF4"/>
  <text x="856" y="287" font-size="12" font-weight="800" fill="#15803D">Live Hardware Telemetry</text>
  <text x="856" y="304" font-size="10.8" fill="#16A34A" class="mono">/v1/system (W · °C · tok/s)</text>

  <rect x="842" y="326" width="222" height="48" rx="14" fill="#F5F3FF"/>
  <text x="856" y="347" font-size="12" font-weight="800" fill="#6D28D9">Cub Web SPA + Live SVG</text>
  <text x="856" y="364" font-size="10.8" fill="#7C3AED">Zero server chat database</text>

  <!-- Original bespoke Thunder Tigress Guardian cleanly anchored in lower right -->
  {original_thunder_tigress(900, 386, 1.02)}
  <text x="953" y="516" text-anchor="middle" font-size="11.5" font-weight="700" fill="#475569">Guarding thor-1 (127.0.0.1)</text>

  <!-- ANIMATED CLEAN HORIZONTAL GLASS PIPES BRIDGING FIREWALL -->
  <path id="f1-p1" class="pipe" stroke="#7C3AED" marker-end="url(#ma-purple)" d="M360,218 H498"/>
  <path class="pipe-glow" stroke="#7C3AED" d="M360,218 H498"/>
  <circle r="5" fill="#7C3AED" stroke="#FFFFFF" stroke-width="1.5"><animateMotion dur="1.9s" repeatCount="indefinite"><mpath href="#f1-p1"/></animateMotion></circle>

  <path id="f1-p2" class="pipe" stroke="#1A73E8" marker-end="url(#ma-blue)" d="M360,434 H394 Q404,434 404,424 V326 Q404,316 414,316 H498"/>
  <path class="pipe-glow" stroke="#1A73E8" d="M360,434 H394 Q404,434 404,424 V326 Q404,316 414,316 H498"/>
  <circle r="5" fill="#1A73E8" stroke="#FFFFFF" stroke-width="1.5"><animateMotion dur="2.3s" repeatCount="indefinite"><mpath href="#f1-p2"/></animateMotion></circle>

  <path id="f1-p3" class="pipe" stroke="#1E8E3E" marker-end="url(#ma-green)" d="M770,248 H818"/>
  <path class="pipe-glow" stroke="#1E8E3E" d="M770,248 H818"/>
  <circle r="5" fill="#1E8E3E" stroke="#FFFFFF" stroke-width="1.5"><animateMotion dur="1.5s" repeatCount="indefinite"><mpath href="#f1-p3"/></animateMotion></circle>

  <path id="f1-p4" class="pipe" stroke="#E37400" marker-end="url(#ma-amber)" d="M770,462 H792 Q800,462 800,454 V302 Q800,294 808,294 H818"/>
  <circle r="4.5" fill="#E37400" stroke="#FFFFFF" stroke-width="1.4"><animateMotion dur="2.2s" repeatCount="indefinite"><mpath href="#f1-p4"/></animateMotion></circle>
"""
    save_svg("sovereign-perimeter.svg", 1120, 560, "Material Design 3 sovereign access perimeter showing realistic users with Thor Tigress Cub and openBatarangs TUI tunneling through Tailscale across a zero-port home firewall into thor-tigress-agent.", body)


def build_fig2_cluster():
    """Figure 34.2: Sculpted 3D Isometric 5-Node Jetson AGX Thor 100 GbE Cluster Rack
    + Managed 100 GbE QSFP28 Switch + Bandwidth Comparison Bar."""
    nodes = [
        ("thor-1 · vLLM", "Gemma 4 + Gateway", "~55 tok/s · :8000", "#1A73E8"),
        ("thor-2 · TRT Edge", "Qwen3.6 35B NVFP4", "~79 tok/s · :8082", "#76B900"),
        ("thor-3 · llama.cpp", "Nemotron 3 GGUF", "~53 tok/s · :8080", "#0891B2"),
        ("thor-4 · QLoRA", "Unsloth + TRL", "122 GiB Isolated", "#16A34A"),
        ("thor-5 · TRT-LLM", "lasso + spark Eval", "5 Rust Rules CI", "#7C3AED"),
    ]
    xs = [44, 256, 468, 680, 892]
    centers = [x + 78 for x in xs]

    thor_units = []
    cables = []
    ports = []
    for idx, ((name, role, metric, col), x, cx) in enumerate(zip(nodes, xs, centers)):
        thor_units.append(sculpted_thor_iso(x, 148, 156, col, name, role, metric))
        cables.append(f"""  <path id="c100-{idx}" class="pipe" stroke="#0EA5E9" d="M{cx},310 V386"/>
  <path class="pipe-glow" stroke="#0EA5E9" d="M{cx},310 V386"/>
  <circle r="4.5" fill="#38BDF8" stroke="#FFFFFF" stroke-width="1.3"><animateMotion dur="{1.2 + idx*0.2:.1f}s" repeatCount="indefinite"><mpath href="#c100-{idx}"/></animateMotion></circle>
  <circle r="3.8" fill="#84CC16" stroke="#FFFFFF" stroke-width="1.1"><animateMotion dur="{1.4 + idx*0.2:.1f}s" repeatCount="indefinite" keyPoints="1;0" keyTimes="0;1" calcMode="linear"><mpath href="#c100-{idx}"/></animateMotion></circle>""")
        ports.append(f"""  <rect x="{cx - 18}" y="394" width="36" height="20" rx="4" fill="#0B1120" stroke="#475569" stroke-width="1.2"/>
  <rect x="{cx - 10}" y="401" width="20" height="7" rx="1.5" fill="#38BDF8" opacity="0.75"/>
  <circle cx="{cx + 26}" cy="404" r="3" fill="#84CC16" class="led-pulse"/>""")

    body = f"""
  <!-- Header -->
  <text x="36" y="42" class="kicker">02 · FIVE-NODE BLACKWELL EDGE CLUSTER OVER 100 GBE SWITCH FABRIC</text>
  <text x="36" y="70" class="h1">Five Jetson AGX Thors on One 15 A Circuit: 610 GiB Usable Unified Memory</text>
  <text x="36" y="92" class="sub">Each Thor bonds 4 × 25 GbE QSFP28 lanes (100 GbE DAC) for fast cluster fabric while keeping every model whole in 273 GB/s local RAM.</text>

  <!-- Rack Shelf Background Surface -->
  <rect x="28" y="116" width="1064" height="214" rx="24" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.4" filter="url(#m3-elev-1)"/>
  <rect x="44" y="128" width="246" height="22" rx="11" fill="#F0FDF4" stroke="#BBF7D0"/>
  <text x="167" y="143" text-anchor="middle" font-size="10.5" font-weight="800" fill="#15803D">5 × BLACKWELL sm_110 · ≤ 650 W TOTAL</text>
  <rect x="850" y="128" width="224" height="22" rx="11" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="962" y="143" text-anchor="middle" font-size="10.5" font-weight="800" fill="#1D4ED8">SEPARATE 5 GbE RJ45 CONTROL PLANE</text>

  {''.join(thor_units)}
  {''.join(cables)}

  <!-- Sculpted 1U 100 GbE Managed Switch Chassis -->
  <rect x="36" y="384" width="1048" height="74" rx="16" fill="url(#m3-switch-chassis)" stroke="#334155" stroke-width="1.8" filter="url(#m3-elev-2)"/>
  {''.join(ports)}
  <text x="58" y="442" font-size="13" font-weight="800" fill="#F8FAFC">100 GbE QSFP28 Managed Cluster Switch</text>
  <text x="1062" y="442" text-anchor="end" font-size="11.5" font-weight="600" fill="#94A3B8" class="mono">5 × QSFP28 (4 × 25 GbE LACP Bonded DAC · 1–3 m Passive Copper)</text>

  <!-- Bottom Material 3 Bandwidth Arithmetic Comparison Card (Why Models Stay Whole Per Node) -->
  <rect x="36" y="476" width="1048" height="96" rx="20" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.4" filter="url(#m3-elev-1)"/>
  <text x="58" y="502" font-size="13.5" font-weight="800" fill="#0F172A">Why Every Model Stays Whole on One Thor (Bandwidth Reality Check)</text>

  <!-- Bar 1: Local LPDDR5X 273 GB/s -->
  <text x="58" y="528" font-size="12" font-weight="700" fill="#15803D">Local Unified LPDDR5X (1 Thor)</text>
  <rect x="296" y="514" width="626" height="18" rx="9" fill="url(#m3-nvidia-grad)"/>
  <text x="934" y="528" font-size="12" font-weight="800" fill="#15803D" class="mono">273 GB/s (22× faster)</text>

  <!-- Bar 2: 100 GbE Ethernet 12.5 GB/s -->
  <text x="58" y="555" font-size="12" font-weight="700" fill="#1D4ED8">100 GbE Switch Link (Inter-Node)</text>
  <rect x="296" y="542" width="34" height="16" rx="8" fill="#1A73E8"/>
  <text x="342" y="555" font-size="11.5" font-weight="700" fill="#1D4ED8" class="mono">12.5 GB/s → Ideal for concurrent engines, isolated QLoRA &amp; weight sync</text>
"""
    save_svg("sovereign-thor-cluster.svg", 1120, 594, "Isometric five-node NVIDIA Jetson AGX Thor cluster connected via 100 GbE QSFP28 bonded links to a managed 1U switch with a memory bandwidth comparison showing 273 GB/s local unified RAM vs 12.5 GB/s Ethernet.", body)


def build_fig3_multimodal_art():
    """Figure 34.3: Real Cub UI Mockup -> Gemma 4 NVFP4 + MTP 3-Token Speculative Conveyor ->
    Live SVG Closer + XSS Attack Deflection Cutaway."""
    body = f"""
  <!-- Header -->
  <text x="36" y="42" class="kicker">03 · MULTI-MODAL VISION, PDF &amp; FLICKER-FREE LIVE STREAMING ART</text>
  <text x="36" y="70" class="h1">From Local PDF &amp; Vision Input to Live Animated SVG (Zero Cloud, Zero XSS)</text>
  <text x="36" y="92" class="sub">Client-side PDF.js parses documents in-browser; Gemma 4 + MTP streams tokens at ~55 tok/s; rich.js draws SVG live inside an isolated image sandbox.</text>

  <!-- STAGE 1: REAL MATERIAL 3 THOR TIGRESS CUB BROWSER UI MOCKUP -->
  <rect x="32" y="118" width="336" height="404" rx="24" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.6" filter="url(#m3-elev-2)"/>
  <!-- Browser Chrome -->
  <path d="M32,142 Q32,118 56,118 H344 Q368,118 368,142 V158 H32 Z" fill="#F1F5F9"/>
  <circle cx="54" cy="138" r="5" fill="#EF4444"/><circle cx="70" cy="138" r="5" fill="#F59E0B"/><circle cx="86" cy="138" r="5" fill="#22C55E"/>
  <rect x="108" y="128" width="240" height="20" rx="10" fill="#FFFFFF"/>
  <text x="228" y="142" text-anchor="middle" font-size="10.5" font-weight="600" fill="#475569" class="mono">https://voltforge.tech/thor-tigress-cub</text>

  <!-- Cub App Bar with original mini Thunder Tigress emblem -->
  {original_thunder_tigress(44, 165, 0.36)}
  <text x="88" y="185" font-size="13.5" font-weight="800" fill="#0F172A">Thor Tigress Cub</text>
  <text x="88" y="199" font-size="10" font-weight="600" fill="#16A34A">● Gemma 4 26B-A4B · Online</text>
  <rect x="270" y="173" width="40" height="20" rx="10" fill="#E8F0FE"/><text x="290" y="186" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1D4ED8">Think</text>
  <rect x="316" y="173" width="38" height="20" rx="10" fill="#FEF3C7"/><text x="335" y="186" text-anchor="middle" font-size="9.5" font-weight="700" fill="#B45309">Web</text>

  <!-- User Bubble with Multimodal PDF & Photo Chips -->
  <rect x="52" y="216" width="298" height="66" rx="16" fill="#EFF6FF" stroke="#BFDBFE"/>
  <rect x="64" y="226" width="108" height="20" rx="10" fill="#FFFFFF" stroke="#93C5FD"/>
  <text x="118" y="239.5" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1D4ED8">📄 spec.pdf (PDF.js)</text>
  <rect x="180" y="226" width="96" height="20" rx="10" fill="#FFFFFF" stroke="#C4B5FD"/>
  <text x="228" y="239.5" text-anchor="middle" font-size="9.5" font-weight="700" fill="#6D28D9">🖼️ sketch.png</text>
  <text x="66" y="268" font-size="11.5" font-weight="600" fill="#1E293B">"Draw animated Seattle &amp; Rainier SVG"</text>

  <!-- Assistant Streaming Bubble with Live Animated SVG Poster Preview -->
  <rect x="52" y="294" width="298" height="170" rx="16" fill="#F8FAFC" stroke="#E2E8F0"/>
  <text x="66" y="313" font-size="10.5" font-weight="700" fill="#64748B">▸ thought (1.4s · folded)</text>
  <rect x="66" y="322" width="270" height="106" rx="12" fill="#1E293B"/>
  <!-- Mini animated Seattle/Rainier sketch inside Cub bubble -->
  <path d="M66,396 H336 V428 H66 Z" fill="#312E81" opacity="0.6"/>
  <path class="sketch-1" d="M160,396 L218,342 L248,358 L272,334 L322,396 Z" fill="none" stroke="#F9A8D4" stroke-width="2.8" stroke-linejoin="round"/>
  <path class="sketch-2" d="M104,396 V354 M96,354 H112 M122,396 V344 H140 V396" fill="none" stroke="#38BDF8" stroke-width="2.4" stroke-linejoin="round"/>
  <rect x="256" y="330" width="70" height="18" rx="9" fill="#7C3AED"/>
  <text x="291" y="342" text-anchor="middle" font-size="9" font-weight="800" fill="#FFFFFF">STREAMING SVG</text>
  <text x="66" y="450" font-size="10.5" font-weight="700" fill="#15803D" class="mono">54.8 tok/s · first token 0.2s · KaTeX ready</text>

  <!-- Browser-only persistence footer -->
  <rect x="52" y="476" width="298" height="32" rx="16" fill="#E6F4EA"/>
  <text x="201" y="496" text-anchor="middle" font-size="10.4" font-weight="800" fill="#137333">🔒 History stays in localStorage · 0 Server DB</text>

  <!-- STAGE 2: GEMMA 4 + MTP 3-TOKEN SPECULATIVE ENGINE ON THOR-1 -->
  <rect x="424" y="118" width="302" height="404" rx="24" fill="#FFFFFF" stroke="#BBF7D0" stroke-width="1.8" filter="url(#m3-elev-2)"/>
  <rect x="424" y="118" width="302" height="8" rx="4" fill="url(#m3-gemma-grad)"/>
  <rect x="444" y="142" width="44" height="44" rx="13" fill="#EFF6FF"/>
  <use href="#s-gemma" x="450" y="148" width="32" height="32"/>
  <use href="#s-nvidia" x="684" y="148" width="28" height="28" color="#76B900"/>
  <text x="498" y="162" font-size="15.5" font-weight="800" fill="#0F172A">Gemma 4 on thor-1</text>
  <text x="498" y="180" class="card-s">NVFP4 · vLLM :8000 · 262K ctx</text>

  <!-- Visual MTP Speculative Conveyor -->
  <rect x="444" y="206" width="262" height="148" rx="18" fill="#F0FDF4" stroke="#86EFAC" stroke-width="1.4"/>
  <text x="460" y="230" font-size="12" font-weight="800" fill="#15803D">MTP Speculative Decoding</text>
  <text x="460" y="247" font-size="10.5" fill="#166534" class="mono">gemma-4-26B-A4B-it-assistant</text>

  <rect x="460" y="264" width="58" height="36" rx="10" fill="#16A34A" class="mtp-1"/>
  <text x="489" y="287" text-anchor="middle" font-size="12.5" font-weight="800" fill="#FFFFFF">tok+1</text>
  <rect x="526" y="264" width="58" height="36" rx="10" fill="#16A34A" class="mtp-2"/>
  <text x="555" y="287" text-anchor="middle" font-size="12.5" font-weight="800" fill="#FFFFFF">tok+2</text>
  <rect x="592" y="264" width="58" height="36" rx="10" fill="#16A34A" class="mtp-3"/>
  <text x="621" y="287" text-anchor="middle" font-size="12.5" font-weight="800" fill="#FFFFFF">tok+3</text>
  <text x="676" y="286" text-anchor="middle" font-size="14" font-weight="800" fill="#15803D">→</text>

  <rect x="460" y="312" width="230" height="28" rx="10" fill="#FFFFFF" stroke="#4ADE80"/>
  <text x="575" y="330" text-anchor="middle" font-size="10.6" font-weight="800" fill="#15803D">1 Parallel Target Verify → ~55 tok/s</text>

  <!-- Prefix Cache & Vision Feature Pills -->
  <rect x="444" y="372" width="262" height="58" rx="14" fill="#F8FAFC" stroke="#E2E8F0"/>
  <text x="460" y="394" font-size="12" font-weight="800" fill="#0F172A">Multimodal Vision + 262K KV</text>
  <text x="460" y="414" font-size="11" fill="#475569">Same weights for code, vision &amp; SVG art</text>

  <rect x="444" y="444" width="262" height="58" rx="14" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="460" y="466" font-size="12" font-weight="800" fill="#1D4ED8">Zero Diffusion Model Swaps</text>
  <text x="460" y="486" font-size="11" fill="#1E40AF">No VRAM eviction · Instant SSE stream</text>

  <!-- STAGE 3: BROWSER SANDBOX & FLICKER-FREE LIVE SVG CLOSER -->
  <rect x="782" y="118" width="306" height="404" rx="24" fill="#FFFFFF" stroke="#DDD6FE" stroke-width="1.8" filter="url(#m3-elev-2)"/>
  <rect x="782" y="118" width="306" height="8" rx="4" fill="url(#m3-purple-pill)"/>
  <text x="802" y="156" class="card-t">rich.js Live Renderer</text>
  <text x="802" y="174" class="card-s">Incremental XML closure &amp; XSS isolation</text>

  <!-- Step 1: closeSvg -->
  <rect x="802" y="196" width="266" height="92" rx="16" fill="#F5F3FF" stroke="#DDD6FE"/>
  <text x="816" y="218" font-size="12" font-weight="800" fill="#6D28D9">1. Incremental Tag Closure</text>
  <text x="816" y="238" font-size="10.8" fill="#4C1D95" class="mono">&lt;svg&gt;&lt;g&gt;&lt;path ... /&gt;</text>
  <text x="816" y="256" font-size="10.8" font-weight="700" fill="#7C3AED" class="mono">  + auto-close &lt;/g&gt;&lt;/svg&gt;</text>
  <text x="816" y="276" font-size="10.5" fill="#5B21B6">Preloads off-screen → zero flicker swap</text>

  <!-- Step 2: XSS Shield Deflecting Script Payload -->
  <rect x="802" y="304" width="266" height="114" rx="16" fill="#F0FDF4" stroke="#86EFAC"/>
  <text x="816" y="326" font-size="12" font-weight="800" fill="#15803D">2. Browser &lt;img&gt; XSS Sandbox</text>
  <text x="816" y="346" font-size="11" fill="#166534">Drawn as &lt;img src="blob:..."&gt; only.</text>
  <!-- Visual Deflection -->
  <g class="xss-deflect">
    <rect x="816" y="362" width="114" height="24" rx="8" fill="#FEE2E2" stroke="#EF4444"/>
    <text x="873" y="378" text-anchor="middle" font-size="9.5" font-weight="800" fill="#B91C1C" class="mono">&lt;script&gt; ✗</text>
  </g>
  <rect x="944" y="358" width="110" height="32" rx="10" fill="#16A34A"/>
  <text x="999" y="378" text-anchor="middle" font-size="10.5" font-weight="800" fill="#FFFFFF">🛡 Blocked by DOM</text>
  <text x="816" y="408" font-size="10" fill="#15803D">Verified in CI (attachments.mjs)</text>

  <!-- Step 3: KaTeX & Mermaid -->
  <rect x="802" y="434" width="266" height="68" rx="16" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="816" y="458" font-size="12" font-weight="800" fill="#1D4ED8">3. KaTeX Math &amp; Mermaid</text>
  <text x="816" y="479" font-size="11" fill="#1E40AF">Safe DOM construction · zero innerHTML</text>

  <!-- Sleek Fiber-Optic Horizontal Conduits -->
  <path class="pipe-glow" stroke="#1A73E8" d="M368,262 H422"/>
  <path id="f3-p1" class="pipe" stroke="#1A73E8" marker-end="url(#ma-blue)" d="M368,262 H420"/>
  <circle r="4" fill="#1A73E8" stroke="#FFFFFF" stroke-width="1.3"><animateMotion dur="1.6s" repeatCount="indefinite"><mpath href="#f3-p1"/></animateMotion></circle>

  <path class="pipe-glow" stroke="#7C3AED" d="M726,262 H780"/>
  <path id="f3-p2" class="pipe" stroke="#7C3AED" marker-end="url(#ma-purple)" d="M726,262 H778"/>
  <circle r="4" fill="#7C3AED" stroke="#FFFFFF" stroke-width="1.3"><animateMotion dur="1.5s" repeatCount="indefinite"><mpath href="#f3-p2"/></animateMotion></circle>
"""
    save_svg("sovereign-multimodal-art.svg", 1120, 552, "Material Design 3 multi-modal and live SVG art generation pipeline featuring a real Thor Tigress Cub chat UI mockup, Gemma 4 MTP 3-token speculative decoding, and rich.js flicker-free XSS-isolated SVG rendering.", body)


def build_fig4_agentic_colab():
    """Figure 34.4: Dual Real-UI Architecture — openBatarangs with Translucent Bubblewrap OS Dome
    + Private SearXNG (Top) AND Authentic Google Colab A100/G4 Gemma 4 31B Dense Burst (Bottom)."""
    body = f"""
  <!-- Header -->
  <text x="36" y="42" class="kicker">04 · SANDBOXED AGENTIC CODING &amp; ZERO-HARDWARE COLAB 31B BURST</text>
  <text x="36" y="70" class="h1">One Rust Agent Harness: OS-Sandboxed on Thor or 1-Command on Google Colab</text>
  <text x="36" y="92" class="sub">Identical OpenAI /v1 protocol across your private 100 GbE Thor cluster (with local SearXNG) and an ephemeral Colab A100/G4 GPU.</text>

  <!-- LANE A: SOVEREIGN DESK PATH (openBatarangs + Bubblewrap Dome + Private SearXNG) -->
  <rect x="28" y="114" width="1064" height="226" rx="24" fill="#FFFFFF" stroke="#BFDBFE" stroke-width="1.6" filter="url(#m3-elev-1)"/>
  <rect x="46" y="126" width="430" height="24" rx="12" fill="#EFF6FF" stroke="#93C5FD"/>
  <text x="261" y="142" text-anchor="middle" font-size="10.5" font-weight="800" fill="#1D4ED8">PATH A · SOVEREIGN DESK (WIREGUARD + BWRAP + SEARXNG)</text>

  <!-- Real openBatarangs Terminal Mockup -->
  <rect x="46" y="162" width="286" height="160" rx="16" fill="#0B1120" stroke="#334155" stroke-width="1.4"/>
  <circle cx="62" cy="176" r="4" fill="#EF4444"/><circle cx="76" cy="176" r="4" fill="#F59E0B"/><circle cx="90" cy="176" r="4" fill="#22C55E"/>
  <use href="#s-obr" x="302" y="167" width="20" height="20"/>
  <text x="60" y="200" font-size="10.8" fill="#38BDF8" class="mono">$ openbatrangs --thor</text>
  <text x="60" y="220" font-size="10" fill="#C084FC" class="mono">/mode agent  ·  40-step loop</text>
  <text x="60" y="240" font-size="10" fill="#86EFAC" class="mono">▸ read src/agent.rs → edit → test</text>
  <text x="60" y="260" font-size="10" fill="#FDE047" class="mono">▸ web_search("sm_110 vllm")</text>
  <rect x="60" y="274" width="256" height="34" rx="8" fill="#111827" stroke="#22C55E" stroke-opacity="0.5"/>
  <text x="72" y="295" font-size="10.5" font-weight="700" fill="#4ADE80" class="mono">Thor /v1/system · 55 t/s · 68W · 54°C</text>

  <!-- Visual Linux Bubblewrap OS Sandbox Protective Dome -->
  <g transform="translate(366, 158)">
    <!-- Host files visibly OUTSIDE the dome -->
    <rect x="0" y="128" width="84" height="28" rx="8" fill="#FEE2E2" stroke="#FCA5A5"/>
    <text x="42" y="146" text-anchor="middle" font-size="10" font-weight="800" fill="#B91C1C" class="mono">~/.ssh (RO)</text>
    <rect x="196" y="128" width="82" height="28" rx="8" fill="#FEE2E2" stroke="#FCA5A5"/>
    <text x="237" y="146" text-anchor="middle" font-size="10" font-weight="800" fill="#B91C1C" class="mono">/etc (RO)</text>
    <!-- Translucent Glass Dome enclosing /project ONLY -->
    <path d="M50,122 A92,98 0 0,1 230,122 Z" fill="url(#m3-dome)" stroke="#2563EB" stroke-width="2" stroke-dasharray="6 4"/>
    <rect x="82" y="64" width="116" height="54" rx="12" fill="#FFFFFF" stroke="#93C5FD" stroke-width="1.4"/>
    <text x="140" y="85" text-anchor="middle" font-size="11.5" font-weight="800" fill="#1D4ED8">bubblewrap</text>
    <text x="140" y="102" text-anchor="middle" font-size="10" fill="#3B82F6" class="mono">/project (RW only)</text>
    <rect x="88" y="8" width="104" height="22" rx="11" fill="#1D4ED8"/>
    <text x="140" y="23" text-anchor="middle" font-size="10" font-weight="800" fill="#FFFFFF">OS SANDBOX</text>
  </g>

  <!-- Private SearXNG & Thor Gateway Card -->
  <rect x="688" y="160" width="384" height="162" rx="18" fill="#FFFBEB" stroke="#FDE68A" stroke-width="1.6"/>
  <rect x="706" y="176" width="44" height="44" rx="14" fill="#FEF3C7"/>
  <use href="#s-searxng" x="714" y="184" width="28" height="28" color="#D97706"/>
  <text x="762" y="196" font-size="15.2" font-weight="800" fill="#0F172A">Private SearXNG + Gateway</text>
  <text x="762" y="214" class="card-s">127.0.0.1:8888 · Zero Search Profiling</text>
  <rect x="706" y="234" width="166" height="72" rx="12" fill="#FFFFFF" stroke="#FCD34D"/>
  <text x="720" y="256" font-size="11.5" font-weight="800" fill="#B45309">8-Round Tool Loop</text>
  <text x="720" y="274" font-size="10.5" fill="#78350F">Recency filters &amp;</text>
  <text x="720" y="290" font-size="10.5" fill="#78350F">recursive page fetch</text>
  <rect x="884" y="234" width="170" height="72" rx="12" fill="#F0FDF4" stroke="#86EFAC"/>
  <text x="898" y="256" font-size="11.5" font-weight="800" fill="#15803D">100 GbE Cluster</text>
  <text x="898" y="274" font-size="10.5" fill="#166534">Gemma 4 · Qwen3.6</text>
  <text x="898" y="290" font-size="10.5" fill="#166534">Nemotron · /v1/system</text>

  <!-- Sleek Fiber-Optic Data Conduits (Lane A) -->
  <path class="pipe-glow" stroke="#1A73E8" d="M332,242 H366"/>
  <path id="f4-a1" class="pipe" stroke="#1A73E8" marker-end="url(#ma-blue)" d="M332,242 H364"/>
  <circle r="3.8" fill="#1A73E8" stroke="#FFFFFF" stroke-width="1.2"><animateMotion dur="1.4s" repeatCount="indefinite"><mpath href="#f4-a1"/></animateMotion></circle>
  <path class="pipe-glow" stroke="#E37400" d="M648,242 H686"/>
  <path id="f4-a2" class="pipe" stroke="#E37400" marker-end="url(#ma-amber)" d="M648,242 H684"/>
  <circle r="3.8" fill="#E37400" stroke="#FFFFFF" stroke-width="1.2"><animateMotion dur="1.5s" repeatCount="indefinite"><mpath href="#f4-a2"/></animateMotion></circle>

  <!-- LANE B: GOOGLE COLAB 1-COMMAND BURST (GEMMA 4 31B DENSE) -->
  <rect x="28" y="362" width="1064" height="220" rx="24" fill="#FFFFFF" stroke="#FDE68A" stroke-width="1.8" filter="url(#m3-elev-1)"/>
  <rect x="46" y="374" width="448" height="24" rx="12" fill="#FEF7E0" stroke="#FCD34D"/>
  <text x="270" y="390" text-anchor="middle" font-size="10.5" font-weight="800" fill="#B45309">PATH B · ZERO-HARDWARE CLOUD BURST (GOOGLE COLAB A100 / G4)</text>

  <!-- Authentic Google Colab UI Window -->
  <rect x="46" y="410" width="444" height="154" rx="16" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.4"/>
  <path d="M46,426 Q46,410 62,410 H474 Q490,410 490,426 V444 H46 Z" fill="#F8FAFC"/>
  <use href="#s-colab" x="56" y="414" width="26" height="26"/>
  <text x="88" y="432" font-size="12" font-weight="800" fill="#1E293B">Google Colab Terminal</text>
  <rect x="348" y="418" width="130" height="18" rx="9" fill="#E6F4EA"/>
  <text x="413" y="430.5" text-anchor="middle" font-size="9.5" font-weight="800" fill="#137333">✓ A100 80 GB · G4 96 GB</text>

  <!-- 1-Command Terminal Block Inside Colab -->
  <rect x="60" y="454" width="416" height="58" rx="10" fill="#0F172A"/>
  <text x="72" y="476" font-size="10.2" font-weight="700" fill="#FCD34D" class="mono">$ curl -fsSL .../colab/gemma31b.sh | bash</text>
  <text x="72" y="497" font-size="9.8" fill="#86EFAC" class="mono">→ auto-detect GPU → vLLM setsid → openbatrangs TUI</text>

  <!-- FP8 VRAM Budget Visual Bar -->
  <text x="62" y="532" font-size="10.5" font-weight="700" fill="#475569">A100 80 GB VRAM:</text>
  <rect x="176" y="520" width="300" height="16" rx="8" fill="#E2E8F0"/>
  <rect x="176" y="520" width="118" height="16" rx="8" fill="url(#m3-gemma-grad)"/>
  <text x="235" y="531.5" text-anchor="middle" font-size="8.6" font-weight="800" fill="#FFFFFF">31 GB FP8 Weights</text>
  <rect x="298" y="520" width="148" height="16" rx="8" fill="#38BDF8"/>
  <text x="372" y="531.5" text-anchor="middle" font-size="8.6" font-weight="800" fill="#0F172A">45+ GB 262K KV Cache</text>
  <text x="62" y="553" font-size="10.5" fill="#64748B">G4 (RTX PRO 6000 96 GB) automatically loads native NVFP4 weights.</text>

  <!-- Gemma 4 31B Dense Engine Card -->
  <rect x="546" y="410" width="526" height="154" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <rect x="564" y="426" width="46" height="46" rx="14" fill="#EFF6FF"/>
  <use href="#s-gemma" x="570" y="432" width="34" height="34"/>
  <text x="622" y="446" class="card-t">Gemma 4 31B Dense + MTP Draft</text>
  <text x="622" y="464" class="card-s">All 31B parameters active per token · 262,144-token context</text>

  <rect x="564" y="484" width="238" height="64" rx="12" fill="#FFFFFF" stroke="#E2E8F0"/>
  <text x="578" y="505" font-size="11.5" font-weight="800" fill="#1D4ED8">MTP 3-Token Assistant</text>
  <text x="578" y="522" font-size="10" fill="#475569" class="mono">gemma-4-31B-it-assistant</text>
  <text x="578" y="538" font-size="10" fill="#16A34A" font-weight="700">Prefix Caching + Chunked Prefill</text>

  <rect x="816" y="484" width="238" height="64" rx="12" fill="#FFFFFF" stroke="#E2E8F0"/>
  <text x="830" y="505" font-size="11.5" font-weight="800" fill="#6D28D9">Native Agent Parsers</text>
  <text x="830" y="522" font-size="10" fill="#475569" class="mono">--reasoning-parser gemma4</text>
  <text x="830" y="538" font-size="10" fill="#475569" class="mono">--tool-call-parser gemma4</text>

  <!-- Sleek Fiber-Optic Data Conduit (Lane B) -->
  <path class="pipe-glow" stroke="#E37400" d="M492,487 H544"/>
  <path id="f4-b1" class="pipe" stroke="#E37400" marker-end="url(#ma-amber)" d="M492,487 H542"/>
  <circle r="4" fill="#E37400" stroke="#FFFFFF" stroke-width="1.3"><animateMotion dur="1.5s" repeatCount="indefinite"><mpath href="#f4-b1"/></animateMotion></circle>
"""
    save_svg("sovereign-agentic-colab.svg", 1120, 606, "Material Design 3 dual execution path architecture showing openBatarangs TUI with a Linux bubblewrap OS sandbox dome and private SearXNG on top, and an authentic Google Colab A100/G4 terminal running Gemma 4 31B Dense on bottom.", body)


def build_fig5_multi_engine():
    """Figure 34.3 (Multi-Engine Plane): Unified Client Surface -> Rust Multi-Engine Router ->
    6 Co-Resident / Pluggable Serving Engines (vLLM, TensorRT Edge-LLM, TensorRT-LLM, SGLang, llama.cpp, Ollama)."""
    engines = [
        ("vLLM", ":8000 · NVFP4/FP8 + MTP", "Gemma 4 26B (~55 t/s) · 31B", "#1A73E8", "#EFF6FF", "#BFDBFE"),
        ("TensorRT Edge-LLM", ":8082 · Blackwell sm_110", "Qwen3.6 35B NVFP4 (~79 t/s)", "#5E9400", "#F0FDF4", "#BBF7D0"),
        ("TensorRT-LLM", ":8000 · trtllm-serve", "FP4/FP8 &amp; Distillation Teacher", "#15803D", "#ECFDF5", "#A7F3D0"),
        ("SGLang", ":8000 · RadixAttention", "Prefix-Cached Serving", "#7C3AED", "#F5F3FF", "#DDD6FE"),
        ("llama.cpp Router", ":8080 · GGUF Hot-Swap", "Nemotron 3 Nano (~53 t/s)", "#0891B2", "#ECFEFF", "#A5F3FC"),
        ("Ollama", ":11434 · Local Fallback", "Laptop / Apple Silicon", "#D97706", "#FFFBEB", "#FDE68A"),
    ]
    eng_cards = []
    eng_wires = []
    # 2x3 clean grid of 6 engines on the right (x=634..1088)
    for i, (name, port, detail, col, bg, border) in enumerate(engines):
        row = i // 2
        col_i = i % 2
        ex = 640 + col_i * 228
        ey = 122 + row * 140
        eng_cards.append(f"""  <rect x="{ex}" y="{ey}" width="214" height="122" rx="18" fill="#FFFFFF" stroke="{border}" stroke-width="1.6" filter="url(#m3-elev-1)"/>
  <rect x="{ex}" y="{ey}" width="214" height="6" rx="3" fill="{col}"/>
  <rect x="{ex + 14}" y="{ey + 18}" width="186" height="24" rx="12" fill="{bg}"/>
  <text x="{ex + 107}" y="{ey + 34}" text-anchor="middle" font-size="12.5" font-weight="800" fill="{col}">{name}</text>
  <text x="{ex + 14}" y="{ey + 64}" font-size="10.8" font-weight="700" fill="#334155" class="mono">{port}</text>
  <text x="{ex + 14}" y="{ey + 86}" font-size="10.4" font-weight="600" fill="#475569">{detail}</text>
  <circle cx="{ex + 194}" cy="{ey + 104}" r="4" fill="{col}" class="led-pulse"/>
  <text x="{ex + 14}" y="{ey + 108}" font-size="9.8" font-weight="700" fill="#64748B">OpenAI /v1 Compatible</text>""")

    # Three clean animated horizontal trunk pipes feeding the 3 engine rows
    for r_idx, ry in enumerate([183, 323, 463]):
        col = ["#1A73E8", "#5E9400", "#0891B2"][r_idx]
        mk = ["ma-blue", "ma-green", "ma-blue"][r_idx]
        eng_wires.append(f"""  <path class="pipe-glow" stroke="{col}" d="M582,{ry} H638"/>
  <path id="me-r{r_idx}" class="pipe" stroke="{col}" marker-end="url(#{mk})" d="M582,{ry} H636"/>
  <circle r="4" fill="{col}" stroke="#FFFFFF" stroke-width="1.3"><animateMotion dur="{1.4 + r_idx*0.25:.2f}s" repeatCount="indefinite"><mpath href="#me-r{r_idx}"/></animateMotion></circle>""")

    body = f"""
  <!-- Header -->
  <text x="36" y="42" class="kicker">03 · MULTI-ENGINE INFERENCE PLANE &amp; UNIFIED PROTOCOL ROUTER</text>
  <text x="36" y="70" class="h1">One Protocol Surface, Six Pluggable Engines, Zero Lock-In</text>
  <text x="36" y="92" class="sub">Clients never hardcode an inference backend; thor-tigress-agent and openBatarangs speak OpenAI /v1 &amp; Anthropic /v1/messages to any engine.</text>

  <!-- LEFT: UNIFIED CLIENTS -->
  <rect x="32" y="122" width="234" height="120" rx="20" fill="#FFFFFF" stroke="#DDD6FE" stroke-width="1.6" filter="url(#m3-elev-1)"/>
  {original_thunder_tigress(44, 140, 0.56)}
  <text x="110" y="162" font-size="14.5" font-weight="800" fill="#0F172A">Thor Tigress Cub</text>
  <text x="110" y="180" font-size="11.5" fill="#475569">Model dropdown picker</text>
  <rect x="48" y="206" width="202" height="22" rx="11" fill="#F5F3FF"/>
  <text x="149" y="220.5" text-anchor="middle" font-size="10" font-weight="700" fill="#6D28D9">Auto-lists GET /v1/models</text>

  <rect x="32" y="262" width="234" height="120" rx="20" fill="#FFFFFF" stroke="#BFDBFE" stroke-width="1.6" filter="url(#m3-elev-1)"/>
  <use href="#s-obr" x="48" y="280" width="48" height="48"/>
  <text x="110" y="300" font-size="14.5" font-weight="800" fill="#0F172A">openBatarangs</text>
  <text x="110" y="318" font-size="11.5" fill="#475569">/models TUI switcher</text>
  <rect x="48" y="346" width="202" height="22" rx="11" fill="#EFF6FF"/>
  <text x="149" y="360.5" text-anchor="middle" font-size="10" font-weight="700" fill="#1D4ED8">--openai-url · --ollama-url</text>

  <rect x="32" y="402" width="234" height="122" rx="20" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.6" filter="url(#m3-elev-1)"/>
  <rect x="48" y="420" width="46" height="46" rx="14" fill="#F1F5F9"/>
  <text x="71" y="449" text-anchor="middle" font-size="18" font-weight="800" fill="#334155">&lt;/&gt;</text>
  <text x="108" y="440" font-size="14" font-weight="800" fill="#0F172A">BYO Coding Agents</text>
  <text x="108" y="458" font-size="11.5" fill="#475569">Claude Code · OpenCode</text>
  <rect x="48" y="486" width="202" height="22" rx="11" fill="#F1F5F9"/>
  <text x="149" y="500.5" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">POST /v1/messages compatible</text>

  <!-- CENTER: RUST MULTI-ENGINE ROUTER & MEMORY MANAGER -->
  <rect x="318" y="122" width="264" height="402" rx="24" fill="#FFFFFF" stroke="#93C5FD" stroke-width="2" filter="url(#m3-elev-2)"/>
  <rect x="318" y="122" width="264" height="8" rx="4" fill="url(#m3-blue-pill)"/>
  <rect x="336" y="146" width="44" height="44" rx="13" fill="#FFF7ED"/>
  <use href="#s-rust" x="344" y="154" width="28" height="28" color="#C2410C"/>
  <text x="390" y="166" font-size="15.5" font-weight="800" fill="#0F172A">Multi-Engine Router</text>
  <text x="390" y="184" font-size="11.5" fill="#475569">thor-tigress-agent + serve</text>

  <rect x="336" y="208" width="228" height="68" rx="14" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="350" y="230" font-size="12" font-weight="800" fill="#1D4ED8">1. Model-Name Dispatch</text>
  <text x="350" y="248" font-size="10.8" fill="#1E40AF">Inspects JSON model field and</text>
  <text x="350" y="264" font-size="10.8" fill="#1E40AF">proxies to matching engine port</text>

  <rect x="336" y="290" width="228" height="68" rx="14" fill="#F0FDF4" stroke="#BBF7D0"/>
  <text x="350" y="312" font-size="12" font-weight="800" fill="#15803D">2. Upfront Memory Guard</text>
  <text x="350" y="330" font-size="10.8" fill="#166534">Checks weights + KV budget</text>
  <text x="350" y="346" font-size="10.8" fill="#166534">before loading on 122 GiB RAM</text>

  <rect x="336" y="372" width="228" height="68" rx="14" fill="#F5F3FF" stroke="#DDD6FE"/>
  <text x="350" y="394" font-size="12" font-weight="800" fill="#6D28D9">3. Unified Telemetry</text>
  <text x="350" y="412" font-size="10.8" fill="#5B21B6">Merges /v1/system + vLLM,</text>
  <text x="350" y="428" font-size="10.8" fill="#5B21B6">SGLang &amp; llama.cpp /metrics</text>

  <rect x="336" y="454" width="228" height="52" rx="14" fill="#FFFBEB" stroke="#FDE68A"/>
  <text x="450" y="476" text-anchor="middle" font-size="11.5" font-weight="800" fill="#B45309">Swap Engines Without Code Changes</text>
  <text x="450" y="494" text-anchor="middle" font-size="10.5" fill="#78350F">thor-tigress-serve load / unload</text>

  <!-- Client -> Router Animated Pipes -->
  <path id="me-c1" class="pipe" stroke="#7C3AED" marker-end="url(#ma-purple)" d="M266,182 H314"/>
  <circle r="4.5" fill="#7C3AED" stroke="#FFFFFF" stroke-width="1.3"><animateMotion dur="1.5s" repeatCount="indefinite"><mpath href="#me-c1"/></animateMotion></circle>
  <path id="me-c2" class="pipe" stroke="#1A73E8" marker-end="url(#ma-blue)" d="M266,322 H314"/>
  <circle r="4.5" fill="#1A73E8" stroke="#FFFFFF" stroke-width="1.3"><animateMotion dur="1.7s" repeatCount="indefinite"><mpath href="#me-c2"/></animateMotion></circle>
  <path id="me-c3" class="pipe" stroke="#475569" marker-end="url(#ma-blue)" d="M266,463 H314"/>
  <circle r="4.5" fill="#475569" stroke="#FFFFFF" stroke-width="1.3"><animateMotion dur="1.9s" repeatCount="indefinite"><mpath href="#me-c3"/></animateMotion></circle>

  <!-- Router -> 6 Engines Grid -->
  {''.join(eng_wires)}
  {''.join(eng_cards)}
"""
    save_svg("sovereign-multi-engine.svg", 1120, 556, "Material Design 3 multi-engine serving architecture showing Thor Tigress Cub, openBatarangs, and external coding agents routing through thor-tigress-agent and thor-tigress-serve to six pluggable local engines: vLLM, TensorRT Edge-LLM, TensorRT-LLM, SGLang, llama.cpp, and Ollama.", body)


def build_fig6_state_machine():
    """Figure 34.6: openBatarangs Deterministic Rust Enum State Machine + Why Gemma 4 Fits."""
    body = """
  <!-- Header -->
  <text x="36" y="42" class="kicker">06 · DETERMINISTIC AGENT HARNESS &amp; GEMMA 4 ARCHITECTURAL FIT</text>
  <text x="36" y="70" class="h1">openBatarangs State Machine Enum: Turning Gemma 4 into a Reliable Agent</text>
  <text x="36" y="92" class="sub">Every failure mode is an explicit Rust enum variant; Gemma 4's native channels, 262K window, and MTP draft minimize error transitions.</text>

  <!-- LEFT PANEL: ANIMATED MATERIAL 3 STATE MACHINE DIAGRAM -->
  <rect x="28" y="114" width="664" height="348" rx="24" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.6" filter="url(#m3-elev-1)"/>
  <rect x="46" y="126" width="246" height="22" rx="11" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="169" y="141" text-anchor="middle" font-size="10" font-weight="800" fill="#1D4ED8">DETERMINISTIC TRANSITION GRAPH</text>

  <!-- TOP HAPPY PATH: Ask -> Stream -> Reply(Turn) -> RunTools(Turn) -->
  <rect x="48" y="168" width="102" height="54" rx="14" fill="#EFF6FF" stroke="#1A73E8" stroke-width="1.8"/>
  <text x="99" y="193" text-anchor="middle" font-size="14" font-weight="800" fill="#1D4ED8">Ask</text>
  <text x="99" y="210" text-anchor="middle" font-size="9.5" fill="#3B82F6">Send history</text>

  <rect x="190" y="168" width="126" height="54" rx="14" fill="#EFF6FF" stroke="#1A73E8" stroke-width="1.8"/>
  <text x="253" y="193" text-anchor="middle" font-size="14" font-weight="800" fill="#1D4ED8">Stream</text>
  <text x="253" y="210" text-anchor="middle" font-size="9.2" fill="#3B82F6">400B/32B watchdog</text>

  <rect x="356" y="168" width="132" height="54" rx="14" fill="#F5F3FF" stroke="#7C3AED" stroke-width="1.8"/>
  <text x="422" y="193" text-anchor="middle" font-size="13.5" font-weight="800" fill="#6D28D9">Reply(Turn)</text>
  <text x="422" y="210" text-anchor="middle" font-size="9.2" fill="#7C3AED">Classify outcome</text>

  <rect x="528" y="168" width="144" height="54" rx="14" fill="#F0FDF4" stroke="#16A34A" stroke-width="1.8"/>
  <text x="600" y="193" text-anchor="middle" font-size="13.5" font-weight="800" fill="#15803D">RunTools</text>
  <text x="600" y="210" text-anchor="middle" font-size="9.2" fill="#16A34A">bwrap · repeat 3×/5×</text>

  <!-- Happy-path conduits + return loop from RunTools -> Ask -->
  <path class="pipe-glow" stroke="#1A73E8" d="M150,195 H188"/>
  <path id="sm-1" class="pipe" stroke="#1A73E8" marker-end="url(#ma-blue)" d="M150,195 H186"/>
  <circle r="3.6" fill="#1A73E8" stroke="#FFFFFF" stroke-width="1.1"><animateMotion dur="1.2s" repeatCount="indefinite"><mpath href="#sm-1"/></animateMotion></circle>

  <path class="pipe-glow" stroke="#7C3AED" d="M316,195 H354"/>
  <path id="sm-2" class="pipe" stroke="#7C3AED" marker-end="url(#ma-purple)" d="M316,195 H352"/>
  <circle r="3.6" fill="#7C3AED" stroke="#FFFFFF" stroke-width="1.1"><animateMotion dur="1.2s" repeatCount="indefinite"><mpath href="#sm-2"/></animateMotion></circle>

  <path class="pipe-glow" stroke="#16A34A" d="M488,195 H526"/>
  <path id="sm-3" class="pipe" stroke="#16A34A" marker-end="url(#ma-green)" d="M488,195 H524"/>
  <circle r="3.6" fill="#16A34A" stroke="#FFFFFF" stroke-width="1.1"><animateMotion dur="1.2s" repeatCount="indefinite"><mpath href="#sm-3"/></animateMotion></circle>

  <!-- Return arc: RunTools top -> back to Ask top -->
  <path id="sm-loop" class="pipe" stroke="#16A34A" marker-end="url(#ma-green)" d="M600,168 V146 Q600,138 592,138 H326 Q318,138 318,146 V154 Q318,160 310,160 H107 Q99,160 99,165"/>
  <circle r="3.8" fill="#16A34A" stroke="#FFFFFF" stroke-width="1.2"><animateMotion dur="2.8s" repeatCount="indefinite"><mpath href="#sm-loop"/></animateMotion></circle>
  <rect x="406" y="128" width="136" height="18" rx="9" fill="#E6F4EA"/>
  <text x="474" y="140.5" text-anchor="middle" font-size="9.2" font-weight="800" fill="#137333">Append tool result</text>

  <!-- MIDDLE ROW: 4 SELF-HEALING GUARD STATES -->
  <rect x="48" y="256" width="624" height="80" rx="16" fill="#FFFBEB" stroke="#FCD34D" stroke-width="1.4"/>
  <text x="64" y="276" font-size="10.5" font-weight="800" fill="#B45309">SELF-HEALING FAILURE GUARDS (NUDGE → ASK · 3 IN A ROW → GIVEUP)</text>

  <rect x="64" y="288" width="136" height="36" rx="10" fill="#FFFFFF" stroke="#F59E0B"/>
  <text x="132" y="306" text-anchor="middle" font-size="11.5" font-weight="800" fill="#B45309">EmptyTurn</text>
  <text x="132" y="319" text-anchor="middle" font-size="8.8" fill="#78350F">No text / no call</text>

  <rect x="212" y="288" width="136" height="36" rx="10" fill="#FFFFFF" stroke="#F59E0B"/>
  <text x="280" y="306" text-anchor="middle" font-size="11.5" font-weight="800" fill="#B45309">Cut</text>
  <text x="280" y="319" text-anchor="middle" font-size="8.8" fill="#78350F">Dropped, never run</text>

  <rect x="360" y="288" width="142" height="36" rx="10" fill="#FFFFFF" stroke="#EF4444"/>
  <text x="431" y="306" text-anchor="middle" font-size="11.5" font-weight="800" fill="#B91C1C">Runaway</text>
  <text x="431" y="319" text-anchor="middle" font-size="8.8" fill="#991B1B">Loop aborted live</text>

  <rect x="514" y="288" width="142" height="36" rx="10" fill="#FFFFFF" stroke="#EF4444"/>
  <text x="585" y="306" text-anchor="middle" font-size="11.5" font-weight="800" fill="#B91C1C">BrokenCall</text>
  <text x="585" y="319" text-anchor="middle" font-size="8.8" fill="#991B1B">Malformed syntax</text>

  <!-- Vertical feeds from Stream/Reply into Guard Box + Recovery arrow back to Ask -->
  <path class="pipe" stroke="#E37400" marker-end="url(#ma-amber)" d="M253,222 V253"/>
  <path class="pipe" stroke="#E37400" marker-end="url(#ma-amber)" d="M422,222 V253"/>
  <path id="sm-rec" class="pipe" stroke="#E37400" marker-end="url(#ma-amber)" d="M99,256 V225"/>
  <circle r="3.4" fill="#E37400" stroke="#FFFFFF" stroke-width="1"><animateMotion dur="1.7s" repeatCount="indefinite"><mpath href="#sm-rec"/></animateMotion></circle>

  <!-- BOTTOM ROW: FINISH GATE & TERMINAL STATES -->
  <rect x="48" y="366" width="166" height="74" rx="15" fill="#F5F3FF" stroke="#8B5CF6" stroke-width="1.6"/>
  <text x="131" y="390" text-anchor="middle" font-size="12.5" font-weight="800" fill="#6D28D9">Answer(String)</text>
  <rect x="64" y="400" width="134" height="28" rx="8" fill="#FFFFFF" stroke="#C4B5FD"/>
  <text x="131" y="418" text-anchor="middle" font-size="9.5" font-weight="800" fill="#5B21B6">Finish Gate: test = 0?</text>

  <rect x="256" y="374" width="130" height="58" rx="14" fill="#E6F4EA" stroke="#16A34A" stroke-width="1.8"/>
  <text x="321" y="401" text-anchor="middle" font-size="12.5" font-weight="800" fill="#15803D">Finish(String)</text>
  <text x="321" y="418" text-anchor="middle" font-size="9.2" fill="#166534">Verified done</text>

  <rect x="404" y="374" width="138" height="58" rx="14" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.6"/>
  <text x="473" y="401" text-anchor="middle" font-size="12" font-weight="800" fill="#1D4ED8">AskUser(Q)</text>
  <text x="473" y="418" text-anchor="middle" font-size="9.2" fill="#1E40AF">Human handoff</text>

  <rect x="560" y="374" width="112" height="58" rx="14" fill="#FEE2E2" stroke="#DC2626" stroke-width="1.6"/>
  <text x="616" y="401" text-anchor="middle" font-size="12.5" font-weight="800" fill="#B91C1C">GiveUp</text>
  <text x="616" y="418" text-anchor="middle" font-size="9.2" fill="#991B1B">Budget / 3× err</text>

  <!-- Conduits into Terminal States -->
  <path class="pipe-glow" stroke="#16A34A" d="M214,403 H254"/>
  <path id="sm-fin" class="pipe" stroke="#16A34A" marker-end="url(#ma-green)" d="M214,403 H252"/>
  <circle r="3.6" fill="#16A34A" stroke="#FFFFFF" stroke-width="1.1"><animateMotion dur="1.4s" repeatCount="indefinite"><mpath href="#sm-fin"/></animateMotion></circle>
  <path class="pipe" stroke="#DC2626" marker-end="url(#ma-amber)" d="M616,336 V371"/>

  <!-- RIGHT PANEL: CRISP RUST ENUM CODE CARD -->
  <rect x="712" y="114" width="380" height="348" rx="24" fill="#0F172A" stroke="#334155" stroke-width="1.6" filter="url(#m3-elev-2)"/>
  <circle cx="736" cy="136" r="4.5" fill="#EF4444"/><circle cx="752" cy="136" r="4.5" fill="#F59E0B"/><circle cx="768" cy="136" r="4.5" fill="#22C55E"/>
  <use href="#s-rust" x="1050" y="124" width="22" height="22" color="#FB923C"/>
  <text x="786" y="140" font-size="11" font-weight="700" fill="#94A3B8" class="mono">src/agent/state.rs</text>

  <g class="mono" font-size="12.8">
    <text x="734" y="174"><tspan fill="#C084FC">enum </tspan><tspan fill="#FDE047" font-weight="700">State</tspan><tspan fill="#E2E8F0"> {</tspan></text>
    <text x="756" y="196"><tspan fill="#38BDF8">Ask</tspan><tspan fill="#94A3B8">,               // send prompt</tspan></text>
    <text x="756" y="216"><tspan fill="#38BDF8">Stream</tspan><tspan fill="#94A3B8">,            // live watchdog</tspan></text>
    <text x="756" y="236"><tspan fill="#A78BFA">Reply</tspan><tspan fill="#E2E8F0">(Turn),</tspan></text>
    <text x="756" y="256"><tspan fill="#4ADE80">RunTools</tspan><tspan fill="#E2E8F0">(Turn),    </tspan><tspan fill="#94A3B8">// bwrap</tspan></text>
    <text x="756" y="278"><tspan fill="#FBBF24">EmptyTurn</tspan><tspan fill="#E2E8F0">,</tspan></text>
    <text x="756" y="298"><tspan fill="#FBBF24">Cut</tspan><tspan fill="#E2E8F0">,               </tspan><tspan fill="#94A3B8">// dropped</tspan></text>
    <text x="756" y="318"><tspan fill="#FB7185">Runaway</tspan><tspan fill="#E2E8F0">,           </tspan><tspan fill="#94A3B8">// 400B/32B</tspan></text>
    <text x="756" y="338"><tspan fill="#FB7185">BrokenCall</tspan><tspan fill="#E2E8F0">,</tspan></text>
    <text x="756" y="360"><tspan fill="#C084FC">Answer</tspan><tspan fill="#E2E8F0">(String),    </tspan><tspan fill="#94A3B8">// finish gate</tspan></text>
    <text x="756" y="380"><tspan fill="#4ADE80">Finish</tspan><tspan fill="#E2E8F0">(String),</tspan></text>
    <text x="756" y="400"><tspan fill="#60A5FA">AskUser</tspan><tspan fill="#E2E8F0">(Question),</tspan></text>
    <text x="756" y="420"><tspan fill="#F87171">GiveUp</tspan><tspan fill="#E2E8F0">,</tspan></text>
    <text x="734" y="440" fill="#E2E8F0">}</text>
  </g>

  <!-- BOTTOM HIGHLIGHT PANEL: WHY GEMMA 4 FITS THIS HARNESS -->
  <rect x="28" y="480" width="1064" height="122" rx="22" fill="#FFFFFF" stroke="#BFDBFE" stroke-width="1.8" filter="url(#m3-elev-1)"/>
  <rect x="28" y="480" width="1064" height="6" rx="3" fill="url(#m3-gemma-grad)"/>
  <use href="#s-gemma" x="44" y="495" width="26" height="26"/>
  <text x="78" y="514" font-size="14" font-weight="800" fill="#0F172A">Why Gemma 4 Fits This State-Machine Harness So Cleanly</text>

  <!-- 4 Crisp Material Pillars -->
  <rect x="44" y="528" width="248" height="62" rx="14" fill="#EFF6FF" stroke="#BFDBFE"/>
  <text x="58" y="548" font-size="11.5" font-weight="800" fill="#1D4ED8">1. Native Thought Channel</text>
  <text x="58" y="566" font-size="10.2" fill="#1E40AF">&lt;|channel&gt;thought isolates reasoning</text>
  <text x="58" y="580" font-size="10.2" fill="#1E40AF">→ fewer BrokenCall &amp; EmptyTurn hits</text>

  <rect x="306" y="528" width="248" height="62" rx="14" fill="#F5F3FF" stroke="#DDD6FE"/>
  <text x="320" y="548" font-size="11.5" font-weight="800" fill="#6D28D9">2. 262K Context + Prefix Cache</text>
  <text x="320" y="566" font-size="10.2" fill="#5B21B6">Full-history agent loops avoid Cut</text>
  <text x="320" y="580" font-size="10.2" fill="#5B21B6">truncation while reusing KV prefixes</text>

  <rect x="568" y="528" width="248" height="62" rx="14" fill="#F0FDF4" stroke="#BBF7D0"/>
  <text x="582" y="548" font-size="11.5" font-weight="800" fill="#15803D">3. MTP 3-Token Speculation</text>
  <text x="582" y="566" font-size="10.2" fill="#166534">Tool calls &amp; diffs accept draft tokens</text>
  <text x="582" y="580" font-size="10.2" fill="#166534">fast → interactive 20–40 step runs</text>

  <rect x="830" y="528" width="246" height="62" rx="14" fill="#FFFBEB" stroke="#FDE68A"/>
  <text x="844" y="548" font-size="11.5" font-weight="800" fill="#B45309">4. Dense 31B &amp; MoE 26B Parity</text>
  <text x="844" y="566" font-size="10.2" fill="#78350F">Same gemma4 parser across Thor &amp;</text>
  <text x="844" y="580" font-size="10.2" fill="#78350F">Colab → high Finish Gate pass rate</text>
"""
    save_svg("sovereign-state-machine.svg", 1120, 622, "Material Design 3 diagram of openBatarangs Rust enum State machine showing Ask, Stream, Reply, RunTools, four self-healing failure guards, the Finish Gate, the Rust enum source, and four reasons Gemma 4 excels inside this harness.", body)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    build_fig1_perimeter()
    build_fig2_cluster()
    build_fig3_multimodal_art()
    build_fig4_agentic_colab()
    build_fig5_multi_engine()
    build_fig6_state_machine()
    print("All 6 bespoke Material Design 3 editorial architecture scenes generated!")
