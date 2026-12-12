#!/usr/bin/env python3
"""
NEURAL HUD — True 3D Isometric Contribution Cityscape SVG Generator.
Zero external dependencies. Fetches real 53-week GitHub calendar and renders
a depth-sorted 3D isometric neon skyline matching Concept A (NEURAL HUD).
"""

import os
import re
import math
import datetime
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "dhanusharer")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(REPO_ROOT, "assets", "profile-3d-contrib.svg")


def fetch_calendar(username):
    req = urllib.request.Request(
        f"https://github.com/users/{username}/contributions",
        headers={"User-Agent": "neural-hud-3d-skyline"},
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        html = r.read().decode("utf-8", errors="replace")

    id_to_date = dict(re.findall(r'id="(contribution-day-component-[^"]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html))
    if not id_to_date:
        id_to_date = {
            m[1]: m[0]
            for m in re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-[^"]+)"', html)
        }

    days = {dt: 0 for dt in id_to_date.values()}
    for cid, txt in re.findall(r'for="(contribution-day-component-[^"]+)"[^>]*>([^<]+)</tool-tip>', html):
        dt = id_to_date.get(cid)
        if dt:
            m = re.search(r"(\d+)\s+contribution", txt)
            days[dt] = int(m.group(1)) if m else 0

    return sorted(days.items())


def iso_project(col, row, z, ox, oy, dx, dy):
    """Project (week col 0..52, weekday row 0..6, height z) to 2D isometric coordinates."""
    # Classic crisp 3D isometric angle: col goes down-right, row goes down-left
    x = ox + (col - row) * dx
    y = oy + (col + row) * dy - z
    return x, y


def prism_colors(count, max_c):
    """Return (top, left, right, glow_flag) colors in NEURAL HUD palette."""
    if count <= 0:
        return ("#0D162A", "#080E1C", "#060B16", False)
    if count <= 2:
        return ("#38BDF8", "#1E40AF", "#172554", False)
    if count <= 5:
        return ("#A855F7", "#6D28D9", "#4C1D95", False)
    if count <= 10:
        return ("#00F0FF", "#0891B2", "#164E63", True)
    return ("#34D399", "#059669", "#065F46", True)


def render_3d_skyline(sorted_days):
    W, H = 960, 326
    total = sum(c for _, c in sorted_days)
    peak_dt, peak_val = max(sorted_days, key=lambda x: x[1]) if sorted_days else ("", 0)

    # Group into 53 weeks x 7 days (Sunday=0 .. Saturday=6)
    if not sorted_days:
        weeks = [[("", 0)] * 7 for _ in range(53)]
    else:
        first_dt = datetime.date.fromisoformat(sorted_days[0][0])
        # Python weekday(): Mon=0..Sun=6 -> GitHub Sun=0..Sat=6
        start_pad = (first_dt.weekday() + 1) % 7
        flat = [("", 0)] * start_pad + sorted_days
        weeks = []
        for i in range(0, len(flat), 7):
            wk = flat[i : i + 7]
            if len(wk) < 7:
                wk += [("", 0)] * (7 - len(wk))
            weeks.append(wk)
        weeks = weeks[-53:]

    n_weeks = len(weeks)
    # Crisp isometric basis vectors tuned so ALL 53 weeks x 7 days fit 100% comfortably inside 960x326!
    vx_c, vy_c = 13.8, 2.25  # week axis (left-to-right, gentle slope down-right -> +119px total)
    vx_r, vy_r = -9.6, 8.2   # day-of-week axis (front-left -> +57px total)

    def proj(c, r, z):
        x = 148.0 + c * vx_c + r * vx_r
        y = 104.0 + c * vy_c + r * vy_r - z
        return x, y

    # Base obsidian deck polygon (slightly padded around grid)
    b0 = proj(-1.0, -0.8, -4)
    b1 = proj(n_weeks + 0.4, -0.8, -4)
    b2 = proj(n_weeks + 0.4, 7.2, -4)
    b3 = proj(-1.0, 7.2, -4)
    # Extruded base slab thickness (10px)
    s1 = (b1[0], b1[1] + 10)
    s2 = (b2[0], b2[1] + 10)
    s3 = (b3[0], b3[1] + 10)

    deck_svg = f"""
    <!-- 3D Obsidian Base Platform -->
    <polygon points="{b0[0]:.1f},{b0[1]:.1f} {b1[0]:.1f},{b1[1]:.1f} {b2[0]:.1f},{b2[1]:.1f} {b3[0]:.1f},{b3[1]:.1f}"
             fill="#070D1C" stroke="#182C50" stroke-width="1.2"/>
    <polygon points="{b3[0]:.1f},{b3[1]:.1f} {b2[0]:.1f},{b2[1]:.1f} {s2[0]:.1f},{s2[1]:.1f} {s3[0]:.1f},{s3[1]:.1f}"
             fill="#040814" stroke="#132342" stroke-width="1"/>
    <polygon points="{b2[0]:.1f},{b2[1]:.1f} {b1[0]:.1f},{b1[1]:.1f} {s1[0]:.1f},{s1[1]:.1f} {s2[0]:.1f},{s2[1]:.1f}"
             fill="#030610" stroke="#132342" stroke-width="1"/>
    """

    # Month labels along the front-bottom edge (row = 7.7)
    month_labels = []
    seen_m = set()
    for ci, wk in enumerate(weeks):
        dt_str = next((d for d, _ in wk if d), "")
        if dt_str and ci % 4 == 0:
            m_tag = datetime.date.fromisoformat(dt_str).strftime("%b").upper()
            key = dt_str[:7]
            if key not in seen_m:
                seen_m.add(key)
                mx, my = proj(ci, 7.8, -6)
                month_labels.append(f'<text x="{mx:.1f}" y="{my:.1f}" class="axis">{m_tag}</text>')

    # Painter-sort 3D prisms from back (small col + small row) to front (large col + large row)
    prisms = []
    peak_callout = ""
    pad = 0.14  # small crisp gap between adjacent bars
    max_h = 74.0

    for ci in range(n_weeks):
        for ri in range(7):
            dt_str, cnt = weeks[ci][ri]
            if cnt == 0:
                h_bar = 3.2
            else:
                # Nonlinear perceptual height so 1..24 commits all look majestic!
                h_bar = 8.0 + (math.pow(cnt / float(max(peak_val, 10)), 0.72)) * max_h

            top_c, left_c, right_c, is_glow = prism_colors(cnt, peak_val)

            # 4 corners of base and top of this cell
            p00_b = proj(ci + pad, ri + pad, 0)
            p10_b = proj(ci + 1 - pad, ri + pad, 0)
            p11_b = proj(ci + 1 - pad, ri + 1 - pad, 0)
            p01_b = proj(ci + pad, ri + 1 - pad, 0)

            p00_t = (p00_b[0], p00_b[1] - h_bar)
            p10_t = (p10_b[0], p10_b[1] - h_bar)
            p11_t = (p11_b[0], p11_b[1] - h_bar)
            p01_t = (p01_b[0], p01_b[1] - h_bar)

            # Visible faces from front-right-bottom camera:
            # Left/Front-bottom face: p01 -> p11
            # Right face: p11 -> p10
            # Top cap: p00 -> p10 -> p11 -> p01
            glow_attr = ' filter="url(#spire-glow)"' if (is_glow and cnt >= 10) else ""
            prisms.append(
                f'<g{glow_attr}>'
                f'<polygon points="{p01_b[0]:.1f},{p01_b[1]:.1f} {p11_b[0]:.1f},{p11_b[1]:.1f} {p11_t[0]:.1f},{p11_t[1]:.1f} {p01_t[0]:.1f},{p01_t[1]:.1f}" fill="{left_c}"/>'
                f'<polygon points="{p11_b[0]:.1f},{p11_b[1]:.1f} {p10_b[0]:.1f},{p10_b[1]:.1f} {p10_t[0]:.1f},{p10_t[1]:.1f} {p11_t[0]:.1f},{p11_t[1]:.1f}" fill="{right_c}"/>'
                f'<polygon points="{p00_t[0]:.1f},{p00_t[1]:.1f} {p10_t[0]:.1f},{p10_t[1]:.1f} {p11_t[0]:.1f},{p11_t[1]:.1f} {p01_t[0]:.1f},{p01_t[1]:.1f}" fill="{top_c}"/>'
                f'</g>'
            )

            # Annotate peak tower!
            if dt_str == peak_dt and peak_val > 0 and not peak_callout:
                cx = (p00_t[0] + p11_t[0]) / 2.0
                cy = (p00_t[1] + p11_t[1]) / 2.0
                # Ensure callout stays cleanly below header line (y >= 54)
                ly = max(56.0, cy - 26.0)
                lx = min(760.0, max(160.0, cx + 22.0))
                peak_callout = f"""
                <circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" fill="#FFFFFF" class="pulse"/>
                <polyline points="{cx:.1f},{cy:.1f} {cx + 12:.1f},{ly + 4:.1f} {lx:.1f},{ly + 4:.1f}" stroke="#34D399" stroke-width="1" fill="none" stroke-dasharray="2 2"/>
                <rect x="{lx:.1f}" y="{ly - 9:.1f}" width="164" height="20" rx="5" fill="#091526" stroke="#10B981" stroke-width="0.9"/>
                <text x="{lx + 82:.1f}" y="{ly + 4.5:.1f}" text-anchor="middle" class="callout">PEAK: {peak_val} COMMITS ({peak_dt})</text>
                """

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none">
  <defs>
    <linearGradient id="sky-bg" x1="0" y1="0" x2="960" y2="326" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#050915"/>
      <stop offset="100%" stop-color="#040710"/>
    </linearGradient>
    <radialGradient id="sky-glow" cx="50%" cy="48%" r="55%">
      <stop offset="0%" stop-color="#00F0FF" stop-opacity="0.09"/>
      <stop offset="55%" stop-color="#8B5CF6" stop-opacity="0.04"/>
      <stop offset="100%" stop-color="#050915" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="sky-top" x1="0" y1="0" x2="960" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#8B5CF6" stop-opacity="0.9"/>
      <stop offset="50%" stop-color="#00F0FF" stop-opacity="1"/>
      <stop offset="100%" stop-color="#10B981" stop-opacity="0.9"/>
    </linearGradient>
    <filter id="spire-glow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <style>
    .hdr-l   {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; font-weight: 700; fill: #00F0FF; letter-spacing: 1.4px; }}
    .hdr-r   {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; fill: #7C92B2; letter-spacing: 0.8px; }}
    .axis    {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9px; fill: #5E7699; letter-spacing: 0.8px; }}
    .callout {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9.2px; font-weight: 700; fill: #34D399; }}
    .leg     {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9px; fill: #64748B; }}
    .pulse   {{ animation: p 2s ease-in-out infinite; }}
    @keyframes p {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
  </style>

  <!-- Frame -->
  <rect x="1" y="1" width="958" height="324" rx="14" fill="url(#sky-bg)" stroke="#162644" stroke-width="1.2"/>
  <rect x="1" y="1" width="958" height="324" rx="14" fill="url(#sky-glow)"/>
  <rect x="20" y="1" width="920" height="2" rx="1" fill="url(#sky-top)" opacity="0.85"/>

  <!-- Header -->
  <circle cx="24" cy="23" r="3" fill="#00F0FF" class="pulse"/>
  <text x="35" y="27" class="hdr-l">ISOMETRIC.3D // CONTRIBUTION SKYLINE</text>
  <text x="940" y="27" text-anchor="end" class="hdr-r">{total} CONTRIBUTIONS · 53 WEEKS · REAL-TIME 3D EXTRUSION</text>
  <line x1="18" y1="39" x2="942" y2="39" stroke="#13223D" stroke-width="1"/>

  {deck_svg}
  {"".join(month_labels)}
  {"".join(prisms)}
  {peak_callout}

  <!-- Bottom Left Intensity Legend (clean open corner, zero overlap with 3D skyline!) -->
  <g transform="translate(82, 298)">
    <text x="-8" y="9" text-anchor="end" class="leg">INTENSITY</text>
    <rect x="0" y="0" width="12" height="11" rx="2" fill="#0D162A" stroke="#1E3356"/>
    <rect x="18" y="0" width="12" height="11" rx="2" fill="#38BDF8"/>
    <rect x="36" y="0" width="12" height="11" rx="2" fill="#A855F7"/>
    <rect x="54" y="0" width="12" height="11" rx="2" fill="#00F0FF"/>
    <rect x="72" y="0" width="12" height="11" rx="2" fill="#34D399"/>
    <text x="92" y="9" class="leg">HIGH</text>
  </g>
</svg>
"""


def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    days = fetch_calendar(USERNAME)
    svg = render_3d_skyline(days)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} ({len(svg):,} bytes) from {len(days)} days")


if __name__ == "__main__":
    main()
