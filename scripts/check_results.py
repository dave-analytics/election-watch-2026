#!/usr/bin/env python3
"""Catch swapped or wrong vote shares: a called winner with a lower share than another party's candidate.

Usage: python3 scripts/check_results.py data.json [2026/data.json ...]
Exit 1 (stop) only when the count is complete or nearly so (reporting >= FULL);
partial counts and races with no reporting figure only print a warning, so
election-night updates are not held up. Races with no winner or no shares are skipped.
"""
import json
import sys

FULL = 95  # percent counted at which a trailing winner is treated as an error


def check(races):
    errors, warnings = [], []
    for r in races:
        w = r.get("winner")
        cs = [c for c in r.get("cands", []) if isinstance(c.get("pct"), (int, float))]
        if not w or len(cs) < 2:
            continue
        mine = [c["pct"] for c in cs if c.get("party") == w]
        other = [c for c in cs if c.get("party") != w]
        if not mine or not other:
            continue
        top = max(other, key=lambda c: c["pct"])
        if top["pct"] <= max(mine):
            continue
        rep = r.get("reporting")
        msg = "%s: called for %s at %s%%, but %s (%s) has %s%% (%s)" % (
            r.get("id"), w, max(mine), top.get("name"), top.get("party"), top["pct"],
            "%s%% counted" % rep if rep is not None else "share counted not recorded")
        (errors if isinstance(rep, (int, float)) and rep >= FULL else warnings).append(msg)
    return errors, warnings


def check_files(paths):
    bad = False
    for p in paths:
        errors, warnings = check(json.load(open(p))["races"])
        for m in warnings:
            print("WARNING %s %s (count not complete or not recorded; check the winner and shares)" % (p, m))
        for m in errors:
            print("ERROR %s %s (count complete; the shares or the winner are wrong)" % (p, m))
        bad = bad or bool(errors)
    return not bad


if __name__ == "__main__":
    sys.exit(0 if check_files(sys.argv[1:] or ["data.json"]) else 1)
