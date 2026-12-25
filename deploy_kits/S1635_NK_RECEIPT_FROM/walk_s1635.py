#!/usr/bin/env python3
"""walk_s1635.py -- S1635_NK_RECEIPT_FROM walk on a made-up root (S1634's walk + the NK receipt book's live shape: old prints are used books).
    python3 -B walk_s1635.py --live <the app folder> --files <folder with stationery.py, stk_numbers.py and stk_history.py>
The real app on a fresh made-up database and a made-up NK lab.db: an A4 ream, an X-ray envelope, the Booking slip and an OPD
slip, each with its own story. No live data read or written. Prints 'FAILS <n> of <m>'. The live files (the control: S1634) must go red:
it offers the NK receipt book from its oldest print."""
import json, os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1635_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if MODE == "kit":
    for f in ("stationery.py", "stk_numbers.py", "stk_history.py", "stk_give.py"):
        (shutil.copy(os.path.join(FILES, f), os.path.join(APP, f)) if os.path.exists(os.path.join(FILES, f)) else (os.path.exists(os.path.join(APP, f)) and os.remove(os.path.join(APP, f))))
elif os.path.exists(os.path.join(APP, "ot_count.py")):
    os.remove(os.path.join(APP, "ot_count.py"))
for d in ("uploads", "key", "fin", "shared"):
    os.makedirs(os.path.join(work, d))
open(os.path.join(work, "key", "k"), "w").write("made-up\n")
db_path = os.path.join(work, "assets.db"); lib_db = os.path.join(work, "fin", "lib.db")
L = sqlite3.connect(lib_db)
L.executescript("""CREATE TABLE otl_item (id TEXT PRIMARY KEY, name TEXT NOT NULL, generic TEXT DEFAULT '', form TEXT, kind TEXT, unit TEXT,
  brand_tpa TEXT, brand_package TEXT, store_brand INTEGER DEFAULT 0, active INTEGER DEFAULT 1, created_at TEXT, updated_at TEXT, updated_by TEXT);
CREATE TABLE otl_change (version INTEGER PRIMARY KEY, at TEXT, by_whom TEXT, what TEXT, ids TEXT);""")
LIB = [("i9001", "Avil", "ampoule"), ("i9002", "Syringe 3 ml", "piece"), ("i9003", "Butrum 2 mg", "ampoule"), ("i9004", "Tramadol 2 ml injection", "ampoule"),
       ("i9005", "Betadine scrub", "bottle"), ("i9007", "Syringe 5 ml", "piece"), ("i9008", "Ethilon 3336", "pack"), ("i9006", "Old item gone", "piece")]
L.executemany("INSERT INTO otl_item(id, name, unit, kind, active) VALUES(?,?,?,'medicine',1)", LIB)
L.execute("UPDATE otl_item SET active=0 WHERE id='i9006'")
fin_db = os.path.join(work, "fin", "finance.db")
F = sqlite3.connect(fin_db)
F.executescript("CREATE TABLE patient_ref(id INTEGER PRIMARY KEY, clinic_id TEXT NOT NULL UNIQUE, name TEXT, phone_last4 TEXT, first_seen TEXT, merged_into INTEGER, note TEXT);")
F.execute("INSERT INTO patient_ref(id, clinic_id, name) VALUES(1, 'C-77', 'Ram Pal')"); F.execute("INSERT INTO patient_ref(id, clinic_id, name, merged_into) VALUES(2, 'C-78', 'R Pal old', 1)"); F.commit(); F.close()
L.executescript("CREATE TABLE otl_merge(old_id TEXT PRIMARY KEY, new_id TEXT, at TEXT, by_whom TEXT); INSERT INTO otl_merge(old_id, new_id) VALUES('i9006', 'i9001');")
L.execute("INSERT INTO otl_change VALUES(3, 'x', 'x', 'x', '[]')"); L.commit(); L.close()
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=os.path.join(work, "n1"), FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"),
                  SPINE_DB_FOR_SCANS=os.path.join(work, "n3"), OTHERDOC_ALL_OFF=os.path.join(work, "ALL_OFF"), OTS_LIBRARY_DB=lib_db, OTS_FINANCE_DB=fin_db)
os.environ["LAB_DB_FOR_STK"] = os.path.join(work, "lab.db")           # S1630: made only near the end
os.chdir(APP); sys.path.insert(0, APP)
import asset_register as A                                   # noqa: E402
import ot_store as _ots                                      # noqa: E402,F401
R = []
def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)) if (extra and not cond) else ""))
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "manager": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1},
     "reception": {"id": 3, "username": "alisha", "display_name": "Alisha", "role": "reception", "active": 1}}
WHO = {"u": None}
A.current_user = lambda: WHO["u"]

c = A.app.test_client()
def get(k, path):
    WHO["u"] = U[k]; return c.get(path)
