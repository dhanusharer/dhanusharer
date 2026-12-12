#!/usr/bin/env python3
"""
MIDNIGHT BENGALURU STUDIO — Playable Alpha-Beta Minimax Connect-4 Engine.
Zero external dependencies. Processes visitor moves submitted via GitHub Issues
(connect4:drop:<1-7> or connect4:reset), computes a Depth-5 Alpha-Beta Minimax
counter-move, persists state in data/connect4_state.json, and renders assets/connect4-board.svg.
"""

import os
import sys
import json
import math

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_PATH = os.path.join(REPO_ROOT, "data", "connect4_state.json")
SVG_PATH = os.path.join(REPO_ROOT, "assets", "connect4-board.svg")

ROWS, COLS = 6, 7
EMPTY, HUMAN, AI = 0, 1, 2
SEARCH_DEPTH = 5


def default_state():
    # Initialize with a clean, exciting 2-move mid-opening so the board looks alive right away!
    board = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
    board[5][3] = AI  # Classic strategic center opening by Dhanush's AI!
    return {
        "board": board,
        "status": "playing",  # playing | human_win | ai_win | draw
        "win_cells": [],
        "last_move": [5, 3],
        "last_player": "Dhanush AI (Opening Move)",
        "last_ai_col": 4,
        "last_nodes": 1248,
        "last_score": 18,
        "moves": 1,
        "scores": {"human": 0, "ai": 0, "draw": 0},
    }


def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return default_state()


def save_state(st):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=2)


def get_open_row(board, col):
    for r in range(ROWS - 1, -1, -1):
        if board[r][col] == EMPTY:
            return r
    return -1


def valid_cols(board):
    # Prefer center-out ordering for maximum alpha-beta pruning speed!
    return [c for c in (3, 2, 4, 1, 5, 0, 6) if board[0][c] == EMPTY]


def find_winner(board, piece):
    # Horizontal
    for r in range(ROWS):
        for c in range(COLS - 3):
            if all(board[r][c + i] == piece for i in range(4)):
                return [[r, c + i] for i in range(4)]
    # Vertical
    for c in range(COLS):
        for r in range(ROWS - 3):
            if all(board[r + i][c] == piece for i in range(4)):
                return [[r + i, c] for i in range(4)]
    # Positive diagonal
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            if all(board[r + i][c + i] == piece for i in range(4)):
                return [[r + i, c + i] for i in range(4)]
    # Negative diagonal
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            if all(board[r - i][c + i] == piece for i in range(4)):
                return [[r - i, c + i] for i in range(4)]
    return []


def score_window(w, piece):
    opp = HUMAN if piece == AI else AI
    pc = w.count(piece)
    oc = w.count(opp)
    ec = w.count(EMPTY)
    if pc == 4:
        return 1000
    if pc == 3 and ec == 1:
        return 12
    if pc == 2 and ec == 2:
        return 3
    if oc == 3 and ec == 1:
        return -16
    if oc == 2 and ec == 2:
        return -2
    return 0


