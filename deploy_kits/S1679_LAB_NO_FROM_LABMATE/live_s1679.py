#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1679.py <code dir> -- S1679: yesterday's missed entries read once on a COPY of today's lab.db (LAB_DB / FIN_DB point at the copies;
the installer removes them). No name: Lab No., the tab, an IPD by its last 4. Prints 'LIVE ...' lines; exit 1 if it cannot run."""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.abspath(sys.argv[1]))
import types                                                                # noqa: E402

fa = types.ModuleType("finance_app")
fa.current_user = lambda: {}
sys.modules["finance_app"] = fa
import lab_staff as LS                                                      # noqa: E402
import lab_journey as J                                                     # noqa: E402

LS._fin_db = lambda: sqlite3.connect("file:%s?mode=ro" % J.FIN_DB, uri=True, timeout=10)
import lab_missed_tap as T                                                  # noqa: E402

c = J.con()
try:
    for day in (T._yesterday(), J.today()):
        xs = T.items(c, day)
        print("LIVE %s: %d missed" % (day, len(xs)))
        for x in xs[:10]:
            num = ("IPD …%s" % str(x["ipd"])[-4:]) if x["ipd"] and x["kind"] not in ("lab", "dth_opd") else (
                "slip %s" % x["slip"] if x["slip"] else "-")
            print("LIVE   Lab No. %s . %s . %s%s . %s" % (x["lab_no"], T.KIND_EN[x["kind"]], num, "" if x["sure"] else " (tab a guess)",
                                                     "button" if x["url"] else "no button"))
    import lab_labno as N                                                   # noqa: E402
    print("LIVE the form's ask on: %d entries of today" % len(J.samples(c, day=J.today()) if hasattr(J, "samples") else []))
finally:
    c.close()
