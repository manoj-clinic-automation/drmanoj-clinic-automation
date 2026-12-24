#!/usr/bin/env python3
"""walk_s1596.py -- S1596_OT_COUNT_EXPIRIES walk on a made-up root.
    python3 -B walk_s1596.py --live <the app folder> --files <folder with asset_register.py and ot_count.py> [--mode kit]
The real app on a fresh made-up database (the OT store seeds itself) and a made-up master list; no live data read or written.
Prints 'FAILS <n> of <m>'. The live ot_count.py (the control) must go red: it has no split by expiry."""
import json, os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1596_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if MODE == "kit":
    for f in ("asset_register.py", "ot_count.py"):
        shutil.copy(os.path.join(FILES, f), os.path.join(APP, f))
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
def q(*a):
    try:
        return con.execute(*a)
    except sqlite3.Error:
        return None
def one1(sql, args=()):
    r = q(sql, args)
    r = r.fetchone() if r is not None else None
    return r[0] if r is not None else None
def setv(k, v):
    con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v)); con.commit()
def item(name):
    r = q("SELECT * FROM ots_item WHERE name=?", (name,))
    r = r.fetchone() if r is not None else None
    return dict(r) if r else {}
def lots(iid):
    r = q("SELECT qty, expiry FROM ots_lot WHERE item_id=? ORDER BY expiry IS NULL, expiry", (iid,))
    return [tuple(x) for x in r.fetchall()] if r is not None else None
def pdata(k, path="/ot/store/count"):
    t = get(k, path).get_data(as_text=True)
    m = re.search(r'<script id=ocdata type="application/json">(.*?)</script>', t, re.S)
    return t, (json.loads(m.group(1)) if m else None)
def prow(d, iid):
    for s in (d or {}).get("secs", []):
        for r in s["rows"]:
            if r["id"] == iid:
                return r
    return {}
def one(k, body):
    WHO["u"] = U[k]; r = c.post("/ot/store/count/one", data=json.dumps(body), content_type="application/json"); return r.status_code, (r.get_json() or {})
def door(lib):
    j = get("owner", "/ot/store/api/counts").get_json() or {}
    for x in j.get("items", []):
        if x.get("item_id") == lib:
            return x
    return {}
