#!/usr/bin/env python3
"""walk_s1581.py -- S1581_OT_CASES walk on a made-up root.
    python3 -B walk_s1581.py --live <the app folder> [--files <folder with asset_register.py and ot_library_link.py>] --mode kit|control
The real app on a fresh made-up database (the OT store seeds itself) and a made-up master list (a few items); no live data read or
written. Prints 'FAILS <n> of <m>'."""
import json, os, re, shutil, sqlite3, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1581_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if MODE == "kit":
    for f in ("asset_register.py", "ot_cases.py"):
        shutil.copy(os.path.join(FILES, f), os.path.join(APP, f))
elif os.path.exists(os.path.join(APP, "ot_cases.py")):
    os.remove(os.path.join(APP, "ot_cases.py"))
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
M = sys.modules.get("ot_cases")
ok("mounted", M is not None and getattr(M, "MOUNTED", False))
sw = sys.modules.get("switches")
ok("switch ots.case on the Switches card, OFF when absent", sw is not None and any(x[0] == "ots.case" and x[4] == "off" for x in getattr(sw, "REGISTRY", [])))
setv("ots.on", "on")
b = get("owner", "/ot/store/use").get_data(as_text=True)
ok("owner: 'used' page carries the case box", "id=s1581box" in b and "name=c_on value=1" in b and all(('data-ty="%s"' % t) in b for t in ("TPA", "Paying", "Package", "Ayushman")))
ok("owner: the box is at the top of the form", b.find("id=s1581box") < b.find("id=lines") and b.find("id=mf") < b.find("id=s1581box"))
ok("owner: the DTH link and 'Save — स्टोर से घटेगा'", "DTH फ़ार्मेसी से लिया" in b and "Save — स्टोर से घटेगा" in b and 'placeholder="केस (मरीज़ का नाम)"' not in b)
bm = get("manager", "/ot/store/use").get_data(as_text=True)
ok("manager, switch off: the 'used' page as before", "s1581box" not in bm and 'placeholder="केस (मरीज़ का नाम)"' in bm)
ok("manager, switch off: DTH page is the OFF page", "s1581box" not in get("manager", "/ot/store/dth").get_data(as_text=True))
ok("manager, switch off: the open list 403", get("manager", "/ot/store/admin/dth").status_code == 403)
setv("ots.case", "on")
ok("manager, switch on: the box", "s1581box" in get("manager", "/ot/store/use").get_data(as_text=True))
j = get("manager", "/ot/store/api/patient?cid=C-77").get_json() or {}
ok("clinic ID -> the name from the clinic's patient master", j.get("name") == "Ram Pal", j)
ok("a merged clinic ID -> the name it was merged into", (get("manager", "/ot/store/api/patient?cid=C-78").get_json() or {}).get("name") == "Ram Pal")
ok("an unknown clinic ID -> no name", (get("manager", "/ot/store/api/patient?cid=Z-1").get_json() or {}).get("name") == "")
ok("the patient door: a login not on the OT list 403", get("reception", "/ot/store/api/patient?cid=C-77").status_code == 403)
av = item("AVIL INJ"); aid = av.get("id") or 0
con.execute("UPDATE ots_item SET qty=10 WHERE id=?", (aid,)); con.commit()
r = post("manager", "/ot/store/use", data={"lines": json.dumps([{"id": aid, "q": 2}]), "c_on": "1", "c_cid": "C-77", "c_name": "", "c_type": "Paying"})
ok("used for a case: saved (redirect)", r.status_code == 302, r.status_code)
cs = q("SELECT * FROM ots_case ORDER BY id DESC").fetchone()
ok("the case: name from the clinic ID, type, act 'used', 1 line", cs and not isinstance(cs, tuple) and cs["name"] == "Ram Pal" and cs["ctype"] == "Paying" and cs["clinic_id"] == "C-77" and cs["act"] == "used" and cs["lines_n"] == 1)
ok("the store count went down by 2", item("AVIL INJ").get("qty") == 8)
mv = q("SELECT ref FROM ots_move WHERE item_id=? AND kind='out' ORDER BY id DESC", (aid,)).fetchone()
ok("the move names the case", mv and str(mv[0]).startswith("केस #%d: Ram Pal (Paying)" % (cs["id"] if cs and not isinstance(cs, tuple) else 0)), mv and mv[0])
n0 = ncase()
r = post("manager", "/ot/store/use", data={"lines": json.dumps([{"id": aid, "q": 1}]), "c_on": "1", "c_name": "Shanti", "c_type": ""})
ok("no type: refused, nothing taken off", item("AVIL INJ").get("qty") == 8 and ncase() == n0)
ok("the refused page still carries the case box", "s1581box" in r.get_data(as_text=True))
r = post("manager", "/ot/store/use", data={"lines": json.dumps([{"id": aid, "q": 1}]), "c_on": "1", "c_name": "", "c_cid": "Z-1", "c_type": "TPA"})
ok("an unknown clinic ID and no name: refused", item("AVIL INJ").get("qty") == 8 and ncase() == n0)
r = post("manager", "/ot/store/use", data={"lines": json.dumps([{"id": aid, "q": 1}]), "note": "x"})
ok("an old page (no box): saved as before, no case", item("AVIL INJ").get("qty") == 7 and ncase() == n0)
b = get("manager", "/ot/store/dth").get_data(as_text=True)
ok("DTH page: the case box and the orange Save", "s1581box" in b and "Save — DTH का उधार" in b)
r = post("manager", "/ot/store/dth", data={"lines": json.dumps([{"id": aid, "q": 1}, {"id": None, "name": "Inj Butrum 2 mg", "q": 2}]), "c_on": "1", "c_name": "Shanti Devi", "c_type": "Package"})
ok("DTH borrow saved", r.status_code == 302, r.status_code)
bo = [dict(x) for x in q("SELECT * FROM ots_borrow ORDER BY id").fetchall()]
ok("two open borrow lines with the case", len(bo) == 2 and all(x["state"] == "open" for x in bo) and bo[1]["name"] == "Inj Butrum 2 mg" and bo[1]["qty"] == 2 and bo[0]["item_id"] == aid)
ok("the borrow does not touch the store count", item("AVIL INJ").get("qty") == 7)
r = post("manager", "/ot/store/dth", data={"lines": json.dumps([{"id": None, "name": "NS", "q": 1}]), "c_on": "1", "c_name": "", "c_type": "Paying"})
ok("DTH borrow without a case: refused", q("SELECT COUNT(*) FROM ots_borrow").fetchone()[0] == 2)
ok("reception: the DTH page 403", get("reception", "/ot/store/dth").status_code == 403)
b = get("owner", "/ot/store/admin/dth").get_data(as_text=True)
ok("his open list: both lines, the case and who", r and "Inj Butrum 2 mg × 2" in b and "Shanti Devi (Package)" in b and "taken by Shavez" in b and "2 open" in b)
ok("his open list: the cases of 30 days (used + DTH)", "Ram Pal" in b and "from DTH pharmacy" in b)
ok("Shavez, switch on: the open list 200", get("manager", "/ot/store/admin/dth").status_code == 200)
ok("reception: the open list 403", get("reception", "/ot/store/admin/dth").status_code == 403)
b1, b2 = (bo[0]["id"], bo[1]["id"]) if len(bo) == 2 else (0, 0)
post("owner", "/ot/store/admin/dth/%d" % b1, data={"how": "kind", "what": "Avil x 1", "on": "23-12-2026"})
x = dict(q("SELECT * FROM ots_borrow WHERE id=?", (b1,)).fetchone() or {}) if b1 else {}
ok("settled in kind: what and when", x.get("state") == "kind" and x["back_what"] == "Avil x 1" and x["back_on"] == "2026-12-23" and x["settled_by"] == "Dr Manoj")
post("owner", "/ot/store/admin/dth/%d" % b2, data={"how": "acct", "amount": "", "on": ""})
ok("to his account without an amount: refused", (dict(q("SELECT * FROM ots_borrow WHERE id=?", (b2,)).fetchone() or {}) if b2 else {}).get("state") == "open")
post("manager", "/ot/store/admin/dth/%d" % b2, data={"how": "acct", "amount": "₹ 236.50", "on": ""})
x = dict(q("SELECT * FROM ots_borrow WHERE id=?", (b2,)).fetchone() or {}) if b2 else {}
ok("to his account: the amount, not paid yet", x.get("state") == "acct" and x["amount"] == "236.50" and not x["paid_on"])
post("owner", "/ot/store/admin/dth/%d" % b2, data={"how": "kind", "what": "z"})
ok("a settled line is not settled again", (dict(q("SELECT * FROM ots_borrow WHERE id=?", (b2,)).fetchone() or {}) if b2 else {}).get("state") == "acct")
b = get("owner", "/ot/store/admin/dth").get_data(as_text=True)
ok("nothing open; both under Settled", "0 open" in b and "Settled (last 30 days) — 2" in b and "not paid yet" in b)
k = q("SELECT id, ready FROM ots_kit WHERE active=1 ORDER BY id").fetchone()
kid = k[0] if k else 0
con.execute("UPDATE ots_kit SET ready=1 WHERE id=?", (kid,)); con.commit()
b = get("manager", "/ot/store/kits/%d" % kid).get_data(as_text=True)
ok("kit page: the case box with Package and Ayushman only", "s1581box" in b and 'data-ty="Package"' in b and 'data-ty="Ayushman"' in b and 'data-ty="Paying"' not in b and 'placeholder="मरीज़ का नाम"' not in b)
qty_before = q("SELECT SUM(COALESCE(qty,0)) FROM ots_item").fetchone()[0]
post("manager", "/ot/store/kits/%d/give" % kid, data={"c_on": "1", "c_name": "Rampal", "c_type": "Paying"})
ok("a kit to a Paying case: refused, still ready", q("SELECT ready FROM ots_kit WHERE id=?", (kid,)).fetchone()[0] == 1)
post("manager", "/ot/store/kits/%d/give" % kid, data={"c_on": "1", "c_cid": "C-77", "c_name": "", "c_type": "Ayushman"})
ok("a kit to an Ayushman case: given (ready 0 -> 'बनानी है')", q("SELECT ready FROM ots_kit WHERE id=?", (kid,)).fetchone()[0] == 0)
kc = q("SELECT * FROM ots_case WHERE act='kit' ORDER BY id DESC").fetchone()
ok("the kit case recorded with its kit", kc and not isinstance(kc, tuple) and kc["kit_id"] == kid and kc["name"] == "Ram Pal" and kc["ctype"] == "Ayushman")
ok("a kit given takes nothing off the store", q("SELECT SUM(COALESCE(qty,0)) FROM ots_item").fetchone()[0] == qty_before)
lg = q("SELECT note FROM ots_kit_log WHERE kit_id=? AND act='given' ORDER BY id DESC", (kid,)).fetchone()
ok("the kit log names the case", lg and "Ram Pal (Ayushman)" in str(lg[0]))
ok("kit not ready: the page keeps its own 'make it first'", "s1581box" not in get("manager", "/ot/store/kits/%d" % kid).get_data(as_text=True))
b = get("owner", "/ot/store/admin").get_data(as_text=True)
ok("his OT page: the DTH card, and S1577's card still", "id=s1581card" in b and "id=s1577card" in b)
ok("the store home: the DTH card", "DTH फ़ार्मेसी से लिया →" in get("manager", "/ot/store").get_data(as_text=True))
j = get("owner", "/ot/store/api/counts").get_json() or {}
ok("S1577's counts door unchanged", j.get("ok") and j.get("version") == "S1577" and set((j.get("items") or [{}])[0].keys()) >= {"item_id", "name", "unit", "have", "nearest_expiry", "places", "lines"} if j.get("items") else j.get("ok"))
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
