#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1215_app.py -- S1215_STATIONERY_SETS_ORDER on the REAL scan app: the live app folder copied into a scratch folder with the given
stationery.py (TO -- or the live one for the control), on a fresh database the app makes itself, and a MADE-UP slip book (finance.db
shape: slip / slip_item / xf_study, no patient, no clinic ID). Made-up rows only. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1215_app.py --live <the app folder> --shared <the shared folder> --files <folder holding stationery.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("stationery.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "A1", "S1", "S2", "S3")                                            # green on the live file too: the app loads; Stationery diya opens

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1215app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in FOUR:
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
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
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "S1215" in l or "NOT opened" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1215_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime                                                      # noqa: E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


# the made-up slip book (finance.db's shape, read only by the page): no patient, no clinic ID
F = sqlite3.connect(os.environ["FINANCE_DB_FOR_STOCK"])
F.executescript("""CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT DEFAULT '', state TEXT DEFAULT 'ok');
CREATE TABLE slip_item(id INTEGER PRIMARY KEY, slip_id INTEGER, kind TEXT, service_id INTEGER, name TEXT DEFAULT '');
CREATE TABLE xf_study(id INTEGER PRIMARY KEY, service_id INTEGER, size TEXT, films INTEGER DEFAULT 1);
INSERT INTO xf_study(service_id, size) VALUES(1,'11x14'),(2,'8x10'),(2,'8x10'),(4,'8x10'),(4,'11x14');""")
F.execute("INSERT INTO slip(series, slip_no, day) VALUES('opd', 20001, '2026-10-01')")
for k in range(40):                                                  # 40 OPD slips in the last 30 days, up to no. 20352
    F.execute("INSERT INTO slip(series, slip_no, day) VALUES('opd',?,?)", (20313 + k, "2026-11-2%d" % (k % 9 + 1) if k < 30 else "2026-12-0%d" % (k % 9 + 1)))
xid = 0
def xs(day, svc, n, state="ok"):
    global xid
    for _ in range(n):
        xid += 1
        cur = F.execute("INSERT INTO slip(series, slip_no, day, state) VALUES('xp',?,?,?)", (1600 + xid, day, state))
        F.execute("INSERT INTO slip_item(slip_id, kind, service_id) VALUES(?, 'xray', ?)", (cur.lastrowid, svc))
xs("2026-11-15", 2, 20)                                              # between the 01-11 and 06-12 counts: 20 small, no large
xs("2026-12-08", 1, 4); xs("2026-12-09", 4, 1)                      # after 06-12: 5 large (one takes both sizes: large)
xs("2026-12-08", 2, 16); xs("2026-12-09", 3, 2)                     # 16 small; 2 with no size set
xs("2026-12-09", 1, 1, "void")                                       # a void slip: no envelope
F.execute("INSERT INTO slip(series, slip_no, day) VALUES('xp', 1698, '2026-12-10')")
F.commit()
F.close()

import asset_register as ar                                          # noqa: E402
ST = sys.modules.get("stationery")
ck("A0 the real app loads; stationery.py mounted", lambda: ST is not None and ST.MOUNTED)
ck("A1 stationery.py carries S1214 (K1)", lambda: getattr(ST, "S1214", "") == "S1214" and ST.S1214_ON)
ck("A2 stationery.py is S1215: the sets, the demand order, DTH lab a place", lambda: getattr(ST, "S1215", "") == "S1215" and ST.S1215_ON and ST.PLACE_WORD.get("dth") == "DTH lab")
if ST is not None:
    ST.TODAY = datetime.date(2026, 12, 11)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1215", "Walk owner", "owner"), ("walk_mgr_s1215", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('stationery.issue_on','on')")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def html(r):
    return r.get_data(as_text=True)


def iid(name):
    r = db.execute("SELECT id FROM stationery_item WHERE name=?", (name,)).fetchone()
    return r[0] if r else 0


def unq(t):
    return t.replace("&#39;", "'").replace("&amp;", "&")


