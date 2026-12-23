#!/usr/bin/env python3
"""walk_s1586.py -- S1586_OT_COUNT_SHELVES walk on a made-up root.
    python3 -B walk_s1586.py --live <the app folder> [--files <folder with asset_register.py and ot_library_link.py>] --mode kit|control
The real app on a fresh made-up database (the OT store seeds itself) and a made-up master list (a few items); no live data read or
written. Prints 'FAILS <n> of <m>'."""
import json, os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1586_")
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
class _Z:
    def fetchone(self): return (-1,)
    def fetchall(self): return []
def q(*a):
    try:
        return con.execute(*a)
    except sqlite3.Error:
        return _Z()
def setv(k, v):
    con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (k, v)); con.commit()
def item(name):
    r = q("SELECT * FROM ots_item WHERE name=?", (name,)).fetchone()
    return dict(r) if (r and not isinstance(r, tuple)) else {}
def ncase():
    return q("SELECT COUNT(*) FROM ots_case").fetchone()[0]
M = sys.modules.get("ot_count")
ok("mounted", M is not None and getattr(M, "MOUNTED", False))
sw = sys.modules.get("switches")
ok("switch ots.count1 on the Switches card, OFF when absent", sw is not None and any(x[0] == "ots.count1" and x[4] == "off" for x in getattr(sw, "REGISTRY", [])))
setv("ots.on", "on")
def pdata(k, path="/ot/store/count"):
    t = get(k, path).get_data(as_text=True)
    m = re.search(r'<script id=ocdata type="application/json">(.*?)</script>', t, re.S)
    return t, (json.loads(m.group(1)) if m else None)
t, d = pdata("owner")
ok("owner: the one-time count page", d is not None and "स्टोर गिनती — एक बार" in t)
secs = {s["key"]: s for s in (d or {}).get("secs", [])}
names = {k: [r["n"] for r in s["rows"]] for k, s in secs.items()}
imp = [r[0] for r in q("SELECT name FROM ots_item WHERE cat='इम्प्लांट और K-wire' AND active=1").fetchall()]
ok("four sections: sutures, injections, the injection box, OT items", list(secs) == ["sut", "inj", "box", "ot"])
ok("implants and K-wires left out", imp and not any(n in sum(names.values(), []) for n in imp), len(imp))
ok("sutures in their own section", any("Vicryl" in n or "Ethilon" in n or "Chromic" in n for n in names.get("sut", [])) and not any("Vicryl" in n for n in names.get("ot", [])))
ok("injections section holds Avil, not the box", "AVIL INJ" in names.get("inj", []) and not any("(box)" in n for n in names.get("inj", [])))
nbox = q("SELECT COUNT(*) FROM ots_item WHERE active=1 AND cat='Injection बॉक्स'").fetchone()[0]
boxn = set(r[0] for r in q("SELECT name FROM ots_item WHERE active=1 AND cat='Injection बॉक्स'").fetchall())
ok("the injection box its own section, every box line and nothing else", nbox > 0 and set(names.get("box", [])) == boxn and len(names.get("box", [])) == nbox, (nbox, len(names.get("box", []))))
ok("OT items hold the syringes", "SYRINGE 3ML" in names.get("ot", []))
allrows = sum(names.values(), [])
nall = q("SELECT COUNT(*) FROM ots_item WHERE active=1 AND COALESCE(cat,'')<>'इम्प्लांट और K-wire'").fetchone()[0]
ok("every other store line is on the page once", len(allrows) == nall and len(set(r["id"] for s in secs.values() for r in s["rows"])) == nall, (len(allrows), nall))
tm, dm = pdata("manager")
ok("manager, switch off: the old shelf count", dm is None and "पिछली बार" in tm)
setv("ots.count1", "on")
ok("manager, switch on: the one-time page", pdata("manager")[1] is not None)
aid = item("AVIL INJ").get("id") or 0
def one(k, body):
    WHO["u"] = U[k]; r = c.post("/ot/store/count/one", data=json.dumps(body), content_type="application/json"); return r.status_code, (r.get_json() or {})
nm0 = q("SELECT COUNT(*) FROM ots_move WHERE item_id=? AND ref='first count'", (aid,)).fetchone()[0]
st, j = one("manager", {"id": aid, "q": "7", "exp": "03/27"})
x = item("AVIL INJ")
ok("a count and expiry typed: saved", st == 200 and j.get("ok") and x.get("qty") == 7 and x.get("expiry") == "2027-03" and j.get("done") is True, (st, j))
ok("the move written as 'first count'", q("SELECT COUNT(*) FROM ots_move WHERE item_id=? AND ref='first count'", (aid,)).fetchone()[0] == nm0 + 1)
ok("data: the drawing (3 shelves x left / middle / right) and the two fixed places", bool(d.get("rows")) and [r_[0] for r_ in d["rows"]] == ["T", "M", "L"] and [c_[0] for c_ in d["cols"]] == ["L", "M", "R"] and set(d.get("fixed", {})) == {"sut", "box"} and "shelves" not in d)
sut = (secs.get("sut", {}).get("rows") or [{"id": 0}])[0]
con.execute("UPDATE ots_item SET place=NULL, cell=NULL WHERE id=?", (sut["id"],)); con.commit()
st, j = one("manager", {"id": sut["id"], "q": "4"})
ok("a suture counted goes to the suture box by itself", st == 200 and j.get("p") == "sbox" and "टाँके का बॉक्स" in j.get("w", ""), j)
bx = (secs.get("box", {}).get("rows") or [{"id": 0}])[0]
con.execute("UPDATE ots_item SET place=NULL, cell=NULL WHERE id=?", (bx["id"],)); con.commit()
st, j = one("manager", {"id": bx["id"], "q": "2"})
ok("an injection-box line counted goes to the injection box", st == 200 and j.get("p") == "box" and j.get("c") == "B", j)
o_ = [r_ for r_ in secs.get("ot", {}).get("rows", []) if r_["n"] == "IV SET"]
if o_:
    con.execute("UPDATE ots_item SET place=NULL, cell=NULL WHERE id=?", (o_[0]["id"],)); con.commit()
    st, j = one("manager", {"id": o_[0]["id"], "q": "3"})
    ok("an OT item counted keeps no place until tapped", st == 200 and j.get("p") == "", j)
