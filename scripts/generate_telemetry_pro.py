#!/usr/bin/env python3
"""
OBSIDIAN ENGINE — Precision Monochrome + Electric Ice Live Telemetry Strip SVG.
Zero external dependencies. Auto-synced every 12h via GitHub Actions.
"""

import os
import re
import json
import datetime
import urllib.request
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "dhanusharer")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(REPO_ROOT, "assets", "telemetry-pro.svg")

LANG_SHADES = {
    "Jupyter Notebook": "#00E5FF",
    "Python": "#E6EDF3",
    "TypeScript": "#7D8590",
    "JavaScript": "#A5D6FF",
    "HTML": "#484F58",
    "CSS": "#6E7681",
    "PLpgSQL": "#388BFD",
}


def fetch_text(url, use_auth=False):
    headers = {"User-Agent": "obsidian-engine-telemetry"}
    if use_auth and TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", errors="replace")


def collect_metrics(username, cache_json=None):
    if cache_json and os.path.exists(cache_json):
        with open(cache_json, encoding="utf-8") as f:
            s = json.load(f)
        tot_b = sum(v for _, v in s["languages"]) or 1
        langs = [(k, round(v * 100.0 / tot_b, 1), LANG_SHADES.get(k, "#484F58")) for k, v in s["languages"][:3]]
        used = sum(v for _, v in s["languages"][:3])
        if tot_b > used:
            langs.append(("Other", round((tot_b - used) * 100.0 / tot_b, 1), "#30363D"))
        return {
            "total": s["total_contributions"],
            "current": s["current_streak"],
            "longest": s["longest_streak"],
            "active": s["active_days"],
            "repos": s["user"]["public_repos"],
            "own": s["user"]["own_repos"],
            "peak": tuple(s["peak_day"]),
            "last_30": [c for _, c in s["all_days"][-30:]],
            "langs": langs,
        }

    user = json.loads(fetch_text(f"https://api.github.com/users/{username}", use_auth=True))
    repos = json.loads(fetch_text(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner", use_auth=True))
    own = [r for r in repos if not r.get("fork")]

    lb = {}
    for r in own:
        try:
            for k, v in json.loads(fetch_text(r["languages_url"], use_auth=True)).items():
                lb[k] = lb.get(k, 0) + v
        except Exception:
            p = r.get("language")
            if p:
                lb[p] = lb.get(p, 0) + max(1, r.get("size", 1) * 100)

    tot_b = sum(lb.values()) or 1
    sl = sorted(lb.items(), key=lambda x: -x[1])
    langs = [(k, round(v * 100.0 / tot_b, 1), LANG_SHADES.get(k, "#484F58")) for k, v in sl[:3]]
    used = sum(v for _, v in sl[:3])
    if tot_b > used:
        langs.append(("Other", round((tot_b - used) * 100.0 / tot_b, 1), "#30363D"))

    html = fetch_text(f"https://github.com/users/{username}/contributions", use_auth=False)
    id_to_dt = dict(re.findall(r'id="(contribution-day-component-[^"]+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html))
    if not id_to_dt:
        id_to_dt = {m[1]: m[0] for m in re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-[^"]+)"', html)}
    days = {dt: 0 for dt in id_to_dt.values()}
    for cid, txt in re.findall(r'for="(contribution-day-component-[^"]+)"[^>]*>([^<]+)</tool-tip>', html):
        dt = id_to_dt.get(cid)
        if dt:
            m = re.search(r"(\d+)\s+contribution", txt)
            days[dt] = int(m.group(1)) if m else 0
    sdays = sorted(days.items())

    longest, cur = 0, 0
    for _, c in sdays:
        if c > 0:
            cur += 1
            longest = max(longest, cur)
        else:
            cur = 0
    scur = 0
    if sdays:
        idx = len(sdays) - 1
        if sdays[idx][1] == 0 and idx > 0 and sdays[idx - 1][1] > 0:
            idx -= 1
        while idx >= 0 and sdays[idx][1] > 0:
            scur += 1
            idx -= 1

    peak = max(sdays, key=lambda x: x[1]) if sdays else ("", 0)
    return {
        "total": sum(c for _, c in sdays),
        "current": scur,
        "longest": longest,
        "active": sum(1 for _, c in sdays if c > 0),
        "repos": user.get("public_repos", len(repos)),
        "own": len(own),
        "peak": peak,
        "last_30": [c for _, c in sdays[-30:]],
        "langs": langs,
    }


def render_svg(d):
    W, H = 1120, 176
    utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")

    # 30-day sharp oscilloscope waveform (center panel x=460..760, y=64..132)
    vals = d["last_30"] or [0] * 30
    mv = max(max(vals), 4)
    ox, oy, ow, oh = 466, 68, 286, 56
    pts = [(ox + (i / max(1, len(vals) - 1)) * ow, oy + oh - (v / float(mv)) * (oh - 6)) for i, v in enumerate(vals)]
    d_line = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    d_area = d_line + f" L {pts[-1][0]:.1f} {oy + oh:.1f} L {pts[0][0]:.1f} {oy + oh:.1f} Z"

    # Right panel language distribution (x=792..1090)
    bx, bw = 796, 294
    segs, leg = [], []
    cx = bx
    for i, (name, pct, col) in enumerate(d["langs"]):
        sw = max(2.5, bw * (pct / 100.0))
        if cx + sw > bx + bw:
            sw = max(0.0, bx + bw - cx)
        if sw > 0.5:
            segs.append(f'<rect x="{cx:.1f}" y="76" width="{sw:.1f}" height="5" fill="{col}"/>')
        cx += sw
        row_y = 104 + (i // 2) * 24
        col_x = bx + (i % 2) * 150
        short = "Jupyter" if name == "Jupyter Notebook" else name
        leg.append(
            f'<rect x="{col_x}" y="{row_y - 7}" width="7" height="7" fill="{col}"/>'
            f'<text x="{col_x + 14}" y="{row_y}" class="ln">{escape(short)}</text>'
            f'<text x="{col_x + 132}" y="{row_y}" text-anchor="end" class="lp">{pct:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none">
  <defs>
    <linearGradient id="osc-g" x1="0" y1="68" x2="0" y2="124" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00E5FF" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#00E5FF" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="scan-g" x1="0" y1="0" x2="140" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#00E5FF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#00E5FF" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#00E5FF" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <style>
    .hdr  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; letter-spacing: 2px; fill: #8B949E; }}
    .num  {{ font-family: 'Inter', 'Segoe UI', -apple-system, sans-serif; font-size: 32px; font-weight: 800; letter-spacing: -1px; fill: #F0F6FC; }}
    .ice  {{ fill: #00E5FF; }}
    .lbl  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9.5px; letter-spacing: 1.4px; fill: #7D8590; }}
    .sub  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; fill: #C9D1D9; }}
    .ln   {{ font-family: 'Inter', 'Segoe UI', sans-serif; font-size: 11.5px; font-weight: 600; fill: #C9D1D9; }}
    .lp   {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10.5px; fill: #7D8590; }}
    .scan {{ animation: sc 5.5s cubic-bezier(0.4, 0, 0.2, 1) infinite; }}
    @keyframes sc {{ 0% {{ transform: translateX(-160px); }} 100% {{ transform: translateX(1140px); }} }}
    .dot  {{ animation: dp 2.2s ease-in-out infinite; }}
    @keyframes dp {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
  </style>

  <rect width="{W}" height="{H}" fill="#0D1117"/>

  <!-- Precision Corner Reticles & Top Hairline with Animated Optical Scan Sweep -->
  <line x1="22" y1="14" x2="1098" y2="14" stroke="#21262D" stroke-width="1"/>
  <rect x="0" y="13.5" width="140" height="1.5" fill="url(#scan-g)" class="scan"/>
  <line x1="22" y1="164" x2="1098" y2="164" stroke="#21262D" stroke-width="1"/>

  <circle cx="30" cy="32" r="3" fill="#00E5FF" class="dot"/>
  <text x="42" y="35.5" class="hdr">TELEMETRY // GITHUB ENGINE</text>
  <text x="1096" y="35.5" text-anchor="end" class="hdr">AUTO-SYNC · {utc} UTC</text>

  <!-- KPI BLOCK 1: TOTAL COMMITS -->
  <text x="28" y="92" class="num">{d['total']}</text>
  <text x="28" y="112" class="lbl">COMMITS (365D)</text>
  <text x="28" y="132" class="sub">{d['active']} active days</text>

  <line x1="176" y1="58" x2="176" y2="142" stroke="#21262D"/>

  <!-- KPI BLOCK 2: STREAK -->
  <text x="198" y="92" class="num ice">{d['current']}d</text>
  <text x="198" y="112" class="lbl">ACTIVE STREAK</text>
  <text x="198" y="132" class="sub">{d['longest']}d best · {d['peak'][1]}/day peak</text>

  <line x1="342" y1="58" x2="342" y2="142" stroke="#21262D"/>

  <!-- KPI BLOCK 3: REPOSITORIES -->
  <text x="364" y="92" class="num">{d['repos']}</text>
  <text x="364" y="112" class="lbl">REPOSITORIES</text>
  <text x="364" y="132" class="sub">{d['own']} original builds</text>

  <line x1="444" y1="58" x2="444" y2="142" stroke="#21262D"/>

  <!-- BLOCK 4: 30-DAY OSCILLOSCOPE -->
  <text x="466" y="60" class="lbl">30-DAY VELOCITY OSCILLOSCOPE</text>
  <text x="752" y="60" text-anchor="end" class="lbl" fill="#00E5FF">{sum(vals)} COMMITS</text>
  <line x1="466" y1="96" x2="752" y2="96" stroke="#161B22" stroke-dasharray="2 3"/>
  <line x1="466" y1="124" x2="752" y2="124" stroke="#21262D"/>
  <path d="{d_area}" fill="url(#osc-g)"/>
  <path d="{d_line}" stroke="#00E5FF" stroke-width="1.6" fill="none"/>
  <circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="3.2" fill="#00E5FF" class="dot"/>

  <line x1="774" y1="58" x2="774" y2="142" stroke="#21262D"/>

  <!-- BLOCK 5: LANGUAGE DISTRIBUTION -->
  <text x="796" y="60" class="lbl">LANGUAGE DISTRIBUTION</text>
  <rect x="796" y="76" width="294" height="5" fill="#161B22"/>
  {"".join(segs)}
  {"".join(leg)}
</svg>
"""


def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    cache = os.environ.get("TELEMETRY_CACHE_JSON", "")
    data = collect_metrics(USERNAME, cache_json=cache or None)
    svg = render_svg(data)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} ({len(svg):,} bytes) | commits={data['total']} streak={data['current']}")


if __name__ == "__main__":
    main()
