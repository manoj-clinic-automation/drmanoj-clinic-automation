#!/usr/bin/env python3
"""walk_s1562.py -- S1562_OT_DRUMS walk on a made-up root.
    python3 -B walk_s1562.py --live <the app folder> [--files <folder with ot_drums.py and asset_register.py>] --mode kit|control
The app's .py/.js/.json files are copied into a fresh work folder (the new files over them in kit mode), every outside door is
pointed at made-up paths (as walk_s1372 does), and the real app runs on a fresh made-up database -- no live data is read or
written. It drives every door of ot_drums as each kind of login. Prints 'FAILS <n> of <m>'; exit 0 = all green."""
import io, json, os, re, shutil, sqlite3, sys, tempfile, datetime
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1562_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if FILES and MODE == "kit":
    for f in ("ot_drums.py", "asset_register.py"):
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
mod = sys.modules.get("ot_drums")
if mod is None or not getattr(mod, "MOUNTED", False):
    ok("mounted", False)
    print("FAILS 61 of 61")
    shutil.rmtree(work, ignore_errors=True)
    sys.exit(1)
ok("mounted", mod is not None and mod.MOUNTED)
con = sqlite3.connect(db_path)
ok("6 drums seeded", con.execute("SELECT COUNT(*) FROM otd_drum").fetchone()[0] == 6)
ok("56 lines seeded", con.execute("SELECT COUNT(*) FROM otd_item").fetchone()[0] == 56,
   con.execute("SELECT COUNT(*) FROM otd_item").fetchone()[0])
ok("Manman: cable 1, chuck key 2, no cable key", con.execute("SELECT qty FROM otd_item WHERE name='Cable'").fetchone()[0] == 1
   and con.execute("SELECT qty FROM otd_item WHERE name LIKE 'Drill chuck key%'").fetchone()[0] == 2
   and not con.execute("SELECT 1 FROM otd_item WHERE name LIKE '%cable key%' OR name_en LIKE '%Cable key%'").fetchone())
ok("SAW pack in English with Spanner (चाबी)", con.execute("SELECT COUNT(*) FROM otd_pack_item p JOIN otd_item i ON i.id=p.item_id "
   "WHERE i.name='Manman SAW pack' AND p.name IN ('SAW handpiece','Spanner (चाबी)','SAW blades')").fetchone()[0] == 3)
