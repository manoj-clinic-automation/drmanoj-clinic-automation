#!/usr/bin/env python3
"""walk_s1630.py -- S1630_STATIONERY_BOOKING_READ walk on a made-up root.
    python3 -B walk_s1630.py --live <the app folder> --files <folder with stationery.py and stk_numbers.py>
The real app on a fresh made-up database; a made-up Variety challan with two numbered lines sorted to NK. No live data read or
written. Prints 'FAILS <n> of <m>'. The live stationery.py (the control) must go red: nothing asks for the numbers."""
import json, os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1630_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if MODE == "kit":
    for f in ("stationery.py", "stk_numbers.py"):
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
def save(k, body):
    WHO["u"] = U[k]; r = c.post("/stationery/numbers/save", data=json.dumps(body), content_type="application/json"); return r.status_code, (r.get_json(silent=True) or {})
def page(k, path):
    WHO["u"] = U[k]; r = c.get(path); return r.status_code, r.get_data(as_text=True)
def card_rows(t):
    m = re.search(r"<div id=s1625>(.*?)</div><script>", t, re.S)
    return re.findall(r'<div class=s1625r data-line="(\d+)">(.*?)<div class=s1625x>', m.group(1), re.S) if m else []
def vals(t, line):
    for l_, body in card_rows(t):
        if int(l_) == line:
            return re.findall(r'value="([^"]*)"', body)
    return None
ST = sys.modules.get("stationery")
SN = sys.modules.get("stk_numbers")
ok("stationery mounted, stk_numbers mounted (S1630)", ST is not None and SN is not None and getattr(SN, "MOUNTED", False) and SN.VERSION == "S1630")
ok("the table stk_numfor made at mount", one1("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='stk_numfor'") == 1)
now = "2026-12-25 12:00:00"
def item(name, kind, place, src):
    cur = con.execute("INSERT INTO stationery_item(name, unit, active, made_by, made_at) VALUES(?, 'book', 1, 'walk', ?)", (name, now))
    con.execute("INSERT OR REPLACE INTO stk_meta(item_id, kind, place, src) VALUES(?,?,?,?)", (cur.lastrowid, kind, place, src))
    return cur.lastrowid
rcp = item("Receipt book NK walk", "numbered", "lab", "nk_receipt")
bkg = item("Booking slip walk", "numbered", "lab", "lab_booking")
reg = item("A4 ream walk", "regular", "clinic", "")
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 10301, 10500, '2026-12-13', 'walk', ?)", (rcp, now))
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 8401, 8600, '2026-12-13', 'walk', ?)", (bkg, now))
for _c, _ty in (("page_of", "INTEGER"), ("dup_of", "INTEGER"), ("challan_state", "TEXT"), ("challan_of", "INTEGER"), ("lane", "TEXT"),
                ("subgroup", "TEXT"), ("doc_kind", "TEXT"), ("stamp_no", "TEXT"), ("bill_no", "TEXT"), ("bill_date", "TEXT"), ("vendor", "TEXT")):
    if _c not in {r[1] for r in con.execute("PRAGMA table_info(bills)")}:      # the live bills table holds these (the desk's own columns)
        con.execute("ALTER TABLE bills ADD COLUMN %s %s" % (_c, _ty))
