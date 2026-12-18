#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""walk_s1465.py <finance dir> <finance.db> -- the compact slip desk over a made-up day. From the real database only the table SHAPES and the
price list are read (read only); every patient here is made up. Prints one line a check and RESULT S1465 n/n."""
import datetime as dt
import json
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
    if u == "nobody":
        return None, ("no", 403)
    r = ["checker"] if u == "manoj" else ["maker"]
    return ({"user": u, "roles": r}, None) if set(r) & set(roles) else (None, ("no", 403))


import slip_log as SL                                               # noqa: E402
import owner_sheets as OS                                           # noqa: E402
SL.init(app, con, req, lambda *a, **k: None)
import parchi_desk as PD                                            # noqa: E402
if "parchi_desk" not in app.blueprints:
    PD.init(app, con, req, lambda *a, **k: None)
OS.init(app, con, req, lambda *a, **k: None)
C = app.test_client()
TODAY = SL._today()
day = lambda n: (dt.date.fromisoformat(TODAY) - dt.timedelta(days=n)).isoformat()          # noqa: E731
DESK, API = "/finance/slips/desk", "/finance/slips/desk/api/"
g = con()
SL.ensure(g)
SL.blood_ensure(g)
OS.ensure(g)
for i, (cid, nm) in enumerate((("7001", "Anand Namoona"), ("7050", "Bimal Namoona"))):
    g.execute("INSERT INTO patient_ref(clinic_id,name,first_seen,last_seen) VALUES (?,?,?,?)", (cid, nm, day(30), day(1)))
    g.execute("INSERT INTO clinic_day_line(business_date,section,sn,patient,clinic_id,amount_p) VALUES (?,?,?,?,?,60000)", (day(1), "consult", i, nm, cid))
g.commit()


def get(p, u="manoj"):
    return C.get(p, headers={"X-U": u})


def st(u="shavez", d=""):
    return get(API + "state" + ("?day=" + d if d else ""), u).get_json()["state"]


def save(u="shavez", **k):
    body = dict(series="opd", day=TODAY, today_pick=True)
    body.update(k)
    body.setdefault("slip_no", str(st()["nx_" + body["series"]]))
    return C.post(API + "save", json=body, headers={"X-U": u}).get_json()


def sheet(path, **k):
    return C.post("/finance/clinic/sheets" + path, data=k, headers={"X-U": "manoj", "X-Requested-With": "fetch"}).get_json()


# ---- 1 the page
his, staff, place = get(DESK).get_data(as_text=True), get(DESK, "shavez").get_data(as_text=True), get("/finance/slips/deskplace").get_data(as_text=True)
HOOKS = ("day", "undo", "msg", "missing", "stl", "stlb", "desk", "opd_no", "opd_id", "opd_fd", "opd_name", "opd_noid", "opd_nm", "opd_nmw", "opd_ask", "opd_go", "xp_no", "xp_id", "xp_fd",
         "xp_chips", "xp_name", "q", "tiles", "sel", "tot", "xp_ask", "xp_go", "bl_id", "bl_fd", "bl_chips", "bl_name", "bl_go", "lo", "lx", "lb", "lo_n", "lx_n", "lb_n", "lt_o", "lt_b",
         "opdn", "xpn", "bln", "foot", "schw", "schd", "s998b", "s998p", "s960w", "xnsw")
for nm, h in (("his desk", his), ("the staff desk", staff), ("his Slip desk page", place)):
    safe("%s: every part once" % nm, lambda: [i for i in HOOKS if len(re.findall(r'id="%s"' % i, h)) != 1] == [] or (nm, [i for i in HOOKS if len(re.findall(r'id="%s"' % i, h)) != 1]))
    safe("%s: nothing left unfilled" % nm, lambda: not re.search(r"__[A-Z0-9]+__", h))
safe("the compact look is for a PC only", lambda: "@media(min-width:761px){\nbody{font-size:15px" in staff and "(max-width:1420px)" in staff)
safe("phone order: OPD, X-ray, Blood, then the three lists", lambda: "#b-opd{order:1}#b-xp{order:2}#b-bl{order:3}#lbo{order:4}#lbx{order:5}#lbb{order:6}" in staff)
safe("the Saamaan script's hook stands (#lx .lr[data-sid])", lambda: """class="lr" data-sid="'+o.id""" in staff and "/scanapp/procroom/desk.js" in staff)
safe("his page says Slip, the staff page keeps Parchi", lambda: '"OPD parchi","OPD slip"' in his and '<html lang="hi">' in staff and '<html lang="en">' in his)
safe("the X-ray box carries its count", lambda: "data-up=" in PD._s840_box([dict(dshort="18-Dec", today=True, x=dict(n=2, filed=1, unplaced=0, rows=[]))], True, 3)
     and 'data-up="3"' in PD._s840_box([dict(dshort="18-Dec", today=True, x=dict(n=2, filed=1, unplaced=0, rows=[]))], True, 3))
