#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1247.py -- S1248_SWITCHES_NO_AAJ_ROW on the LIVE SHAPE: the live app folder with the kit's two files, on a COPY of the live
assets.db (removed after). Draws his Switches card on The month page from the copy; prints the areas, the count ON / OFF and any switch the
net found that the register does not describe yet (keys only). The last line starts 'LIVE: ' (or 'LIVE FAILED: ').
    python3 -B live_s1247.py --live <app> --shared <shared> --files <the kit's two files> --db <assets.db> [--fin <finance.db>] [--any]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("switches.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1248live_")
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
ANY = "--any" in ARGS
import asset_register as ar                                          # noqa: E402
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
db.row_factory = sqlite3.Row


def fail(m):
    print("LIVE FAILED: " + m)
    sys.exit(1)


SW = sys.modules.get("switches")
if SW is None or not SW.MOUNTED:
    fail("switches.py not mounted on the live shape")
o = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
if o is None:
    fail("no owner login on the copy")
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = o[0]
    ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
r = c.get("/desk/month")
h = r.get_data(as_text=True)
if r.status_code != 200 or "Switches \u2014 every on / off in one place" not in h:
    fail("The month page answered %d without the new card" % r.status_code)
groups = SW.rows(db)
n = [s["on"] for g in groups for s in g["sw"]]
print("  list areas: " + " . ".join("%s %d" % (g["area"], len(g["sw"])) for g in groups))
found = [s["key"] for g in groups if g["area"].startswith("Found") for s in g["sw"]]
print("  list found by the net, not yet described: " + (", ".join(found) or "none"))
fr = SW.finance_rows()
print("  list finance app: " + " . ".join("%s %s" % (x["label"].split(" (")[0], "ON" if x["on"] else ("OFF" if x["on"] is False else "-")) for x in fr))
if "aaj?as=sukhveer" in h or len(fr) != 1:
    fail("the finance group still carries Sukhveer's list-line row")
if c.get("/").status_code != 200:
    fail("the front page did not draw")
print("LIVE: the card draws from the copy -- %d switches (%d ON, %d OFF), %d found by the net; the front page draws" % (len(n), sum(1 for x in n if x), sum(1 for x in n if not x), len(found)))
