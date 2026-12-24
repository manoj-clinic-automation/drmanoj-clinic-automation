#!/usr/bin/env python3
"""walk_s1589.py -- S1589_OT_STORE_NAMES2 walk on a made-up root.
    python3 -B walk_s1589.py --live <the app folder> [--files <folder with asset_register.py and ot_library_link.py>] --mode kit|control
The real app on a fresh made-up database (the OT store seeds itself) and a made-up master list (a few items); no live data read or
written. Prints 'FAILS <n> of <m>'."""
import os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
KD = os.path.dirname(os.path.abspath(__file__))
FILES = os.path.abspath(FILES or KD)
work = tempfile.mkdtemp(prefix="walk_s1589_")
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
MAPF = os.path.join(KD, "names_s1588.tsv") if os.path.exists(os.path.join(KD, "names_s1588.tsv")) else "/root/deploy/repo/deploy_kits/S1588_OT_STORE_NAMES/names_s1588.tsv"
OPSF = os.path.join(KD, "ops_s1589.tsv")
S88 = os.path.join(os.path.dirname(MAPF), "s1588_names.py")
for ln_ in list(open(MAPF, encoding="utf-8")) + [("\t".join(["x", "x", "x", p_.split("\t")[4]])) for p_ in open(OPSF, encoding="utf-8") if not p_.startswith("#") and p_.split("\t")[4]]:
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
def allrows():
    return {r["id"]: tuple(r) for r in con.execute("SELECT id, name, active, lib_item_id, lib_how, updated_by FROM ots_item")}
BK8 = os.path.join(work, "b88.json")
p = subprocess.run([sys.executable, "-B", S88, "apply", db_path, lib_db, MAPF, BK8], capture_output=True, text=True)
ok("S1588 applied first (the live state)", "APPLIED" in p.stdout, p.stdout[-200:] + p.stderr[-200:])
kid = con.execute("SELECT id FROM ots_kit WHERE active=1 ORDER BY id").fetchone()[0]
con.execute("INSERT INTO ots_kit_item(kit_id, name, item_id, qty) VALUES(?, 'Betadine', 21, 1)", (kid,))
con.execute("UPDATE ots_item SET lib_how='his', lib_item_id=NULL WHERE id=54"); con.commit()
snap = allrows()
nkit = con.execute("SELECT id, item_id FROM ots_kit_item").fetchall()
S = os.path.join(FILES, "s1589_names.py")
BK = os.path.join(work, "b89.json")
def run(*a):
    p = subprocess.run([sys.executable, "-B", S] + list(a), capture_output=True, text=True); return p.returncode, p.stdout + p.stderr
rc, out = run("dry", db_path, lib_db, OPSF)
ok("dry: a plan, nothing written", rc == 0 and "PLAN 23" in out and allrows() == snap, out[-300:])
rc, out = run("apply", db_path, lib_db, OPSF, BK)
ok("apply", rc == 0 and "APPLIED 23" in out, out[-300:])
ok("Primacort 100 mg, linked", name(8) == "Primacort 100 mg" and link(8) == ("i0028", "auto"))
ok("Neurof (propofol) linked to the master's propofol", name(5) == "Neurof (propofol) 20 ml" and link(5)[0] == "i0025")
ok("Medzole and Mikarol: midazolam 5 ml, one master item", name(12) == "Medzole (midazolam) 5 ml" and link(12)[0] == "i0023" and link(17)[0] == "i0023")
ok("Nickcin and Mikka Bee: amikacin, one master item; Kitapill: ketamine", name(14) == "Nickcin (amikacin) 500 mg" and link(14)[0] == "i0012" and link(15)[0] == "i0012" and name(16) == "Kitapill (ketamine) vial" and link(16)[0] is None)
ok("Raninz alone now, ranitidine", name(19) == "Raninz (ranitidine) 2 ml" and link(19)[0] == "i0010")
pt = con.execute("SELECT id, cat, lib_item_id, active FROM ots_item WHERE name='Patopan (pantoprazole) injection'").fetchall()
ok("Patopan its own line: Raninz's category, pantoprazole", len(pt) == 1 and pt[0][1] == con.execute("SELECT cat FROM ots_item WHERE id=19").fetchone()[0] and pt[0][2] == "i0009" and pt[0][3] == 1)
g7 = con.execute("SELECT cat FROM ots_item WHERE name='Gloves ortho No.7.5' AND active=1").fetchall()
ok("Gloves ortho No.7 and No.7.5", name(46) == "Gloves ortho No.7" and link(46)[0] == "i0059" and len(g7) == 1 and g7[0][0] == con.execute("SELECT cat FROM ots_item WHERE id=46").fetchone()[0])
act = lambda i: con.execute("SELECT active FROM ots_item WHERE id=?", (i,)).fetchone()[0]
ok("the doubles switched off: Betadine, scrub, distilled water, Chromic 4259", [act(i) for i in (21, 22, 32, 100)] == [0, 0, 0, 0] and [act(i) for i in (34, 35, 33, 93)] == [1, 1, 1, 1])
ok("Betadine lotion 100 ml, scrub 50 ml, distilled water 5 ml ampoule", name(34) == "Betadine lotion 100 ml" and name(35) == "Betadine scrub 50 ml" and name(33) == "Distilled water 5 ml ampoule")
ok("a kit line on a folded double now points at the kept line", con.execute("SELECT COUNT(*) FROM ots_kit_item WHERE item_id=21").fetchone()[0] == 0 and con.execute("SELECT COUNT(*) FROM ots_kit_item WHERE item_id=34 AND name='Betadine'").fetchone()[0] == 1)
ok("his own choice kept: Canofix renamed, his link untouched", name(54) == "Canofix (cannula fixator)" and link(54) == (None, "his"))
rc, out = run("apply", db_path, lib_db, OPSF, BK)
ok("a second apply refused", rc != 0 and "already there" in out)
rc, out = run("dry", db_path, lib_db, OPSF)
ok("after apply the plan is empty", "PLAN 0" in out, out[-200:])
rc, out = run("undo", db_path, BK)
back = allrows()
ok("undo: every row as before, the two added switched off, the kit line back", rc == 0 and all(back[k] == snap[k] for k in snap) and all(back[k][2] == 0 for k in set(back) - set(snap)) and con.execute("SELECT id, item_id FROM ots_kit_item").fetchall() == nkit, out[-200:])
os.remove(BK)
con.execute("UPDATE ots_item SET name='Zole 40 (by hand)' WHERE id=9"); con.commit()
rc, out = run("dry", db_path, lib_db, OPSF)
ok("a line changed by hand is skipped", "SKIP rename 9" in out)
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
