#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1371_app.py -- kit S1371 on the REAL scan app: the live app folder copied into a scratch folder, a fresh database the app makes itself,
made-up stock, issues and one made-up challan (no patient). Every page and post is driven through the app. Nothing leaves the process.

    python3 -B walk_s1371_app.py --live <the app folder> --shared <the shared folder> --step <step_s1371.py> [--files <folder with stationery.py>] --mode kit|control
      kit = every check green . control = the live stationery.py (826eb68b): the S1371 checks red
The verdict is the LAST line: 'FAILS <n> WALK <green>/<all>'.
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, MODE, FILES = opt("--live", "/root/assetapp"), opt("--mode", "kit"), opt("--files")
STEP = os.path.abspath(opt("--step", "step_s1371.py"))

if "--inner" not in ARGS:
    if "--step" in ARGS:
        ARGS[ARGS.index("--step") + 1] = STEP
    work = tempfile.mkdtemp(prefix="s1371app_")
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
        if "FAILS " not in r.stdout or os.environ.get("S1371_WALK_DEBUG"):
            print(r.stderr[-3000:])
            print("FAILS 99 WALK 0/0")
        sys.exit(0)
    finally:
        shutil.rmtree(work, ignore_errors=True)


APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime, json, time                                          # noqa: E402
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_STOCK"])            # a made-up slip book
F.executescript("CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT DEFAULT '', state TEXT DEFAULT 'ok');"
                "CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT '');"
                "CREATE TABLE xf_study(id INTEGER PRIMARY KEY, service_id INTEGER, size TEXT, films INTEGER DEFAULT 1);"
                "CREATE TABLE physio_session(id INTEGER PRIMARY KEY, course_id INTEGER, day TEXT, slip_no INTEGER, amount_p INTEGER DEFAULT 0, voided_at TEXT DEFAULT '');")
F.execute("INSERT INTO xf_study(service_id, size) VALUES(1, '8x10')")
for k in range(20001, 20384):
    F.execute("INSERT INTO slip(series, slip_no, day) VALUES('opd', ?, ?)", (k, "2026-12-%02d" % (1 + k % 12)))
for k in range(60):
    s = F.execute("INSERT INTO slip(series, slip_no, day) VALUES('xp', ?, ?)", (900 + k, "2026-12-%02d" % (1 + k % 14))).lastrowid
    F.execute("INSERT INTO slip_item(slip_id, kind, service_id) VALUES(?, 'xray', 1)", (s,))
F.commit(); F.close()
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
ST = sys.modules.get("stationery")
ck("A0 the real app loads; stationery.py mounted", lambda: ST is not None and getattr(ST, "S1260_ON", False))
STEPOUT = lambda *a: subprocess.run([sys.executable, "-B", STEP, os.environ["ASSETS_DB"]] + list(a) + ["--mod", APPD], capture_output=True, text=True, timeout=90).stdout.strip()
ST.TODAY = datetime.date(2026, 12, 15)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, role in (("walk_own_s1371", "owner"), ("walk_mgr_s1371", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, "Walk " + role, role))


def sset(k, v):
    if v is None:
        db.execute("DELETE FROM settings WHERE key=?", (k,))
    else:
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
    db.commit()


for k, v in (("stationery.issue_on", "on"), ("stationery.many", "on"), ("stationery.page_on", "on"), ("stationery.order_on", "on"),
             ("stationery.suppliers", ST._skey("Variety Stationers")), ("stationery.suppliers_from", "2026-12-01")):
    sset(k, v)
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(u):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (u,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


C, M = client("walk_own_s1371"), client("walk_mgr_s1371")
ANM, CLM = "Small copy — Anmol 96 pages (24 x 18 cm)", "Copy — Classmate 72 pages (24 x 18 cm)"
T0 = datetime.datetime(2026, 12, 1, 12, 0).timestamp()
I = {}
for n, u, q in (("Register 192 pages", "piece", 7), ("Register 104 pages", "piece", 9), ("Register 72 pages", "piece", 4), (ANM, "piece", 8), (CLM, "piece", 5),
                ("A4 paper (75 gsm)", "ream", 12), ("File folder DC-217", "piece", 3), ("Cheque book folder", "piece", 0), ("Expense copy", "piece", None)):
    I[n] = ST.add_item(db, n, u, None, 2 if n.startswith("A4") else None, who="walk")[0]
    ST._s1214_set_meta(db, I[n], "regular", "clinic", who="walk")
    if q is not None:
        db.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,0,0,1,'2026-12-01',?,'walk','')", (I[n], q, T0))
