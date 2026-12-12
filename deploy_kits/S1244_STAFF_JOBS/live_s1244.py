#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1244.py -- S1244_STAFF_JOBS on the LIVE SHAPE: the live app folder with the kit's two files, on a COPY of the live assets.db
(sqlite backup, in a scratch folder on the box; removed after). On the COPY only: the tables are made and the three jobs seeded by the
mount; the switch is set ON in the copy so Sukhveer's pages can be drawn; his page, his count screen and the owner's page are drawn;
both doors answered. Prints item and place names and counts only -- no patient detail, no number of any person. The last line starts
'LIVE: ' (or 'LIVE FAILED: ').
    python3 -B live_s1244.py --live <the app folder> --shared <the shared folder> --files <folder holding the kit's files> --db <assets.db> [--fin <finance.db>] [--any]
    (--any: the rehearsal's made-up database has no generator / inverter places or counted items -- zero is allowed there)
"""
import os, re, shutil, sqlite3, subprocess, sys, tempfile

ARGS = sys.argv[1:]
TWO = ("scanapp_home.py", "staff_jobs.py")


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


if "--inner" not in ARGS:
    LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")
    work = tempfile.mkdtemp(prefix="s1244live_")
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
from flask import request as _rq                                     # noqa: E402
SJ = sys.modules.get("staff_jobs")
if SJ is None or not SJ.MOUNTED:
    print("LIVE FAILED: staff_jobs.py not mounted on the live shape")
    sys.exit(1)
db = sqlite3.connect(os.environ["ASSETS_DB"], timeout=30)
db.row_factory = sqlite3.Row


def fail(m):
    print("LIVE FAILED: " + m)
    sys.exit(1)


jobs = [r[0] for r in db.execute("SELECT key FROM sj_job WHERE active=1 ORDER BY sort")]
if jobs[:3] != ["diesel", "count", "battery"]:
    fail("the seeded jobs on the copy: %s" % jobs)
places = SJ.care_places(db)
print("  data battery places he looks after: " + (" . ".join(p["name"] for p in places) or "none"))
if not places and not ANY:
    fail("no generator / inverter place on the copy")
u = db.execute("SELECT id FROM users WHERE role='owner' AND active=1 ORDER BY id LIMIT 1").fetchone()
if u is None:
    fail("no owner login on the copy")
db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('sj.on', 'on')")    # the COPY only: his pages drawn as when you switch on
db.commit()
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = u[0]
    ss["epoch"] = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
_cu = ar.current_user
ar.current_user = lambda: ({"id": None, "username": "sukhveer", "display_name": "Sukhveer", "role": "reception", "active": 1}
                           if _rq.headers.get("X-Live-Staff") else _cu())
s = ar.app.test_client()
s.environ_base["HTTP_X_LIVE_STAFF"] = "1"
ro = c.get("/staff-jobs")
rm = s.get("/staff-jobs/mine")
rg = s.get("/staff-jobs/ginti")
if (ro.status_code, rm.status_code, rg.status_code) != (200, 200, 200):
    fail("pages answered owner %d, his %d, his count %d" % (ro.status_code, rm.status_code, rg.status_code))
g = rg.get_data(as_text=True)
names = re.findall(r'<span style="font-size:15px;line-height:1.25">([^<]+)<span', g)
print("  list his count screen: %d item%s -- %s" % (len(names), "" if len(names) == 1 else "s", " . ".join(n.strip() for n in names)[:600]))
if not names and not ANY:
    fail("his count screen has no item on the copy")
mine = rm.get_data(as_text=True)
if "महीने के काम" not in mine or "स्टेशनरी की गिनती" not in mine:
    fail("his page lacks its title or the count card")
import json                                                          # noqa: E402
lo, ls, tl = json.loads(c.get("/staff-jobs/api/line").get_data(as_text=True)), json.loads(s.get("/staff-jobs/api/line").get_data(as_text=True)), \
    json.loads(c.get("/staff-jobs/api/tile").get_data(as_text=True))
if "n" not in lo or "n" not in ls or "line" not in tl:
    fail("a door did not answer: %s %s %s" % (lo, ls, tl))
print("  list today on the copy: his line n %d '%s' . your line n %d . your tile '%s'" % (ls["n"], ls.get("text", ""), lo["n"], tl["line"]))
bat = c.get("/batteries").status_code
if bat != 200:
    fail("the Batteries page answered %d" % bat)
print("LIVE: the copy's tables made, 3 jobs seeded; %d battery place%s; %d count item%s; his page, his count screen, your page, both doors "
      "and the Batteries page draw" % (len(places), "" if len(places) == 1 else "s", len(names), "" if len(names) == 1 else "s"))
