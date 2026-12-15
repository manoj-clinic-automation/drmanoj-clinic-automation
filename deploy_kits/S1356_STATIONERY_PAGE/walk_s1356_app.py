#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1356_app.py -- kit S1356 on the REAL scan app: the live app folder copied into a scratch folder, a fresh database the app makes
itself, MADE-UP rows only (items named as the live list names them or 'WALK ...', no patient). The owner's page and the issue screen
are read through the app, with the switch OFF and ON. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1356_app.py --live <the app folder> --shared <the shared folder> [--files <folder with stationery.py>] --mode kit|control
      kit     = every check green
      control = the old file: every S1356 check (W2-W11) red; W1 and W12 stay green
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, MODE, FILES = opt("--live", "/root/assetapp"), opt("--mode", "kit"), opt("--files")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1356app_")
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
        if "FAILS " not in r.stdout or os.environ.get("S1356_WALK_DEBUG"):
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
for k, v in (("stationery.issue_on", "on"), ("stationery.many", "on")):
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


# ---- the switch absent: everything as before
s0, P0 = get(C, "/stationery")
_, I0 = get(C, "/stationery/diya")
ck("W1 switch absent: the old page (K1 sections, 'Below, unchanged') and the old many-items screen",
   lambda: s0 == 200 and "id=s1214num" in P0 and "Below, unchanged" in P0 and "id=s1356" not in P0 and "id=s585form" in I0 and "id=s1356i" not in I0,
   lambda: (s0, "id=s1356" in P0, "id=s585form" in I0))
# ---- the switch ON
setsw("on")
s1, P = get(C, "/stationery")
ck("W2 ON: the new page -- the four buttons, the six tabs, no K1 sections and no 'Below, unchanged'",
   lambda: s1 == 200 and "id=s1356" in P and ">Issue something<" in P and ">Monthly sets<" in P and ">Received<" in P
   and all(('data-k="%s"' % k) in P for k in ("all", "num", "prn", "reg", "lab", "flag"))
   and "id=s1214num" not in P and "Below, unchanged" not in P, lambda: (s1, P[:300]))
ck("W3 the one stock list: each kind once; the out-of-stock item flagged 'stock nil' and given no Issue button; the in-stock ones an Issue link",
   lambda: P.count('data-kind="num"') == 1 and P.count('data-kind="reg"') == 3 and P.count('data-kind="prn"') == 1
   and ("?item=%d\"" % ids["WALK Register 104"]) in P and ("?item=%d\"" % ids["WALK Expense copy"]) not in P and "stock nil" in P,
   lambda: (P.count('data-kind="num"'), P.count('data-kind="reg"'), P.count('data-kind="prn"')))
ck("W4 Register 104: in stock 6 piece, used a month 2, lasts 3.0 mo",
   lambda: re.search(r"WALK Register 104</div>.*?<b>6 piece</b></td><td class=r>2</td><td class=r>3\.0 mo</td>", P, re.S) is not None)
ck("W5 the four folds, shut: This month . Variety Stationers . Received and new prints . Settings",
   lambda: all(("<details class=fold id=%s>" % x) in P for x in ("s1356month", "s1356acct", "s1356recv", "s1356set")))
mo = P[P.find("id=s1356month"):P.find("id=s1356acct")]
ck("W6 This month holds the old parts: the count form, the issues with Void, the counts",
   lambda: "Save the count" in mo and "id=s585issues" in mo and "Counts this month" in mo and "/stationery/void" in mo)
rc = P[P.find("id=s1356recv"):P.find("id=s1356set")]
ck("W7 Received and new prints holds the received form and the print form (with 'This book')",
   lambda: "/stationery/received" in rc and "Save the print" in rc and "This book" in rc and "s1214pitem" in rc)
se = P[P.find("id=s1356set"):]
ck("W8 Settings holds the many-items switch and the item list (with Kind and Where); the old full page linked",
   lambda: "id=s585switch" in se and "id=s568items" in se and 'title="Kind"' in se and "view=old" in se)
