#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1244_app.py -- S1244_STAFF_JOBS on the REAL scan app: the live app folder copied into a scratch folder with the given
scanapp_home.py + staff_jobs.py (TO -- or the live scanapp_home.py and no staff_jobs.py for the control), on a fresh database the app
makes itself. MADE-UP rows only (made-up stationery items, the seeded battery places, a far-future Monday; the staff login is the
app's own made-up user row with Sukhveer's username and the role the portal gives staff). No patient. Nothing leaves the process;
the scratch is removed.

    python3 -B walk_s1244_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the TO files> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("scanapp_home.py", "staff_jobs.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "H0", "H1", "C4")                                # green on the live files too: the app, the home, the Stationery page

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1244app_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in TWO:
            if os.path.exists(os.path.join(FILES, f)):
                shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
            elif os.path.exists(os.path.join(app, f)):
                os.remove(os.path.join(app, f))                      # the control: the file absent, as on the box today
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
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"), FINANCE_DB_FOR_STOCK=os.path.join(work, "fin", "finance.db"),
                   FINANCE_DB_FOR_SCANS=os.path.join(work, "fin", "finance.db"), SPINE_DB_FOR_SCANS=os.path.join(work, "fin", "none2.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        for l in r.stderr.splitlines():                              # notes first: the verdict stays the LAST line (the installer reads it)
            if "NOT mounted" in l or "S1244" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1244_WALK_DEBUG"):
            print(r.stderr[-4000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
WORK = ARGS[ARGS.index("--inner") + 2]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
import json, urllib.parse                                            # noqa: E402,E401
RES = {}
BODY_NAMES = []


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:400]) if (d and not ok) else ""))


F = sqlite3.connect(os.environ["FINANCE_DB_FOR_SCANS"])
F.executescript("CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);")
F.commit()
F.close()
import asset_register as ar                                          # noqa: E402
SJ = sys.modules.get("staff_jobs")
SH = sys.modules.get("scanapp_home")
ST = sys.modules.get("stationery")
BT = sys.modules.get("batteries")
MON = "2030-01-07"                                                   # a made-up Monday, far in the future
if SJ is not None:
    SJ.NOW = MON + " 10:00:00"
if ST is not None:
    import datetime as _dt
    ST.TODAY = _dt.date.fromisoformat(MON)
ck("A0 the real app loads (the scan-app home mounted)", lambda: SH is not None and SH.MOUNTED and ST is not None)
ck("A1 staff_jobs.py S1244 mounted from scanapp_home.py: its pages, its doors, Go to re-bound",
   lambda: SJ is not None and SJ.MOUNTED and SJ.VERSION == "S1244" and "s1217_jobs" in ar.app.view_functions)
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1244", "Walk owner", "owner"), ("walk_mgr_s1244", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.commit()
# A staff login reaches the app through the portal: _sso_user() gives it the synthetic 'reception' user with its own username.
# The walk has no portal secret, so it stands that user in on a request carrying the walk's own header -- the same dict, nothing else.
from flask import request as _rq                                     # noqa: E402
_cu_s1244 = ar.current_user


def _walk_current_user():
    w = _rq.headers.get("X-Walk-Staff")
    if w:
        return {"id": None, "username": w, "display_name": w.title(), "role": "reception", "active": 1}
    return _cu_s1244()


ar.current_user = _walk_current_user
IT = {}
for key, name, unit, kind, place in (("bag", "Made-up carry bag", "bundle", "counted", "clinic"),
                                     ("env", "Made-up envelope 11x14", "", "counted", "xray"),
                                     ("pad", "Made-up NK report pad", "", "counted", "lab"),
                                     ("reg", "Made-up register 104 page", "piece", "regular", "clinic")):
    cur = db.execute("INSERT INTO stationery_item(name, unit, active, made_by, made_at) VALUES(?,?,1,'walk','2030-01-01 09:00:00')", (name, unit))
    IT[key] = cur.lastrowid
    try:
        db.execute("INSERT OR REPLACE INTO stk_meta(item_id, kind, place, src, seq, set_by, set_at) VALUES(?,?,?,'',0,'walk','2030-01-01')",
                   (IT[key], kind, place))
    except sqlite3.Error:
        pass
