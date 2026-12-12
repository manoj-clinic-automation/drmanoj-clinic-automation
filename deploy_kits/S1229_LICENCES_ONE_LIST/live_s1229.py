#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1229.py -- S1229_LICENCES_ONE_LIST on the LIVE SHAPE: the live app folder with the kit's two files, on a COPY of the live
assets.db (sqlite backup, in a scratch folder on the box; removed after). The data step is run on the COPY (never the live database);
then the owner's list is drawn from it. Prints licence names, places and counts only -- no patient detail, no number. Every row his
answers name must be found exactly once (else LIVE FAILED: nothing is installed). The last line starts 'LIVE: ' (or 'LIVE FAILED: ').
    python3 -B live_s1229.py --live <the app folder> --shared <the shared folder> --files <folder holding the kit's files> --db <assets.db> [--fin <finance.db>] [--any]
    (--any: the rehearsal's made-up database has none of his rows -- 'not found' is allowed there)
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("scanapp_home.py", "licences.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1229live_")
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
LI = sys.modules.get("licences")
if LI is None or not LI.MOUNTED:
    print("LIVE FAILED: licences.py not mounted on the live shape")
    sys.exit(1)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
db.row_factory = sqlite3.Row
n, lines = LI.heal_s1229(db)
db.commit()
print("\n".join("  data " + l.strip() for l in lines[:-1]))
bad = [l for l in lines if "NOT FOUND" in l]
if bad and not ANY:
    print("LIVE FAILED: on the copy, %d of his rows not found exactly once: %s" % (len(bad), "; ".join(b.strip()[:60] for b in bad)))
    sys.exit(1)
n2, _l2 = LI.heal_s1229(db, dry=True)
if n2:
    print("LIVE FAILED: a second run on the copy would change %d more" % n2)
    sys.exit(1)
u = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
if u is None:
    print("LIVE FAILED: no owner login on the copy")
    sys.exit(1)
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = u[0]
    ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
r = c.get("/licences")
if r.status_code != 200:
    print("LIVE FAILED: the list answered %d" % r.status_code)
    sys.exit(1)
h = r.get_data(as_text=True)
t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).replace("&amp;", "&")
groups = re.findall(r"<summary>([^<]+) <span class=m>\((\d+)\)</span></summary>", h)
print("  list " + " . ".join("%s %s" % (g.strip(), k) for g, k in groups))
items = db.execute("SELECT id FROM renewal_item WHERE closed=0").fetchall()
fails = 0
for it in items:
    if c.get("/licences/%d" % it[0]).status_code not in (200, 404):
        fails += 1
if fails:
    print("LIVE FAILED: %d licence page(s) did not draw" % fails)
    sys.exit(1)
add = c.get("/licences/add").status_code
ren = c.get("/renewals?all=1")
ok = add == 200 and ren.status_code == 200 and "id=s1229link" in ren.get_data(as_text=True)
if not ok:
    print("LIVE FAILED: add %d, renewals %d" % (add, ren.status_code))
    sys.exit(1)
print("LIVE: %d change%s on the copy (a second run 0); the list draws %d group%s; %d open rows' pages draw; Add and the renewals link OK"
      % (n, "" if n == 1 else "s", len(groups), "" if len(groups) == 1 else "s", len(items)))
