# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the scripts

```bash
# Terminal output — prints all 74 matches (completed + upcoming)
python ipl_schedule.py

# Web view — generates ipl_schedule.html and opens it in the default browser
python ipl_web.py
```

Dependencies: `requests`, `beautifulsoup4`, `lxml` (install via `pip install requests beautifulsoup4 lxml`).

## Architecture

Two standalone scripts share no imports between them — each is self-contained.

### Data source & fetch strategy

Both scripts scrape **Cricbuzz** (IPL 2026, series ID **9241**) using the same pattern:

1. `GET https://www.cricbuzz.com/cricket-series/9241/indian-premier-league-2026/matches` with a browser `User-Agent`.
2. Extract `self.__next_f.push([1,"..."])` blocks — these are React Server Components (RSC) streaming payloads embedded in the HTML.
3. JSON-decode each block and scan for the one containing `"matchDetailsMap"`.
4. Walk the bracket depth to extract the `matchDetails` JSON array verbatim.

The data is NOT in `__NEXT_DATA__` (the site uses Next.js App Router, not Pages Router). The schedule lives in RSC block index ~37 (largest block, ~62 KB).

### Data shape

`matchDetails` is an array of day-groups:
```
matchDetails[i].matchDetailsMap.key        → "Sat, 28 Mar 2026"
matchDetails[i].matchDetailsMap.match[j].matchInfo.{
    matchId, matchDesc, state, status,
    team1/team2: {teamName, teamSName},
    venueInfo: {ground, city},
    startDate  (Unix ms)
}
matchDetails[i].matchDetailsMap.match[j].matchScore.{
    team1Score/team2Score.inngs1: {runs, wickets, overs}
}
```

`state` values: `"Complete"` / `"Preview"` (match day) / `"Upcoming"`.

### ipl_schedule.py

Pipeline: `fetch_ipl_data()` → `parse_matches()` → `display_completed()` / `display_upcoming()`.

- `ms_to_ist()` converts Unix-ms timestamps to IST (+5:30).
- `format_score()` renders innings as `runs/wkts (overs)`, omitting `/wkts` when all-out (wickets == 10).

### ipl_web.py

Same fetch/parse logic, but `build_html()` renders an f-string HTML page with:
- Tabbed layout (Completed / Upcoming) toggled by inline JS.
- Per-team brand colors in `TEAM_COLORS` / `TEAM_TEXT` dicts.
- Outputs `ipl_schedule.html` next to the script, then calls `webbrowser.open()`.

## Updating for a new IPL season

1. Find the new Cricbuzz series ID — look for `"hyperText":"/cricket-series/XXXX/indian-premier-league-YYYY"` in the RSC blocks of any Cricbuzz page.
2. Update `IPL_URL` in both files.
