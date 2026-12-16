#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1410.py -- kit S1410 on the REAL scan app (S1362's harness): the live app folder copied into a scratch folder, a fresh
database the app makes itself, a made-up slip book and made-up papers. Every page is opened through the app. Nothing leaves the process.

    python3 -B walk_s1410.py --live <the app folder> --shared <the shared folder> [--files <folder with procroom.py>] --mode kit|control
      kit = every check green . control = the live procroom.py (72fc8041): the S1410 checks red
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, MODE, FILES = opt("--live", "/root/assetapp"), opt("--mode", "kit"), opt("--files")

if FILES and "--inner" not in ARGS:
    FILES = os.path.abspath(FILES)
    ARGS[ARGS.index("--files") + 1] = FILES
if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1410app_")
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
        if "FAILS " not in r.stdout or os.environ.get("S1410_WALK_DEBUG"):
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
    "CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT '', side TEXT DEFAULT '', sort INTEGER DEFAULT 0, price_p INTEGER DEFAULT 0, discount_p INTEGER DEFAULT 0);"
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
for sno, day, svc, nm, p, dc in ((1701, "2026-11-20", 1, "B/K (Below knee) fibre cast", 250000, 0), (1702, "2026-11-21", 3, "ILI (shoulder)", 150000, 20000),
                                (1801, "2026-12-05", 1, "B/K (Below knee) fibre cast", 250000, 0), (1802, DAY, 3, "ILI (shoulder)", 150000, 0),
                                (1803, DAY, 4, "ASPIRATION", 80000, 0), (1804, DAY, 2, "A/K (Above knee) fibre cast", 400000, 50000)):
    sl = F.execute("INSERT INTO slip(series, slip_no, day, clinic_id, no_id_name) VALUES('xp', ?, ?, '', ?)", (sno, day, "WALK patient %d" % sno)).lastrowid
    F.execute("INSERT INTO slip_item(slip_id, kind, service_id, name, price_p, discount_p) VALUES(?, 'proc', ?, ?, ?, ?)", (sl, svc, nm, p, dc))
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
for u, role in (("walk_own_s1410", "owner"), ("walk_mgr_s1410", "manager")):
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


C, M = client("walk_own_s1410"), client("walk_mgr_s1410")


def get(c, url):
    r = c.get(url)
    return r.status_code, r.get_data(as_text=True)


def sset(k, v):
    if v is None:
        db.execute("DELETE FROM settings WHERE key=?", (k,))
    else:
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
    db.commit()


sset("procroom.new_on", "on"); sset("desk.on", "on")
N = [0]


def paper(day, lines):
    N[0] += 1
    bid = db.execute("INSERT INTO bills(kind, doc_kind, vendor, lane, subgroup, status, ocr_status, created_at, stamp_no, submitted_by, submitted_at, bill_date, "
                     "source_stored, source_orig) VALUES('Consumable','estimate','YUVIKA SURGICALS','clinic','procedure','approved','read',?,?,'walk',?,?,'x.pdf','x.pdf')",
                     (day + " 10:00:00", "B-9%03d" % N[0], day + " 10:00:00", day)).lastrowid
    db.commit()
    b = db.execute("SELECT * FROM bills WHERE id=?", (bid,)).fetchone()
    if lines:
        PR.save_lines(db, b, [{"no": i, "name": nm, "qty": q, "item": str(IT[nm]), "place": pl, "unit": ""} for i, (nm, q, rt, pl) in enumerate(lines, 1)], "walk", True)
        for i, (nm, q, rt, pl) in enumerate(lines, 1):
            db.execute("UPDATE proc_line SET rate=? WHERE bill_id=? AND line_no=?", (rt, bid, i))
        db.commit()
    return bid


F5, F4, RB = 'Fibrecast bandage 5"', 'Fibrecast bandage 4"', 'Roller bandage 6"'
for nm, q in ((F5, 3), (F4, 9)):
    db.execute("INSERT INTO proc_count(item_id, day, qty, by_whom, at) VALUES(?,?,?,'walk','2026-11-18 09:00:00')", (IT[nm], "2026-11-18", q)) if "proc_count" in [z[0] for z in db.execute("SELECT name FROM sqlite_master")] else None
db.execute("UPDATE proc_item SET reorder=10 WHERE id=?", (IT[F5],)); db.commit()
paper("2026-11-19", [(F4, 4, 250, "proc"), (RB, 10, 20, "home")])
paper("2026-12-04", [(F5, 5, 240, "proc")])
paper("2026-12-14", [(F5, 1, None, "proc"), (RB, 5, None, "proc")])     # B-0449's shape: no rates yet
W1 = paper("2026-12-15", [])                                              # waiting: no line saved


