#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1214_app.py -- S1214_STATIONERY_STOCK on the REAL scan app: the live app folder copied into a scratch folder with the given
stationery.py (TO -- or the live one for the control), on a fresh database the app makes itself, and a MADE-UP slip book (finance.db
shape: slip / slip_item / xf_study, no patient, no clinic ID). Made-up rows only. Nothing leaves the process; the scratch is removed.

    python3 -B walk_s1214_app.py --live <the app folder> --shared <the shared folder> --files <folder holding stationery.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("stationery.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "P14")                                            # green on the live file too: the app loads; Stationery diya opens

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1214app_")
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
            if "NOT mounted" in l or "S1214" in l or "NOT opened" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1214_WALK_DEBUG"):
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
ck("A1 stationery.py is S1214: the K1 page, the stock book and the item list re-bound", lambda: getattr(ST, "S1214", "") == "S1214" and ST.S1214_ON)
if ST is not None:
    ST.TODAY = datetime.date(2026, 12, 11)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1214", "Walk owner", "owner"), ("walk_mgr_s1214", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1214"), client("walk_mgr_s1214")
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


ck("P1 the page: 'Stationery', the mock-up's lead line, the four sections in order, 'Below, unchanged'; the old stock table gone; the Variety flow below",
   lambda: "<h1>Stationery</h1>" in P and "Numbered slips and books are tracked by their numbers · printed pads, envelopes and bags by the monthly count" in P
   and 0 < P.find("1 · Tracked by number — slips and receipt books") < P.find("2 · Printed — counted every month")
   < P.find("3 · Regular stationery — the main stock") < P.find("4 · The Lab's own shelf — regular stationery") < P.find("Below, unchanged:")
   < P.find("id=s585switch") and "id=s568inv" not in P and "Stationery &amp; packaging — the stock" not in P and "Suppliers whose every challan" in P,
   lambda: T[:600])
OPD = IDS["OPD slip book"]
ck("P2 OPD slip (renamed): no print yet -- printed up to '—'; in use now 20352 read from the slip book; used a month 40",
   lambda: row(P, OPD).split()[:12] == ["OPD", "slip", "Clinic", "—", "20352", "—", "40", "—", "—"][:9] or ("OPD slip Clinic — 20352 — 40 — —" in row(P, OPD)),
   lambda: row(P, OPD))
r = own.post("/stationery/print", data={"item": OPD, "from_no": "20001", "to_no": "20800", "day": "2026-11-11"}, follow_redirects=True)
P2 = html(own.get("/stationery"))
ck("P3 a new print 20001–20800: printed up to 20,800 · remaining 448 · lasts about 11.2 months; the same range again refused",
   lambda: "OPD slip Clinic 20,800 20352 448 40 11.2 months" in row(P2, OPD)
   and "already entered" in html(own.post("/stationery/print", data={"item": OPD, "from_no": "20700", "to_no": "20900", "day": "2026-12-01"}, follow_redirects=True)),
   lambda: row(P2, OPD))
BK = (iid("Booking slip"),)
ck("P4 the lab's booking slip: Lab, 'waits for the lab's reader' (NK's data, not read here)",
   lambda: BK[0] and "Booking slip Lab — — waits for the lab's reader" in row(P2, BK[0]), lambda: row(P2, BK[0]))
LG = iid("X-ray envelope large (11x14)")
SM = IDS["X-ray envelope 8.5 x 10.5"]
ck("P5 X-ray envelope large: the sheet's six counts, used last month 250, now 100, expected 95 (5 large X-rays since 06-12), the count off by -250 (amber)",
   lambda: "X-ray envelope large (11x14) X-ray piece 400 250 200 30 350 100 250 100 95 from the X-ray records: 5 large X-rays since 06-12 · off by -250" in row(P2, LG)
   and "background:#FFF4E5" in P2[P2.find('data-item="%d"' % LG):P2.find("</tr>", P2.find('data-item="%d"' % LG))], lambda: row(P2, LG))
ck("P6 X-ray envelope small (renamed): 350 … 160, used 20, expected 144 (16 small since 06-12) · matches (20 small X-rays between the two counts)",
   lambda: "X-ray envelope small (8x10) X-ray piece 350 300 250 230 180 160 20 160 144 from the X-ray records: 16 small X-rays since 06-12 · matches" in row(P2, SM),
   lambda: row(P2, SM))
AY = IDS["NK AYUSHMAN PAD"]
ck("P7 NK Ayushman pad: 'received 1,000 on 07-12-2026 (no challan yet)', now 1,000, Lab (shown in the Lab view)",
   lambda: "NK Ayushman pad Lab piece received 1,000 on 07-12-2026 (no challan yet) — 1,000" in row(P2, AY)
   and 'class=nl data-item="%d"' % AY not in P2, lambda: row(P2, AY))