def post(k, path, **kw):
    WHO["u"] = U[k]; return c.post(path, **kw)
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
def one1(sql, args=()):
    try:
        r = con.execute(sql, args).fetchone()
    except sqlite3.Error:
        return None
    return r[0] if r is not None else None
def setv(k, v):
    con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v)); con.commit()
def page(k, path):
    WHO["u"] = U[k]; r = c.get(path); return r.status_code, r.get_data(as_text=True)
def hist(k, iid):
    WHO["u"] = U[k]; r = c.get("/stationery/history/%d" % iid); return r.status_code, (r.get_json(silent=True) or {})
ST = sys.modules.get("stationery")
SN = sys.modules.get("stk_numbers")
SH = sys.modules.get("stk_history")
ok("H01 stationery, stk_numbers and stk_history mounted (S1633)", ST is not None and SN is not None and SH is not None and getattr(SH, "MOUNTED", False) and SH.VERSION == "S1635")
ok("H01b the history door is a route", any(r.rule == "/stationery/history/<int:iid>" for r in A.app.url_map.iter_rules()))
import datetime as _dt
_td = ST._today() if ST is not None else _dt.date.today()
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
def ts(days_ago, h=11, m=0):
    d = _td - _dt.timedelta(days=days_ago)
    return _dt.datetime(d.year, d.month, d.day, h, m, tzinfo=IST).timestamp()
def dd(days_ago):
    return (_td - _dt.timedelta(days=days_ago)).isoformat()
now = "2026-12-25 12:00:00"
def item(name, kind, place, src, unit="book"):
    cur = con.execute("INSERT INTO stationery_item(name, unit, rate, active, made_by, made_at) VALUES(?, ?, 12, 1, 'walk', ?)", (name, unit, now))
    con.execute("INSERT OR REPLACE INTO stk_meta(item_id, kind, place, src) VALUES(?,?,?,?)", (cur.lastrowid, kind, place, src))
    return cur.lastrowid
reg = item("A4 ream walk", "regular", "clinic", "", "ream")
env = item("X-ray envelope large walk", "counted", "xray", "env_large", "piece")
bkg = item("Booking slip walk", "numbered", "lab", "lab_booking")
opd = item("OPD slip walk", "numbered", "clinic", "opd")
for _c, _ty in (("page_of", "INTEGER"), ("dup_of", "INTEGER"), ("challan_state", "TEXT"), ("challan_of", "INTEGER"), ("lane", "TEXT"),
                ("subgroup", "TEXT"), ("doc_kind", "TEXT"), ("stamp_no", "TEXT"), ("bill_no", "TEXT"), ("bill_date", "TEXT"), ("vendor", "TEXT")):
    if _c not in {r[1] for r in con.execute("PRAGMA table_info(bills)")}:
        con.execute("ALTER TABLE bills ADD COLUMN %s %s" % (_c, _ty))
