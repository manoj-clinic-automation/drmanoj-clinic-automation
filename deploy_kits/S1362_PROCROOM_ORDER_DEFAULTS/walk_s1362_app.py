#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1362_app.py -- kit S1362 on the REAL scan app: the live app folder copied into a scratch folder, a fresh database the app makes
itself, a made-up rate list and slip book (no patient: names 'WALK ...', IDs 'WALK0001'), made-up products as the live list names them.
The stock page, the order, the challan check, the defaults page, the slip's items panel and the console door are read and posted
through the app, with the switch OFF and ON. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1362_app.py --live <the app folder> --shared <the shared folder> [--files <folder with procroom.py>] --mode kit|control
      kit     = every check green
      control = the live procroom.py (8ea29543): the S1362 checks red
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, MODE, FILES = opt("--live", "/root/assetapp"), opt("--mode", "kit"), opt("--files")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1362app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        if FILES:
            shutil.copy(os.path.join(FILES, "procroom.py"), os.path.join(app, "procroom.py"))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "none3.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "finance.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if "FAILS " not in r.stdout or os.environ.get("S1362_WALK_DEBUG"):
            print(r.stderr[-4000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime, html, json                                          # noqa: E402

DAY = "2026-12-15"
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])           # a made-up rate list and slip book
F.executescript(
    "CREATE TABLE owner_service(id INTEGER PRIMARY KEY, kind TEXT, name TEXT, grp TEXT DEFAULT '', active INTEGER DEFAULT 1, status TEXT DEFAULT 'approved');"
    "CREATE TABLE owner_service_item(id INTEGER PRIMARY KEY, service_id INTEGER, item TEXT, qty REAL DEFAULT 1, unit TEXT DEFAULT '', ask TEXT DEFAULT '', sizes TEXT DEFAULT '');"
    "CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT DEFAULT '', state TEXT DEFAULT 'ok', no_id_name TEXT DEFAULT '');"
    "CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT '', side TEXT DEFAULT '', sort INTEGER DEFAULT 0);"
    "CREATE TABLE clinic_day_revenue(business_date TEXT);"
    "CREATE TABLE clinic_day_line(business_date TEXT, clinic_id TEXT, section TEXT, patient TEXT DEFAULT '');"
    "CREATE TABLE patient_ref(id INTEGER PRIMARY KEY, clinic_id TEXT, name TEXT);")
for sid, name, grp in ((1, "B/K (Below knee) fibre cast", "Cast / slab"), (2, "A/K (Above knee) fibre cast", "Cast / slab"),
                       (3, "ILI (shoulder)", "Injection (ILI)"), (4, "ASPIRATION", "")):
    F.execute("INSERT INTO owner_service(id, kind, name, grp) VALUES(?,?,?,?)", (sid, "proc", name, grp))
for sid in (1, 2):
    for item, ask, sizes in (("Cast padding", "size_qty", '4",6"'), ("Fibrecast bandage", "size_qty", '2",3",4",5"'),
                             ("Roller bandage", "size_qty", '4",6"'), ("Stockinette", "used_yesno", "")):
        F.execute("INSERT INTO owner_service_item(service_id, item, ask, sizes) VALUES(?,?,?,?)", (sid, item, ask, sizes))
F.execute("INSERT INTO owner_service_item(service_id, item, ask) VALUES(3, 'Inj Loftypred 80 mg OR Inj Viracort 40', 'one_of')")
F.execute("INSERT INTO owner_service_item(service_id, item, ask) VALUES(3, 'Surgiwear D600 drape', 'selectable')")
for sno, svc, nm, side in ((1801, 1, "B/K (Below knee) fibre cast", "R"), (1802, 3, "ILI (shoulder)", "L"), (1803, 4, "ASPIRATION", "")):
    sl = F.execute("INSERT INTO slip(series, slip_no, day, clinic_id, no_id_name) VALUES('xp', ?, ?, '', ?)", (sno, DAY, "WALK patient %d" % sno)).lastrowid
    F.execute("INSERT INTO slip_item(slip_id, kind, service_id, name, side) VALUES(?, 'proc', ?, ?, ?)", (sl, svc, nm, side))
