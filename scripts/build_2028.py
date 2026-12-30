#!/usr/bin/env python3
"""Build the 2028 skeleton data.json from:
  - 2026/data.json (final 2026 results: House winners, current governors/senators)
  - research files (president.json, senate_gov.json, house.json) passed as args
Usage: python3 scripts/build_2028.py research/2028
Re-running regenerates data.json; meta.changes is rebuilt from the research dates.
"""
import json, sys, datetime, os

RD = sys.argv[1]
J = lambda f: json.load(open(os.path.join(RD, f)))
old = json.load(open("2026/data.json"))
pres, sg, hs = J("president.json"), J("senate_gov.json"), J("house.json")

# Electoral votes 2024-2028 (2020 census) and 2024 winner by state
EV = dict(AL=9,AK=3,AZ=11,AR=6,CA=54,CO=10,CT=7,DE=3,DC=3,FL=30,GA=16,HI=4,ID=4,IL=19,IN=11,IA=6,KS=6,KY=8,LA=8,ME=4,MD=10,MA=11,MI=15,MN=10,MS=6,MO=10,MT=4,NE=5,NV=6,NH=4,NJ=14,NM=5,NY=28,NC=16,ND=3,OH=17,OK=7,OR=8,PA=19,RI=4,SC=9,SD=3,TN=11,TX=40,UT=6,VT=3,VA=13,WA=12,WV=4,WI=10,WY=3)
D24 = set("CA CO CT DE DC HI IL MD MA MN NJ NM NY OR RI VT VA WA ME NH".split())
SPLIT = {"ME": ("D", "3 D · 1 R (ME-2)", {"D": 3, "R": 1}), "NE": ("R", "4 R · 1 D (NE-2)", {"R": 4, "D": 1})}
assert sum(EV.values()) == 538
ev24 = {"D": 0, "R": 0}
for s, v in EV.items():
    if s in SPLIT:
        for p, n in SPLIT[s][2].items(): ev24[p] += n
    else:
        ev24["D" if s in D24 else "R"] += v
assert ev24 == {"D": 226, "R": 312}, ev24

races, changes = [], []
def person(p, status=None):
    o = {"name": p["name"], "party": p.get("party") or "I"}
    if p.get("role"): o["role"] = p["role"]
    if p.get("date"): o["since"] = p["date"]
    if p.get("source"): o["source"] = p["source"]
    if status: o["status"] = status
    return o
def outp(p, reason):
    o = {"name": p["name"], "party": p.get("party") or "I", "reason": reason}
    if p.get("date"): o["date"] = p["date"]
    if p.get("source"): o["source"] = p["source"]
    return o
def log(date, race, p, action, detail):
    # "logMove": false keeps a person out of Candidate Moves (meta.changes): use it when a source is added to an entry that was already listed.
    if p.get("logMove") is False: return
    if date: changes.append({"date": date, "race": race, "name": p["name"], "party": p.get("party") or "I", "action": action, "detail": detail})

# --- President
nat = {"id": "P-US", "chamber": "president", "state": "US", "incumbent": "Donald Trump (term-limited)", "incParty": "R",
       "open": True, "status": "Primaries begin early 2028", "cands": [], "out": []}
for party, grp in pres["parties"].items():
    keep_pot = grp.get("potential", []) if party != "other" else [p for p in grp.get("potential", []) if p["name"] in ("Thomas Massie", "Andrew Yang")]
    def note(o, p):
        # Visitor-facing note only; research remarks live in "researchNote" and stay off the site.
        if p.get("note"): o["note"] = p["note"]
        return o
    for p in grp.get("declared", []):
        nat["cands"].append(note(person(p, "declared"), p)); log(p.get("date"), "P-US", p, "in", "Declared")
    for p in keep_pot: nat["cands"].append(note(person(p, "potential"), p))
    for key, why in (("withdrawn", "withdrew"), ("declined", "declined")):
        for p in grp.get(key, []):
            nat["out"].append(note(outp(p, why), p))
            log(p.get("date"), "P-US", p, "out", "Declined to run" if why == "declined" else "Withdrew")
races.append(nat)
for s, v in EV.items():
    prev, split = (SPLIT[s][0], SPLIT[s][1]) if s in SPLIT else ("D" if s in D24 else "R", None)
    r = {"id": "P-" + s, "chamber": "president", "state": s, "ev": v, "prev": prev, "status": "Not yet voted"}
    if split: r["split"] = split
    races.append(r)