bcols = {r[1] for r in con.execute("PRAGMA table_info(bills)")}
def paper(stamp, no, day, status="submitted", dk="challan", lane="clinic", sg="stationery"):
    d = {"stamp_no": stamp, "bill_no": no, "bill_date": day, "lane": lane, "subgroup": sg, "doc_kind": dk, "status": status,
         "created_at": day + " 10:00:00", "vendor": "Variety Stationers"}
    d = {k: v for k, v in d.items() if k in bcols}
    cur = con.execute("INSERT INTO bills(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values()))
    return cur.lastrowid, d.get("created_at", "")
lcols = {r[1] for r in con.execute("PRAGMA table_info(stationery_line)")}
def line(b, no, name, qty, iid, day, side="nk", voided=""):
    d = {"bill_id": b[0], "bill_created_at": b[1], "line_no": no, "name": name, "qty": qty, "unit": "book", "item_id": iid, "not_stock": 0,
         "day": day, "ts": 1.0e9 + no, "by_whom": "walk", "at": now, "side": side, "voided_at": voided}
    d = {k: v for k, v in d.items() if k in lcols}
    return con.execute("INSERT INTO stationery_line(%s) VALUES(%s)" % (", ".join(d), ", ".join("?" * len(d))), list(d.values())).lastrowid
P1 = paper("B-9484", "2990", "2026-12-25")
L1 = line(P1, 1, "Booking slip", 2, bkg, "2026-12-25")
L2 = line(P1, 2, "Receipt book", 10, rcp, "2026-12-25")
L3 = line(P1, 3, "A4", 5, reg, "2026-12-25", side="clinic")
P0 = paper("B-9001", "2100", "2026-12-10")
L0 = line(P0, 1, "Receipt book", 3, rcp, "2026-12-10")
PX = paper("B-9002", "2101", "2026-12-20", status="rejected")
LX = line(PX, 1, "Receipt book", 4, rcp, "2026-12-20")
LV = line(P1, 4, "Booking slip", 1, bkg, "2026-12-25", voided="2026-12-25 12:30:00")
con.commit()
st, t = page("owner", "/stationery")
rows = card_rows(t)
ids = sorted(int(x) for x, _ in rows)
ok("owner's Stationery page: the card with the two numbered lines of the challan", st == 200 and "id=s1625" in t and ids == sorted([L1, L2]), (st, ids))
ok("... in English, with the challan number and NK", "Numbers to enter" in t and "challan 2990" in t and "for NK" in t)
ok("... not the regular line, the voided line, the paper set aside or the line before the start day", not set(ids) & {L3, LV, LX, L0})
ok("booking slip suggested 8601–8800 (2 books of 100)", vals(t, L1) == ["8601", "8800"], vals(t, L1))
ok("receipt book suggested 10501–11500 (10 books of 100)", vals(t, L2) == ["10501", "11500"], vals(t, L2))
ok("the card stands inside main, at its top", re.search(r"<main[^>]*><style>#s1625", t) is not None)
st, j = save("reception", {"line": L2, "how": "print", "from": "10501", "to": "11500"})
ok("a login that may not sort: 403, nothing saved", st == 403 and one1("SELECT COUNT(*) FROM stk_numfor") == 0)
st, t2 = page("manager", "/stationery/diya")
ok("Shavez with the desk off: no card", "id=s1625" not in t2)
setv("desk.on", "on")
st, t2 = page("manager", "/stationery/diya")
ok("Shavez with the desk on: the card on Stationery diya, in Devanagari", "id=s1625" in t2 and "नंबर लिखने हैं" in t2 and "NK के लिए" in t2, st)
st, t3 = page("manager", "/stationery/sort")
ok("... and on the Stationery sort page", "id=s1625" in t3)
st, j = save("manager", {"line": L2, "how": "print", "from": "11500", "to": "10501"})
ok("the last below the first: refused", st == 400 and one1("SELECT COUNT(*) FROM stk_numfor") == 0)
st, j = save("manager", {"line": L2, "how": "print", "from": "10401", "to": "11400"})
ok("a range over an existing print: refused, nothing saved", st == 400 and "10301" in (j.get("error") or "") and one1("SELECT COUNT(*) FROM stk_print WHERE item_id=?", (rcp,)) == 1, j)
st, j = save("manager", {"line": L2, "how": "print", "from": "10501", "to": "11500"})
pr = con.execute("SELECT * FROM stk_print WHERE item_id=? AND from_no=10501", (rcp,)).fetchone()
ok("Shavez saves 10501–11500: the print made", st == 200 and j.get("ok") and pr is not None and pr["to_no"] == 11500, (st, j))
ok("... on the paper's day, its note naming the challan, by him", pr is not None and pr["day"] == "2026-12-25" and pr["note"] == "challan 2990 · B-9484" and pr["by_whom"] == "Shavez", dict(pr) if pr else None)
ok("... the line closed with its print", one1("SELECT how FROM stk_numfor WHERE line_id=? AND print_id=?", (L2, pr["id"] if pr else -1)) == "print")
st, j = save("manager", {"line": L2, "how": "print", "from": "11501", "to": "11600"})
ok("the same line again: 409, no second print", st == 409 and one1("SELECT COUNT(*) FROM stk_print WHERE item_id=?", (rcp,)) == 2)
st, t = page("owner", "/stationery")
ok("the card now holds one line", [int(x) for x, _ in card_rows(t)] == [L1])
setv(ST.ONE_SWITCH_S1371, "on")
st, t = page("owner", "/stationery")
i_ = t.find("var D=") + 6; dep = 0; k_ = i_
for k_ in range(i_, len(t)):
    if t[k_] == "{": dep += 1
    elif t[k_] == "}":
        dep -= 1
        if not dep:
            break
try:
    D = json.loads(t[i_:k_ + 1])
except Exception:
    D = {}
nr = {r["name"]: r for r in D.get("num", [])}
ok("the one page: the NK receipt book now says printed up to 11,500", "printed up to 11,500" in (nr.get("Receipt book NK walk") or {}).get("sub", ""), (nr.get("Receipt book NK walk") or {}).get("sub"))
ok("S1629: the count shows the books that last came: 10 books (25-12)", (nr.get("Receipt book NK walk") or {}).get("stock_text") == "10 books (25-12)" and "number in use not read yet" in (nr.get("Receipt book NK walk") or {}).get("sub", ""), nr.get("Receipt book NK walk"))
ok("S1629: no challan tied yet: its newest print, 2 books (13-12)", (nr.get("Booking slip walk") or {}).get("stock_text") == "2 books (13-12)", nr.get("Booking slip walk"))
ok("... the booking slip says printed up to 8,600", "printed up to 8,600" in (nr.get("Booking slip walk") or {}).get("sub", ""))
ok("... the one page carries the card too", "id=s1625" in t)
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 8601, 8800, '2026-12-25', 'Dr Manoj', ?)", (bkg, now)); con.commit()
hp = one1("SELECT id FROM stk_print WHERE item_id=? AND from_no=8601", (bkg,))
st, t = page("owner", "/stationery")
ok("a print he typed by hand that day: offered as 'This is it'", ('data-print="%d"' % hp) in t and "Already entered" in t)
ok("... and the suggestion moves past it", vals(t, L1) == ["8801", "9000"], vals(t, L1))
st, j = save("owner", {"line": L1, "how": "link", "print": hp})
ok("'This is it': the line closed with his print, no new print", st == 200 and one1("SELECT how FROM stk_numfor WHERE line_id=?", (L1,)) == "link" and one1("SELECT COUNT(*) FROM stk_print WHERE item_id=?", (bkg,)) == 2)
st, t = page("owner", "/stationery")
ok("nothing waits: no card", "id=s1625" not in t)
P2 = paper("B-9500", "3001", "2026-12-26")
L4 = line(P2, 1, "Receipt book", 2, rcp, "2026-12-26")
L5 = line(P2, 2, "Receipt book", 3, rcp, "2026-12-26")
rcl = item("Receipt book Clinic walk", "numbered", "clinic", "")
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 1, 100, '2026-12-13', 'walk', ?)", (rcl, now))
L6 = line(P2, 3, "Receipt book clinic", 1, rcl, "2026-12-26", side="clinic")
P3 = paper("B-9484N", "2991", "2026-12-26", lane="lab_purchase", sg="")
L7 = line(P3, 1, "Booking slip", 2, bkg, "2026-12-26")
P4 = paper("B-9485N", "2992", "2026-12-26", status="rejected", lane="lab_purchase", sg="")
L8 = line(P4, 1, "Booking slip", 1, bkg, "2026-12-26")
con.commit()
st, t = page("owner", "/stationery")
if opt("--dump"):
    open(opt("--dump"), "w", encoding="utf-8").write(t)
