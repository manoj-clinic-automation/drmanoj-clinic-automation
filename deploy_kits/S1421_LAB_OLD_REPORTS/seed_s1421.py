#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""seed_s1421.py <the finance folder> <day:lab no.> ...  -- S1421: the reports the owner named at 17:24 on 16-Dec-2026 as still
with the lab are put on reception's list ('kept', by manoj), exactly as the page's own 'हमारे पास है' does. Only the day and the lab
number are named here and printed. One already on the list is left alone; a number that finds none, or more than one, is only said.
SEED_DRY=1: writes nothing."""
import os
import sys

FIN = os.path.abspath(sys.argv[1])
sys.path.insert(0, FIN)
if "finance_app" not in sys.modules:
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {}
    sys.modules["finance_app"] = fa
import lab_journey as J                                                   # noqa: E402
import lab_journey_web as W                                               # noqa: E402

c = J.con()
done = 0
for a in sys.argv[2:]:
    day, no = a.split(":")
    name = "%s no. %s" % (J.dm(day), no)
    x = W._find_day(c, day, no)
    if len(x) != 1:
        print("SEED %s: %s" % (name, "not found" if not x else "%d entries carry this number - left alone" % len(x)))
        continue
    d = x[0]
    o = d["over"]
    was = "not printed in Labmate" if not d["printed"] else "printed"
    if not o and (d["kept"] or day >= J.backlog_cut()):
        print("SEED %s: already on the list (%s)" % (name, was))
        done += 1
        continue
    why = "never on the list" if not o else ("counted as given before the start" if d["backlog_given"] else
                                            "marked given by %s at %s" % (o["who"], (o["at"] or "")[5:16]))
    if os.environ.get("SEED_DRY") != "1":
        J.report_kept(c, "manoj", d["sid"], d["bkey"])
        if not J.item_of(c, d["sid"], d["bkey"])["kept"]:
            print("SEED %s: RED - the read back failed" % name)
            continue
    print("SEED %s: put on the list (%s; was %s)" % (name, was, why))
    done += 1
c.close()
print("SEED %d of %d on the list" % (done, len(sys.argv) - 2))
