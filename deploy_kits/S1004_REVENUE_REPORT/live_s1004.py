#!/usr/bin/env python3
"""live_s1004.py -- S1004's check on a COPY of the live database: every day of the last 35 read by the report, the page drawn for
each, the month page drawn, the evening line worked out with no push (the real road refuses a copy), month_summary's split
checked against the rows. Prints counts and pass / fail only -- no name, no number.
    python3 live_s1004.py <finance_code_dir> <db> <scratch dir>"""
import datetime as dt
import os
import shutil
import sqlite3
import sys
import tempfile

SRC, LIVE, SCR = (os.path.abspath(x) for x in sys.argv[1:4])
T = tempfile.mkdtemp(prefix="l1004.", dir=SCR)
os.chmod(T, 0o700)
CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*"))
DB = os.path.join(T, "copy.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE, uri=True)
dst = sqlite3.connect(DB)
src.backup(dst)
src.close()
dst.close()
os.environ["FINANCE_DB"] = DB
sys.path.insert(0, CODE)
P = F = 0
OUT = []


def chk(name, ok, why=""):
    global P, F
    if ok:
        P += 1
        OUT.append("PASS  " + name)
    else:
        F += 1
        OUT.append("FAIL  " + name + (("  -- " + str(why)[:200]) if why else ""))


def done(extra=""):
    print("\n".join(OUT))
    if extra:
        print(extra)
    print("LIVE S1004: %d PASS, %d FAIL" % (P, F))
    shutil.rmtree(T, ignore_errors=True)
    sys.exit(0)


try:
    from flask import Flask, g
    import slip_log as SL
    import slip_adjust as SA
    import revenue_report as RV
    import day_check as DC
except Exception as ex:                                     # noqa: BLE001
    chk("L0 the modules import", False, ex)
    done()
DC.PUSHER = None
RV.PUSHER = None
app = Flask("l1004")


def db():
    c = getattr(g, "_c", None)
    if c is None:
        c = sqlite3.connect(DB)
        c.row_factory = sqlite3.Row
        g._c = c
    return c


def require(*roles, unit="slips"):
    return {"user": "manoj", "role": "staff", "roles": ["checker"]}, None


SL.init(app, db, require, None)
cl = app.test_client()
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row
SL.ensure(c)
SA.ensure(c)
last = c.execute("SELECT MAX(day) FROM slip WHERE state='ok'").fetchone()[0]
chk("L1 the copy has slips", bool(last), last)
if not last:
    done()
end = dt.date.fromisoformat(last)
days = [(end - dt.timedelta(days=i)).isoformat() for i in range(35)]
errs = pages = lines = slips = refunds = discs = 0
neg = 0
for d in days:
    try:
        r = RV.day_report(c, d)
        lines += len(r["lines"])
        slips += r["n_slips"]
        refunds += r["n_ref"]
        discs += r["n_disc"]
        if r["revenue_p"] < 0:
            neg += 1
    except Exception as ex:                                 # noqa: BLE001
        errs += 1
        OUT.append("ERR   day report: %s" % type(ex).__name__)
    h = cl.get("/finance/slips/revenue?d=" + d)
    if h.status_code == 200 and "Billed (slips)" in h.get_data(as_text=True):
        pages += 1
chk("L2 35 days read by the report, 0 errors", errs == 0, errs)
chk("L3 35 pages drawn", pages == 35, pages)
chk("L4 no day with a negative revenue", neg == 0, neg)
months = sorted({d[:7] for d in days})
mok = 0
for ym in months:
    rows = SA.month_rows(c, ym)
    sm = SA.month_summary(c, ym)
    want = sum(r["amount_p"] for r in rows if r["kind"] in ("discount", "free") and r["state"] == "approved" and (r.get("refund_t") or "") != "cash")
    wref = sum(r["amount_p"] for r in rows if r["kind"] == "discount" and (r.get("refund_t") or "") == "cash" and r["state"] in ("approved", "pending"))
    h = cl.get("/finance/slips/discounts?m=" + ym)
    if sm["approved_p"] == want and sm["refund_part_p"] == wref and h.status_code == 200 and "revenue report" in h.get_data(as_text=True):
        mok += 1
chk("L5 month_summary and the month page agree with the rows (%d months)" % len(months), mok == len(months), mok)
w = RV.evening(c, last)
chk("L6 the evening line on a copy is worked out and refused by the real road", "not the live database" in w or "quiet" in w, w)
done("LIVE1004 %d days . %d slips billed . %d lines (%d discounts, %d refunds) . %d months . 0 pushed" % (
    len(days), slips, lines, discs, refunds, len(months)))
