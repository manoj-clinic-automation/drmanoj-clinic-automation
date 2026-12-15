#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1365.py -- kit S1365 on the REAL X-ray modules (xray_film.py, xray_place.py, and xray_order.py for the kit) mounted on a small
Flask app with a made-up finance.db and a made-up assets.db (film counts, a supplier with a made-up number typed at run time, film bills
named 'WALK'). The reception phone and the phones are stubs (files). Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1365.py --finance <folder with xray_film.py + xray_place.py> [--files <folder with the kit's xray_film.py + xray_order.py>] --mode kit|control
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile, json

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1365_")
    try:
        app = os.path.join(work, "fin")
        os.makedirs(app)
        for f in ("xray_film.py", "xray_place.py"):
            shutil.copy(os.path.join(opt("--finance"), f), app)
        if opt("--files"):
            for f in ("xray_film.py", "xray_order.py"):
                if os.path.exists(os.path.join(opt("--files"), f)):
                    shutil.copy(os.path.join(opt("--files"), f), app)
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), XRAYORDER_WA_STUB=os.path.join(work, "wa.jsonl"),
                   XRAYORDER_PUSH_STUB=os.path.join(work, "push.jsonl"), XRAYORDER_NOW="2026-12-15T07:30:00", XRAYFILM_NOW="2026-12-15T07:30:00")
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if "FAILS " not in r.stdout or os.environ.get("S1365_WALK_DEBUG"):
            print(r.stderr[-3000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD, WORK = ARGS[ARGS.index("--inner") + 1], ARGS[ARGS.index("--inner") + 2]
sys.path.insert(0, APPD)
import datetime as dt                                                # noqa: E402
from flask import Flask, g                                           # noqa: E402

FDB = os.path.join(WORK, "finance.db")
A = sqlite3.connect(os.environ["ASSETS_DB"])
A.executescript("CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT);"
                "CREATE TABLE bills(id INTEGER PRIMARY KEY, created_at TEXT, vendor TEXT, bill_date TEXT, subgroup TEXT, status TEXT DEFAULT 'pending', dup_of INTEGER, total_amount REAL);"
                "CREATE TABLE bill_items(id INTEGER PRIMARY KEY, bill_id INTEGER, item_name TEXT, quantity REAL);")
A.commit()
RES = {}
W_DDL = """
CREATE TABLE IF NOT EXISTS xo_order (id INTEGER PRIMARY KEY, size TEXT NOT NULL, boxes REAL NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL,
  by_whom TEXT NOT NULL, how TEXT NOT NULL DEFAULT 'auto', text TEXT NOT NULL DEFAULT '', msg_id INTEGER, msg_status TEXT NOT NULL DEFAULT '',
  msg_at TEXT NOT NULL DEFAULT '', msg_error TEXT NOT NULL DEFAULT '', tech_id INTEGER, tech_status TEXT NOT NULL DEFAULT '',
  closed_at TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '', closed_why TEXT NOT NULL DEFAULT '', told_done INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS xo_alloc (id INTEGER PRIMARY KEY, src TEXT NOT NULL UNIQUE, order_id INTEGER NOT NULL, boxes REAL NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS xo_note (id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, at TEXT NOT NULL);
"""


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


import xray_film as XF                                               # noqa: E402
NOW = {"u": "manoj"}


def db():
    if "con" not in g:
        g.con = sqlite3.connect(FDB, timeout=20)
        g.con.row_factory = sqlite3.Row
    return g.con


def require(*roles, unit=None):
    u = NOW["u"]
    return {"user": u, "roles": ["checker"] if u == "manoj" else ["maker"]}, None


app = Flask(__name__)
app.secret_key = "walk"
XF._today = lambda: dt.date(2026, 12, 15)
XF.init(app, db, require, None, unit="slips")
XO = sys.modules.get("xray_order")
ck("A0 the X-ray modules mount; xray_order mounted beside them", lambda: XO is not None and getattr(XO, "XF", None) is XF)
if XO is None:                                                       # the control: a stand-in that does nothing (its checks go red)
    class _No:
        def tick(self, con):
            return {}

        def console_lines(self, con):
            return []
    XO = _No()
    _c = sqlite3.connect(FDB)
    _c.executescript(W_DDL)
    _c.commit()
    _c.close()
con = sqlite3.connect(FDB)
con.row_factory = sqlite3.Row
con.executescript("CREATE TABLE IF NOT EXISTS slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT DEFAULT '', state TEXT DEFAULT 'ok', "
                  "no_id_name TEXT DEFAULT '', name_seen TEXT DEFAULT '', paid_mode TEXT DEFAULT '');"
                  "CREATE TABLE IF NOT EXISTS slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT '', side TEXT DEFAULT '', "
                  "sort INTEGER DEFAULT 0, price_p INTEGER DEFAULT 0, discount_p INTEGER DEFAULT 0);"
                  "CREATE TABLE IF NOT EXISTS owner_service(id INTEGER PRIMARY KEY, kind TEXT, name TEXT, code TEXT DEFAULT '', grp TEXT DEFAULT '', active INTEGER DEFAULT 1);"
                  "CREATE TABLE IF NOT EXISTS clinic_day_line(business_date TEXT, clinic_id TEXT, section TEXT, patient TEXT DEFAULT '', amount REAL, mode TEXT DEFAULT '');"
                  "CREATE TABLE IF NOT EXISTS clinic_day_revenue(business_date TEXT);")
XF.ensure(con)
con.execute("UPDATE xf_contact SET phone=? WHERE role='films_supplier'", ("9" * 10,))
con.execute("UPDATE xf_setting SET value='2026-12-01' WHERE key='spare.from'")
sv = con.execute("INSERT INTO xf_save (day, saved_at, saved_by) VALUES ('2026-12-01','x','walk')").lastrowid
for k in range(14):                                                  # 8x10: 150 -> 20 over 13 days (10 a day): due; 11x14: hardly used
    d = "2026-12-%02d" % (1 + k)
    con.execute("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by) VALUES (?,?,?,?,?,?)", (sv, d, "8x10", 150 - 10 * k, d, "walk"))
    con.execute("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by) VALUES (?,?,?,?,?,?)", (sv, d, "11x14", 150 - k // 7, d, "walk"))
con.commit()
st = XF.size_state(con, "8x10", dt.date(2026, 12, 15))
ck("W0 the made-up counts: 8x10 due (20 left, ~10 a day, no spare box); 11x14 not due", lambda: st["due"] and not XF.size_state(con, "11x14", dt.date(2026, 12, 15))["due"], lambda: st)
C = app.test_client()


def as_(u):
    NOW["u"] = u


def lines(p):
    return [json.loads(x) for x in open(p, encoding="utf-8")] if os.path.exists(p) else []


WA, PU = os.environ["XRAYORDER_WA_STUB"], os.environ["XRAYORDER_PUSH_STUB"]
os.environ["XRAYORDER_NOW"] = "2026-12-15T08:30:00"
t0 = XO.tick(con) if XO else {}
ck("W1 switch OFF (absent): a run does nothing; the console says 'order needed (automatic orders are off)'",
   lambda: t0.get("off") and con.execute("SELECT COUNT(*) FROM xo_order").fetchone()[0] == 0
   and any("automatic orders are off" in x for x in [l["text"] for l in XO.console_lines(con)]), lambda: t0)
as_("manoj")
r = C.get("/finance/slips/xray")
P0 = r.get_data(as_text=True)
ck("W2 OFF: his X-rays page keeps the WhatsApp link, says 'Automatic orders are off — order a box', shows his settings card (Off)",
   lambda: r.status_code == 200 and "xp-pill wa" in P0 and "Automatic orders are off" in P0 and "Automatic orders — your settings" in P0, lambda: (r.status_code, P0[:300]))
A.execute("INSERT INTO settings(key, value) VALUES('xray.auto_order','on')"); A.commit()
t1 = XO.tick(con)
o = con.execute("SELECT * FROM xo_order").fetchall() if con.execute("SELECT 1 FROM sqlite_master WHERE name='xo_order'").fetchone() else []
wa, pu = lines(WA), lines(PU)
ck("W3 ON: the run orders 1 box of 8x10 (not 11x14), sends it to the films supplier from the reception phone, pushes to manoj and shavez",
   lambda: len(o) == 1 and o[0]["size"] == "8x10" and o[0]["boxes"] == 1 and o[0]["how"] == "auto" and o[0]["msg_at"] != ""
   and len(wa) == 1 and "8×10 film — 1 box" in wa[0]["text"] and sorted(p["user"] for p in pu) == ["manoj", "shavez"], lambda: (t1, [dict(x) for x in o], wa, pu))
ck("W4 Awdhesh has no number yet: not told, said so", lambda: con.execute("SELECT tech_status FROM xo_order").fetchone()[0] == "no number")
t2 = XO.tick(con)
ck("W5 a second run: no second order, nothing sent twice", lambda: con.execute("SELECT COUNT(*) FROM xo_order").fetchone()[0] == 1 and len(lines(WA)) == 1, lambda: t2)
r = C.post("/finance/slips/film/owner/contact", data={"op": "add", "name": "Awdhesh", "firm": "Clinic", "role": "xray_tech", "phone": "9" * 10})
tech = con.execute("SELECT * FROM xf_contact WHERE role='xray_tech'").fetchone()
ck("W6 his contacts list takes the new role 'X-ray technician' (Awdhesh added on the Film & stock page)", lambda: tech is not None, lambda: (r.status_code, r.get_data(as_text=True)[:300]))
oid = o[0]["id"] if o else 0
r = C.post("/finance/slips/film/order/resend", data={"id": oid})
wa = lines(WA)
ck("W7 Send again: the order again and Awdhesh told ('X-ray film ordered from Jugnu Medicos today: 8×10, 1 box')",
   lambda: any(w["vendor"] == "Awdhesh (X-ray)" and "ordered from Jugnu Medicos today: 8×10, 1 box" in w["text"] for w in wa), lambda: wa)
P1 = C.get("/finance/slips/xray").get_data(as_text=True)
ck("W8 his X-rays page: the 8x10 card says 'Ordered automatically — 1 box' (no WhatsApp link); envelope lines and their script; settings card On",
   lambda: "Ordered automatically — 1 box" in P1 and "xp-pill wa" not in P1 and P1.count("xo-env") >= 2 and "/scanapp/stationery/api/envelopes" in P1
   and ">On<" in P1, lambda: P1[P1.find("8×10"):P1.find("8×10") + 400])
as_("shavez")
r = C.get("/finance/slips/film/order/%d" % oid)
V = r.get_data(as_text=True)
ck("W9 the order page (Shavez): sent, waiting; Order/Came/Still to come; what went out; Awdhesh told", lambda: r.status_code == 200 and "sent, waiting" in V
   and "Still to come" in V and "Awdhesh — told ✓" in V, lambda: (r.status_code, V[:400]))
S = C.get("/finance/slips/film/subah").get_data(as_text=True)
ck("W10 Shavez's morning film count page shows the order's state under its title", lambda: "Ordered automatically — 1 box" in S, lambda: S[:400])
ck("W11 the console door: the owner 200 with 'X-ray film ordered 15-12 — 8×10 1 box, waiting (Awdhesh told)'; Shavez refused (403)",
   lambda: C.get("/finance/slips/film/order/api/console").status_code == 403 and (as_("manoj") or True)
   and any("X-ray film ordered 15-12" in l["text"] and "Awdhesh told" in l["text"] for l in C.get("/finance/slips/film/order/api/console").get_json()["lines"]))
os.environ["XRAYORDER_NOW"] = "2026-12-18T09:30:00"
n0 = len(lines(PU))
XO.tick(con)
XO.tick(con)
late = [p for p in lines(PU)[n0:] if p["payload"]["title"] == "X-ray films not come yet"]
ck("W12 three days, no bill: one reminder each to manoj and shavez that morning, not repeated by the next run",
   lambda: sorted(p["user"] for p in late) == ["manoj", "shavez"], lambda: late)
A.execute("INSERT INTO bills(id, created_at, vendor, bill_date, subgroup) VALUES(1, '2026-12-18 10:00:00', 'WALK Jugnu Medicos', '2026-12-18', 'xray_small')")
A.execute("INSERT INTO bill_items(bill_id, item_name, quantity) VALUES(1, 'X-RAY FILM 10X12', 1)")
A.commit()
os.environ["XRAYORDER_NOW"] = "2026-12-18T11:00:00"
XO.tick(con)
src = con.execute("SELECT src, size FROM xf_purchase").fetchall()
ck("W13 a film bill whose size the reader cannot say is copied with no size: the order stays open", lambda: len(src) == 1 and src[0]["size"] == ""
   and con.execute("SELECT closed_at FROM xo_order WHERE id=?", (oid,)).fetchone()[0] == "", lambda: [dict(x) for x in src])
as_("shavez")
V2 = C.get("/finance/slips/film/order/%d" % oid).get_data(as_text=True)
r = C.post("/finance/slips/film/order/check", data={"id": oid, "src": src[0]["src"] if src else "", "size": "8x10", "boxes": "1"})
oc = con.execute("SELECT closed_at, closed_by FROM xo_order WHERE id=?", (oid,)).fetchone()
wa = lines(WA)
came = [p for p in lines(PU) if p["payload"]["title"] == "X-ray films came"]
ck("W14 Shavez checks the bill (8x10, 1 box) on the order page: the order closes by itself; Awdhesh, manoj and shavez told",
   lambda: "Correct — Save" in V2 and oc["closed_by"] == "auto" and any("films came today" in w["text"] for w in wa) and sorted(p["user"] for p in came) == ["manoj", "shavez"],
   lambda: (dict(oc), wa[-1:], came))
ck("W15 his size word written to xray_film's own table (xf_bill_size, set_by shavez)", lambda: con.execute("SELECT set_by FROM xf_bill_size").fetchone()[0] == "shavez")
as_("manoj")
ck("W16 the console: 'X-ray films came — 8×10, order received in full'",
   lambda: any("received in full" in l["text"] for l in C.get("/finance/slips/film/order/api/console").get_json()["lines"]))
C.post("/finance/slips/film/order/new", data={"size": "11x14", "boxes": "1"})
o2 = con.execute("SELECT * FROM xo_order WHERE size='11x14'").fetchone()
C.post("/finance/slips/film/order/close", data={"id": o2["id"] if o2 else 0})
ck("W17 he orders an 11x14 box by hand (sent at once) and closes it as refused", lambda: o2 is not None and o2["how"] == "manual" and o2["msg_at"] != ""
   and con.execute("SELECT closed_why FROM xo_order WHERE id=?", (o2["id"],)).fetchone()[0] == "closed without the films")
A.execute("DELETE FROM settings WHERE key='xray.auto_order'"); A.commit()
P3 = C.get("/finance/slips/xray").get_data(as_text=True)
ck("W18 OFF again: the settings card says Off; no new order is made by a run", lambda: ">Off<" in P3 and XO.tick(con).get("off"))
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
