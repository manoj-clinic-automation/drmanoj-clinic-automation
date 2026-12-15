#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1357_app.py -- kit S1357 on the REAL scan app: the live app folder copied into a scratch folder, a fresh database the app makes
itself, MADE-UP rows only (items named as the live list names them or 'WALK ...', no patient). The owner's page and the issue screen
are read through the app, with the switch OFF and ON. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1356_app.py --live <the app folder> --shared <the shared folder> [--files <folder with stationery.py>] --mode kit|control
      kit     = every check green
      control = the S1356 file: V1 V3 V4 V5 V7 V8 red; the rest green
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, MODE, FILES = opt("--live", "/root/assetapp"), opt("--mode", "kit"), opt("--files")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1357app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        if FILES:
            shutil.copy(os.path.join(FILES, "stationery.py"), os.path.join(app, "stationery.py"))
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
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "none.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if "FAILS " not in r.stdout or os.environ.get("S1357_WALK_DEBUG"):
            print(r.stderr[-3000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime, json                                                # noqa: E402
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_STOCK"])            # an empty slip book (the stationery page reads it)
F.executescript("CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT DEFAULT '', state TEXT DEFAULT 'ok');"
                "CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT '');"
                "CREATE TABLE xf_study(id INTEGER PRIMARY KEY, service_id INTEGER, size TEXT, films INTEGER DEFAULT 1);")
for k in range(20001, 20384):
    F.execute("INSERT INTO slip(series, slip_no, day) VALUES('opd', ?, ?)", (k, "2026-12-%02d" % (1 + k % 12)))
F.commit(); F.close()
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
ST = sys.modules.get("stationery")
ck("A0 the real app loads; stationery.py with S1260 mounted", lambda: ST is not None and getattr(ST, "S1260_ON", False))
ST.TODAY = datetime.date(2026, 12, 15)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, role in (("walk_own_s1356", "owner"), ("walk_mgr_s1356", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, u, role))
for k, v in (("stationery.issue_on", "on"), ("stationery.many", "on"), ("stationery.page_on", "on")):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(u):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


C, M = client("walk_own_s1356"), client("walk_mgr_s1356")
ids = {}
i = ST.add_item(db, "OPD slip", "book", None, None, who="walk")[0]
ids["OPD slip"] = i
ST._s1214_set_meta(db, i, "numbered", "clinic", src="opd", who="walk")
db.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 20001, 20400, '2026-12-01', 'walk', '')", (i,))
for n, u, q in (("WALK Register 104", "piece", 8), ("WALK A4 paper", "ream", 2), ("WALK Expense copy", "piece", 0)):
    ids[n] = ST.add_item(db, n, u, None, 3 if n == "WALK Register 104" else None, who="walk")[0]
    ST._s1214_set_meta(db, ids[n], "regular", "clinic", who="walk")
    ST.count(db, {ids[n]: q}, who="walk")
ids["WALK Envelope"] = ST.add_item(db, "WALK Envelope", "piece", None, None, who="walk")[0]
ST._s1214_set_meta(db, ids["WALK Envelope"], "counted", "xray", who="walk")
ST.count(db, {ids["WALK Envelope"]: 100}, who="walk")
db.commit()
ST.issue(db, ids["WALK Register 104"], 1, "lab", who="walk")
ST.issue(db, ids["WALK Register 104"], 1, "lab", who="walk")
db.commit()


def get(c, url):
    r = c.get(url)
    return r.status_code, r.get_data(as_text=True)


def setsw(v):
    if v is None:
        db.execute("DELETE FROM settings WHERE key='stationery.page_on'")
    else:
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('stationery.page_on',?)", (v,))
    db.commit()


def osw(v):
    if v is None:
        db.execute("DELETE FROM settings WHERE key='stationery.order_on'")
    else:
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('stationery.order_on',?)", (v,))
    db.commit()


_, P = get(C, "/stationery")
ck("V0 the S1356 page still drawn for the owner (page_on ON)", lambda: "id=s1356" in P and ">Issue something<" in P)
_, I = get(M, "/stationery/diya")
lst = I[I.find("id=s1356list"):I.find("id=s1357nil") if "id=s1357nil" in I else I.find("class=foot")]
nl = I[I.find("id=s1357nil"):I.find("class=foot")] if "id=s1357nil" in I else ""
ck("V1 Shavez's screen: 'Stock nil (2)' with the expense copy and the OPD book listed greyed, not among the items to tap; no Order banao while the switch is absent",
   lambda: "Stock nil (2)" in nl and "WALK Expense copy" in nl and "OPD slip" in nl and nl.count("class=nilr") == 2 and "WALK Expense copy" not in lst
   and "Order banao" not in I, lambda: (nl[:300], "Order banao" in I))
ck("V2 order_on absent: Shavez refused the order page and the Keep (403); the owner's page 200",
   lambda: M.get("/stationery/order").status_code == 403 and M.post("/stationery/order/keep", data={}).status_code == 403
   and C.get("/stationery/order").status_code == 200)
osw("on")
_, I2 = get(M, "/stationery/diya")
so, O = get(M, "/stationery/order")
_, OO = get(C, "/stationery/order")
ck("V3 order_on ON: 'Order banao' on Shavez's screen (title and stock-nil list); his order page 200 with the back link to the issue screen; the owner's to the Stationery page",
   lambda: I2.count('href="/stationery/order"') == 2 and so == 200 and 'href="/stationery/diya">‹ Stationery' in O and 'href="/stationery">‹ Stationery' in OO,
   lambda: (I2.count('href="/stationery/order"'), so, re.findall(r'href="[^"]*">‹ Stationery', O + OO)))
eid = ids["WALK Expense copy"]
r = M.post("/stationery/order/keep", data={"t%d" % eid: "1", "q%d" % eid: "5", "text": "WALK order", "how": "copied"})
j = r.get_json(silent=True) or {}
row = db.execute("SELECT id, by_whom, lines FROM stk_order ORDER BY id DESC LIMIT 1").fetchone()
ck("V4 Shavez keeps an order (Copy): ok, one line, kept under his name",
   lambda: j.get("ok") and j.get("lines") == 1 and row is not None and row["by_whom"] == "walk_mgr_s1356" and '"qty": 5' in row["lines"], lambda: (j, row and dict(row)))
r2 = M.post("/stationery/order/close", data={"id": row["id"] if row else 0})
ck("V5 Shavez closes it: back to the order page, closed in the history",
   lambda: r2.status_code in (302, 303) and db.execute("SELECT closed_at FROM stk_order WHERE id=?", (row["id"],)).fetchone()[0] != "",
   lambda: r2.status_code)
sw = sys.modules.get("switches")
ck("V7 'Demand orders for Shavez' on his Switches card (default OFF)",
   lambda: sw is not None and any(x[0] == "stationery.order_on" and x[4] == "off" for x in sw.REGISTRY))
setsw("off")
_, I3 = get(M, "/stationery/diya")
ck("V8 page_on OFF: the old many-items screen (as before S1356); the order page still his while order_on is ON",
   lambda: "id=s585form" in I3 and "id=s1356i" not in I3 and M.get("/stationery/order").status_code == 200)
setsw("on")
js = re.findall(r"<script>(.*?)</script>", I2 + O, re.S)
nd = shutil.which("node")
bad = []
if nd:
    for k, s in enumerate(js):
        pth = os.path.join(ARGS[ARGS.index("--inner") + 2], "j%d.js" % k)
        open(pth, "w").write(s)
        rr = subprocess.run([nd, "--check", pth], capture_output=True, text=True)
        if rr.returncode:
            bad.append(rr.stderr[-200:])
    ck("V9 every script on Shavez's two pages parses (node --check)", lambda: not bad, lambda: bad)
if os.environ.get("S1357_DUMP"):
    open(os.path.join(os.environ["S1357_DUMP"], "issue.html"), "w").write(I2)
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