for n, src, w, kind, unit in (("OPD slip", "opd", "clinic", "numbered", "book"), ("X-ray envelope small (8x10)", "env_small", "xray", "counted", "piece")):
    I[n] = ST.add_item(db, n, unit, None, None, who="walk")[0]
    ST._s1214_set_meta(db, I[n], kind, w, src=src, who="walk")
db.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?,20001,21200,'2026-12-01','walk','')", (I["OPD slip"],))
db.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,150,0,0,1,'2026-12-01',?,'walk','')", (I["X-ray envelope small (8x10)"], T0))


def mv(n, q, place, day, who="Walk manager", void=""):
    return db.execute("INSERT INTO stationery_move(item_id, qty, place, day, ts, stock_before, by_whom, at, voided_at, voided_by) VALUES(?,?,?,?,?,99,?,'',?,?)",
                      (I[n], q, place, day, datetime.datetime.fromisoformat(day + "T13:00:00").timestamp() + len(RES), who, void, "walk" if void else "")).lastrowid


a1 = mv("Register 104 pages", 2, "lab", "2026-12-14")
a2 = mv("Expense copy", 1, "lab", "2026-12-14")
a3 = mv("Register 192 pages", 1, "lab", "2026-12-14")
a4 = mv("Register 72 pages", 1, "reception", "2026-12-13")
a5 = mv("A4 paper (75 gsm)", 2, "reception", "2026-12-13", "Walk owner")
a6 = mv("A4 paper (75 gsm)", 1, "sanjeevni", "2026-12-05")
a7 = mv("A4 paper (75 gsm)", 10, "reception", "2026-12-08", void="2026-12-08 13:30")
a8 = mv("Register 104 pages", 1, "lab", "2026-11-20")
db.execute("INSERT INTO stk_set(place, item_id, qty, by_whom, at) VALUES('lab',?,1,'walk','')", (I["Expense copy"],))
db.execute("INSERT INTO stk_shelf(item_id, place, label, from_day, by_whom, at) VALUES(?,'lab','','2026-12-01','walk','')", (I["Expense copy"],))
db.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?,'lab',1,'2026-12-06',?,'walk','')", (I["Expense copy"], T0))
db.commit()


def get(c, url):
    r = c.get(url)
    return r.status_code, r.get_data(as_text=True)


def data(t):
    m = re.search(r"var D=(\{.*?\}),W=", t, re.S)
    return json.loads(m.group(1)) if m else {}


def cut(t, i, n=6000):
    k = t.find(i)
    return t[k:k + n] if k >= 0 else ""


st = lambda n: ST.stock_of(db, I[n])
s0, P0 = get(C, "/stationery")
ck("B1 before the data step: his page is the one before it (S1356's) and opens", lambda: s0 == 200 and "id=s1356" in P0 and "id=s1371" not in P0)
keep = {n: st(n) for n in I}
ap = STEPOUT("apply")
ck("B2 the data step: 'Expense copy' into the Anmol copy (8 -> 7: the copy issued to the Lab was an Anmol copy), six names, his page ON; again ALREADY",
   lambda: "APPLIED: 6 name(s)" in ap and st(ANM) == 7 and STEPOUT("apply").startswith("ALREADY"), lambda: (ap, st(ANM)))
ck("B3 every other item's stock as before; 'Expense copy' off the list; the Lab's set, shelf and shelf count now the Anmol copy's",
   lambda: all(st(n) == keep[n] for n in I if n not in (ANM, "Expense copy")) and db.execute("SELECT active FROM stationery_item WHERE id=?", (I["Expense copy"],)).fetchone()[0] == 0
   and db.execute("SELECT item_id FROM stk_set WHERE removed_at=''").fetchone()[0] == I[ANM] and tuple(db.execute("SELECT item_id, label FROM stk_shelf").fetchone()) == (I[ANM], "Expense copy")
   and db.execute("SELECT item_id FROM stk_shelf_count").fetchone()[0] == I[ANM])
