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
import datetime, hashlib, html, json, os, re, sys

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
        if c.get("note"): rows[-1] = rows[-1][:-5] + '<br><small class="m">%s</small></li>' % e(c["note"])
    outs = []
    for o in r.get("out", []):
        when = fmt_date(o.get("date"))
        outs.append('<li><s>%s</s> <span class="p p%s">%s</span><br><small>%s%s%s</small></li>' % (
            e(o["name"]), e(o["party"]), party(o["party"]), e(OUT.get(o.get("reason"), (o.get("reason") or "Out").capitalize())),
            " · " + when if when else "", src(o)))
        if o.get("note"): outs[-1] = outs[-1][:-5] + '<br><small class="m">%s</small></li>' % e(o["note"])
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


# Share image: set to a path (e.g. "/og.png") only after Dave approves it.
OG_IMAGE = "/og.png"
FAVICON = "/favicon.svg"


def head_tags(title, desc, path):
    """Canonical, Open Graph and Twitter tags for one page (path like "states/ohio/" or "")."""
    url = "%s/%s" % (SITE, path)
    t = ['<link rel="canonical" href="%s">' % e(url),
         '<meta property="og:type" content="website">',
         '<meta property="og:site_name" content="Election Watch 2028">',
         '<meta property="og:title" content="%s">' % e(title),
         '<meta property="og:description" content="%s">' % e(desc),
         '<meta property="og:url" content="%s">' % e(url),
         '<meta name="twitter:card" content="%s">' % ("summary_large_image" if OG_IMAGE else "summary"),
         '<meta name="twitter:title" content="%s">' % e(title),
         '<meta name="twitter:description" content="%s">' % e(desc)]
    if OG_IMAGE:
        t += ['<meta property="og:image" content="%s%s">' % (SITE, OG_IMAGE), '<meta property="og:image:width" content="1200">',
              '<meta property="og:image:height" content="630">', '<meta name="twitter:image" content="%s%s">' % (SITE, OG_IMAGE)]
    if FAVICON:
        t.append('<link rel="icon" href="%s">' % FAVICON)
    return "\n".join(t)


def state_links(current=None):
    return " · ".join(e(NAMES[s]) if s == current else '<a href="/states/%s/">%s</a>' % (slug(s), e(NAMES[s]))
                      for s in sorted(NAMES, key=lambda s: NAMES[s]))



# Wording approved by Dave on 2026-12-25. Change it only with his approval.
HOW_WE_TRACK = """<h1>How we track candidates</h1>
<p>Election Watch 2028 lists who is running for President, U.S. Senate, U.S. House and Governor in 2028. This page explains what each label means and where the information comes from.</p>
<h2>What the labels mean</h2>
<ul>
<li><b>Declared:</b> the person has announced a run, confirmed by a named source or a Federal Election Commission (FEC) filing. When someone has filed but says it isn\u2019t an announcement, or we can\u2019t find one, we list them as considering or add a note to the race.</li>
<li><b>Considering:</b> the person has been named in news reports as a possible candidate, has said they are thinking about running, or has formed an exploratory committee.</li>
<li><b>Not running:</b> the person has declined, withdrawn, retired or is running for a different office. They stay on the page, struck through.</li>
<li><b>Incumbent status:</b> whether the current officeholder is running again, is not running, is term-limited or has not announced.</li>
</ul>
<h2>Where the information comes from</h2>
<p>We look first to FEC filings, state election offices and candidates\u2019 own announcements, then to major news organizations. Our first list was built partly from Wikipedia, which we now use only for leads to check. Where we have a source link, it is shown next to the person\u2019s name.</p>
<h2>When reports conflict</h2>
<p>If a report is thin, secondhand or contradicted, we don\u2019t change anyone\u2019s status. We add a note to that race and update it once a source confirms.</p>
<h2>How often it is updated</h2>
<p>News is checked every day, and every race is scheduled for review once every 30 days. Research and updates are done with the help of AI tools. Each page shows the date it last changed.</p>
<h2>What we don\u2019t do</h2>
<p>We don\u2019t rate races, predict winners, endorse candidates or publish polls.</p>
<h2>On election night</h2>
<p>A race is marked called only when AP, NBC, CNN, Fox News, ABC, CBS or Decision Desk HQ has called it.</p>"""

UPDATED = "@@UPDATED@@"  # replaced with the page's own last-changed date when written


def jsonld(obj):
    return '<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def breadcrumbs(crumbs, path):
    items = []
    for i, (name, u) in enumerate(crumbs, 1):
        items.append({"@type": "ListItem", "position": i, "name": name, "item": SITE + (u if u else "/" + path)})
    return jsonld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items})


def website():
    return jsonld({"@context": "https://schema.org", "@type": "WebSite", "name": "Election Watch 2028", "url": SITE + "/"})


