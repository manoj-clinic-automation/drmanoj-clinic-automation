#!/usr/bin/env python3
"""walk_s1592.py -- S1592_OT_LINK_AUTO walk on a made-up root.
    python3 -B walk_s1592.py --live <the app folder> [--files <folder with asset_register.py and ot_library_link.py>] --mode kit|control
The real app on a fresh made-up database (the OT store seeds itself) and a made-up master list (a few items); no live data read or
written. Prints 'FAILS <n> of <m>'."""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1592_")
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
OL = sys.modules.get("ot_library_link")
ok("mounted (S1592)", M is not None and getattr(M, "VERSION", "") == "S1592" and OL is not None)
sid = item("SYRINGE 3ML").get("id") or 0
avl = item("AVIL INJ").get("id") or 0
kit = item("TRAMAZAK INJ").get("id") or 0
con.execute("UPDATE ots_item SET lib_item_id=NULL, lib_how=NULL WHERE id IN (?,?,?)", (sid, avl, kit)); con.commit()
L2 = sqlite3.connect(lib_db)
L2.execute("CREATE TABLE IF NOT EXISTS otl_store_link(ots_key TEXT PRIMARY KEY, item_id TEXT, at TEXT, by_whom TEXT)")
L2.execute("INSERT INTO otl_item(id, name, unit, kind, active) VALUES('i9101', 'Tramadol injection (made-up)', '', 'medicine', 1)")
L2.execute("INSERT INTO otl_store_link(ots_key, item_id) VALUES(?, 'i9101')", ("ots:%d" % kit,))
L2.execute("INSERT INTO otl_store_link(ots_key, item_id) VALUES(?, 'i9006')", ("ots:%d" % avl,))
L2.commit(); L2.close()
j = get("manager", "/ot/store/api/counts").get_json() or {}
x = item("TRAMAZAK INJ")
ok("the parent's word (otl_store_link) links the line, with no page opened", x.get("lib_item_id") == "i9101" and x.get("lib_how") == "auto", (x.get("lib_item_id"), x.get("lib_how")))
ok("a store link to an inactive master item is not taken", item("AVIL INJ").get("lib_item_id") in (None, "i9001"), item("AVIL INJ").get("lib_item_id"))
ok("the name rule (S1577) runs on the counts door too: SYRINGE 3ML linked again", item("SYRINGE 3ML").get("lib_item_id") == "i9002")
ok("the counts door answers with the new link", any(i_["item_id"] == "i9101" for i_ in j.get("items", [])))
con.execute("UPDATE ots_item SET lib_how='his', lib_item_id=NULL WHERE id=?", (kit,)); con.commit()
get("manager", "/ot/store/api/counts")
ok("his own choice is never moved by the parent's word", item("TRAMAZAK INJ").get("lib_how") == "his" and item("TRAMAZAK INJ").get("lib_item_id") is None)
L3 = sqlite3.connect(lib_db); L3.execute("DROP TABLE otl_store_link"); L3.commit(); L3.close()
ok("without the parent's table: the counts door still answers", (get("manager", "/ot/store/api/counts").get_json() or {}).get("ok") is True)
FA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", FILES)) if not os.path.isabs(FILES) else FILES
FA = FA if os.path.exists(os.path.join(FA, "s1589_names.py")) else os.path.dirname(os.path.abspath(__file__))
S = os.path.join(FA, "s1589_names.py"); OPS = os.path.join(FA, "ops_s1592.tsv"); BK = os.path.join(work, "b92.json")
con.execute("UPDATE ots_item SET name='Epidural catheter' WHERE name='EPIDURAL CATHETAR'"); con.execute("UPDATE ots_item SET name='Epidural mini pack' WHERE name='EPIDURAL MINI PACK'"); con.commit()
p = subprocess.run([sys.executable, "-B", S, "apply", db_path, lib_db, OPS, BK], capture_output=True, text=True)
e45 = con.execute("SELECT name, active FROM ots_item WHERE id=45").fetchone(); e47 = con.execute("SELECT active FROM ots_item WHERE id=47").fetchone()
ok("Epidural mini pack folded into Epidural catheter (mini pack)", "APPLIED 2" in p.stdout and tuple(e45) == ("Epidural catheter (mini pack)", 1) and e47[0] == 0, p.stdout[-200:] + p.stderr[-200:])
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