sp, P = get(C, "/stationery")
top = P[P.find("<div id=s1371>"):P.find("<div class=wrap>")]
ck("C1 his page: the four buttons on top, 'Issue something' first, every section folded, the Issue / Order side panel",
   lambda: sp == 200 and [x for x in re.findall(r">(Issue something|Order|Monthly sets|Received)<", top)] == ["Issue something", "Order", "Monthly sets", "Received"]
   and len(re.findall(r"<details class=fold ", P)) == 9 and not re.search(r"<details class=fold [^>]* open", P) and "<h2>Issue</h2>" in P and "Order list — Variety Stationers" in P,
   lambda: (sp, top[:300], re.findall(r"<details class=fold [^>]*>", P)))
D = data(P)
U = {(x["place"], x["word"]): x for x in D.get("uses", [])}
ck("C2 the names: Lab -- CA register = 104, Expense copy = Anmol, Lab register = 192; Reception -- OPD register = 72, Lab reception register = 104; Sanjeevni -- Daily detail = Classmate",
   lambda: {k: v["item"] for k, v in U.items()} == {("lab", "CA register"): "Register 104 pages", ("lab", "Expense copy"): ANM, ("lab", "Lab register"): "Register 192 pages",
                                                  ("reception", "OPD register"): "Register 72 pages", ("reception", "Lab reception register"): "Register 104 pages",
                                                  ("sanjeevni", "Daily detail"): CLM}, lambda: U)
iss = P[P.find('<div class="vw i">'):P.find('<div class="vw t">')]
itm = P[P.find('<div class="vw t">'):P.find("<details class=sm id=s1371void>")]
heads = lambda t: [re.sub(r"<[^>]+>", "|", x) for x in re.findall(r"<div class=h>(.*?)</div>", t)]
ck("C3 By issue: 14-12 Lab is ONE issue of 3 items (CA register, Expense copy, Lab register); 13-12 Reception 2 items by two people; newest first",
   lambda: heads(iss)[0].startswith("|14-12 · Lab||3 items|") and heads(iss)[1].startswith("|13-12 · Reception||2 items|") and "Walk owner" in heads(iss)[1] and "Walk manager" in heads(iss)[1]
   and len(heads(iss)) == 3 and all(x in iss for x in ("<b>CA register</b> <span>Register 104 pages</span>", "<b>Expense copy</b>", "<b>Lab register</b>", "<b>OPD register</b>")), lambda: heads(iss))
ck("C4 By item: A4 paper 3 ream this month on 2 dates, each date with its place; the voided 10 not counted",
   lambda: any(x.startswith("|A4 paper (75 gsm)||3 ream this month||issued on 2 dates|") for x in heads(itm)) and "<b>13-12 · Reception</b>" in itm and "<b>05-12 · Sanjeevni</b>" in itm, lambda: heads(itm))
ck("C5 the voided line only in its own fold; the summary says 3 issues, 6 items, 1 voided; November under Earlier months",
   lambda: "3 issues · 6 items · 1 voided" in P and ">10 ream<" not in iss + itm and "10 ream" in cut(P, "id=s1371void", 900) and "20-11-2026 · Lab" in cut(P, "id=s585older"), lambda: re.findall(r"\d+ issues[^<]*", P))
R = lambda: {x["id"]: x for x in data(get(C, "/stationery")[1])["reg"] + data(get(C, "/stationery")[1])["num"]}
ck("C6 the list: stock, nil, the envelope steps 250 with its use from the X-ray records; the OPD slip in books",
   lambda: R()[I["Cheque book folder"]]["nil"] and R()[I["X-ray envelope small (8x10)"]]["step"] == 250 and "60 a month" in R()[I["X-ray envelope small (8x10)"]]["sub"]
   and R()[I["OPD slip"]]["book"] and "≈ 2 books" in R()[I["OPD slip"]]["stock_text"], lambda: R()[I["X-ray envelope small (8x10)"]])
