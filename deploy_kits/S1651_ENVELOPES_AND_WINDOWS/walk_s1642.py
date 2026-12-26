#!/usr/bin/env python3
"""walk_s1642.py -- S1642_STATIONERY_COUNTS_RIGHT walk on a made-up root.
    python3 -B walk_s1642.py --live <the app folder> --files <folder with the kit's stationery.py and stk_counts.py>
The real app (every module of the live folder) on a fresh made-up database: each finding of kit 1 told as its own small story,
in the live shapes (B-0235's voided Ayushman line + its hand entry, the 12-12 double count, an NK lab challan, a listed bill,
an order made in the afternoon). The installer's data step is run here as the installer runs it. No live data read or written.
Prints 'FAILS <n> of <m>'. The live files (the control: no stk_counts.py) must go red."""
import json, os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
work = tempfile.mkdtemp(prefix="walk_s1642_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
for f in ("stationery.py", "stk_counts.py"):
    src = os.path.join(FILES, f)
    if os.path.exists(src):
        shutil.copy(src, os.path.join(APP, f))
    elif os.path.exists(os.path.join(APP, f)):
        os.remove(os.path.join(APP, f))
for d in ("uploads", "key", "fin", "shared"):
    os.makedirs(os.path.join(work, d))
open(os.path.join(work, "key", "k"), "w").write("made-up\n")
db_path = os.path.join(work, "assets.db"); lib_db = os.path.join(work, "fin", "lib.db")
L = sqlite3.connect(lib_db)
L.executescript("""CREATE TABLE otl_item (id TEXT PRIMARY KEY, name TEXT NOT NULL, generic TEXT DEFAULT '', form TEXT, kind TEXT, unit TEXT,
  brand_tpa TEXT, brand_package TEXT, store_brand INTEGER DEFAULT 0, active INTEGER DEFAULT 1, created_at TEXT, updated_at TEXT, updated_by TEXT);
CREATE TABLE otl_change (version INTEGER PRIMARY KEY, at TEXT, by_whom TEXT, what TEXT, ids TEXT);
CREATE TABLE otl_merge(old_id TEXT PRIMARY KEY, new_id TEXT, at TEXT, by_whom TEXT);""")
L.execute("INSERT INTO otl_change VALUES(3, 'x', 'x', 'x', '[]')"); L.commit(); L.close()
fin_db = os.path.join(work, "fin", "finance.db")
F = sqlite3.connect(fin_db)
F.executescript("CREATE TABLE patient_ref(id INTEGER PRIMARY KEY, clinic_id TEXT NOT NULL UNIQUE, name TEXT, phone_last4 TEXT, first_seen TEXT, merged_into INTEGER, note TEXT);")
F.commit(); F.close()
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=os.path.join(work, "n1"), FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"),
                  SPINE_DB_FOR_SCANS=os.path.join(work, "n3"), OTHERDOC_ALL_OFF=os.path.join(work, "ALL_OFF"), OTS_LIBRARY_DB=lib_db, OTS_FINANCE_DB=fin_db)
os.environ["LAB_DB_FOR_STK"] = os.path.join(work, "lab.db")
os.chdir(APP); sys.path.insert(0, APP)
import asset_register as A                                   # noqa: E402
R = []
def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)[:200]) if (extra and not cond) else ""))
def trial(name, fn, extra=""):
    try:
        v = fn()
    except Exception as e:                                   # noqa: BLE001  (a red, never a crash: the control must report)
        ok(name, False, "%s: %s" % (type(e).__name__, e)); return None
    return v
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "manager": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1}}
WHO = {"u": None}
A.current_user = lambda: WHO["u"]
c = A.app.test_client()
def page(k, path):
    WHO["u"] = U[k]; r = c.get(path); return r.status_code, r.get_data(as_text=True)
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
def one1(sql, args=()):
    try:
        r = con.execute(sql, args).fetchone()
    except sqlite3.Error:
        return None
    return r[0] if r is not None else None
def setv(k, v):
    con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v)); con.commit()
