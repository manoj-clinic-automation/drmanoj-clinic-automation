#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1325_app.py -- S1325_SWITCHES_WHAT_WENT_OUT on the REAL scan app: the live app folder copied into a scratch folder with the
given switches.py (TO -- or the live one for the control), on a fresh database the app makes itself, made-up logins, and a made-up
finance.db whose supplier_msg holds made-up messages (sent / waiting / not sent / 40 days old / a pharmacy one) with a made-up number
and text that must never show. No patient, no row of his. Nothing leaves the process; the scratch is removed.
    python3 -B walk_s1325_app.py --live <the app folder> --shared <the shared folder> --files <folder holding switches.py> [--expect-red]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("switches.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES = opt("--live", "/root/assetapp"), opt("--files")
EXPECT_RED = "--expect-red" in ARGS
GREEN_BOTH = ("A0", "W2", "W3", "W5", "W6", "W7")                     # the app; what must stay out; a manager; a fault leaves the card

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1325app_")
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
                        "INSERT INTO mj_setting(key, value, set_at, set_by) VALUES('gaadiyan.on', '1', '2030-01-01 09:00:00', 'walk');"
                        "CREATE TABLE supplier_msg(id INTEGER PRIMARY KEY, month TEXT NOT NULL, vendor_norm TEXT NOT NULL, vendor TEXT NOT NULL,"
                        " kind TEXT NOT NULL DEFAULT 'neft', ref INTEGER, channel TEXT NOT NULL DEFAULT 'whatsapp', to_number TEXT, body TEXT NOT NULL,"
                        " status TEXT NOT NULL, queued_at TEXT NOT NULL, sent_at TEXT, sent_by TEXT, attempts INTEGER NOT NULL DEFAULT 0,"
                        " last_error TEXT, last_try_at TEXT);")
        import datetime as _d
        _ist = _d.timezone(_d.timedelta(hours=5, minutes=30)); _n = _d.datetime.now(_ist)
        def _iso(days, h):
            return (_n - _d.timedelta(days=days)).replace(hour=h, minute=5, second=0, microsecond=0).isoformat()
        for v, k, st, q, s in (("Variety Stationers", "renewal", "sent", _iso(2, 10), _iso(2, 10)),
                               ("Yuvika Surgicals", "procroom", "queued", _iso(0, 9), None),
                               ("Variety Stationers", "stationery", "failed", _iso(1, 11), None),
                               ("Old Vendor Walk", "renewal", "sent", _iso(40, 10), _iso(40, 10)),
                               ("Pharma Dealer Walk", "neft", "sent", _iso(1, 12), _iso(1, 12))):
            f.execute("INSERT INTO supplier_msg(month, vendor_norm, vendor, kind, to_number, body, status, queued_at, sent_at) VALUES(?,?,?,?,?,?,?,?,?)",
                      (q[:7], v.lower(), v, k, "910000000000", "MADEUP-BODY-S1325 secret text", st, q, s))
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
            if "NOT mounted" in l or "S1325" in l:
                print("  stderr (walk note): " + l[:200])
        sys.stdout.write(r.stdout)
        if r.returncode not in (0, 1) or os.environ.get("S1325_WALK_DEBUG"):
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
SW = sys.modules.get("switches")
ck("A0 the real app loads", lambda: sys.modules.get("scanapp_home") is not None and sys.modules.get("sorting_desk") is not None and SW is not None)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
db.row_factory = sqlite3.Row
for u, n, r in (("walk_own_s1325", "Walk owner", "owner"), ("walk_mgr_s1325", "Walk manager", "manager")):
    db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES(?,?,?,'x',1)", (u, n, r))
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
FIN = os.environ["FINANCE_DB_FOR_SCANS"]
import datetime as _dt                                               # noqa: E402
_N = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=5, minutes=30)))


def dm(days):
    return (_N - _dt.timedelta(days=days)).strftime("%d-%m")


def client(uname):
    c = ar.app.test_client()
    with c.session_transaction() as ss:
        ss["uid"] = db.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()[0]
        ss["epoch"] = epoch
    return c


def T(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&").replace("&#39;", "'")


def card_of(h):
    i = h.find('id=s551switches')
    return T(h[i:i + 60000]) if i >= 0 else ""


own, mgr = client("walk_own_s1325"), client("walk_mgr_s1325")
BODY_NAMES = ["A1", "W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"]


def body():
    ck("A1 switches.py carries S1325 (the old switches stay: VERSION S1247)", lambda: getattr(SW, "S1325", False) is True and SW.VERSION == "S1247")
    h = own.get("/desk/month").get_data(as_text=True)
    m = card_of(h)
    want = ["%s · Yuvika Surgicals procedure room order waiting" % dm(0), "%s · Variety Stationers stationery order not sent" % dm(1),
            "%s · Variety Stationers renewal reminder sent" % dm(2)]
    pos = [m.find(w) for w in want]
    ck("W1 The month's card: 'What went out' -- newest first, each date . to whom . what . sent / waiting / not sent",
       lambda: "WHAT WENT OUT — THE RECEPTION PHONE, LAST 30 DAYS" in m.upper() and all(p >= 0 for p in pos) and pos == sorted(pos),
       lambda: (pos, m[m.upper().find("WHAT WENT OUT"):][:400]))
    ck("W2 left out: a message 40 days old; a pharmacy message (kind neft)", lambda: "Old Vendor Walk" not in h and "Pharma Dealer Walk" not in h)
    ck("W3 never on the page: the number, the message text", lambda: "910000000000" not in h and "0000000000" not in h and "MADEUP-BODY-S1325" not in h)
    m2 = card_of(own.get("/").get_data(as_text=True))
    ck("W4 the front page's card carries the same list", lambda: "What went out" in m2 and want[0] in m2)
    ck("W5 a manager: no card, no list", lambda: "s1325sent" not in mgr.get("/desk/month").get_data(as_text=True))
    keep = SW.FIN_DB
    try:
        SW.FIN_DB = FIN + ".none"
        h6 = own.get("/desk/month").get_data(as_text=True)
        con = sqlite3.connect(FIN + ".notable")
        con.execute("CREATE TABLE mj_setting(id INTEGER PRIMARY KEY, key TEXT, value TEXT, set_at TEXT, set_by TEXT)")
        con.commit(); con.close()
        SW.FIN_DB = FIN + ".notable"
        h7 = own.get("/desk/month").get_data(as_text=True)
        con = sqlite3.connect(FIN + ".old")
        con.execute("CREATE TABLE supplier_msg(id INTEGER PRIMARY KEY, vendor TEXT, kind TEXT, status TEXT, queued_at TEXT, sent_at TEXT)")
        con.execute("INSERT INTO supplier_msg(vendor, kind, status, queued_at, sent_at) VALUES('Old Vendor Walk','renewal','sent','2020-01-01T10:00:00','2020-01-01T10:00:00')")
        con.commit(); con.close()
        SW.FIN_DB = FIN + ".old"
        h8 = own.get("/desk/month").get_data(as_text=True)
    finally:
        SW.FIN_DB = keep
    ck("W6 no finance.db: the card as before, no list, no error", lambda: "id=s551switches" in h6 and "s1325sent" not in h6 and "Sorting desk for Shavez" in h6)
    ck("W7 a finance.db with no outbox table: the card as before, no list", lambda: "id=s551switches" in h7 and "s1325sent" not in h7)
    ck("W8 nothing in 30 days: 'Nothing has gone out in the last 30 days.'", lambda: "Nothing has gone out in the last 30 days." in T(h8) and "Old Vendor Walk" not in h8)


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