else:
    ok("IV SET in OT items", False)
ok("the suture box named in English on his page", "Suture box" in get("owner", "/ot/store/admin").get_data(as_text=True))
st, j = one("manager", {"id": aid, "exp": "13/27"})
ok("a wrong expiry refused", st == 400 and item("AVIL INJ").get("expiry") == "2027-03")
st, j = one("manager", {"id": aid, "q": "5"})
ok("a count alone keeps the expiry", st == 200 and item("AVIL INJ").get("qty") == 5 and item("AVIL INJ").get("expiry") == "2027-03")
st, j = one("manager", {"id": aid, "shelf": "main:M-T"})
x = item("AVIL INJ")
ok("the drawing's cell: steel almirah, shelf 1, middle", st == 200 and x.get("place") == "main" and x.get("cell") == "M-T" and "बीच ऊपर" in j.get("w", ""), j)
st, j = one("manager", {"id": aid, "shelf": "main:Z9"})
ok("a shelf that is not there refused", st == 400 and item("AVIL INJ").get("cell") == "M-T")
t2, d2 = pdata("manager", "/ot/store/count?step=2")
r2 = [r for s in d2["secs"] for r in s["rows"] if r["id"] == aid] if d2 else []
ok("step 2: the shelved line carries its place", d2 and d2.get("step") == 2 and r2 and r2[0]["p"] == "main")
st, j = one("manager", {"id": aid, "shelf": ""})
ok("a shelf taken off again", st == 200 and item("AVIL INJ").get("place") is None)
one("manager", {"id": aid, "shelf": "box:B"})
ok("the injection box as a place", item("AVIL INJ").get("place") == "box" and item("AVIL INJ").get("cell") == "B")
sid = item("SYRINGE 3ML").get("id") or 0
con.execute("UPDATE ots_item SET expiry='2026-01' WHERE id=?", (sid,)); con.commit()
st, j = one("manager", {"id": sid, "q": "0", "exp": ""})
ok("counted 0 with no expiry: the old expiry cleared", st == 200 and item("SYRINGE 3ML").get("qty") == 0 and item("SYRINGE 3ML").get("expiry") is None)
iid = q("SELECT id FROM ots_item WHERE cat='इम्प्लांट और K-wire' AND active=1").fetchone()[0]
qb = q("SELECT qty FROM ots_item WHERE id=?", (iid,)).fetchone()[0]
st, j = one("manager", {"id": iid, "q": "3"})
ok("an implant line refused", st == 400 and q("SELECT qty FROM ots_item WHERE id=?", (iid,)).fetchone()[0] == qb)
st, j = one("manager", {"name": "Inj box test 1", "sec": "box"})
ok("a new line in the box section: the box's category", st == 200 and item("Inj box test 1").get("cat") == "Injection बॉक्स")
st, j = one("manager", {"name": "Vicryl 9999 test", "sec": "sut"})
nw = item("Vicryl 9999 test")
ok("a new line in a section: its category", st == 200 and nw.get("cat") == "टाँके" and nw.get("qty") is None)
st, j = one("reception", {"id": aid, "q": "1"})
ok("a login not on the OT list 403", st == 403)
setv("ots.count1", "off")
st, j = one("manager", {"id": aid, "q": "1"})
ok("switch off: the manager's save 403, nothing changed", st == 403 and item("AVIL INJ").get("qty") == 5)
st, j = one("owner", {"id": aid, "q": "4"})
ok("the owner saves with the switch off", st == 200 and item("AVIL INJ").get("qty") == 4)
b = get("owner", "/ot/store/admin").get_data(as_text=True)
ok("his OT page shows the new place in English", "Injection box" in b or "shelf" in b)
cols = {x[1] for x in con.execute("PRAGMA table_info(ots_item)")}
if "lib_item_id" in cols:
    con.execute("UPDATE ots_item SET lib_item_id='i9006', lib_how='his' WHERE id=?", (sid,)); con.commit()
    j = get("owner", "/ot/store/api/counts").get_json() or {}
    ok("a merged master item: the store line follows it", item("SYRINGE 3ML").get("lib_item_id") == "i9001" and any(x["item_id"] == "i9001" and "SYRINGE 3ML" in x["lines"] for x in j.get("items", [])), item("SYRINGE 3ML").get("lib_item_id"))
else:
    ok("S1577 present (lib_item_id)", False)
ok("the old save door still answers", get("owner", "/ot/store/count/save").status_code in (405, 400))
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
