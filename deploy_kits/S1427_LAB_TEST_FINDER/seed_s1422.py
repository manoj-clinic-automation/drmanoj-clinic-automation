#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""seed_s1422.py <the finance folder> <day:lab no.[:outside lab:expected day]> ...  -- S1421: the reports the owner named at 17:24 and
17:34 and 17:48 on 16-Dec-2026 as still with the lab are put on reception's list ('at reception'; with a lab: 'at that lab, expected ...'; 'given': handed over),
by manoj, exactly as the page's own buttons do. Only the day and the lab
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

if os.environ.get("S1421_NOW"):                                           # the walk's own clock
    import datetime as _dt
    _n = _dt.datetime.fromisoformat(os.environ["S1421_NOW"])
    J.now = lambda: _n
c = J.con()
done = 0
for a in sys.argv[2:]:
    day, no, lab, exp = (a.split(":") + ["", ""])[:4]
    name = "%s no. %s" % (J.dm(day), no)
    x = W._find_day(c, day, no)
    if len(x) != 1:
        print("SEED %s: %s" % (name, "not found" if not x else "%d entries carry this number - left alone" % len(x)))
        continue
    d = x[0]
    o = d["over"]
    was = "not printed in Labmate" if not d["printed"] else "printed"
    if lab == "undo":                                                     # S1422, his 18:11: it was never at reception
        if not d["back"]:
            print("SEED %s: not marked at reception" % name)
        else:
            if d["back"]["kind"] == "kept":
                J.report_kept(c, "manoj", d["sid"], d["bkey"], undo=True)
            n = J.item_of(c, d["sid"], d["bkey"])
            print("SEED %s: %s" % (name, "'at reception' taken back" if not n["back"] else "left as it is - reception itself marked it"))
            done += 0 if n["back"] else 1
        continue
    if lab == "given":                                                     # his 17:48: this one was given
        if o and not d["backlog_given"]:
            print("SEED %s: already given" % name)
            done += 1
            continue
        try:
            J.hand_over(c, "manoj", d["sid"], "मरीज़", bk=d["bkey"])
        except ValueError:
            print("SEED %s: a balance is open on it - reception gives it on the page" % name)
            continue
        n = J.item_of(c, d["sid"], d["bkey"])
        print("SEED %s: %s" % (name, "given (the owner's word)" if n["over"] else "RED - the read back failed"))
        done += 1 if n["over"] else 0
        continue
    if (d["proc"] and d["proc"]["lab"] == lab) if lab else d["back"]:
        print("SEED %s: already on the list (%s)" % (name, was))
        done += 1
        continue
    why = "on no list, or in the lab" if not o else ("counted as given before the start" if d["backlog_given"] else
                                            "marked given by %s at %s" % (o["who"], (o["at"] or "")[5:16]))
    if os.environ.get("SEED_DRY") != "1":
        if lab:
            J.set_place(c, "manoj", d["sid"], d["bkey"], lab, max(exp, J.today()), said="owner 17:34")
        else:
            J.report_kept(c, "manoj", d["sid"], d["bkey"])
        n = J.item_of(c, d["sid"], d["bkey"])
        if n["over"] or not (n["proc"] if lab else n["back"]):
            print("SEED %s: RED - the read back failed" % name)
            continue
    print("SEED %s: put on the list, %s (%s; was %s)" % (name, ("at %s" % lab) if lab else "at reception", was, why))
    done += 1
c.close()
print("SEED %d of %d done" % (done, len(sys.argv) - 2))
