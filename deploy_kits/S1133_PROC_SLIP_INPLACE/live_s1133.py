#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1133.py -- S1133's LIVE SHAPE: the real scan app with the kit's procroom.py, on a COPY of the live database (SQLite's backup API,
into a scratch folder; the live database is only read). In the copy only: a made-up owner login; his page for every month that has a
waiting dealer slip, before and after the data step; the data step's own lines printed (what it WILL change on the box). Nothing is
sent; no reader, no paid call; the scratch is removed. The last line is the verdict the installer reads ("LIVE: ..." or "RED ...").

    python3 -B live_s1133.py --live <the app folder> --files <folder holding procroom.py> --db <assets.db>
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
    work = tempfile.mkdtemp(prefix="s1133live_")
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
        if r.returncode != 0 or os.environ.get("S1133_WALK_DEBUG"):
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
if pr is None or getattr(pr, "K_S1133", "") != "S1133":
    print("RED the copy's app did not mount S1133's procroom.py")
    sys.exit(1)
pr.NO_THREAD = True
dbp = os.environ["ASSETS_DB"]
db = sqlite3.connect(dbp, timeout=30)
db.row_factory = sqlite3.Row
db.execute("INSERT INTO users(username, display_name, role, password_hash, active) VALUES('live_own_s1133','Live owner','owner','x',1)")
db.commit()
epoch = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
c = ar.app.test_client()
with c.session_transaction() as ss:
    ss["uid"] = db.execute("SELECT id FROM users WHERE username='live_own_s1133'").fetchone()[0]
    ss["epoch"] = epoch


def look(tag):
    with ar.app.test_request_context():
        wp = pr.waiting_papers(db)
    months = sorted({(p["day"] or "")[:7] for p in wp if p["day"]} | {pr._ym()})
    bad, shown, lines = [], 0, 0
    for ym in months:
        r = c.get("/procroom", query_string={"ym": ym})
        h = r.get_data(as_text=True)
        if r.status_code != 200:
            bad.append("%s %d" % (ym, r.status_code))
            continue
        for p in wp:
            if (p["day"] or "")[:7] == ym:
                i = h.find('id="w%d"' % p["id"])
                blk = h[i:h.find("</details>", i)] if i >= 0 else ""
                if "/procroom/s1133/paper" in blk:
                    shown += 1
                    lines += len(re.findall(r'data-s1133line="\d+"><td>', blk))
                else:
                    bad.append("%s not open in place" % p["stamp"])
    print("  %s: months %s . waiting %d (%s) . open in place %d . lines offered %d%s" % (
        tag, ", ".join(months), len(wp), ", ".join(p["stamp"] for p in wp) or "none", shown, lines, (" . RED: " + "; ".join(bad)) if bad else ""))
    return bad, len(wp), shown


b1, n1, s1 = look("before the data step")
out = []
pr.s1133_rolls(dbp, out=out.append)
for l in out:
    print("  " + l)
b2, n2, s2 = look("after the data step")
r = c.get("/procroom/month", query_string={"ym": pr._ym()})
if b1 or b2 or r.status_code != 200 or not out or not out[-1].startswith(("S1133 data: done", "S1133 data: already done")):
    print("RED the live shape: %s" % "; ".join(b1 + b2 + (["the month end %d" % r.status_code] if r.status_code != 200 else []) + ([] if (out and out[-1].startswith(("S1133 data: done", "S1133 data: already done"))) else ["the data step: %s" % (out[-1:] or ["no line"])[0]])))
    sys.exit(1)
print("LIVE: his page 200 for every month with a waiting slip; %d waiting, %d open in place; %s" % (n2, s2, out[-1][len("S1133 data: "):]))