try:
    db.execute("INSERT INTO stk_shelf(item_id, place, label, from_day, by_whom, at) VALUES(?, 'lab', 'Made-up CA register', '2030-01-01', 'walk', '')",
               (IT["reg"],))
    db.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,?,?,1,?,?,?,?)",
               (IT["bag"], 2, 0, 2, "2029-12-02", 1890000000.0, "walk", "2029-12-02 10:00:00"))
except sqlite3.Error:
    pass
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


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&").replace("&#39;", "'").replace("&#34;", '"').replace("&quot;", '"')


def js(r):
    try:
        return json.loads(r.get_data(as_text=True))
    except ValueError:
        return {}


def one(sql, a=()):
    return db.execute(sql, a).fetchone()


def place(seed):
    r = one("SELECT id FROM battery_place WHERE seed_key=?", (seed,))
    return r[0] if r else None


own, mgr = client("walk_own_s1244"), client("walk_mgr_s1244")
suk = ar.app.test_client()
suk.environ_base["HTTP_X_WALK_STAFF"] = "sukhveer"
anon = ar.app.test_client()
H = html(own.get("/"))
ck("H0 the scan-app home draws for the owner", lambda: own.get("/").status_code == 200)
ck("H1 the owner's Stationery page draws", lambda: own.get("/stationery").status_code == 200)
BODY_NAMES = ["J1", "O1", "S1", "S2", "S3", "S4", "S5", "W1", "W2", "M1", "L1", "D1", "D2", "B1", "B2", "B3", "B4", "C1", "C2", "C3", "C4", "C5",
              "L2", "O2", "O3", "K1", "P1", "P2", "O4", "T1", "T2", "T3", "G1", "X1"]


def setnow(v):
    if SJ is not None:
        SJ.NOW = v


