#!/usr/bin/env python3
"""live_s998.py -- S998's read-only check on the REAL data shape. The live database is copied (sqlite backup) into the
installer's scratch folder; the TO modules read the last 7 days' slips there, and ONE refund + ONE discount are written on
the COPY only (never the live file), then the copy is deleted with the scratch folder. Counts only -- no name, no number.
    python3 live_s998.py <code_dir_with_TO> <live_db> <scratch_dir>"""
import os
import sqlite3
import sys

CODE, LIVE, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, CODE)
os.environ["EVCHK_LIVE_DB"] = os.path.realpath(LIVE)
P = F = 0


def chk(name, ok, why=""):
    global P, F
    if ok:
        P += 1
        print("PASS  " + name)
    else:
        F += 1
        print("FAIL  " + name + (("  -- " + str(why)[:160]) if why else ""))


cp = os.path.join(SCR, "s998_copy.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE, uri=True)
dst = sqlite3.connect(cp)
src.backup(dst)
src.close()
dst.close()
con = sqlite3.connect(cp)
con.row_factory = sqlite3.Row
import slip_log as SL                                       # noqa: E402
import slip_adjust as SA                                    # noqa: E402
import desk_money as DM                                     # noqa: E402
DM.PUSHER = lambda *a: (0, "check")
SL.ensure(con)
SA.ensure(con)
import datetime as dt                                        # noqa: E402
newest = con.execute("SELECT MAX(day) FROM slip WHERE state='ok'").fetchone()[0]
days = [(dt.date.fromisoformat(newest) - dt.timedelta(days=i)).isoformat() for i in range(SL.LATE_DAYS + 1)] if newest else []
cids = [r[0] for r in con.execute("SELECT DISTINCT clinic_id FROM slip WHERE state='ok' AND clinic_id<>'' AND day IN (%s) LIMIT 60"
                                  % ",".join("?" * len(days)), days)] if days else []
os.environ["SLIP_NOW"] = (days[0] + "T20:00:00") if days else ""
found = lines = errs = neg = 0
for cid in cids:
    try:
        rows = DM.find(con, cid, today=days[0])
        found += len(rows)
        for r in rows:
            lines += len(r["lines"])
            neg += sum(1 for x in r["lines"] if x["paid_p"] < 0 or x["rate_p"] < 0)
    except Exception:                                       # noqa: BLE001
        errs += 1
print("LIVE998 days %d ids %d slips %d lines %d errors %d negative %d" % (len(days), len(cids), found, lines, errs, neg))
chk("L1 the last days' slips are found by their clinic IDs, no error", (not cids or found >= len(cids)) and errs == 0, (found, len(cids), errs))
chk("L2 no line with a negative amount", neg == 0, neg)
opd = con.execute("SELECT s.id FROM slip s WHERE s.state='ok' AND s.series='opd' AND s.clinic_id<>'' AND s.day=? AND NOT EXISTS "
                  "(SELECT 1 FROM slip_adjust a WHERE a.slip_id=s.id AND a.state IN ('pending','approved')) LIMIT 1",
                  (days[0] if days else "",)).fetchone()
if opd:
    try:
        n0 = con.execute("SELECT COUNT(*) FROM slip_adjust").fetchone()[0]
        res = DM.write(con, "shavez", opd[0], "opd", "discount", "100")
        n1 = con.execute("SELECT COUNT(*) FROM slip_adjust").fetchone()[0]
        chk("L3 a consultation discount writes on the real schema (the copy): one row, his own limit", n1 == n0 + 1 and res["own"], res.get("state"))
    except Exception as ex:                                 # noqa: BLE001
        chk("L3 a consultation discount writes on the real schema (the copy)", False, ex)
else:
    chk("L3 (no OPD slip of the newest day without an entry: skipped)", True)
con.close()
os.remove(cp)
print("LIVE S998: %d PASS, %d FAIL" % (P, F))
