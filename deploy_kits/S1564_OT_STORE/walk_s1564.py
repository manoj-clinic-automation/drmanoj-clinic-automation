#!/usr/bin/env python3
"""walk_s1564.py -- S1564_OT_STORE walk on a made-up root.
    python3 -B walk_s1564.py --live <the app folder> [--files <folder with ot_store.py and asset_register.py>] --mode kit|control
The app's .py/.js/.json files are copied into a fresh work folder (the new files over them in kit mode), every outside door is
pointed at made-up paths (as walk_s1562 does), and the real app runs on a fresh made-up database -- no live data is read or
written. It drives every door of ot_store as each kind of login. Prints 'FAILS <n> of <m>'; exit 0 = all green."""
import io, json, os, re, shutil, sqlite3, sys, tempfile, datetime
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
TOTAL = 72
work = tempfile.mkdtemp(prefix="walk_s1564_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if FILES and MODE == "kit":
    for f in ("ot_store.py", "asset_register.py"):
        shutil.copy(os.path.join(FILES, f), os.path.join(APP, f))
for d in ("uploads", "key", "fin", "shared"):
    os.makedirs(os.path.join(work, d))
open(os.path.join(work, "key", "k"), "w").write("made-up\n")
db_path = os.path.join(work, "assets.db")
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=os.path.join(work, "n1"), FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"),
                  SPINE_DB_FOR_SCANS=os.path.join(work, "n3"))
os.chdir(APP)
sys.path.insert(0, APP)
import asset_register as A                                   # noqa: E402
R = []
def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)) if (extra and not cond) else ""))
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "manager": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1},
     "awdhesh": {"id": None, "username": "awdhesh", "display_name": "Awdhesh", "role": "reception", "active": 1},
     "bhati": {"id": None, "username": "bhati", "display_name": "Bhati", "role": "reception", "active": 1},
     "ramesh": {"id": None, "username": "ramesh", "display_name": "Ramesh", "role": "reception", "active": 1}}
WHO = {"u": None}
A.current_user = lambda: WHO["u"]
c = A.app.test_client()
def as_(k):
    WHO["u"] = U[k]
def get(k, path):
    as_(k); return c.get(path)
def post(k, path, **kw):
    as_(k); return c.post(path, **kw)
mod = sys.modules.get("ot_store")
if mod is None or not getattr(mod, "MOUNTED", False):
    ok("mounted", False)
    print("FAILS %d of %d" % (TOTAL, TOTAL))
    shutil.rmtree(work, ignore_errors=True)
    sys.exit(1)
ok("mounted", True)
ok("ot_drums still mounted beside it", getattr(sys.modules.get("ot_drums"), "MOUNTED", False))
con = sqlite3.connect(db_path)
q1 = lambda sql, *a: con.execute(sql, a).fetchone()
ok("146 store lines seeded", q1("SELECT COUNT(*) FROM ots_item")[0] == 146, q1("SELECT COUNT(*) FROM ots_item")[0])
ok("CRX 1GM: 5, Nandan, counted 26-Jul-2026", q1("SELECT qty, supplier, counted_at FROM ots_item WHERE name='CRX 1GM'") == (5, "Nandan", "2026-07-26"))
ok("injection box: 19 lines, minimum 1", q1("SELECT COUNT(*), MIN(minq), MAX(minq) FROM ots_item WHERE place='box'") == (19, 1, 1))
ok("K-wires on the iron almirah, shelf not yet", q1("SELECT COUNT(*) FROM ots_item WHERE place='main' AND cell IS NULL AND name LIKE 'K-wire%'")[0] >= 10)
ok("no 1930 expiry from the sutures sheet", q1("SELECT COUNT(*) FROM ots_item WHERE expiry < '2020'")[0] == 0)
ok("four kits, one each, ready", [tuple(r) for r in con.execute("SELECT name, keep, ready FROM ots_kit ORDER BY sort")] ==
   [("Admission kit", 1, 1), ("OT kit", 1, 1), ("First day kit", 1, 1), ("Second day kit", 1, 1)])
ok("OT kit 13 lines, 'DISPO 10 ML' linked to SYRINGE 10ML x2", q1("SELECT COUNT(*) FROM ots_kit_item k JOIN ots_kit t ON t.id=k.kit_id WHERE t.name='OT kit'")[0] == 13
   and q1("SELECT i.name, k.qty FROM ots_kit_item k JOIN ots_item i ON i.id=k.item_id WHERE k.name='DISPO 10 ML'") == ("SYRINGE 10ML", 2))
