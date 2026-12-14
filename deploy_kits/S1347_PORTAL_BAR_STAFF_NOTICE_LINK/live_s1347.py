#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1347.py -- S1347_PORTAL_BAR_STAFF_NOTICE_LINK on the LIVE SHAPE: the live app folder with the kit's two files, on a COPY of the live
assets.db (removed after). Finds Dr Bhawna's login (bhawna, active) in the copy and draws her Scan App home and scan page, and Dr Manoj's,
from it: hers carry the bar, his do not. Prints names and counts only. The last line starts 'LIVE: ' (or 'LIVE FAILED: ').
    python3 -B live_s1347.py --live <app> --shared <shared> --files <the kit's two files> --db <assets.db> [--fin <finance.db>] [--any]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("portal_bar.py", "reader_watch.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1347live_")
    try:
        os.chmod(work, 0o700)
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in TWO:
            shutil.copy(os.path.join(FILES, f), os.path.join(app, f))
        SHARED = opt("--shared")
        if SHARED:
            shutil.copytree(SHARED, os.path.join(work, "shared"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
        for d in ("uploads", "key", "fin"):
            os.makedirs(os.path.join(work, d))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        s = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True, timeout=30)
        d = sqlite3.connect(os.path.join(work, "assets.db"))
        s.backup(d)
        d.close()
        s.close()
        env = dict(os.environ, ASSETS_DB=os.path.join(work, "assets.db"), ASSETS_UPLOADS=os.path.join(work, "uploads"),
                   SHARED_LIB_DIR=os.path.join(work, "shared" if SHARED else "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"),
                   SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "noportal"),
                   FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "renewals_state.json"),
                   READER_WATCH_STATE=os.path.join(work, "rw_state.json"), READER_WATCH_STUB=os.path.join(work, "rw_sent.jsonl"),
                   READER_WATCH_ALL_OFF=os.path.join(work, "_off", "ALL_OFF"),
                   FINANCE_DB_FOR_STOCK=opt("--fin", "/root/finance/finance.db"), FINANCE_DB_FOR_SCANS=opt("--fin", "/root/finance/finance.db"))
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, work] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if r.returncode != 0 and "LIVE FAILED" not in r.stdout:
            print("LIVE FAILED: " + (r.stderr.strip().splitlines() or ["(no message)"])[-1][:200])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me, os.path.abspath("."))]
sys.path.insert(0, APPD)
try:
    import asset_register as ar
    PB = sys.modules.get("portal_bar")
    db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=20)
    db.row_factory = sqlite3.Row
    ep = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]

    def get(uname, p):
        row = db.execute("SELECT id FROM users WHERE username=? AND active=1", (uname,)).fetchone()
        if row is None:
            return None
        c = ar.app.test_client()
        with c.session_transaction() as ss:
            ss["uid"] = row[0]
            ss["epoch"] = ep
        r = c.get(p)
        return r.status_code, r.get_data(as_text=True).count('id="s1324bar"')

    bw = db.execute("SELECT role, active FROM users WHERE username='bhawna'").fetchone()
    print("  data: login bhawna %s" % ("role %s, active %s" % (bw["role"], bw["active"]) if bw else "NOT FOUND"))
    hers = {p: get("bhawna", p) for p in ("/", "/intake")}
    his = {p: get("manoj", p) for p in ("/", "/intake")}
    print("  list: Dr Bhawna %s . Dr Manoj %s (status, bars)" % (hers, his))
    import reader_watch as RW
    with ar.app.test_request_context("/"):
        lst = PB.who_list()
    print("  list: the bar's logins now (setting portal_bar.who %s): %s" % ("absent -> the default" if db.execute("SELECT 1 FROM settings WHERE key='portal_bar.who'").fetchone() is None else "present", ", ".join(lst)))
    print("  list: the reader's notice opens %s" % RW.URL)
    ok = (len(lst) == 9 and RW.URL == "/scanapp/admin#claude-reads" and PB is not None and PB.MOUNTED and all(v == (200, 1) for v in hers.values())
          and all(v is None or v[1] == 0 for v in his.values()))
    if ok:
        print("LIVE: the bar for 9 logins; Dr Bhawna's home and scan page each carry ONE bar; Dr Manoj's none; the notice opens /scanapp/admin#claude-reads")
    else:
        print("LIVE FAILED: mounted=%s hers=%s his=%s" % (bool(PB and PB.MOUNTED), hers, his))
        sys.exit(1)
except SystemExit:
    raise
except Exception as ex:                                              # noqa: BLE001
    print("LIVE FAILED: %r" % ex)
    sys.exit(1)
