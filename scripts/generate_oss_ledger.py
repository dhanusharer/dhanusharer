#!/usr/bin/env python3
"""
MIDNIGHT BENGALURU STUDIO — Auto-Updating Mechanical Split-Flap Open Source Ledger SVG.
Zero external dependencies. Queries live upstream PRs & renders a tactile Solari-style
split-flap departure board harmoniously styled for #0D1117 + Amber/Sakura/Cyan.
"""

import os
import json
import datetime
import urllib.request
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "dhanusharer")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(REPO_ROOT, "assets", "oss-ledger.svg")

TRACKED_PRS = [
    ("KESTRA-IO/KESTRA",   "kestra-io/kestra",   18816, "CORE · PURGEMETRICS TASK & BULK METRIC PURGING"),
    ("KESTRA-IO/KESTRA",   "kestra-io/kestra",   22999, "FLOWS · UNIT TESTS FOR BLOCK SELECTION & OPS"),
    ("FOSSASIA/VOXBENTO",  "fossasia/voxbento",  1418,  "AUTH · RETURN 400 ON NON-STRING JSON FIELDS"),
    ("APACHE/AIRFLOW",     "apache/airflow",     75214, "DATABRICKS · DEFERRABLE SQL SENSOR POLLING"),
    ("APACHE/BEAM",        "apache/beam",        40768, "DATAFRAMES · PANDAS 3+ COMPATIBILITY SUPPORT"),
    ("KESTRA-IO/KESTRA",   "kestra-io/kestra",   23286, "CORE · PURGE OUTPUTS & CHECKPOINTS ON DELETE"),
    ("FOSSASIA/VOXBENTO",  "fossasia/voxbento",  1536,  "BOOTH · LIVE COORDINATOR NOTICES & ALERTS"),
]


