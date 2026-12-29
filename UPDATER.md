# Election Watch 2028 — candidate updater

The 2026 tracker is archived at `/2026` (its old instructions are in `2026/UPDATER.md`). The root site is in **pre-election mode** (`meta.phase: "pre"`): it tracks who is running, who is considering, and who has dropped out for President, Senate (34 Class 3 seats + the Tennessee special), House (all 435) and the 11 governor races of 2028.

## Where the data lives

- `research/2028/president.json`, `senate_gov.json`, `house.json` — the hand-checked candidate lists (declared, potential, declined, withdrawn, retirements), each person with `name`, `party`, `role`, `date`.
- `scripts/build_2028.py` — rebuilds `data.json` from those files plus the 2026 results (`2026/data.json`, which supplies the current House members). Run: `python3 scripts/build_2028.py research/2028`.
- The "Candidate Moves" log on the page (`meta.changes`) is generated from every dated entry; never edit `data.json` by hand.

## Daily rotating check

A scheduled task runs once a day. Run `python3 scripts/batch_2028.py`: it prints that day's batch, about 16 of the 482 races (the national presidential race, 35 Senate, 435 House, 11 governor). Every race falls in exactly one of 30 batches, so each race is checked once every 30 days and every day has about the same workload. Each daily run has two parts:

1. **News sweep (any race):** search the last day's news for 2028 candidate moves: announcements, exploratory committees, FEC filings, retirements, drop-outs, deaths or resignations. Search for the President, Senate, House and Governor races. Update every race the news touches, whether or not it is in today's batch.
2. **Rotating batch:** check every race in today's batch (step 1 below), even if nothing made the news.

Then do steps 2-4. Commit only if something changed.

## Each update

1. `git pull`. For each race in today's batch, search for candidate news since the `asOf` date (WebSearch `standard`; Wikipedia raw wikitext `https://en.wikipedia.org/w/index.php?title=<page>&action=raw` for the "2028 United States presidential election", "... Senate elections", "... House of Representatives elections", "... gubernatorial elections" pages). Fetch with plain curl only; never spoof a browser.
2. Edit the research JSON: move people between `potential` → `declared` / `declined` / `withdrawn` with the announcement `date`; add retirements to `house.json`; set Senate/governor `incStatus` (`running`, `retiring`, `term-limited`, `undeclared`). Bump `asOf`.
3. Rules: record a candidate as declared only when a named news source or the FEC filing shows it; if sources conflict, keep the safer status and write the conflict in that race's `note` (and `conflicts`/`notes`). Never remove a person — dropping out moves them to `declined`/`withdrawn`.
   - No candidate status goes on the site from a Wikipedia list alone. Each status needs its own dated source, saved with that person. Wikipedia is only a lead. (Approved by Dave, 2026-12-26.)
   - When a source page won't open for this session (refused, 403, 404, rate-limited), it may use the quotes the research chat read on that page, if the message gives the link, headline, outlet, date and the exact words. Try the page first. Use only what the quotes say, and hold the item if they don't support the change. In the commit message, list which items rest on the research chat's reading. Every other rule still applies, including no status from a Wikipedia list alone. (Approved by Dave, 2026-12-28.)
   - When you add a source to a decision that was already listed (the person was already in `declined`/`withdrawn`), set `"logMove": false` on that person so the old decision doesn't show as a new move. Don't set it for someone who newly declines.
4. Run the builder, check `python3 -m json.tool data.json`, commit `Update 2028 candidates <date>` and push.

## Election season

The scheduled task "Election Watch 2028 resume" (Nov 7, 2028, 5pm Central) switches the site to live results: set `meta.phase` to `"live"`, add result `pct`/`winner` fields, and follow the calling rules in `2026/UPDATER.md`.

### Runoff rule

If a race shows 100% reporting but still has no winner 7 or more days after election day, search the web for a runoff or a later count. Example: Louisiana's 2026 House races, which NBC never updated after the Dec 12 runoff. If a major desk has called the runoff, record that winner and name the source in `meta.note`. If the runoff hasn't happened yet, set `status` to `"Runoff <date>"`.

- For an unconfirmed House item (an FEC filing with no announcement, an exploratory committee), add a line to `raceNotes` in research/2028/house.json, keyed like `CA-7`; it shows as the race note.

Results check: `scripts/check_results.py` (run by the build and at the end of `refresh_nbc.sh`) flags a called winner whose vote share is below another party's candidate. With 95%+ counted it is an ERROR and the build stops: fix the named race (usually swapped shares, as LA-05 was in Dec 2026) before pushing. With less counted, or no reporting figure, it is a WARNING only: look at the race, but don't hold the update.