own, mgr = client("walk_own_s1215"), client("walk_mgr_s1215")
# the live list's names (made-up stock): the regular items counted 18-10 as the live page reads; the four printed ones as they are
LIVE_ITEMS = (("A4 paper (75 gsm)", "ream", 5), ("Cheque book folder (small clear bag)", "piece", 2), ("Clear bag (economy)", "piece", 5),
              ("Clear bag (premium)", "piece", 3), ("Copy — Classmate 72 pages (24 x 18 cm)", "piece", 6), ("File folder DC-217", "piece", 3),
              ("NK AYUSHMAN PAD", "piece", None), ("OPD slip book", "book", 5), ("Register 104 pages", "piece", 14),
              ("Register 192 pages", "piece", 12), ("Register 72 pages", "piece", 6), ("Ring file RBU-400", "piece", 1),
              ("Small copy — Anmol 96 pages (24 x 18 cm)", "piece", 4), ("Token, plain", "packet of 100", 1),
              ("X-ray envelope 8.5 x 10.5", "piece", None), ("xray slip book", "book", 5))
IDS = {}
for nm, un, q in LIVE_ITEMS:
    cur = db.execute("INSERT INTO stationery_item(name, unit, active, made_by, made_at) VALUES(?,?,1,'walk','2026-10-18')", (nm, un))
    IDS[nm] = cur.lastrowid
    if q is not None:
        db.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,0,?,1,'2026-10-18',?,'walk','x')",
                   (cur.lastrowid, q, q, datetime.datetime(2026, 10, 18, 12, tzinfo=datetime.timezone(datetime.timedelta(hours=5, minutes=30))).timestamp()))
db.commit()
OUT = []
seed = getattr(ST, "s1214_seed", None)
rc = seed(dbp, out=OUT.append) if seed else None
ck("S1 the data step: 4 renamed, 11 new items, 26 counts (+1 as written), the Lab shelf 2 items / 6 counts, 1 received without a paper",
   lambda: rc == 0 and any("renamed 4 . new items 11 . counts 26 (+1 as written) . Lab shelf 2 items, 6 counts . received without a paper 1" in o for o in OUT),
   lambda: OUT)
OUT2 = []
rc2 = seed(dbp, out=OUT2.append) if seed else None
ck("S2 a second run writes nothing", lambda: rc2 == 0 and "already done" in " ".join(OUT2), lambda: OUT2)
bk = ST.stock_book(db)
ck("S3 the regular items' stock is what it was (A4 5, Register 104 14, Token 1); the slip books' stock untouched",
   lambda: rc == 0 and bk[IDS["A4 paper (75 gsm)"]]["stock"] == 5 and bk[IDS["Register 104 pages"]]["stock"] == 14 and bk[IDS["Token, plain"]]["stock"] == 1
   and bk[IDS["OPD slip book"]]["stock"] == 5)
P = html(own.get("/stationery"))
T = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", P))


def row(h, iid):
    i = h.find('data-item="%d"' % iid)
    return unq(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h[i:h.find("</tr>", i)]))) if i >= 0 else ""


def sec(h, sid):
    i = h.find("id=%s" % sid)
    return h[i:h.find("</section>", i)] if i >= 0 else ""



def T(h):
    return re.sub(r"\s+", " ", unq(re.sub(r"<[^>]+>", " ", h)))


P = html(own.get("/stationery"))
ck("Q1 the Stationery page: 'Make a demand order ›' in the top line; 'The monthly sets …' a link",
   lambda: 'href="/stationery/order"' in P.replace("/scanapp", "") and "Make a demand order ›" in P and 'href="/stationery/sets"' in P.replace("/scanapp", ""), lambda: T(P)[:300])
S0 = html(own.get("/stationery/sets"))
ck("Q2 the sets page: Reception, Sanjeevni (medical), X-ray room, DTH lab ('This month +'), Lab (NK, main); 'December · not issued'",
   lambda: all(w in S0 for w in ("The monthly sets", "Reception", "Sanjeevni (medical)", "X-ray room", "DTH lab", "Lab (NK, main)", "This month +",
                                  "December · not issued", "Lab — regular stationery, counted every month (Sukhveer)")), lambda: T(S0)[:400])