so, I_ = get(C, "/stationery/diya")
ck("C7 'Stationery issue' (his login) is the same page with the list open", lambda: so == 200 and "id=s1371reg open" in I_)
ck("C8 the old pages stay: ?view=old and ?one=1", lambda: "id=s1371" not in get(C, "/stationery?view=old")[1] and get(C, "/stationery?view=old")[0] == 200 and "s568diya" in get(C, "/stationery/diya?one=1")[1])
f = {"place": "lab", "u%d" % U.get(("lab", "CA register"), {"id": 0})["id"]: "2", "u%d" % U.get(("lab", "Expense copy"), {"id": 0})["id"]: "1", "i%d" % I["A4 paper (75 gsm)"]: "1"}
r1 = C.post("/stationery/issue/save", data=f)
loc = r1.headers.get("Location", "")
mvs = [dict(x) for x in db.execute("SELECT * FROM stationery_move WHERE day='2026-12-15' ORDER BY id")] if "use_word" in [c[1] for c in db.execute("PRAGMA table_info(stationery_move)")] else []
ck("D1 one Save to the Lab: three lines, each with the Lab's name; the stock goes down (104: 6 -> 4, Anmol 7 -> 6)",
   lambda: r1.status_code in (302, 303) and [(x["item_id"], x["qty"], x["use_word"]) for x in mvs] == [(I["Register 104 pages"], 2, "CA register"), (I[ANM], 1, "Expense copy"), (I["A4 paper (75 gsm)"], 1, "")]
   and st("Register 104 pages") == keep["Register 104 pages"] - 2 and st(ANM) == 6, lambda: (r1.status_code, loc, mvs, st(ANM)))
_, P2 = get(C, loc.split("/scanapp")[-1] if loc else "/stationery")
ck("D2 back on the page: the list open, 'Saved ✓ CA register 2, Expense copy 1, A4 paper (75 gsm) 1 → Lab'",
   lambda: "Saved ✓ CA register 2, Expense copy 1, A4 paper (75 gsm) 1 → Lab" in P2 and "id=s1371reg open" in P2, lambda: cut(P2, "id=s1371il", 200))
C.post("/stationery/issue/save", data=f)
ck("D3 the same Save again at once (a double tap): not issued twice", lambda: db.execute("SELECT COUNT(*) FROM stationery_move WHERE day='2026-12-15'").fetchone()[0] == 3 and r1.status_code in (302, 303))
n0 = db.execute("SELECT COUNT(*) FROM stationery_move").fetchone()[0]
b1 = C.post("/stationery/issue/save", data={"place": "", "i%d" % I["A4 paper (75 gsm)"]: "1"})
C.post("/stationery/issue/save", data={"place": "lab", "i%d" % I["A4 paper (75 gsm)"]: "abc", "i%d" % I["File folder DC-217"]: "1"})
C.post("/stationery/issue/save", data={"place": "reception", "u%d" % U.get(("lab", "CA register"), {"id": 0})["id"]: "1"})
ck("D4 no place / a bad number / another place's name: nothing saved", lambda: b1.status_code in (302, 303) and db.execute("SELECT COUNT(*) FROM stationery_move").fetchone()[0] == n0)
C.post("/stationery/void", data={"id": a1})
_, P3 = get(C, "/stationery")
ck("D5 Void (his post as before): the CA register line leaves the 14-12 issue (2 items), goes to the voided fold, the stock comes back",
   lambda: any(x.startswith("|14-12 · Lab||2 items|") for x in heads(P3)) and "2 voided" in P3 and st("Register 104 pages") == keep["Register 104 pages"], lambda: heads(P3)[:4])
ck("D6 no browser dialog on the page's Void (two taps instead)", lambda: "id=s1371" in P3 and "confirm('Void this issue" not in P3[P3.find("id=s1371iss"):P3.find("id=s1371cnt")] and "Tap again to void" in P3)
su, UP = get(C, "/stationery/uses")
ck("E1 Who uses what: the items with their chips, '+ Add a name'", lambda: su == 200 and "<b>CA register</b>" in UP and "+ Add a name" in UP and "the same name everywhere" in UP, lambda: su)
C.post("/stationery/uses/add", data={"item": I["File folder DC-217"], "place": "xray", "word": "Film file"})
C.post("/stationery/uses/add", data={"item": I["File folder DC-217"], "place": "lab", "word": "ca  REGISTER"})
C.post("/stationery/uses/add", data={"item": I["File folder DC-217"], "place": "lab", "word": "Register 72 pages"})
words = lambda: sorted((x["place"], x["word"]) for x in ST.s1371_uses(db)) if hasattr(ST, "s1371_uses") else []
ck("E2 a name added; the same name twice at one place refused; our own item's name refused", lambda: ("xray", "Film file") in words() and len(words()) == 7, lambda: words())
C.post("/stationery/uses/remove", data={"id": db.execute("SELECT id FROM stk_use WHERE word='Film file'").fetchone()[0] if words() else 0})
ck("E3 removed (kept in the book, off the page)", lambda: len(words()) == 6 and db.execute("SELECT removed_at FROM stk_use WHERE word='Film file'").fetchone()[0] != "")
ck("E4 'Expense copy' typed on a challan or in + Add item is the Anmol copy, never a new or revived item",
   lambda: ST.resolve_product(db, "Expense copy", "piece", "walk", None) == (I[ANM], False) and ST.add_item(db, "expense COPY", "piece", None, None, who="walk") == (I[ANM], False)
   and db.execute("SELECT active FROM stationery_item WHERE id=?", (I["Expense copy"],)).fetchone()[0] == 0)