# --- Senate & governor
def sg_race(x, chamber):
    st = x["state"]
    rid = ("S-" if chamber == "senate" else "G-") + st + ("-SP" if x.get("special") and chamber == "senate" else "")
    status = x.get("incStatus") or "undeclared"
    r = {"id": rid, "chamber": chamber, "state": st, "incumbent": x.get("incumbent"), "incParty": x.get("incParty"),
         "incStatus": status, "open": status in ("retiring", "term-limited"), "status": "Not yet voted", "cands": [], "out": []}
    if chamber == "senate":
        r["class"] = x.get("class")
        if x.get("special"): r["special"] = True
    if x.get("note"): r["note"] = x["note"]
    inc = x.get("incumbent") or ""
    for p in x.get("declared", []):
        r["cands"].append(note(person(p, "declared"), p))
        log(p.get("date"), rid, p, "in", "Running for re-election" if p["name"] == inc else "Declared")
    for p in x.get("potential", []): r["cands"].append(note(person(p, "potential"), p))
    for key, why in (("withdrawn", "withdrew"), ("declined", "declined")):
        for p in x.get(key, []):
            r["out"].append(note(outp(p, why), p)); log(p.get("date"), rid, p, "out", "Declined to run" if why == "declined" else "Withdrew")
    if r["open"] and inc:
        ip = {"name": inc, "party": x.get("incParty"), "date": x.get("incStatusDate")}
        why = "became governor" if r.get("special") and st == "TN" else status
        r["out"].insert(0, outp(ip, why))
        log(x.get("incStatusDate"), rid, ip, "out", {"retiring": "Retiring", "term-limited": "Term-limited"}.get(why, why.capitalize()))
    return r
for x in sg["senate"]: races.append(sg_race(x, "senate"))
for x in sg["governor"]:
    if x["state"] in EV: races.append(sg_race(x, "governor"))  # states only, like 2026 (skip AS, PR)

# --- House: incumbents are the 2026 winners
ret = {(r["state"], r["district"]): r for r in hs["retirements"]}
decl = {}
for d in hs["declared"]: decl.setdefault((d["state"], d["district"]), []).append(d)
for x in old["races"]:
    if x["chamber"] != "house": continue
    w = next((c for c in x["cands"] if c["party"] == x["winner"]), None)
    key = (x["state"], x.get("district") or 0)
    rid = "H-%s-%02d" % key
    r = {"id": rid, "chamber": "house", "state": x["state"], "district": x.get("district") or 0,
         "incumbent": w["name"] if w else None, "incParty": x["winner"], "incStatus": "undeclared", "open": False,
         "status": "Not yet voted", "cands": [], "out": []}
    if key in ret:
        t = ret[key]; r["open"] = True; r["incStatus"] = "retiring"; r["note"] = t.get("reason")
        rs = t.get("reason") or ""; r["out"].append(outp(t, "running for Senate" if rs.startswith("running for U.S. Senate") else "retiring")); log(t.get("date"), rid, t, "out", rs[:1].upper() + rs[1:] if rs.startswith("running") else "Retiring")
    for d in decl.get(key, []):
        if d["name"] == r["incumbent"]:
            r["incStatus"] = "running"; log(d.get("date"), rid, d, "in", "Running for re-election")
        else:
            r["cands"].append(person(d, "declared")); log(d.get("date"), rid, d, "in", "Declared")
    rn = hs.get("raceNotes", {}).get("%s-%d" % key)
    if rn: r["note"] = (r["note"] + " " + rn) if r.get("note") else rn
    races.append(r)
assert sum(1 for r in races if r["chamber"] == "house") == 435

sen = [r for r in races if r["chamber"] == "senate"]
upD = sum(r["incParty"] == "D" for r in sen); upR = sum(r["incParty"] == "R" for r in sen)
nowD, nowR = 56, 44  # Senate after the 2026 elections (independents counted with Democrats)
hD = sum(1 for r in races if r["chamber"] == "house" and r["incParty"] == "D")
hR = 435 - hD
meta = {
    "cycle": 2028, "phase": "pre", "electionDate": "2028-11-07",
    "updatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "president": {"ev2024": ev24, "toWin": 270},
    "senate": {"baseD": nowD, "baseR": nowR, "holdD": nowD - upD, "holdR": nowR - upR, "upD": upD, "upR": upR},
    "house": {"baseD": hD, "baseR": hR, "wonD": 0, "wonR": 0},
    "changes": changes,
    "note": "Candidate fields as of %s, compiled from Wikipedia's 2028 election pages and news reports; see sources. Updated as candidates enter and leave." % pres["asOf"],
    "redistricting": hs.get("redistricting", []),
    "sources": pres["sources"] + sg.get("sources", []) + hs.get("sources", []),
}
json.dump({"meta": meta, "races": races}, open("data.json", "w"), indent=1)
import pages_2028; pages_2028.build("data.json")
print("races", len(races), "senate up D/R", upD, upR, "hold", meta["senate"]["holdD"], meta["senate"]["holdR"], "house", hD, hR, "changes", len(changes))