bcols = {r[1] for r in con.execute("PRAGMA table_info(bills)")}
def paper(stamp, no, day, status="submitted", dk="challan", lane="clinic", sg="stationery"):
    d = {"stamp_no": stamp, "bill_no": no, "bill_date": day, "lane": lane, "subgroup": sg, "doc_kind": dk, "status": status,
         "created_at": day + " 10:00:00", "vendor": "Variety Stationers"}
    d = {k: v for k, v in d.items() if k in bcols}
    cur = con.execute("INSERT INTO bills(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values()))
    return cur.lastrowid, d.get("created_at", "")
lcols = {r[1] for r in con.execute("PRAGMA table_info(stationery_line)")}
def line(b, no, name, qty, iid, day, t, side="clinic", voided="", rate=12, by="shavez"):
    d = {"bill_id": b[0], "bill_created_at": b[1], "line_no": no, "name": name, "qty": qty, "unit": "ream", "rate": rate, "item_id": iid, "not_stock": 0,
         "day": day, "ts": t, "by_whom": by, "at": now, "side": side, "voided_at": voided}
    d = {k: v for k, v in d.items() if k in lcols}
    return con.execute("INSERT INTO stationery_line(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values())).lastrowid
def move(iid, q, place, t, by="sukhveer", voided=""):
    return con.execute("INSERT INTO stationery_move(item_id, qty, place, day, ts, stock_before, by_whom, at, voided_at) VALUES(?,?,?,?,?,?,?,?,?)",
                       (iid, q, place, _dt.datetime.fromtimestamp(t, IST).date().isoformat(), t, 0, by, now, voided)).lastrowid
def count(iid, n, before, t, opening=0, by="manoj"):
    con.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                (iid, n, before, n - before, opening, _dt.datetime.fromtimestamp(t, IST).date().isoformat(), t, by, now))
def recv(iid, q, t, note, voided=""):
    con.execute("INSERT INTO stk_recv(item_id, qty, day, ts, note, by_whom, at, voided_at) VALUES(?,?,?,?,?,?,?,?)",
                (iid, q, _dt.datetime.fromtimestamp(t, IST).date().isoformat(), t, note, "manoj", now, voided))
# the A4 ream: the story of the mock-up (opening 9; set -3; +2 no paper; -1; set -3; count 3 (book 4); a voided issue; +5 challan; -1; -1)
count(reg, 9, 0, ts(55), opening=1, by=ST.HISTORY_BY if ST else "x")
m_set1 = move(reg, 3, "reception", ts(54))
recv(reg, 2, ts(41), "bought locally")
recv(reg, 7, ts(40), "typed twice", voided="2026-12-01 10:00:00")
move(reg, 1, "reception", ts(27))
m_set2 = move(reg, 3, "reception", ts(24))
count(reg, 3, 4, ts(10))
m_void = move(reg, 1, "xray", ts(7), voided="2026-12-18 12:00:00")
P1 = paper("B-9471", "2955", dd(6))
L1 = line(P1, 1, "A4 paper", 5, reg, dd(6), ts(5))
L1b = line(P1, 2, "OPD slip", 2, opd, dd(6), ts(5, 1))             # a numbered item's challan line: its print stands for it, not a +2
PX = paper("B-9472", "2956", dd(6), status="rejected")
LX = line(PX, 1, "A4 paper", 40, reg, dd(6), ts(5, 12))
move(reg, 1, "sanjeevni", ts(3), by="shavez")
move(reg, 1, "reception", ts(0, 9))
m_sheet = move(reg, 2, "lab", ts(56), by=ST.HISTORY_BY if ST else "x")
try:
    con.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES('reception', ?, ?, ?, 'manoj', ?)", (dd(54)[:7], dd(54), json.dumps([m_set1]), now))
    con.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES('reception', ?, ?, ?, 'manoj', ?)", (dd(24)[:7], dd(24), json.dumps([m_set2]), now))
except sqlite3.Error as ex:
    print("note: stk_set_issue", ex)
# the envelope: counted 120, +500 challan, counted 206 -> used a month 414
count(env, 120, 120, ts(31), opening=1)
P2 = paper("B-9460", "2942", dd(15))
line(P2, 1, "Envelope large", 500, env, dd(15), ts(15))
count(env, 206, 620, ts(1))
# the Booking slip: a print entered (no paper) 8401-8600, a print from a challan 8601-8800 (tied through stk_numfor)
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 8401, 8600, ?, 'manoj', ?)", (bkg, dd(12), now))
P3 = paper("B-9484", "2990", dd(0), lane="lab_purchase")
L3 = line(P3, 1, "Booking slip", 2, bkg, dd(0), ts(0, 10), side="nk")
pid = con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 8601, 8800, ?, 'shavez', ?)", (bkg, dd(0), now)).lastrowid
con.execute("INSERT INTO stk_numfor(line_id, print_id, how, by_whom, at) VALUES(?,?, 'print', 'shavez', ?)", (L3, pid, now))
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at, voided_at) VALUES(?, 9001, 9100, ?, 'manoj', ?, 'x')", (opd, dd(2), now))
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 5001, 5400, ?, 'manoj', ?)", (opd, dd(2), now))
setv(ST.ONE_SWITCH_S1371 if ST else "stationery.one_page", "on"); setv(ST.STAFF_SWITCH_S1371 if ST else "stationery.one_page_staff", "on")
if ST is not None:
    setv(ST.SWITCH, "on"); setv(ST.MANY_SWITCH, "on")                # as live: Stationery diya on, its many-items screen on
con.commit()
LB = sqlite3.connect(os.path.join(work, "lab.db"))
LB.executescript("""CREATE TABLE lab_sample (id INTEGER PRIMARY KEY, machine TEXT, day TEXT NOT NULL, series TEXT, lab_no TEXT, kind TEXT, slip_no TEXT,
  book TEXT, ipd_no TEXT, receipt_no TEXT, cancelled_at TEXT);
CREATE TABLE lab_collect (id INTEGER PRIMARY KEY, kind TEXT, day TEXT NOT NULL, slip_no TEXT, state TEXT NOT NULL, cancelled_at TEXT);
CREATE TABLE lab_slip_cancel (slip_no TEXT PRIMARY KEY, who TEXT, at TEXT, note TEXT);
CREATE TABLE lab_book (id INTEGER PRIMARY KEY, first_no INTEGER NOT NULL, last_no INTEGER NOT NULL, family TEXT, since TEXT, who TEXT, at TEXT);""")
for n, d_ in ((8401, dd(1)), (8402, dd(0)), (8403, dd(0)), (8404, dd(0)), (8790, dd(0))):
    LB.execute("INSERT INTO lab_sample(day, slip_no, kind) VALUES(?, ?, 'lab')", (d_, str(n)))