def page(title, desc, crumbs, body, updated, path, current=None):
    nav = " › ".join('<a href="%s">%s</a>' % (e(u), e(t)) if u else e(t) for t, u in crumbs)
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
%s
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
<p class="m">Last updated %s</p>
%s
<footer><p>Last updated %s. Candidates are listed as declared only with a named source or an FEC filing.</p>
<p><a href="/">Live tracker</a> · <a href="/president/">President</a> · <a href="/senate/">Senate</a> · <a href="/governor/">Governor</a> · <a href="/house/">House</a> · <a href="/states/">All states</a> · <a href="/how-we-track/">How we track candidates</a></p>
<p>States: %s</p></footer>
</main>
</body>
</html>
""" % (e(title), e(desc), head_tags(title, desc, path) + "\n" + breadcrumbs(crumbs, path), nav, UPDATED, body, UPDATED, state_links(current))


def build_2026(root):
    """Fill the static results block and share tags in the hand-written 2026 archive page."""
    p = os.path.join(root, "2026/index.html")
    if not os.path.exists(p):
        return
    d = json.load(open(os.path.join(root, "2026/data.json")))
    asof = fmt_date(d["meta"]["updatedAt"][:10])
    by = {}
    for r in d["races"]:
        by.setdefault(r["state"], []).append(r)
    order = {"senate": 0, "governor": 1, "house": 2}

    def row(r):
        label = {"senate": "U.S. Senate" + (" (special)" if r.get("special") else ""), "governor": "Governor"}.get(r["chamber"])
        if not label:
            label = "House, at-large" if not r.get("district") else "House district %d" % r["district"]
        cs = sorted(r.get("cands", []), key=lambda c: -(c.get("pct") or 0))
        w = next((c for c in cs if c.get("party") == r.get("winner")), None)
        name = "%s (%s)" % (e(w["name"]), e(r["winner"])) if w else e(party(r.get("winner")))
        flip = " · flipped %s→%s" % (e(r["incParty"]), e(r["winner"])) if r.get("flip") and r.get("incParty") else ""
        shares = ", ".join("%s %s%%" % (e(c["name"]), c["pct"]) for c in cs[:2] if c.get("pct") is not None)
        rep = r.get("reporting")
        counted = " (%s%% counted)" % rep if rep is not None else " (share counted not recorded)"
        return '<tr><td>%s</td><td><b>%s</b>%s</td><td>%s</td></tr>' % (label, name, flip, (shares + counted) if shares else "")

    out = ['<section class="sr" id="results-by-state" aria-labelledby="sr-h"><style>'
           '.sr h2{font-size:20px;margin:0 0 6px}.sr h3{font-size:15px;margin:22px 0 6px}.sr p{color:var(--muted);margin:4px 0;max-width:80ch}'
           '.sr table{width:100%;border-collapse:collapse;font-size:14px}.sr td{padding:5px 8px 5px 0;border-top:1px solid var(--line-soft);vertical-align:top}'
           '.sr td:first-child{white-space:nowrap;color:var(--muted);width:11em}.sr td:last-child{color:var(--muted)}'
           '.sr nav{display:flex;flex-wrap:wrap;gap:4px 10px;font-size:13px}.sr a{color:var(--muted)}'
           '@media(max-width:600px){.sr td{display:block;border:0;padding:1px 0}.sr tr{display:block;border-top:1px solid var(--line-soft);padding:6px 0}.sr td:first-child{width:auto}}</style>',
           '<h2 id="sr-h">2026 results by state</h2>',
           '<p>Final calls for all 35 Senate, 435 House and 36 governor races. Senate 56 D, 44 R; House 260 D, 175 R; governors 24 D, 12 R of the 36 races up. '
           'Calls are NBC News projections, except Louisiana&#8217;s Dec 12 House runoffs, set from AP results.</p>',
           '<p>Vote shares are unofficial counts recorded when each race was called, shown with the share of votes counted at that time. '
           'Only the winners are final; certified totals come from each state&#8217;s election office.</p>',
           '<p>Data as of %s.</p>' % asof,
           '<nav aria-label="States">%s</nav>' % " ".join('<a href="#r-%s">%s</a>' % (st.lower(), st) for st in sorted(by, key=lambda s: NAMES[s]))]
    for st in sorted(by, key=lambda s: NAMES[s]):
        rs = sorted(by[st], key=lambda r: (order[r["chamber"]], r.get("district") or 0))
        out.append('<h3 id="r-%s">%s</h3><table>%s</table>' % (st.lower(), e(NAMES[st]), "".join(row(r) for r in rs)))
    out.append('</section>')

    h = open(p).read()
    title = html.unescape(re.search(r"<title>(.*?)</title>", h).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="(.*?)">', h).group(1))
    crumbs = [("Election Watch 2028", "/"), ("2026 results", None)]
    for name, body in (("head", "\n" + head_tags(title, desc, "2026/") + "\n" + breadcrumbs(crumbs, "2026/") + "\n"),
                       ("results", "\n" + "\n".join(out) + "\n  ")):
        h = re.sub(r"<!--%s:start-->.*?<!--%s:end-->" % (name, name),
                   lambda m, name=name, body=body: "<!--%s:start-->%s<!--%s:end-->" % (name, body, name), h, flags=re.S)
    open(p, "w").write(h)


def build(data_path="data.json", root="."):
    import check_results  # stop before writing any page if a complete count contradicts its winner
    if not check_results.check_files([os.path.join(root, f) for f in (data_path, "2026/data.json")
                                      if os.path.exists(os.path.join(root, f))]):
        sys.exit("Build stopped: fix the races listed above.")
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
        has = [lab for ch, lab in (("senate", "Senate"), ("governor", "Governor"), ("house", "House"))
               if any(r["chamber"] == ch and r["state"] == st for r in races)]
        kinds = ", ".join(has[:-1]) + " and " + has[-1] if len(has) > 1 else (has[0] if has else "")
        title = "%s 2028 Elections: %s" % (n, kinds + " Candidates" if kinds else "Presidential Race")
        nseat = len(hs)
        items = (["U.S. Senate"] if "Senate" in has else []) + (["governor"] if "Governor" in has else []) \
            + (["%d House seat%s" % (nseat, "" if nseat == 1 else "s")] if nseat else []) + ["the presidential race"]
        listed = items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
        desc = "Who is running in %s%s in 2028: candidates for %s%s, with dates and sources." % (
            "the " if st == "DC" else "", n, listed, "" if nseat or has else " (%d electoral votes)" % pr["ev"])
        pages["states/%s/" % slug(st)] = page(title, desc, [home, ("States", "/states/"), (n, None)], "".join(parts), updated,
                                               "states/%s/" % slug(st), st)

    # --- states index
    li = "".join('<li><a href="/states/%s/">%s</a></li>' % (slug(s), e(NAMES[s])) for s in sorted(NAMES, key=lambda s: NAMES[s]))
    pages["states/"] = page("2028 Elections by State", "2028 Senate, governor and House candidates for every state and DC.",
                            [home, ("States", None)], '<h1>2028 elections by state</h1><ul class="cols">%s</ul>' % li, updated, "states/")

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
                               [home, ("President", None)], "".join(body), updated, "president/")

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
                           [home, (label, None)], head + "".join(blocks), updated, path)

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
                           [home, ("House", None)], body, updated, "house/")

    # --- method page
    pages["how-we-track/"] = page("How We Track 2028 Candidates",
                                  "What declared, considering and not running mean on Election Watch 2028, where the information comes from and how often it is updated.",
                                  [home, ("How we track candidates", None)], HOW_WE_TRACK, updated, "how-we-track/")

    # --- home page (index.html is hand-written; only the marked blocks are generated)
    ip = os.path.join(root, "index.html")
    ih = open(ip).read()
    htitle = re.search(r"<title>(.*?)</title>", ih).group(1)
    hdesc = re.search(r'<meta name="description" content="(.*?)">', ih).group(1)
    block = lambda name, s: re.sub(r"<!--%s:start-->.*?<!--%s:end-->" % (name, name),
                                   lambda m: "<!--%s:start-->%s<!--%s:end-->" % (name, s, name), ih, flags=re.S)
    ih = block("head", "\n" + head_tags(html.unescape(htitle), html.unescape(hdesc), "") + "\n" + website() + "\n")
    ih = block("updated", "Last updated " + updated)
    ih = block("links", '\n    <span>Pages: <a href="/president/">President</a> · <a href="/senate/">Senate</a> · <a href="/governor/">Governor</a> · '
               '<a href="/house/">House</a> · <a href="/states/">All states</a> · <a href="/2026/">2026 results</a> · <a href="/how-we-track/">How we track candidates</a></span>\n'
               '    <span>States: %s</span>\n    ' % state_links())
    open(ip, "w").write(ih)

    # --- write pages, track lastmod by content hash
    man_path = os.path.join(root, "pages.json")
    man = json.load(open(man_path)) if os.path.exists(man_path) else {}
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    out = {}
    for path, h in pages.items():
        digest = hashlib.sha256(h.encode()).hexdigest()[:16]
        old = man.get(path, {})
        out[path] = {"hash": digest, "lastmod": old["lastmod"] if old.get("hash") == digest else today}
        h = h.replace(UPDATED, fmt_date(out[path]["lastmod"]))
        fp = os.path.join(root, path, "index.html")
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, "w").write(h)
    json.dump(out, open(man_path, "w"), indent=1, sort_keys=True)

    build_2026(root)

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
