# Election Watch: technical guide

Live at **https://uglywhites.com** (2028 candidate tracker), with the final 2026 midterm results archived at **https://uglywhites.com/2026**.
Repo: `dave-analytics/election-watch-2026` (public). Last updated 2026-12-23.

## Stack

| Layer | What | Notes |
|---|---|---|
| Hosting | GitHub Pages, `main` branch, repo root | Free. `CNAME` = `uglywhites.com`, `.nojekyll` so files are served as-is. A push to `main` is live within about a minute. |
| Page | One static `index.html` (~44 KB) | Hand-written HTML, CSS and plain JavaScript. No framework, no build step, no dependencies. |
| Fonts | Google Fonts | Michroma (display), IBM Plex Sans (body), JetBrains Mono (numbers, labels). |
| Data | `data.json` (~166 KB) | Fetched by the page and re-read on a timer. Generated, never hand-edited. |
| Data tools | Python 3 scripts in `scripts/` | Standard library only. |
| Analytics, backend, database | None | Nothing runs on a server. |

## How the page works

1. On load, `index.html` fetches `data.json` (cache-busted) and renders everything from it.
2. It re-reads `data.json` every **10 minutes** while `meta.phase` is `"pre"`, and every **60 seconds** otherwise (election night).
3. Main render functions:
   - `renderPresident()`: the 538-dot electoral arc. Counts come from each state race's `ev` and `winner`; `meta.president.ev2024` gives the 2024 line (R 312, D 226). It also draws the per-party columns of declared / considering / out (struck through, with reason and date) from the national race `P-US`.
   - `renderTotals()`: the Senate and House consoles.
     - Senate seats = holdovers (`meta.senate.holdD/holdR`) plus races won.
     - House uses `meta.house`.
     - In pre-election mode it shows the current chamber, the seats up, open seats and a short verdict.
   - `renderMoves()`: the "Candidate Moves" table from `meta.changes`, newest first. Tapping a row jumps to that race.
   - `renderList()` / `card()`: the race grid. Filters are All / President / Senate / House / Governor / Open seats, plus search (state, district, candidate, including dropped-out names) and a state bar. The per-state presidential cards only show under the President filter, a state, or a search.
   - `renderUncalled()`: the Uncalled Races table. Hidden in pre-election mode.
   - `setLive()`: the status pill (Pre-election / Live / Final results).
4. The chosen filter, state and search are kept in `localStorage`, and are checked against the known states before use.
5. Layout works down to phone width. The colours come from CSS variables in `:root`, and the theme is dark only:

   | Variable | Colour | Use |
   |---|---|---|
   | `--ink` | `#07080F` | background |
   | `--dem` | `#3FA2FF` | Democrats |
   | `--rep` | `#FF4F6D` | Republicans |
   | `--chrome` | `#C9B37E` | accents |
   | `--live` | `#43F5C4` | live indicator |

## data.json schema (2028)

```
meta: {
  cycle: 2028, phase: "pre" | "live", electionDate: "2028-11-07", updatedAt (UTC ISO), final?: true,
  president: { ev2024: {D, R}, toWin: 270 },
  senate: { baseD, baseR, holdD, holdR, upD, upR },   // 56/44 now; 40 D + 25 R not up
  house:  { baseD, baseR, wonD, wonR },               // 260/175 now
  changes: [ { date, race, name, party, action: "in"|"out", detail } ],
  note, redistricting, sources
}
races: [ {
  id,            // P-US, P-XX (state electoral votes), S-XX / S-TN-SP, G-XX, H-XX-NN
  chamber,       // president | senate | house | governor
  state, district?, class?, special?, ev?, prev?, split?,
  incumbent, incParty, incStatus,   // running | retiring | term-limited | undeclared
  open, status, note?,
  cands: [ { name, party, role?, since?, status: "declared"|"potential" } ],
  out:   [ { name, party, reason, date? } ],          // declined, withdrew, retiring, ...
  winner?, flip?, reporting?, pct per candidate (election night)
} ]
```

Race counts: 1 national presidential race + 51 state presidential cards (50 states + DC), 35 Senate (34 Class 3 + the Tennessee Class 1 special), 435 House, 11 governors = 533.

## Data pipeline (2028, pre-election)

```
research/2028/president.json  ┐
research/2028/senate_gov.json ├─ scripts/build_2028.py ─> data.json ─> git push ─> GitHub Pages
research/2028/house.json      ┤
2026/data.json (House winners)┘
```

