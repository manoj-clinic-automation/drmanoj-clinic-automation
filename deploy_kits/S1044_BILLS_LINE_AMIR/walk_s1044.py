#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  walk_s1044.py · kit S1044_BILLS_LINE_AMIR (01-Dec-2026, Sanjeevni session 585) · the owner 14:18 IST
#  THE WALK on a COPY:  python3 walk_s1043.py <finance dir> <finance.db copy> <DUTY_MAP.json>
#  The door's lines for reception, Darpan and others through the month's stages and its window; the green marks; the panels; the
#  owner's console line; the page's script. One PASS / FAIL line per check; last line "WALK <passed>/<total>".
# =============================================================================
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

RES = []
sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]


def ck(n, ok, i=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", n, str(i)[:220]))


FIN, DB0, DMAP = [os.path.abspath(a) for a in sys.argv[1:4]]
TMP = tempfile.mkdtemp(prefix="w1044_")
DB = os.path.join(TMP, "finance.db")
shutil.copyfile(DB0, DB)
c = sqlite3.connect(DB)
for t in ("bws_version", "bws_line", "bws_month", "bws_mark"):
    try:
        c.execute("DELETE FROM %s" % t)
    except sqlite3.Error:
        pass
c.commit()
r = c.execute("SELECT MAX(substr(bill_date,1,7)) FROM purchase_bill").fetchone()
c.close()
os.environ.update(FINANCE_DB=DB, DUTY_MAP_JSON=DMAP, AAJ_DUTIES_JSON=os.path.join(FIN, "aaj_duties.json"))
sys.path.insert(0, FIN)
import purchase_statement as ps  # noqa: E402
y, m = map(int, str(r[0] or "2026-11").split("-"))
MON = "%04d-%02d" % (y, m)
first = dt.date(y + (m == 12), (m % 12) + 1, 1)
DAY = {"d": first}
ps.today = lambda: DAY["d"]
HAS = hasattr(ps, "KIT_S1044")


def con():
    x = sqlite3.connect(DB, timeout=30)
    x.row_factory = sqlite3.Row
    return x


def line(login):
    return ps.s1041_line(con(), login)


c = con()
ps.summary(c, MON)
c.commit()
a = line("amir")
ck("W01 at reception's step: nothing for Amir", not a.get("amir_open"), a.get("amir_text"))
c = con()
c.execute("UPDATE bws_month SET rec_done_at=?, rec_done_by='shivani' WHERE month=?", (first.isoformat() + " 13:09:00", MON))
c.commit()
a = line("amir")
ck("W02 sent to Darpan: Amir's green line", a.get("amir_open") == 1 and "amir_open" in (a.get("green") or []) and "Darpan ji ko bheja" in (a.get("amir_text") or ""), a.get("amir_text"))
r_ = line("shivani")
d_ = line("darpan")
ck("W03 Shivani's and Darpan's lines unchanged", r_.get("green") == ["status_open"] and r_.get("status_open") == 1 and d_.get("darpan_open") == 1 and not d_.get("green") and not r_.get("amir_open") and not d_.get("amir_open"))
c = con()
c.execute("UPDATE bws_month SET darpan_ok_at=?, darpan_ok_by='darpan' WHERE month=?", (first.isoformat() + " 16:30:00", MON))
c.commit()
a = line("amir")
ck("W04 Darpan has seen it: Amir's line says so", a.get("amir_open") == 1 and "dekh liya" in (a.get("amir_text") or "") and "amir_open" in (a.get("green") or []), a.get("amir_text"))
DAY["d"] = first.replace(day=11)
ck("W05 after the 10th: gone", not line("amir").get("amir_open"))
DAY["d"] = first
ck("W06 a login outside: nothing", not line("bhati").get("amir_open"))
import aaj_seed as SEED          # noqa: E402
aid = [ln["id"] for p in SEED.PEOPLE if p["key"] == "amir" for ln in p["lines"]]
ck("W07 Amir's panel: the line after his purchase exports", "amir.bws_status" in aid and aid.index("amir.bws_status") == aid.index("amir.purchase_exports") + 1, aid[:3])
try:
    import aaj_kaam as AK        # noqa: E402
    rd = AK.Reader(DB)
    L_ = AK.person_list(rd, rd.people.get("amir"))
    got = {ln.get("id"): ln for k in L_["sections"] for ln in L_["sections"][k]}
    ck("W08 Aaj ka kaam reads Amir's line from the statement's door", (got.get("amir.bws_status", {}).get("fetch") or {}).get("field") == "amir_open", list(got)[:4])
except Exception as e:                                        # noqa: BLE001
    ck("W08 Aaj ka kaam reads Amir's line from the statement's door", False, repr(e))
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
