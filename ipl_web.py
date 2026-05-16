"""
IPL 2026 Schedule & Results — Web View
Fetches live data from Cricbuzz and opens a styled HTML page in the browser.
"""

import re
import json
import webbrowser
import os
import requests
from datetime import datetime, timezone, timedelta

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

IPL_URL = "https://www.cricbuzz.com/cricket-series/9241/indian-premier-league-2026/matches"

TEAM_COLORS = {
    "SRH":  "#F26522", "RCB":  "#c8102e", "KKR":  "#3A225D",
    "MI":   "#004BA0", "CSK":  "#F5D300", "RR":   "#E91E8C",
    "GT":   "#1C4F9C", "PBKS": "#AA0000", "LSG":  "#00A3E0",
    "DC":   "#0078BC", "TBC":  "#666666",
}

TEAM_TEXT = {
    "CSK": "#000", "RR": "#fff", "GT": "#fff", "PBKS": "#fff",
    "LSG": "#fff", "DC": "#fff", "KKR": "#FFD700", "MI": "#fff",
    "SRH": "#fff", "RCB": "#FFD700", "TBC": "#fff",
}


def ms_to_ist(ms):
    dt = datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc) + timedelta(hours=5, minutes=30)
    return dt.strftime("%d %b %Y, %I:%M %p IST")


def format_score(score_dict):
    if not score_dict:
        return ""
    parts = []
    for key in ("team1Score", "team2Score"):
        inn = (score_dict.get(key) or {}).get("inngs1") or (score_dict.get(key) or {}).get("inngs2") or {}
        if inn:
            r, w, o = inn.get("runs", 0), inn.get("wickets", 0), inn.get("overs", 0)
            parts.append(f"{r} ({o})" if w == 10 else f"{r}/{w} ({o})")
    return "  &nbsp;|&nbsp;  ".join(parts)


def fetch_ipl_data():
    try:
        r = requests.get(IPL_URL, headers=HEADERS, timeout=15)
        r.raise_for_status()
    except requests.RequestException as e:
        print(f"Error: {e}")
        return None

    for block in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', r.text, re.DOTALL):
        try:
            decoded = json.loads(f'"{block}"')
        except Exception:
            decoded = block

        if '"matchDetailsMap"' not in decoded:
            continue

        idx = decoded.find('"matchDetails":')
        if idx == -1:
            continue
        start = decoded.index('[', idx)
        depth, end = 0, start
        for i, ch in enumerate(decoded[start:], start):
            if ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        try:
            return json.loads(decoded[start:end])
        except json.JSONDecodeError:
            continue
    return None


def team_badge(short, full):
    bg = TEAM_COLORS.get(short, "#555")
    fg = TEAM_TEXT.get(short, "#fff")
    return f'<span class="badge" style="background:{bg};color:{fg}">{short}</span> {full}'


def result_class(state, result):
    if state == "complete":
        if "rain" in result.lower() and "no result" in result.lower():
            return "no-result"
        return "completed"
    if state == "preview":
        return "live"
    return "upcoming"


