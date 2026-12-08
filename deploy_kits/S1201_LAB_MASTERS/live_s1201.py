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

MIN_TEST, MIN_MATCH, MIN_PKG = 300, 30, 30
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
lt = [x for x in lm if x["kind"] != "package"]
lp = [x for x in lm if x["kind"] == "package"]
print("LIVE Labmate copy %s (as of %s): tests %d (with a charge %d) . packages %d; billed in 24 months %s" % (
    meta.get("copy"), meta.get("asof"), len(lt), sum(1 for x in lt if x.get("rate")), len(lp), m["tiles"]["lm_tests"]))
print("LIVE tests on the page %d (waiting %d . all agree %d . agreed %d); card tests %d, meeting a Labmate test %d, with "
      "Labmate's rate %d" % (len(m["tests"]), st["waiting"], st["same"], st["agreed"], len(card), len(met), len(rated)))
print("LIVE packages %d (waiting %d . agree %d . agreed %d; met to a Labmate package %d); other Labmate packages %d; report "
      "times %d; web vendor lines %d" % (len(m["pkgs"]), pst["waiting"], pst["same"], pst["agreed"],
                                        sum(1 for d in m["pkgs"] if d.get("lm")), len(m["lm_other"]), len(m["tat"]),
                                        len(m["vendor"])))
bad = []
if len(lt) < MIN_TEST:
    bad.append("Labmate tests %d (at least %d wanted)" % (len(lt), MIN_TEST))
if len(lp) < MIN_PKG:
    bad.append("Labmate packages %d (at least %d wanted)" % (len(lp), MIN_PKG))
if not m["active_known"]:
    bad.append("the bills of the last 24 months could not be read")
if len(met) < MIN_MATCH:
    bad.append("only %d card tests meet a Labmate test (at least %d wanted)" % (len(met), MIN_MATCH))
if bad:
    print("RED " + "; ".join(bad))
    sys.exit(1)
print("GREEN the page's Labmate side is proven on the live shape")
