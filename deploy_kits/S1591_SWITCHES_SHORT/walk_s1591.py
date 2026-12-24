#!/usr/bin/env python3
"""walk_s1591.py -- S1591_SWITCHES_SHORT walk on a made-up root.
    python3 -B walk_s1591.py --live <the app folder> [--files <folder with asset_register.py and ot_library_link.py>] --mode kit|control
The real app on a fresh made-up database (the OT store seeds itself) and a made-up master list (a few items); no live data read or
written. Prints 'FAILS <n> of <m>'."""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1591_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if MODE == "kit":
    for f in ("switches.py",):
        shutil.copy(os.path.join(FILES, f), os.path.join(APP, f))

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
if "page_of" not in [r_[1] for r_ in con.execute("PRAGMA table_info(bills)")]:
    con.execute("ALTER TABLE bills ADD COLUMN page_of INTEGER"); con.commit()
SW = sys.modules.get("switches")
ok("switches mounted", SW is not None and getattr(SW, "MOUNTED", False))
keys = [r[0] for r in SW.REGISTRY]
for k in keys:
    setv(k, "on")
setv(keys[2], "off"); setv(keys[5], "off")
b = get("owner", "/desk/month").get_data(as_text=True)
i = b.find("id=s551switches"); card = b[i:b.find("</script></div>", i)] if i >= 0 else ""
ok("owner: the short card on the month page", i >= 0 and "<b style=\"font-size:16px;color:#2c4258\">Switches</b>" in card)
ok("the old long card's heading gone", "every on / off in one place" not in b)
offpart = card[card.find("waiting for you"):card.find("<details>")] if "waiting for you" in card else ""
lab = {r[0]: r[1] for r in SW.REGISTRY}
offs_ = [s_ for g_ in SW.rows(con) for s_ in g_["sw"] if not s_["on"]]
ok("OFF first: exactly the switches that are off (the two set off among them)", ("OFF — %d waiting for you" % len(offs_)) in card and lab[keys[2]] in offpart and lab[keys[5]] in offpart and offpart.count("class=tg") == len(offs_), (len(offs_), offpart[:120]))
ok("every area folded, with its count", card.count("<details><summary><span>") >= len(set(r[2] for r in SW.REGISTRY)) and "<details open" not in card)
ok("every switch still on the card once in its area", all(card.count('name=key value="%s"' % k) >= 1 for k in keys))
m = re.search(r"id=s1591n>(\d+) on · (\d+) off<", card)
alls_ = [s_ for g_ in SW.rows(con) for s_ in g_["sw"]]
ok("the counts", m is not None and int(m.group(2)) == len(offs_) and int(m.group(1)) == len(alls_) - len(offs_), m and m.groups())
ok("the fold arrows are drawn (one backslash in the CSS)", 'content:"\\25B8"' in card)
ok("the finance app's and 'What went out' folded", "<details><summary><span>In the finance app</span>" in card)
ok("owner: the front page carries the same card", "id=s1591n" in get("owner", "/").get_data(as_text=True))
ok("manager: no card", "s551switches" not in get("manager", "/desk/month").get_data(as_text=True))
WHO["u"] = U["owner"]
r = c.post("/desk/switch", data={"key": keys[2], "on": "1", "back": "/scanapp/desk/month"})
ok("the tap still switches (owner)", r.status_code in (302, 303) and q("SELECT value FROM settings WHERE key=?", (keys[2],)).fetchone()[0] == "on")
WHO["u"] = U["manager"]
r = c.post("/desk/switch", data={"key": keys[2], "on": "0"})
ok("the tap refused to a manager", r.status_code in (302, 403) and q("SELECT value FROM settings WHERE key=?", (keys[2],)).fetchone()[0] == "on")
for k in keys:
    setv(k, "on")
b = get("owner", "/desk/month").get_data(as_text=True)
anyoff = any(not s_["on"] for g_ in SW.rows(con) for s_ in g_["sw"])
ok("all on: 'Everything is on.' unless something is still off", ("Everything is on." in b) == (not anyoff) and (("waiting for you" in b) == anyoff))
js = re.findall(r"<script>(\(function\(\)\{var c=document.getElementById\('s551switches'\).*?)</script>", b, re.S)
if shutil.which("node") and js:
    pth = os.path.join(work, "c.js"); open(pth, "w").write(js[0])
    ok("the card's script parses (node --check)", subprocess.run(["node", "--check", pth], capture_output=True).returncode == 0)
else:
    ok("the card's script found", bool(js))
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