M = sys.modules.get("ot_count")
ok("mounted", M is not None and getattr(M, "MOUNTED", False))
ok("the table ots_lot made at mount", one1("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='ots_lot'") == 1)
setv("ots.on", "on"); setv("ots.count1", "on")
t, d = pdata("manager")
aid = item("AVIL INJ").get("id") or 0
con.execute("UPDATE ots_item SET lib_item_id='i9001', lib_how='his' WHERE id=?", (aid,)); con.commit()
ok("the page: the split's limit and every line's split ('l')", d is not None and d.get("lotmax") == 8 and all("l" in r for s in d["secs"] for r in s["rows"]))
ok("the page: the words for a second expiry", "दूसरी expiry" in t)
nm0 = one1("SELECT COUNT(*) FROM ots_move WHERE item_id=? AND ref='first count'", (aid,)) or 0
st, j = one("manager", {"id": aid, "lots": [{"q": "3", "e": "09/27"}, {"q": "2", "e": "03/27"}]})
x = item("AVIL INJ")
ok("five pieces as 3 of 09/27 + 2 of 03/27: the line holds 5", st == 200 and j.get("ok") and x.get("qty") == 5, (st, j))
ok("... its expiry the nearest (03/27)", x.get("expiry") == "2027-03", x.get("expiry"))
ok("... the split kept, nearest first", lots(aid) == [(2, "2027-03"), (3, "2027-09")], lots(aid))
ok("... the answer carries the split", j.get("l") == [[2, "03/27"], [3, "09/27"]] and j.get("done") is True, j.get("l"))
ok("... one 'first count' move, of the total", one1("SELECT COUNT(*) FROM ots_move WHERE item_id=? AND ref='first count'", (aid,)) == nm0 + 1 and one1("SELECT new_qty FROM ots_move WHERE item_id=? ORDER BY id DESC LIMIT 1", (aid,)) in (5, None))
dx = door("i9001")
ok("the counts door: nearest_expiry 2027-03 and have 5 (the parent's contract)", dx.get("nearest_expiry") == "2027-03" and dx.get("have") == 5, dx)
ok("the counts door keeps its field names", set(dx) >= {"item_id", "name", "unit", "have", "nearest_expiry", "places", "lines"}, sorted(dx))
_t, d2 = pdata("manager")
ok("the page shows the split again", prow(d2, aid).get("l") == [[2, "03/27"], [3, "09/27"]], prow(d2, aid).get("l"))
st, j = one("manager", {"id": aid, "lots": [{"q": "1", "e": "03/27"}, {"q": "4", "e": "03/27"}]})
ok("the same expiry twice: added into one", st == 200 and item("AVIL INJ").get("qty") == 5 and lots(aid) == [(5, "2027-03")], lots(aid))
st, j = one("manager", {"id": aid, "lots": [{"q": "1", "e": "01/24"}, {"q": "4", "e": "06/28"}]})
ok("an expired piece beside good ones: the nearest is the expired one", st == 200 and item("AVIL INJ").get("expiry") == "2024-01" and door("i9001").get("nearest_expiry") == "2024-01")
st, j = one("manager", {"id": aid, "lots": [{"q": "2", "e": ""}, {"q": "3", "e": "05/27"}]})
ok("a part with no expiry beside a dated part: total 5, nearest 05/27", st == 200 and item("AVIL INJ").get("qty") == 5 and item("AVIL INJ").get("expiry") == "2027-05" and lots(aid) == [(3, "2027-05"), (2, None)], lots(aid))
before = (item("AVIL INJ").get("qty"), item("AVIL INJ").get("expiry"), lots(aid))
st, j = one("manager", {"id": aid, "lots": [{"q": "", "e": "03/27"}, {"q": "3", "e": "05/27"}]})
ok("an expiry without its count refused, nothing changed", st == 400 and (item("AVIL INJ").get("qty"), item("AVIL INJ").get("expiry"), lots(aid)) == before, (st, j))
st, j = one("manager", {"id": aid, "lots": [{"q": "1", "e": "13/27"}, {"q": "3", "e": "05/27"}]})
ok("a wrong expiry in the split refused", st == 400 and lots(aid) == before[2])
st, j = one("manager", {"id": aid, "lots": [{"q": "1", "e": "0%d/27" % (i % 9 + 1)} for i in range(9)]})
ok("more than 8 parts refused", st == 400 and lots(aid) == before[2])
st, j = one("manager", {"id": aid, "lots": [{"q": "x", "e": "03/27"}, {"q": "3", "e": "05/27"}]})
ok("letters for a count refused", st == 400)
st, j = one("manager", {"id": aid, "lots": [{"q": "2", "e": "03/27"}, {"q": "3", "e": "09/27"}]})
st, j = one("manager", {"id": aid, "exp": "02/27"})
ok("the expiry alone typed the old way: a split of two is kept", st == 200 and len(lots(aid) or []) == 2)
st, j = one("manager", {"id": aid, "q": "6", "exp": "04/27"})
ok("the one-expiry way after a split: one part, the line 6 of 04/27", st == 200 and item("AVIL INJ").get("qty") == 6 and lots(aid) == [(6, "2027-04")] and j.get("l") == [[6, "04/27"]], (lots(aid), j.get("l")))
st, j = one("manager", {"id": aid, "lots": [{"q": "2", "e": "03/27"}, {"q": "3", "e": "09/27"}]})
con.execute("UPDATE ots_item SET qty=4 WHERE id=?", (aid,)); con.commit()
ok("a use after the count: the split no longer shown (it would not add up)", prow(pdata("manager")[1], aid).get("l") == [])
st, j = one("manager", {"id": aid, "lots": [{"q": "0", "e": "03/27"}]})
ok("counted 0: the line 0, no expiry, no parts", st == 200 and item("AVIL INJ").get("qty") == 0 and item("AVIL INJ").get("expiry") is None and lots(aid) == [])
sut = (([s for s in d["secs"] if s["key"] == "sut"] or [{"rows": [{"id": 0}]}])[0]["rows"] or [{"id": 0}])[0]["id"]
con.execute("UPDATE ots_item SET place=NULL, cell=NULL WHERE id=?", (sut,)); con.commit()
st, j = one("manager", {"id": sut, "lots": [{"q": "2", "e": "03/27"}, {"q": "1", "e": "08/28"}]})
ok("a suture counted with a split goes to the suture box by itself", st == 200 and j.get("p") == "sbox" and j.get("q") == 3, j)
sid = item("SYRINGE 3ML").get("id") or 0
st, j = one("manager", {"id": sid, "q": "7", "exp": "03/27"})
ok("the one-expiry way as before: 7 of 03/27, one part", st == 200 and item("SYRINGE 3ML").get("qty") == 7 and item("SYRINGE 3ML").get("expiry") == "2027-03" and lots(sid) == [(7, "2027-03")])
st, j = one("manager", {"id": sid, "q": "5"})
ok("a count alone keeps the expiry, the part follows", st == 200 and item("SYRINGE 3ML").get("expiry") == "2027-03" and lots(sid) == [(5, "2027-03")])
iid = one1("SELECT id FROM ots_item WHERE cat='इम्प्लांट और K-wire' AND active=1")
st, j = one("manager", {"id": iid, "lots": [{"q": "2", "e": "03/27"}]})
ok("an implant line refused with a split too", st == 400 and lots(iid) == [])
st, j = one("reception", {"id": aid, "lots": [{"q": "2", "e": "03/27"}]})
ok("a login not on the OT list 403", st == 403)
setv("ots.count1", "off")
st, j = one("manager", {"id": aid, "lots": [{"q": "2", "e": "03/27"}]})
ok("switch off: the manager's split 403, nothing changed", st == 403 and item("AVIL INJ").get("qty") == 0)
st, j = one("owner", {"id": aid, "lots": [{"q": "2", "e": "03/27"}, {"q": "1", "e": "04/27"}]})
ok("the owner saves a split with the switch off", st == 200 and item("AVIL INJ").get("qty") == 3)
ok("the old save door still answers", get("owner", "/ot/store/count/save").status_code in (405, 400))
ok("his OT page still opens", get("owner", "/ot/store/admin").status_code == 200)
if opt("--dump"):
    open(opt("--dump"), "w", encoding="utf-8").write(get("owner", "/ot/store/count").get_data(as_text=True))
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
