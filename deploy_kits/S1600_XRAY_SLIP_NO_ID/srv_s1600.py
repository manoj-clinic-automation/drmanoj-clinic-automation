#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""srv_s1600.py <finance dir> <finance.db> <out dir> -- the slip desk drawn over a MADE-UP day (only table shapes and the price list read from
the database, read only) and written out as staff.html / his.html with the API answers the page asks for, for a look in a browser."""
import json
import os
import sqlite3
import sys
import tempfile

D, SRC, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
sys.path.insert(0, D)
TMP = tempfile.mkdtemp()
DB = os.path.join(TMP, "w.db")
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
app = Flask("look")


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
API = "/finance/slips/desk/api/"
g = con()
SL.ensure(g)
SL.blood_ensure(g)
for cid, nm in (("7001", "Anand Namoona"), ("7002", "Bimla Namoona"), ("7003", "Chetan Namoona")):
    g.execute("INSERT INTO patient_ref(clinic_id,name,first_seen,last_seen) VALUES (?,?,?,?)", (cid, nm, TODAY, TODAY))
g.commit()
for cid in ("7001", "7002", "7003"):
    st = C.get(API + "state", headers={"X-U": "shavez"}).get_json()["state"]
    C.post(API + "save", json=dict(series="opd", day=TODAY, today_pick=True, slip_no=str(st["nx_opd"]), clinic_id=cid), headers={"X-U": "shavez"})
xr = g.execute("SELECT id FROM owner_service WHERE kind='xray' LIMIT 1").fetchone()[0]
st = C.get(API + "state", headers={"X-U": "shavez"}).get_json()["state"]
C.post(API + "save", json=dict(series="xp", day=TODAY, today_pick=True, slip_no=str(st["nx_xp"]), clinic_id="", noid=True, no_id_name="Deepa Namoona",
                               items=[dict(id=xr, k="xray", side="L")]), headers={"X-U": "shavez"})
os.makedirs(OUT, exist_ok=True)
for u, f in (("shavez", "staff"), ("manoj", "his")):
    open(os.path.join(OUT, f + ".html"), "w", encoding="utf-8").write(C.get("/finance/slips/desk", headers={"X-U": u}).get_data(as_text=True))
    json.dump(C.get(API + "state", headers={"X-U": u}).get_json(), open(os.path.join(OUT, f + "_state.json"), "w"))
json.dump(C.get(API + "tiles", headers={"X-U": "shavez"}).get_json(), open(os.path.join(OUT, "tiles.json"), "w"))
g.close()
print("written", sorted(os.listdir(OUT)))