R72, A4, R104 = iid("Register 72 pages"), iid("A4 paper (75 gsm)"), iid("Register 104 pages")
EC = iid("Expense copy")
own.post("/stationery/sets/add", data={"place": "reception", "item": R72, "qty": "2"})
own.post("/stationery/sets/add", data={"place": "reception", "item": A4, "qty": "1"})
S1 = html(own.get("/stationery/sets"))
ck("Q3 Reception's set: Register 72 pages 2, A4 paper 1", lambda: "Register 72 pages 2" in T(S1[S1.find("s1215set_reception"):S1.find("s1215set_sanjeevni")])
   and "A4 paper (75 gsm) 1" in T(S1[S1.find("s1215set_reception"):S1.find("s1215set_sanjeevni")]), lambda: T(S1[S1.find("s1215set_reception"):S1.find("s1215set_sanjeevni")]))
F1 = html(own.post("/stationery/sets/issue", data={"place": "reception"}, follow_redirects=True))
ck("Q4 one tap issues the set: Register 72 6 -> 4, A4 5 -> 4; 'December · issued 11-12-2026'; a second tap refused",
   lambda: ST.stock_of(db, R72) == 4 and ST.stock_of(db, A4) == 4 and "December · issued 11-12-2026" in F1
   and "already issued" in html(own.post("/stationery/sets/issue", data={"place": "reception"}, follow_redirects=True)) and ST.stock_of(db, R72) == 4,
   lambda: T(F1)[:300])
own.post("/stationery/sets/add", data={"place": "dth", "item": EC, "qty": "1"})
own.post("/stationery/sets/issue", data={"place": "dth", "x%d" % EC: "2"})
mv = db.execute("SELECT qty, place FROM stationery_move WHERE item_id=? AND voided_at='' ORDER BY id DESC LIMIT 1", (EC,)).fetchone()
ck("Q5 the DTH lab's set with 2 extra this month: Expense copy 3 to the DTH lab (the set itself stays 1)",
   lambda: mv is not None and mv["qty"] == 3 and mv["place"] == "dth" and db.execute("SELECT qty FROM stk_set WHERE place='dth' AND item_id=?", (EC,)).fetchone()[0] == 1)
try:
    sid = db.execute("SELECT id FROM stk_set_issue WHERE place='reception' AND voided_at=''").fetchone()
except sqlite3.Error:                                                # the control: no such table on the live file
    sid = None
own.post("/stationery/sets/void", data={"sid": sid[0] if sid else 0})
S2 = html(own.get("/stationery/sets"))
ck("Q6 the owner voids Reception's December issue: both lines voided, back on the shelf (Register 72 6, A4 5); 'not issued' again",
   lambda: ST.stock_of(db, R72) == 6 and ST.stock_of(db, A4) == 5 and "December · not issued" in S2[S2.find("s1215set_reception"):S2.find("s1215set_sanjeevni")])
own.post("/stationery/diya", data={"item": R104, "qty": "2", "place": "lab"})
S3 = html(own.get("/stationery/sets"))
ck("Q7 an ad hoc issue to the Lab: 'Issued this month' Register 104 pages 2; the shelf's 'Issued since' 2",
   lambda: "Register 104 pages 2 piece" in T(S3[S3.find("id=s1215lab"):S3.find("id=s1215shelf")]) and "Register 104 page (CA register) 7 5 4 2 1" in T(S3[S3.find("id=s1215shelf"):]),
   lambda: T(S3[S3.find("id=s1215lab"):]))