# ---- 2 the next new ID
safe("next new ID = one above the highest known", lambda: st()["nx_id"] == 7051 or st()["nx_id"])
r = save(clinic_id="7051", auto_id=True)
safe("Enter saves it", lambda: r["ok"] is True and r["state"]["opd"][0]["cid"] == "7051" and r["state"]["opd"][0]["new"] is True or r)
safe("and the next is ready", lambda: r["state"]["nx_id"] == 7052 or r["state"]["nx_id"])
n0 = len(st()["opd"])
r = save(clinic_id="7051", auto_id=True)
safe("the same prefilled ID from another screen is refused", lambda: r["ok"] is False and "7052" in r["err"] and r["state"]["nx_id"] == 7052 and len(st()["opd"]) == n0 or r)
safe("said in English on his desk", lambda: "just used on another screen" in save(u="manoj", clinic_id="7051", auto_id=True)["err"])
r = save(clinic_id="7001")
safe("an old patient typed over it saves as before", lambda: r["ok"] is True and r["state"]["nx_id"] == 7052 or r)
r = save(clinic_id="7054")
safe("a new ID typed a little ahead moves it", lambda: r["ok"] is True and r["state"]["nx_id"] == 7055 or r)
r = save(clinic_id="7095")
safe("a mistyped one far ahead does not", lambda: r["ok"] is True and r["state"]["nx_id"] == 7055 or r)
r = C.post(API + "blood", json=dict(clinic_id="7055"), headers={"X-U": "shavez"}).get_json()
safe("a new patient on a blood test only counts too", lambda: r["ok"] is True and st()["nx_id"] == 7056 or (r, st()["nx_id"]))
g.execute("INSERT INTO clinic_day_line(business_date,section,sn,patient,clinic_id,amount_p) VALUES (?,?,?,?,?,60000)", (TODAY, "consult", 1, "Chetan Namoona", "7057"))
g.commit()
safe("and today's Docterz export", lambda: st()["nx_id"] == 7058 or st()["nx_id"])
safe("an old day has none", lambda: st(d=day(1))["nx_id"] is None)
r = save(clinic_id="", noid=True, no_id_name="Dinesh Namoona", auto_id=True)
safe("no-ID slip is not held by it", lambda: r["ok"] is True or r)
r = save(series="xp", clinic_id="7001", auto_id=True, items=[dict(id=g.execute("SELECT id FROM owner_service WHERE kind='proc' LIMIT 1").fetchone()[0], k="proc")])
safe("an X-ray / procedure slip is not held by it", lambda: r["ok"] is True or r)
g.execute("CREATE TABLE _k AS SELECT * FROM clinic_day_line")
g.execute("DELETE FROM clinic_day_line")
g.execute("UPDATE patient_ref SET last_seen=''")
g.commit()
safe("nothing known: the box stays empty", lambda: st()["nx_id"] is None and bool(st()["nx_opd"]))
g.execute("INSERT INTO clinic_day_line SELECT * FROM _k")
g.execute("DROP TABLE _k")
g.commit()
# ---- 3 his charge list
rows = lambda u="manoj": get(API + "charges", u).get_json()                        # noqa: E731
safe("the list is his only", lambda: get(API + "charges", "shavez").status_code == 403 and rows()["ok"] is True)
safe("a login with no slip role is refused both doors", lambda: get(API + "charges", "nobody").status_code == 403 and get(API + "tiles", "nobody").status_code == 403)
safe("every line is on it", lambda: len(rows()["rows"]) == g.execute("SELECT COUNT(*) FROM owner_service").fetchone()[0] and len(rows()["rows"]) >= 2)
safe("his button: on both his pages, never on the staff desk", lambda: 'id="chgb"' in his and 'id="chgb"' in place and 'id="chgb"' not in staff and "/finance/clinic/sheets" not in staff)
tv = [st()["tv"]]


