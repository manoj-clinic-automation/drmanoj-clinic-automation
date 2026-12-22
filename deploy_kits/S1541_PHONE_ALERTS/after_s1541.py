#!/usr/bin/env python3
"""after_s1541.py -- once: which of MyOperator's calls the reception phone's own recorder holds, and whose name MyOperator gives them. Times and agents only; kept as phone_rec.db kv md_note."""
import datetime as dt, os, sys
PD = os.environ.get("PD", "/root/portal")
sys.path.insert(0, PD)
import phone_alert as A
import phone_rec as Q
Q.init()
c = Q.con()
mo = A.mo_calls("2026-12-21") or []
out = ["S1541 the phone's recordings beside MyOperator's calls"]
for r in c.execute("SELECT at FROM leftout WHERE key IN (SELECT key FROM leftmy) UNION SELECT at FROM rec WHERE at>='2026-12-21' ORDER BY at").fetchall():
    t = dt.datetime.strptime(r[0], Q.FMT)
    m = [x for x in mo if x[0] - dt.timedelta(seconds=10) <= t <= x[1] + dt.timedelta(seconds=5)]
    out.append("%s %s" % (r[0][8:], " / ".join("%s from %s" % (x[3] or "no agent", x[0].strftime("%H:%M:%S")) for x in m) or "no MyOperator call"))
out += ["ANSWERED AT MYOPERATOR"] + ["%s to %s %s" % (x[0].strftime("%d %H:%M:%S"), x[1].strftime("%H:%M:%S"), x[3] or "no agent") for x in sorted(mo)]
Q.put_kv(c, "md_note", "\n".join(out))
c.close()
print("AFTER ok, %d lines" % len(out))
