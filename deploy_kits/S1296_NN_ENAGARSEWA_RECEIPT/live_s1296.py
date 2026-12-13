#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1296.py -- S1296_NN_ENAGARSEWA_RECEIPT on the LIVE SHAPE: the live app folder with the kit's licences.py, on a COPY of the live
assets.db (removed after). Draws his Nagar Nigam taxes page with its properties box on the COPY.
No patient detail. The last line starts 'LIVE: ' (or 'LIVE FAILED: ').
    python3 -B live_s1296.py --live <app> --shared <shared> --files <the kit's licences.py folder> --db <assets.db> [--fin <finance.db>] [--any]
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
ONE = ("licences.py",)


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1296live_")
    try:
        os.chmod(work, 0o700)
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        for f in ONE:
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


LI = sys.modules.get("licences")
if not (LI and LI.MOUNTED and getattr(LI, "S1285_MOUNTED", False) and getattr(LI, "S1292", "") == "S1292" and getattr(LI, "S1296", "") == "S1296" and getattr(LI, "S1296_BOX_OK", False)):
    fail("licences / the S1279, S1285 or S1296 block not mounted on the live shape (or the box not as S1285 left it)")
LI.s1285_ensure(db)
rows = [x for x in db.execute("SELECT * FROM renewal_item WHERE closed=0 AND grp='Civic'") if LI.is_nn(x)]
if len(rows) != 1 and not ANY:
    fail("the Nagar Nigam taxes row is not found once (%d)" % len(rows))
o = db.execute("SELECT * FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
if o is None:
    if ANY:
        print("LIVE: no owner login on this made-up copy (rehearsal)")
        sys.exit(0)
    fail("no owner login on the copy")
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = o["id"]
    ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
got = "no row (rehearsal)"
if rows:
    r = c.get("/licences/%d" % rows[0]["id"])
    h = r.get_data(as_text=True)
    m = re.search(r"this year due: ([^<]*)</span>", h)
    if r.status_code != 200 or "id=s1285" not in h or "/nn/read" not in h or not m:
        fail("the Nagar Nigam page: status %s, the box %s" % (r.status_code, "drawn" if "id=s1285" in h else "NOT drawn"))
    if 'class="btn small" href="https://e-nagarsewaup.gov.in/"' not in h or "Proceed to Citizen Login" not in h or "ptms-citizen" not in h:
        fail("the Nagar Nigam page does not show e-NagarSewa's home page first with the steps")
    np = len(LI.props_of(db, rows[0]["id"]))
    owed = sum(1 for p in LI.props_of(db, rows[0]["id"]) if LI.arrears(db, p["id"], rows[0]))
    got = "Nagar Nigam page: properties box, %s; %d properties, %d with an earlier year owed; e-NagarSewa first with the steps" % (m.group(1), np, owed)
hm = c.get("/desk/month").get_data(as_text=True)
if "Insurance WhatsApp to the agents" not in hm or "Insurance WhatsApp to Namit" in hm:
    fail("the Switches card does not show the new words")
got += "; the card reads 'Insurance WhatsApp to the agents'"
r = c.get("/licences")
if r.status_code != 200 or "id=s1265up" not in r.get_data(as_text=True):
    fail("his licences list no longer opens with its box")
print("  pages " + got)
print("LIVE: %s; the list opens" % got)
