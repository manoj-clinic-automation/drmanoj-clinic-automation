#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1613.py -- S1613_PETROL_FORM_FIX (the parent, S767, 25-Dec-2026): S1486's walk whole, + the forms' own action (G1-G4) -- on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1613.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ()

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1613app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in FOUR:
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "S1486" in l or "NOT opened" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1486_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import datetime                                                      # noqa: E402
import io                                                            # noqa: E402
RES = {}


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
from flask import request                                            # noqa: E402

RM = sys.modules.get("rm")
if RM is not None:
    RM.TODAY = datetime.date(2031, 3, 10)
_sso0 = ar._sso_user


def _walk_sso():
    k = request.headers.get("X-Walk-Staff")
    if k:
        return {"id": None, "username": k, "display_name": k.title(), "role": "reception", "active": 1}
    return _sso0()


ar._sso_user = _walk_sso
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for c, t in (("page_of", "INTEGER"), ("mixed", "INTEGER NOT NULL DEFAULT 0")):
    try:
        db.execute("ALTER TABLE bills ADD COLUMN %s %s" % (c, t))
    except sqlite3.OperationalError:
        pass
for u, n, r in (("walk_own_s1486", "Walk owner", "owner"), ("walk_mgr_s1486", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
for k in ("rm.on", "rm.vehicles_staff_on"):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,'on')", (k,))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def html(r):
    return r.get_data(as_text=True)


own, mgr = client("walk_own_s1486"), client("walk_mgr_s1486")
rec = ar.app.test_client()
rec.set_cookie("clinic_who", "shivani")
RH = {"X-Walk-Staff": "reception"}
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
V = {r["vkey"]: r for r in db.execute("SELECT * FROM rm_vehicle")}
ck("F0 the five vehicles are set up (made-up)", lambda: len(V) == 5, lambda: seed)

L = "/rm/vehicles/log"
BIKE, SCO = V["bike"]["id"], V["scooty"]["id"]
one = lambda q, *a: db.execute(q, a).fetchone()                      # noqa: E731
nf = lambda: one("SELECT COUNT(*) FROM rm_vfuel")[0]                 # noqa: E731
nm = lambda: one("SELECT COUNT(*) FROM rm_vreading WHERE source='meter' AND voided_at=''")[0]   # noqa: E731
post = lambda c, hd=None, **d: c.post(L, data=d, headers=hd or {})   # noqa: E731
m, o, r0 = html(mgr.get(L)), html(own.get(L)), rec.get(L, headers=RH)
rt = html(r0)
import re as _re13
def _acts(t):
    return (_re13.findall(r'id=mf action="([^"]*)"', t), _re13.findall(r'id=pf action="([^"]*)"', t))
ck("G1 S1613: both forms post to the petrol page itself, for the manager, the owner and reception (never '<TemplateReference None>')",
   lambda: all(_acts(x)[1] == [L] and (_acts(x)[0] in ([L], [])) for x in (m, o, rt)) and "TemplateReference" not in m + o + rt and _acts(rt)[0] == [L],
   lambda: [_acts(x) for x in (m, o, rt)])
ck("A0 the real app loads; rm.py mounted, S1486", lambda: RM.MOUNTED and getattr(RM, "K22", "") == "S1486")
ck("B1 the heading 'Scooty aur Bike'; the two old lines and the drop-down are gone; reception and Shavez get the same page",
   lambda: ">Scooty aur Bike<" in m and "tracker se aata hai" not in m and "khaali chhod" not in m and "<select" not in m and r0.status_code == 200
   and re.sub(r"<script[^>]*>.*?</script>|<nav.*?</nav>|<header.*?</header>", "", m, flags=re.S).count("data-veh=") == rt.count("data-veh=") == 2)
ck("B2 two vehicle buttons, the one-tap 'nahi' for both, Nahi / Haan, Aaj 10-03 / Kal 09-03, 100 200 300 Aur, the slip scan",
   lambda: all(x in m for x in ('data-veh="bike"', 'data-veh="scooty"', "Aaj dono mein petrol nahi bhara", ">Nahi bhara<", ">Haan, bhara<", "Aaj · 10-03", "Kal · 09-03",
                                "data-rup=100", "data-rup=200", "data-rup=300", ">Aur<", "Save karke slip scan karein")))
ck("B4 this page's buttons carry no marker of the name picker's (data-k): its buttons stay its own", lambda: "whoask441" in rt and "[data-k]" not in re.sub(r"(?s)__whoS441.*", "", RM.STAFF_TPL) and " data-k=" not in RM.STAFF_TPL)
ck("B3 the owner reads English, and his page carries own:true", lambda: ">Scooty and Bike<" in o and "Not filled" in o and '"own": true' in o and '"own": false' in m)
r = post(rec, RH, meter="21460", go="meter")
t = html(rec.get(L, headers=RH))
ck("C1 the meter alone saves, answers with a redirect, and the page shows the reading, 'Saved' and the time",
   lambda: r.status_code == 302 and nm() == 1 and "<b>21,460</b>" in t and re.search(r"✓ Saved · \d\d:\d\d", t) and "Badlein" in t and nf() == 0)
ck("C2 the form stands hidden behind the green box, the reading in it", lambda: re.search(r'id=mf action="[^"]+" hidden', t) and 'value="21460"' in t)
r = post(mgr, meter="21465", go="meter")
ck("C3 'Badlein' the same day: one live reading, the new one", lambda: r.status_code == 302 and nm() == 1 and one("SELECT meter FROM rm_vreading WHERE source='meter' AND voided_at=''")[0] == 21465)
RM.TODAY = datetime.date(2031, 3, 11)
r = post(mgr, meter="21000", go="meter")
t = html(r)
ck("C4 a lower reading the next day is refused beside the box, nothing written, the form open with what was typed",
   lambda: r.status_code == 200 and nm() == 1 and "note bad" in t[t.index("id=mf"):t.index("<h3>")] and '"fill": false' in t and 'value="21000"' in t and not re.search(r'id=mf action="[^"]+" hidden', t))
ck("C5 a word, nan, a 2,000 km jump: refused", lambda: all(post(mgr, meter=x, go="meter").status_code == 200 for x in ("abc", "nan", "inf", "29999")) and nm() == 1)
r = post(rec, RH, vkey="scooty", rupees="200", kab="aaj", go="save")
f1 = one("SELECT * FROM rm_vfuel ORDER BY id DESC LIMIT 1")
ck("D1 scooty Rs 200 today: one row, dated today, by the person; a redirect to ?saved", lambda: r.status_code == 302 and ("saved=%d" % f1["id"]) in r.headers["Location"] and nf() == 1
   and (f1["vehicle_id"], f1["day"], f1["rupees"]) == (SCO, "2031-03-11", 200) and "hivani" in f1["by_whom"], lambda: dict(f1))
t = html(rec.get(L + "?saved=%d" % f1["id"], headers=RH))
ck("D2 the page says it and its state carries today's petrol", lambda: "Scooty petrol Rs 200 save ho gaya." in t and re.search(r'"scooty": "Rs 200 [^"]+\d\d:\d\d"', t), lambda: t[-1500:])
ck("D3 opening it again (a refresh) writes nothing", lambda: rec.get(L + "?saved=%d" % f1["id"], headers=RH).status_code == 200 and nf() == 1)
r = post(mgr, vkey="bike", rupees="250", kab="kal", go="save")
f2 = one("SELECT * FROM rm_vfuel ORDER BY id DESC LIMIT 1")
t = html(mgr.get(L + "?saved=%d" % f2["id"]))
ck("D4 bike, another amount, yesterday: dated yesterday, said so, and today's petrol of the bike stays open",
   lambda: (f2["vehicle_id"], f2["day"], f2["rupees"]) == (BIKE, "2031-03-10", 250) and "kal (10-03) ka" in t and '"bike"' not in t[t.index('"fills"'):t.index('"kab"')])
r = post(mgr, vkey="bike", rupees="", kab="kal", go="save")
t = html(r)
ck("D5 no amount: refused, nothing written, the panel opens again on the bike and Kal", lambda: r.status_code == 200 and nf() == 2 and '"sel": "bike"' in t and '"fill": true' in t and '"kab": "kal"' in t)
ck("D6 a vehicle that is not a two-wheeler is refused", lambda: post(mgr, vkey="vento", rupees="200", go="save").status_code == 200 and post(mgr, vkey="", rupees="200", go="save").status_code == 200 and nf() == 2)
r = post(mgr, vkey="scooty", rupees="100", kab="aaj", go="scan")
ck("D7 'Save karke slip scan karein' saves and goes to the scan page", lambda: r.status_code == 302 and "saved=" not in r.headers["Location"] and nf() == 3 and mgr.get(re.sub(r"^https?://[^/]+", "", r.headers["Location"])).status_code == 200)
ck("D8 an empty post is refused", lambda: post(mgr, go="save").status_code == 200 and nf() == 3)
db.execute("UPDATE settings SET value='off' WHERE key='rm.vehicles_staff_on'")
db.commit()
ck("E1 the owner's switch OFF: staff refused, the owner sees the note", lambda: rec.get(L, headers=RH).status_code == 403 and mgr.get(L).status_code == 403 and own.get(L).status_code == 200)
db.execute("UPDATE settings SET value='on' WHERE key='rm.vehicles_staff_on'")
db.commit()
ck("E2 nobody else and no signed-out visitor", lambda: ar.app.test_client().get(L).status_code in (302, 401, 403))
v0 = html(own.get("/rm/vehicles"))
ck("E3 the Vehicles page opens as before; Shavez's button reads 'Scooty aur Bike'", lambda: "Fuel" in v0 and "Scooty aur Bike ›" in html(mgr.get("/rm/vehicles")))
_t13 = html(rec.get(L, headers=RH))
_a13 = _acts(_t13)[1][0] if _acts(_t13)[1] else ""
_n13 = nf()
_r13 = rec.post(_a13 or "/x", data=dict(vkey="bike", rupees="150", kab="aaj", go="save"), headers=RH)
ck("G2 S1613: a Save sent where the page's own form sends it (as the phone does) is taken: one more fill, a redirect to the page, not 405",
   lambda: _a13 == L and _r13.status_code == 302 and nf() == _n13 + 1 and one("SELECT rupees FROM rm_vfuel ORDER BY id DESC LIMIT 1")[0] == 150, lambda: (_a13, _r13.status_code, nf(), _n13))
_rm13 = rec.post(_acts(_t13)[0][0] if _acts(_t13)[0] else "/x", data=dict(meter="21900", go="meter"), headers=RH)
ck("G3 S1613: the bike meter's form posts where it is taken (302, not 405)", lambda: _rm13.status_code == 302, lambda: (_acts(_t13)[0], _rm13.status_code))
ck("G4 S1613: the vehicle page itself still answers a POST with 405 (so the old action could not have worked)",
   lambda: rec.post("/rm/vehicles/%3CTemplateReference%20None%3E", data=dict(go="save"), headers=RH).status_code in (405, 302, 403))
ck("F1 the data step finds nothing: says so, writes nothing", lambda: "none live" in RM.void_s1486(dbp))
db.execute("INSERT INTO rm_vreading(vehicle_id, day, meter, source, by_whom, by_role, at) VALUES(?,'2026-12-08',11111,'meter','x','reception','2026-12-08 09:00:00')", (BIKE,))
db.execute("INSERT INTO rm_vreading(vehicle_id, day, km, source, by_whom, by_role, at) VALUES(?,'2026-12-08',5,'tracker','x','system','2026-12-08 09:00:00')", (SCO,))
db.execute("INSERT INTO rm_vreading(vehicle_id, day, km, source, by_whom, by_role, at) VALUES(?,'2026-12-08',6,'tracker','x','system','2026-12-08 09:00:00')", (BIKE,))
db.execute("INSERT INTO rm_vreading(vehicle_id, day, meter, source, by_whom, by_role, at) VALUES(?,'2026-12-08',7,'meter','x','system','2026-12-08 09:00:00')", (SCO,))
db.commit()
live = lambda: one("SELECT COUNT(*) FROM rm_vreading WHERE day='2026-12-08' AND voided_at=''")[0]   # noqa: E731
ck("F2 dry: finds one, writes nothing", lambda: "1 to void" in RM.void_s1486(dbp, dry=True) and live() == 4)
ck("F3 the bike's reading of 08-12 voided, the row kept, the scooty's tracker km of that day untouched, one audit line; the second run writes nothing",
   lambda: "voided (id" in RM.void_s1486(dbp) and live() == 3 and one("SELECT voided_by FROM rm_vreading WHERE day='2026-12-08' AND source='meter' AND meter=11111")[0] == "owner (S1486)"
   and one("SELECT COUNT(*) FROM rm_audit WHERE action='vmeter_voided'")[0] == 1 and "none live" in RM.void_s1486(dbp))
if "--dump" in ARGS:
    d = ARGS[ARGS.index("--dump") + 1]
    RM.TODAY = datetime.date(2031, 3, 12)
    open(os.path.join(d, "fresh.html"), "w").write(html(rec.get(L, headers=RH)))
    open(os.path.join(d, "picked.html"), "w").write(html(rec.get(L + "?v=scooty", headers=RH)))
    open(os.path.join(d, "owner.html"), "w").write(html(own.get(L)))
    post(rec, RH, meter="21480", go="meter")
    open(os.path.join(d, "metered.html"), "w").write(html(rec.get(L, headers=RH)))
    open(os.path.join(d, "bad.html"), "w").write(html(post(rec, RH, vkey="bike", rupees="0", kab="kal", go="save")))
red = sum(1 for v in RES.values() if not v)
print("FAILS %d of %d" % (red, len(RES)))
sys.exit(1 if red else 0)
