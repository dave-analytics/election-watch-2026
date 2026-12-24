#!/usr/bin/env python3
"""Write crawlable static pages, robots.txt and sitemap.xml from data.json.

Pages: /states/<state>/ for the 50 states and DC, plus /president/, /senate/,
/governor/ and /house/ overviews. The live tracker stays at / (index.html).
Each page holds its data in plain HTML: names, party, office, status, date and
source, with no ratings or commentary.

lastmod: pages.json keeps a hash of each page's content (build time excluded).
A page whose content changed gets today's date; an unchanged page keeps its date.

Run by build_2028.py, or directly: python3 scripts/pages_2028.py
"""
import datetime, hashlib, html, json, os, re

SITE = "https://uglywhites.com"
NAMES = dict(AL="Alabama", AK="Alaska", AZ="Arizona", AR="Arkansas", CA="California", CO="Colorado",
             CT="Connecticut", DE="Delaware", DC="District of Columbia", FL="Florida", GA="Georgia",
             HI="Hawaii", ID="Idaho", IL="Illinois", IN="Indiana", IA="Iowa", KS="Kansas", KY="Kentucky",
             LA="Louisiana", ME="Maine", MD="Maryland", MA="Massachusetts", MI="Michigan", MN="Minnesota",
             MS="Mississippi", MO="Missouri", MT="Montana", NE="Nebraska", NV="Nevada", NH="New Hampshire",
             NJ="New Jersey", NM="New Mexico", NY="New York", NC="North Carolina", ND="North Dakota",
             OH="Ohio", OK="Oklahoma", OR="Oregon", PA="Pennsylvania", RI="Rhode Island",
             SC="South Carolina", SD="South Dakota", TN="Tennessee", TX="Texas", UT="Utah", VT="Vermont",
             VA="Virginia", WA="Washington", WV="West Virginia", WI="Wisconsin", WY="Wyoming")
PARTY = {"D": "Democrat", "R": "Republican", "I": "Independent", "G": "Green", "L": "Libertarian"}
INC = {"running": "running for re-election", "retiring": "not running", "term-limited": "term-limited",
       "undeclared": "has not announced"}
OUT = {"declined": "Declined", "withdrew": "Withdrew", "retiring": "Retiring", "running for Senate": "Running for Senate",
       "became governor": "Became governor"}

e = lambda s: html.escape(str(s), quote=True)
slug = lambda s: re.sub(r"[^a-z]+", "-", NAMES[s].lower()).strip("-")


def fmt_date(d):
    try:
        return datetime.date.fromisoformat(d).strftime("%b %-d, %Y")
    except (TypeError, ValueError):
        return ""


def party(p):
    return PARTY.get(p, p or "Independent")


def src(p):
    u = p.get("source")
    return ' · <a href="%s" rel="nofollow noopener">source</a>' % e(u) if u and u.startswith("http") else ""


def people(r):
    """Candidate list and out list for one race, as HTML."""
    rows = []
    for c in r.get("cands", []):
        role = c.get("role") if c.get("role") not in (None, "", "\u2014") else ""
        st = "Declared" if c.get("status") == "declared" else "Considering"
        when = fmt_date(c.get("since"))
        rows.append('<li><b>%s</b> <span class="p p%s">%s</span>%s<br><small>%s%s%s</small></li>' % (
            e(c["name"]), e(c["party"]), party(c["party"]), " · " + e(role) if role else "",
            st, " · " + when if when else "", src(c)))
    outs = []
    for o in r.get("out", []):
        when = fmt_date(o.get("date"))
        outs.append('<li><s>%s</s> <span class="p p%s">%s</span><br><small>%s%s%s</small></li>' % (
            e(o["name"]), e(o["party"]), party(o["party"]), e(OUT.get(o.get("reason"), (o.get("reason") or "Out").capitalize())),
            " · " + when if when else "", src(o)))
    h = '<ul class="pl">%s</ul>' % "".join(rows) if rows else '<p class="m">No candidates listed yet.</p>'
    if outs:
        h += '<p class="m">Not running</p><ul class="pl">%s</ul>' % "".join(outs)
    return h


def inc_line(r):
    if not r.get("incumbent"):
        return ""
    s = "Incumbent: <b>%s</b> (%s)" % (e(r["incumbent"]), party(r.get("incParty")))
    if r.get("incStatus") in INC:
        s += ", " + INC[r["incStatus"]]
    if r.get("open"):
        s += ". <b>Open seat.</b>"
    return '<p>%s</p>' % s


def race_block(r, title, level="h3"):
    note = '<p class="m">%s</p>' % e(r["note"]) if r.get("note") else ""
    return '<section class="race" id="%s"><%s>%s</%s>%s%s%s</section>' % (
        e(r["id"].lower()), level, e(title), level, inc_line(r), people(r), note)


