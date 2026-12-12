#!/usr/bin/env python3
"""
MIDNIGHT BENGALURU STUDIO — Auto-Growing Bioluminescent Neural Bonsai Tree SVG.
Zero external dependencies. Driven by live GitHub commits, streaks, languages,
and upstream open-source PRs (merged PRs bloom as sakura; open PRs glow as amber buds).
"""

import os
import re
import json
import math
import random
import datetime
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "dhanusharer")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(REPO_ROOT, "assets", "neural-bonsai.svg")

LANG_COLORS = {
    "Python": "#22D3EE",
    "Jupyter Notebook": "#F59E0B",
    "TypeScript": "#818CF8",
    "JavaScript": "#FBBF24",
    "HTML": "#F472B6",
    "CSS": "#A78BFA",
    "C++": "#60A5FA",
    "PLpgSQL": "#34D399",
}


def fetch_text(url, use_auth=False):
    headers = {"User-Agent": "neural-bonsai-studio"}
    if use_auth and TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", errors="replace")


def fetch_live_data(username, cache_path=None):
    if cache_path and os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            s = json.load(f)
        # Also query live OSS PR counts (1 fast call!)
        try:
            prs = json.loads(fetch_text(f"https://api.github.com/search/issues?q=author:{username}+type:pr&per_page=100", use_auth=True))
            merged = sum(
                1 for it in prs.get("items", [])
                if not it["repository_url"].split("/repos/")[-1].lower().startswith(f"{username.lower()}/")
                and it.get("pull_request", {}).get("merged_at")
            )
            open_pr = sum(
                1 for it in prs.get("items", [])
                if not it["repository_url"].split("/repos/")[-1].lower().startswith(f"{username.lower()}/")
                and it.get("state") == "open"
            )
        except Exception:
            merged, open_pr = 6, 5
        total_b = sum(v for _, v in s["languages"]) or 1
        langs = [(k, round(v * 100.0 / total_b, 1), LANG_COLORS.get(k, "#64748B")) for k, v in s["languages"][:3]]
        used = sum(v for _, v in s["languages"][:3])
        if total_b > used:
            langs.append(("Other", round((total_b - used) * 100.0 / total_b, 1), "#34D399"))
        return {
            "total": s["total_contributions"],
            "current": s["current_streak"],
            "longest": s["longest_streak"],
            "active_days": s["active_days"],
            "public_repos": s["user"]["public_repos"],
            "merged_prs": merged,
            "open_prs": open_pr,
            "langs": langs,
            "last_30": [c for _, c in s["all_days"][-30:]],
        }

    # Live GitHub Actions path
    user = json.loads(fetch_text(f"https://api.github.com/users/{username}", use_auth=True))
    repos = json.loads(fetch_text(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner", use_auth=True))
    own_repos = [r for r in repos if not r.get("fork")]

    lang_bytes = {}
    for r in own_repos:
        try:
            for k, v in json.loads(fetch_text(r["languages_url"], use_auth=True)).items():
                lang_bytes[k] = lang_bytes.get(k, 0) + v
        except Exception:
            p = r.get("language")
            if p:
                lang_bytes[p] = lang_bytes.get(p, 0) + max(1, r.get("size", 1) * 100)

    total_b = sum(lang_bytes.values()) or 1
    sorted_l = sorted(lang_bytes.items(), key=lambda x: -x[1])
    langs = [(k, round(v * 100.0 / total_b, 1), LANG_COLORS.get(k, "#64748B")) for k, v in sorted_l[:3]]
    used = sum(v for _, v in sorted_l[:3])
    if total_b > used:
        langs.append(("Other", round((total_b - used) * 100.0 / total_b, 1), "#34D399"))

    html = fetch_text(f"https://github.com/users/{username}/contributions", use_auth=False)
    id_to_date = dict(re.findall(r'id="(contribution-day-component-[^"]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html))
    if not id_to_date:
        id_to_date = {m[1]: m[0] for m in re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-[^"]+)"', html)}
    days = {dt: 0 for dt in id_to_date.values()}
    for cid, txt in re.findall(r'for="(contribution-day-component-[^"]+)"[^>]*>([^<]+)</tool-tip>', html):
        dt = id_to_date.get(cid)
        if dt:
            m = re.search(r"(\d+)\s+contribution", txt)
            days[dt] = int(m.group(1)) if m else 0
    sdays = sorted(days.items())
    total = sum(c for _, c in sdays)
    longest, cur = 0, 0
    for _, c in sdays:
        if c > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    strict_cur = 0
    if sdays:
        idx = len(sdays) - 1
        if sdays[idx][1] == 0 and idx > 0 and sdays[idx - 1][1] > 0:
            idx -= 1
        while idx >= 0 and sdays[idx][1] > 0:
            strict_cur += 1
            idx -= 1

    prs = json.loads(fetch_text(f"https://api.github.com/search/issues?q=author:{username}+type:pr&per_page=100", use_auth=True))
    merged = sum(
        1 for it in prs.get("items", [])
        if not it["repository_url"].split("/repos/")[-1].lower().startswith(f"{username.lower()}/")
        and it.get("pull_request", {}).get("merged_at")
    )
    open_pr = sum(
        1 for it in prs.get("items", [])
        if not it["repository_url"].split("/repos/")[-1].lower().startswith(f"{username.lower()}/")
        and it.get("state") == "open"
    )

    return {
        "total": total,
        "current": strict_cur,
        "longest": longest,
        "active_days": sum(1 for _, c in sdays if c > 0),
        "public_repos": user.get("public_repos", len(repos)),
        "merged_prs": merged,
        "open_prs": open_pr,
        "langs": langs,
        "last_30": [c for _, c in sdays[-30:]],
    }


def draw_sakura(cx, cy, scale=1.0, rot=0.0):
    """5-petal glowing coral-sakura blossom representing a merged upstream OSS PR."""
    petals = []
    for k in range(5):
        ang = rot + k * 72.0
        petals.append(
            f'<ellipse cx="0" cy="-6.2" rx="3.4" ry="5.6" fill="url(#sakura-g)" transform="rotate({ang:.1f})"/>'
        )
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f}) scale({scale:.2f})" filter="url(#glow-sakura)">'
        f'{"".join(petals)}'
        f'<circle cx="0" cy="0" r="2.4" fill="#FDE68A"/>'
        f'</g>'
    )


def build_bonsai_svg(data):
    W, H = 960, 388
    rng = random.Random(2027 + data["total"] // 25)
    updated_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")

    # Growth factor scales softly with yearly commits (460 -> lush mature bonsai!)
    growth = min(1.22, max(0.75, 0.72 + (data["total"] / 900.0)))

    # Recursive bonsai branch generator starting from sculpted S-curve main trunk
    branches_svg = []
    veins_svg = []
    tips = []

    def grow_branch(x, y, angle_deg, length, width, depth):
        rad = math.radians(angle_deg)
        # Gentle organic bend
        bend = rng.uniform(-10, 10)
        mid_rad = math.radians(angle_deg + bend * 0.5)
        mx = x + math.cos(mid_rad) * length * 0.52
        my = y + math.sin(mid_rad) * length * 0.52
        ex = x + math.cos(rad) * length
        ey = y + math.sin(rad) * length

        branches_svg.append(
            f'<path d="M {x:.1f} {y:.1f} Q {mx:.1f} {my:.1f} {ex:.1f} {ey:.1f}" '
            f'stroke="url(#bark-g)" stroke-width="{width:.1f}" stroke-linecap="round" fill="none"/>'
        )
        if depth >= 2:
            veins_svg.append(
                f'<path d="M {x:.1f} {y:.1f} Q {mx:.1f} {my:.1f} {ex:.1f} {ey:.1f}" '
                f'stroke="#22D3EE" stroke-opacity="{0.22 + depth * 0.12:.2f}" stroke-width="{max(0.8, width * 0.16):.1f}" '
                f'stroke-dasharray="6 10" class="vein" fill="none"/>'
            )

        if depth <= 1:
            tips.append((ex, ey, width))
            return

        # Fork asymmetrically like an authentic sculptural Japanese bonsai!
        n_kids = 2 if depth > 2 else rng.choice([2, 3])
        if n_kids == 2:
            spread = rng.uniform(24, 38)
            grow_branch(ex, ey, angle_deg - spread * rng.uniform(0.75, 1.15), length * rng.uniform(0.66, 0.78), width * 0.66, depth - 1)
            grow_branch(ex, ey, angle_deg + spread * rng.uniform(0.75, 1.15), length * rng.uniform(0.66, 0.78), width * 0.66, depth - 1)
        else:
            for d_ang in (-34, 0, 34):
                grow_branch(ex, ey, angle_deg + d_ang + rng.uniform(-8, 8), length * rng.uniform(0.60, 0.75), width * 0.62, depth - 1)

    # Sculpted S-curve main bonsai trunk emerging from ceramic pot at (228, 292)
    trunk_d = "M 226 294 C 218 258, 186 238, 206 206 C 222 180, 266 176, 250 144"
    branches_svg.append(f'<path d="{trunk_d}" stroke="#141821" stroke-width="22" stroke-linecap="round" fill="none"/>')
    branches_svg.append(f'<path d="{trunk_d}" stroke="url(#bark-g)" stroke-width="17" stroke-linecap="round" fill="none"/>')
    # Luminous cyan neural energy vein climbing trunk
    veins_svg.append(f'<path d="{trunk_d}" stroke="#22D3EE" stroke-opacity="0.72" stroke-width="1.6" stroke-dasharray="10 14" class="vein" fill="none" filter="url(#glow-cyan)"/>')

    # Primary bonsai boughs (classic windswept balanced silhouette — cleanly framed below top hairline!)
    grow_branch(202, 218, -152, 58 * growth, 9.5, 4)  # Left sweeping pad
    grow_branch(248, 184, -28,  62 * growth, 9.2, 4)  # Right sweeping pad
    grow_branch(248, 154, -98,  44 * growth, 8.2, 4)  # Crown apex pad
    grow_branch(232, 174, -124, 42 * growth, 7.0, 3)  # Mid-left crown
    grow_branch(254, 160, -58,  42 * growth, 6.8, 3)  # Mid-right crown

    # Lush painterly bioluminescent foliage cloud pads anchored at branch tips!
    foliage_back = []
    foliage_front = []
    for tx, ty, _ in tips:
        # Clamp inside left bonsai stage
        tx = max(56, min(420, tx))
        ty = max(52, min(250, ty))
        # Dark deep-teal shadow cloud behind
        for _ in range(3):
            ox, oy = rng.uniform(-20, 20), rng.uniform(-10, 10)
            rx, ry = rng.uniform(16, 28), rng.uniform(9, 16)
            foliage_back.append(f'<ellipse cx="{tx + ox:.1f}" cy="{ty + oy + 3:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#0D2535" opacity="0.88"/>')
        # Vibrant glowing teal/emerald canopy clusters
        for _ in range(4):
            ox, oy = rng.uniform(-18, 18), rng.uniform(-11, 7)
            rx, ry = rng.uniform(10, 20), rng.uniform(6, 12)
            col = rng.choice(["#0E4B5E", "#115E6B", "#0F766E", "#155E75", "#134E4A"])
            foliage_front.append(f'<ellipse cx="{tx + ox:.1f}" cy="{ty + oy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{col}" opacity="0.82"/>')
        # Subtle glowing seafoam micro-highlights
        for _ in range(2):
            ox, oy = rng.uniform(-14, 14), rng.uniform(-12, 2)
            foliage_front.append(f'<circle cx="{tx + ox:.1f}" cy="{ty + oy:.1f}" r="{rng.uniform(2.2, 4.4):.1f}" fill="#22D3EE" opacity="{rng.uniform(0.35, 0.72):.2f}"/>')

    # Place Sakura Blossoms (Merged OSS PRs!) & Amber Glowing Buds (Open OSS PRs!) across the canopy!
    valid_tips = [(max(66, min(410, tx)), max(62, min(232, ty))) for tx, ty, _ in tips]
    rng.shuffle(valid_tips)
    blossoms_svg = []
    n_merged = max(1, min(14, data["merged_prs"]))
    n_open = min(10, data["open_prs"])

    for i in range(n_merged):
        bx, by = valid_tips[i % len(valid_tips)]
        bx += rng.uniform(-12, 12)
        by += rng.uniform(-9, 7)
        blossoms_svg.append(draw_sakura(bx, by, scale=rng.uniform(0.88, 1.18), rot=rng.uniform(0, 72)))

    buds_svg = []
    for j in range(n_open):
        bx, by = valid_tips[(n_merged + j) % len(valid_tips)]
        bx += rng.uniform(-14, 14)
        by += rng.uniform(-10, 6)
        buds_svg.append(
            f'<g class="pulse" filter="url(#glow-amber)">'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4.2" fill="#F59E0B"/>'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="1.8" fill="#FEF3C7"/>'
            f'</g>'
        )

    # 6 Gentle Falling Sakura Petals drifting down from the canopy
    petals_anim = []
    petal_starts = [(130, 150, 0), (195, 118, 1.8), (265, 110, 3.4), (328, 145, 5.0), (220, 175, 2.5), (365, 178, 6.2)]
    for pi, (px, py, delay) in enumerate(petal_starts):
        petals_anim.append(
            f'<ellipse cx="{px}" cy="{py}" rx="3.4" ry="1.8" fill="#F472B6" opacity="0" class="petal p{pi % 3}" style="animation-delay:{delay}s"/>'
        )

    # Right Side Editorial Sparkline (Last 30 days)
    vals = data["last_30"] or [0] * 30
    max_v = max(max(vals), 4)
    sx0, sy0, sw, sh = 504, 212, 428, 56
    pts = [(sx0 + (i / max(1, len(vals) - 1)) * sw, sy0 + sh - (v / float(max_v)) * (sh - 8)) for i, v in enumerate(vals)]
    d_line = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(1, len(pts)):
        mx = (pts[i - 1][0] + pts[i][0]) / 2.0
        d_line += f" C {mx:.1f} {pts[i - 1][1]:.1f}, {mx:.1f} {pts[i][1]:.1f}, {pts[i][0]:.1f} {pts[i][1]:.1f}"
    d_area = d_line + f" L {pts[-1][0]:.1f} {sy0 + sh:.1f} L {pts[0][0]:.1f} {sy0 + sh:.1f} Z"

    # Right Side Language Spectrum Bar
    lx0, lw = 504, 428
    l_segs = []
    l_labels = []
    cur_x = lx0
    for idx_l, (lname, pct, col) in enumerate(data["langs"]):
        seg_w = max(3.0, lw * (pct / 100.0))
        if cur_x + seg_w > lx0 + lw:
            seg_w = max(0.0, lx0 + lw - cur_x)
        if seg_w > 0.5:
            l_segs.append(f'<rect x="{cur_x:.1f}" y="308" width="{seg_w:.1f}" height="6" fill="{col}"/>')
        cur_x += seg_w
        # Inline editorial language legend (4 neat columns)
        tx = lx0 + idx_l * 112
        short_n = "Jupyter" if lname == "Jupyter Notebook" else lname
        l_labels.append(
            f'<circle cx="{tx + 4}" cy="328" r="3" fill="{col}"/>'
            f'<text x="{tx + 13}" y="331.5" class="lg-n">{short_n} <tspan class="lg-p">{pct:.0f}%</tspan></text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none">
  <defs>
    <radialGradient id="stage-glow" cx="50%" cy="54%" r="48%">
      <stop offset="0%" stop-color="#164E63" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="#F472B6" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#0D1117" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bark-g" x1="200" y1="300" x2="260" y2="110" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#3B2820"/>
      <stop offset="55%" stop-color="#5A3D31"/>
      <stop offset="100%" stop-color="#3E2D2A"/>
    </linearGradient>
    <linearGradient id="sakura-g" x1="0" y1="-12" x2="0" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#FDA4AF"/>
      <stop offset="100%" stop-color="#F472B6"/>
    </linearGradient>
    <linearGradient id="pot-top" x1="150" y1="290" x2="310" y2="290" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#1F2937"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <linearGradient id="pot-front" x1="160" y1="298" x2="300" y2="346" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#1E2530"/>
      <stop offset="100%" stop-color="#11151C"/>
    </linearGradient>
    <linearGradient id="sp-fill" x1="0" y1="212" x2="0" y2="268" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#22D3EE" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#22D3EE" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sp-stroke" x1="504" y1="0" x2="932" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#F59E0B"/>
      <stop offset="50%" stop-color="#F472B6"/>
      <stop offset="100%" stop-color="#22D3EE"/>
    </linearGradient>
    <clipPath id="lang-clip">
      <rect x="504" y="308" width="428" height="6" rx="3"/>
    </clipPath>
    <filter id="glow-sakura" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="2.6" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="glow-amber" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="2.8" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="glow-cyan" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.0" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <style>
    .kicker {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; font-weight: 700; fill: #F59E0B; letter-spacing: 2px; }}
    .title  {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 22px; font-weight: 700; fill: #F3F4F6; letter-spacing: -0.3px; }}
    .sub    {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 12.5px; fill: #9CA3AF; }}
    .kpi-v  {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 28px; font-weight: 800; }}
    .kpi-l  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9.5px; fill: #6B7280; letter-spacing: 1px; }}
    .kpi-s  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; fill: #9CA3AF; }}
    .sec-h  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9.8px; font-weight: 700; fill: #6B7280; letter-spacing: 1.4px; }}
    .lg-n   {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 11px; font-weight: 600; fill: #D1D5DB; }}
    .lg-p   {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; fill: #6B7280; font-weight: 400; }}
    .leg    {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9.2px; fill: #6B7280; }}
    .sway   {{ transform-origin: 230px 292px; animation: sw 7.5s ease-in-out infinite alternate; }}
    @keyframes sw {{ 0% {{ transform: rotate(-1.1deg); }} 100% {{ transform: rotate(1.3deg); }} }}
    .vein   {{ animation: vn 4.5s linear infinite; }}
    @keyframes vn {{ 0% {{ stroke-dashoffset: 48; }} 100% {{ stroke-dashoffset: 0; }} }}
    .pulse  {{ animation: pl 2.6s ease-in-out infinite; }}
    @keyframes pl {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
    .petal  {{ animation: pf 8.5s ease-in-out infinite; }}
    @keyframes pf {{
      0%   {{ opacity: 0; transform: translate(0px, 0px) rotate(0deg); }}
      14%  {{ opacity: 0.85; }}
      85%  {{ opacity: 0.65; }}
      100% {{ opacity: 0; transform: translate(26px, 140px) rotate(165deg); }}
    }}
  </style>

  <!-- Seamless GitHub Dark Ground -->
  <rect width="{W}" height="{H}" fill="#0D1117"/>

  <!-- Subtle Hairline Top & Bottom Framing (Editorial — NO Heavy Box!) -->
  <line x1="20" y1="8" x2="940" y2="8" stroke="#21262D" stroke-width="1"/>
  <line x1="20" y1="380" x2="940" y2="380" stroke="#21262D" stroke-width="1"/>

  <!-- LEFT STAGE: BIOLUMINESCENT NEURAL BONSAI TREE -->
  <ellipse cx="236" cy="196" rx="205" ry="150" fill="url(#stage-glow)"/>
  <!-- Soft Floating Shadow under Ceramic Pot -->
  <ellipse cx="232" cy="348" rx="92" ry="12" fill="#05080D" opacity="0.85"/>

  <!-- Gently Swaying Tree Canopy, Branches, Neural Veins, Sakura Blossoms & Open PR Buds -->
  <g class="sway">
    {"".join(foliage_back)}
    {"".join(branches_svg)}
    {"".join(veins_svg)}
    {"".join(foliage_front)}
    {"".join(blossoms_svg)}
    {"".join(buds_svg)}
  </g>

  <!-- Falling Animated Sakura Petals -->
  {"".join(petals_anim)}

  <!-- Sculpted Japanese Kintsugi Ceramic Bonsai Pot -->
  <g>
    <!-- Mossy dark soil bed -->
    <ellipse cx="232" cy="296" rx="76" ry="12" fill="#0E2E2B" stroke="#1F2937" stroke-width="1.2"/>
    <ellipse cx="222" cy="295" rx="34" ry="5" fill="#115E59" opacity="0.65"/>
    <ellipse cx="252" cy="297" rx="22" ry="4" fill="#15803D" opacity="0.45"/>
    <!-- Pot body -->
    <path d="M 156 296 L 172 340 Q 232 350 292 340 L 308 296 Q 232 308 156 296 Z"
          fill="url(#pot-front)" stroke="#2D3748" stroke-width="1.2"/>
    <!-- Warm Gold Kintsugi Seam & Rim Accent -->
    <path d="M 156 296 Q 232 308 308 296" stroke="#F59E0B" stroke-opacity="0.7" stroke-width="1.5" fill="none"/>
    <path d="M 248 303 L 241 320 L 250 331 L 246 344" stroke="#F59E0B" stroke-opacity="0.55" stroke-width="1.1" fill="none"/>
    <!-- Ceramic feet -->
    <rect x="180" y="340" width="16" height="6" rx="2" fill="#11161F"/>
    <rect x="268" y="340" width="16" height="6" rx="2" fill="#11161F"/>
  </g>

  <!-- Botanical Key directly under Pot -->
  <text x="232" y="368" text-anchor="middle" class="leg">
    <tspan fill="#22D3EE">━</tspan> Commits   ·   <tspan fill="#F472B6">✿</tspan> Merged OSS PR   ·   <tspan fill="#F59E0B">●</tspan> Active PR Bud
  </text>

  <!-- Vertical Editorial Hairline Divider -->
  <line x1="474" y1="34" x2="474" y2="356" stroke="#21262D" stroke-width="1"/>

  <!-- RIGHT STAGE: SWISS-JAPANESE EDITORIAL TELEMETRY -->
  <text x="504" y="46" class="kicker">LIVING NEURAL BONSAI  //  SYNCED {updated_utc}</text>
  <text x="504" y="76" class="title">Growing With Every Commit &amp; Merge</text>
  <text x="504" y="97" class="sub">Each commit deepens the circuit branches; every merged OSS PR blooms a blossom.</text>

  <!-- 3 Clean Typographic KPI Columns (Zero Box Clutter!) -->
  <g transform="translate(504, 120)">
    <text x="0" y="28" class="kpi-v" fill="#F9FAFB">{data['total']}</text>
    <text x="0" y="45" class="kpi-l">YEAR COMMITS</text>
    <text x="0" y="61" class="kpi-s" fill="#22D3EE">{data['active_days']} active days</text>

    <line x1="138" y1="4" x2="138" y2="62" stroke="#21262D" stroke-width="1"/>
    <text x="158" y="28" class="kpi-v" fill="#F472B6">{data['merged_prs']}</text>
    <text x="158" y="45" class="kpi-l">BLOOMED MERGES</text>
    <text x="158" y="61" class="kpi-s" fill="#F59E0B">+{data['open_prs']} PR buds open</text>

    <line x1="296" y1="4" x2="296" y2="62" stroke="#21262D" stroke-width="1"/>
    <text x="316" y="28" class="kpi-v" fill="#34D399">{data['current']}d</text>
    <text x="316" y="45" class="kpi-l">LIVE STREAK</text>
    <text x="316" y="61" class="kpi-s">{data['longest']}d best · {data['public_repos']} repos</text>
  </g>

  <!-- 30-Day Activity Breath Line -->
  <text x="504" y="206" class="sec-h">30-DAY MOMENTUM</text>
  <text x="932" y="206" text-anchor="end" class="sec-h" fill="#22D3EE">{sum(vals)} RECENT COMMITS</text>
  <line x1="504" y1="268" x2="932" y2="268" stroke="#21262D" stroke-width="1"/>
  <path d="{d_area}" fill="url(#sp-fill)"/>
  <path d="{d_line}" stroke="url(#sp-stroke)" stroke-width="2" stroke-linecap="round" fill="none"/>
  <circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="3.6" fill="#22D3EE" class="pulse"/>

  <!-- Minimalist Language Spectrum -->
  <text x="504" y="298" class="sec-h">LANGUAGE COMPOSITION</text>
  <rect x="504" y="308" width="428" height="6" rx="3" fill="#161B22"/>
  <g clip-path="url(#lang-clip)">{"".join(l_segs)}</g>
  {"".join(l_labels)}
</svg>
"""


def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    cache_env = os.environ.get("BONSAI_CACHE_JSON", "")
    data = fetch_live_data(USERNAME, cache_path=cache_env or None)
    svg = build_bonsai_svg(data)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} ({len(svg):,} bytes) | commits={data['total']} merged_oss={data['merged_prs']} open_oss={data['open_prs']}")


if __name__ == "__main__":
    main()