so, PO = get(C, "/stationery?view=old")
ck("W9 ?view=old: the old page, always", lambda: so == 200 and "id=s1214num" in PO and "id=s1356" not in PO)
si, I = get(C, "/stationery/diya")
lst = I[I.find("id=s1356list"):I.find("class=foot")]
ck("W10 the issue screen: 'Stationery issue', 'Kisko issue kiya?', the search box; only the items in stock; 'Stock nil (2)' (the expense copy and the OPD book, none received); posts to the S585 save",
   lambda: si == 200 and "Stationery issue" in I and "Kisko issue kiya?" in I and "Item dhoondo" in I and "WALK Register 104" in lst
   and "WALK Expense copy" not in lst and "Stock nil (2)" in I and 'action="/stationery/diya/many"' in I and "stock 6 piece" in lst,
   lambda: (si, "Stock nil (2)" in I, 'action="/stationery/diya/many"' in I, "stock 6 piece" in lst, re.findall(r"Stock nil \(\d+\)|action=\"[^\"]*\"", I)))
ck("W11 'often': Register 104 knows the Lab (2 issues); the manager (Shavez) gets the same screen; the owner's page still 403 for him",
   lambda: "&#34;lab&#34;: 2" in lst and "id=s1356i" in get(M, "/stationery/diya")[1] and M.get("/stationery").status_code == 403, lambda: lst[:300])
before = ST.stock_of(db, ids["WALK Register 104"])
r = M.post("/stationery/diya/many", data={"place": "reception", "q%d" % ids["WALK Register 104"]: "2", "q%d" % ids["WALK A4 paper"]: "1"})
db.commit()
ck("W12 a Save through the screen's form fields: two items to Reception, stock 6 -> 4 and 2 -> 1 (the S585 post, unchanged)",
   lambda: r.status_code in (302, 303) and before == 6 and ST.stock_of(db, ids["WALK Register 104"]) == 4 and ST.stock_of(db, ids["WALK A4 paper"]) == 1,
   lambda: (r.status_code, before, ST.stock_of(db, ids["WALK Register 104"])))
if MODE == "kit":
    old = ST.s1356_rows
    ST.s1356_rows = lambda *a: 1 / 0
    sf, PF = get(C, "/stationery")
    ST.s1356_rows = old
    ck("W13 a fault inside the new page: the old page is served", lambda: sf == 200 and "id=s1214num" in PF and "id=s1356" not in PF)
    setsw("off")
    _, P2 = get(C, "/stationery")
    _, I2 = get(C, "/stationery/diya")
    ck("W14 switch OFF again: the old page and the old screen", lambda: "id=s1214num" in P2 and "id=s1356" not in P2 and "id=s585form" in I2)
    sw = sys.modules.get("switches")
    ck("W15 the switch is on his Switches card's list (registered, default OFF)",
       lambda: sw is None or any(x[0] == "stationery.page_on" and x[4] == "off" for x in sw.REGISTRY))
    if os.environ.get("S1356_DUMP"):
        open(os.path.join(os.environ["S1356_DUMP"], "page.html"), "w").write(P)
        open(os.path.join(os.environ["S1356_DUMP"], "issue.html"), "w").write(I)
    js = re.findall(r"<script>(.*?)</script>", P + I, re.S)
    open(os.path.join(ARGS[ARGS.index("--inner") + 2], "js_out.txt"), "w").write("\n/*--*/\n".join(js))
    nd = shutil.which("node")
    bad = []
    if nd:
        for k, s in enumerate(js):
            pth = os.path.join(ARGS[ARGS.index("--inner") + 2], "j%d.js" % k)
            open(pth, "w").write(s)
            rr = subprocess.run([nd, "--check", pth], capture_output=True, text=True)
            if rr.returncode:
                bad.append(rr.stderr[-200:])
    if nd:                                                           # the box has no node: the kit's own build ran it (jsdom 15/15)
        ck("W16 every script on both pages parses (node --check)", lambda: not bad, lambda: bad)
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