LB.execute("INSERT INTO lab_sample(day, slip_no, kind, cancelled_at) VALUES(?, '8501', 'lab', 'x')", (dd(0),))
LB.execute("INSERT INTO lab_collect(kind, day, slip_no, state) VALUES('centre', ?, '8405', 'raaste')", (dd(0),))
LB.execute("INSERT INTO lab_collect(kind, day, slip_no, state) VALUES('centre', ?, '8401', 'done')", (dd(0),))   # 8401 seen again later: its FIRST day counts
LB.commit(); LB.close()
lab_md5 = __import__("hashlib").md5(open(os.path.join(work, "lab.db"), "rb").read()).hexdigest()
db_md5 = None
def dbsum():
    return __import__("hashlib").md5("\n".join(l for l in sqlite3.connect(db_path).iterdump() if re.match(r'INSERT INTO "(stationery_|stk_)', l)).encode()).hexdigest()
before = dbsum()
# --- the door
st, j = hist("owner", reg)
rows = j.get("rows") or []
ok("H02 owner: 200, English, the item named", st == 200 and j.get("ok") and j.get("lang") == "en" and j.get("name") == "A4 ream walk", (st, j.get("error")))
book = ST.stock_book(con).get(reg, {}).get("stock") if ST else None
ok("H03 the panel's stock equals the page's (stationery.stock_book): 6", j.get("final") == book == 6, (j.get("final"), book))
ok("H03b the newest line carries the stock after it, 6", rows and rows[0].get("after") == "6", rows[:1])
days = [r["day"] for r in rows]
ok("H03c newest first (dates never rise down the list)", days == sorted(days, reverse=True), days)
ok("H03d the stock after each line follows the replay: 6 7 8 — 3 4 7 — 8 6 9 -2", [r["after"] for r in rows] == ["6", "7", "8", "—", "3", "4", "7", "—", "8", "6", "9", "-2"], [r["after"] for r in rows])
vd = [r for r in rows if r.get("voided")]
ok("H04 two voided lines kept, struck, '—' after them (the X-ray issue, the no-paper +7)", len(vd) == 2 and all(r["after"] == "—" for r in vd) and any("X-ray" in r["what"] for r in vd), vd)
sets = [r for r in rows if r["what"].startswith("Monthly set")]
ok("H05 the two monthly-set issues are marked as sets", len(sets) == 2 and all(r["out"] == "−3" for r in sets), sets)
pl = [r for r in rows if r["what"] == "Came on challan 2955"]
ok("H06 the challan line: +5, its rate, who sorted, the paper's link", len(pl) == 1 and pl[0]["inn"] == "+5" and "Rs 12 each" in pl[0]["sub"] and "Shavez" in pl[0]["sub"]
   and (pl[0].get("link") or {}).get("url", "").endswith("/bills/%d" % P1[0]) and "B-9471" in pl[0]["link"]["text"], pl)
ok("H06b the rejected paper's 40 reams are not in the history", not any(r["inn"] == "+40" for r in rows))
cn = [r for r in rows if r["t"] == "count"]
ok("H07 the count: '3 found', the book's 4 and −1, the stock reset to 3", any(r["what"] == "Counted: 3 found" and "4" in r["sub"] and "−1" in r["sub"] and r["after"] == "3" for r in cn), cn)
ok("H07b the opening count from the staff sheet", any(r["what"] == "Opening count: 9" for r in cn))
ok("H08 the staff sheet's own issue says so", any(r["what"] == "Issued to Lab" and "staff sheet" in r["sub"] for r in rows), [r for r in rows if "Lab" in r["what"]])
ok("H09 received without a paper, with its note", any(r["what"] == "Came without a paper" and '"bought locally"' in r["sub"] and r["inn"] == "+2" for r in rows))
fx = {f["k"]: f for f in j.get("facts") or []}
ok("H09b the facts: 6 ream now, 6 out in 30 days, last came 5", fx.get("In stock now", {}).get("v") == "6 ream" and fx.get("Went out, last 30 days", {}).get("v") == "6 ream"
   and (fx.get("Last came", {}).get("v") or "").startswith("5 ·"), j.get("facts"))
st, j = hist("reception", reg)
ok("H10 reception: 403, refused", st == 403 and not j.get("ok"))
st, j = hist("manager", reg)
ok("H10b Shavez with the desk off: 403", st == 403)
setv("desk.on", "on")
st, j = hist("manager", reg)
ok("H10c Shavez with the desk on: 200, simple English (S1634), rates shown", st == 200 and j.get("lang") == "en" and any(r["what"] == "Issued to Sanjeevni" for r in j.get("rows") or [])
   and any("Rs 12 each" in (r.get("sub") or "") for r in j.get("rows") or []), (st, j.get("error")))
