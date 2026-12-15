#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1357_app.py -- kit S1357 on the REAL scan app: the live app folder copied into a scratch folder, a fresh database the app makes
itself, MADE-UP rows only (items named as the live list names them or 'WALK ...', no patient). The owner's page and the issue screen
are read through the app, with the switch OFF and ON. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1357_app.py --live <the app folder> --shared <the shared folder> --step <step_s1357.py> [--files <folder>] --mode kit|control
      kit     = every check green
      control = the S1356 file (9fec5884): the S1357 checks red
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, MODE, FILES = opt("--live", "/root/assetapp"), opt("--mode", "kit"), opt("--files")
STEP = os.path.abspath(opt("--step", "step_s1357.py"))

if "--inner" not in ARGS:
    if "--step" in ARGS:
        ARGS[ARGS.index("--step") + 1] = STEP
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
                "CREATE TABLE xf_study(id INTEGER PRIMARY KEY, service_id INTEGER, size TEXT, films INTEGER DEFAULT 1);"
                "CREATE TABLE physio_session(id INTEGER PRIMARY KEY, course_id INTEGER, day TEXT, slip_no INTEGER, amount_p INTEGER DEFAULT 0, voided_at TEXT DEFAULT '');")
for k in range(4101, 4132):
    F.execute("INSERT INTO physio_session(course_id, day, slip_no) VALUES(1, ?, ?)", ("2026-12-%02d" % (1 + (k - 4101) // 3), k))
F.execute("INSERT INTO physio_session(course_id, day, slip_no) VALUES(1, '2026-12-02', 18400)")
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
STEPOUT = lambda *a: subprocess.run([sys.executable, "-B", STEP, os.environ["ASSETS_DB"]] + list(a), capture_output=True, text=True, timeout=60).stdout.strip()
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
for n, src, w in (("OPD slip", "opd", "clinic"), ("Physio slip", "", "clinic"), ("Booking slip", "lab_booking", "lab")):
    ids[n] = ST.add_item(db, n, "book", None, None, who="walk")[0]
    ST._s1214_set_meta(db, ids[n], "numbered", w, src=src, who="walk")
for a, b in ((20001, 20400), (20401, 21200)):
    db.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?,?,?,'2026-12-01','walk','')", (ids["OPD slip"], a, b))
db.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?,4201,4600,'2026-12-01','walk','')", (ids["Physio slip"],))
for n, u, q in (("WALK Register 104", "piece", 8), ("WALK A4 paper", "ream", 2), ("WALK Expense copy", "piece", 0)):
    ids[n] = ST.add_item(db, n, u, None, None, who="walk")[0]
    ST._s1214_set_meta(db, ids[n], "regular", "clinic", who="walk")
    ST.count(db, {ids[n]: q}, who="walk")
ids["WALK Envelope"] = ST.add_item(db, "WALK Envelope", "piece", None, None, who="walk")[0]
ST._s1214_set_meta(db, ids["WALK Envelope"], "counted", "xray", who="walk")
ST.count(db, {ids["WALK Envelope"]: 100}, who="walk")
db.commit()


def get(c, url):
    r = c.get(url)
    return r.status_code, r.get_data(as_text=True)


def sset(k, v):
    if v is None:
        db.execute("DELETE FROM settings WHERE key=?", (k,))
    else:
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
    db.commit()


ap = STEPOUT("apply")
ck("U1 the data step: the Physio slip reads Bhati's register; the running book 3801-4200 entered; again ALREADY",
   lambda: ap.startswith("APPLIED src_set=True running_book=new") and STEPOUT("apply").startswith("ALREADY"), lambda: ap)
un = STEPOUT("undo")
ck("U2 undo takes it back exactly; apply again works", lambda: "src=none running=no marker=no" in un and STEPOUT("apply").startswith("APPLIED"), lambda: un)
_, I = get(M, "/stationery/diya")
tb = I[I.find("<table>"):I.find("</table>")]
ck("U3 Shavez's screen (orders OFF): Regular with Issue steppers; Printed & numbered with no Issue ('use se track', 'NK system'); no Order column",
   lambda: "id=s1357" in I and 'name="q%d"' % ids["WALK Register 104"] in tb and 'name="q%d"' % ids["WALK Envelope"] not in tb
   and "use se track" in tb and "NK system" in tb and 'name="o' not in tb and "Issue save karo" in I, lambda: (len(I), tb[:300]))
ck("U4 books left: OPD ≈ 2 books (817 slips, 400 a book); Physio from the register -- No. 4131 in use, < 1 book on 3801-4200 + 4201-4600 (469)",
   lambda: "≈ 2 books" in tb and "817 slips left" in tb and "No. 4131 in use" in tb and "469 slips left" in tb and "100 a book" in tb, lambda: tb[:600])
ck("U5 orders OFF: Shavez refused the order pages (403); the owner's screen has the Order column, in English",
   lambda: M.get("/stationery/order").status_code == 403 and M.post("/stationery/order/make", data={}).status_code == 403
   and 'name="o%d"' % ids["OPD slip"] in get(C, "/stationery/diya")[1] and "Make the order" in get(C, "/stationery/diya")[1])
sset("stationery.order_on", "on")
r = M.post("/stationery/order/make", data={"o%d" % ids["WALK Expense copy"]: "5", "o%d" % ids["OPD slip"]: "1"})
oid = (db.execute("SELECT id FROM stk_order ORDER BY id DESC LIMIT 1").fetchone() or [0])[0]
o = db.execute("SELECT * FROM stk_order WHERE id=?", (oid,)).fetchone()
ck("U6 Order banao (Shavez): one order, Expense copy 5 and OPD one book = numbers 21201-21600; redirect to its page",
   lambda: r.status_code in (302, 303) and ("/stationery/order/%d" % oid) in r.headers.get("Location", "") and o["how"] == "made"
   and '"count": 400' in o["lines"] and "21201–21600" in o["lines"] and "numbers 21201 to 21600" in o["text"], lambda: (r.status_code, o and dict(o)))
sv, V = get(M, "/stationery/order/%d" % oid)
ck("U7 the order page (Shavez, Hinglish): Order ban gaya, Order / Aaya / Baaki, the message, steps 1-3",
   lambda: sv == 200 and "Order ban gaya" in V and "Baaki" in V and "Reception phone se bhejo" in V and "Order aaya" in V and "apne aap band" in V,
   lambda: (sv, V[:200]))
cl = lambda: [x["text"] for x in C.get("/stationery/api/console").get_json()["lines"]]
ck("U8 the console (owner): 'made, not sent yet' + stock nil; Shavez refused the console door", lambda: any("made, not sent yet" in x for x in cl())
   and any("stock nil — WALK Expense copy" in x for x in cl()) and M.get("/stationery/api/console").status_code == 403, lambda: cl())
M.post("/stationery/order/mark", data={"id": oid, "how": "sent"})
ck("U9 Send marks the order sent; the console says sent, waiting", lambda: db.execute("SELECT how FROM stk_order WHERE id=?", (oid,)).fetchone()[0] == "sent"
   and any("order sent" in x and "waiting" in x for x in cl()), lambda: cl())
C.post("/stationery/received", data={"item": ids["WALK Expense copy"], "qty": "3", "day": "2026-12-15", "note": "walk"})
C.post("/stationery/print", data={"item": ids["OPD slip"], "from_no": "21201", "to_no": "21600", "day": "2026-12-15"})
_, V2 = get(M, "/stationery/order/%d" % oid)
ck("U10 3 of 5 came and the OPD book came: the order stays open; Baaki 2; the console flags SHORT",
   lambda: db.execute("SELECT closed_at FROM stk_order WHERE id=?", (oid,)).fetchone()[0] == "" and any("SHORT — WALK Expense copy: 3 of 5" in x for x in cl()),
   lambda: cl())
C.post("/stationery/received", data={"item": ids["WALK Expense copy"], "qty": "2", "day": "2026-12-15", "note": "walk"})
_, V3 = get(M, "/stationery/order/%d" % oid)
row = db.execute("SELECT closed_at, closed_by FROM stk_order WHERE id=?", (oid,)).fetchone() or ("", "")
ck("U11 everything came: the order closed itself; the page says closed; the console says received in full",
   lambda: row[0] != "" and row[1].startswith("auto") and "Order band" in V3 and any("received in full" in x for x in cl()), lambda: (tuple(row), cl()))
M.post("/stationery/order/make", data={"o%d" % ids["WALK A4 paper"]: "1"})
o2 = (db.execute("SELECT id FROM stk_order ORDER BY id DESC LIMIT 1").fetchone() or [0])[0]
M.post("/stationery/order/close", data={"id": o2, "back": "view"})
ck("U12 a refused order closed by hand from its page ('without the goods')",
   lambda: "without the goods" in ((db.execute("SELECT closed_by FROM stk_order WHERE id=?", (o2,)).fetchone() or [""])[0] or ""))
before = ST.stock_of(db, ids["WALK Register 104"])
M.post("/stationery/diya/many", data={"place": "lab", "q%d" % ids["WALK Register 104"]: "2"})
ck("U13 the issue Save from the new table (S585's post): Register 104 8 -> 6", lambda: before == 8 and ST.stock_of(db, ids["WALK Register 104"]) == 6)
_, P = get(C, "/stationery")
ck("U14 the owner's page: Issue only on regular rows (none on the envelope); numbered rows in books",
   lambda: ("?item=%d\"" % ids["WALK Register 104"]) in P and ("?item=%d\"" % ids["WALK Envelope"]) not in P and "slips left · 400 a book" in P)
sc, CK = get(M, "/stationery/check/99999?order=%d" % oid)
with ar.app.test_request_context("/"):
    try:
        bk = ST._back({"back": "order:%d:7" % oid})
    except Exception as _e:                                          # noqa: BLE001
        bk = repr(_e)
ck("U15 the check page answers (nothing waiting for an unknown paper); a Save from it returns to the order with 'checked'",
   lambda: sc == 200 and "check ho chuka" in CK and bk.endswith("/stationery/order/%d?checked=7" % oid), lambda: (sc, bk))
sw = sys.modules.get("switches")
ck("U16 'Stationery orders for Shavez' on his Switches card (default OFF)", lambda: sw is not None and any(x[0] == "stationery.order_on" and x[4] == "off" for x in sw.REGISTRY))
_, I2 = get(M, "/stationery/diya")
js = re.findall(r"<script>(.*?)</script>", I2 + V + P, re.S)
nd = shutil.which("node")
if nd:
    bad = []
    for k, s in enumerate(js):
        pth = os.path.join(ARGS[ARGS.index("--inner") + 2], "j%d.js" % k)
        open(pth, "w").write(s)
        rr = subprocess.run([nd, "--check", pth], capture_output=True, text=True)
        if rr.returncode:
            bad.append(rr.stderr[-200:])
    ck("U17 every script on the three pages parses (node --check)", lambda: not bad, lambda: bad)
if os.environ.get("S1357_DUMP"):
    open(os.path.join(os.environ["S1357_DUMP"], "issue.html"), "w").write(I2)
    open(os.path.join(os.environ["S1357_DUMP"], "order.html"), "w").write(V)
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