ST = sys.modules.get("stationery")
SC = sys.modules.get("stk_counts")
SJ = sys.modules.get("staff_jobs")
ok("W01 stk_counts mounted from stationery (S1642)", SC is not None and getattr(SC, "MOUNTED", False) and SC.VERSION == "S1642")
import datetime as _dt
_td = ST._today()
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
def ts(days_ago, h=11, m=0):
    d = _td - _dt.timedelta(days=days_ago)
    return _dt.datetime(d.year, d.month, d.day, h, m, tzinfo=IST).timestamp()
def dd(days_ago):
    return (_td - _dt.timedelta(days=days_ago)).isoformat()
def noon(day):
    d = _dt.date.fromisoformat(day); return _dt.datetime(d.year, d.month, d.day, 12, tzinfo=IST).timestamp()
now = "%s 09:00:00" % dd(0)
def item(name, kind, place, src="", unit="piece"):
    cur = con.execute("INSERT INTO stationery_item(name, unit, rate, active, made_by, made_at) VALUES(?, ?, 12, 1, 'walk', ?)", (name, unit, now))
    con.execute("INSERT OR REPLACE INTO stk_meta(item_id, kind, place, src) VALUES(?,?,?,?)", (cur.lastrowid, kind, place, src))
    return cur.lastrowid
pad = item("NK report pad walk", "counted", "lab", "", "sheet")
reg = item("Register walk", "regular", "clinic", "", "piece")
bag = item("Clear bag walk", "regular", "clinic", "", "piece")
env = item("X-ray envelope large walk", "counted", "xray", "env_large", "piece")
tok = item("Token walk", "regular", "clinic", "", "packet of 100")
ayu = item("NK Ayushman pad", "counted", "lab", "", "piece")
bkg = item("Booking slip walk", "numbered", "lab", "lab_booking", "book")
unu = item("Only a print walk", "regular", "clinic", "", "piece")
bare = item("Never used walk", "regular", "clinic", "", "piece")
for _c, _ty in (("page_of", "INTEGER"), ("dup_of", "INTEGER"), ("challan_state", "TEXT"), ("challan_of", "INTEGER"), ("lane", "TEXT"),
                ("subgroup", "TEXT"), ("doc_kind", "TEXT"), ("stamp_no", "TEXT"), ("bill_no", "TEXT"), ("bill_date", "TEXT"), ("vendor", "TEXT")):
    if _c not in {r[1] for r in con.execute("PRAGMA table_info(bills)")}:
        con.execute("ALTER TABLE bills ADD COLUMN %s %s" % (_c, _ty))
