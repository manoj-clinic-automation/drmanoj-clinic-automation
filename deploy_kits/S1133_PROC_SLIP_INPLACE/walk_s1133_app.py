#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1133_app.py -- S1133_PROC_SLIP_INPLACE on the REAL scan app: asset_register.py and every part it mounts, copied into a scratch
folder with the given procroom.py (TO -- or FROM for the control), on a fresh database the app makes itself. Made-up rows only, dated 2031
(papers "Z-2031-..."); no slip book (the page says so), made-up owner and manager logins; no reader, no paid call, nothing sent; Flask's
test client, no port. The scratch folder is removed at the end.

    python3 -B walk_s1133_app.py --live <the app folder> --files <folder holding procroom.py to test> [--expect-red]
"""
import datetime
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("W10", "W11", "W12")          # the old rates door, the tiles the parent reads, the other pages -- the same on the live file

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1133app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):                                   # the app's CODE only (top-level .py / .js / .json) -- never a stored scan
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        shutil.copy(os.path.join(FILES, "procroom.py"), os.path.join(app, "procroom.py"))
        for d in ("uploads", "key"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "noshared"), SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_SCANS=os.path.join(work, "no_finance.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=300)
        for l in r.stderr.splitlines():
            if "NOT mounted" in l or "S1133" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1133_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

# ------------------------------------------------------------------------------------------------ inside the scratch process
APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me,)]
sys.path.insert(0, APPD)
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


def txt(h):
    return re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h)).replace("&#34;", '"').replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&")


import asset_register as ar                                          # noqa: E402

pr = sys.modules.get("procroom")
TODAY = datetime.date(2031, 5, 20)
for m in ("sorting_desk", "procroom", "stationery", "asset_machine", "batteries", "xray_costs", "clinic_papers"):
    if sys.modules.get(m) is not None and hasattr(sys.modules[m], "TODAY"):
        sys.modules[m].TODAY = TODAY
pr.NO_THREAD = True
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for k, v in (("read.claude", "off"), ("desk.on", "on"), ("proc.morning", "on"), ("proc.morning_from", "2031-05-01")):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
have = {r[1] for r in db.execute("PRAGMA table_info(bills)")}
for col, spec in (("page_of", "INTEGER"), ("mixed", "INTEGER"), ("subgroup", "TEXT")):
    if col not in have:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (col, spec))
for u, role in (("walk_own_s1133", "owner"), ("walk_mgr_s1133", "manager")):
    if not db.execute("SELECT 1 FROM users WHERE username=?", (u,)).fetchone():
        db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, "Walk " + role, role))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
pr.seed_step(dbp, out=lambda *_: None)


def client(user):
    c = ar.app.test_client()
    uid = db.execute("SELECT id FROM users WHERE username=?", (user,)).fetchone()[0]
    with c.session_transaction() as ss:
        ss["uid"] = uid
        ss["epoch"] = epoch
    return c


own, mgr = client("walk_own_s1133"), client("walk_mgr_s1133")


def flashes(cl):
    with cl.session_transaction() as ss:
        fl = list(ss.get("_flashes") or [])
        ss.pop("_flashes", None)
    return " | ".join(x[1] for x in fl)


def iid(name):
    r = db.execute("SELECT id FROM proc_item WHERE name=?", (name,)).fetchone()
    return r[0] if r else None


def mk(tag, created, items, **cols):
    vals = dict(kind="Consumable", vendor="WALK1133 YUVIKA SURGICALS", stamp_no="Z-2031-" + tag, status="draft", lane="clinic", created_at=created,
                submitted_at=created[:16], submitted_by="Walk", doc_kind="estimate", bill_date=created[:10], subgroup="procedure")
    vals.update(cols)
    bid = db.execute("INSERT INTO bills(%s) VALUES(%s)" % (",".join(vals), ",".join("?" * len(vals))), tuple(vals.values())).lastrowid
    for nm, q, pk, rt in items:
        db.execute("INSERT INTO bill_items(bill_id, item_name, pack_size, quantity, rate) VALUES(?,?,?,?,?)", (bid, nm, pk, q, rt))
    db.commit()
    return bid


def page(cl=None):
    r = (cl or own).get("/procroom", query_string={"ym": "2031-05"})
    return r.status_code, r.get_data(as_text=True)


def block(h, start, end):
    i = h.find(start)
    return h[i:h.find(end, i + len(start))] if i >= 0 else ""


def live(bid):
    return [dict(r) for r in db.execute("SELECT * FROM proc_line WHERE bill_id=? AND voided_at='' ORDER BY line_no", (bid,))]


def dump():
    return [tuple(r) for t in ("proc_item", "proc_line", "proc_count", "proc_use") for r in db.execute("SELECT * FROM %s ORDER BY id" % t)]


F5, GL, ST3 = iid('Fibrecast bandage 5"'), iid("Examination gloves"), iid('Stockinette 3"')
P1 = mk("P1", "2031-05-14 05:00:00", [('Glostar 5"', 5, "", None), ("Rms Exam gloves", 1, "box", None)])
P2 = mk("P2", "2031-05-16 05:00:00", [('Stockinette roll 3" x 10 MT', 1, "", 410)])
P3 = mk("P3", "2031-05-17 05:00:00", [("Walk1133 pen", 2, "", 10)], subgroup="stationery")
# an April photo slip with Stockinette in METRES at a per-metre rate, and a shelf count of 20 metres (the old way)
own.post("/procroom/slip", data={"day": "10-04-2031", "supplier": "WALK1133 YUVIKA SURGICALS", "i1": str(ST3), "q1": "10", "p1": "proc", "r1": "41"})
flashes(own)
db.execute("INSERT INTO proc_count(day, item_id, qty, by_whom, at) VALUES('2031-04-01', ?, 20, 'walk', '2031-04-01 10:00')", (ST3,))
db.commit()
OLDL = (db.execute("SELECT id FROM proc_line WHERE item_id=? AND voided_at='' AND slip_id IS NOT NULL", (ST3,)).fetchone() or [0])[0]

ck("W0 the real app loads; procroom.py carries S1133 (still S831's page), with its two doors", lambda: pr is not None and pr.MOUNTED and pr.VERSION == "S831"
   and getattr(pr, "K_S1133", "") == "S1133" and "s1133_paper" in ar.app.view_functions and "s1133_rates" in ar.app.view_functions)
st, h = page()
w1 = block(h, 'id="w%d"' % P1, "</details>")
l1 = block(w1, 'data-s1133line="1"', "</tr>")
l2 = block(w1, 'data-s1133line="2"', "</tr>")
ck("W1 his page: Z-2031-P1 open IN PLACE under May (2 lines read, not saved yet) -- line 1 read as Glostar 5\" with no product yet, line 2 the "
   "gloves pre-chosen, a rate box on each, two spare lines; Start here step 2 says “fill it here”",
   lambda: st == 200 and "2 lines read, not saved yet" in txt(w1) and "/procroom/s1133/paper" in w1 and "Glostar 5" in txt(l1)
   and ('value="%d" selected' % F5) not in l1 and ('value="%d" selected' % GL) in l2 and l1.count('name="l1_rate"') == 1
   and 'data-s1133line="3"' in w1 and 'data-s1133line="4"' in w1 and ('href="#w%d">fill it here' % P1) in h
   and 'id="m2031-05" data-ym="2031-05" open' in h, lambda: (st, txt(w1)[:400]))
D0 = dump()
o1 = []
getattr(pr, "s1133_rolls", lambda *a, **k: None)(dbp, out=o1.append)
it = {r["id"]: dict(r) for r in db.execute("SELECT * FROM proc_item")}
ol = dict(db.execute("SELECT * FROM proc_line WHERE id=?", (OLDL,)).fetchone() or {})
oc = db.execute("SELECT qty FROM proc_count WHERE item_id=? AND voided_at=''", (ST3,)).fetchone()
ck("W2 the data step: Stockinette 3\" is a 10 m roll (name, unit roll); April's 10 metre at Rs 41 is now 1 roll at Rs 410; the 20 metre count is 2; "
   "Fibrecast 5\" knows “glostar 5” / “glaster 5”; everything printed",
   lambda: it[ST3]["unit"] == "roll" and it[ST3]["name"] == 'Stockinette 3" (10 m roll)' and ol.get("qty") == 1 and ol.get("rate") == 410
   and ol.get("unit") == "roll" and oc and oc[0] == 2 and "glostar 5" in it[F5]["aliases"] and "glaster 5" in it[F5]["aliases"]
   and any("line %d" % OLDL in x for x in o1) and o1[-1].startswith("S1133 data: done"), lambda: (o1, ol, oc and oc[0]))
D1 = dump()
o2 = []
getattr(pr, "s1133_rolls", lambda *a, **k: None)(dbp, out=o2.append)
ck("W3 the data step a second time changes nothing (already done); and before it, nothing else moved",
   lambda: dump() == D1 and o2 and "already done" in o2[0] and len(D1) == len(D0), lambda: o2)
st, h = page()
l1 = block(block(h, 'id="w%d"' % P1, "</details>"), 'data-s1133line="1"', "</tr>")
ck("W4 after it, line 1 (Glostar 5\") is pre-chosen as Fibrecast bandage 5\"", lambda: ('value="%d" selected' % F5) in l1, lambda: l1[:300])
r = own.post("/procroom/s1133/paper", data={"back": "ym=2031-05", "bid": str(P1),
                                            "l1_item": str(F5), "l1_name": 'Glostar 5"', "l1_brand": "Gloster", "l1_qty": "5", "l1_unit": "roll", "l1_rate": "240", "l1_place": "proc",
                                            "l2_item": str(GL), "l2_name": "Rms Exam gloves", "l2_brand": "RMS", "l2_qty": "1", "l2_unit": "box", "l2_rate": "", "l2_place": "proc",
                                            "l3_item": "", "l3_name": "", "l3_qty": "", "l3_rate": "", "l3_place": "proc",
                                            "l4_item": "", "l4_name": "", "l4_qty": "", "l4_rate": "", "l4_place": "proc"})
f4 = flashes(own)
lv = live(P1)
st, h = page()
may = block(h, 'id="m2031-05"', 'id="m2031-04"')
ck("W5 “Save this slip”: 2 lines saved on Z-2031-P1, his rate 240 on the Fibrecast line, the gloves left for the month bill; it is no longer "
   "waiting; May shows the Fibrecast line with 240 in its rate box and Rs 1,200",
   lambda: r.status_code == 302 and "2 lines saved" in f4 and "Your rate saved on 1 line" in f4 and len(lv) == 2
   and lv[0]["item_id"] == F5 and lv[0]["rate"] == 240 and lv[0]["brand"] == "Gloster" and lv[1]["item_id"] == GL and lv[1]["rate"] is None
   and ('id="w%d"' % P1) not in h and ('name="r%d" value="240"' % lv[0]["id"]) in may and "1,200" in txt(may),
   lambda: (r.status_code, f4, lv, txt(may)[:300]))
r = own.post("/procroom/s1133/paper", data={"back": "ym=2031-05", "bid": str(P2), "l1_item": str(ST3), "l1_name": 'Stockinette roll 3" x 10 MT', "l1_qty": "", "l1_place": "proc"})
f6 = flashes(own)
ck("W6 a product with no quantity is refused in plain words; nothing written", lambda: "type the quantity" in f6 and "Nothing was saved" in f6 and live(P2) == [], lambda: f6)
r = own.post("/procroom/s1133/paper", data={"back": "ym=2031-05", "bid": str(P2), "l1_item": str(ST3), "l1_name": 'Stockinette roll 3" x 10 MT', "l1_qty": "1", "l1_rate": "abc", "l1_place": "proc"})
f7 = flashes(own)
ck("W7 a rate that is not a number is refused; nothing written", lambda: "is not a number" in f7 and live(P2) == [], lambda: f7)
r = own.post("/procroom/s1133/paper", data={"back": "ym=2031-05", "bid": str(P2), "l1_item": str(ST3), "l1_name": 'Stockinette roll 3" x 10 MT', "l1_qty": "1",
                                            "l1_unit": "roll", "l1_rate": "", "l1_place": "proc"})
f8a = flashes(own)
s2 = live(P2)
lid = s2[0]["id"] if s2 else 0
rr = []
for v in ("410", "420", ""):
    own.post("/procroom/s1133/rates", data={"back": "ym=2031-05", "r%d" % lid: v})
    x = db.execute("SELECT rate, rate_read FROM proc_line WHERE id=?", (lid,)).fetchone() or {"rate": "none", "rate_read": None}
    rr.append((flashes(own), x["rate"], x["rate_read"]))
ck("W8 Z-2031-P2 saved with no rate typed -- the paper's Rs 410 rides along; “Save the rates”: 410 (the paper's own) changes nothing, 420 is his, "
   "a blank goes back to the paper's 410",
   lambda: "1 line saved" in f8a and s2 and s2[0]["rate"] is None and s2[0]["rate_read"] == 410
   and rr[0][0] == "No rate changed." and rr[0][1] is None and rr[1][1] == 420 and "Rates saved (1 line)" in rr[1][0] and rr[2][1] is None,
   lambda: (f8a, s2, rr))
r = own.post("/procroom/s1133/paper", data={"back": "ym=2031-05", "bid": str(P3), "l1_item": str(GL), "l1_qty": "1", "l1_place": "proc"})
f9 = flashes(own)
ck("W9 a paper not in the Procedure room is refused (nothing saved); Shavez (a manager) is refused both doors and nothing changes",
   lambda: "nothing was saved" in f9 and live(P3) == []
   and mgr.post("/procroom/s1133/paper", data={"bid": str(P2), "l1_item": str(GL), "l1_qty": "3"}).status_code == 403
   and mgr.post("/procroom/s1133/rates", data={"r%d" % lid: "999"}).status_code == 403
   and live(P2)[0]["rate"] is None and len(live(P2)) == 1, lambda: f9)
L1 = (live(P1) or [{"id": 0}])[0]["id"]
if not L1:                                                           # the control: no line saved by the new door -- one made by the old desk Save
    sd = sys.modules.get("sorting_desk")
    b1 = db.execute("SELECT * FROM bills WHERE id=?", (P1,)).fetchone()
    pr.save_lines(db, b1, [{"no": 1, "item": str(F5), "name": "x", "qty": "5", "place": "proc"}], who="walk", owner=True)
    db.commit()
    L1 = live(P1)[0]["id"]
own.post("/procroom/rates", data={"back": "ym=2031-05", "r%d" % L1: "230"})
flashes(own)
ck("W10 the old rates door (the folded list) still works", lambda: db.execute("SELECT rate FROM proc_line WHERE id=?", (L1,)).fetchone()[0] == 230)
st, h = page()
ck("W11 his page keeps the six tiles the parent's Procedures place reads (#s831tiles a[data-t])",
   lambda: st == 200 and "id=s831tiles" in h and len(re.findall(r'<a class=tile href="#[^"]*" data-t=', h)) == 6, lambda: re.findall(r'<a class=tile[^>]*>', h)[:6])
codes = {u: own.get(u).status_code for u in ("/procroom/month?ym=2031-05", "/procroom/morning")}
codes["mgr /procroom/morning"] = mgr.get("/procroom/morning").status_code
dr = own.get("/procroom/morning/api/open")
dj = dr.get_json(silent=True) or {}
ck("W12 the month end, the morning screen (his and Shavez's) still answer; the count door answers in JSON (no slip book in the walk: ok false)",
   lambda: set(codes.values()) == {200} and dr.status_code in (200, 503) and "ok" in dj, lambda: (codes, dr.status_code, dj))
db.close()
red = [k for k, v in RES.items() if not v]
if EXPECT_RED:
    bad_ = [k for k in GREEN_BOTH if not RES.get(k)] + [k for k, v in RES.items() if v and k not in GREEN_BOTH]
    print("CONTROL: %d red; %s" % (len(red), ("went red as they must" if not bad_ else "NOT AS IT MUST BE: " + ", ".join(bad_))))
    sys.exit(0 if not bad_ else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