db.rollback()
M0 = get(M, "/stationery/diya")[1]
ck("F1 Shavez's switch OFF: his issue screen as before; the owner's page refused to him", lambda: "id=s1357" in M0 and "id=s1371" not in M0 and M.get("/stationery").status_code == 403)
sset("stationery.one_page_staff", "on")
sm, MP = get(M, "/stationery/diya")
ck("F2 his switch ON: the same page in Hinglish, his sections only -- no Void, no Variety account, no Settings; Ginti there",
   lambda: sm == 200 and "id=s1371reg open" in MP and "Issue karo" in MP and "Issue ke hisaab se" in MP and "class=vb>" not in MP and "id=s1371vs" not in MP and "id=s1371set" not in MP
   and "id=s1371rec" not in MP and "Ginti save karo" in MP and "id=s1371map" in MP and "<h1>Stationery</h1>" in MP, lambda: (sm, MP[:200]))
rm = M.post("/stationery/issue/save", data={"place": "sanjeevni", "u%d" % U.get(("sanjeevni", "Daily detail"), {"id": 0})["id"]: "1"})
ck("F3 Shavez's Save: back on his screen, 'Save ho gaya ✓ Daily detail 1 → Sanjeevni'", lambda: "/stationery/diya?saved=" in rm.headers.get("Location", "")
   and "Save ho gaya ✓ Daily detail 1 → Sanjeevni" in get(M, rm.headers["Location"].split("/scanapp")[-1])[1], lambda: rm.headers.get("Location"))
h5 = heads(get(C, "/stationery")[1])
ck("F5 two places on one day are two issues: 15-12 Lab and 15-12 Sanjeevni", lambda: any(x.startswith("|15-12 · Lab||3 items|") for x in h5) and any(x.startswith("|15-12 · Sanjeevni||1 item|") for x in h5), lambda: h5[:4])
sset("stationery.issue_on", "off")
ck("F4 issuing switched off for Shavez: his Save and the names page refused", lambda: M.post("/stationery/issue/save", data={"place": "lab"}).status_code == 403 and M.get("/stationery/uses").status_code == 403)
sset("stationery.issue_on", "on")
ro = C.post("/stationery/order/make", data={"o%d" % I["Register 104 pages"]: "6", "o%d" % I["Cheque book folder"]: "10"})
oid = (db.execute("SELECT id FROM stk_order ORDER BY id DESC LIMIT 1").fetchone() or [0])[0]
_, OV = get(C, "/stationery/order/%d" % oid)
ck("G1 Make the order: 'Order ready ✓', Ordered / Came / Still to come, our own item names in the message",
   lambda: "Order ready ✓" in OV and "The goods came" in OV and "The order closes by itself" in OV and "Register 104 pages — 6" in OV and "CA register" not in OV[OV.find("id=s1357v"):], lambda: OV[OV.find("id=s1357v"):][:500])
cols = [c[1] for c in db.execute("PRAGMA table_info(bills)")]
v = {"vendor": "Variety Stationers", "doc_kind": "challan", "lane": "clinic", "subgroup": "stationery", "status": "submitted", "created_at": "2026-12-15 10:42:00", "bill_no": "2812",
     "bill_date": "2026-12-15", "stamp_no": "B-0412", "source_stored": "walk.jpg", "source_orig": "walk.jpg", "kind": "clinic"}
v = {k: x for k, x in v.items() if k in cols}
try:
    bid = db.execute("INSERT INTO bills(%s) VALUES(%s)" % (",".join(v), ",".join("?" * len(v))), tuple(v.values())).lastrowid
    for n, q in (("Cheque book folder", 10), ("Register 104 pages", 4), ("Ring file RBU-400", 1)):
        db.execute("INSERT INTO bill_items(bill_id, item_name, quantity) VALUES(?,?,?)", (bid, n, q))
    db.commit()
except sqlite3.Error as e:
    bid = 0
    print("note: the made-up challan:", e)
