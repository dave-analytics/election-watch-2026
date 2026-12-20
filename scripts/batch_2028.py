#!/usr/bin/env python3
"""Print today's share of 2028 races for the daily candidate check.
Every race (national President, Senate, House, Governor; not the per-state
presidential electoral-vote cards) is assigned to one of 30 daily batches, so
each race is checked once every 30 days and each day checks about the same
number. Usage: python3 scripts/batch_2028.py [YYYY-MM-DD]"""
import json, sys, datetime
CYCLE = 30
day = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.datetime.now(datetime.timezone.utc).date()
races = [r for r in json.load(open("data.json"))["races"] if not (r["chamber"] == "president" and r["id"] != "P-US")]
races.sort(key=lambda r: r["id"])
slot = day.toordinal() % CYCLE
# stride assignment: race i goes to batch i % 30, so chambers and states are spread across days
batch = [r for i, r in enumerate(races) if i % CYCLE == slot]
print(f"{day} batch {slot + 1}/{CYCLE}: {len(batch)} of {len(races)} races")
for r in batch:
    where = r["state"] + (f"-{r['district']}" if r["chamber"] == "house" else "") + (" special" if r.get("special") else "")
    print(f"{r['id']}\t{r['chamber']}\t{where}\tincumbent: {r.get('incumbent')} ({r.get('incParty')}, {r.get('incStatus')})")