- **research/2028/*.json** are the hand-checked candidate lists.
  - People sit in `declared` / `potential` / `declined` / `withdrawn` (plus `retirements` in house.json).
  - house.json `raceNotes` (keyed like `CA-7`) adds a note to a House race, for unconfirmed filings and the like.
  - Each person has a name, party, role, date and, where available, a source.
  - People in president.json and senate_gov.json (Senate and governor) may also have a `note`, which is published under their name on /president/, /senate/, /governor/ and the state pages, and in data.json. Write it for visitors. Remarks for ourselves (e.g. "Wikipedia flags 'better source needed'") go in `researchNote`, which the build never publishes.
  - `"logMove": false` on any person (president.json, senate_gov.json or house.json) keeps that entry out of `meta.changes` (the home page's Candidate Moves list). The person, date, source and note still show on /president/. Set on 26 declined people on 2026-12-26, whose dates are when a source story ran, not when they first ruled out a run.
- **build_2028.py**:
  - Generates every race.
  - Takes House incumbents from the 2026 winners.
  - Marks open seats from retirements and term limits.
  - Builds the `meta.changes` move log from every dated entry.
  - Asserts the totals: 538 electoral votes, 2024 = 312/226, 435 House seats.
- **pages_2028.py** (run by build_2028.py at the end): writes the crawlable static pages from data.json, with the candidates in plain HTML.
  - `/states/<state>/` for the 50 states and DC, a `/states/` index, and `/president/`, `/senate/`, `/governor/`, `/house/` overviews.
  - `robots.txt` (allow all, points to the sitemap) and `sitemap.xml` (home, /2026/ and every generated page).
  - `pages.json` stores a content hash per page; a page's sitemap `lastmod` changes only when its content changes.
  - Every generated page gets its own title, description, canonical tag and Open Graph/Twitter tags; state pages and the home footer link all 51 states and the overviews.
  - index.html is hand-written except two marked blocks the build fills: `<!--head:start-->` (canonical and share tags) and `<!--links:start-->` (static links to every page). The home page's state chips are links to the state pages.
  - Share image `/og.png` and favicon `/favicon.svg` (approved by Dave 2026-12-24) are set by `OG_IMAGE` and `FAVICON` at the top of pages_2028.py.
  - Before writing any page, `build()` runs **scripts/check_results.py** on data.json and 2026/data.json. If a called winner has a lower share than another party's candidate with 95%+ counted, the build stops and names the race. Below 95%, or with no reporting figure, it only prints a warning. Races with no winner or no shares are skipped. `refresh_nbc.sh` runs the same check last, so it exits 1 in the same case.
  - `build_2026()` fills two marked blocks in the hand-written 2026/index.html: `<!--head:start-->` (canonical, share tags, breadcrumb) and `<!--results:start-->` (a static results-by-state section from 2026/data.json: winner, flips, unofficial shares with % counted). The interactive 2026 tracker above it is unchanged.
  - Pages stay neutral: name, party, office, status, date and source, no ratings or commentary. Never hand-edit them; rebuild.
- **batch_2028.py**: the 30-day rotation.
  - Sorts the 482 candidate-bearing races into 30 batches by `index % 30`; the day's batch is `date.toordinal() % 30` (UTC).
  - That gives 16 or 17 races a day, each race once every 30 days.
- **UPDATER.md**: the rules for adding and dropping candidates.
  - Declared only with a named source or an FEC filing.
  - Conflicts go in the race note.
  - People are never deleted.
  - It also holds the runoff rule.

Since 2026-12-23 the daily candidate research is done by a separate Claude session ("Duet"). It sends changes to the Claude Code session that maintains the site, which applies them, builds, verifies and pushes.

## 2026 pipeline (kept for election night 2028)

- `scripts/refresh_nbc.sh` refreshes every race from NBC News results pages. Fetches are plain `curl`, with no browser spoofing.
  1. `manifest.py` lists the race URLs.
  2. `fetch_all.sh` downloads them.
  3. `nbc_summary.py` / `nbc_race.py` parse each page's embedded `__NEXT_DATA__` JSON.
  4. `merge_summaries.py` merges into `data.json`. Races already called stay untouched.
  5. `tn_counties.py` builds `counties-tn.json`.
  6. House totals are recounted.
- The URLs are hard-coded to `nbcnews.com/politics/2026-elections`, so they must be pointed at the 2028 pages before election night.
- Calling rule: a race is called only when a major desk (AP, NBC, CNN, Fox, ABC, CBS, DDHQ) has called it.
- Runoff rule: if a race is at 100% reporting but still uncalled 7+ days after the election, search the web for a runoff.

## Archive

`2026/` holds the final 2026 page, data, Tennessee counties and the 2026 updater. Its page loads its own `data.json` by relative path. Final totals: Senate 56 D / 44 R, House 260 D / 175 R, governors 24 D / 12 R.

## Scheduled tasks (Claude Code Remote)

| Task | When | Owner |
|---|---|---|
| Daily candidate check | 7:47pm Central | Duet's own task. This repo's old one is **paused**. |
| Election Watch 2028 setup | 2028-11-01 09:00 Central, once | Site session: confirm nominees, rebuild, ready the page |
| Election Watch 2028 resume | 2028-11-07 17:00 Central, once | Site session: update from NBC, then turn the hourly refresh back on |
| Election Watch refresh | paused | Re-enabled hourly by the Nov 7 task |

## Verifying a change

1. `python3 scripts/build_2028.py research/2028`, then `python3 -m json.tool data.json`.
2. Run `python3 -m http.server 8765` and open `http://localhost:8765/` at phone (390px) and desktop widths in Playwright/Chromium. Check for no console errors and that the counts look right.
3. Commit, push, then `curl https://uglywhites.com/data.json` and confirm `meta.updatedAt` changed.