def txt(t):
    t = re.sub(r"(?s)<(script|style).*?</\1>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def tile(t, k):
    m = re.search(r'(?s)<a (?:class=tile )?href="([^"]*)" data-t=%s[^>]*>(.*?)</a>' % k, t)
    return (html.unescape(m.group(1)), txt(m.group(2)).strip()) if m else ("", "")


st0, O = get(C, "/procroom?view=old")
st1, T = get(C, "/procroom")
ck("B0 the old page still opens with its tiles (view=old)", lambda: st0 == 200 and "s831tiles" in O and "Rs" not in tile(O, "spent")[1] and tile(O, "rev")[1])
KS = ("spent", "rev", "done", "fib", "wait", "morning")
ck("B1 his page opens with the six tiles, above the stock list", lambda: st1 == 200 and "id=s1410t" in T and all(tile(T, k)[1] for k in KS) and T.index("id=s1410t") < T.index("id=s1362form"), lambda: (st1, [tile(T, k) for k in KS]))
same = lambda k: tile(O, k)[1] and tile(T, k)[1].startswith(tile(O, k)[1])
ck("B2 every tile reads the same as on the old page (its own rules)", lambda: all(same(k) for k in KS), lambda: [(tile(O, k)[1], tile(T, k)[1]) for k in KS if not same(k)])
reds = lambda t: re.findall(r'class="red" data-fib="([^"]*)"', t)
ck("B2r a size under its reorder level is red on both pages (the 5 inch here)", lambda: reds(T) == reds(O) and len(reds(T)) == 1, lambda: (reds(T), reds(O)))
ck("B3 the figures themselves: spent 1,200 from 2 challans; revenue 8,300 = ILI 1,500 + others 6,800; 4 done (2 casts, 1 ILI, 1 other)", lambda: "₹1,200" in tile(T, "spent")[1]
   and "2 dealer challans counted" in tile(T, "spent")[1] and "₹8,300" in tile(T, "rev")[1] and "ILI ₹1,500" in tile(T, "rev")[1] and "₹6,800" in tile(T, "rev")[1]
   and tile(T, "done")[1].startswith("Procedures done 4 2 casts / slabs · 1 ILI · 1 other"), lambda: [tile(T, k) for k in KS])
ck("B4 the challan without rates is said on the tile", lambda: "rates still to come on 1" in tile(T, "spent")[1], lambda: tile(T, "spent"))
ck("B5 Waiting for you leads to the challan's check page; Morning to Kal ke procedures; money tiles to the month on the old page", lambda: "/procroom/check/%d" % W1 in tile(T, "wait")[0]
   and "view=old" in tile(T, "spent")[0] and "ym=2026-12" in tile(T, "spent")[0] and tile(T, "morning")[0] and tile(T, "fib")[0] == "#s1362form", lambda: [tile(T, k)[0] for k in KS])
y = re.search(r"(?s)<details id=s1410y>(.*?)</details>", T)
fyo = lambda: [txt(z).split() for z in re.findall(r"(?s)<summary><span class=fy>(.*?)</summary>", O)]
Y = txt(y.group(1)) if y else ""
ck("B6 under the stock, folded: the year month by month, and the year so far, as on the old page", lambda: y and T.index("id=s1410y") > T.index("id=s1362form") and "<details id=s1410y open" not in T
   and "December › rates still to come on 1 challan 1,200 4 1,500 6,800 7,100" in Y and "November › 1,000 2 1,300 2,500 2,800" in Y and "Year so far 2,200 6 2,800 9,300 9,900" in Y
   and "Year so far 2,200 6 2,800 9,300 9,900" in txt(O), lambda: (Y[:700], [z for z in re.findall(r"Year so far.{0,60}", txt(O))]))
ms, S = get(M, "/procroom/stock")
ck("C1 Shavez's page: no tile, no year, no rupee", lambda: ms == 200 and "s1362form" in S and "id=s1410t" not in S and "s1410y" not in S and "₹" not in txt(S) and "revenue" not in txt(S).lower() and "id=s1410t" in T)
ck("C2 Shavez cannot open the owner's page or its months", lambda: M.get("/procroom").status_code in (302, 403) and M.get("/procroom?ym=2026-11").status_code in (302, 403) and "id=s1410t" in T)
sa, A = get(C, "/procroom?ym=2026-11")
ck("D1 the old page's month picker and links (?ym=) open the old page at that month", lambda: sa == 200 and "s831tiles" in A and "Spent in November" in txt(A), lambda: (sa, "s831tiles" in A))
ck("D2 ?fy= too; plain /procroom is the new page", lambda: "s831tiles" in get(C, "/procroom?fy=2026")[1] and "id=s1362stock" in T and "s831tiles" not in T)
if hasattr(PR, "s1410_model"):
    keep, PR.s1410_model = PR.s1410_model, lambda d: 1 / 0
    sf, X = get(C, "/procroom")
    PR.s1410_model = keep
    ck("D3 a fault in the figures: the page opens without its tiles", lambda: sf == 200 and "id=s1362form" in X and "id=s1410t" not in X)
else:
    ck("D3 a fault in the figures: the page opens without its tiles", lambda: False)
import procroom as _p                                                # noqa: E402
fin = _p.FIN_DB; _p.FIN_DB = "/nowhere/finance.db"
sg, G = get(C, "/procroom"); _p.FIN_DB = fin
ck("D4 the slip book not readable: a dash, never 0", lambda: sg == 200 and tile(G, "rev")[1].startswith("Procedure revenue —") and "could not be read" in tile(G, "rev")[1], lambda: tile(G, "rev"))
ck("D5 his owner view of /procroom/stock has them too; the order form is as before", lambda: "id=s1410t" in get(C, "/procroom/stock")[1] and 'name="q%d"' % IT[F5] in T)
if os.environ.get("S1410_DUMP"):
    open(os.environ["S1410_DUMP"], "w").write(T)
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
