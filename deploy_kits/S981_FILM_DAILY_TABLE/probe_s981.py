#!/usr/bin/env python3
"""probe_s981.py -- the live shape of kit S981 on a COPY of finance.db: the film pages drawn by the old and the new code, compared by
hash and status only (no page text is printed); the new daily table's differences summed against the page's own gaps (counts only).
Usage: probe_s981.py OLD_DIR NEW_DIR DB_COPY. Last line 'ALL PASS' when green."""
import sys, os, sqlite3, shutil, tempfile, hashlib, importlib
OLD, NEW, DB = sys.argv[1:4]
os.environ.update({"EVCHK_LIVE_DB": "/nonexistent/live.db", "RING_PORTAL_DIR": "/nonexistent/portal"})
from flask import Flask
res = {}
for side, path in (("old", OLD), ("new", NEW)):
    for m in ("xray_film", "day_check"):
        sys.modules.pop(m, None)
    sys.path.insert(0, path)
    xf = importlib.import_module("xray_film")
    sys.path.pop(0)
    tmp = tempfile.mkdtemp(prefix="p981_")
    cp = os.path.join(tmp, "c.db")
    s = sqlite3.connect(DB); d = sqlite3.connect(cp); s.backup(d); d.close(); s.close()
    con = sqlite3.connect(cp); con.row_factory = sqlite3.Row
    U = [{"user": "manoj", "roles": ["checker"]}]
    app = Flask("p980" + side); app.config["TESTING"] = True
    xf.init(app, lambda: con, lambda *r, **k: (U[0], None), None)
    c = app.test_client()
    out = {}
    for who, roles in (("manoj", ["checker"]), ("alisha", ["maker"])):
        U[0] = {"user": who, "roles": roles}
        for url in ("/finance/slips/film/log", "/finance/slips/film/subah", "/finance/slips/film/list"):
            r = c.get(url)
            body = r.get_data()
            out[(who, url)] = (r.status_code, hashlib.md5(body).hexdigest(), body.count(b"Daily film table") + body.count("Roz ka film hisaab".encode()))
    res[side] = out
    con.close(); shutil.rmtree(tmp, ignore_errors=True)
same = sum(1 for k in res["old"] if res["old"][k][:2] == res["new"][k][:2])
codes = sorted(set(v[0] for v in res["new"].values()))
tb_old = sum(res["old"][(w, "/finance/slips/film/log")][2] for w in ("manoj", "alisha"))
tb_new = sum(res["new"][(w, "/finance/slips/film/log")][2] for w in ("manoj", "alisha"))
print("LIVE film pages: status %s; the same bytes on %d of %d (only the two log pages may differ); daily tables old %d -> new %d (2 sizes x 2 logins)"
      % (codes, same, len(res["old"]), tb_old, tb_new))
diff = [k for k in res["old"] if res["old"][k][:2] != res["new"][k][:2]]
ok = codes == [200] and all(k[1] == "/finance/slips/film/log" for k in diff) and tb_old == 0 and tb_new == 4
print("ALL PASS" if ok else "NOT GREEN %s" % diff)
sys.exit(0 if ok else 1)