F.commit()
SLIP = {r[1]: r[0] for r in F.execute("SELECT id, slip_no FROM slip")}
F.close()
RES = {}
W_DDL = (
    "CREATE TABLE IF NOT EXISTS proc_order(id INTEGER PRIMARY KEY, day TEXT NOT NULL, supplier TEXT NOT NULL DEFAULT '', "
    "by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', how TEXT NOT NULL DEFAULT 'made', text TEXT NOT NULL DEFAULT '', "
    "closed_at TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '', closed_why TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS proc_order_line(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, item_id INTEGER, "
    "name TEXT NOT NULL DEFAULT '', qty REAL NOT NULL, unit TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_order_line_o ON proc_order_line(order_id)",
    "CREATE TABLE IF NOT EXISTS proc_order_paper(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, bill_id INTEGER NOT NULL, "
    "bill_created_at TEXT NOT NULL DEFAULT '', by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS proc_default(id INTEGER PRIMARY KEY, pkey TEXT NOT NULL, lkey TEXT NOT NULL, item_id INTEGER, "
    "name TEXT NOT NULL DEFAULT '', size TEXT NOT NULL DEFAULT '', qty REAL, unit TEXT NOT NULL DEFAULT '', how TEXT NOT NULL DEFAULT 'fill', "
    "by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '', voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS proc_default_p ON proc_default(pkey)",
    "CREATE TABLE IF NOT EXISTS proc_pack(item_id INTEGER PRIMARY KEY, qty REAL NOT NULL, unit TEXT NOT NULL DEFAULT '', "
    "by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT '')",
)



def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
PR = sys.modules.get("procroom")
ck("A0 the real app loads; procroom.py mounted", lambda: PR is not None and PR.MOUNTED)
PR.TODAY = datetime.date(2026, 12, 15)
dbp = os.environ["ASSETS_DB"]
PR.seed_step(dbp, out=lambda *a: None)
try:
    PR.s1133_rolls(dbp, out=lambda *a: None)                         # Stockinette in 10 m rolls, as live
except Exception:                                                    # noqa: BLE001
    pass
if hasattr(PR, "s1362_ensure_path"):
    PR.s1362_ensure_path(dbp)
