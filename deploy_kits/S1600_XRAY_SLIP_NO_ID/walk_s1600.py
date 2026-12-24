#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""walk_s1600.py <finance dir> <finance.db> -- S1600: the slip desk's X-ray / Proc box takes a patient with no clinic ID (the OPD box's tick).
From the real database only the table SHAPES and the price list are read (read only); every patient here is made up.
Prints one line a check and RESULT S1600 n/n."""
import os
import re
import sqlite3
import sys
import tempfile

D, SRC = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, D)
TMP = tempfile.mkdtemp()
DB = os.path.join(TMP, "w.db")
N = [0, 0]


def ck(name, ok, why=""):
    N[1] += 1
    N[0] += 1 if ok else 0
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  -- %s" % str(why)[:200]))


def safe(name, fn):
    try:
        r = fn()
        ck(name, r is True, r)
    except Exception as ex:                              # noqa: BLE001
        ck(name, False, "%s %s" % (type(ex).__name__, ex))


src = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True)
b = sqlite3.connect(DB)
for (q,) in src.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY type='index', type='trigger', type='view'"):
    try:
        b.execute(q)
    except sqlite3.Error:
        pass
for t in ("owner_service", "xf_study", "slip_book"):
    rs = src.execute("SELECT * FROM " + t).fetchall()
    if rs:
        b.executemany("INSERT INTO %s VALUES (%s)" % (t, ",".join("?" * len(rs[0]))), rs)
src.close()
b.execute("UPDATE slip_book SET first_no=1, last_no=99999, start_no=500 WHERE series='opd'")
b.execute("UPDATE slip_book SET first_no=1, last_no=99999, start_no=100 WHERE series='xp'")
b.execute("UPDATE owner_service SET status='approved', active=1")
b.commit()
b.close()


def con():
    c = sqlite3.connect(DB, timeout=8)
    c.row_factory = sqlite3.Row
    return c


from flask import Flask, request                                     # noqa: E402
app = Flask("walk")


def req(*roles, **kw):
    u = request.headers.get("X-U") or "manoj"
    r = ["checker"] if u == "manoj" else ["maker"]
    return ({"user": u, "roles": r}, None) if set(r) & set(roles) else (None, ("no", 403))


import slip_log as SL                                               # noqa: E402
SL.init(app, con, req, lambda *a, **k: None)
import parchi_desk as PD                                            # noqa: E402
if "parchi_desk" not in app.blueprints:
    PD.init(app, con, req, lambda *a, **k: None)
C = app.test_client()
TODAY = SL._today()
DESK, API = "/finance/slips/desk", "/finance/slips/desk/api/"
g = con()
SL.ensure(g)
SL.blood_ensure(g)
g.execute("INSERT INTO patient_ref(clinic_id,name,first_seen,last_seen) VALUES ('7001','Anand Namoona',?,?)", (TODAY, TODAY))
g.commit()
XR = g.execute("SELECT id FROM owner_service WHERE kind='xray' LIMIT 1").fetchone()
PR = g.execute("SELECT id FROM owner_service WHERE kind='proc' LIMIT 1").fetchone()


def st(u="shavez"):
    return C.get(API + "state", headers={"X-U": u}).get_json()["state"]


def save(u="shavez", **k):
    body = dict(series="xp", day=TODAY, today_pick=True)
    body.update(k)
    body.setdefault("slip_no", str(st()["nx_" + body["series"]]))
    return C.post(API + "save", json=body, headers={"X-U": u}).get_json()


def slip(sid):
    return g.execute("SELECT series, clinic_id, no_id_name, state FROM slip WHERE id=?", (sid,)).fetchone()


# ---- 1 the page: the tick on the X-ray / Proc box, once each, on the staff desk and his
staff, his = C.get(DESK, headers={"X-U": "shavez"}).get_data(as_text=True), C.get(DESK).get_data(as_text=True)
for nm, h in (("the staff desk", staff), ("his desk", his)):
    safe("%s: the X-ray box has the tick and the name box, once each" % nm,
         lambda: all(len(re.findall(r'id="%s"' % i, h)) == 1 for i in ("xp_noid", "xp_nm", "xp_nmw", "opd_noid", "opd_nm", "xp_id", "xp_go")) or nm)
    safe("%s: the tick sits inside the X-ray box" % nm, lambda: h.index('id="b-xp"') < h.index('id="xp_noid"') < h.index('id="xp_go"'))
    safe("%s: the save sends noid and the name" % nm, lambda: "noid:xnoid,no_id_name:" in h and "xpNoid(false)" in h)
    safe("%s: nothing left unfilled" % nm, lambda: not re.search(r"__[A-Z0-9]+__", h))
safe("the words: a name is asked for in Hindi and English", lambda: 'xp_nm_need:["ID nahi hai — mareez ka naam likhein","No clinic ID — write the patient\'s name"]' in staff)
# ---- 2 the server, through the desk's own door
safe("a price list to walk on", lambda: XR is not None and PR is not None or (XR, PR))
r = save(clinic_id="", noid=True, no_id_name="Deepa Namoona", items=[dict(id=XR[0], k="xray", side="L")])
safe("an X-ray slip with no clinic ID saves with the name", lambda: r["ok"] is True or r)
s = slip(r.get("id")) if r.get("ok") else None
safe("it is kept as a no-ID slip: no clinic ID, the name", lambda: s is not None and s["series"] == "xp" and s["clinic_id"] == "" and s["no_id_name"] == "Deepa Namoona" and s["state"] == "ok" or (s and dict(s)))
safe("the desk's list shows it by name, marked no ID", lambda: any(e.get("noid") and e.get("name") == "Deepa Namoona" for e in st()["xp"]) or st()["xp"])
r = save(clinic_id="", noid=True, no_id_name="Esha Namoona", items=[dict(id=PR[0], k="proc")])
safe("a procedure slip with no clinic ID too", lambda: r["ok"] is True or r)
r = save(clinic_id="", noid=True, no_id_name="   ", items=[dict(id=XR[0], k="xray")])
safe("the tick with no name is refused", lambda: r["ok"] is False or r)
r = save(clinic_id="Deepa", items=[dict(id=XR[0], k="xray")])
safe("a name typed in the ID box is still refused (S840)", lambda: r["ok"] is False and "list" in r["err"] or r)
r = save(clinic_id="7001", items=[dict(id=XR[0], k="xray")])
safe("a patient with a clinic ID saves as before", lambda: r["ok"] is True and slip(r["id"])["clinic_id"] == "7001" or r)
r = save(series="opd", clinic_id="", noid=True, no_id_name="Farah Namoona")
safe("the OPD box's own tick works as before", lambda: r["ok"] is True and slip(r["id"])["no_id_name"] == "Farah Namoona" or r)
g.close()
for f in os.listdir(TMP):
    os.remove(os.path.join(TMP, f))
os.rmdir(TMP)
print("RESULT S1600 %d/%d" % tuple(N))