ok("six old lists offered", q1("SELECT COUNT(*) FROM ots_tpl")[0] == 6)
ok("Awdhesh and Bhati on the store list", q1("SELECT COUNT(*) FROM ots_people WHERE active=1 AND username IN ('awdhesh','bhati')")[0] == 2)
ok("no rupee in the seed", "₹" not in open(mod.__file__, encoding="utf-8").read())
# --- switch OFF
ok("owner home 200 while off", get("owner", "/ot/store").status_code == 200)
adm = get("owner", "/ot/store/admin"); ok("owner page 200", adm.status_code == 200)
admb = adm.get_data(as_text=True)
ok("his page carries the drums table", "Drums — drum assistant" in admb and "Emergency drum" in admb)
ok("his page: to order by supplier", "Store — to order, by supplier" in admb and "Nandan" in admb)
ok("his page: the old lists' link and settings", "Kits — add and edit" in admb and "Store count every (days)" in admb)
for k in ("manager", "bhati", "awdhesh"):
    r = get(k, "/ot/store"); ok("%s sees the 'band' page while off" % k, r.status_code == 200 and "बंद" in r.get_data(as_text=True))
ok("ramesh 403", get("ramesh", "/ot/store").status_code == 403)
ok("switch registered", any(r_[0] == "ots.on" for r_ in sys.modules["switches"].REGISTRY))
# --- ON
con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('ots.on','on')"); con.commit()
for k in ("manager", "bhati", "awdhesh"):
    ok("%s 200 when on" % k, get(k, "/ot/store").status_code == 200)
ok("ramesh still 403", get("ramesh", "/ot/store").status_code == 403)
ok("bhati cannot open his page", get("bhati", "/ot/store/admin").status_code == 403)
ok("bhati cannot open the drums", get("bhati", "/ot/drums").status_code == 403)
home = get("bhati", "/ot/store").get_data(as_text=True)
ok("home: four buttons", all(w in home for w in ("Item ढूँढें", "स्टोर गिनती", "सामान आया", "सामान लगा")))
ok("home: the count is due", "स्टोर गिनती बाकी" in home)
ok("home: kits all ready", home.count("तैयार") >= 4 and "बनानी है" not in home)
f = get("bhati", "/ot/store/find?view=shelf&place=box").get_data(as_text=True)
ok("find: the injection box lists Adrenaline and Butrum (ख़त्म)", "Adrenaline (box)" in f and "Butrum (box)" in f and "ख़त्म" in f)
f = get("bhati", "/ot/store/find?view=shelf&place=main").get_data(as_text=True)
ok("find: the iron almirah's 9 shelves", f.count("चीज़ें") >= 9 and "बायाँ ऊपर" in f and "दायाँ नीचे" in f)
f = get("bhati", "/ot/store/find?view=cat").get_data(as_text=True)
ok("find: by category", "एंटीबायोटिक इंजेक्शन" in f and "टाँके" in f and "इम्प्लांट और K-wire" in f)
# --- count
r = get("bhati", "/ot/store/count?i=0"); b0 = r.get_data(as_text=True)
ok("count: first shelf is the iron almirah left top, 1 / 13", r.status_code == 200 and "बायाँ ऊपर" in b0 and "1 / 13" in b0)
crx = q1("SELECT id FROM ots_item WHERE name='CRX 1GM'")[0]
kw = q1("SELECT id FROM ots_item WHERE name='K-wire SS 1.0 mm'")[0]
ok("count: the shelf-less lines are offered", '"loose":' in b0 and "K-wire SS 1.0 mm" in b0)
r = post("bhati", "/ot/store/count/save", json={"place": "main", "cell": "L-T", "lines": [{"id": crx, "q": 7, "exp": "03/28"}, {"id": kw, "q": 36, "exp": ""}, {"id": None, "name": "Bone wax", "q": 2, "exp": ""}]})
ok("count saves", r.status_code == 200 and r.get_json()["n"] == 3, r.get_data(as_text=True)[:200])
ok("CRX: 7, Mar-28, on left top", q1("SELECT qty, expiry, place, cell FROM ots_item WHERE id=?", crx) == (7, "2028-03", "main", "L-T"))
ok("a new line seen on the shelf is added there", q1("SELECT qty, place, cell FROM ots_item WHERE name='Bone wax'") == (2, "main", "L-T"))
ok("the count is in the record", q1("SELECT delta, qty_after FROM ots_move WHERE item_id=? AND kind='count'", crx) == (2, 7))
r = post("bhati", "/ot/store/count/save", json={"place": "main", "cell": "L-T", "lines": [{"id": crx, "q": 7, "exp": "13/99"}]})
ok("a wrong expiry is refused", r.status_code == 400)
r = post("bhati", "/ot/store/count/save", json={"place": "main", "cell": "Z-Z", "lines": []})
ok("an unknown shelf is refused", r.status_code == 400)
post("bhati", "/ot/store/count/save", json={"place": "main", "cell": "L-T", "lines": [{"id": kw, "gone": 1}]})
ok("'यहाँ नहीं' takes it off the shelf", q1("SELECT place, cell FROM ots_item WHERE id=?", kw) == (None, None))
b1 = get("bhati", "/ot/store/count?i=0").get_data(as_text=True)
ok("the shelf now lists CRX", "CRX 1GM" in b1.split('"all":')[0])
ok("the last shelf leads to the end", "पूरी गिनती हो गई" in get("bhati", "/ot/store/count?i=13").get_data(as_text=True))
# --- in / out
jpg = b"\xff\xd8\xff\xe0" + b"0" * 200
r = post("awdhesh", "/ot/store/in", data={"photo": (io.BytesIO(jpg), "p.jpg"), "note": "Nandan",
         "lines": json.dumps([{"id": crx, "q": 10, "exp": "01/28"}, {"id": None, "name": "Ioban 22x17", "q": 2, "exp": "06/27"}])},
         content_type="multipart/form-data")
