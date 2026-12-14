#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1324_app.py -- S1324_SCANAPP_PORTAL_HOME_BAR on the REAL scan app: the live app folder copied into a scratch folder with the given
scanapp_home.py + portal_bar.py (TO -- or the live scanapp_home.py and no portal_bar.py for the control), on a fresh database the app
makes itself (it seeds the logins manoj and bhawna, made-up passwords) plus one made-up reception login. A made-up finance.db holds only
mj_setting. No patient, no row of his. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1324_app.py --live <the app folder> --shared <the shared folder> --files <folder holding the TO files> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("scanapp_home.py", "portal_bar.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "N1", "N2", "N3", "N4", "N5", "N6")              # the app; every answer that must stay as it was

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1324app_")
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
            if "NOT mounted" in l or "S1324" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1324_WALK_DEBUG"):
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
PB = sys.modules.get("portal_bar")
ar.app.add_url_rule("/walk-s1324-err", "walk_s1324_err",                  # a made-up error page WITH a <body> (the walk only)
                 ar.login_required(lambda: ("<!doctype html><html><head></head><body><p>made-up error</p></body></html>", 500,
                                            {"Content-Type": "text/html; charset=utf-8"})))
ck("A0 the real app loads", lambda: sys.modules.get("scanapp_home") is not None and sys.modules.get("sorting_desk") is not None)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('walk_mgr_s1324','Walk manager','manager','x',1)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


bh, mj, rc = client("bhawna"), client("manoj"), client("walk_mgr_s1324")
with ar.app.test_request_context():
    WJS = ar.url_for("scanner_widget_js")
BAR_LINE = '<div id="s1324bar"><a href="/portal/">'
BODY_NAMES = ["A1", "B1", "B2", "B3", "B4", "N1", "N2", "N3", "N4", "N5", "N6"]


def after_body(h):
    i = h.lower().find("<body")
    return h[h.index(">", i) + 1:] if i >= 0 else ""


def one_bar(h):
    return h.count('id="s1324bar"') == 1 and h.count('id="s1324css"') == 1 and after_body(h).startswith('<style id="s1324css">')


def body():
    ck("A1 portal_bar.py S1324 mounted from scanapp_home.py", lambda: PB is not None and PB.MOUNTED and PB.VERSION == "S1324")
    r = bh.get("/")
    h = r.get_data(as_text=True)
    ck("B1 Dr Bhawna, the Scan App home: ONE green bar right after <body>, 'Portal home' -> /portal/, the page title 'Scan App'",
       lambda: r.status_code == 200 and one_bar(h) and BAR_LINE in h and "Portal home</a><span>Scan App</span>" in h
       and "#0E6E5C" in h and "position:fixed;top:0" in h, lambda: (r.status_code, after_body(h)[:200]))
    r = bh.get("/intake")
    h = r.get_data(as_text=True)
    ck("B2 Dr Bhawna, the scan page: the bar, and the page's own BACK bar moved below it (top 64 px)",
       lambda: r.status_code == 200 and one_bar(h) and ".s440bar{top:64px!important}" in h and "s440intake" in h, lambda: (r.status_code, after_body(h)[:200]))
    r = bh.get("/desk/month")
    h = r.get_data(as_text=True)
    ck("B3 Dr Bhawna, a page of another module (The month): the bar", lambda: r.status_code == 200 and one_bar(h), lambda: r.status_code)
    r = bh.get("/renewals")
    h = r.get_data(as_text=True)
    ck("B4 Dr Bhawna, the renewals page: the bar, once", lambda: r.status_code != 200 or one_bar(h), lambda: r.status_code)
    for c, who in ((mj, "manoj"), (rc, "a manager")):
        for p in ("/", "/intake"):
            h = c.get(p).get_data(as_text=True)
            if "s1324" in h:
                ck("N1 another login (%s, %s): NO bar" % (who, p), lambda: False)
                return
    ck("N1 Dr Manoj and a manager, the home and the scan page: NO bar, nothing of S1324", lambda: True)
    r = bh.get("/renewals/one/api/count")
    ck("N2 Dr Bhawna, a JSON answer: as it was (JSON, no bar)", lambda: r.mimetype == "application/json" and "s1324" not in r.get_data(as_text=True)
       and r.get_json() is not None, lambda: (r.status_code, r.mimetype))
    r = bh.get(WJS)
    ck("N3 Dr Bhawna, the scanner script (shared with the finance app): not touched", lambda: r.status_code == 200 and "s1324" not in r.get_data(as_text=True)
       and "html" not in (r.mimetype or ""), lambda: (r.status_code, r.mimetype))
    r = bh.get("/healthz")
    ck("N4 Dr Bhawna, healthz: as it was", lambda: r.status_code == 200 and "s1324" not in r.get_data(as_text=True))
    r = ar.app.test_client().get("/intake")
    ck("N5 not signed in: the redirect to the login, no bar", lambda: r.status_code in (301, 302) and "s1324" not in r.get_data(as_text=True))
    r = bh.get("/no-such-page-s1324")
    r2 = bh.get("/walk-s1324-err")
    ck("N6 Dr Bhawna, error pages (a 404; a made-up 500 that has a <body>): as they were, no bar",
       lambda: r.status_code == 404 and "s1324bar" not in r.get_data(as_text=True) and r2.status_code == 500
       and "s1324" not in r2.get_data(as_text=True) and "made-up error" in r2.get_data(as_text=True), lambda: (r.status_code, r2.status_code))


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
