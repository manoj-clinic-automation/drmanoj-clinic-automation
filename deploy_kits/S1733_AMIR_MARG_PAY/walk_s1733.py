#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""walk_s1733.py -- S1733_AMIR_MARG_PAY's walk, on a COPY of finance.db, the finance folder given (new files; the old ones for the control,
which must go red).   python3 walk_s1733.py --fin <dir> --db <finance.db copy>     Prints 'RESULT n/N'; exit 0 only when all pass."""
import argparse
import os
import re
import shutil
import sqlite3
import sys
import tempfile

ap = argparse.ArgumentParser()
ap.add_argument("--fin", required=True)
ap.add_argument("--db", required=True)
a = ap.parse_args()
FIN, SRC = os.path.abspath(a.fin), os.path.abspath(a.db)
sys.path.insert(0, FIN)
os.chdir(FIN)
TMP = tempfile.mkdtemp(prefix="walk_s1733_")
DB = os.path.join(TMP, "finance.db")
shutil.copy(SRC, DB)
RES = []


def ck(name, ok, detail=""):
    RES.append(bool(ok))
    print("%s %-66s %s" % ("PASS" if ok else "FAIL", name, ("" if ok else str(detail))[:220]))


from flask import Flask, g, jsonify, request   # noqa: E402

app = Flask("walk_s1733")
USERS = {"amir": {"viewer"}, "manoj": {"checker"}, "darpan": {"maker"}}


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB, timeout=30)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def _close(_e):
    x = g.pop("db", None)
    if x is not None:
        x.close()


def require(*roles, unit="medical"):
    name = request.headers.get("X-T-User", "stranger")
    have = USERS.get(name, set())
    if not have.intersection(roles):
        return None, (jsonify(ok=False, error="not_permitted"), 403)
    return dict(user=name, role="", roles=sorted(have)), None


def rows():
    c = sqlite3.connect(DB)
    try:
        return c.execute("SELECT month, done_by FROM amir_marg_pay ORDER BY month").fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        c.close()


OFF = os.path.join(FIN, "_off", "S1733_OFF")
try:
    import amir_day as A   # noqa: E402
    A.init(app, db, require, unit="medical")
    cl = app.test_client()
    ck("A01 the route /finance/amir/margpay/<month> is mounted", "amir_day.s1733_margpay" in app.view_functions)

    def page(who="amir"):
        r = cl.get("/finance/amir/step/6", headers={"X-T-User": who})
        return r.status_code, r.get_data(as_text=True)

    code, h = page()
    ck("A02 Amir's Marg sudhar step 200, with the November line", code == 200 and "id='s1733_2026-11'" in h and "November" in h, code)
    ck("A03 its amount from the NEFT event and the two taps", "&#8377;3,48,681" in h and "Marg में entry कर दी" in h and "हाँ, कर दी" in h
       and "name=go value=1 hidden" in h)
    ck("A04 no month before 2026-11 (Oct was paid before this began)", "id='s1733_2026-10'" not in h and "id='s1733_2026-09'" not in h)
    os.makedirs(os.path.dirname(OFF), exist_ok=True)
    open(OFF, "w").close()
    _c, h_off = page()
    os.remove(OFF)
    cut = re.sub(r"<div class=line id='s1733_[0-9-]+'.*?</form></div>", "", h, flags=re.S)
    ck("A05 the page otherwise byte-for-byte as with the line switched off", cut == h_off and "s1733" not in h_off)
    with app.test_request_context("/finance/amir/step/6"):
        S = A.state(db(), A._today(), "amir")
        ck("A06 the line is his (step 6 waits for it)", S.card_has_his_line and any(r[0] == "s1733" for r in S.card))
    cl.post("/finance/amir/margpay/2026-11", data={"go": "1"}, headers={"X-T-User": "darpan"})
    ck("A07 another login cannot mark it", rows() == [])
    cl.post("/finance/amir/margpay/2026-11", data={}, headers={"X-T-User": "amir"})
    ck("A08 the first tap alone writes nothing", rows() == [])
    r = cl.post("/finance/amir/margpay/2026-11", data={"go": "1"}, headers={"X-T-User": "amir"})
    ck("A09 Amir's second tap records November, then back to step 6", rows() == [("2026-11", "amir")] and r.status_code == 303, (rows(), r.status_code))
    _c, h2 = page()
    ck("A10 the line is gone once recorded", "s1733_2026-11" not in h2)
    c = sqlite3.connect(DB)
    c.execute("INSERT INTO purchase_neft_event (month, kind, source, amount_p, sms_date, created_at, created_by, confirmed_by, confirmed_at) "
              "VALUES ('2026-12','provisional','sms',12345600,'2027-01-20','x','walk','','')")
    c.commit()
    _c, h3 = page()
    ck("A11 a month not yet confirmed by the bank: no line", "s1733_2026-12" not in h3)
    c.execute("UPDATE purchase_neft_event SET confirmed_by='manoj', confirmed_at='2027-01-21T07:00:00' WHERE month='2026-12'")
    c.commit()
    c.close()
    _c, h4 = page()
    ck("A12 confirmed: the December line comes", "id='s1733_2026-12'" in h4 and "&#8377;1,23,456" in h4)
    cl.post("/finance/amir/margpay/2026-12", data={"go": "1"}, headers={"X-T-User": "manoj"})
    ck("A13 Dr Manoj may mark it too", rows() == [("2026-11", "amir"), ("2026-12", "manoj")], rows())
    cl.post("/finance/amir/margpay/2026-12", data={"go": "1"}, headers={"X-T-User": "amir"})
    ck("A14 marked twice: still one row", rows() == [("2026-11", "amir"), ("2026-12", "manoj")])
    r = cl.post("/finance/amir/margpay/bad", data={"go": "1"}, headers={"X-T-User": "amir"})
    ck("A15 a bad month writes nothing", len(rows()) == 2)
    for st in (1, 2, 4, 5, 7):
        r = cl.get("/finance/amir/step/%d" % st, headers={"X-T-User": "amir"})
        ck("A16 step %d still opens (200)" % st, r.status_code == 200, r.status_code)
except Exception as ex:                                        # a crash is a red, never a silent stop
    ck("CRASH %s" % repr(ex)[:140], False)
finally:
    if os.path.exists(OFF):
        os.remove(OFF)
print("RESULT %d/%d" % (sum(RES), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if all(RES) else 1)