def build_html(match_details):
    completed_cards = []
    upcoming_cards = []

    for day in match_details:
        dm = day.get("matchDetailsMap", {})
        for item in dm.get("match", []):
            info = item.get("matchInfo", {})
            score = item.get("matchScore", {})
            state = info.get("state", "").lower()
            desc = info.get("matchDesc", "")
            t1 = info.get("team1", {})
            t2 = info.get("team2", {})
            t1n, t1s = t1.get("teamName", "TBD"), t1.get("teamSName", "TBC")
            t2n, t2s = t2.get("teamName", "TBD"), t2.get("teamSName", "TBC")
            vi = info.get("venueInfo", {})
            venue = f"{vi.get('ground','')}, {vi.get('city','')}".strip(", ")
            date_str = ms_to_ist(info["startDate"]) if info.get("startDate") else ""
            status = info.get("status", "")
            score_str = format_score(score)
            rc = result_class(state, status)

            badge1 = team_badge(t1s, t1n)
            badge2 = team_badge(t2s, t2n)

            score_html = f'<div class="score">{score_str}</div>' if score_str else ""
            status_label = "Result" if state == "complete" else "Status"

            card = f"""
<div class="card {rc}">
  <div class="card-header">
    <span class="match-num">{desc}</span>
    <span class="tag tag-{rc}">{state.upper() if state != 'preview' else 'TODAY'}</span>
  </div>
  <div class="teams">
    <div class="team">{badge1}</div>
    <div class="vs">VS</div>
    <div class="team">{badge2}</div>
  </div>
  {score_html}
  <div class="meta">
    <span>&#128197; {date_str}</span>
    <span>&#127960; {venue}</span>
  </div>
  <div class="result-line">{status_label}: <strong>{status}</strong></div>
</div>"""

            if state == "complete":
                completed_cards.append(card)
            else:
                upcoming_cards.append(card)

    now = datetime.now().strftime("%d %b %Y, %I:%M %p")
    c_count = len(completed_cards)
    u_count = len(upcoming_cards)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>IPL 2026 Schedule & Results</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #0f0f1a; color: #eee; }}

  header {{
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    padding: 24px 32px;
    display: flex; align-items: center; justify-content: space-between;
    border-bottom: 3px solid #f5a623;
    box-shadow: 0 4px 20px rgba(0,0,0,0.5);
  }}
  header h1 {{ font-size: 2rem; color: #f5a623; letter-spacing: 1px; }}
  header .subtitle {{ color: #aaa; font-size: 0.85rem; margin-top: 4px; }}
  .updated {{ color: #666; font-size: 0.8rem; text-align: right; }}

  .tabs {{
    display: flex; gap: 0;
    background: #16213e;
    border-bottom: 2px solid #0f3460;
    padding: 0 32px;
    position: sticky; top: 0; z-index: 10;
  }}
  .tab {{
    padding: 14px 28px;
    cursor: pointer;
    font-weight: 600;
    font-size: 0.95rem;
    color: #888;
    border-bottom: 3px solid transparent;
    transition: all 0.2s;
    user-select: none;
  }}
  .tab:hover {{ color: #f5a623; }}
  .tab.active {{ color: #f5a623; border-bottom-color: #f5a623; }}
  .tab .count {{
    background: #0f3460; color: #f5a623;
    border-radius: 12px; padding: 2px 8px;
    font-size: 0.78rem; margin-left: 8px;
  }}

  .section {{ display: none; padding: 24px 32px; }}
  .section.active {{ display: block; }}

  .grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
    gap: 16px;
  }}

  .card {{
    background: #1a1a2e;
    border-radius: 12px;
    padding: 16px;
    border: 1px solid #2a2a4a;
    transition: transform 0.2s, box-shadow 0.2s;
  }}
  .card:hover {{ transform: translateY(-3px); box-shadow: 0 8px 24px rgba(0,0,0,0.4); }}
  .card.completed {{ border-left: 4px solid #27ae60; }}
  .card.upcoming  {{ border-left: 4px solid #3498db; }}
  .card.live      {{ border-left: 4px solid #e74c3c; animation: pulse 1.5s infinite; }}
  .card.no-result {{ border-left: 4px solid #888; }}

  @keyframes pulse {{
    0%, 100% {{ box-shadow: 0 0 0 0 rgba(231,76,60,0.4); }}
    50% {{ box-shadow: 0 0 0 8px rgba(231,76,60,0); }}
  }}

  .card-header {{
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 12px;
  }}
  .match-num {{ font-size: 0.8rem; color: #888; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }}
  .tag {{ font-size: 0.7rem; padding: 2px 8px; border-radius: 10px; font-weight: 700; }}
  .tag-completed {{ background: #1a4a2a; color: #27ae60; }}
  .tag-upcoming  {{ background: #1a2a4a; color: #3498db; }}
  .tag-live      {{ background: #4a1a1a; color: #e74c3c; }}
  .tag-no-result {{ background: #2a2a2a; color: #888; }}

  .teams {{
    display: flex; align-items: center; gap: 10px;
    margin-bottom: 10px;
  }}
  .team {{ flex: 1; font-size: 0.9rem; color: #ddd; }}
  .vs {{ color: #555; font-weight: 700; font-size: 0.8rem; }}

  .badge {{
    display: inline-block;
    padding: 3px 8px;
    border-radius: 6px;
    font-weight: 700;
    font-size: 0.78rem;
    margin-right: 4px;
  }}

  .score {{
    font-family: monospace;
    font-size: 0.88rem;
    color: #f5a623;
    background: #0f0f1a;
    padding: 6px 10px;
    border-radius: 6px;
    margin-bottom: 10px;
    letter-spacing: 0.5px;
  }}

  .meta {{
    display: flex; flex-wrap: wrap; gap: 8px;
    font-size: 0.78rem; color: #666;
    margin-bottom: 8px;
  }}
  .meta span {{ display: flex; align-items: center; gap: 4px; }}

  .result-line {{
    font-size: 0.82rem;
    color: #aaa;
    border-top: 1px solid #2a2a4a;
    padding-top: 8px;
    margin-top: 4px;
  }}
  .result-line strong {{ color: #e8e8e8; }}

  footer {{
    text-align: center;
    padding: 20px;
    color: #444;
    font-size: 0.78rem;
    border-top: 1px solid #1a1a2e;
  }}
</style>
</head>
<body>

<header>
  <div>
    <h1>&#127951; IPL 2026</h1>
    <div class="subtitle">Indian Premier League &bull; Schedule &amp; Results</div>
  </div>
  <div class="updated">Data from Cricbuzz<br>Updated: {now}</div>
</header>

<div class="tabs">
  <div class="tab active" onclick="showTab('completed')">
    Completed <span class="count">{c_count}</span>
  </div>
  <div class="tab" onclick="showTab('upcoming')">
    Upcoming <span class="count">{u_count}</span>
  </div>
</div>

<div id="completed" class="section active">
  <div class="grid">
    {''.join(completed_cards)}
  </div>
</div>

<div id="upcoming" class="section">
  <div class="grid">
    {''.join(upcoming_cards)}
  </div>
</div>

<footer>Source: Cricbuzz &bull; IPL 2026 &bull; Series ID 9241</footer>

<script>
function showTab(name) {{
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.getElementById(name).classList.add('active');
  event.target.closest('.tab').classList.add('active');
}}
</script>
</body>
</html>"""
    return html


def main():
    print("Fetching IPL 2026 data from Cricbuzz...")
    match_details = fetch_ipl_data()
    if not match_details:
        print("Failed to fetch data.")
        return

    html = build_html(match_details)
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ipl_schedule.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Opening in browser: {out_path}")
    webbrowser.open(f"file:///{out_path.replace(os.sep, '/')}")


if __name__ == "__main__":
    main()
