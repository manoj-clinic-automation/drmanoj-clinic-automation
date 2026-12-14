#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1347_app.py -- S1347_PORTAL_BAR_STAFF_NOTICE_LINK on the REAL scan app: the live app folder copied into a scratch folder with the
given portal_bar.py + reader_watch.py (TO -- or the live ones for the control), on a fresh database the app makes itself (it seeds manoj and
bhawna) plus made-up logins named as staff; the notice's two roads caught in the process (a made-up push road, a made-up ntfy address).
No patient, no row of his, no phone reached. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1347_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the TO files> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("portal_bar.py", "reader_watch.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "B2", "N1", "R3")                                # the app; Dr Bhawna as before; others none; the anchor

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1347app_")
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
        f = sqlite3.connect(os.path.join(work, "fin", "finance.db"))
        f.executescript("CREATE TABLE purchase_scan_link(id INTEGER PRIMARY KEY, asset_bill_id INTEGER, bill_id INTEGER);"
                        "CREATE TABLE mj_setting(id INTEGER PRIMARY KEY, key TEXT NOT NULL, value TEXT NOT NULL, set_at TEXT NOT NULL, set_by TEXT NOT NULL);"
                        "INSERT INTO mj_setting(key, value, set_at, set_by) VALUES('gaadiyan.on', '1', '2030-01-01 09:00:00', 'walk');")
        f.commit()
        f.close()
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
        for l in r.stderr.splitlines():
            if "NOT mounted" in l or "S1347" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1347_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
RES = {}
BODY_NAMES = []


def ck(name, fn, detail=None):
    try:
        ok = bool(fn())
        d = "" if ok or detail is None else detail()
    except Exception as e:                                           # noqa: BLE001
        ok, d = False, repr(e)
    RES[name.split(" ")[0]] = ok
    print(("GREEN " if ok else "RED   ") + name + ((" -- " + str(d)[:300]) if (d and not ok) else ""))


import asset_register as ar                                          # noqa: E402
import types                                                         # noqa: E402
PB = sys.modules.get("portal_bar")
ck("A0 the real app loads", lambda: sys.modules.get("scanapp_home") is not None and PB is not None and PB.MOUNTED)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u in ("shivani", "sukhveer", "walk_mgr_s1347"):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,'manager','x',1)", (u, u.title()))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def bars(c, p):
    r = c.get(p)
    return r.status_code, r.get_data(as_text=True).count('id="s1324bar"')


def put(v):
    if v is None:
        db.execute("DELETE FROM settings WHERE key='portal_bar.who'")
    else:
        db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('portal_bar.who', ?)", (v,))
    db.commit()


sh, sk, bh, mj, mg = client("shivani"), client("sukhveer"), client("bhawna"), client("manoj"), client("walk_mgr_s1347")
BODY_NAMES = ["A1", "B1", "B2", "B3", "N1", "N2", "R1", "R2", "R3"]


def body():
    ck("A1 portal_bar.py carries S1347 (VERSION stays S1324)", lambda: getattr(PB, "S1347", False) is True and PB.VERSION == "S1324")
    put(None)
    ck("B1 no setting: the nine by default -- Shivani's scan page and Sukhveer's home carry ONE bar",
       lambda: bars(sh, "/intake") == (200, 1) and bars(sk, "/") == (200, 1), lambda: (bars(sh, "/intake"), bars(sk, "/")))
    put("bhawna, shivani, alisha, shavez, sukhveer, ranjit, sandeep, surendra, vikky")
    ck("B2 the setting as the install writes it: Dr Bhawna's home and scan page, one bar each",
       lambda: bars(bh, "/") == (200, 1) and bars(bh, "/intake") == (200, 1))
    put("bhawna shivani")
    r1, r2 = bars(sh, "/intake"), bars(sk, "/")
    put("")
    r3 = bars(bh, "/")
    put("bhawna, shivani, alisha, shavez, sukhveer, ranjit, sandeep, surendra, vikky")
    ck("B3 the setting rules: narrowed to 'bhawna shivani' -> Sukhveer none, Shivani one; emptied -> nobody",
       lambda: r1 == (200, 1) and r2 == (200, 0) and r3 == (200, 0), lambda: (r1, r2, r3))
    ck("N1 Dr Manoj and a login not on the list: no bar", lambda: bars(mj, "/")[1] == 0 and bars(mj, "/intake")[1] == 0 and bars(mg, "/")[1] == 0)
    from flask import g                                              # noqa: PLC0415
    with ar.app.test_request_context("/intake"):
        g.user = {"id": None, "username": "Sandeep", "display_name": "Sandeep", "role": "reception", "active": 1}
        who = PB._who()
        lst = getattr(PB, "who_list", lambda: ())()
    ck("N2 a staff login from the portal (no local row, as reception arrives): read by name and on the list",
       lambda: who == "sandeep" and "sandeep" in lst, lambda: (who, lst))
    import reader_watch as rw                                        # noqa: PLC0415
    got = {}
    fake = types.ModuleType("ring_common")
    fake.push_user = lambda u, p: (got.setdefault("p", p), (1, 0))[1]
    sys.modules["ring_common"] = fake
    os.environ.pop("READER_WATCH_STUB", None)                         # the walk's own catch: the two made-up roads below
    rw._is_live = lambda: True
    ok1 = rw.send("Scan app - walk", "walk body", "manoj")
    p = got.get("p") or {}
    ck("R1 the push carries data.url = the page the notice is about (/scanapp/admin#claude-reads), and url the same",
       lambda: ok1[0] and (p.get("data") or {}).get("url") == "/scanapp/admin#claude-reads" and p.get("url") == "/scanapp/admin#claude-reads",
       lambda: (ok1, {k: p.get(k) for k in ("url", "data")}))
    fake.push_user = lambda u, p: (0, 1)
    rw._ntfy_url = lambda: "http://made-up.invalid/walk"
    import urllib.request as ur                                      # noqa: PLC0415
    seen = {}
    old_open = ur.urlopen
    ur.urlopen = lambda req, timeout=None: (seen.setdefault("req", req), types.SimpleNamespace(read=lambda: b""))[1]
    try:
        ok2 = rw.send("Scan app - walk", "walk body", "manoj")
    finally:
        ur.urlopen = old_open
    q = seen.get("req")
    ck("R2 no phone took it: the ntfy copy carries Click = https://followup.dr-manoj.in/scanapp/admin#claude-reads",
       lambda: q is not None and q.get_header("Click") == "https://followup.dr-manoj.in/scanapp/admin#claude-reads",
       lambda: (ok2, q and q.header_items()))
    h = mj.get("/admin").get_data(as_text=True)
    ck("R3 the admin page has the section the link opens (id=claude-reads)", lambda: "id=claude-reads" in h)


try:
    body()
except Exception as _ex:                                             # noqa: BLE001
    print("  body stopped: %r" % _ex)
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