st, j = hist("owner", 999999)
ok("H11 an unknown item: 404", st == 404 and not j.get("ok"))
st, j = hist("owner", env)
er = j.get("rows") or []
ok("H15 the envelope: counted rows exact, other rows '≈'", st == 200 and [r["after"] for r in er] == ["206", "≈ 620", "120"], [r["after"] for r in er])
ok("H15b used a month 414, between the last two counts", any(f["k"] == "Used a month" and f["v"] == "414" for f in j.get("facts") or []), j.get("facts"))
st, j = hist("owner", bkg)
br = j.get("rows") or []
ok("H12 the Booking slip: both prints, the challan's with its paper", st == 200 and any(r["what"] == "New print came: 8601 – 8800" and (r.get("link") or {}).get("url", "").endswith("/bills/%d" % P3[0]) for r in br)
   and any(r["what"] == "Print entered: 8401 – 8600" and r["inn"] == "+2" for r in br), [r["what"] for r in br])
op = [r for r in br if r["what"].startswith("Book ")]
ok("H12b books opened read from lab.db: 8401–8500 (first 8401) and 8701–8800 (8790); 8501's cancelled sample is no use", sorted(r["what"] for r in op) == ["Book 8401 – 8500 opened", "Book 8701 – 8800 opened"], [r["what"] for r in op])
us = [r for r in br if r["t"] == "use"]
ok("H12c numbers used each day: today 8402 – 8790 (5 slips, the centre's 8405 too), yesterday 8401", any(r["what"] == "Numbers 8402 – 8790 used" and "5 slips" in r["sub"] for r in us)
   and any(r["what"] == "Numbers 8401 used" for r in us), [(r["what"], r["sub"]) for r in us])
bs = SN.booking_state(con, bkg, 100) if SN else None
ok("H12d the newest line's books equal booking_state's books left (2)", bs is not None and br and br[0]["after"] == str(bs["left"]) == "2", (br[:1], bs))
ok("H12e the facts: 2 books left, in use 8701 – 8800, printed up to 8,800", any(f["v"] == "2 books" for f in j.get("facts") or []) and any(f["v"] == "8701 – 8800" for f in j.get("facts") or [])
   and any(f["v"] == "8,800" for f in j.get("facts") or []), j.get("facts"))
st, j = hist("owner", opd)
orow = j.get("rows") or []
ok("H18 a numbered item with no lab reader: its prints only (not its challan line), the voided one struck, no stock column", st == 200 and len(orow) == 2 and any(r["voided"] for r in orow) and all(r["after"] in ("", "—") for r in orow), orow)
os.environ["LAB_DB_FOR_STK"] = os.path.join(work, "no_such.db")
st, j = hist("owner", bkg)
ok("H18b lab.db unreadable: still 200, the prints only", st == 200 and not any(r["what"].startswith("Book ") for r in j.get("rows") or []), st)
os.environ["LAB_DB_FOR_STK"] = os.path.join(work, "lab.db")
ok("H16 READ ONLY: nothing written in assets.db by the door", dbsum() == before, (before, dbsum()))
ok("H16b lab.db unchanged (opened read only)", __import__("hashlib").md5(open(os.path.join(work, "lab.db"), "rb").read()).hexdigest() == lab_md5)
# --- the pages
st, t = page("owner", "/stationery")
ok("H13 his Stationery page: 200, the panel's script with its door", st == 200 and "<script id=s1633js>" in t and "/stationery/history/" in t and "Traceback" not in t, st)
ok("H13b ... English words, the script before </body>, once", '"Everything"' in t and t.count("<script id=s1633js>") == 1 and t.find("s1633js") < t.rfind("</body>"))
st, t = page("manager", "/stationery/diya")
ok("H13c Shavez's Stationery diya (desk on): the panel, in English (S1634)", st == 200 and "<script id=s1633js>" in t and '"Everything"' in t, st)
st, t = page("reception", "/stationery/diya")
ok("H13d reception's Stationery diya: no panel", st in (200, 403) and "s1633js" not in t, st)
st, t = page("owner", "/stationery?view=old")
ok("H14 the old page (no #s1371): no panel", st == 200 and "s1633js" not in t, st)
setv("desk.on", "off")
st, t = page("manager", "/stationery/diya")
ok("H13e Shavez with the desk off: no panel", "s1633js" not in t)
setv("desk.on", "on")
for k, pth in (("owner", "/stationery"), ("owner", "/stationery/diya"), ("manager", "/stationery/diya"), ("owner", "/stationery/sort"), ("owner", "/stationery/order")):
    st, t = page(k, pth)
    ok("%s %s opens, no Traceback" % (k, pth), st == 200 and "Traceback" not in t, st)
st, t = page("owner", "/stationery")
m = re.search(r"<script id=s1633js>(.*?)</script>", t, re.S)
if m and os.environ.get("S1633_JS_OUT"):
    open(os.environ["S1633_JS_OUT"], "w").write(m.group(1))
    open(os.environ["S1633_JS_OUT"] + ".json", "w").write(json.dumps(hist("owner", reg)[1]))
