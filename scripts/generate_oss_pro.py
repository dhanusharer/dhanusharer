#!/usr/bin/env python3
"""
OBSIDIAN ENGINE — Industrial Broadcast Open Source PR Ledger SVG.
Zero external dependencies. Queries live GitHub Search API every 12h via GitHub Actions.
"""

import os
import json
import datetime
import urllib.request
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "dhanusharer")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(REPO_ROOT, "assets", "oss-pro.svg")

TRACKED = [
    ("kestra-io/kestra",   18816, "feat(core): PurgeMetrics task and bulk metric purging"),
    ("kestra-io/kestra",   23286, "fix(core): purge outputs, checkpoints & searchable data on execution delete"),
    ("kestra-io/kestra",   22999, "test(flows): unit tests for useBlockSelection & path helpers (#22831)"),
    ("kestra-io/kestra",   18216, "fix(ui): preserve plugin docs on refresh & Copilot spacing (#17989)"),
    ("fossasia/voxbento",  1418,  "fix(auth): return HTTP 400 on non-string JSON fields in auth API"),
    ("apache/beam",        40768, "feat(dataframes): support pandas 3+ across DataFrames API"),
    ("fossasia/voxbento",  1536,  "feat(booth): live coordinator notices & interpreter signal alerts"),
    ("apache/airflow",     74515, "docs(core): remove obsolete heartbeat timeout reproduction section"),
]


def fetch_json(url):
    headers = {"User-Agent": "obsidian-engine-oss"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def collect(username):
    prs = fetch_json(f"https://api.github.com/search/issues?q=author:{username}+type:pr&per_page=100")
    issues = fetch_json(f"https://api.github.com/search/issues?q=author:{username}+type:issue&per_page=100")

    status_map = {}
    merged, open_cnt = 0, 0
    repos = set()
    for it in prs.get("items", []):
        repo = it["repository_url"].split("/repos/")[-1]
        if repo.lower().startswith(f"{username.lower()}/"):
            continue
        repos.add(repo)
        is_m = bool(it.get("pull_request", {}).get("merged_at"))
        is_o = it.get("state") == "open"
        if is_m:
            merged += 1
            status_map[(repo.lower(), it["number"])] = "MERGED"
        elif is_o:
            open_cnt += 1
            status_map[(repo.lower(), it["number"])] = "IN REVIEW"
        else:
            status_map[(repo.lower(), it["number"])] = "CLOSED"

    iss_cnt = 0
    for it in issues.get("items", []):
        repo = it["repository_url"].split("/repos/")[-1]
        if not repo.lower().startswith(f"{username.lower()}/"):
            iss_cnt += 1
            repos.add(repo)

    rows = []
    for repo, num, desc in TRACKED:
        st = status_map.get((repo.lower(), num), "IN REVIEW")
        rows.append((repo, f"#{num}", desc, st))

    return {"merged": merged, "open": open_cnt, "issues": iss_cnt, "repos": len(repos), "rows": rows}


def render_svg(d):
    W, H = 1120, 344
    utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")

    rows_svg = []
    y0 = 96
    rh = 27
    for i, (repo, num, desc, st) in enumerate(d["rows"]):
        y = y0 + i * rh
        is_m = st == "MERGED"
        bg_row = "#11161E" if i % 2 == 0 else "#0D1117"
        pill_fg = "#0D1117" if is_m else "#00E5FF"
        pill_bg = "#E6EDF3" if is_m else "#0A1C24"
        pill_bd = "#E6EDF3" if is_m else "#00E5FF"
        rows_svg.append(f"""
        <rect x="22" y="{y - 16}" width="1076" height="24" fill="{bg_row}"/>
        <text x="34" y="{y}" class="rp">{escape(repo)}</text>
        <text x="248" y="{y}" class="nm">{num}</text>
        <text x="328" y="{y}" class="ds">{escape(desc)}</text>
        <rect x="996" y="{y - 12.5}" width="90" height="17" rx="2" fill="{pill_bg}" stroke="{pill_bd}" stroke-opacity="0.7" stroke-width="0.9"/>
        <text x="1041" y="{y - 0.5}" text-anchor="middle" class="st" fill="{pill_fg}">{st}</text>
        """)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none">
  <style>
    .hdr {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; letter-spacing: 2px; fill: #8B949E; }}
    .kpi {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; font-weight: 700; fill: #C9D1D9; letter-spacing: 0.8px; }}
    .col {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9px; letter-spacing: 1.6px; fill: #6E7681; }}
    .rp  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11.5px; font-weight: 700; fill: #F0F6FC; }}
    .nm  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11.5px; fill: #00E5FF; }}
    .ds  {{ font-family: 'Inter', 'Segoe UI', -apple-system, sans-serif; font-size: 12px; fill: #C9D1D9; }}
    .st  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9px; font-weight: 700; letter-spacing: 1.1px; }}
    .ft  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; fill: #7D8590; letter-spacing: 0.6px; }}
    .dot {{ animation: dp 2.2s ease-in-out infinite; }}
    @keyframes dp {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
  </style>

  <rect width="{W}" height="{H}" fill="#0D1117"/>
  <line x1="22" y1="14" x2="1098" y2="14" stroke="#21262D"/>
  <line x1="22" y1="332" x2="1098" y2="332" stroke="#21262D"/>

  <circle cx="30" cy="34" r="3" fill="#00E5FF" class="dot"/>
  <text x="42" y="37.5" class="hdr">UPSTREAM OPEN SOURCE // VERIFIED PULL REQUEST LEDGER</text>
  <text x="1096" y="37.5" text-anchor="end" class="kpi">
    <tspan fill="#F0F6FC">{d['merged']} MERGED</tspan>  ·  <tspan fill="#00E5FF">{d['open']} IN REVIEW</tspan>  ·  <tspan fill="#8B949E">{d['issues']} ISSUES  ·  {d['repos']}+ REPOS</tspan>
  </text>

  <line x1="22" y1="54" x2="1098" y2="54" stroke="#21262D"/>
  <text x="34" y="72" class="col">UPSTREAM REPOSITORY</text>
  <text x="248" y="72" class="col">PR</text>
  <text x="328" y="72" class="col">ENGINEERING CHANGE</text>
  <text x="1041" y="72" text-anchor="middle" class="col">STATE</text>

  {"".join(rows_svg)}

  <line x1="22" y1="304" x2="1098" y2="304" stroke="#21262D"/>
  <text x="28" y="322" class="ft">ADDITIONAL UPSTREAM ACTIVITY: <tspan fill="#C9D1D9">python/mypy · python/cpython · calcom/cal.diy</tspan></text>
  <text x="1096" y="322" text-anchor="end" class="ft">SYNCED {utc} UTC</text>
</svg>
"""


def main():
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    data = collect(USERNAME)
    svg = render_svg(data)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Generated {OUT_PATH} ({len(svg):,} bytes) | merged={data['merged']} open={data['open']} issues={data['issues']}")


if __name__ == "__main__":
    main()
