#!/usr/bin/env python3
"""
NEURAL HUD — Live GitHub Telemetry SVG Generator (Zero external dependencies).
Queries GitHub REST + public contribution graph and outputs assets/telemetry.svg.
"""

import os
import re
import json
import math
import datetime
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "dhanusharer")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(REPO_ROOT, "assets", "telemetry.svg")

LANG_COLORS = {
    "Python": "#00F0FF",
    "Jupyter Notebook": "#8B5CF6",
    "TypeScript": "#38BDF8",
    "JavaScript": "#F59E0B",
    "HTML": "#F472B6",
    "CSS": "#A855F7",
    "C++": "#60A5FA",
    "PLpgSQL": "#10B981",
    "Shell": "#34D399",
    "Dockerfile": "#22D3EE",
}


def fetch_text(url, use_auth=False):
    headers = {"User-Agent": "neural-hud-telemetry"}
    if use_auth and TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_contributions(username):
    html = fetch_text(f"https://github.com/users/{username}/contributions", use_auth=False)
    m_tot = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)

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

    sorted_days = sorted(days.items())
    total = sum(c for _, c in sorted_days)
    if total == 0 and m_tot:
        total = int(m_tot.group(1).replace(",", ""))

    longest = 0
    cur = 0
    for _, c in sorted_days:
        if c > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0

    current_streak = 0
    if sorted_days:
        idx = len(sorted_days) - 1
        if sorted_days[idx][1] == 0 and idx > 0 and sorted_days[idx - 1][1] > 0:
            idx -= 1
        while idx >= 0 and sorted_days[idx][1] > 0:
            current_streak += 1
            idx -= 1

    active_days = sum(1 for _, c in sorted_days if c > 0)
    peak_day = max(sorted_days, key=lambda x: x[1]) if sorted_days else ("", 0)
    return {
        "total": total,
        "longest": longest,
        "current": current_streak,
        "active_days": active_days,
        "peak_day": peak_day,
        "days": sorted_days,
    }