ok("a paper with two lines", r.status_code == 302 and q1("SELECT lines_n FROM ots_receipt")[0] == 2)
ok("CRX up to 17 and the nearer expiry kept (Jan-28)", q1("SELECT qty, expiry FROM ots_item WHERE id=?", crx) == (17, "2028-01"))
ok("a new line from the paper", q1("SELECT qty, expiry FROM ots_item WHERE name='Ioban 22x17'") == (2, "2027-06"))
ok("the paper's photo is kept and opens", get("manager", "/ot/store/paper/1").status_code == 200)
r = post("awdhesh", "/ot/store/in", data={"photo": (io.BytesIO(b"GIF89a.."), "p.gif"), "lines": json.dumps([{"id": crx, "q": 1}])}, content_type="multipart/form-data")
ok("a non-picture paper is refused, nothing added", q1("SELECT qty FROM ots_item WHERE id=?", crx)[0] == 17)
r = post("awdhesh", "/ot/store/use", data={"note": "case", "lines": json.dumps([{"id": crx, "q": 3}])})
ok("used in a case: 17 -> 14", r.status_code == 302 and q1("SELECT qty FROM ots_item WHERE id=?", crx)[0] == 14)
r = post("awdhesh", "/ot/store/use", data={"lines": json.dumps([{"id": crx, "q": 500}])})
ok("never below nothing", q1("SELECT qty FROM ots_item WHERE id=?", crx)[0] == 0)
ok("ramesh cannot use", post("ramesh", "/ot/store/use", data={"lines": "[]"}).status_code == 403)
# --- kits
otk = q1("SELECT id FROM ots_kit WHERE name='OT kit'")[0]
syr = q1("SELECT id FROM ots_item WHERE name='SYRINGE 10ML'")[0]
con.execute("UPDATE ots_item SET qty=10 WHERE id=?", (syr,)); con.commit()
r = post("bhati", "/ot/store/kits/%d/give" % otk, data={"note": "made-up case"})
ok("kit given to a case -> 0 ready, 'बनानी है'", q1("SELECT ready FROM ots_kit WHERE id=?", otk)[0] == 0 and "बनानी है" in get("bhati", "/ot/store").get_data(as_text=True))
post("bhati", "/ot/store/kits/%d/give" % otk, data={"note": "x"})
ok("a kit not ready cannot be given", q1("SELECT ready FROM ots_kit WHERE id=?", otk)[0] == 0)
kb = get("bhati", "/ot/store/kits/%d" % otk).get_data(as_text=True)
ok("kit page: 13 ticks and the places", kb.count("class=tick data-t") == 13 and "स्टोर लिस्ट में नहीं जुड़ा" in kb)
post("bhati", "/ot/store/kits/%d/make" % otk)
ok("kit made: ready 1, syringes 10 -> 8", q1("SELECT ready FROM ots_kit WHERE id=?", otk)[0] == 1 and q1("SELECT qty FROM ots_item WHERE id=?", syr)[0] == 8)
j = get("owner", "/ot/store/api/summary").get_json()
ok("summary: CRX out, kits none to make", j["out"] >= 1 and j["kits_to_make"] == [] and j["staff_on"], j)
# --- his edits
post("owner", "/ot/store/admin/kit", data={"act": "add", "name": "Spinal kit", "keep": "1"})
sk = q1("SELECT id, ready FROM ots_kit WHERE name='Spinal kit'")
ok("he adds a kit (0 ready -> to make)", sk and sk[1] == 0)
post("owner", "/ot/store/admin/kit", data={"act": "line_add", "kid": str(sk[0]), "item_id": str(syr), "name": "", "qty": "2"})
ok("he adds a store line to it", q1("SELECT name, item_id, qty FROM ots_kit_item WHERE kit_id=?", sk[0]) == ("SYRINGE 10ML", syr, 2))
post("owner", "/ot/store/admin/kit", data={"act": "tpl", "tid": "6"})
ok("he adopts the spinal list (20 lines)", q1("SELECT COUNT(*) FROM ots_kit_item k JOIN ots_kit t ON t.id=k.kit_id WHERE t.name='Spinal list (OT MEDICIN DTH)'")[0] == 20
   and q1("SELECT used FROM ots_tpl WHERE id=6")[0] == 1)