_, P4 = get(C, "/stationery")
ck("G2 the Orders section: the order and the scanned challan waiting, with Check the challan", lambda: "1 open · 1 challan to check" in P4 and "B-0412" in cut(P4, "id=s1371ord") and ("/stationery/check/%d?order=%d" % (bid, oid)) in P4,
   lambda: cut(P4, "id=s1371ord", 900))
sc, CK = get(C, "/stationery/check/%d?order=%d" % (bid, oid))
ck("G3 the check page: the paper's photo, 'Against the order' (104: 6 ordered; cheque folder 10), 'All correct — save'",
   lambda: sc == 200 and ("/bills/%d/file" % bid) in CK and "Against the order" in CK and "All correct — save" in CK and '"register 104 pages": {"left": 6' in CK, lambda: (sc, cut(CK, "var O=", 300)))
sv = C.post("/stationery/sort/save", data={"paper": bid, "back": "order:%d:%d" % (oid, bid), "n1": "Cheque book folder", "q1": "10", "u1": "piece", "f1": "clinic", "n2": "Register 104 pages", "q2": "4", "u2": "piece",
                                           "f2": "clinic", "n3": "Ring file RBU-400", "q3": "1", "u3": "piece", "f3": "clinic"})
_, OV2 = get(C, "/stationery/order/%d?checked=%d" % (oid, bid))
ck("G4 its Save (S674's own): the order updated -- 10 of 10, 4 of 6, 2 still to come; the ring file a new item; the stock up",
   lambda: "/stationery/order/%d" % oid in sv.headers.get("Location", "") and "Order updated" in OV2 and "still to come" in OV2 and st("Cheque book folder") == 10
   and db.execute("SELECT 1 FROM stationery_item WHERE name='Ring file RBU-400'").fetchone() is not None and "Order ready" in OV, lambda: (sv.headers.get("Location"), cut(OV2, "class=done", 500)))
C.post("/stationery/sets/issue", data={"place": "lab", "months": "1"})
ck("G5 the Lab's monthly set issues the Anmol copy under the Lab's name", lambda: tuple(db.execute("SELECT item_id, use_word FROM stationery_move ORDER BY id DESC LIMIT 1").fetchone()) == (I[ANM], "Expense copy"))
sw = sys.modules.get("switches")
ck("H1 both switches on his Switches card; his page goes back to the one before it when switched off",
   lambda: sw is not None and {"stationery.one_page", "stationery.one_page_staff"} <= {x[0] for x in sw.REGISTRY} and (sset("stationery.one_page", "off") or "id=s1356" in get(C, "/stationery")[1]) and (sset("stationery.one_page", "on") or True))
js = re.findall(r"<script>(.*?)</script>", P4 + CK + MP + OV, re.S)
nd = shutil.which("node")
if nd:
    bad = []
    for k, s in enumerate(js):
        pth = os.path.join(WORK, "j%d.js" % k)
        open(pth, "w").write(s)
        rr = subprocess.run([nd, "--check", pth], capture_output=True, text=True)
        if rr.returncode:
            bad.append(rr.stderr[-300:])
    ck("H2 every script on the pages parses (node --check)", lambda: not bad, lambda: bad)
if os.environ.get("S1371_DUMP"):
    for nm, t in (("page", P4), ("staff", MP), ("uses", UP), ("check", CK), ("order", OV), ("issue", get(C, "/stationery/diya")[1])):
        open(os.path.join(os.environ["S1371_DUMP"], nm + ".html"), "w").write(t)
un = STEPOUT("undo")
ck("H3 undo: 'Expense copy' its own item again with its lines, set and shelf; the names off; his page as before",
   lambda: un.startswith("PUT BACK") and db.execute("SELECT active FROM stationery_item WHERE id=?", (I["Expense copy"],)).fetchone()[0] == 1
   and db.execute("SELECT item_id FROM stationery_move WHERE id=?", (a2,)).fetchone()[0] == I["Expense copy"] and db.execute("SELECT item_id FROM stk_set WHERE removed_at=''").fetchone()[0] == I["Expense copy"]
   and tuple(db.execute("SELECT item_id, label FROM stk_shelf").fetchone()) == (I["Expense copy"], "") and not words() and "id=s1356" in get(C, "/stationery")[1], lambda: un)
red = [k for k, ok in RES.items() if not ok]
print("REDS " + (",".join(red) or "-"))
print("FAILS %d WALK %d/%d" % (len(red), len(RES) - len(red), len(RES)))
