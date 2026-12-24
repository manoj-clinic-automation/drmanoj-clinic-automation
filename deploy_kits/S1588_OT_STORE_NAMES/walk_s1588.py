#!/usr/bin/env python3
"""walk_s1588.py -- S1588_OT_STORE_NAMES walk on a made-up root.
    python3 -B walk_s1588.py --live <the app folder> [--files <folder with asset_register.py and ot_library_link.py>] --mode kit|control
The real app on a fresh made-up database (the OT store seeds itself) and a made-up master list (a few items); no live data read or
written. Prints 'FAILS <n> of <m>'."""
import os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
KD = os.path.dirname(os.path.abspath(__file__))
FILES = os.path.abspath(FILES or KD)
work = tempfile.mkdtemp(prefix="walk_s1588_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))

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
MAPF = os.path.join(KD, "names_s1588.tsv")
for ln_ in open(MAPF, encoding="utf-8"):
    p_ = ln_.rstrip("\n").split("\t")
    if not ln_.startswith("#") and len(p_) == 4 and p_[3]:
        L.execute("INSERT OR IGNORE INTO otl_item(id, name, unit, kind, active) VALUES(?,?,'','medicine',1)", (p_[3], "master " + p_[3]))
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
import subprocess
R = []
def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)) if (extra and not cond) else ""))
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1}}
A.current_user = lambda: U["owner"]
c = A.app.test_client()
c.get("/ot/store/admin/library")            # S1577 adds its columns and links the word-for-word ones
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
def name(i):
    r = con.execute("SELECT name FROM ots_item WHERE id=?", (i,)).fetchone(); return r[0] if r else None
def link(i):
    r = con.execute("SELECT lib_item_id, lib_how FROM ots_item WHERE id=?", (i,)).fetchone(); return tuple(r) if r else None
MAP = [ln.rstrip("\n").split("\t") for ln in open(MAPF, encoding="utf-8") if ln.strip() and not ln.startswith("#")]
ok("the map's old names are this store's names (the seed)", all(name(int(p[0])) == p[1] for p in MAP), [p for p in MAP if name(int(p[0])) != p[1]][:3])
snap = {r["id"]: tuple(r) for r in con.execute("SELECT id, name, lib_item_id, lib_how, lib_at, lib_by, updated_at, updated_by FROM ots_item")}
con.execute("UPDATE ots_item SET name='Neurof 20 ml (by hand)' WHERE id=5")
con.execute("UPDATE ots_item SET lib_how='his', lib_item_id=NULL WHERE id=35")
con.commit()
snap = {r["id"]: tuple(r) for r in con.execute("SELECT id, name, lib_item_id, lib_how, lib_at, lib_by, updated_at, updated_by FROM ots_item")}
S = os.path.join(FILES, "s1588_names.py")
BK = os.path.join(work, "backup.json")
def run(*a):
    p = subprocess.run([sys.executable, "-B", S] + list(a), capture_output=True, text=True); return p.returncode, p.stdout + p.stderr
rc, out = run("dry", db_path, lib_db, MAPF)
ok("dry run: a plan, nothing written", rc == 0 and "PLAN" in out and {r["id"]: tuple(r) for r in con.execute("SELECT id, name, lib_item_id, lib_how, lib_at, lib_by, updated_at, updated_by FROM ots_item")} == snap, out[-300:])
ok("dry run: the line changed by hand is skipped", "SKIP 5 " in out)
rc, out = run("apply", db_path, lib_db, MAPF, BK)
ok("apply", rc == 0 and "APPLIED" in out, out[-300:])
ok("BITADINE SCARVE -> Betadine scrub, linked to the master's Betadine scrub", name(22) == "Betadine scrub" and link(22) == ("i0048", "auto"))
ok("CLING DROPE -> Cling drape", name(81) == "Cling drape" and link(81)[0] == "i0061")
ok("EPIDURAL CATHETAR -> Epidural catheter, not linked", name(45) == "Epidural catheter" and link(45)[0] is None)
ok("CATH 18 / 20 / 22 -> IV cannula, all three to one master item", [name(i) for i in (62, 63, 64)] == ["IV cannula 18", "IV cannula 20", "IV cannula 22"] and all(link(i)[0] == "i0040" for i in (62, 63, 64)))
ok("his own choice kept: renamed, his link untouched", name(35) == "Betadine scrub 500 ml" and link(35) == (None, "his"))
ok("the line changed by hand left as it is", name(5) == "Neurof 20 ml (by hand)")
ok("an implant line untouched", all(snap[r[0]] == tuple(r) for r in con.execute("SELECT id, name, lib_item_id, lib_how, lib_at, lib_by, updated_at, updated_by FROM ots_item WHERE cat='इम्प्लांट और K-wire'")))
ok("no word of five letters or more left in capitals where the map renames", not any(w_.isalpha() and w_.isupper() and len(w_) >= 5 for p in MAP if int(p[0]) != 5 for w_ in re.split(r"[^A-Za-z]+", name(int(p[0])) or "")))
rc, out = run("apply", db_path, lib_db, MAPF, BK)
ok("a second apply refused (the backup is there)", rc != 0 and "already there" in out)
rc, out = run("dry", db_path, lib_db, MAPF)
ok("after apply the plan is empty but for the skipped line", "PLAN 0 rows" in out, out[-200:])
rc, out = run("undo", db_path, BK)
now_ = {r["id"]: tuple(r) for r in con.execute("SELECT id, name, lib_item_id, lib_how, lib_at, lib_by, updated_at, updated_by FROM ots_item")}
ok("undo: every row exactly as before", rc == 0 and now_ == snap, [k for k in snap if now_.get(k) != snap[k]][:5])
os.remove(BK)
rc, out = run("apply", db_path, os.path.join(work, "fin", "missing.db"), MAPF, BK)
ok("master list unreadable: nothing done", rc != 0 and not os.path.exists(BK) and {r["id"]: tuple(r) for r in con.execute("SELECT id, name, lib_item_id, lib_how, lib_at, lib_by, updated_at, updated_by FROM ots_item")} == snap)
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