def body():
    ck("J1 the three jobs seeded once (Monday diesel . the count . battery care)",
       lambda: [r[0] for r in db.execute("SELECT key FROM sj_job WHERE active=1 ORDER BY sort")] == ["diesel", "count", "battery"])
    h = html(own.get("/staff-jobs"))
    ck("O1 the owner's Staff jobs page: the title, Off for Sukhveer, the three jobs, Add a job",
       lambda: all(w in T(h) for w in ("Staff jobs — Sukhveer", "Off for Sukhveer", "Switch on for Sukhveer", "Monday morning",
                                       "The monthly stationery count", "Battery care", "+ Add a job", "Monday diesel by week")), lambda: T(h)[:400])
    r = suk.get("/staff-jobs/mine")
    ck("S1 Sukhveer's page while the switch is OFF: refused, in Hindi", lambda: r.status_code == 403 and "चालू नहीं" in html(r))
    ck("S2 his line door while OFF: n 0, no text", lambda: js(suk.get("/staff-jobs/api/line")) == {"ok": True, "n": 0, "text": ""})
    ck("S3 a manager: his page refused, the line door gives no n",
       lambda: mgr.get("/staff-jobs/mine").status_code == 403 and "n" not in js(mgr.get("/staff-jobs/api/line")) and mgr.get("/staff-jobs").status_code == 403)
    ck("S4 signed out: the line door 401 with no n; the page sends to the login",
       lambda: anon.get("/staff-jobs/api/line").status_code == 401 and "n" not in js(anon.get("/staff-jobs/api/line"))
       and anon.get("/staff-jobs/mine").status_code in (301, 302))
    ck("S5 Sukhveer cannot open the owner's page or switch", lambda: suk.get("/staff-jobs").status_code == 403
       and suk.post("/staff-jobs/switch", data={"to": "on"}).status_code == 403)
    setnow("2029-12-28 09:00:00")                                   # a made-up Friday: he switches it on
    own.post("/staff-jobs/switch", data={"to": "on"})
    ck("W1 the owner switches it on (the day noted)", lambda: (one("SELECT value FROM settings WHERE key='sj.on'") or [""])[0] == "on"
       and (one("SELECT value FROM settings WHERE key='sj.since'") or [""])[0] == "2029-12-28 09:00:00"
       and "On for Sukhveer" in T(html(own.get("/staff-jobs"))))
    ck("W2 nothing from before the switch-on is late: his line 0, yours 0, the jobs 'next'",
       lambda: js(suk.get("/staff-jobs/api/line")).get("n") == 0 and js(own.get("/staff-jobs/api/line")).get("n") == 0
       and "late" not in T(html(own.get("/staff-jobs"))).split("Due now · late · next")[1].split("Monday diesel by week")[0],
       lambda: (js(suk.get("/staff-jobs/api/line")), js(own.get("/staff-jobs/api/line"))))
    setnow(MON + " 10:00:00")
    m = html(suk.get("/staff-jobs/mine"))
    ck("M1 his page, as the mock-up: the title, Monday 07-01, the diesel card, the count, the three batteries",
       lambda: all(w in m for w in ("महीने के काम", "सोमवार 07-01", "सोमवार सुबह · जनरेटर का डीज़ल", "स्टेशनरी की गिनती",
                                    "जनरेटर (जेनसेट)", "क्लिनिक का इन्वर्टर", "घर का इन्वर्टर", "हर महीने (1 से 5 तारीख)",
                                    "अभी कोई रोज़ का काम नहीं", "काम हो जाने पर कार्ड हरा हो जाता है")), lambda: T(m)[:500])
    ck("L1 his line on Monday 10:00 (the 7th): three left -- diesel due, count and batteries late",
       lambda: js(suk.get("/staff-jobs/api/line")).get("n") == 3 and "महीने के काम: 3 बाकी" in js(suk.get("/staff-jobs/api/line")).get("text", ""),
       lambda: js(suk.get("/staff-jobs/api/line")))
    r = suk.post("/staff-jobs/diesel", data={"pct": "150"})
    ck("D2 a diesel of 150: refused, nothing saved", lambda: "e=e_pct" in r.headers.get("Location", "") and one("SELECT COUNT(*) FROM sj_diesel")[0] == 0)
    suk.post("/staff-jobs/diesel", data={"pct": "55"})
    m = html(suk.get("/staff-jobs/mine"))
    ck("D1 diesel 55 saved by Sukhveer: the row, the week done, his card green with it",
       lambda: one("SELECT pct, by_whom, day FROM sj_diesel")[:] == (55, "Sukhveer", MON) and "✓ इस हफ़्ते: 55%" in m)
    gen, cin, hin = place("gen_inv.generator"), place("gen_inv.clinic_inverter"), place("gen_inv.home_inverter")
    r = suk.post("/staff-jobs/battery", data={"place": gen, "state": "problem", "note": ""})
    ck("B1 'problem' with no line: refused, nothing saved", lambda: "e=e_note" in r.headers.get("Location", "") and one("SELECT COUNT(*) FROM sj_battery")[0] == 0)
    n0 = one("SELECT COUNT(*) FROM battery_upkeep WHERE place_id=? AND kind='water'", (cin,))[0]
    suk.post("/staff-jobs/battery", data={"place": cin, "water": "1", "terminal": "1", "state": "ok"})
    ck("B2 clinic inverter OK with water + terminals: the row, and the Batteries page's water upkeep done today",
       lambda: one("SELECT state, water, terminal FROM sj_battery WHERE place_id=?", (cin,))[:] == ("ok", 1, 1)
       and one("SELECT COUNT(*) FROM battery_upkeep WHERE place_id=? AND kind='water' AND done_on=?", (cin, MON))[0] == n0 + 1)
    suk.post("/staff-jobs/battery", data={"place": gen, "state": "problem", "note": "Made-up: terminal loose"})
    ck("B3 generator 'problem' with his line saved; the generator's start test is not marked",
       lambda: one("SELECT state, note FROM sj_battery WHERE place_id=?", (gen,))[:] == ("problem", "Made-up: terminal loose")
       and one("SELECT COUNT(*) FROM battery_upkeep WHERE place_id=? AND done_on=?", (gen, MON))[0] == 0)
    suk.post("/staff-jobs/battery", data={"place": hin, "state": "ok"})
    m = html(suk.get("/staff-jobs/mine"))
    ck("B4 all three marked: the battery card done this month; the generator shows his line",
       lambda: SJ.state(db_app(), SJ.jobs(db_app())[2])["state"] == "done" and "Made-up: terminal loose" in m)
    g = html(suk.get("/staff-jobs/ginti"))
    ck("C1 the count screen: the counted items with last stock / first count, the Lab shelf with '· Lab', not the regular item",
       lambda: all(w in T(g) for w in ("Mahine ki ginti", "January 2030", "Made-up carry bag", "pichhla stock 2 · bundle",
                                       "Made-up envelope 11x14", "pehli ginti", "Made-up CA register · Lab", "Ginti save karo"))
       and "Made-up register 104 page" not in T(g), lambda: T(g)[:500])
    r = suk.post("/staff-jobs/ginti", data={"c%d" % IT["bag"]: "abc"})
    ck("C2 a count of 'abc': said, nothing saved", lambda: "number nahi hai" in T(html(r)) and one("SELECT COUNT(*) FROM stationery_count")[0] == 1)
    r = suk.post("/staff-jobs/ginti", data={"c%d" % IT["bag"]: "1", "c%d" % IT["pad"]: "2400", "s%d" % IT["reg"]: "3"})
    ck("C3 his count saved: two counts (the pad's first = opening), the Lab shelf count, the month done, back to his page",
       lambda: r.status_code in (301, 302) and "m=count" in r.headers.get("Location", "")
       and one("SELECT counted, opening, by_whom FROM stationery_count WHERE item_id=? ORDER BY id DESC", (IT["bag"],))[:] == (1, 0, "Sukhveer")
       and one("SELECT opening FROM stationery_count WHERE item_id=?", (IT["pad"],))[0] == 1
       and one("SELECT counted FROM stk_shelf_count WHERE item_id=?", (IT["reg"],))[0] == 3
       and one("SELECT COUNT(*) FROM sj_done WHERE job_key='count' AND period='2030-01'")[0] == 1)
    ck("C4 the Stationery page still draws after his count (it reads the same counts)", lambda: own.get("/stationery").status_code == 200)
    ck("C5 the empty count: said, nothing saved", lambda: "Kuch likha nahi" in T(html(suk.post("/staff-jobs/ginti", data={}))))
    ck("L2 his line now: nothing left (n 0)", lambda: js(suk.get("/staff-jobs/api/line")) == {"ok": True, "n": 0, "text": ""},
       lambda: js(suk.get("/staff-jobs/api/line")))
    ol = js(own.get("/staff-jobs/api/line"))
    ck("O2 your line: 1 -- the generator's problem (the diesel came before noon, nothing late)",
       lambda: ol.get("n") == 1 and "1 battery problem (Generator)" in ol.get("text", ""), lambda: ol)
    ck("O3 your portal tile's line: '1 battery problem', n 1", lambda: js(own.get("/staff-jobs/api/tile")) == {"ok": True, "line": "1 battery problem", "n": 1},
       lambda: js(own.get("/staff-jobs/api/tile")))
    import importlib.util                                            # the console's way (S1079): a private name, the database read-only
    spec = importlib.util.spec_from_file_location("s1244_console_probe", os.path.join(APPD, "staff_jobs.py"))
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    probe.NOW = SJ.NOW
    ac = sqlite3.connect("file:%s?mode=ro" % dbp, uri=True, timeout=5)
    ck("K1 the console's read (this file loaded on its own, the database read-only): the same line as your door",
       lambda: probe.console_line(ac) == ol.get("text") and probe.console_line(ac).startswith("Sukhveer's jobs: 1 battery problem"),
       lambda: probe.console_line(ac))
    ac.close()
    b = html(own.get("/batteries"))
    ck("P1 your Batteries page carries his problem; the generator's place page too", lambda: "Sukhveer reported a problem" in b and "Made-up: terminal loose" in b
       and "Sukhveer reported a problem" in html(own.get("/batteries/place/%d" % gen))
       and "Sukhveer reported a problem" not in html(own.get("/batteries/place/%d" % cin)))
    h = html(own.get("/staff-jobs"))
    ck("P2 your Staff jobs page: the problem with Seen, diesel 55% this week, battery care marks, the count",
       lambda: all(w in T(h) for w in ("Battery problems (1)", "Seen — being fixed", "55%", "Problem", "OK", "water", "Last saved:")), lambda: T(h)[:600])
    rid = one("SELECT id FROM sj_battery WHERE place_id=? AND state='problem'", (gen,))[0]
    own.post("/staff-jobs/seen", data={"row": rid})
    ck("O4 Seen: the problem leaves your line, the tile and the Batteries page",
       lambda: js(own.get("/staff-jobs/api/line")).get("n") == 0 and "Sukhveer reported" not in html(own.get("/batteries")))
    own.post("/staff-jobs/add", data={"title_hi": "पंखे साफ़ करो", "title_en": "Made-up: clean the fans", "cadence": "week", "wday": "0"})
    m = html(suk.get("/staff-jobs/mine"))
    ck("T1 a job you add (weekly, Monday) is on his page with 'हो गया'", lambda: "पंखे साफ़ करो" in m and "हो गया" in m
       and js(suk.get("/staff-jobs/api/line")).get("n") == 1)
    key = one("SELECT key FROM sj_job WHERE kind='tap'")[0]
    suk.post("/staff-jobs/done", data={"job": key})
    ck("T2 his one tap: done this week, his line back to 0", lambda: one("SELECT COUNT(*) FROM sj_done WHERE job_key=?", (key,))[0] == 1
       and js(suk.get("/staff-jobs/api/line")).get("n") == 0)
    own.post("/staff-jobs/remove", data={"job": key})
    ck("T3 Remove: off his page; the seeded jobs cannot be removed",
       lambda: "पंखे साफ़ करो" not in html(suk.get("/staff-jobs/mine"))
       and (own.post("/staff-jobs/remove", data={"job": "diesel"}) is not None) and one("SELECT active FROM sj_job WHERE key='diesel'")[0] == 1)
    sd = sys.modules.get("sorting_desk")
    with ar.app.test_request_context("/"):
        u = one("SELECT * FROM users WHERE username='walk_own_s1244'")
        _p, _t, groups = sd._s838_parts(u)
    ck("G1 Go to (yours): 'Sukhveer's jobs' in group 4", lambda: any(t.strip()[:1] == "4" and any(x[1] == "Sukhveer's jobs" for x in rs) for t, rs in groups),
       lambda: [(t, [x[1] for x in rs]) for t, rs in groups])
    setnow("2030-01-14 13:00:00")                                   # the next Monday, after noon, no diesel
    ck("X1 next Monday 13:00 with no diesel: late on your line, due on his",
       lambda: js(own.get("/staff-jobs/api/line")).get("n") == 1 and "1 late (Monday morning)" in js(own.get("/staff-jobs/api/line")).get("text", "")
       and js(suk.get("/staff-jobs/api/line")).get("n") == 1, lambda: (js(own.get("/staff-jobs/api/line")), js(suk.get("/staff-jobs/api/line"))))


def db_app():
    c = sqlite3.connect(dbp, timeout=20)
    c.row_factory = sqlite3.Row
    return c


try:
    body()
except Exception as _ex:                                             # noqa: BLE001  (the control: staff_jobs.py absent)
    import traceback
    print("  body stopped: %r" % _ex)
    if os.environ.get("S1244_WALK_DEBUG"):
        traceback.print_exc(file=sys.stdout)
    for _n in BODY_NAMES:
        if _n not in RES:
            RES[_n] = False
            print("RED   %s (not reached)" % _n)
red = [k for k, ok in RES.items() if not ok]
if EXPECT_RED:
    must = [k for k in RES if k not in GREEN_BOTH]
    wrong = [k for k in must if RES[k]] + [k for k in GREEN_BOTH if k in RES and not RES[k]]
    print("CONTROL: %d went red as they must" % len(must) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    sys.exit(0 if not wrong else 1)
print("WALK: %d green, %d red" % (len(RES) - len(red), len(red)))
sys.exit(0 if not red else 1)