con.commit()
lk = SH.look(db_path) if SH is not None else []
ok("H19 the installer's read-only look: 4 items, the A4 ream's last stock 6, the envelope's 206", len(lk) == 4 and ("A4 ream walk", 12, 6.0) in lk and any(x[0].startswith("X-ray") and x[2] == 206 for x in lk), lk)
def _gsec():
    # --- S1634: the NK receipt book given book by book
    SG = sys.modules.get("stk_give")
    ok("G01 stk_give mounted (S1634), its two doors are routes", SG is not None and getattr(SG, "MOUNTED", False) and SG.VERSION == "S1635"
       and {"/stationery/books/give", "/stationery/books/undo"} <= {r.rule for r in A.app.url_map.iter_rules()})
    ok("G01b the table stk_book_issue made at mount", one1("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='stk_book_issue'") == 1)
    try:
        import switches as _sw
        ok("G01c the switch is on his Switches card (the register), OFF by default", any(r[0] == "stationery.give_books" and r[4] == "off" for r in _sw.REGISTRY))
    except Exception as _ex:
        ok("G01c the switch is on his Switches card (the register), OFF by default", False, _ex)
    rcp = item("Receipt book NK walk", "numbered", "lab", "nk_receipt")
    con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 10301, 10500, ?, 'manoj', ?)", (rcp, dd(12), now))
    con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 10501, 10800, ?, 'shavez', ?)", (rcp, dd(0), now))
    con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 10901, 11400, ?, 'shavez', ?)", (rcp, dd(0), now))
    con.commit()
    def give(k, body):
        WHO["u"] = U[k]; r = c.post("/stationery/books/give", data=json.dumps(body), content_type="application/json"); return r.status_code, (r.get_json(silent=True) or {})
    def undo(k, body):
        WHO["u"] = U[k]; r = c.post("/stationery/books/undo", data=json.dumps(body), content_type="application/json"); return r.status_code, (r.get_json(silent=True) or {})
    def prow(iid):
        from flask import g as _g
        with A.app.test_request_context("/stationery"):
            _g.user = U["owner"]
            reg_, prn_ = ST.s1357_issue_rows(con, True)
        return next((r for r in prn_ if r["id"] == iid), {})
    setv("stationery.give_books", "off")
    before_off = prow(rcp).get("stock_text")
    st, j = give("owner", {"item": rcp, "from": 10301})
    ok("G02 the switch OFF: the give door 403, nothing saved", st == 403 and one1("SELECT COUNT(*) FROM stk_book_issue") == 0, (st, j))
    st, t = page("owner", "/stationery")
    ok("G02b the switch OFF: no button on his page, the row as before", st == 200 and "s1634js" not in t and "books left" not in (before_off or ""), before_off)
    setv("stationery.give_books", "on")
    bk = SG.books(con, rcp, 100)
    ok("G03 ten books in number order, the unprinted 10801–10900 skipped", len(bk) == 10 and bk[0][:2] == (10301, 10400) and bk[5][:2] == (10901, 11000), [b[:2] for b in bk])
    r0 = prow(rcp)
    ok("G04 the row: '10 books left', 'Old book still in use at NK', printed up to 11,400", r0.get("stock_text") == "10 books left" and (r0.get("sub") or "").startswith("Old book still in use at NK")
       and "11,400" in (r0.get("sub") or ""), r0)
    st, t = page("owner", "/stationery")
    ok("G05 his page: the button's script, offering 10301 – 10400", st == 200 and "<script id=s1634js>" in t and '"next": "10301 \\u2013 10400"' in t, st)
    setv(ST.SWITCH, "off")
    st, t = page("manager", "/stationery/diya")
    ok("G06 Shavez while 'Stationery diya for managers' is OFF: no button", "s1634js" not in t)
    st, j = give("manager", {"item": rcp, "from": 10301})
    ok("G06b ... and the give door refuses him (403)", st == 403)
    setv(ST.SWITCH, "on")
    st, t = page("manager", "/stationery/diya")
    ok("G07 Shavez with it ON: the button on Stationery diya, in English", st == 200 and "<script id=s1634js>" in t and "Give next book to NK" in t, st)
    st, j = give("reception", {"item": rcp, "from": 10301})
    ok("G08 reception: 403", st == 403 and one1("SELECT COUNT(*) FROM stk_book_issue") == 0)
    st, j1 = give("manager", {"item": rcp, "from": 10301})
    ok("G09 Shavez gives 10301 – 10400: saved, 9 left, the next 10401 – 10500", st == 200 and j1.get("ok") and j1.get("range") == "10301 – 10400" and j1.get("stock_text") == "9 books left"
       and j1.get("next") == "10401 – 10500" and "by Shavez" in (j1.get("text") or ""), j1)
    st, j = give("manager", {"item": rcp, "from": 10301})
    ok("G10 a second tap on the same offer: 409, moved, nothing doubled", st == 409 and j.get("moved") and one1("SELECT COUNT(*) FROM stk_book_issue") == 1, (st, j))
    st, j = give("manager", {"item": 999999, "from": 1})
    ok("G10b an item not given by the book: 400", st == 400)
    st, j2 = give("manager", {"item": rcp, "from": 10401})
    ok("G11 the next tap gives 10401 – 10500: 8 left", st == 200 and j2.get("stock_text") == "8 books left", j2)
    r1 = prow(rcp)
    ok("G12 the row now: 8 books left, 'With NK now: 10401 – 10500'", r1.get("stock_text") == "8 books left" and (r1.get("sub") or "").startswith("With NK now: 10401 – 10500"), r1)
    st, h = hist("owner", rcp)
    gl = [r for r in h.get("rows") or [] if r["what"].startswith("Given to NK Pathology")]
    ok("G13 the history: both books given, newest first, −1 each, books after 8 then 9", [r["what"] for r in gl] == ["Given to NK Pathology: 10401 – 10500", "Given to NK Pathology: 10301 – 10400"]
       and all(r["out"] == "−1" for r in gl) and [r["after"] for r in gl] == ["8", "9"], gl)
    fx = {f["k"]: f["v"] for f in h.get("facts") or []}
    ok("G13b the facts: 8 books left, with NK 10401 – 10500, 2 given in 30 days, printed up to 11,400", fx.get("Books left (unused)") == "8 books" and fx.get("With NK now") == "10401 – 10500"
       and fx.get("Books given, last 30 days") == "2" and fx.get("Printed up to") == "11,400", fx)
    st, j = undo("manager", {"id": j2["id"]})
    ok("G14 Shavez undoes his own book the same day: 9 left, 10401 – 10500 offered again", st == 200 and j.get("stock_text") == "9 books left" and j.get("next") == "10401 – 10500", j)
    st, h = hist("owner", rcp)
    ok("G14b the undone book stays in the history, struck, not counted", any(r["what"].endswith("10401 – 10500") and r["voided"] and r["after"] == "—" for r in h.get("rows") or []))
    con.execute("UPDATE stk_book_issue SET day=? WHERE id=?", (dd(1), j1["id"])); con.commit()
    st, j = undo("manager", {"id": j1["id"]})
    ok("G15 Shavez cannot undo a book given on an earlier day (403)", st == 403 and one1("SELECT voided_at FROM stk_book_issue WHERE id=?", (j1["id"],)) == "", (st, j))
    st, t = page("owner", "/stationery")
    ok("G16 his page offers Void on the last book given", "Last given: 10301 \\u2013 10400" in t)
    st, j = undo("owner", {"id": j1["id"]})
    ok("G16b the owner voids it: 10 left, 10301 – 10400 offered again", st == 200 and j.get("stock_text") == "10 books left" and j.get("next") == "10301 – 10400", j)
    st, j = undo("owner", {"id": j1["id"]})
    ok("G16c voiding it again: 404", st == 404)
    st, h = hist("manager", reg)
    ok("G17 Shavez's history panel is in simple English now (his rule of 15-Dec), rates shown", st == 200 and h.get("lang") == "en" and any(r["what"] == "Issued to Sanjeevni" for r in h.get("rows") or [])
       and any("Rs 12 each" in (r.get("sub") or "") for r in h.get("rows") or []), (st, h.get("lang")))
    st, t = page("manager", "/stationery/diya")
    ok("G17b ... and its script's words are English ('Everything')", '"Everything"' in t and '"Sab"' not in t)
    setv("stationery.give_books", "off")
    st, j = undo("owner", {"id": j2["id"]})
    ok("G18 the switch OFF again: the undo door 403 too", st == 403)
    setv("stationery.give_books", "on")
    m = re.search(r"<script id=s1634js>(.*?)</script>", page("owner", "/stationery")[1], re.S)
    if m and os.environ.get("S1634_JS_OUT"):
        open(os.environ["S1634_JS_OUT"], "w").write(m.group(1))
    lk = SG.look(db_path)
    ok("G19 the installer's read-only look: the receipt book with 10 books", ("Receipt book NK walk", 10, "10301 – 10400", True, None, 0) in lk, lk)