ok("S1626: an all-NK paper (moved to the NK Pathology lane) asks too: booking slip 8801–9000", vals(t, L7) == ["8801", "9000"], vals(t, L7))
ok("S1626: ... but not one set aside on that lane", L8 not in [int(x) for x, _ in card_rows(t)])
ok("a numbered line sorted to the Clinic asks too: 101–200", vals(t, L6) == ["101", "200"], vals(t, L6))
ok("two lines of one item: the second follows the first", vals(t, L4) == ["11501", "11700"] and vals(t, L5) == ["11701", "12000"], (vals(t, L4), vals(t, L5)))
st, j = save("owner", {"line": L5, "how": "none"})
ok("'No numbers on these': the line closed, no print", st == 200 and one1("SELECT how FROM stk_numfor WHERE line_id=?", (L5,)) == "none" and one1("SELECT print_id FROM stk_numfor WHERE line_id=?", (L5,)) is None)
setv("stationery.numfor_since", "2026-12-01")
st, t = page("owner", "/stationery")
ok("the start day is a setting: an earlier line comes in when it is moved back", L0 in [int(x) for x, _ in card_rows(t)])
lk = SN.look(db_path) if SN else []
ok("the installer's read-only look sees the same lines", sorted(p["line"] for p in lk) == sorted([L0, L4, L6, L7]), [p["line"] for p in lk])
r2 = item("Receipt book NK2 walk", "numbered", "lab", "nk_receipt")
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 10301, 10500, '2026-12-13', 'the owner list', ?)", (r2, now))
P5 = paper("B-9600", "3100", "2026-12-27")
L9 = line(P5, 1, "Receipt book", 10, r2, "2026-12-27")
con.commit()
st, t = page("owner", "/stationery")
ok("S1628: the card offers '+ another range'", "+ another range (a book skipped in the numbering)" in t and 'data-want="1000"' in t)
st, j = save("owner", {"line": L9, "how": "print", "ranges": [{"from": "10301", "to": "10800"}, {"from": "10751", "to": "11400"}]})
ok("S1628: two ranges that overlap each other: refused", st == 400 and one1("SELECT COUNT(*) FROM stk_print WHERE item_id=?", (r2,)) == 1, (st, j))
st, j = save("owner", {"line": L9, "how": "print", "ranges": [{"from": "10401", "to": "10800"}]})
ok("S1628: a range that cuts into a print already entered: refused", st == 400 and "10301" in (j.get("error") or ""), j)
st, j = save("owner", {"line": L9, "how": "print", "ranges": [{"from": "10301", "to": "10800"}, {"from": "10901", "to": "11400"}, {"from": "", "to": ""}]})
got = [tuple(r) for r in con.execute("SELECT from_no, to_no FROM stk_print WHERE item_id=? AND voided_at='' ORDER BY from_no", (r2,))]
ok("S1628: 10301-10800 + 10901-11400 (one book skipped): saved", st == 200 and j.get("ok"), (st, j))
ok("S1628: ... the print of 13-Dec taken as part, only the new parts made", got == [(10301, 10500), (10501, 10800), (10901, 11400)], got)
ok("S1628: ... the answer says so and counts 1,000 numbers = 10 books", "already entered" in (j.get("text") or "") and "1,000 numbers = 10 books" in (j.get("text") or ""), j.get("text"))
ok("S1628: ... every print tied to the line (2 new, 1 taken)", sorted(one1("SELECT group_concat(how) FROM stk_numfor_part WHERE line_id=?", (L9,)).split(",") if one1("SELECT group_concat(how) FROM stk_numfor_part WHERE line_id=?", (L9,)) else []) == ["new", "new", "taken"])
ok("S1628: ... the line closed", one1("SELECT how FROM stk_numfor WHERE line_id=?", (L9,)) == "print" and L9 not in [int(x) for x, _ in card_rows(page("owner", "/stationery")[1])])
r3 = item("Receipt book NK3 walk", "numbered", "lab", "nk_receipt")
con.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, by_whom, at) VALUES(?, 5101, 5200, '2026-12-13', 'the owner list', ?)", (r3, now))
P7 = paper("B-9602", "3102", "2026-12-27")
L11 = line(P7, 1, "Receipt book", 3, r3, "2026-12-27")
con.commit()
st, j = save("owner", {"line": L11, "how": "print", "ranges": [{"from": "5001", "to": "5300"}]})
got3 = [tuple(r) for r in con.execute("SELECT from_no, to_no FROM stk_print WHERE item_id=? AND voided_at='' ORDER BY from_no", (r3,))]
ok("S1628: a print inside the range: the parts before and after it made", st == 200 and got3 == [(5001, 5100), (5101, 5200), (5201, 5300)], (st, got3))
def dnum():
    tt = page("owner", "/stationery")[1]; a_ = tt.find("var D=") + 6; dd = 0; b_ = a_
    for b_ in range(a_, len(tt)):
        if tt[b_] == "{": dd += 1
        elif tt[b_] == "}":
            dd -= 1
            if not dd:
                break
    try:
        return {r["name"]: r for r in json.loads(tt[a_:b_ + 1]).get("num", [])}
    except Exception:
        return {}
