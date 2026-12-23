#!/usr/bin/env python3
"""walk_s1577.py -- S1577_OT_STORE_LIBRARY walk on a made-up root.
    python3 -B walk_s1577.py --live <the app folder> [--files <folder with asset_register.py and ot_library_link.py>] --mode kit|control
The real app on a fresh made-up database (the OT store seeds itself) and a made-up master list (a few items); no live data read or
written. Prints 'FAILS <n> of <m>'."""
import os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1577_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if MODE == "kit":
    for f in ("asset_register.py", "ot_library_link.py"):
        shutil.copy(os.path.join(FILES, f), os.path.join(APP, f))
elif os.path.exists(os.path.join(APP, "ot_library_link.py")):
    os.remove(os.path.join(APP, "ot_library_link.py"))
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
L.execute("INSERT INTO otl_change VALUES(3, 'x', 'x', 'x', '[]')"); L.commit(); L.close()
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=os.path.join(work, "n1"), FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"),
                  SPINE_DB_FOR_SCANS=os.path.join(work, "n3"), OTHERDOC_ALL_OFF=os.path.join(work, "ALL_OFF"), OTS_LIBRARY_DB=lib_db)
os.chdir(APP); sys.path.insert(0, APP)
import asset_register as A                                   # noqa: E402
import ot_store as _ots                                      # noqa: E402,F401
R = []
def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)) if (extra and not cond) else ""))
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "manager": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1},
     "reception": {"id": 3, "username": "bhati", "display_name": "Bhati", "role": "reception", "active": 1}}
WHO = {"u": None}
A.current_user = lambda: WHO["u"]
c = A.app.test_client()
def get(k, path):
    WHO["u"] = U[k]; return c.get(path)
def post(k, path, **kw):
    WHO["u"] = U[k]; return c.post(path, **kw)
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
M = sys.modules.get("ot_library_link")
class _Z:
    def fetchone(self): return (-1,)
    def fetchall(self): return []
def q(*a):
    try:
        return con.execute(*a)
    except sqlite3.Error:
        return _Z()
ok("mounted", M is not None and getattr(M, "MOUNTED", False))
r = get("owner", "/ot/store/admin/library"); b = r.get_data(as_text=True)
ok("owner: the master-list page 200", r.status_code == 200, r.status_code)
cols = {x[1] for x in q("PRAGMA table_info(ots_item)")}
ok("four columns on ots_item", {"lib_item_id", "lib_how", "lib_at", "lib_by"} <= cols, cols)
def item(name):
    r = q("SELECT * FROM ots_item WHERE name=?", (name,)).fetchone()
    return dict(r) if r else {}
ok("'AVIL INJ' linked to Avil by the same name", item("AVIL INJ") and item("AVIL INJ").get("lib_item_id") == "i9001" and item("AVIL INJ").get("lib_how") == "auto")
ok("'Avil (box)' linked to Avil too", item("Avil (box)") and item("Avil (box)").get("lib_item_id") == "i9001")
ok("'SYRINGE 3ML' linked by the same name", item("SYRINGE 3ML") and item("SYRINGE 3ML").get("lib_item_id") == "i9002")
ok("'BUTRUM INJ' not linked by itself (names differ: 2 mg)", item("BUTRUM INJ") and not item("BUTRUM INJ").get("lib_how"))
ok("its closest is named, not chosen, with 'Use it'", re.search(r'name="link_%d" data-v="" data-und=1></select><div class=c77>Closest: <b>Butrum 2 mg</b> <button[^>]*value=\'i9003\'' % (item("BUTRUM INJ").get("id") or 0), b) is not None)
ok("'Ethilon 3328 (3)' is not offered Ethilon 3336 (different numbers)", re.search(r'name="link_%d" data-v="none" data-und=1></select></td>' % (item("Ethilon 3328 (3)").get("id") or 0), b) is not None)
ok("'SYRINGE 10ML' (no master item) set to 'not in the list' on the page", re.search(r'name="link_%d" data-v="none" data-und=1>' % (item("SYRINGE 10ML").get("id") or 0), b) is not None)
ok("'TRAMAZAK INJ' waits (never guessed)", not item("TRAMAZAK INJ").get("lib_how"))
ok("implants and K-wires: not in the master list, by their group",
   q("SELECT COUNT(*) FROM ots_item WHERE cat='इम्प्लांट और K-wire' AND lib_how='none'").fetchone()[0] >= 26)
