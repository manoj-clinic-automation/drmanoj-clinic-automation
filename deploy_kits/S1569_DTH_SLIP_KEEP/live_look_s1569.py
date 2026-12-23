#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_look_s1569.py -- S1569_DTH_SLIP_KEEP: the new lab_slip.py on a COPY of the live lab.db: what DTH has paid read, the photos past their days that are
DTH's and not yet settled counted, nothing deleted. COUNTS ONLY.   python3 -B live_look_s1569.py <to/> <live lab files> <live lab.db> <live finance.db> <scratch>"""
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
    SL.ensure(c)
    ipds, cash = SL._settled(c)
    old = SL._rows_s1567(c)
    ks = SL.kept(c)
    allr = SL.rows(c)
    print("LIVE DTH has paid: %d admissions (IPD + year), cash patients in %d closed statements" % (len(ipds), len(cash)))
    print("LIVE photos shown before: %d; now: %d (of them DTH's past their days, kept: %d)" % (len(old), len(allr), len(ks)))
    ok = len(allr) == len(old) + len([k for k in ks if k["id"] not in {x["id"] for x in old}])
    c.close()
    fin.close()
    print("LOOK ok" if ok else "LOOK RED")
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK RED %s: %s" % (type(ex).__name__, str(ex)[:200]))
finally:
    try:
        os.remove(cp)
    except OSError:
        pass