bcols = {r[1] for r in con.execute("PRAGMA table_info(bills)")}
def paper(stamp, no, day, dk="challan", lane="clinic", sg="stationery", vendor="Variety Stationers", created=None):
    d = {"stamp_no": stamp, "bill_no": no, "bill_date": day, "lane": lane, "subgroup": sg, "doc_kind": dk, "status": "submitted",
         "created_at": created or (day + " 10:00:00"), "vendor": vendor}
    d = {k: v for k, v in d.items() if k in bcols}
    cur = con.execute("INSERT INTO bills(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values()))
    return cur.lastrowid, d.get("created_at", "")
lcols = {r[1] for r in con.execute("PRAGMA table_info(stationery_line)")}
def line(b, no, name, qty, iid, day, t, side="clinic", voided="", at=None, unit="piece"):
    d = {"bill_id": b[0], "bill_created_at": b[1], "line_no": no, "name": name, "qty": qty, "unit": unit, "rate": 12, "item_id": iid, "not_stock": 0,
         "day": day, "ts": t, "by_whom": "shavez", "at": at or now, "side": side, "voided_at": voided}
    d = {k: v for k, v in d.items() if k in lcols}
    return con.execute("INSERT INTO stationery_line(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values())).lastrowid
def count(iid, n, before, t, opening=0):
    con.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                (iid, n, before, (n - before) if before is not None else None, opening, _dt.datetime.fromtimestamp(t, IST).date().isoformat(), t, "manoj", now))
def recv(iid, q, t, note):
    con.execute("INSERT INTO stk_recv(item_id, qty, day, ts, note, by_whom, at, voided_at) VALUES(?,?,?,?,?,?,?,'')",
                (iid, q, _dt.datetime.fromtimestamp(t, IST).date().isoformat(), t, note, "manoj", now))
def stock(i):
    return ST.stock_book(con).get(i, {}).get("stock")

# ---- A1: an NK-side line on an NK Pathology challan, of an item kept at the lab; and one of a clinic item (never counted)
count(pad, 2500, 0, ts(20), opening=1)
PN = paper("B-9501", "3001", dd(10), lane="lab_purchase", sg="")
line(PN, 1, "Report pad", 500, pad, dd(10), ts(9), side="nk")
line(PN, 2, "Register", 7, reg, dd(10), ts(9), side="nk")
# ---- A3: a challan dated before a count, sorted after it
count(reg, 3, 0, ts(10), opening=1)
P3 = paper("B-9502", "3002", dd(12))
L3 = line(P3, 1, "Register", 5, reg, dd(12), ts(5))
# ---- A2: a statement's bill with a live line
PS = paper("B-9504", "SB-1", dd(15), dk="bill")
line(PS, 1, "Clear bag", 9, bag, dd(15), ts(15))
# ---- C13: the 12-12 shape -- an opening count, then a second count the same day
count(tok, 2, None, ts(14, 10), opening=1); count(tok, 2, 2, ts(14, 11))
# ---- the Ayushman pad (B-0235): its 26-Oct line voided when the paper went to the NK lane; the 07-Dec hand entry
PA = paper("B-0235", "2727", "2026-10-26", lane="lab_purchase", sg="")
LA = line(PA, 1, "NK Ayushman pad", 2000, ayu, "2026-11-06", noon("2026-11-06"), side="clinic", voided="2026-11-06 12:00:00")
recv(ayu, 1000, ts(19), "no challan yet")
# ---- C8: an item whose only record is a received-without-paper line
recv(unu, 1, ts(30), "walk")
# ---- A9: the booking slip's prints, the last challan line 2 books
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at) VALUES(?,?,?,?,?,?,?)", (bkg, 8401, 8800, dd(40), "", "manoj", dd(40) + " 10:00:00"))
PB2 = paper("B-9505", "3005", dd(3), lane="lab_purchase", sg="")
line(PB2, 1, "Booking slip", 2, bkg, dd(3), ts(3), side="nk", unit="book")
# ---- C7: an order made this afternoon; one challan sorted this morning, one after the order
stmt_cols = {r[1] for r in con.execute("PRAGMA table_info(stationery_stmt)")}
con.commit()
stmt_cols = {r[1] for r in con.execute("PRAGMA table_info(stationery_stmt)")}
if stmt_cols:
    con.execute("INSERT INTO stationery_stmt(supplier, ym, made_at, bill_id, bill_created_at) VALUES('variety', ?, ?, ?, ?)", (dd(15)[:7], now, PS[0], PS[1]))
con.execute("INSERT INTO stk_order(day, lines, text, by_whom, at) VALUES(?,?,?,?,?)",
            (dd(0), json.dumps([{"item_id": bag, "name": "Clear bag walk", "num": False, "text": "3", "qty": 3}]), "", "manoj", dd(0) + " 15:00:00"))
OID = one1("SELECT MAX(id) FROM stk_order")
PO1 = paper("B-9506", "3006", dd(0)); line(PO1, 1, "Clear bag", 3, bag, dd(0), ts(0, 10), at=dd(0) + " 10:00:00")
PO2 = paper("B-9507", "3007", dd(0)); line(PO2, 1, "Clear bag", 2, bag, dd(0), ts(0, 16), at=dd(0) + " 16:00:00")
# ---- C2: a set holding a counted item and a regular one
SET_KEY = list(ST.SET_WORD_S1215)[0]
con.execute("INSERT INTO stk_set(place, item_id, qty, by_whom, at) VALUES(?,?,?,?,?)", (SET_KEY, env, 10, "manoj", now))
con.execute("INSERT INTO stk_set(place, item_id, qty, by_whom, at) VALUES(?,?,?,?,?)", (SET_KEY, bag, 1, "manoj", now))
# ---- A4: a listed supplier's challan read as 'Token walk 100' (no unit)
setv(ST.SUPPLIERS_KEY, ST._skey("Variety Stationers")); setv(ST.FLOOR_KEY, dd(60))
PT = paper("B-9508", "3008", dd(1), created=dd(1) + " 10:00:00")
icols = {r[1] for r in con.execute("PRAGMA table_info(bill_items)")}
con.execute("INSERT INTO bill_items(bill_id, item_name, quantity, pack_size, rate) VALUES(?,?,?,?,?)", (PT[0], "Token walk", 100, "", 1))
con.commit()

