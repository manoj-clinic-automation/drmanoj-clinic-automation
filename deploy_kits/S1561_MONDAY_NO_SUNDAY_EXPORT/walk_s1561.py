#!/usr/bin/env python3
"""walk_s1561.py -- S1561: old and new calls_staff.py differ by that one line, and the line answers as he said. Run outside the repository."""
import datetime as dt, difflib, sys, re
old, new = open(sys.argv[1], encoding="utf-8").read(), open(sys.argv[2], encoding="utf-8").read()
ok = bad = 0
def chk(c, w):
    global ok, bad
    print(("  ok  " if c else "  RED ") + w); ok += c; bad += (not c)
d = [l for l in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
chk(len([l for l in d if l.startswith("-")]) == 1 and len([l for l in d if l.startswith("+")]) == 2, "one line out, two in, nothing else changed")
def line_of(src):
    m = [l.strip() for l in src.splitlines() if 'out["carry_visits_ok"] = bool(' in l][0]
    pre = [l.strip() for l in src.splitlines() if l.strip().startswith("need = yday")]
    return pre, m.split("=", 1)[1].split("#")[0].strip()
def ask(src, today, thr):
    pre, expr = line_of(src)
    env = {"_dt": dt, "yday": today - dt.timedelta(days=1), "thr": thr, "visits": {"ok": True}}
    for p in pre: exec(p.split("#")[0], env)
    return eval(expr, env)
D = dt.date
mon, tue, sat, sun = D(2026, 12, 21), D(2026, 12, 22), D(2026, 12, 19), D(2026, 12, 20)
chk(ask(old, mon, sat) is False, "control: the OLD line on a Monday with Saturday's export -> 'not up to date' (the false warning)")
chk(ask(new, mon, sat) is True, "NEW: Monday with Saturday's export -> up to date")
chk(ask(new, mon, sun) is True and ask(old, mon, sun) is True, "a Sunday export that did come still counts (both)")
chk(ask(new, mon, D(2026, 12, 18)) is False, "Monday with only Friday's export -> still warns")
chk(ask(new, tue, sat) is False and ask(old, tue, sat) is False, "Tuesday with Saturday's export -> still warns (Monday's is missing)")
chk(ask(new, tue, mon) is True, "Tuesday with Monday's export -> up to date")
chk(ask(new, D(2026, 12, 27), D(2026, 12, 26)) is True, "Sunday the 27th asks for Saturday the 26th, as before")
print("WALK %d green, %d red" % (ok, bad)); sys.exit(1 if bad else 0)