CB = iid("Carry bags")
VC = iid("Visiting card — Dr Bhawna")
ck("P8 carry bags '30 kg', 3, 2 -- used 1, now 2, Clinic (hidden in the Lab view); a visiting card 'not counted yet'",
   lambda: "Carry bags Clinic bundle — — — 30 kg 3 2 1 2" in row(P2, CB) and 'class=nl data-item="%d"' % CB in P2
   and "not counted yet — the first count is the opening stock" in row(P2, VC), lambda: row(P2, CB) + " | " + row(P2, VC))
A4 = IDS["A4 paper (75 gsm)"]
EC = iid("Expense copy")
ck("P9 the main stock: A4 5 ream; Expense copy (new) '—'; section 3 hidden in the Lab view; the Lab shelf 'Register 104 page (CA register)' 4, used 1",
   lambda: "A4 paper (75 gsm) ream 5 0 0 —" in row(sec(P2, "s1214reg"), A4) and "Expense copy piece — 0 0 —" in row(sec(P2, "s1214reg"), EC)
   and "<section class=nl id=s1214reg>" in P2 and "Register 104 page (CA register) piece 4 1" in row(sec(P2, "s1214shelf"), IDS["Register 104 pages"])
   and "Expense copy piece 1 0" in row(sec(P2, "s1214shelf"), EC), lambda: row(sec(P2, "s1214reg"), A4) + " | " + row(sec(P2, "s1214shelf"), IDS["Register 104 pages"]))
r = own.post("/stationery/received", data={"item": A4, "qty": "3", "day": "2026-12-11", "note": "from the market"}, follow_redirects=True)
P3 = html(own.get("/stationery"))
try:
    rid = db.execute("SELECT id FROM stk_recv WHERE item_id=? AND voided_at=''", (A4,)).fetchone()
except sqlite3.Error:                                                # the control: the live file has no such table
    rid = None
ck("P10 received without an order: A4 3 today -> in stock 8, received this month 3; the Stationery diya screen reads 8 too",
   lambda: "A4 paper (75 gsm) ream 8 3 0 —" in row(sec(P3, "s1214reg"), A4) and ST.stock_of(db, A4) == 8, lambda: row(sec(P3, "s1214reg"), A4))
own.post("/stationery/k1-void", data={"what": "recv", "id": rid[0] if rid else 0})
ck("P11 Void: the line stays, struck through; A4 back to 5",
   lambda: ST.stock_of(db, A4) == 5 and "class=strike" in html(own.get("/stationery")))
ck("P12 a numbered item is not taken as 'received' (its print goes by numbers)",
   lambda: "is numbered" in html(own.post("/stationery/received", data={"item": OPD, "qty": "2", "day": "2026-12-11"}, follow_redirects=True)))
own.post("/stationery/opening", data={"day": "2026-12-01", "o%d" % A4: "7", "o%d" % EC: "2"})
P4 = html(own.get("/stationery"))
ck("P13 the opening stock as on 01-12-2026: A4 7, Expense copy 2; 'Opening stock — as counted 01-12-2026'",
   lambda: ST.stock_of(db, A4) == 7 and ST.stock_of(db, EC) == 2 and "Opening stock</b> — as counted 01-12-2026" in P4, lambda: row(sec(P4, "s1214reg"), A4))
ck("P14 Stationery diya opens (owner)", lambda: own.get("/stationery/diya").status_code == 200)
TK = IDS["Token, plain"]
own.post("/stationery/item", data={"do": "edit", "id": TK, "name": "Token, plain", "unit": "packet of 100", "rate": "", "low": "2", "kind": "counted", "place": "clinic"})
P5 = html(own.get("/stationery"))
ck("P15 the item list's Kind and Where: Token made 'Counted monthly' moves to section 2; 'Order at' 2 puts it on 'To order'",
   lambda: ('data-item="%d"' % TK) in sec(P5, "s1214cnt") and ('data-item="%d"' % TK) not in sec(P5, "s1214reg") and "To order</b> · 1 item at or below" in P5
   and "<select name=kind" in P5, lambda: re.sub(r"<[^>]+>", " ", P5[P5.find("id=s1214low"):P5.find("id=s1214low") + 200]))
ck("P16 a manager cannot post to the owner's K1 forms; the owner's page is not his",
   lambda: mgr.post("/stationery/received", data={"item": A4, "qty": "1", "day": "2026-12-11"}).status_code in (302, 403)
   and mgr.get("/stationery").status_code in (302, 403) and ST.stock_of(db, A4) == 7)
ck("P17 the summary line: last count 06-12-2026, next Sukhveer 1–5 Jan; no demand-order button before K2",
   lambda: "Monthly count</b> · last 06-12-2026 · next: Sukhveer, 1–5 Jan" in P5 and "Make a demand order" not in P5)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