LG, OPD = iid("X-ray envelope large (11x14)"), iid("OPD slip")
own.post("/stationery/item", data={"do": "edit", "id": LG, "name": "X-ray envelope large (11x14)", "unit": "piece", "rate": "", "low": "100", "kind": "counted", "place": "xray"})
own.post("/stationery/print", data={"item": OPD, "from_no": "20001", "to_no": "20800", "day": "2026-11-11"})
own.post("/stationery/item", data={"do": "edit", "id": OPD, "name": "OPD slip", "unit": "book", "rate": "", "low": "500", "kind": "numbered", "place": "clinic"})
O = html(own.get("/stationery/order"))
def orow(iid_):
    i = O.find('data-item="%d"' % iid_)
    return O[i:O.find("</tr>", i)] if i >= 0 else ""
ck("Q8 the demand order: X-ray envelope large ticked, suggested 400 (two months' use less 100); OPD slip ticked '20801–21600' (448 left, order at 500)",
   lambda: "checked" in orow(LG) and 'value="400"' in orow(LG) and "checked" in orow(OPD) and 'value="20801–21600"' in orow(OPD) and "448 left" in orow(OPD)
   and "Dr Manoj Agarwal Clinic order" in O and "Send from the reception phone" in O and "Copy the message" in O and "Print / save as PDF" in O,
   lambda: T(orow(LG)) + " | " + T(orow(OPD)))
ck("Q9 an item not low sits unticked under '+ Add any item'", lambda: 'checked' not in orow(A4) and O.find('data-item="%d"' % A4) > O.find("+ Add any item"))
K = own.post("/stationery/order/keep", data={"t%d" % LG: "1", "q%d" % LG: "400", "t%d" % OPD: "1", "q%d" % OPD: "20801–21600", "how": "copied", "text": "x"})
K2 = own.post("/stationery/order/keep", data={"t%d" % LG: "1", "q%d" % LG: "400", "t%d" % OPD: "1", "q%d" % OPD: "20801–21600", "how": "printed", "text": "x"})
ck("Q10 Copy keeps the order (2 lines); the same order again the same day is kept once",
   lambda: K.get_json()["ok"] and K.get_json()["lines"] == 2 and K2.get_json()["id"] == K.get_json()["id"] and db.execute("SELECT COUNT(*) FROM stk_order").fetchone()[0] == 1)
own.post("/stationery/received", data={"item": LG, "qty": "150", "day": "2026-12-11", "note": "part of the order"})
own.post("/stationery/print", data={"item": OPD, "from_no": "20801", "to_no": "21600", "day": "2026-12-11"})
O2 = html(own.get("/stationery/order"))
ko = T(O2[O2.find("id=s1215orders"):])
ck("Q11 what came is matched: envelopes ordered 400, came 150, still to come 250; OPD 20801–21600 came 800, nothing to come",
   lambda: "X-ray envelope large (11x14) 400 150 250" in ko and "OPD slip 20801–21600 800 0" in ko, lambda: ko[:300])
oid = (K.get_json() or {}).get("id", 0)
own.post("/stationery/order/close", data={"id": oid})
ck("Q12 Close: the order leaves the list (kept in the database)", lambda: "id=s1215orders" not in html(own.get("/stationery/order"))
   and (db.execute("SELECT closed_at FROM stk_order WHERE id=?", (oid,)).fetchone() or [""])[0] != "")
P2 = html(own.get("/stationery"))
cc = T(P2[P2.find("Counts this month"):P2.find("The papers that fed")])
ck("Q13 the old counts card: a printed item's drop reads 'used since the count before: 250 piece', not 'not accounted for'",
   lambda: "used since the count before: 250 piece" in cc and "not accounted for: -250" not in cc, lambda: cc[:300])
db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('stationery.many','on')")
db.commit()
ck("Q14 Stationery diya (many items) offers the DTH lab as a place", lambda: ">DTH lab<" in html(own.get("/stationery/diya")))
ck("Q15 a manager (switch on) opens the sets and issues; he cannot change a set or open the demand order",
   lambda: mgr.get("/stationery/sets").status_code == 200 and mgr.post("/stationery/sets/add", data={"place": "xray", "item": A4, "qty": "1"}).status_code in (302, 403)
   and db.execute("SELECT COUNT(*) FROM stk_set WHERE place='xray'").fetchone()[0] == 0 and mgr.get("/stationery/order").status_code in (302, 403))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