def page(title, desc, crumbs, body, updated):
    nav = " › ".join('<a href="%s">%s</a>' % (e(u), e(t)) if u else e(t) for t, u in crumbs)
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<style>
:root{color-scheme:dark;--bg:#07080F;--panel:#0E1120;--line:#262B4A;--fg:#E7E9F5;--muted:#9AA0C2;--dem:#3FA2FF;--rep:#FF4F6D;--gold:#C9B37E}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:900px;margin:0 auto;padding:20px 16px 48px}
a{color:var(--dem)}
nav{font-size:14px;color:var(--muted)}
h1{font-size:clamp(26px,5vw,38px);line-height:1.15;margin:12px 0 8px}
h2{font-size:22px;margin:32px 0 10px;border-bottom:1px solid var(--line);padding-bottom:6px}
h3{font-size:18px;margin:0 0 6px}
.race{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:12px 0}
.pl{list-style:none;padding:0;margin:8px 0}
.pl li{padding:6px 0;border-top:1px solid var(--line)}
.pl li:first-child{border-top:0}
small,.m{color:var(--muted)}
.m{font-size:14px}
.p{font-size:13px;padding:1px 8px;border-radius:99px;border:1px solid var(--line);color:var(--muted)}
.pD{color:var(--dem);border-color:var(--dem)}.pR{color:var(--rep);border-color:var(--rep)}
.cols{columns:3 180px;padding:0;list-style:none}
.cols li{padding:2px 0}
table{border-collapse:collapse;width:100%%}
td,th{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
footer{margin-top:40px;font-size:14px;color:var(--muted)}
</style>
</head>
<body>
<main>
<nav>%s</nav>
%s
<footer>Data as of %s. Candidates are listed as declared only with a named source or an FEC filing. <a href="/">Live tracker</a> · <a href="/president/">President</a> · <a href="/senate/">Senate</a> · <a href="/governor/">Governor</a> · <a href="/house/">House</a></footer>
</main>
</body>
</html>
""" % (e(title), e(desc), nav, body, e(updated))


def build(data_path="data.json", root="."):
    d = json.load(open(os.path.join(root, data_path)))
    races = d["races"]
    by = {r["id"]: r for r in races}
    updated = fmt_date(d["meta"]["updatedAt"][:10])
    home = ("Election Watch 2028", "/")
    pages = {}  # path -> html

    # --- state pages
    for st in sorted(NAMES, key=lambda s: NAMES[s]):
        n = NAMES[st]
        pr = by.get("P-" + st)
        parts = ['<h1>%s 2028 elections</h1>' % e(n)]
        ev = '<p>%d electoral votes in the presidential race. Won by the %s in 2024%s.</p>' % (
            pr["ev"], party(pr["prev"]) + "s", " (split: %s)" % e(pr["split"]) if pr.get("split") else "") if pr else ""
        parts.append('<h2>President</h2>%s<p><a href="/president/">See the national presidential field</a>.</p>' % ev)
        for chamber, label, pre in (("senate", "U.S. Senate", "S-"), ("governor", "Governor", "G-")):
            rs = [r for r in races if r["chamber"] == chamber and r["state"] == st]
            parts.append('<h2>%s</h2>' % label)
            if not rs:
                parts.append('<p class="m">No %s race in %s in 2028.</p>' % (label.replace("U.S. ", "") .lower() if chamber == "governor" else "Senate", e(n)))
            for r in rs:
                t = "%s %s%s" % (n, label, " special election" if r.get("special") else "")
                parts.append(race_block(r, t))
        hs = sorted((r for r in races if r["chamber"] == "house" and r["state"] == st), key=lambda r: r["district"])
        if hs:
            parts.append('<h2>U.S. House (%d seat%s)</h2>' % (len(hs), "" if len(hs) == 1 else "s"))
            for r in hs:
                t = "%s at-large" % n if r["district"] == 0 else "%s District %d" % (n, r["district"])
                parts.append(race_block(r, t))
        desc = "Who is running in %s in 2028: U.S. Senate, governor and House candidates, with dates and sources." % n
        pages["states/%s/" % slug(st)] = page("%s 2028 Elections: Candidates" % n, desc,
                                               [home, ("States", "/states/"), (n, None)], "".join(parts), updated)

    # --- states index
    li = "".join('<li><a href="/states/%s/">%s</a></li>' % (slug(s), e(NAMES[s])) for s in sorted(NAMES, key=lambda s: NAMES[s]))
    pages["states/"] = page("2028 Elections by State", "2028 Senate, governor and House candidates for every state and DC.",
                            [home, ("States", None)], '<h1>2028 elections by state</h1><ul class="cols">%s</ul>' % li, updated)

    # --- president
    p = by["P-US"]
    body = ['<h1>2028 presidential candidates</h1><p>Election day is November 7, 2028. %s</p>' % e(p.get("status", ""))]
    for pt, lab in (("D", "Democrats"), ("R", "Republicans")):
        sub = dict(p, cands=[c for c in p["cands"] if c["party"] == pt], out=[o for o in p["out"] if o["party"] == pt])
        body.append('<h2>%s</h2>%s' % (lab, people(sub)))
    sub = dict(p, cands=[c for c in p["cands"] if c["party"] not in "DR"], out=[o for o in p["out"] if o["party"] not in "DR"])
    body.append('<h2>Other parties and independents</h2>%s' % people(sub))
    rows = "".join('<tr><td><a href="/states/%s/">%s</a></td><td>%d</td><td>%s</td></tr>' % (
        slug(r["state"]), e(NAMES[r["state"]]), r["ev"], e(r.get("split") or party(r["prev"])))
        for r in sorted((r for r in races if r["id"].startswith("P-") and r["id"] != "P-US"), key=lambda r: NAMES[r["state"]]))
    body.append('<h2>Electoral votes by state</h2><p>270 of 538 needed to win. 2024 result: Republicans 312, Democrats 226.</p>'
                '<table><tr><th>State</th><th>Votes</th><th>2024 winner</th></tr>%s</table>' % rows)
    pages["president/"] = page("2028 Presidential Candidates", "Declared, considering and out: the 2028 presidential field by party, with dates and sources.",
                               [home, ("President", None)], "".join(body), updated)

    # --- senate and governor overviews
    for chamber, label, path in (("senate", "Senate", "senate/"), ("governor", "Governor", "governor/")):
        rs = sorted((r for r in races if r["chamber"] == chamber), key=lambda r: (NAMES[r["state"]], bool(r.get("special"))))
        open_ = [r for r in rs if r.get("open")]
        head = '<h1>2028 %s races</h1><p>%d races. Open seats: %s.</p>' % (
            label.lower() if chamber == "governor" else "U.S. Senate", len(rs),
            ", ".join(e(NAMES[r["state"]]) + (" (special)" if r.get("special") else "") for r in open_) or "none so far")
        blocks = []
        for r in rs:
            t = '%s%s' % (NAMES[r["state"]], " special election" if r.get("special") else "")
            blocks.append(race_block(r, t).replace("<h3>%s</h3>" % e(t), '<h3><a href="/states/%s/">%s</a></h3>' % (slug(r["state"]), e(t)), 1))
        desc = "Every 2028 %s race: incumbents, open seats and candidates, with dates and sources." % (
            "governor" if chamber == "governor" else "U.S. Senate")
        pages[path] = page("2028 %s Races: Candidates by State" % ("Governor" if chamber == "governor" else "Senate"), desc,
                           [home, (label, None)], head + "".join(blocks), updated)

    # --- house overview
    hs = [r for r in races if r["chamber"] == "house"]
    m = d["meta"]["house"]
    act = sorted((r for r in hs if r.get("open") or r.get("cands") or r.get("note") or r.get("incStatus") == "running"),
                 key=lambda r: (NAMES[r["state"]], r["district"]))
    blocks = []
    for r in act:
        t = "%s at-large" % NAMES[r["state"]] if r["district"] == 0 else "%s District %d" % (NAMES[r["state"]], r["district"])
        blocks.append(race_block(r, t).replace("<h3>%s</h3>" % e(t), '<h3><a href="/states/%s/#%s">%s</a></h3>' % (slug(r["state"]), e(r["id"].lower()), e(t)), 1))
    counts = {}
    for r in hs: counts[r["state"]] = counts.get(r["state"], 0) + 1
    li = "".join('<li><a href="/states/%s/">%s</a> (%d)</li>' % (slug(s), e(NAMES[s]), counts[s]) for s in sorted(counts, key=lambda s: NAMES[s]))
    body = ('<h1>2028 U.S. House races</h1><p>All 435 seats are up. The House now has %d Democrats and %d Republicans. '
            '%d seats are open so far.</p><h2>Races with news</h2>%s<h2>Every district, by state</h2><ul class="cols">%s</ul>') % (
        m["baseD"], m["baseR"], sum(1 for r in hs if r.get("open")), "".join(blocks), li)
    pages["house/"] = page("2028 House Races: Candidates by District", "All 435 U.S. House races in 2028: open seats, retirements and declared candidates.",
                           [home, ("House", None)], body, updated)

    # --- write pages, track lastmod by content hash
    man_path = os.path.join(root, "pages.json")
    man = json.load(open(man_path)) if os.path.exists(man_path) else {}
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    out = {}
    for path, h in pages.items():
        digest = hashlib.sha256(re.sub(r"Data as of [^.]*\.", "", h).encode()).hexdigest()[:16]
        old = man.get(path, {})
        out[path] = {"hash": digest, "lastmod": old["lastmod"] if old.get("hash") == digest else today}
        fp = os.path.join(root, path, "index.html")
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, "w").write(h)
    json.dump(out, open(man_path, "w"), indent=1, sort_keys=True)

    # --- sitemap and robots
    arch = json.load(open(os.path.join(root, "2026/data.json")))["meta"]
    urls = [("", max(v["lastmod"] for v in out.values())), ("2026/", (arch.get("updatedAt") or today)[:10])]
    urls += sorted((p, v["lastmod"]) for p, v in out.items())
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "".join("  <url><loc>%s/%s</loc><lastmod>%s</lastmod></url>\n" % (SITE, p, lm) for p, lm in urls)
    sm += "</urlset>\n"
    open(os.path.join(root, "sitemap.xml"), "w").write(sm)
    open(os.path.join(root, "robots.txt"), "w").write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE)
    print("pages", len(pages), "sitemap urls", len(urls))


if __name__ == "__main__":
    build()