def fetch_github_stats(username):
    user = json.loads(fetch_text(f"https://api.github.com/users/{username}", use_auth=True))
    repos = json.loads(fetch_text(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner", use_auth=True))
    own_repos = [r for r in repos if not r.get("fork")]
    stars = sum(r.get("stargazers_count", 0) for r in own_repos)

    lang_bytes = {}
    for r in own_repos:
        try:
            langs = json.loads(fetch_text(r["languages_url"], use_auth=True))
            for k, v in langs.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + v
        except Exception:
            # Fallback if unauthenticated local run hits 60/hr rate limit
            primary = r.get("language")
            if primary:
                lang_bytes[primary] = lang_bytes.get(primary, 0) + max(1, r.get("size", 1) * 100)

    total_b = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: -x[1])
    top5 = []
    used = 0
    for k, v in sorted_langs[:4]:
        pct = round(v * 100.0 / total_b, 1)
        top5.append((k, pct, LANG_COLORS.get(k, "#64748B")))
        used += v
    other_b = max(0, total_b - used)
    if other_b > 0:
        top5.append(("Other", round(other_b * 100.0 / total_b, 1), "#10B981"))

    contrib = fetch_contributions(username)
    return {
        "public_repos": user.get("public_repos", len(repos)),
        "own_repos": len(own_repos),
        "stars": stars,
        "followers": user.get("followers", 0),
        "langs": top5,
        "contrib": contrib,
    }


def build_sparkline_paths(days_slice, x0, y0, w, h):
    if not days_slice:
        return "", "", []
    vals = [c for _, c in days_slice]
    max_v = max(max(vals), 4)
    n = len(vals)
    pts = []
    for i, v in enumerate(vals):
        x = x0 + (i / max(1, n - 1)) * w
        y = y0 + h - (v / float(max_v)) * (h - 10)
        pts.append((x, y, v))

    # Smooth Catmull-Rom / quadratic spline path
    d_line = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(1, len(pts)):
        prev_x, prev_y, _ = pts[i - 1]
        cur_x, cur_y, _ = pts[i]
        mid_x = (prev_x + cur_x) / 2.0
        d_line += f" C {mid_x:.1f} {prev_y:.1f}, {mid_x:.1f} {cur_y:.1f}, {cur_x:.1f} {cur_y:.1f}"

    d_area = d_line + f" L {pts[-1][0]:.1f} {y0 + h:.1f} L {pts[0][0]:.1f} {y0 + h:.1f} Z"
    return d_line, d_area, pts


def render_svg(data):
    c = data["contrib"]
    total = c["total"]
    cur_s = c["current"]
    long_s = c["longest"]
    active = c["active_days"]
    peak_dt, peak_val = c["peak_day"]
    last_30 = c["days"][-30:] if c["days"] else []
    last_30_sum = sum(v for _, v in last_30)

    # Streak circular ring math (r = 39, circum = 2*pi*39 = 245.04)
    r_ring = 39
    circ = 2 * math.pi * r_ring
    ratio = min(1.0, max(0.12, cur_s / float(max(long_s, 14))))
    dash_fill = circ * ratio
    dash_gap = circ - dash_fill

    # 30-day sparkline
    d_line, d_area, pts = build_sparkline_paths(last_30, 352, 108, 256, 86)
    peak_dots = []
    if pts:
        max_pt = max(pts, key=lambda p: p[2])
        last_pt = pts[-1]
        if max_pt[2] > 0:
            peak_dots.append(
                f'<circle cx="{max_pt[0]:.1f}" cy="{max_pt[1]:.1f}" r="3.5" fill="#8B5CF6" stroke="#F8FAFC" stroke-width="1.2"/>'
            )
        peak_dots.append(
            f'<circle cx="{last_pt[0]:.1f}" cy="{last_pt[1]:.1f}" r="4" fill="#00F0FF" class="pulse"/>'
        )

    # Language stacked bar + rows
    bar_x0 = 656
    bar_w = 278
    bar_segs = []
    cur_x = bar_x0
    for name, pct, color in data["langs"]:
        seg_w = max(3.0, bar_w * (pct / 100.0))
        if cur_x + seg_w > bar_x0 + bar_w:
            seg_w = max(0.0, (bar_x0 + bar_w) - cur_x)
        if seg_w > 0.5:
            bar_segs.append(f'<rect x="{cur_x:.1f}" y="82" width="{seg_w:.1f}" height="8" fill="{color}"/>')
        cur_x += seg_w

    lang_rows = []
    for idx_l, (name, pct, color) in enumerate(data["langs"]):
        ry = 112 + idx_l * 26
        mini_w = max(4.0, 74.0 * (pct / 100.0))
        disp_name = name if len(name) <= 17 else name[:16] + "…"
        lang_rows.append(f"""
        <circle cx="662" cy="{ry - 3.5}" r="3.5" fill="{color}"/>
        <text x="674" y="{ry}" class="lang-n">{disp_name}</text>
        <rect x="812" y="{ry - 7.5}" width="74" height="5" rx="2.5" fill="#101C34"/>
        <rect x="812" y="{ry - 7.5}" width="{mini_w:.1f}" height="5" rx="2.5" fill="{color}"/>
        <text x="934" y="{ry}" text-anchor="end" class="lang-p">{pct:.1f}%</text>
        """)

    updated_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="264" viewBox="0 0 960 264" fill="none">
  <defs>
    <linearGradient id="t-bg" x1="0" y1="0" x2="960" y2="264" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#060A16"/>
      <stop offset="100%" stop-color="#040710"/>
    </linearGradient>
    <linearGradient id="t-top" x1="0" y1="0" x2="960" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00F0FF"/>
      <stop offset="50%" stop-color="#8B5CF6"/>
      <stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
    <linearGradient id="ring-g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#00F0FF"/>
      <stop offset="100%" stop-color="#8B5CF6"/>
    </linearGradient>
    <linearGradient id="wave-fill" x1="0" y1="104" x2="0" y2="196" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00F0FF" stop-opacity="0.35"/>
      <stop offset="70%" stop-color="#8B5CF6" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#8B5CF6" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="wave-stroke" x1="352" y1="0" x2="608" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#8B5CF6"/>
      <stop offset="55%" stop-color="#00F0FF"/>
      <stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
    <clipPath id="bar-clip">
      <rect x="656" y="82" width="278" height="8" rx="4"/>
    </clipPath>
    <filter id="nglow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="2.2" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <style>
    .hdr-l  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; font-weight: 700; fill: #00F0FF; letter-spacing: 1.4px; }}
    .hdr-r  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; fill: #64748B; letter-spacing: 0.8px; }}
    .sec-t  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10.5px; font-weight: 700; fill: #94A3B8; letter-spacing: 1.2px; }}
    .big-v  {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 26px; font-weight: 800; fill: #F8FAFC; }}
    .mid-v  {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 20px; font-weight: 700; fill: #F8FAFC; }}
    .lbl    {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9.5px; fill: #7890B2; letter-spacing: 0.6px; }}
    .chip-v {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11.5px; font-weight: 700; fill: #E2E8F0; }}
    .chip-k {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9px; fill: #64748B; }}
    .lang-n {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 11.5px; font-weight: 600; fill: #CBD5E1; }}
    .lang-p {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10.5px; font-weight: 700; fill: #94A3B8; }}
    .pulse  {{ animation: pl 2.4s ease-in-out infinite; }}
    @keyframes pl {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
  </style>

  <!-- Outer Frame -->
  <rect x="1" y="1" width="958" height="262" rx="14" fill="url(#t-bg)" stroke="#162644" stroke-width="1.2"/>
  <rect x="20" y="1" width="920" height="2" rx="1" fill="url(#t-top)" opacity="0.85"/>

  <!-- Top Telemetry Header -->
  <circle cx="24" cy="23" r="3" fill="#10B981" class="pulse"/>
  <text x="35" y="27" class="hdr-l">LIVE.TELEMETRY // GITHUB ENGINE METRICS</text>
  <text x="940" y="27" text-anchor="end" class="hdr-r">AUTO-SYNCED VIA ACTIONS · {updated_utc}</text>
  <line x1="18" y1="39" x2="942" y2="39" stroke="#13223D" stroke-width="1"/>

  <!-- MODULE 1: STREAK & CONTRIBUTIONS (x=18..318) -->
  <rect x="18" y="50" width="302" height="198" rx="10" fill="#070D1D" stroke="#152542" stroke-width="1"/>
  <text x="32" y="70" class="sec-t">CONTRIBUTION.STREAK</text>

  <!-- Left KPI: Year Total -->
  <text x="66" y="138" text-anchor="middle" class="mid-v" fill="#38BDF8">{total}</text>
  <text x="66" y="155" text-anchor="middle" class="lbl">YEAR TOTAL</text>

  <!-- Center Circular Ring: Current Streak -->
  <circle cx="169" cy="136" r="{r_ring}" stroke="#13223D" stroke-width="6" fill="none"/>
  <circle cx="169" cy="136" r="{r_ring}" stroke="url(#ring-g)" stroke-width="6" stroke-linecap="round"
          stroke-dasharray="{dash_fill:.1f} {dash_gap:.1f}" transform="rotate(-90 169 136)" filter="url(#nglow)"/>
  <text x="169" y="141" text-anchor="middle" class="big-v">{cur_s}</text>
  <text x="169" y="157" text-anchor="middle" class="lbl" fill="#00F0FF">STREAK</text>

  <!-- Right KPI: Longest Streak -->
  <text x="272" y="138" text-anchor="middle" class="mid-v" fill="#C084FC">{long_s}</text>
  <text x="272" y="155" text-anchor="middle" class="lbl">BEST DAYS</text>

  <!-- Footer strip inside Module 1 -->
  <line x1="30" y1="194" x2="308" y2="194" stroke="#12203A" stroke-width="1"/>
  <text x="34" y="216" class="chip-k">ACTIVE DAYS</text>
  <text x="34" y="233" class="chip-v" fill="#10B981">{active} / 365</text>
  <text x="176" y="216" class="chip-k">PEAK VELOCITY</text>
  <text x="176" y="233" class="chip-v" fill="#00F0FF">{peak_val} COMMITS/DAY</text>

  <!-- MODULE 2: 30-DAY ACTIVITY WAVE & REPO STATS (x=332..628) -->
  <rect x="332" y="50" width="296" height="198" rx="10" fill="#070D1D" stroke="#152542" stroke-width="1"/>
  <text x="346" y="70" class="sec-t">ACTIVITY.PULSE // 30 DAYS</text>
  <text x="614" y="70" text-anchor="end" class="lbl" fill="#00F0FF">{last_30_sum} RECENT</text>

  <!-- Subtle Horizontal Chart Gridlines -->
  <line x1="352" y1="114" x2="608" y2="114" stroke="#111F38" stroke-dasharray="3 3"/>
  <line x1="352" y1="154" x2="608" y2="154" stroke="#111F38" stroke-dasharray="3 3"/>
  <line x1="352" y1="194" x2="608" y2="194" stroke="#182C4E"/>

  <!-- Wave Area & Stroke -->
  <path d="{d_area}" fill="url(#wave-fill)"/>
  <path d="{d_line}" stroke="url(#wave-stroke)" stroke-width="2.2" stroke-linecap="round" fill="none" filter="url(#nglow)"/>
  {"".join(peak_dots)}

  <!-- Bottom KPI Chips inside Module 2 -->
  <rect x="346" y="206" width="84" height="32" rx="6" fill="#0B1326" stroke="#182948"/>
  <text x="388" y="220" text-anchor="middle" class="chip-v">{data['public_repos']}</text>
  <text x="388" y="232" text-anchor="middle" class="chip-k">PUBLIC REPOS</text>

  <rect x="438" y="206" width="84" height="32" rx="6" fill="#0B1326" stroke="#182948"/>
  <text x="480" y="220" text-anchor="middle" class="chip-v" fill="#00F0FF">{data['own_repos']}</text>
  <text x="480" y="232" text-anchor="middle" class="chip-k">OWN BUILDS</text>

  <rect x="530" y="206" width="84" height="32" rx="6" fill="#0B1326" stroke="#182948"/>
  <text x="572" y="220" text-anchor="middle" class="chip-v" fill="#C084FC">{len(data['langs'])}+</text>
  <text x="572" y="232" text-anchor="middle" class="chip-k">LANGUAGES</text>

  <!-- MODULE 3: LANGUAGE TELEMETRY (x=640..942) -->
  <rect x="640" y="50" width="302" height="198" rx="10" fill="#070D1D" stroke="#152542" stroke-width="1"/>
  <text x="656" y="70" class="sec-t">LANGUAGE.TELEMETRY</text>

  <!-- Multi-segment Language Bar -->
  <rect x="656" y="82" width="278" height="8" rx="4" fill="#101C34"/>
  <g clip-path="url(#bar-clip)">{"".join(bar_segs)}</g>

  <!-- Top 5 Languages -->
  {"".join(lang_rows)}
</svg>
"""


def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    data = fetch_github_stats(USERNAME)
    svg = render_svg(data)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} ({len(svg):,} bytes) | contribs={data['contrib']['total']} streak={data['contrib']['current']}")


if __name__ == "__main__":
    main()
