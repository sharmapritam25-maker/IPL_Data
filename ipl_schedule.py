"""
IPL Schedule & Results
Fetches live IPL 2026 schedule, completed match results, and upcoming fixtures
from Cricbuzz (series ID 9241).
"""

import re
import json
import requests
from datetime import datetime, timezone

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


def ms_to_ist(ms: int) -> str:
    dt_utc = datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc)
    # Convert to IST (+5:30)
    from datetime import timedelta
    dt_ist = dt_utc + timedelta(hours=5, minutes=30)
    return dt_ist.strftime("%d %b %Y, %I:%M %p IST")


def format_score(score_dict: dict) -> str:
    """Convert matchScore dict to readable string."""
    if not score_dict:
        return ""
    parts = []
    for key in ("team1Score", "team2Score"):
        entry = score_dict.get(key, {})
        inn = entry.get("inngs1") or entry.get("inngs2") or {}
        if inn:
            runs = inn.get("runs", 0)
            wkts = inn.get("wickets", 0)
            overs = inn.get("overs", 0)
            if wkts == 10:
                parts.append(f"{runs} ({overs})")
            else:
                parts.append(f"{runs}/{wkts} ({overs})")
    return "  |  ".join(parts)


def fetch_ipl_data() -> list[dict] | None:
    """Fetch IPL match list from Cricbuzz RSC page."""
    try:
        r = requests.get(IPL_URL, headers=HEADERS, timeout=15)
        r.raise_for_status()
    except requests.RequestException as e:
        print(f"  [error] {e}")
        return None

    html = r.text

    # Extract self.__next_f.push blocks
    push_scripts = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', html, re.DOTALL)

    for block in push_scripts:
        try:
            decoded = json.loads(f'"{block}"')
        except Exception:
            decoded = block

        if '"matchDetailsMap"' not in decoded:
            continue

        # Find and extract the matchDetails JSON array
        idx = decoded.find('"matchDetails":')
        if idx == -1:
            continue

        # Walk forward to find the matching bracket
        start = decoded.index('[', idx)
        depth = 0
        end = start
        for i, ch in enumerate(decoded[start:], start):
            if ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break

        try:
            match_details = json.loads(decoded[start:end])
            return match_details
        except json.JSONDecodeError:
            continue

    return None


def parse_matches(match_details: list) -> tuple[list, list]:
    completed, upcoming = [], []

    for day_group in match_details:
        day_map = day_group.get("matchDetailsMap", {})
        date_label = day_map.get("key", "")

        for item in day_map.get("match", []):
            info = item.get("matchInfo", {})
            score = item.get("matchScore", {})

            state = info.get("state", "").lower()
            status = info.get("status", "")
            desc = info.get("matchDesc", "")
            team1 = info.get("team1", {}).get("teamName", "TBD")
            team2 = info.get("team2", {}).get("teamName", "TBD")
            t1_short = info.get("team1", {}).get("teamSName", "")
            t2_short = info.get("team2", {}).get("teamSName", "")
            venue_info = info.get("venueInfo", {})
            venue = f"{venue_info.get('ground', '')}, {venue_info.get('city', '')}".strip(", ")
            start_ms = info.get("startDate")
            date_str = ms_to_ist(start_ms) if start_ms else date_label

            entry = {
                "desc": desc,
                "team1": team1,
                "team2": team2,
                "t1s": t1_short,
                "t2s": t2_short,
                "venue": venue,
                "date": date_str,
                "result": status,
                "score": format_score(score),
                "state": state,
            }

            if state == "complete":
                completed.append(entry)
            else:
                upcoming.append(entry)

    return completed, upcoming


def display_completed(matches: list):
    sep = "=" * 74
    print(f"\n{sep}")
    print(f"  IPL 2026 — COMPLETED MATCHES  ({len(matches)} played)")
    print(sep)
    for m in matches:
        score_line = f"  Score : {m['score']}" if m["score"] else ""
        print(f"\n  {m['desc']:15}  {m['t1s']} vs {m['t2s']}")
        print(f"  Date  : {m['date']}")
        print(f"  Venue : {m['venue']}")
        if score_line:
            print(score_line)
        print(f"  Result: {m['result']}")
    print()


def display_upcoming(matches: list):
    sep = "=" * 74
    print(f"{sep}")
    print(f"  IPL 2026 — UPCOMING MATCHES  ({len(matches)} remaining)")
    print(sep)
    for m in matches:
        team_str = f"{m['t1s'] or m['team1']} vs {m['t2s'] or m['team2']}"
        print(f"\n  {m['desc']:15}  {team_str}")
        print(f"  Date  : {m['date']}")
        print(f"  Venue : {m['venue']}")
        if m["result"]:
            print(f"  Status: {m['result']}")
    print()


def get_ipl_schedule_and_results():
    print("Fetching IPL 2026 schedule from Cricbuzz...")

    match_details = fetch_ipl_data()
    if not match_details:
        print("Failed to fetch match data. Check your internet connection.")
        return

    completed, upcoming = parse_matches(match_details)

    print(f"  Found {len(completed)} completed and {len(upcoming)} upcoming matches.\n")

    display_completed(completed)
    display_upcoming(upcoming)

    print(f"  Summary: {len(completed)} completed | {len(upcoming)} upcoming")
    print(f"  Source : Cricbuzz — IPL 2026\n")


if __name__ == "__main__":
    get_ipl_schedule_and_results()