def fetch_json(url):
    headers = {"User-Agent": "studio-oss-splitflap"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def collect_live_oss(username):
    prs = fetch_json(f"https://api.github.com/search/issues?q=author:{username}+type:pr&per_page=100")
    issues = fetch_json(f"https://api.github.com/search/issues?q=author:{username}+type:issue&per_page=100")

    pr_status = {}
    merged_cnt = 0
    open_cnt = 0
    repos = set()

    for it in prs.get("items", []):
        repo = it["repository_url"].split("/repos/")[-1]
        if repo.lower().startswith(f"{username.lower()}/"):
            continue
        repos.add(repo)
        is_m = bool(it.get("pull_request", {}).get("merged_at"))
        is_o = it.get("state") == "open"
        if is_m:
            merged_cnt += 1
            pr_status[(repo.lower(), it["number"])] = "MERGED"
        elif is_o:
            open_cnt += 1
            pr_status[(repo.lower(), it["number"])] = "IN REVIEW"
        else:
            pr_status[(repo.lower(), it["number"])] = "CLOSED"

    issue_cnt = sum(
        1 for it in issues.get("items", [])
        if not it["repository_url"].split("/repos/")[-1].lower().startswith(f"{username.lower()}/")
    )
    for it in issues.get("items", []):
        r = it["repository_url"].split("/repos/")[-1]
        if not r.lower().startswith(f"{username.lower()}/"):
            repos.add(r)

    rows = []
    for disp_repo, raw_repo, num, desc in TRACKED_PRS:
        st = pr_status.get((raw_repo.lower(), num), "OPEN")
        rows.append((disp_repo, f"#{num}", desc, st))

    return {
        "merged": merged_cnt,
        "open": open_cnt,
        "issues": issue_cnt,
        "repos": len(repos),
        "rows": rows,
    }


def render_split_flap(data):
    W, H = 960, 356
    updated_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")

    row_svgs = []
    y0 = 96
    row_h = 32
    for i, (repo, pr_num, desc, st) in enumerate(data["rows"]):
        y = y0 + i * row_h
        is_m = st == "MERGED"
        st_bg = "#2A1221" if is_m else "#0D242C"
        st_bd = "#F472B6" if is_m else "#22D3EE"
        st_fg = "#FDA4AF" if is_m else "#67E8F9"
        dot_c = "#F472B6" if is_m else "#F59E0B"

        # Mechanical split-flap horizontal hinge line running through each tile row!
        row_svgs.append(f"""
        <g transform="translate(0, {y})">
          <!-- Tactile Split-Flap Tile Strip -->
          <rect x="24" y="0" width="186" height="24" rx="4" fill="#131820" stroke="#222936" stroke-width="0.9"/>
          <line x1="25" y1="12" x2="209" y2="12" stroke="#090C11" stroke-width="1"/>
          <circle cx="35" cy="12" r="2.6" fill="{dot_c}"/>
          <text x="45" y="15.5" class="flap-r">{repo}</text>

          <rect x="218" y="0" width="70" height="24" rx="4" fill="#131820" stroke="#222936" stroke-width="0.9"/>
          <line x1="219" y1="12" x2="287" y2="12" stroke="#090C11" stroke-width="1"/>
          <text x="253" y="15.5" text-anchor="middle" class="flap-n">{pr_num}</text>

          <rect x="296" y="0" width="526" height="24" rx="4" fill="#11161E" stroke="#1E2532" stroke-width="0.9"/>
          <line x1="297" y1="12" x2="821" y2="12" stroke="#090C11" stroke-width="1" opacity="0.7"/>
          <text x="308" y="15.5" class="flap-d">{escape(desc)}</text>

          <rect x="830" y="0" width="106" height="24" rx="4" fill="{st_bg}" stroke="{st_bd}" stroke-opacity="0.75" stroke-width="1"/>
          <line x1="831" y1="12" x2="935" y2="12" stroke="#090C11" stroke-width="0.9" opacity="0.45"/>
          <text x="883" y="15.5" text-anchor="middle" class="flap-s" fill="{st_fg}">{st}</text>
        </g>
        """)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none">
  <style>
    .kicker {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; font-weight: 700; fill: #F59E0B; letter-spacing: 2px; }}
    .title  {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 20px; font-weight: 700; fill: #F3F4F6; }}
    .kpi    {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; font-weight: 700; fill: #9CA3AF; }}
    .hdr    {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9px; font-weight: 700; fill: #6B7280; letter-spacing: 1.4px; }}
    .flap-r {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10.5px; font-weight: 700; fill: #F3F4F6; letter-spacing: 0.4px; }}
    .flap-n {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10.5px; font-weight: 700; fill: #F59E0B; }}
    .flap-d {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10.2px; fill: #CBD5E1; letter-spacing: 0.3px; }}
    .flap-s {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9.8px; font-weight: 700; letter-spacing: 1px; }}
    .foot   {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9.5px; fill: #6B7280; letter-spacing: 0.5px; }}
    .pulse  {{ animation: p 2.4s ease-in-out infinite; }}
    @keyframes p {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
  </style>

  <!-- Seamless GitHub Dark Canvas -->
  <rect width="{W}" height="{H}" fill="#0D1117"/>

  <!-- Editorial Header Bar (No outer clutter box!) -->
  <circle cx="29" cy="24" r="3" fill="#F472B6" class="pulse"/>
  <text x="40" y="28" class="kicker">OPEN SOURCE DISPATCH BOARD  //  LIVE SYNC {updated_utc}</text>
  <text x="24" y="54" class="title">Upstream Pull Requests &amp; Engineering Fixes</text>

  <!-- Right-Aligned Summary Counters -->
  <text x="936" y="48" text-anchor="end" class="kpi">
    <tspan fill="#F472B6">{data['merged']} MERGED</tspan>   ·   <tspan fill="#22D3EE">{data['open']} IN REVIEW</tspan>   ·   <tspan fill="#F59E0B">{data['issues']} ISSUES</tspan>   ·   <tspan fill="#34D399">{data['repos']}+ UPSTREAM REPOS</tspan>
  </text>

  <line x1="24" y1="68" x2="936" y2="68" stroke="#21262D" stroke-width="1"/>

  <!-- Split-Flap Column Headers -->
  <text x="30" y="86" class="hdr">REPOSITORY</text>
  <text x="253" y="86" text-anchor="middle" class="hdr">PR ID</text>
  <text x="308" y="86" class="hdr">ENGINEERING SCOPE</text>
  <text x="883" y="86" text-anchor="middle" class="hdr">STATUS</text>

  {"".join(row_svgs)}

  <!-- Minimalist Footer Attribution -->
  <line x1="24" y1="328" x2="936" y2="328" stroke="#21262D" stroke-width="1"/>
  <text x="24" y="346" class="foot">ALSO CONTRIBUTED TO:  <tspan fill="#9CA3AF">python/mypy  ·  python/cpython  ·  calcom/cal.diy</tspan></text>
  <text x="936" y="346" text-anchor="end" class="foot">AUTHORED:  <tspan fill="#F59E0B">dhanusharer/git-contribution-guide</tspan></text>
</svg>
"""


def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    data = collect_live_oss(USERNAME)
    svg = render_split_flap(data)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} ({len(svg):,} bytes) | merged={data['merged']} open={data['open']} issues={data['issues']}")


if __name__ == "__main__":
    main()