post("manager", "/ot/store/admin/kit", data={"act": "add", "name": "X kit"})
ok("a manager cannot edit kits", not q1("SELECT 1 FROM ots_kit WHERE name='X kit'"))
ok("the kit editor opens", get("owner", "/ot/store/admin/kits").status_code == 200)
post("owner", "/ot/store/admin/item", data={"act": "edit", "iid": str(crx), "name": "CRX 1GM", "cat": "एंटीबायोटिक इंजेक्शन", "supplier": "Nandan", "minq": "6", "shelf": "main|L-T"})
ok("he sets a minimum", q1("SELECT minq FROM ots_item WHERE id=?", crx)[0] == 6)
post("owner", "/ot/store/admin/settings", data={"count_days": "14", "expiry_days": "90", "autoclave": "9"})
ok("his settings: count 14, expiry 90, autoclave 9", q1("SELECT value FROM settings WHERE key='ots.count_days'")[0] == "14"
   and q1("SELECT value FROM settings WHERE key='ots.expiry_days'")[0] == "90" and q1("SELECT value FROM settings WHERE key='otd.period'")[0] == "9")
post("owner", "/ot/store/admin/people", data={"act": "add", "username": "Ramesh", "display": "Ramesh"})
ok("he adds a login -> it opens", get("ramesh", "/ot/store").status_code == 200)
post("owner", "/ot/store/admin/people", data={"act": "remove", "username": "ramesh"})
ok("he removes it -> 403", get("ramesh", "/ot/store").status_code == 403)
post("owner", "/ot/store/admin/people", data={"act": "add", "username": "ramesh", "display": "Ramesh"})
ok("he adds it again -> it opens", get("ramesh", "/ot/store").status_code == 200)
admb = get("owner", "/ot/store/admin").get_data(as_text=True)
ok("his page: who uses what lists Bhati for the store only", re.search(r"Bhati.*?</td><td>—</td><td>✓</td>", admb, re.S) is not None)
# --- the bar
with A.app.test_request_context("/"):
    items = A._s559_items(U["owner"])
names = [x[1] for x in items]
ok("his bar: OT drums, OT store, then Machines", "OT store" in names and names.index("OT store") == names.index("OT drums") + 1
   and [x[0] for x in items].index("assets_list") == names.index("OT store") + 1, names)
with A.app.test_request_context("/"):
    WHO["u"] = U["manager"]; mi = A._s559_items(U["manager"])
ok("Shavez's bar carries it while on", any(x[1] == "OT store" for x in mi))
ok("no rupee on any store page", "₹" not in home + admb + kb + b0)
n_fail = sum(1 for x, _ in R if not x)
print("FAILS %d of %d" % (n_fail, len(R)))
if len(R) != TOTAL:
    print("CHECK COUNT %d (TOTAL says %d)" % (len(R), TOTAL))
shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n_fail == 0 else 1)