# ================================================================== the installer's data step
copy_path = os.path.join(work, "before_data.db")
shutil.copy(db_path, copy_path)
if opt("--keep"):
    shutil.copy(db_path, opt("--keep"))                         # the rehearsal's made-up database (before the data step)
said = trial("D01 the data step runs", lambda: SC.data_step(db_path)) if SC else None
ok("D01 the data step says what it did", bool(said) and any("A3" in s for s in said), said)
said2 = trial("D02 again", lambda: SC.data_step(db_path)) if SC else None
ok("D02 the data step again writes nothing", bool(said2) and "already done" in said2[0], said2)
con.close(); con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row

# ================================================================== A1
ok("A1 an NK-side line of a lab item on an NK challan is in its stock (2,500 + 500)", stock(pad) == 3000, stock(pad))
ok("A1b an NK-side line of a clinic item is never in the clinic's stock", stock(reg) == 3, stock(reg))
# ================================================================== A3
ok("A3 a challan dated before the count and sorted after it is not counted on top (3, not 8)", stock(reg) == 3, stock(reg))
ok("A3b the line's clock is its own day's noon", abs((one1("SELECT ts FROM stationery_line WHERE id=?", (L3,)) or 0) - noon(dd(12))) < 1, one1("SELECT ts FROM stationery_line WHERE id=?", (L3,)))
L3b = line(P3, 2, "Register", 1, reg, dd(4), ts(0, 9)); con.commit()
ok("A3c a new line saved today for an older paper takes its day's noon (the trigger)", abs((one1("SELECT ts FROM stationery_line WHERE id=?", (L3b,)) or 0) - noon(dd(4))) < 1)
L3c = line(P3, 3, "Register", 1, reg, dd(0), ts(0, 9)); con.commit()
con.execute("UPDATE stationery_line SET day=? WHERE id=?", (dd(6), L3c)); con.commit()
ok("A3d a line's day set to the paper's date after the save moves its clock too", abs((one1("SELECT ts FROM stationery_line WHERE id=?", (L3c,)) or 0) - noon(dd(6))) < 1)
L3d = line(P3, 4, "Register", 1, reg, dd(0), ts(0, 9)); con.commit()
ok("A3e a line of today keeps its own moment", abs((one1("SELECT ts FROM stationery_line WHERE id=?", (L3d,)) or 0) - ts(0, 9)) < 1)
con.execute("DELETE FROM stationery_line WHERE id IN (?,?,?)", (L3b, L3c, L3d)); con.commit()
# ================================================================== A2
ok("A2 a supplier statement's bill is not in the stock", (stock(bag) or 0) == 5, stock(bag))
acc = trial("A2b account", lambda: ST.account_rows(con)) or []
ok("A2b nor in the account", not any(r.get("bid") == PS[0] for r in acc) and any(r.get("bid") == PO1[0] for r in acc), len(acc))
PB = paper("B-9503", "INV-77", dd(2), dk="bill"); con.commit()
bb = con.execute("SELECT * FROM bills WHERE id=?", (PB[0],)).fetchone()
msgs = trial("A2c save", lambda: ST.save_lines(con, bb, [{"no": 1, "name": "Clear bag", "qty": 4, "unit": "piece", "rate": 12, "item": str(bag), "side": "clinic"}], "shavez")) or []
con.commit()
ok("A2c a listed supplier's bill sorted into Stationery gets no stock lines, with the words", not one1("SELECT COUNT(*) FROM stationery_line WHERE bill_id=? AND voided_at=''", (PB[0],))
   and any("counted from the challans" in m for m in msgs), msgs)