n2 = dnum().get("Receipt book NK2 walk") or {}
ok("S1629: after the two ranges, 10 books (27-12): the taken print counted with the new parts", n2.get("stock_text") == "10 books (27-12)", n2)
ok("S1629: a row whose number in use IS read keeps its books left (OPD-type rows untouched)", all(r.get("stock_text") != "—" or "printed up to" not in r.get("sub", "") for r in dnum().values()))
P6 = paper("B-9601", "3101", "2026-12-27")
L10 = line(P6, 1, "Booking slip", 1, bkg, "2026-12-27")
con.commit()
st, j = save("owner", {"line": L10, "how": "print", "ranges": [{"from": "8601", "to": "9100"}]})
ok("S1628: a range over a print already tied to another challan: refused", st == 400 and "8601" in (j.get("error") or ""), j)
st, j = save("owner", {"line": L10, "how": "print", "ranges": [{"from": str(9000 + k * 10), "to": str(9005 + k * 10)} for k in range(7)]})
ok("S1628: more than six ranges: refused", st == 400)
import datetime as _dt
_td = _dt.date.today()
LB = sqlite3.connect(os.path.join(work, "lab.db"))
LB.executescript("""CREATE TABLE lab_sample (id INTEGER PRIMARY KEY, machine TEXT, day TEXT NOT NULL, series TEXT, lab_no TEXT, kind TEXT, slip_no TEXT,
  book TEXT, ipd_no TEXT, receipt_no TEXT, cancelled_at TEXT);
CREATE TABLE lab_collect (id INTEGER PRIMARY KEY, kind TEXT, day TEXT NOT NULL, slip_no TEXT, state TEXT NOT NULL, cancelled_at TEXT);
CREATE TABLE lab_slip_cancel (slip_no TEXT PRIMARY KEY, who TEXT, at TEXT, note TEXT);
CREATE TABLE lab_book (id INTEGER PRIMARY KEY, first_no INTEGER NOT NULL, last_no INTEGER NOT NULL, family TEXT, since TEXT, who TEXT, at TEXT);""")
LB.execute("INSERT INTO lab_sample(day, slip_no, kind) VALUES(?, '8450', 'lab')", ((_td - _dt.timedelta(days=5)).isoformat(),))
LB.execute("INSERT INTO lab_sample(day, slip_no, kind) VALUES(?, '8452.0', 'lab')", ((_td - _dt.timedelta(days=40)).isoformat(),))
LB.execute("INSERT INTO lab_sample(day, slip_no, kind, cancelled_at) VALUES(?, '8790', 'lab', 'x')", (_td.isoformat(),))
LB.execute("INSERT INTO lab_sample(day, slip_no, kind) VALUES(?, '7750', 'dth_opd')", (_td.isoformat(),))
LB.execute("INSERT INTO lab_collect(day, slip_no, state) VALUES(?, '8705', 'cancelled')", (_td.isoformat(),))
LB.execute("INSERT INTO lab_slip_cancel(slip_no) VALUES('8520')")
LB.execute("INSERT INTO lab_book(first_no, last_no, family) VALUES(8601, 8700, 'a doctor')")
LB.commit(); LB.close()
nb = dnum().get("Booking slip walk") or {}
ok("S1630: the booking slip's books left read from NK's records: 1 book", nb.get("stock_text") == "1 book", nb)
ok("S1630: ... 3 out (one used, one with a cancelled slip, one registered to a doctor), No. 8520 last used, 1 in 30 days",
   "3 books with the doctors and desks" in nb.get("sub", "") and "No. 8520 last used" in nb.get("sub", "") and "1 used in 30 days" in nb.get("sub", ""), nb.get("sub"))
