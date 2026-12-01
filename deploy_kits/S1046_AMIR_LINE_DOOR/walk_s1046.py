#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  walk_s1046.py · kit S1046_AMIR_LINE_DOOR (01-Dec-2026, Sanjeevni session 585)
#  THE WALK on a COPY, through the REAL door (amir_day's blueprint on a test app):  python3 walk_s1046.py <finance dir> <finance.db copy>
#  One PASS / FAIL line per check; last line "WALK <passed>/<total>".
# =============================================================================
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile

RES = []
sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]


def ck(n, ok, i=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", n, str(i)[:220]))


FIN, DB0 = [os.path.abspath(a) for a in sys.argv[1:3]]
TMP = tempfile.mkdtemp(prefix="w1046_")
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
os.environ.update(FINANCE_DB=DB)
sys.path.insert(0, FIN)
import purchase_statement as ps  # noqa: E402
y, m = map(int, str(r[0] or "2026-11").split("-"))
MON = "%04d-%02d" % (y, m)
first = dt.date(y + (m == 12), (m % 12) + 1, 1)
ps.today = lambda: first
from flask import Flask          # noqa: E402
import amir_day as AD            # noqa: E402
WHO = {"u": {"user": "amir"}, "err": None}


def con():
    x = sqlite3.connect(DB, timeout=30, check_same_thread=False)
    x.row_factory = sqlite3.Row
    return x


app = Flask("w1046")
AD.init(app, con, lambda *a, **k: (WHO["u"], WHO["err"]))
cl = app.test_client()
c = con()
ps.summary(c, MON)
c.execute("UPDATE bws_month SET rec_done_at=?, rec_done_by='shivani' WHERE month=?", (first.isoformat() + " 13:09:00", MON))
c.commit()
rv = cl.get("/finance/amir/api/bws_line")
j = rv.get_json(silent=True) or {}
ck("W01 Amir's own door answers JSON with his green line", rv.status_code == 200 and j.get("amir_open") == 1 and "amir_open" in (j.get("green") or [])
   and "Darpan ji ko bheja" in (j.get("amir_text") or ""), (rv.status_code, j.get("amir_text")))
WHO["u"] = {"user": "shavez"}
j2 = cl.get("/finance/amir/api/bws_line").get_json(silent=True) or {}
ck("W02 another login on his unit: zeros", j2.get("amir_open") == 0, j2)
WHO["u"], WHO["err"] = None, ("denied", 403)
rv3 = cl.get("/finance/amir/api/bws_line")
ck("W03 signed out: refused (not a page)", rv3.status_code == 401 and (rv3.get_json(silent=True) or {}).get("amir_open") == 0, rv3.status_code)
X = json.load(open(os.path.join(FIN, "aaj_duties.json"), encoding="utf-8"))
d = next((x for x in X["extra"] if x["id"] == "amir.bws_status"), {})
ck("W04 Amir's duty reads his own door", (d.get("fetch") or {}).get("url") == "/finance/amir/api/bws_line" and d.get("fetch", {}).get("field") == "amir_open", d.get("fetch"))
others = [x["id"] for x in X["extra"] if (x.get("fetch") or {}).get("url") == "/finance/porders/bws/api/line"]
ck("W05 reception's and Darpan's lines still read the statement's door", set(others) == {"reception.bws_print", "reception.bws_mark", "reception.bws_status", "darpan.bws_check"}, others)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
