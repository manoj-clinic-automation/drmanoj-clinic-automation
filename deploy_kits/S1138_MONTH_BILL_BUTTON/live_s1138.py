#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1138.py -- S1138's LIVE SHAPE: the real scan app with the kit's procroom.py, on a COPY of the live database (SQLite's backup API,
into a scratch folder; the live database is only read). In the copy only: a made-up owner login; his month end for every month with a
photo, his Procedure room page; the data step's DRY lines (which photos it WILL read slip by slip -- nothing is read here). Nothing is
sent; no reader, no paid call; the scratch is removed. The last line is the verdict the installer reads ("LIVE: ..." or "RED ...").

    python3 -B live_s1138.py --live <the app folder> --files <folder holding procroom.py> --db <assets.db>
"""
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ARGS = sys.argv[1:]


def opt(n, d=None):
    return ARGS[ARGS.index(n) + 1] if n in ARGS else d


LIVE, FILES, SRC = opt("--live", "/root/assetapp"), opt("--files"), opt("--db")

if "--inner" not in ARGS:
    work = tempfile.mkdtemp(prefix="s1138live_")
    try:
        app = os.path.join(work, "app")
        os.makedirs(app)
        for f in os.listdir(LIVE):
            p = os.path.join(LIVE, f)
            if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
                shutil.copy(p, os.path.join(app, f))
        shutil.copy(os.path.join(FILES, "procroom.py"), os.path.join(app, "procroom.py"))
        db = os.path.join(work, "assets.db")
        s = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True, timeout=30)
        d = sqlite3.connect(db)
        s.backup(d)
        d.close()
        s.close()
        for x in ("uploads", "key"):
            os.makedirs(os.path.join(work, x))
        open(os.path.join(work, "key", "anthropic.key"), "w").write("made-up-walk-key\n")
        env = dict(os.environ, ASSETS_DB=db, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "noshared"),
                   SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "anthropic.key"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                   CLINIC_PORTAL_DIR=os.path.join(work, "noportal"), FINANCE_LOCAL_URL="http://127.0.0.1:9")
        for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(k, None)
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app] + ARGS, env=env, cwd=work,
                           capture_output=True, text=True, timeout=600)
        sys.stdout.write(r.stdout)
        if r.returncode != 0 or os.environ.get("S1138_WALK_DEBUG"):
            print(r.stderr[-3000:])
        sys.exit(r.returncode)
    finally:
        shutil.rmtree(work, ignore_errors=True)

APPD = ARGS[ARGS.index("--inner") + 1]
_me = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") not in (_me,)]
sys.path.insert(0, APPD)
import asset_register as ar                                          # noqa: E402

pr = sys.modules.get("procroom")
if pr is None or getattr(pr, "K_S1138", "") != "S1138":
    print("RED the copy's app did not mount S1138's procroom.py")
    sys.exit(1)
pr.NO_THREAD = True
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=30)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO settings(key,value) VALUES('read.claude','off') ON CONFLICT(key) DO UPDATE SET value='off'")   # the copy: never a call
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('live_own_s1138','Live owner','owner','x',1)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='live_own_s1138'").fetchone()[0]
    ss["epoch"] = epoch
photos = [dict(r) for r in db.execute("SELECT * FROM proc_photo WHERE voided_at='' ORDER BY id")]
bad = []
for ym in sorted({p["ym"] for p in photos} | {pr._ym()}):
    r = c.get("/procroom/month", query_string={"ym": ym})
    h = r.get_data(as_text=True)
    n = len(re.findall(r'<tr data-photo="\d+"', h))
    tot = re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h[h.find("id=s635total"):h.find("</tr>", h.find("id=s635total"))])).strip()
    nb = len(re.findall(r'data-s1138="\d+"', h))
    ns = len(re.findall(r'data-s1138saved="\d+"', h))
    print("  month end %s: %d -- %d row%s . %s . buttons: to check %d, saved %d" % (ym, r.status_code, n, "" if n == 1 else "s", tot[-40:], nb, ns))
    if r.status_code != 200:
        bad.append("the month end %s %d" % (ym, r.status_code))
for p in photos:
    r = c.get("/procroom/month", query_string={"ym": p["ym"], "photo": p["id"]})
    print("  photo %d (%s, %s, %s%s): its screen %d" % (p["id"], p["ym"], p["orig_name"], p["read_state"], ", checked" if p["checked_at"] else "", r.status_code))
    if r.status_code != 200:
        bad.append("photo %d's screen %d" % (p["id"], r.status_code))
r = c.get("/procroom")
if r.status_code != 200:
    bad.append("his page %d" % r.status_code)
out = []
pr.s1137_reread(dbp, os.path.join(os.environ["ASSETS_UPLOADS"], pr.PHOTO_DIR), out=out.append, dry=True)
for l in out:
    print("  " + l)
if bad:
    print("RED the live shape: %s" % "; ".join(bad))
    sys.exit(1)
todo = sum(1 for l in out if "would be read" in l)
print("LIVE: his page and every month end 200; %d photo%s (%d not yet read slip by slip -- S1138 reads none)" % (len(photos), "" if len(photos) == 1 else "s", todo))
