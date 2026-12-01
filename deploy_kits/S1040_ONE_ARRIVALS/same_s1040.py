#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  same_s1040.py · kit S1040_ONE_ARRIVALS · READ ONLY on a COPY (never the live file).
#  python3 same_s1040.py <finance dir> <finance.db copy> <spine.db> <out.json> [--none]
#  Every item of Marg's newest stock list: the arrivals (scan_arrivals since the closing), the taps, the shelf's arrived, and the order list's
#  on-the-way -- written to out.json. Run once with the FROM modules and once with the S1040 modules: with --none (no scan waiting) the two
#  must be EQUAL; without it (the real scans) the differences are the bills S1040 now counts -- listed by the installer, never judged here.
# =============================================================================
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]
FIN, DB, SPDB, OUT = [os.path.abspath(a) for a in sys.argv[1:5]]
NONE = "--none" in sys.argv
os.environ.update(FINANCE_DB=DB, SPINE_DB=SPDB, ORDER_PUSH_NONE="1")
sys.path.insert(0, FIN)
import stock_figure as SF        # noqa: E402
import stock_watch as SWm        # noqa: E402
import order_rules as OR         # noqa: E402
if NONE:
    import provisional_s781 as PV                             # noqa: E402
    PV.provisional = lambda *a, **k: []
c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
c.row_factory = sqlite3.Row
sw = SWm.Spine()
ctx = SF.Ctx(c, sw, read_only=True)
today = SF.today()
asof = c.execute("SELECT MAX(as_on) FROM stock_snapshot").fetchone()[0]
items = sorted({r[0] for r in c.execute("SELECT item FROM stock_snapshot WHERE as_on=?", (asof,))})
cap = SF.capture_at(sw, today.isoformat(), ctx) or {}
since = cap.get("stamp_iso") or ""
out = dict(items={}, on_order={}, since=since)
for it in items:
    try:
        out["items"][it] = [round(float(SF.scan_arrivals(c, sw, it, since, ctx) or 0), 3), round(float(SF.taps(c, sw, it, since, ctx) or 0), 3)]
    except Exception as e:                                    # noqa: BLE001
        out["items"][it] = ["err", repr(e)[:80]]
try:
    out["on_order"] = {k: v.get("units") for k, v in OR._on_order_units(c, today, "count").items()}
except Exception as e:                                        # noqa: BLE001
    out["on_order"] = {"err": repr(e)[:80]}
json.dump(out, open(OUT, "w"), sort_keys=True)
print("SAME-DUMP %d items · on the way %d · since %s" % (len(out["items"]), len(out["on_order"]), since))