bc = con.execute("SELECT * FROM bills WHERE id=?", (PO1[0],)).fetchone()
m2 = trial("A2d challan", lambda: ST.save_lines(con, bc, [{"no": 1, "name": "Clear bag", "qty": 3, "unit": "piece", "rate": 12, "item": str(bag), "side": "clinic"}], "shavez")) or []
con.rollback()
ok("A2d a challan of the same supplier is saved as before", any("unchanged" in m or "matched" in m for m in m2), m2)
# ================================================================== C2 / B10
def raises(fn, word):
    try:
        fn()
    except ValueError as e:
        return word in str(e)
    except Exception:                                        # noqa: BLE001
        return False
    return False
ok("C2 a counted item is never issued", raises(lambda: ST.issue(con, env, 5, "xray", "walk"), "counted every month")); con.rollback()
ok("C2b a numbered item is never issued", raises(lambda: ST.issue(con, bkg, 1, "lab", "walk"), "numbered book")); con.rollback()
okreg = trial("C2c", lambda: ST.issue(con, bag, 1, "reception", "walk")); con.rollback()
ok("C2c a regular item is issued as before", okreg is not None)
sets = trial("C2d sets", lambda: ST.s1215_sets(con)) or {}
sl = [l for s in sets.get("sets", []) if s.get("key") == SET_KEY for l in s.get("lines", [])]
ok("C2d the set's counted line is shown 'counted monthly, not issued' and is not issued", any(l.get("item_id") == env and not l.get("active") and "not issued" in l.get("name", "") for l in sl)
   and any(l.get("item_id") == bag and l.get("active") for l in sl), [(l.get("name"), l.get("active")) for l in sl])
ok("C2e the set editor offers regular items only", sets.get("regular") is not None and not any(r["id"] in (env, bkg, pad) for r in sets.get("regular", []))
   and any(r["id"] == bag for r in sets.get("regular", [])))
# ================================================================== C8
ok("C8 an item with only a no-paper receipt is 'used' (no Delete)", trial("C8", lambda: ST.item_used(con, unu)) is True)
ok("C8b an item with nothing is not used", trial("C8b", lambda: ST.item_used(con, bare)) is False)
# ================================================================== C13
def counts_today(i):
    return con.execute("SELECT counted, opening FROM stationery_count WHERE item_id=? AND day=?", (i, dd(0))).fetchall()
from flask import g as _g
WHO["u"] = U["owner"]
with A.app.test_request_context("/"):
    _g.user = U["owner"]
    trial("C13 count", lambda: (ST.count(con, {bag: 4}), con.commit(), ST.count(con, {bag: 6}), con.commit()))
ct = counts_today(bag)
ok("C13 a second count the same day replaces the first", len(ct) == 1 and ct[0][0] == 6, [tuple(x) for x in ct])
with A.app.test_request_context("/"):
    _g.user = U["manager"]
    trial("C13b save_count", lambda: (SJ.save_count(con, {bag: 7}, {}), con.commit()))
ct = counts_today(bag)
ok("C13b Sukhveer's count the same day replaces it too", len(ct) == 1 and ct[0][0] == 7, [tuple(x) for x in ct])
tk = con.execute("SELECT counted, opening FROM stationery_count WHERE item_id=?", (tok,)).fetchall()
ok("C13c the 12-12 pair already there is one count now (the opening kept)", len(tk) == 1 and tk[0][1] == 1 and tk[0][0] == 2, [tuple(x) for x in tk])
# ================================================================== C6
def dup_set():
    con.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES(?,?,?,?,?,?)", (SET_KEY, "2031-01", dd(0), "[]", "walk", now))
    con.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES(?,?,?,?,?,?)", (SET_KEY, "2031-01", dd(0), "[]", "walk", now))
try:
    dup_set(); twice = True
except sqlite3.IntegrityError:
    twice = False