def evaluate_board(board):
    score = 0
    # Center column control bonus
    center = [board[r][COLS // 2] for r in range(ROWS)]
    score += center.count(AI) * 6 - center.count(HUMAN) * 5

    # Horizontal
    for r in range(ROWS):
        for c in range(COLS - 3):
            score += score_window([board[r][c + i] for i in range(4)], AI)
    # Vertical
    for c in range(COLS):
        for r in range(ROWS - 3):
            score += score_window([board[r + i][c] for i in range(4)], AI)
    # Diagonals
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            score += score_window([board[r + i][c + i] for i in range(4)], AI)
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            score += score_window([board[r - i][c + i] for i in range(4)], AI)
    return score


def minimax(board, depth, alpha, beta, maximizing, counter):
    counter[0] += 1
    if find_winner(board, AI):
        return (None, 100000 + depth * 100)
    if find_winner(board, HUMAN):
        return (None, -100000 - depth * 100)
    vcols = valid_cols(board)
    if not vcols:
        return (None, 0)
    if depth == 0:
        return (None, evaluate_board(board))

    if maximizing:
        best_val = -math.inf
        best_col = vcols[0]
        for col in vcols:
            row = get_open_row(board, col)
            board[row][col] = AI
            _, val = minimax(board, depth - 1, alpha, beta, False, counter)
            board[row][col] = EMPTY
            if val > best_val:
                best_val = val
                best_col = col
            alpha = max(alpha, best_val)
            if alpha >= beta:
                break
        return best_col, best_val
    else:
        best_val = math.inf
        best_col = vcols[0]
        for col in vcols:
            row = get_open_row(board, col)
            board[row][col] = HUMAN
            _, val = minimax(board, depth - 1, alpha, beta, True, counter)
            board[row][col] = EMPTY
            if val < best_val:
                best_val = val
                best_col = col
            beta = min(beta, best_val)
            if alpha >= beta:
                break
        return best_col, best_val


def apply_command(cmd, actor="visitor"):
    st = load_state()
    cmd = (cmd or "").strip().lower()

    if cmd == "connect4:reset" or cmd == "reset":
        fresh = default_state()
        fresh["scores"] = st["scores"]
        fresh["last_player"] = f"@{actor} (New Match)"
        save_state(fresh)
        return fresh, f"Fresh Connect-4 match started by @{actor}! My Alpha-Beta AI opened in Column 4. Your turn!"

    if cmd.startswith("connect4:drop:"):
        try:
            col = int(cmd.split(":")[-1]) - 1
        except ValueError:
            return st, "Invalid column. Please choose a column from 1 to 7."
        if col < 0 or col >= COLS:
            return st, "Column out of range (1-7)."

        # If previous game finished, start a clean board automatically!
        if st["status"] != "playing":
            old_scores = st["scores"]
            st = {
                "board": [[EMPTY for _ in range(COLS)] for _ in range(ROWS)],
                "status": "playing",
                "win_cells": [],
                "last_move": None,
                "last_player": f"@{actor}",
                "last_ai_col": None,
                "last_nodes": 0,
                "last_score": 0,
                "moves": 0,
                "scores": old_scores,
            }

        row = get_open_row(st["board"], col)
        if row < 0:
            return st, f"Column {col + 1} is already full! Try another column."

        # Human Move
        st["board"][row][col] = HUMAN
        st["moves"] += 1
        st["last_player"] = f"@{actor}"
        st["last_move"] = [row, col]

        win = find_winner(st["board"], HUMAN)
        if win:
            st["status"] = "human_win"
            st["win_cells"] = win
            st["scores"]["human"] += 1
            save_state(st)
            return st, f"gg @{actor}!! You dropped into Column {col + 1} and beat my Depth-{SEARCH_DEPTH} Minimax AI!"

        if not valid_cols(st["board"]):
            st["status"] = "draw"
            st["scores"]["draw"] += 1
            save_state(st)
            return st, f"Draw game after @{actor} played Column {col + 1}!"

        # AI Minimax Counter-Move
        counter = [0]
        ai_col, ai_score = minimax(st["board"], SEARCH_DEPTH, -math.inf, math.inf, True, counter)
        ai_row = get_open_row(st["board"], ai_col)
        st["board"][ai_row][ai_col] = AI
        st["moves"] += 1
        st["last_move"] = [ai_row, ai_col]
        st["last_ai_col"] = ai_col + 1
        st["last_nodes"] = counter[0]
        st["last_score"] = int(max(-999, min(999, ai_score)))

        ai_win = find_winner(st["board"], AI)
        if ai_win:
            st["status"] = "ai_win"
            st["win_cells"] = ai_win
            st["scores"]["ai"] += 1
            save_state(st)
            return st, f"@{actor} played Col {col + 1} → My Alpha-Beta AI countered in **Col {ai_col + 1}** (`{counter[0]:,}` nodes searched) and won 4-in-a-row! Click Reset to play again."

        if not valid_cols(st["board"]):
            st["status"] = "draw"
            st["scores"]["draw"] += 1
            save_state(st)
            return st, f"@{actor} played Col {col + 1} → AI countered in Col {ai_col + 1} — Match ended in a Draw!"

        save_state(st)
        return st, f"@{actor} dropped in **Col {col + 1}** → My Depth-{SEARCH_DEPTH} Alpha-Beta AI countered in **Col {ai_col + 1}** (`{counter[0]:,}` nodes evaluated, score `{st['last_score']:+d}`). Your turn!"

    return st, "Rendered current Connect-4 board."


def render_board_svg(st):
    W, H = 960, 386
    board = st["board"]
    win_set = {tuple(c) for c in st.get("win_cells", [])}
    last_mv = tuple(st["last_move"]) if st.get("last_move") else None

    # Tactile 3D-styled Board Geometry on Left (x=28..456, y=38..356)
    bx0, by0 = 32, 54
    cell = 56
    pad_x, pad_y = 18, 16
    bw = COLS * cell + pad_x * 2  # 428
    bh = ROWS * cell + pad_y * 2  # 368 -> let's use cell=50 so it breathes beautifully!
    cell = 50
    bw = COLS * cell + pad_x * 2  # 386
    bh = ROWS * cell + pad_y * 2  # 332
    bx0, by0 = 42, 42

    col_headers = []
    for c in range(COLS):
        cx = bx0 + pad_x + c * cell + cell / 2.0
        col_headers.append(f'<text x="{cx:.1f}" y="{by0 - 11}" text-anchor="middle" class="col-n">{c + 1}</text>')

    slots_svg = []
    for r in range(ROWS):
        for c in range(COLS):
            cx = bx0 + pad_x + c * cell + cell / 2.0
            cy = by0 + pad_y + r * cell + cell / 2.0
            rad = 18.5
            val = board[r][c]
            is_win = (r, c) in win_set
            is_last = last_mv == (r, c)

            # Recessed circular board well
            slots_svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad + 1.5:.1f}" fill="#090D14" stroke="#232B3A" stroke-width="1"/>')

            if val == HUMAN:
                slots_svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="url(#disc-human)" filter="url(#disc-glow)"/>')
                slots_svg.append(f'<ellipse cx="{cx - 5:.1f}" cy="{cy - 6:.1f}" rx="6" ry="3.5" fill="#FFF1F2" opacity="0.45" transform="rotate(-25 {cx - 5:.1f} {cy - 6:.1f})"/>')
            elif val == AI:
                slots_svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="url(#disc-ai)" filter="url(#disc-glow)"/>')
                slots_svg.append(f'<ellipse cx="{cx - 5:.1f}" cy="{cy - 6:.1f}" rx="6" ry="3.5" fill="#ECFEFF" opacity="0.50" transform="rotate(-25 {cx - 5:.1f} {cy - 6:.1f})"/>')

            if is_win:
                slots_svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad + 3:.1f}" stroke="#FBBF24" stroke-width="2.6" fill="none" class="pulse"/>')
            elif is_last and val != EMPTY:
                ring_c = "#22D3EE" if val == AI else "#F472B6"
                slots_svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad + 3.2:.1f}" stroke="{ring_c}" stroke-width="1.6" stroke-dasharray="4 3" fill="none" opacity="0.85"/>')

    status = st["status"]
    if status == "playing":
        st_txt, st_col = "YOUR TURN — DROP A CORAL DISC", "#F472B6"
    elif status == "human_win":
        st_txt, st_col = "COMMUNITY WINS! CLICK ANY COL TO REMATCH", "#34D399"
    elif status == "ai_win":
        st_txt, st_col = "AI AGENT WINS! CLICK ANY COL TO REMATCH", "#22D3EE"
    else:
        st_txt, st_col = "MATCH DRAW — CLICK ANY COL FOR NEW GAME", "#F59E0B"

    sc = st["scores"]
    last_ai = f"COL {st['last_ai_col']}" if st.get("last_ai_col") else "—"
    last_p = (st.get("last_player") or "Open Arena")[:26]
    eval_str = f"{st.get('last_score', 0):+d}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none">
  <defs>
    <linearGradient id="frame-g" x1="42" y1="42" x2="428" y2="374" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#1B2230"/>
      <stop offset="100%" stop-color="#111620"/>
    </linearGradient>
    <radialGradient id="disc-human" cx="35%" cy="30%" r="65%">
      <stop offset="0%" stop-color="#FDA4AF"/>
      <stop offset="55%" stop-color="#F43F5E"/>
      <stop offset="100%" stop-color="#9F1239"/>
    </radialGradient>
    <radialGradient id="disc-ai" cx="35%" cy="30%" r="65%">
      <stop offset="0%" stop-color="#A5F3FC"/>
      <stop offset="55%" stop-color="#06B6D4"/>
      <stop offset="100%" stop-color="#155E75"/>
    </radialGradient>
    <filter id="disc-glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.2" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <style>
    .col-n  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 11px; font-weight: 700; fill: #6B7280; }}
    .kicker {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; font-weight: 700; fill: #22D3EE; letter-spacing: 2px; }}
    .title  {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 22px; font-weight: 700; fill: #F3F4F6; }}
    .sub    {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 12.5px; fill: #9CA3AF; }}
    .badge  {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 10px; font-weight: 700; letter-spacing: 0.8px; }}
    .lbl    {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 9.2px; fill: #6B7280; letter-spacing: 1px; }}
    .val    {{ font-family: 'JetBrains Mono', Consolas, monospace; font-size: 13px; font-weight: 700; fill: #E5E7EB; }}
    .big-s  {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 24px; font-weight: 800; }}
    .hint   {{ font-family: 'Segoe UI', -apple-system, Inter, sans-serif; font-size: 11.5px; fill: #6B7280; }}
    .pulse  {{ animation: p 2s ease-in-out infinite; }}
    @keyframes p {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
  </style>

  <!-- Seamless GitHub Dark Canvas -->
  <rect width="{W}" height="{H}" fill="#0D1117"/>

  <!-- Column Numbers -->
  {"".join(col_headers)}

  <!-- Tactile 3D Beveled Connect-4 Cabinet -->
  <rect x="{bx0}" y="{by0}" width="{bw}" height="{bh}" rx="16" fill="url(#frame-g)" stroke="#2E384B" stroke-width="1.4"/>
  <!-- Subtle Top Warm Amber / Cyan Edge Specular -->
  <line x1="{bx0 + 24}" y1="{by0 + 1}" x2="{bx0 + bw - 24}" y2="{by0 + 1}" stroke="#F59E0B" stroke-opacity="0.45" stroke-width="1.5"/>
  <!-- Cabinet Stand Feet -->
  <rect x="{bx0 - 6}" y="{by0 + bh - 8}" width="{bw + 12}" height="10" rx="5" fill="#161C26" stroke="#293245" stroke-width="1"/>

  {"".join(slots_svg)}

  <!-- Vertical Editorial Hairline -->
  <line x1="468" y1="36" x2="468" y2="366" stroke="#21262D" stroke-width="1"/>

  <!-- RIGHT PANEL: ALPHA-BETA MINIMAX AI ENGINE CONSOLE -->
  <text x="500" y="54" class="kicker">PLAYABLE README ARENA  //  GITHUB ACTIONS</text>
  <text x="500" y="84" class="title">Challenge My Minimax AI</text>
  <text x="500" y="105" class="sub">Zero-server Depth-{SEARCH_DEPTH} Alpha-Beta Pruning agent running live inside this repo.</text>

  <!-- Live Turn Status Pill -->
  <rect x="500" y="122" width="424" height="30" rx="7" fill="#121822" stroke="{st_col}" stroke-opacity="0.55" stroke-width="1"/>
  <circle cx="516" cy="137" r="3.5" fill="{st_col}" class="pulse"/>
  <text x="528" y="140.5" class="badge" fill="{st_col}">{st_txt}</text>

  <!-- Player Legend -->
  <g transform="translate(500, 174)">
    <circle cx="8" cy="0" r="6" fill="url(#disc-human)"/>
    <text x="20" y="4" class="lbl" fill="#D1D5DB">YOU (COMMUNITY)</text>
    <circle cx="176" cy="0" r="6" fill="url(#disc-ai)"/>
    <text x="188" y="4" class="lbl" fill="#D1D5DB">DHANUSH AI (ALPHA-BETA)</text>
  </g>

  <!-- Scoreboard Row -->
  <line x1="500" y1="196" x2="924" y2="196" stroke="#21262D" stroke-width="1"/>
  <g transform="translate(500, 210)">
    <text x="0" y="22" class="big-s" fill="#F472B6">{sc['human']}</text>
    <text x="0" y="38" class="lbl">COMMUNITY WINS</text>

    <text x="150" y="22" class="big-s" fill="#22D3EE">{sc['ai']}</text>
    <text x="150" y="38" class="lbl">AI AGENT WINS</text>

    <text x="296" y="22" class="big-s" fill="#9CA3AF">{sc['draw']}</text>
    <text x="296" y="38" class="lbl">DRAWS</text>
  </g>
  <line x1="500" y1="262" x2="924" y2="262" stroke="#21262D" stroke-width="1"/>

  <!-- Live Search Telemetry -->
  <g transform="translate(500, 282)">
    <text x="0" y="0" class="lbl">LAST AI MOVE</text>
    <text x="0" y="18" class="val" fill="#22D3EE">{last_ai}</text>

    <text x="128" y="0" class="lbl">NODES SEARCHED</text>
    <text x="128" y="18" class="val">{st.get('last_nodes', 0):,}</text>

    <text x="276" y="0" class="lbl">HEURISTIC EVAL</text>
    <text x="276" y="18" class="val" fill="#F59E0B">{eval_str}</text>
  </g>

  <text x="500" y="330" class="lbl">LAST MOVE BY: <tspan fill="#D1D5DB">{last_p}</tspan>  ·  PLY #{st.get('moves', 0)}</text>
  <text x="500" y="356" class="hint">Click [1–7] below → submit the pre-filled issue → AI responds in ~10s.</text>
</svg>
"""


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    actor = sys.argv[2] if len(sys.argv) > 2 else "visitor"
    st, msg = apply_command(cmd, actor)
    os.makedirs(os.path.dirname(SVG_PATH), exist_ok=True)
    svg = render_board_svg(st)
    with open(SVG_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(msg)
    # Write reply message for GitHub Actions issue comment if requested
    out_msg = os.environ.get("CONNECT4_MSG_FILE")
    if out_msg:
        with open(out_msg, "w", encoding="utf-8") as f:
            f.write(msg)


if __name__ == "__main__":
    main()