else:                                                                # the control: the tables alone (so it goes red, never crashes)
    _c = sqlite3.connect(dbp)
    for _s in W_DDL:
        _c.execute(_s)
    _c.commit()
    _c.close()
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, role in (("walk_own_s1362", "owner"), ("walk_mgr_s1362", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, u, role))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('proc.morning','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
IT = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM proc_item")}
UNIT = {r["name"]: r["unit"] for r in db.execute("SELECT name, unit FROM proc_item")}


def client(u):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


C, M = client("walk_own_s1362"), client("walk_mgr_s1362")


def get(c, url):
    r = c.get(url)
    return r.status_code, r.get_data(as_text=True)


def sset(k, v):
    if v is None:
        db.execute("DELETE FROM settings WHERE key=?", (k,))
    else:
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
    db.commit()


# the shelf: a count on 01-12, the reorder level of Fibrecast 5"
for n, q in (('Fibrecast bandage 5"', 4), ('Fibrecast bandage 4"', 10), ("Betadine lotion", 2), ("Betadine scrub", 0), ("Savlon", 0),
             ('Stockinette 3" (10 m roll)', 1), ("Histocalamine lotion 60 ml", 3), ("Lox 2% (vial)", 1)):
    db.execute("INSERT INTO proc_count(day, item_id, qty, by_whom, at) VALUES('2026-12-01', ?, ?, 'walk', '')", (IT[n], q))
db.execute("UPDATE proc_item SET reorder=5 WHERE id=?", (IT['Fibrecast bandage 5"'],))
cols = {r[1]: r for r in db.execute("PRAGMA table_info(bills)")}


def paper(stamp, day):
    vals = {"kind": "Consumable", "vendor": "Yuvika Surgicals", "bill_date": day, "status": "pending", "lane": "clinic", "subgroup": "procedure",
            "doc_kind": "challan", "stamp_no": stamp, "created_at": day + " 05:00:00", "source_stored": "", "source_orig": "challan.jpg"}
    for c, r in cols.items():
        if c not in vals and r[3] and r[4] is None and not r[5]:
            vals[c] = 0 if "INT" in (r[2] or "").upper() or "REAL" in (r[2] or "").upper() else ""
    vals = {k: v for k, v in vals.items() if k in cols}
    return db.execute("INSERT INTO bills(%s) VALUES(%s)" % (",".join(vals), ",".join("?" * len(vals))), list(vals.values())).lastrowid


db.commit()
SW = "procroom.new_on"

# ---- OFF
sp, P0 = get(C, "/procroom")
ck("W1 switch OFF: /procroom is the old page; Shavez refused /procroom/stock (403); the owner previews it ('Off for Shavez')",
   lambda: sp == 200 and "s831start" in P0 and "s1362stock" not in P0 and M.get("/procroom/stock").status_code == 403
   and "Off for Shavez" in get(C, "/procroom/stock")[1], lambda: (sp, M.get("/procroom/stock").status_code))
swm = sys.modules.get("switches")
ck("W2 his Switches card lists 'New procedure room pages' (off by default)",
   lambda: swm is not None and any(r[0] == SW and r[1] == "New procedure room pages" and r[4] == "off" for r in swm.REGISTRY))
sm, MP = get(C, "/procroom/morning?day=%s&slip=%d" % (DAY, SLIP[1801]))
ck("W3 OFF: the slip's panel is the old one (Saamaan, Hinglish)", lambda: sm == 200 and "Saamaan" in MP and "Items used" not in MP, lambda: (sm, MP[:300]))

# ---- ON
sset(SW, "on")
sp, P1 = get(C, "/procroom")
so, PO = get(C, "/procroom?view=old")
ck("W4 ON: /procroom is the new stock page for the owner; ?view=old the old page", lambda: "s1362stock" in P1 and "s831start" in PO and "s1362stock" not in PO,
   lambda: (sp, P1[:200]))
ss, S1 = get(M, "/procroom/stock")
mn = PR.menu_items("manager") if False else None
ck("W5 Shavez opens the stock page (200), no owner links; English", lambda: ss == 200 and "Procedure room — stock" in S1 and "Defaults per procedure" not in S1
   and "Make the order" in S1, lambda: ss)


def row_of(H, name):
    m = re.search(r'<tr data-id="%d"[^>]*>(.*?)</tr>' % IT[name], H, re.S)
    return m.group(1) if m else ""


r5 = row_of(S1, 'Fibrecast bandage 5"')
rsc = row_of(S1, "Betadine scrub")
ck("W6 Fibrecast 5\" (4 rolls, reorder 5): 'below your reorder level', suggested 6 in the order; Betadine scrub 'stock nil', suggested 1",
   lambda: "below your reorder level" in r5 and 'name="q%d" value="6"' % IT['Fibrecast bandage 5"'] in r5 and "stock nil" in rsc
   and 'name="q%d" value="1"' % IT["Betadine scrub"] in rsc, lambda: (r5[:400], rsc[:300]))
r = M.post("/procroom/order/make", data={"q%d" % IT['Fibrecast bandage 5"']: "6", "q%d" % IT["Betadine scrub"]: "2", "q%d" % IT["Savlon"]: ""})
oid = (db.execute("SELECT id FROM proc_order ORDER BY id DESC LIMIT 1").fetchone() or [0])[0]
o = db.execute("SELECT * FROM proc_order WHERE id=?", (oid,)).fetchone()
ol = [dict(x) for x in db.execute("SELECT * FROM proc_order_line WHERE order_id=? ORDER BY id", (oid,))]
ck("W7 Shavez makes the order: 2 lines (6 rolls, 2 bottles), Yuvika, no rate in the message; redirect to its page",
   lambda: r.status_code in (302, 303) and ("/procroom/order/%d" % oid) in r.headers.get("Location", "") and len(ol) == 2
   and o["supplier"] == "Yuvika Surgicals" and "Fibrecast bandage 5\" — 6 roll" in o["text"] and "₹" not in o["text"] and o["how"] == "made",
   lambda: (r.status_code, o and dict(o), ol))
r2 = M.post("/procroom/order/make", data={"q%d" % IT['Fibrecast bandage 5"']: "6", "q%d" % IT["Betadine scrub"]: "2"})
ck("W8 a second tap on the same order makes no second order", lambda: db.execute("SELECT COUNT(*) FROM proc_order").fetchone()[0] == 1)
sv, V = get(M, "/procroom/order/%d" % oid)
ck("W9 the order page: Order made, Item/Order/Came/Still to come, steps 1-3 in English", lambda: sv == 200 and "Order made" in V and "Still to come" in V
   and "Send from the reception phone" in V and "scan Yuvika" in V and "closes by itself" in V, lambda: (sv, V[:200]))
cl = lambda: [x["text"] for x in C.get("/procroom/api/console").get_json()["lines"]]
ck("W10 the console (owner): order 'made, not sent yet', stock nil; Shavez refused the console door",
   lambda: any("made, not sent yet" in x for x in cl()) and any("stock nil" in x and "Betadine scrub" in x for x in cl())
   and M.get("/procroom/api/console").status_code == 403, lambda: cl())
M.post("/procroom/order/mark", data={"id": oid, "how": "sent"})
bid = paper("B-0901", DAY)
db.commit()
sc, CK = get(M, "/procroom/check/%d?order=%d" % (bid, oid))
ck("W11 the challan check (Shavez): filled in from the order -- Fibrecast 5\" 6, Betadine scrub 2; Goes to; the photo card",
   lambda: sc == 200 and re.search(r'value="%d" selected>Fibrecast bandage 5' % IT['Fibrecast bandage 5"'], CK) and 'name="r2_qty" value="6"' in CK
   and 'name="r1_qty" value="2"' in CK and "Goes to" in CK and "Photo of the challan" in CK and "filled in from the order" in CK, lambda: (sc, CK[:300]))
r = M.post("/procroom/check/save", data={"bid": bid, "order": oid, "r1_item": IT['Fibrecast bandage 5"'], "r1_qty": "4", "r1_place": "proc",
                                         "r2_item": IT["Betadine scrub"], "r2_qty": "", "r2_place": "proc",
                                         "r3_item": IT["Lox 2% (vial)"], "r3_qty": "1", "r3_place": "proc"})
sv, V = get(M, r.headers.get("Location", "/x").replace("http://localhost", ""))
ck("W12 Save -> the order updated: Fibrecast 4 of 6 came, 2 still to come; scrub 0 of 2; the order stays open",
   lambda: r.status_code in (302, 303) and "checked=%d" % bid in r.headers.get("Location", "") and "Order updated" in V
   and "4 of 6 came" in V and "2 still to come" in V and "0 of 2 came" in V and db.execute("SELECT closed_at FROM proc_order WHERE id=?", (oid,)).fetchone()[0] == "",
   lambda: (r.status_code, r.headers.get("Location"), V[:300]))
ck("W13 the console: SHORT -- Fibrecast 4 of 6, scrub 0 of 2", lambda: any("SHORT" in x and "Fibrecast bandage 5" in x for x in cl()), lambda: cl())
_, S2 = get(C, "/procroom/stock")
r5 = row_of(S2, 'Fibrecast bandage 5"')
ck("W14 the stock went up: Fibrecast 5\" 8 roll (4 counted + 4 came), on order 2 still to come, nothing more suggested",
   lambda: "8 roll" in r5 and "on order: 2 still to come" in r5 and 'name="q%d" value=""' % IT['Fibrecast bandage 5"'] in r5, lambda: r5[:500])
bid2 = paper("B-0902", "2026-12-15")
db.commit()
_, CK2 = get(M, "/procroom/check/%d?order=%d" % (bid2, oid))
ck("W15 the second challan is filled in with what is still to come (Fibrecast 2, scrub 2)", lambda: 'name="r1_qty" value="2"' in CK2 and 'name="r2_qty" value="2"' in CK2,
   lambda: CK2[:300])
r = M.post("/procroom/check/save", data={"bid": bid2, "order": oid, "r1_item": IT['Fibrecast bandage 5"'], "r1_qty": "2", "r1_place": "proc",
                                         "r2_item": IT["Betadine scrub"], "r2_qty": "2", "r2_place": "proc"})
oc = db.execute("SELECT closed_at, closed_by FROM proc_order WHERE id=?", (oid,)).fetchone()
ck("W16 everything came: the order closed by itself; the console says 'received in full'",
   lambda: oc[0] != "" and oc[1] == "auto" and any("received in full" in x for x in cl()), lambda: (dict(oc), cl()))
r = M.post("/procroom/order/make", data={"q%d" % IT["Savlon"]: "3"})
oid2 = db.execute("SELECT MAX(id) FROM proc_order").fetchone()[0]
M.post("/procroom/order/close", data={"id": oid2})
ck("W17 'Supplier refused': an order closed without the goods, by Shavez", lambda: db.execute("SELECT closed_by, closed_why FROM proc_order WHERE id=?", (oid2,)).fetchone()[1] == "closed without the goods")
r = M.post("/procroom/received", data={"i1": IT["Savlon"], "q1": "1", "note": "Sanjeevni"})
_, S3 = get(C, "/procroom/stock")
ck("W18 received without a challan: Savlon 1 bottle added to the stock; the console tells him",
   lambda: "1 bottle" in row_of(S3, "Savlon") and any("received without a challan" in x and "Sanjeevni" in x for x in cl()), lambda: (row_of(S3, "Savlon")[:300], cl()))

# ---- defaults
sd, D = get(C, "/procroom/defaults")
ck("W19 the defaults page: his 4 procedures from the rate list, 0 set, 'Not set'; Shavez refused (403)",
   lambda: sd == 200 and "4 procedures from your rate list · 0 set" in D and "Not set" in D and M.get("/procroom/defaults").status_code == 403, lambda: (sd, D[:300]))
stk, bet, glv, his = IT['Stockinette 3" (10 m roll)'], IT["Betadine lotion"], IT["Examination gloves"], IT["Histocalamine lotion 60 ml"]
_, D1 = get(C, "/procroom/defaults?p=1")
lk = re.findall(r'name="r(\d+)_lkey" value="([^"]+)"', D1)
LK = __import__("collections").defaultdict(lambda: "99", {v: k for k, v in lk})
ck("W20 B/K fibre cast's rows: the rate list's kit lines (cast padding, fibrecast, roller, stockinette, the D600 drape); Stockinette asks which product",
   lambda: all(x in dict(LK) for x in ("kit:cast padding", "kit:fibrecast bandage", "kit:roller bandage", "kit:stockinette", "kit:d600 drape"))
   and ('name="r%s_iid"' % LK["kit:stockinette"]) in D1 and "Which product on your stock list?" in D1, lambda: lk)
form = {"p": "1"}
for v, k in LK.items():
    form["r%s_lkey" % k] = v
form.update({"r%s_size" % LK["kit:cast padding"]: '4"', "r%s_qty" % LK["kit:cast padding"]: "1",
             "r%s_size" % LK["kit:fibrecast bandage"]: '4"', "r%s_qty" % LK["kit:fibrecast bandage"]: "2",
             "r%s_qty" % LK["kit:stockinette"]: "0.5", "r%s_iid" % LK["kit:stockinette"]: str(stk), "pk%d_q" % stk: "10", "pk%d_u" % stk: "m",
             "r%s_qty" % LK["kit:d600 drape"]: "1",
             "a1_item": bet, "a1_qty": "5", "a2_item": glv, "a2_qty": "2", "a3_item": his, "a3_qty": "5", "a3_how": "only",
             "pk%d_q" % bet: "100", "pk%d_u" % bet: "ml", "pk%d_q" % his: "60", "pk%d_u" % his: "ml"})
r = C.post("/procroom/defaults/save", data=form)
dr = {x["lkey"]: dict(x) for x in db.execute("SELECT * FROM proc_default WHERE voided_at='' AND pkey=?", (PR.norm("B/K (Below knee) fibre cast"),))}
ck("W21 Save: 7 rows -- fibrecast 4\" x 2, padding 4\" x 1, stockinette 0.5 m (pack 10 m), drape 1, Betadine 5 ml (pack 100 ml), gloves 2 pairs, Histocalamine only when used",
   lambda: len(dr) == 7 and dr["kit:fibrecast bandage"]["size"] == '4"' and dr["kit:fibrecast bandage"]["qty"] == 2 and dr["kit:stockinette"]["unit"] == "m"
   and dr["kit:stockinette"]["item_id"] == stk and dr["item:%d" % bet]["unit"] == "ml" and dr["item:%d" % glv]["unit"] == "pair" and dr["item:%d" % his]["how"] == "only"
   and "kit:roller bandage" not in dr, lambda: (r.status_code, list(dr), [(k, v["qty"], v["unit"]) for k, v in dr.items()]))
_, D2 = get(C, "/procroom/defaults")
ck("W22 the list now says 1 set (B/K fibre cast 'Set')", lambda: "· 1 set" in D2 and ">Set<" in D2, lambda: D2[:400])
C.post("/procroom/defaults/copy", data={"p": "2", "from": "1"})
ck("W23 Copy from B/K to A/K: the same 7 rows on A/K", lambda: db.execute("SELECT COUNT(*) FROM proc_default WHERE voided_at='' AND pkey=?",
                                                                       (PR.norm("A/K (Above knee) fibre cast"),)).fetchone()[0] == 7)

# ---- the slip's items panel, ON
sm, MP = get(M, "/procroom/morning?day=%s&slip=%d" % (DAY, SLIP[1801]))
pre = "u%d_" % SLIP[1801]
ck("W24 the slip's panel (Shavez, ON): 'Items used — slip 1801' (title and page), English, filled from the default: Fibrecast 4\" x 2, stockinette 0.5 m, Betadine 5 ml; Histocalamine empty (only when used); no gloves rule line",
   lambda: sm == 200 and "Items used — slip 1801" in MP and "Saamaan" not in MP and re.search(r'name="%sp1_k\d+_s".*?<option value="4&#34;" selected>4&#34;</option>.*?</select>' % pre, MP, re.S)
   and 'name="%sp1_k%d_a" value="0.5"' % (pre, 4) in MP and 'name="%sp1_d%d_q" value="5"' % (pre, bet) in MP and 'name="%sp1_d%d_q" value=""' % (pre, his) in MP
   and "added by themselves" not in MP and "Filled in from the default" in MP, lambda: (sm, re.findall(r'name="%s[^"]+"[^>]*>' % pre, MP)[:14]))
form = {"day": DAY, "refs": "xp:%d" % SLIP[1801], "only": "1801", "back": "",
        pre + "p1_k1_s": '4"', pre + "p1_k1_q": "1", pre + "p1_k2_s": '4"', pre + "p1_k2_q": "3", pre + "p1_k4_a": "0.5", pre + "p1_xd600_c": "1",
        pre + "p1_d%d_q" % bet: "5", pre + "p1_d%d_q" % glv: "2", pre + "p1_d%d_q" % his: ""}
r = M.post("/procroom/morning/save", data=form)
us = {x["name"]: dict(x) for x in db.execute("SELECT u.* FROM proc_use u JOIN proc_use_slip s ON s.id=u.use_slip_id WHERE s.slip_ref=? AND u.voided_at='' AND s.voided_at=''",
                                              ("xp:%d" % SLIP[1801],))}
ck("W25 Save (Fibrecast changed to 3 for this patient): Betadine 5 ml and gloves 2 pairs as default lines, stockinette 0.5 m, no allowance gloves on top",
   lambda: us.get("Fibrecast bandage", {}).get("qty") == 3 and us["Betadine lotion"]["unit"] == "ml" and us["Betadine lotion"]["src"] == "default"
   and us["Examination gloves"]["qty"] == 2 and us["Examination gloves"]["src"] == "default" and us["Stockinette"]["unit"] == "m" and us["Stockinette"]["item_id"] == stk
   and not any(v["src"] == "gloves" for v in us.values()) and "Histocalamine lotion 60 ml" not in us, lambda: [(k, v["qty"], v["unit"], v["src"]) for k, v in us.items()])
_, S4 = get(C, "/procroom/stock")
ck("W26 the stock in packs: Betadine 1.95 bottle (195 ml); Stockinette 0.95 roll (9.5 m)",
   lambda: "1.95 bottle (195 ml)" in row_of(S4, "Betadine lotion") and "0.95 roll (9.5 m)" in row_of(S4, 'Stockinette 3" (10 m roll)'),
   lambda: (row_of(S4, "Betadine lotion")[:300], row_of(S4, 'Stockinette 3" (10 m roll)')[:300]))
sm2, MP2 = get(M, "/procroom/morning?day=%s&slip=%d" % (DAY, SLIP[1801]))
ck("W27 reopened: the saved amounts come back (Fibrecast 3, Betadine 5)", lambda: 'name="%sp1_k2_q" value="3"' % pre in MP2 and 'name="%sp1_d%d_q" value="5"' % (pre, bet) in MP2
   and "Saved —" in MP2, lambda: MP2[:300])
pre2 = "u%d_" % SLIP[1802]
sm3, MP3 = get(M, "/procroom/morning?day=%s&slip=%d" % (DAY, SLIP[1802]))
ck("W28 a procedure not set (ILI shoulder): no default lines, the gloves rule as before (1 pair)", lambda: "Items used — slip 1802" in MP3 and "_d" not in "".join(re.findall(r'name="%s[^"]+"' % pre2, MP3))
   and "Gloves: 1 pair added by themselves" in MP3, lambda: MP3[:400])
r = M.post("/procroom/morning/save", data={"day": DAY, "refs": "xp:%d" % SLIP[1802], "only": "1802", "back": "", pre2 + "p1_k%d_o" % 9: "Inj Loftypred 80 mg"})
us2 = [dict(x) for x in db.execute("SELECT u.* FROM proc_use u JOIN proc_use_slip s ON s.id=u.use_slip_id WHERE s.slip_ref=? AND u.voided_at=''", ("xp:%d" % SLIP[1802],))]
ck("W29 its Save: the gloves by the rule (src gloves, 1 pair), as before", lambda: any(u["src"] == "gloves" and u["qty"] == 1 for u in us2), lambda: us2)
with ar.app.test_request_context("/"):
    MI = PR.menu_items("manager")
ck("W29b the menu says 'Procedures — items used' and gives Shavez 'Procedure room stock' while ON",
   lambda: any(lab == "Procedures — items used" for _k, lab, _u in MI) and any(k == "s1362_stock" for k, _l, _u in MI), lambda: MI)
sj, JS = get(M, "/procroom/desk.js")
ck("W30 the desk's tap says 'Items' (English) while ON", lambda: sj == 200 and "'Items to fill: '" in JS and "Saamaan baaki" not in JS)
ck("W31 the console: items still to fill (slip 1803)", lambda: any("items still to fill on 1 patient slip" in x for x in cl()), lambda: cl())

# ---- OFF again: everything as before
sset(SW, None)
sm4, MP4 = get(C, "/procroom/morning?day=%s&slip=%d" % (DAY, SLIP[1801]))
_, JS2 = get(C, "/procroom/desk.js")
ck("W32 OFF again: the old panel and words; /procroom the old page; Shavez refused the stock page",
   lambda: "Saamaan" in MP4 and "Items used" not in MP4 and "Saamaan baaki" in JS2 and "s831start" in get(C, "/procroom")[1]
   and M.get("/procroom/stock").status_code == 403 and M.post("/procroom/order/make", data={}).status_code == 403)

if os.environ.get("S1362_DUMP"):
    sset(SW, "on")
    db.execute("INSERT INTO proc_count(day, item_id, qty, by_whom, at) VALUES('2026-12-14', ?, 0, 'walk', '')", (IT["Anawin (vial)"],))
    vc = {r[1]: r for r in db.execute("PRAGMA table_info(vendors)")}
    vv = {"name": "Yuvika Surgicals", "phone": "9" * 10}
    for c_, r_ in vc.items():
        if c_ not in vv and r_[3] and r_[4] is None and not r_[5]:
            vv[c_] = ""
    db.execute("INSERT INTO vendors(%s) VALUES(%s)" % (",".join(vv), ",".join("?" * len(vv))), list(vv.values()))
    db.commit()
    _, SD = get(C, "/procroom/stock")
    open(os.path.join(os.environ["S1362_DUMP"], "stock.html"), "w").write(SD)
    open(os.path.join(os.environ["S1362_DUMP"], "check.html"), "w").write(get(M, "/procroom/check/%d?order=%d" % (bid, oid))[1])
    oid3 = db.execute("INSERT INTO proc_order(day, supplier, by_whom, at, how, text) VALUES(?, 'Yuvika Surgicals', 'walk', '', 'made', ?)",
                      (DAY, "Dr Manoj Agarwal Clinic — procedure room order\nDate - 15-12-2026\n\n1. Savlon — 3 bottle")).lastrowid
    db.execute("INSERT INTO proc_order_line(order_id, item_id, name, qty, unit) VALUES(?,?,'Savlon',3,'bottle')", (oid3, IT["Savlon"]))
    db.commit()
    open(os.path.join(os.environ["S1362_DUMP"], "order.html"), "w").write(get(M, "/procroom/order/%d" % oid3)[1])
    sset(SW, None)

g_ = sum(1 for v in RES.values() if v)
print("FAILS %d WALK %d/%d" % (len(RES) - g_, g_, len(RES)))