ok("S1630: ... a cancelled sample, a cancelled collection and another family's slip do not count", "8790" not in nb.get("sub", "") and "7750" not in nb.get("sub", ""))
ok("S1630: the NK receipt book (no reader) keeps 'books that last came'", (dnum().get("Receipt book NK walk") or {}).get("stock_text") == "10 books (25-12)")
os.environ["LAB_DB_FOR_STK"] = os.path.join(work, "no_such.db")
ok("S1630: lab.db not readable: the booking slip falls back to the books that last came", (dnum().get("Booking slip walk") or {}).get("stock_text", "").endswith("(25-12)"), dnum().get("Booking slip walk"))
os.environ["LAB_DB_FOR_STK"] = os.path.join(work, "lab.db")
st, j = save("owner", {"line": L4, "how": "print", "from": "abc", "to": "11700"})
ok("letters refused", st == 400)
for k, pth in (("owner", "/stationery"), ("owner", "/stationery/diya"), ("manager", "/stationery/diya"), ("owner", "/stationery/sort"), ("owner", "/stationery/order")):
    st, t = page(k, pth)
    ok("%s %s opens, no Traceback" % (k, pth), st == 200 and "Traceback" not in t, st)
_is = post("owner", "/stationery/issue/save", data=json.dumps({"place": "lab", "lines": [{"item_id": reg, "qty": 1}]}), content_type="application/json").status_code
ok("the issue save door still answers (no 500)", _is < 500, _is)
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