con.rollback()
ok("C6 one live set issue per place and month (the second refused)", not twice)
# ================================================================== C7 / A9
o = dict(con.execute("SELECT * FROM stk_order WHERE id=?", (OID,)).fetchone())
st7 = trial("C7", lambda: ST._s1357_order_state(con, o)) or []
ok("C7 an order counts only what was sorted after it was made (2 came, 1 left)", len(st7) == 1 and st7[0]["came"] == 2 and st7[0]["left"] == 1, st7)
kept = trial("C7b kept", lambda: ST.s1215_kept(con)) or []
ok("C7b the kept orders' list says the same", any(k["id"] == OID and k["lines"][0]["came"] == 2 for k in kept), kept)
with A.app.test_request_context("/"):
    _g.user = U["owner"]
    rows = trial("A9", lambda: ST.s1215_order_rows(con)) or []
sug = [r.get("sug") for r in rows if r.get("id") == bkg]
ok("A9 a numbered item's suggestion is the last challan's books x the book's size", sug == ["8801–9000"], sug)
# ================================================================== A4
ts_ = trial("A4", lambda: ST.to_sort(con)) or []
tl = [l for p in ts_ if p["b"]["id"] == PT[0] for l in p["lines"]]
ok("A4 an item kept in packets is pre-filled with the unit read from the paper (so the packet check asks)", tl and tl[0].get("unit") == "" and tl[0].get("name") == "Token walk", tl)
_vf = A.app.view_functions.get("s674_sort_save")
_mods = {getattr(_vf, "__module__", ""), getattr(getattr(_vf, "__wrapped__", None), "__module__", "")}
ok("A4b the sort save is S1642's (the check reaches the staff login)", "stk_counts" in _mods, _mods)
# ================================================================== the Ayushman pad
ok("Y1 the Ayushman pad: the 26-Oct challan's 2,000 and the 07-Dec 1,000 (3,000)", stock(ayu) == 3000, stock(ayu))
ya = con.execute("SELECT side, day, voided_at FROM stationery_line WHERE id=?", (LA,)).fetchone()
ok("Y1b its line is an NK line dated 26-Oct, not voided", ya and ya[0] == "nk" and ya[1] == "2026-10-26" and ya[2] == "", tuple(ya) if ya else None)
# ================================================================== the pages (owner and Shavez)
for k, path in (("owner", "/stationery"), ("owner", "/stationery/diya"), ("owner", "/stationery/sets"), ("owner", "/stationery/order"),
                ("owner", "/stationery/history/%d" % pad), ("manager", "/stationery/diya"), ("manager", "/stationery/sort")):
    code, html = page(k, path)
    ok("P %s %s answers 200, no Traceback" % (k, path), code in (200, 302) and "Traceback" not in html, code)
code, html = page("owner", "/stationery/history/%d" % ayu)
ok("P2 the Ayushman pad's history shows 3,000", code == 200 and '"final":3000' in html.replace(" ", ""), html[:200])
# ================================================================== the undo (on a copy)
ucopy = os.path.join(work, "undo.db"); con.commit(); shutil.copy(db_path, ucopy)
uu = trial("U1 undo", lambda: SC.undo_step(ucopy)) if SC else None
u = sqlite3.connect(ucopy)
ok("U1 the undo drops the triggers and the guard", uu and not u.execute("SELECT 1 FROM sqlite_master WHERE name LIKE 's1642_%'").fetchone(), uu)
ok("U2 the undo puts the line's clock, the Ayushman line and the double count back",
   abs((u.execute("SELECT ts FROM stationery_line WHERE id=?", (L3,)).fetchone()[0]) - ts(5)) < 1
   and u.execute("SELECT voided_at FROM stationery_line WHERE id=?", (LA,)).fetchone()[0] != ""
   and u.execute("SELECT COUNT(*) FROM stationery_count WHERE item_id=?", (tok,)).fetchone()[0] == 2)
u.close()
fails = len([1 for r in R if not r[0]])
print("FAILS %d of %d" % (fails, len(R)))
shutil.rmtree(work, ignore_errors=True)
