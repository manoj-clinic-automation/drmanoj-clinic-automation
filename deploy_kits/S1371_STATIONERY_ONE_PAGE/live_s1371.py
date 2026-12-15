#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1371.py <assets.db> --live <app folder> --shared <shared folder> --files <folder with the new stationery.py> --step <step_s1371.py> --work <scratch>
Kit S1371 on a COPY of the live database (made in the scratch folder, removed by the installer): the data step applied, his page, the issue screen,
the names page and Shavez's page opened on the real rows, every item's stock compared, the step undone and compared again. The live file is only READ.
Prints the merge line and counts -- no row's content. The verdict is the LAST line: LIVE OK ... / LIVE RED <why>."""
import os, re, shutil, sqlite3, subprocess, sys
A = sys.argv
opt = lambda n: A[A.index(n) + 1]  # noqa: E731
if "--inner" not in A:
    work = os.path.join(opt("--work"), "live")
    app = os.path.join(work, "app")
    os.makedirs(app)
    for f in os.listdir(opt("--live")):
        p = os.path.join(opt("--live"), f)
        if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
            shutil.copy(p, os.path.join(app, f))
    shutil.copy(os.path.join(opt("--files"), "stationery.py"), os.path.join(app, "stationery.py"))
    cp = os.path.join(work, "assets.db")
    a, b = sqlite3.connect("file:%s?mode=ro" % A[1], uri=True, timeout=30), sqlite3.connect(cp)
    a.backup(b)
    a.close(); b.close()
    os.chmod(cp, 0o600)
    for d in ("up", "fin"):
        os.makedirs(os.path.join(work, d))
    open(os.path.join(work, "k"), "w").write("made-up\n")
    env = dict(os.environ, ASSETS_DB=cp, ASSETS_UPLOADS=os.path.join(work, "up"), SHARED_LIB_DIR=opt("--shared"), SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "k"),
               SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1", CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
               FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"), READER_WATCH_STUB=os.path.join(work, "r.l"),
               READER_WATCH_ALL_OFF=os.path.join(work, "off"))
    for k in ("SARVAM_API_KEY", "ANTHROPIC_API_KEY"):
        env.pop(k, None)
    r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--inner", app, cp, os.path.abspath(opt("--step"))], cwd=work, env=env, capture_output=True, text=True, timeout=600)
    out = [x for x in r.stdout.split("\n") if x.startswith(("merged:", "merge:", "name:", "LIVE"))]
    print("\n".join(out) if out and out[-1].startswith("LIVE") else "LIVE RED " + (r.stderr.strip().split("\n") or ["?"])[-1][:200])
    sys.exit(0)
i = A.index("--inner")
app, cp, stepf = A[i + 1:i + 4]
sys.path[:] = [app] + [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]


def step(w):
    return subprocess.run([sys.executable, "-B", stepf, cp, w, "--mod", app], capture_output=True, text=True, timeout=120).stdout.strip()


import asset_register as ar                                          # noqa: E402
ST = sys.modules["stationery"]
db = sqlite3.connect(cp, timeout=20)
db.row_factory = sqlite3.Row
names = {r["id"]: r["name"] for r in ST.item_rows(db)}
book = lambda: {k: round(v["stock"], 6) for k, v in ST.stock_book(db).items()}  # noqa: E731
b0 = book()
p1 = step("apply")
print(p1)
bad = [] if "APPLIED" in p1 else ["the data step: " + p1[-120:]]
z = {x["id"] for x in ST.item_rows(db) if ST.norm(x["name"]) in ("expense copy",) or ST.norm(x["name"]).startswith("small copy anmol 96 pages")}
b1 = book()
bad += ["stock moved: %s" % names.get(k) for k in b0 if k not in z and abs(b0[k] - b1.get(k, 0)) > 1e-6]
for k in ("stationery.one_page_staff", "stationery.issue_on", "stationery.many"):
    db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?, 'on')", (k,))
db.commit()
ep = (db.execute("SELECT value FROM settings WHERE key='auth_epoch'").fetchone() or [""])[0]
n = {}
for role, urls in (("owner", ("/stationery", "/stationery/diya", "/stationery/uses")), ("manager", ("/stationery/diya",))):
    u = db.execute("SELECT id FROM users WHERE role=? AND active=1 ORDER BY id LIMIT 1", (role,)).fetchone()
    if u is None:
        continue
    c = ar.app.test_client()
    with c.session_transaction() as s:
        s["uid"], s["epoch"] = u["id"], ep
    for x in urls:
        r = c.get(x)
        t = r.get_data(as_text=True)
        if r.status_code != 200 or ("id=s1371u" if x.endswith("uses") else "id=s1371reg") not in t:
            bad.append("%s %s %s" % (role, x, r.status_code))
        n[role + x] = t
m = re.search(r"<b>This month(?:'|&#39;)s issues</b><span>([^<]*)</span>", n.get("owner/stationery", ""))
p2 = step("undo")
b2 = book()
bad += ["undo: %s" % names.get(k) for k in b0 if abs(b0[k] - b2.get(k, 0)) > 1e-6]
print("LIVE RED " + "; ".join(bad)[:300] if bad else "LIVE OK %d items . this month: %s . %d names . undo exact" % (len(b0), m.group(1) if m else "?", n.get("owner/stationery/uses", "").count("class=chip")))