try:
    _gsec()
except Exception as _ex_g:                                           # the control (no stk_give) or a broken file: red, never a crash
    ok("G section ran to its end", False, repr(_ex_g))
def give(k, body):
    WHO["u"] = U[k]; r = c.post("/stationery/books/give", data=json.dumps(body), content_type="application/json"); return r.status_code, (r.get_json(silent=True) or {})
def prow(iid):
    from flask import g as _g
    with A.app.test_request_context("/stationery"):
        _g.user = U["owner"]
        reg_, prn_ = ST.s1357_issue_rows(con, True)
    return next((r for r in prn_ if r["id"] == iid), {})
def _nsec():
    # --- S1635 (F-2442): the NK receipt book's live shape -- old prints since April are used books; giving begins at the challan's first book
    SG = sys.modules.get("stk_give")
    old = item("Receipt book NK old walk", "numbered", "lab", "nk_receipt")
    pids = {}
    for a, b, d_ in ((9201, 10100, 266), (10101, 10200, 65), (10201, 10300, 37), (10301, 10500, 12), (10501, 10800, 0), (10901, 11400, 0)):
        pids[a] = con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?,?,?,?, 'manoj', ?)", (old, a, b, dd(d_), now)).lastrowid
    P9 = paper("B-9485", "2991", dd(0), lane="lab_purchase")
    L9 = line(P9, 1, "Receipt book", 10, old, dd(0), ts(0, 10), side="nk")
    con.execute("INSERT INTO stk_numfor(line_id, print_id, how, by_whom, at) VALUES(?,?, 'print', 'shavez', ?)", (L9, pids[10501], now))
    for a in (10301, 10901):
        con.execute("INSERT INTO stk_numfor_part(line_id, print_id, how, by_whom, at) VALUES(?,?, 'part', 'shavez', ?)", (L9, pids[a], now))
    con.commit()
    ok("N01 the first book tied to a challan is 10301 (the 13-12 print taken as part of challan 2991)", SG.suggest_from(con, old) == 10301, SG.suggest_from(con, old))
    st0 = SG.state(con, old, 100)
    ok("N02 before the start number is set: every printed book counted (21) -- the S1634 fault, F-2442", st0["left"] == 21 and st0["next"][0] == 9201, (st0["left"], st0["next"]))
    n = SG.set_from(con); con.commit()
    ok("N03 the start number written once: '10301 <today>'", n >= 1 and SG.give_from(con, old) == (10301, _td.isoformat()), SG.give_from(con, old))
    st1 = SG.state(con, old, 100)
    ok("N04 now 10 books left, the next 10301 – 10400, the 11 old books (9201 – 10300) counted as used", st1["left"] == 10 and st1["next"][:2] == (10301, 10400) and st1["old"] == 11
       and st1["old_range"] == (9201, 10300), st1)
    r = prow(old)
    ok("N05 the row: 10 books left, 'Old book still in use at NK'", r.get("stock_text") == "10 books left" and (r.get("sub") or "").startswith("Old book still in use at NK"), r)
    st, j = give("manager", {"item": old, "from": 9201})
    ok("N06 a stale offer of 9201: 409, nothing given", st == 409 and one1("SELECT COUNT(*) FROM stk_book_issue WHERE item_id=?", (old,)) == 0, (st, j))
    st, j = give("manager", {"item": old, "from": 10301})
    ok("N07 Shavez gives 10301 – 10400: 9 left, next 10401 – 10500", st == 200 and j.get("range") == "10301 – 10400" and j.get("stock_text") == "9 books left" and j.get("next") == "10401 – 10500", j)
    st, h = hist("owner", old)
    rows_ = h.get("rows") or []
    ob = [x for x in rows_ if x["what"] == "Books before 10301 counted as used"]
    ok("N08 the history: one line 'Books before 10301 counted as used' −11, '11 books, 9201 – 10300'", len(ob) == 1 and ob[0]["out"] == "−11" and "11 books, 9201 – 10300" in ob[0]["sub"], ob)
    ok("N08b the newest line's books after it: 9; the facts: 9 books left", rows_ and rows_[0]["after"] == "9" and any(f["v"] == "9 books" for f in h.get("facts") or []), (rows_[:1], h.get("facts")))
    con.execute("DELETE FROM settings WHERE key=?", ("stationery.give_from.%d" % old,)); con.commit()
    SG.mount_db(db_path)
    ok("N08c a restart (the mount) writes a missing start number again: 10301", SG.give_from(con, old) == (10301, _td.isoformat()), SG.give_from(con, old))
    tie = con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 9001, 9100, ?, 'manoj', ?)", (old, dd(300), now)).lastrowid
    con.execute("INSERT INTO stk_numfor_part(line_id, print_id, how, by_whom, at) VALUES(?,?, 'part', 'x', ?)", (L9, tie, now)); con.commit()
    SG.set_from(con); con.commit()
    ok("N09 the start number never moves once set (a lower tied print later: still 10301)", SG.give_from(con, old) == (10301, _td.isoformat()) and SG.state(con, old, 100)["left"] == 9)
    lk = SG.look(db_path)
    ok("N10 the installer's read-only look: the old-walk book with 9 left, next 10401 – 10500, 12 counted as used", any(x[0] == "Receipt book NK old walk" and x[1] == 9 and x[2] == "10401 – 10500" and x[5] == 12 for x in lk), lk)
try:
    _nsec()
except Exception as _ex_n:                                           # the control (S1634, no start number) or a broken file: red, never a crash
    ok("N section ran to its end", False, repr(_ex_n))
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
