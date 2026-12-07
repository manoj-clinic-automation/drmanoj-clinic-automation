#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1153_app.py -- S1153_PETROL_AAJ_KAL on the REAL scan app: the live app folder copied into a scratch folder with the given
rm.py (TO -- or the live one for the control), on a fresh database the app makes itself. Made-up rows only (dated 2031). Nothing leaves
the process; the scratch is removed.

    python3 -B walk_s1153_app.py --live <the app folder> --shared <the shared folder> --files <folder holding rm.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
FOUR = ("rm.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
# green on the live file too: the app loads, the vehicles, a form without the choice saves today (S1124), a bad choice = today
GREEN_BOTH = ("A0", "F0", "K3", "K7")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1153app_")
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
            if "NOT mounted" in l or "S1153" in l or "NOT opened" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1153_WALK_DEBUG"):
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
ck("A0 the real app loads; rm.py mounted", lambda: RM is not None and RM.MOUNTED)
ck("A1 rm.py is S1153; the Aaj / Kal choice placed on the staff screen", lambda: getattr(RM, "K10", "") == "S1153" and getattr(RM, "S1153_PLACED", False))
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
for u, n, r in (("walk_own_s1153", "Walk owner", "owner"), ("walk_mgr_s1153", "Walk manager", "manager")):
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


own, mgr = client("walk_own_s1153"), client("walk_mgr_s1153")
rec = ar.app.test_client()
rec.set_cookie("clinic_who", "shivani")
RH = {"X-Walk-Staff": "reception"}
seed = RM.seed_vehicles(dbp) if hasattr(RM, "seed_vehicles") else ""
V = {r["vkey"]: r for r in db.execute("SELECT * FROM rm_vehicle")}
ck("F0 the five vehicles are set up (made-up)", lambda: len(V) == 5, lambda: seed)
L = "/rm/vehicles/log"
last_f = lambda: db.execute("SELECT * FROM rm_vfuel ORDER BY id DESC LIMIT 1").fetchone()
m, o = html(mgr.get(L)), html(own.get(L))
ck("K1 the screen: 'Kab bhara?' with Aaj · 10-03 chosen and Kal · 09-03 (Shavez, Hinglish); 'When filled?' Today / Yesterday for the owner",
   lambda: "Kab bhara?" in m and "value=aaj checked>" in m and "Aaj · 10-03" in m and "Kal · 09-03" in m and "value=kal checked" not in m
   and "When filled?" in o and "Today · 10-03" in o and "Yesterday · 09-03" in o, lambda: m[m.find("Petrol bhara"):][:400])
r = mgr.post(L, data={"kab": "kal", "vkey": "scooty", "rupees": "200", "go": "save"})
a = last_f()
ck("K2 Kal + scooty Rs 200: saved for 09-03, and the screen says it is yesterday's", lambda: a["day"] == "2031-03-09" and a["rupees"] == 200
   and "Scooty petrol Rs 200 — kal (09-03) ka — save ho gaya." in html(r), lambda: (dict(a), html(r)[html(r).find("note"):][:200]))
r = mgr.post(L, data={"vkey": "bike", "rupees": "120", "go": "save"})
a = last_f()
ck("K3 a form without the choice saves for today, as S1124 did", lambda: a["day"] == "2031-03-10" and a["rupees"] == 120
   and "Bike petrol Rs 120 save ho gaya." in html(r), lambda: (dict(a), html(r)[html(r).find("note"):][:200]))
r = mgr.post(L, data={"kab": "kal", "meter": "5040", "vkey": "bike", "rupees": "150", "go": "save"})
a = last_f()
mr = db.execute("SELECT * FROM rm_vreading WHERE source='meter' AND voided_at='' ORDER BY id DESC LIMIT 1").fetchone()
ck("K4 Kal with the meter: the meter for today (10-03), the petrol for yesterday (09-03)", lambda: mr is not None and mr["day"] == "2031-03-10"
   and mr["meter"] == 5040 and a["day"] == "2031-03-09" and a["rupees"] == 150, lambda: (dict(mr) if mr else None, dict(a)))
r = mgr.post(L, data={"kab": "kal", "vkey": "scooty", "rupees": "180", "go": "scan"})
a = last_f()
FID = a["id"]
u = mgr.post("/rm/vehicles/fuel/%d/slipadd" % FID, data={"file": (io.BytesIO(b"%PDF-1.4 k"), "k.pdf")}, content_type="multipart/form-data")
g = html(mgr.get(L + "?saved=%d" % FID))
ck("K5 Kal, then scan: the scanner opens for that entry; back on the screen it says yesterday's, slip on", lambda: r.status_code == 302
   and r.headers.get("Location", "").endswith("/rm/vehicles/fuel/%d/scan" % FID) and a["day"] == "2031-03-09"
   and "Scooty petrol Rs 180 — kal (09-03) ka — save ho gaya. Slip lag gayi." in g, lambda: g[g.find("note"):][:200])
k = html(mgr.get(L + "?kab=kal"))
ck("K6 opened with ?kab=kal (the morning card's 'kal petrol'): Kal is chosen", lambda: "value=kal checked>" in k and "value=aaj checked" not in k)
r = mgr.post(L, data={"kab": "parso", "vkey": "scooty", "rupees": "90", "go": "save"})
a = last_f()
ck("K7 any other value is today's", lambda: a["day"] == "2031-03-10" and a["rupees"] == 90)
r = rec.post(L, data={"kab": "kal", "vkey": "bike", "rupees": "160", "go": "save"}, headers=RH)
a = last_f()
ck("K8 reception (the shared login, Shivani picked) enters yesterday's petrol: 09-03, as Shivani (Reception)", lambda: a["day"] == "2031-03-09"
   and a["rupees"] == 160 and a["by_whom"] == "Shivani (Reception)" and a["by_role"] == "reception", lambda: dict(a))
db.execute("INSERT INTO rm_vreading(vehicle_id, day, km, source, by_whom, by_role, at) VALUES(?, '2031-03-09', 50, 'tracker', 'tracker', 'system', 'x')", (V["scooty"]["id"],))
db.commit()
P = html(own.get("/rm/vehicles?ym=2031-03"))
i0 = P.find("id=s1151")
T = P[i0:P.find("</section>", i0)] if i0 >= 0 else ""
a9 = T.find(">Sun 09-03</td>")
r9 = T[T.rfind("<tr", 0, a9):T.find("</tr>", a9)] if a9 >= 0 else ""
ck("K9 his table (S1151) shows yesterday's entries on 09-03: scooty Rs 200 + Rs 180, bike Rs 150 + Rs 160", lambda: "Rs 200" in r9 and "Rs 180" in r9
   and "Rs 150" in r9 and "Rs 160" in r9, lambda: r9[:400])
pu = T[T.find(">Per unit</td>"):]
ck("K10 his table's per-unit line as the mock-up: scooty Rs 470 over 50 km = 'Rs 9.4 per km'; the bike (no km yet) a dash; never 'Rs 0.00'",
   lambda: "Rs 9.4 per km" in pu[:600] and "Rs 0.00" not in T and "—" in pu[:600], lambda: re.sub(r"<[^>]+>", " ", pu[:600]))
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