def moved():
    tv.append(st()["tv"])
    return bool(tv[-1]) and tv[-1] != tv[-2]


r = sheet("/add", kind="xray", name="Walk S1465 view", price="350", size="8x10", films="1")
new = next((x for x in rows()["rows"] if x["n"] == "Walk S1465 view"), {})
safe("a new X-ray is added, with its film", lambda: r["ok"] is True and new["p"] == 35000 and new["size"] == "8x10" and new["on"] is True or (r, new))
safe("every open desk is told", moved)
tl = lambda: {x["n"]: x for x in get(API + "tiles", "shavez").get_json()["tiles"]}                      # noqa: E731
safe("and gets it", lambda: tl()["Walk S1465 view"]["p"] == 35000 and get(API + "tiles", "shavez").get_json()["tv"] == st()["tv"])
safe("the charge edited", lambda: sheet("/price", id=new["id"], price="400")["ok"] is True and moved() and tl()["Walk S1465 view"]["p"] == 40000)
safe("the name edited", lambda: sheet("/rename", id=new["id"], name="Walk S1465 two")["ok"] is True and moved() and "Walk S1465 two" in tl())
safe("right / left asked", lambda: sheet("/side", id=new["id"], ask="1")["ok"] is True and moved() and tl()["Walk S1465 two"]["s"] == 1)
safe("the film edited", lambda: sheet("/film", id=new["id"], size="11x14", films="2", both_one="0")["ok"] is True and [x for x in rows()["rows"] if x["id"] == new["id"]][0]["films"] == 2)
safe("taken off: gone from the desk, kept on his list", lambda: sheet("/status", id=new["id"], s="rejected")["ok"] is True and moved() and "Walk S1465 two" not in tl()
     and [x for x in rows()["rows"] if x["id"] == new["id"]][0]["on"] is False)
safe("put back", lambda: sheet("/status", id=new["id"], s="approved")["ok"] is True and moved() and "Walk S1465 two" in tl())
save(clinic_id="7001")
safe("a slip saved does not move the list's mark", lambda: st()["tv"] == tv[-1])
# ---- 4 the desk stands without it
import desk_charges as DC                                           # noqa: E402
was = DC.box
DC.box = lambda u: 1 / 0
safe("the desk stands when the charge list does not", lambda: get(DESK).status_code == 200 and 'id="opd_id"' in get(DESK).get_data(as_text=True) and 'id="chgb"' not in get(DESK).get_data(as_text=True))
DC.box = was
was = PD.next_id
PD.next_id = lambda c: 1 / 0
safe("and when the next ID cannot be read", lambda: st()["nx_id"] is None and save(clinic_id="7001", auto_id=True)["ok"] is True)
PD.next_id = was
safe("a saved slip still opens for correction", lambda: (lambda o: C.post(API + "correct", json=dict(id=o["id"], v=o["v"], clinic_id="7050", keep=[], add=[], day=TODAY), headers={"X-U": "shavez"}).get_json()["ok"])(st()["opd"][-1]) is True)
for f in os.listdir(TMP):
    os.remove(os.path.join(TMP, f))
os.rmdir(TMP)
print("RESULT S1465 %d/%d" % tuple(N))
