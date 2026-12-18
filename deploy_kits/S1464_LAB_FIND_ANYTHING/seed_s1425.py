#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""seed_s1425.py <the finance folder> <day:lab no.> ...  -- S1425 (F-2260): a report written as given WHOLE although Labmate holds no
result for one of its slow or outside tests. The bills named here are put back on the list for that test only, exactly as the page now
does it by itself. Others of the same kind since the journey began are only COUNTED and named by day and lab number, never touched.
Nothing but the day and the number is printed. SEED_DRY=1: writes nothing. A second run changes nothing."""
import datetime as dt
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
if os.environ.get("S1425_NOW"):                                           # the walk's own clock
    _n = dt.datetime.fromisoformat(os.environ["S1425_NOW"])
    J.now = lambda: _n


def lost(c, d):
    """The tests that went off the list with the rest: given whole, no tap that the paper had come, no result in Labmate."""
    o = d["over"]
    if not o or d.get("backlog_given") or not d["bill"]:
        return []
    if any(e["kind"] in ("out_back", "made", "kept") and e["id"] < o["id"] for e in d["events"]):
        return []
    return J.still_to_come(c, dict(d, over=None, part=None, outs={}, left=[], back=None, made=None))[0]


c = J.con()
want, done = [a.split(":") for a in sys.argv[1:][1:]], 0
for day, no in want:
    name = "%s no. %s" % (J.dm(day), no)
    x = W._find_day(c, day, no)
    if len(x) != 1:
        print("SEED %s: %s" % (name, "not found" if not x else "%d entries carry this number - left alone" % len(x)))
        continue
    d = x[0]
    left = lost(c, d)
    if not d["over"]:
        print("SEED %s: on the list already" % name)
        done += 1
    elif not left:
        print("SEED %s: left alone - nothing of it is without a result" % name)
    elif os.environ.get("SEED_DRY") == "1":
        print("SEED %s: would go back on the list for %s" % (name, ", ".join(n for _k, n in left)))
        done += 1
    else:
        J.part_left(c, "manoj", d["sid"], d["bkey"], ", ".join(n for _k, n in left), [k for k, _n2 in left])
        n = J.item_of(c, d["sid"], d["bkey"])
        ok = bool(n and not n["over"] and n["part"])
        print("SEED %s: %s" % (name, "back on the list for %s" % ", ".join(z for _k, z in left) if ok else "RED - the read back failed"))
        done += 1 if ok else 0
k, t, others = dt.date.fromisoformat(max(J.backlog_cut(), (dt.date.fromisoformat(J.today()) - dt.timedelta(days=30)).isoformat())), J.today(), []
while k.isoformat() <= t:
    day = k.isoformat()
    for b in [b for bl in J.day_bills(c, day).values() for b in bl]:
        d = J.item_of(c, None, b["key"])
        if d and lost(c, d) and [day, J.norm_num(d["lab_no"])] not in want:
            others.append("%s no. %s" % (J.dm(day), d["lab_no"]))
    k += dt.timedelta(days=1)
print("SEED others given whole with a test that has no result in Labmate (not touched): %d%s" % (len(others), " - " + ", ".join(others[:12]) if others else ""))
print("SEED %d of %d done" % (done, len(want)))
c.close()