ok("an inactive master item is never linked or offered", "i9006" not in b and not q("SELECT 1 FROM ots_item WHERE lib_item_id='i9006'").fetchone())
ok("the page offers each item once in its one hidden list", b.count('<option value="i9001">') == 1)
bid = item("BUTRUM INJ").get("id"); tid = item("TRAMAZAK INJ").get("id"); aid = item("AVIL INJ").get("id")
r = post("owner", "/ot/store/admin/library", data={"link_%d" % bid: "i9003", "link_%d" % tid: "none", "link_%d" % aid: "i9001", "link_999999": "i9001"})
ok("Save: redirect", r.status_code == 302, r.status_code)
ok("Butrum linked by him", item("BUTRUM INJ").get("lib_item_id") == "i9003" and item("BUTRUM INJ").get("lib_how") == "his")
ok("Tramazak 'not in the list' by him", item("TRAMAZAK INJ").get("lib_item_id") is None and item("TRAMAZAK INJ").get("lib_how") == "his")
ok("an unchanged line left as it was ('auto')", item("AVIL INJ").get("lib_how") == "auto")
ok("who and when recorded", item("BUTRUM INJ").get("lib_by") == "Dr Manoj" and item("BUTRUM INJ").get("lib_at"))
r = post("owner", "/ot/store/admin/library", data={"link_%d" % bid: "i0000-not-a-thing"})
ok("an unknown master id is refused, nothing changed", item("BUTRUM INJ").get("lib_item_id") == "i9003")
xid = item("Avil (box)").get("id") or 0
post("owner", "/ot/store/admin/library", data={"link_%d" % xid: "none"})
get("owner", "/ot/store/admin/library")
ok("his 'not in the list' for an auto line stays after the page reloads", item("Avil (box)").get("lib_how") == "his" and item("Avil (box)").get("lib_item_id") is None)
post("owner", "/ot/store/admin/library", data={"link_%d" % xid: "i9001"})
ok("his choices are never moved by the system", item("BUTRUM INJ").get("lib_how") == "his" and item("TRAMAZAK INJ").get("lib_how") == "his")
ok("manager: the master-list page 403", get("manager", "/ot/store/admin/library").status_code == 403)
q("UPDATE ots_item SET qty=4 WHERE name='AVIL INJ'"); q("UPDATE ots_item SET qty=2, expiry='2027-03' WHERE name='Avil (box)'"); con.commit()
r = get("owner", "/ot/store/api/counts"); j = r.get_json() or {}
av = [x for x in j.get("items", []) if x["item_id"] == "i9001"]
ok("counts door: owner 200", r.status_code == 200, r.status_code)
ok("Avil = both store lines added (4 + 2), its nearest expiry", av and av[0]["have"] == 6 and av[0]["nearest_expiry"] == "2027-03" and len(av[0]["lines"]) == 2, av)
ok("implants and the lines not in the list come under 'own'", any(x["cat"] == "इम्प्लांट और K-wire" for x in j.get("own", [])) and any(x["name"] == "TRAMAZAK INJ" for x in j.get("own", [])))
ok("counts door: manager 200", get("manager", "/ot/store/api/counts").status_code == 200)
ok("counts door: a staff login 403", get("reception", "/ot/store/api/counts").status_code == 403)
WHO["u"] = None
ok("counts door: nobody signed in 401", c.get("/ot/store/api/counts").status_code == 401)
r = get("owner", "/ot/store/admin"); b = r.get_data(as_text=True)
ok("his OT store page: the master-list card", r.status_code == 200 and "id=s1577card" in b and "to check" in b)
ok("the manager's OT store page: no card", "s1577card" not in get("manager", "/ot/store/admin").get_data(as_text=True))
before = q("SELECT COUNT(*) FROM ots_item WHERE lib_how IS NOT NULL").fetchone()[0]
if M is not None:
    M.LIB_DB = os.path.join(work, "fin", "missing.db")
r = get("owner", "/ot/store/admin/library")
ok("master list unreadable: the page says so", r.status_code == 200 and "cannot be read" in r.get_data(as_text=True))
ok("master list unreadable: Save refused", post("owner", "/ot/store/admin/library", data={"link_%d" % bid: "none"}).status_code == 503)
ok("master list unreadable: nothing changed", q("SELECT COUNT(*) FROM ots_item WHERE lib_how IS NOT NULL").fetchone()[0] == before and item("BUTRUM INJ").get("lib_item_id") == "i9003")
ok("the library file was never written", os.path.exists(lib_db) and sqlite3.connect(lib_db).execute("SELECT COUNT(*) FROM otl_item").fetchone()[0] == 8)
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
