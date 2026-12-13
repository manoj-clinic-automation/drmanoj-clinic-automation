#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1246.py -- S1246_GOTO_YOURS_ONLY on the LIVE SHAPE: the live app folder with the kit's two files, on a COPY of the live assets.db
(removed after). Draws Go to for his login and for a manager with lic.on ON (set in the COPY only) and prints where the two links sit.
No patient detail, no number. The last line starts 'LIVE: ' (or 'LIVE FAILED: ').
    python3 -B live_s1246.py --live <app> --shared <shared> --files <the kit's two files> --db <assets.db> [--fin <finance.db>] [--any]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("licences.py", "staff_jobs.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1246live_")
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


sd = sys.modules.get("sorting_desk")
LI, SJ = sys.modules.get("licences"), sys.modules.get("staff_jobs")
if not (LI and LI.MOUNTED and SJ and SJ.MOUNTED):
    fail("licences / staff_jobs not mounted on the live shape")
o = db.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
m = db.execute("SELECT * FROM users WHERE role='manager' AND active=1 ORDER BY id LIMIT 1").fetchone()
if o is None:
    if ANY:
        print("LIVE: no owner login on this made-up copy (rehearsal)")
        sys.exit(0)
    fail("no owner login on the copy")
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('lic.on', 'on')")    # the COPY only
db.commit()


def where(u, label):
    with ar.app.test_request_context("/"):
        _p, _t, gs = sd._s838_parts(u)
    return [t.strip() for t, rs in gs for x in rs if x[1] == label]


wl, ws = where(o, "Licences & agreements"), where(o, "Sukhveer's jobs")
if wl != ["5 · Yours only"] or ws != ["5 · Yours only"]:
    fail("his Go to: licences %s, Sukhveer's jobs %s" % (wl, ws))
ml = where(m, "Licences & agreements") if m is not None else []
if m is not None and any(t.startswith("5") for t in ml):
    fail("a manager's licences link under 'Yours only': %s" % ml)
print("  list his Go to: Licences & agreements and Sukhveer's jobs in 5 · Yours only; a manager (lic.on in the copy): %s" % (", ".join(ml) or "none"))
print("LIVE: his two links in 5 · Yours only; a manager's licences link %s" % (("in " + ml[0]) if ml else "not drawn"))
