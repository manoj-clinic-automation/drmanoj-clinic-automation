#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1201.py -- S1201_LAB_MASTERS, the install's [5/6]: the page's model drawn on the LIVE lab.db, read-only, after
lab_masters.py's first load. Proves on the live shape what the page relies on (F-2076): Labmate's TEST was read, its code,
name and rate columns were found by name, and enough of the walk-in card's tests meet a Labmate test. Prints counts and
column names only -- master data, never a patient field.   python3 live_s1201.py <finance dir> <lab.db>"""
import sys

FIN, LDB = sys.argv[1], sys.argv[2]
sys.path.insert(0, FIN)
import lab_masters_page as P                                              # noqa: E402

import os                                                                 # noqa: E402

P.SOURCES = os.path.join(os.path.dirname(os.path.abspath(LDB)), "masters", "masters_sources.json")

MIN_TEST, MIN_MATCH = 300, 30
c = P.con_ro(LDB)
try:
    lm, used, meta = P.labmate(c)
    m = P.model(c)
finally:
    c.close()
card = [t for t in m["tests"] if t.get("card") is not None or t.get("card_text")]
met = [t for t in card if t.get("lm_code") or t.get("lm") is not None]
rated = [t for t in met if t.get("lm") is not None]
st = {s: sum(t["state"] == s for t in m["tests"]) for s in ("waiting", "same", "agreed")}
pst = {s: sum(d["state"] == s for d in m["pkgs"]) for s in ("waiting", "same", "agreed")}
print("LIVE Labmate copy %s (as of %s): TEST %d rows; columns used %s" % (
    meta.get("copy"), meta.get("asof"), len(lm), " . ".join("%s=%s" % kv for kv in sorted(used.items())) or "none"))
print("LIVE tests on the page %d (waiting %d . all agree %d . agreed %d); card tests %d, meeting a Labmate test %d, with "
      "Labmate's rate %d" % (len(m["tests"]), st["waiting"], st["same"], st["agreed"], len(card), len(met), len(rated)))
print("LIVE packages %d (waiting %d . agree %d . agreed %d); report times %d; web vendor lines %d; to change in Labmate %d"
      % (len(m["pkgs"]), pst["waiting"], pst["same"], pst["agreed"], len(m["tat"]), len(m["vendor"]), len(m["labmate"])))
bad = []
if len(lm) < MIN_TEST:
    bad.append("TEST has %d rows (at least %d wanted)" % (len(lm), MIN_TEST))
for f in ("code", "name", "rate"):
    if f not in used:
        bad.append("Labmate's %s column not found by name" % f)
if len(met) < MIN_MATCH:
    bad.append("only %d card tests meet a Labmate test (at least %d wanted)" % (len(met), MIN_MATCH))
if bad:
    print("RED " + "; ".join(bad))
    sys.exit(1)
print("GREEN the page's Labmate side is proven on the live shape")
