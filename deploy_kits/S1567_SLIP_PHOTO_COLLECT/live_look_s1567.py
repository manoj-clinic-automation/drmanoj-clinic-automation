#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_look_s1567.py -- S1567_SLIP_PHOTO_COLLECT: the new lab_slip.py on a COPY of the live lab.db: the new column added, reception's slips found as before,
every collector's entry of the last 14 days looked up. COUNTS ONLY.   python3 -B live_look_s1567.py <to/> <live lab files> <live lab.db> <live finance.db> <scratch>"""
import datetime as dt
import os
import sqlite3
import sys

TO, LIVE, LDB, FDB, SCR = [os.path.abspath(x) for x in sys.argv[1:6]]
cp = os.path.join(SCR, "lab_copy.db")
src = sqlite3.connect("file:%s?mode=ro" % LDB, uri=True, timeout=30)
dst = sqlite3.connect(cp)
src.backup(dst)
src.close()
dst.close()
os.environ.update(LAB_DB=cp, LAB_HOME=SCR, FIN_DB=FDB)
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
try:
    import lab_journey as J
    import lab_staff as LS
    import lab_slip as SL
    fin = sqlite3.connect("file:%s?mode=ro" % FDB, uri=True, timeout=30)
    LS._fin_db = lambda: fin
    c = J.con(cp)
    had = [r[1] for r in c.execute("PRAGMA table_info(lab_slip)")] if J.has(c, "lab_slip") else []
    n0 = c.execute("SELECT COUNT(*) FROM lab_slip").fetchone()[0] if had else 0
    SL.ensure(c)
    cols = [r[1] for r in c.execute("PRAGMA table_info(lab_slip)")]
    live_ = SL.rows(c)
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=14)).isoformat()
    col = c.execute("SELECT id, sample_id, bkey, kind FROM lab_collect WHERE day>=? ORDER BY id", (since,)).fetchall() if J.has(c, "lab_collect") else []
    found = sum(1 for _i, s, b, _k in col if SL.of(c, {"sid": s, "bkey": b}))
    rec = sum(1 for r in live_ if SL.of(c, {"sid": r["sid"], "bkey": r["bkey"]}) and (r["sid"] or r["bkey"]))
    kinds = {}
    for _i, _s, _b, k in col:
        kinds[k] = kinds.get(k, 0) + 1
    print("LIVE lab_slip: %d rows before, %d after; collect_id %s" % (n0, c.execute("SELECT COUNT(*) FROM lab_slip").fetchone()[0], "added" if "collect_id" in cols and "collect_id" not in had else "there" if "collect_id" in had else "MISSING"))
    print("LIVE reception's photos shown now: %d, each still found: %d" % (len(live_), rec))
    print("LIVE collectors' entries of 14 days: %d (%s), a photo found for %d" % (len(col), ", ".join("%s %d" % kv for kv in sorted(kinds.items())), found))
    c.close()
    fin.close()
    ok = "collect_id" in cols and rec == len([r for r in live_ if r["sid"] or r["bkey"]]) and c is not None
    print("LOOK ok" if ok else "LOOK RED")
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK RED %s: %s" % (type(ex).__name__, str(ex)[:200]))
finally:
    try:
        os.remove(cp)
    except OSError:
        pass