ok("TENS pack sizes from OT STUMENT", con.execute("SELECT qty FROM otd_pack_item WHERE name='Titanium 2.5'").fetchone()[0] == 6)
ok("Awdhesh on the people list", con.execute("SELECT 1 FROM otd_people WHERE username='awdhesh' AND active=1").fetchone() is not None)
ok("Bhati not on the drums list", con.execute("SELECT 1 FROM otd_people WHERE username='bhati'").fetchone() is None)
# --- switch OFF (install state)
r = get("owner", "/ot/drums"); ok("owner home 200 while off", r.status_code == 200)
body = r.get_data(as_text=True)
ok("home: select-all tick", "Autoclave आज — सब चुनें" in body)
ok("home: six drum ticks", body.count('class=tick data-d=') == 6, body.count('class=tick data-d='))
ok("home: no autoclave yet -> alert", "autoclave दर्ज नहीं" in body)
ok("owner admin 200", get("owner", "/ot/drums/admin").status_code == 200)
r = get("manager", "/ot/drums"); ok("manager sees the 'band' page while off", r.status_code == 200 and "बंद" in r.get_data(as_text=True))
r = get("awdhesh", "/ot/drums"); ok("awdhesh sees the 'band' page while off", r.status_code == 200 and "बंद" in r.get_data(as_text=True))
ok("bhati 403", get("bhati", "/ot/drums").status_code == 403)
ok("ramesh 403", get("ramesh", "/ot/drums").status_code == 403)
ok("manager cannot open admin", get("manager", "/ot/drums/admin").status_code == 403)
ok("switch registered on the Switches card", any(r_[0] == "otd.on" for r_ in sys.modules["switches"].REGISTRY))
# --- switch ON
con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('otd.on','on')"); con.commit()
ok("manager 200 when on", get("manager", "/ot/drums").status_code == 200)
ok("awdhesh 200 when on", get("awdhesh", "/ot/drums").status_code == 200)
ok("bhati still 403 when on", get("bhati", "/ot/drums").status_code == 403)
ok("awdhesh cannot open admin", get("awdhesh", "/ot/drums/admin").status_code == 403)
# --- autoclave
ids = [r_[0] for r_ in con.execute("SELECT id FROM otd_drum ORDER BY sort")]
today = datetime.date.today().isoformat()
r = post("awdhesh", "/ot/drums/autoclave", data={"drum": [str(i) for i in ids[:5]], "day": today})
ok("autoclave 5 of 6 by awdhesh -> redirect", r.status_code == 302)
ok("5 autoclave rows", con.execute("SELECT COUNT(*) FROM otd_autoclave").fetchone()[0] == 5)
post("manager", "/ot/drums/autoclave", data={"drum": [str(ids[0])], "day": today})
ok("same day twice -> still 5", con.execute("SELECT COUNT(*) FROM otd_autoclave").fetchone()[0] == 5)
fut = (datetime.date.today() + datetime.timedelta(days=2)).isoformat()
post("manager", "/ot/drums/autoclave", data={"drum": [str(ids[5])], "day": fut})
ok("a future day refused", con.execute("SELECT COUNT(*) FROM otd_autoclave").fetchone()[0] == 5)
old = (datetime.date.today() - datetime.timedelta(days=9)).isoformat()
post("owner", "/ot/drums/autoclave", data={"drum": [str(ids[5])], "day": old})
body = get("awdhesh", "/ot/drums").get_data(as_text=True)
ok("9-day-old autoclave shows red 'पुराना' and an alert", "पुराना" in body and "9 दिन पुराना" in body)
ok("who entered it is recorded", con.execute("SELECT who FROM otd_autoclave WHERE drum_id=? ", (ids[1],)).fetchone()[0] == "Awdhesh")
# --- refill / check
d2 = ids[1]
r = get("awdhesh", "/ot/drums/%d" % d2); ok("drum 2 page 200", r.status_code == 200)
b2 = r.get_data(as_text=True)
ok("page carries the 26 lines", b2.count('"pack":') == 26, b2.count('"pack":'))
its = [x[0] for x in con.execute("SELECT id FROM otd_item WHERE drum_id=? AND active=1 ORDER BY sort", (d2,))]
marks = {str(i): {"s": "ok"} for i in its[:-1]}
r = post("awdhesh", "/ot/drums/%d/save" % d2, json={"mode": "refill", "marks": marks})
ok("a refill with a line missing is refused", r.status_code == 400)
gel = con.execute("SELECT id FROM otd_item WHERE name_en='Gelpi retractor'").fetchone()[0]
mas = con.execute("SELECT id FROM otd_item WHERE name_en='Mastoid retractor'").fetchone()[0]
marks = {str(i): {"s": "ok"} for i in its}
marks[str(gel)] = {"s": "short", "have": 1}; marks[str(mas)] = {"s": "bad"}
r = post("awdhesh", "/ot/drums/%d/save" % d2, json={"mode": "refill", "marks": marks})
ok("a full refill saves", r.status_code == 200 and r.get_json()["short_n"] == 2, r.get_data(as_text=True)[:200])
body = get("manager", "/ot/drums").get_data(as_text=True)
ok("home: drum 2 shows '2 कम' and the alert", "2 कम" in body and "item कम हैं" in body)
adm = get("owner", "/ot/drums/admin").get_data(as_text=True)
ok("his page: Gelpi 1 of 2 and Mastoid broken", "Gelpi retractor — 1 of 2" in adm and "Mastoid retractor — broken" in adm)
r = post("awdhesh", "/ot/drums/%d/save" % d2, json={"mode": "refill", "marks": {str(i): {"s": "short", "have": 99} for i in its}})
ok("'have' is held below the needed number", con.execute("SELECT MAX(have) FROM otd_mark WHERE check_id=(SELECT MAX(id) FROM otd_check)").fetchone()[0] <= 2)
d3 = ids[2]
saw = con.execute("SELECT id FROM otd_item WHERE name='Manman SAW pack'").fetchone()[0]
r = post("manager", "/ot/drums/%d/save" % d3, json={"mode": "check", "marks": {str(saw): {"s": "ok", "miss": ["SAW blades"]}}})
ok("a pack ticked ok with a line unticked is read as short", r.status_code == 200 and r.get_json()["short_n"] == 1)
ok("the pack's missing line is kept", "SAW blades" in (con.execute("SELECT missing FROM otd_mark WHERE item_id=?", (saw,)).fetchone()[0] or ""))
r = post("awdhesh", "/ot/drums/%d/save" % d2, json={"mode": "check", "marks": {}})
ok("an empty check is refused", r.status_code == 400)
r = post("awdhesh", "/ot/drums/%d/save" % d2, json={"mode": "x", "marks": {str(its[0]): {"s": "ok"}}})
ok("an unknown mode is refused", r.status_code == 400)
r = post("bhati", "/ot/drums/%d/save" % d2, json={"mode": "check", "marks": {str(its[0]): {"s": "ok"}}})
ok("bhati cannot save", r.status_code == 403)
# --- photos
jpg = b"\xff\xd8\xff\xe0" + b"0" * 200
r = post("manager", "/ot/drums/photo/%d/add" % gel, data={"photo": (io.BytesIO(jpg), "g.jpg")}, content_type="multipart/form-data")
ok("Shavez adds a photo", r.status_code == 302 and con.execute("SELECT photo FROM otd_item WHERE id=?", (gel,)).fetchone()[0])
r = post("awdhesh", "/ot/drums/photo/%d/add" % mas, data={"photo": (io.BytesIO(jpg), "m.jpg")}, content_type="multipart/form-data")
ok("Awdhesh cannot add a photo", r.status_code == 403)
r = post("owner", "/ot/drums/photo/%d/add" % mas, data={"photo": (io.BytesIO(b"GIF89a....."), "m.gif")}, content_type="multipart/form-data")
ok("a non-picture is refused", not con.execute("SELECT photo FROM otd_item WHERE id=?", (mas,)).fetchone()[0])
r = get("awdhesh", "/ot/drums/photo/%d" % gel)
ok("the photo opens for the team as a JPEG", r.status_code == 200 and r.mimetype == "image/jpeg")
ok("no photo -> 404", get("awdhesh", "/ot/drums/photo/%d" % mas).status_code == 404)
# --- his edits
post("owner", "/ot/drums/admin/item", data={"act": "line_edit", "lid": str(con.execute("SELECT id FROM otd_pack_item WHERE name='SAW blades'").fetchone()[0]), "name": "SAW blades", "qty": "4"})
ok("he sets the SAW blades count", con.execute("SELECT qty FROM otd_pack_item WHERE name='SAW blades'").fetchone()[0] == 4)
post("owner", "/ot/drums/admin/item", data={"act": "add", "did": str(d2), "name": "Bone awl", "name_en": "Bone awl", "qty": "1"})
ok("he adds a line", con.execute("SELECT COUNT(*) FROM otd_item WHERE drum_id=? AND active=1", (d2,)).fetchone()[0] == 27)
nid = con.execute("SELECT id FROM otd_item WHERE name='Bone awl'").fetchone()[0]
post("owner", "/ot/drums/admin/item", data={"act": "remove", "iid": str(nid)})
ok("he removes it (kept, not shown)", con.execute("SELECT active FROM otd_item WHERE id=?", (nid,)).fetchone()[0] == 0)
post("manager", "/ot/drums/admin/item", data={"act": "add", "did": str(d2), "name": "X"})
ok("a manager cannot edit the lists", not con.execute("SELECT 1 FROM otd_item WHERE name='X'").fetchone())
post("owner", "/ot/drums/admin/drum", data={"act": "drum_period", "did": str(ids[4]), "days": "3"})
ok("a drum's own period", con.execute("SELECT period_days FROM otd_drum WHERE id=?", (ids[4],)).fetchone()[0] == 3)
post("owner", "/ot/drums/admin/drum", data={"act": "period", "days": "10"})
ok("his period for all drums", con.execute("SELECT value FROM settings WHERE key='otd.period'").fetchone()[0] == "10")
post("owner", "/ot/drums/admin/people", data={"act": "add", "username": "Ramesh", "display": "Ramesh (OT)"})
ok("he adds an OT staff login -> it opens", get("ramesh", "/ot/drums").status_code == 200)
post("owner", "/ot/drums/admin/people", data={"act": "remove", "username": "ramesh"})
ok("he removes it -> 403", get("ramesh", "/ot/drums").status_code == 403)
post("owner", "/ot/drums/admin/people", data={"act": "add", "username": "ramesh", "display": "Ramesh"})
ok("he adds the same login again -> it opens", get("ramesh", "/ot/drums").status_code == 200)
j = get("manager", "/ot/drums/api/summary").get_json()
ok("summary: 6 drums, photos 1 of 56, short listed", j["drums"] == 6 and j["photos"] == [1, 56] and j["short"], j)
ok("summary not for staff logins", get("awdhesh", "/ot/drums/api/summary").status_code == 403)
# --- the bar
as_("owner")
with A.app.test_request_context("/"):
    items = A._s559_items(U["owner"])
ok("his bar carries 'OT drums' before Machines", [x[1] for x in items].index("OT drums") == [x[0] for x in items].index("assets_list") - 1, [x[1] for x in items])
with A.app.test_request_context("/"):
    WHO["u"] = U["manager"]; mi = A._s559_items(U["manager"])
ok("Shavez's bar carries it while on", any(x[1] == "OT drums" for x in mi))
con.execute("UPDATE settings SET value='off' WHERE key='otd.on'"); con.commit()
with A.app.test_request_context("/"):
    mi = A._s559_items(U["manager"])
ok("Shavez's bar does not carry it while off", not any(x[1] == "OT drums" for x in mi))
ok("no rupee on any drum page", "₹" not in body + b2 + adm)
n_fail = sum(1 for x, _ in R if not x)
print("FAILS %d of %d" % (n_fail, len(R)))
shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n_fail == 0 else 1)
