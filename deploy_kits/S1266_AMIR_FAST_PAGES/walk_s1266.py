#!/usr/bin/env python3
"""S1266_AMIR_FAST_PAGES walk. python walk_s1266.py <finance dir under test> <finance.db copy> [--control]
Each probe runs in a FRESH process (a fresh gunicorn worker) on its own copy of the database and its own side-cache folder."""
import json, os, shutil, subprocess, sys, tempfile, time


def ctree(a, b):
    if os.path.isdir(a):
        shutil.copytree(a, b)
    else:
        os.makedirs(b, exist_ok=True)


FIN, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
ME = os.path.abspath(__file__)

PROBE = r'''
import json, os, sqlite3, sys, time
FIN, DB, CACHE, act = sys.argv[1:5]
os.environ["FINANCE_CACHE_DIR"] = CACHE
sys.path.insert(0, FIN); os.chdir(FIN)
import flask
import stock_app as SA
calls = [0]
if hasattr(SA, "_report_cached_before_s1266"):
    _o = SA._report_cached_before_s1266
    def cnt(con, cid):
        calls[0] += 1
        return _o(con, cid)
    SA._report_cached_before_s1266 = cnt
else:
    _o = SA._pad_report_data
    def cnt(con, cid):
        calls[0] += 1
        return _o(con, cid)
    SA._pad_report_data = cnt
con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
root = int(con.execute("SELECT MAX(count_id) FROM stock_voucher_line").fetchone()[0])
out = {}
if act == "warm":
    rc = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); rc.row_factory = sqlite3.Row
    out["got"] = SA.s1266_warm(rc, root) if hasattr(SA, "s1266_warm") else "no_warmer"
elif act == "report":
    t = time.time(); d = SA._report_cached(con, root); out["secs"] = round(time.time() - t, 3)
    out["sig"] = json.dumps(d, sort_keys=True, default=str)
elif act == "oldreport":
    d = _o(con, root) if not hasattr(SA, "_report_cached_before_s1266") else SA._pad_report_data(con, root)
    out["sig"] = json.dumps(d, sort_keys=True, default=str)
elif act == "stage":
    out["sig"] = json.dumps(SA.amir_stage(con, root), sort_keys=True, default=str)
elif act == "amirday":
    import amir_day as A
    app = flask.Flask("w")
    ts = []
    with app.test_request_context("/finance/amir/step/1"):     # the worker's one-off first imports (a live worker has them already)
        A.ensure(con); A.settle(con, A.state(con, "2026-12-13", "amir", step=1))
    for n in (1, 2, 5, 7):
        with app.test_request_context("/finance/amir/step/%d" % n):
            t = time.time(); A.ensure(con); S = A.state(con, "2026-12-13", "amir", step=n); A.settle(con, S); ts.append(round(time.time() - t, 3))
    out["secs"] = ts
out["calls"] = calls[0]
print("JSON:" + json.dumps(out))
'''


def probe(act, db, cache, env_extra=None):
    env = dict(os.environ)
    env.setdefault("ORDER_PUSH_STUB", os.path.join(tempfile.gettempdir(), "s1266_walk_push_stub.jsonl"))   # a walk never pushes to a phone
    env.update(env_extra or {})
    p = subprocess.run([sys.executable, "-B", "-c", PROBE, FIN, db, cache, act], capture_output=True, text=True, timeout=170, env=env)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON:"):
            return json.loads(ln[5:])
    return {"error": (p.stderr or p.stdout)[-400:]}


def fresh(tag):
    d = tempfile.mkdtemp(prefix="w1266_%s_" % tag)
    db = os.path.join(d, "finance.db"); shutil.copy(DB, db)
    cache = os.path.join(d, "_cache")
    return d, db, cache


R = []
def check(name, ok, detail=""):
    R.append((name, bool(ok)))
    print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))


def md5(p):
    import hashlib
    return hashlib.md5(open(p, "rb").read()).hexdigest()[:8]


# C1 the warmer builds, and leaves finance.db byte-identical
d, db, cache = fresh("c1"); m0 = md5(db)
w = probe("warm", db, cache)
check("C1 warmer builds the report, finance.db unchanged", w.get("got") == "built" and md5(db) == m0, "%s %s" % (w, md5(db) == m0))
# C2 another fresh worker gets it from the shared file: no build, fast
r = probe("report", db, cache)
check("C2 a second worker reads the shared report (0 builds, < 0.5 s)", r.get("calls") == 0 and r.get("secs", 9) < 0.5, "calls=%s secs=%s" % (r.get("calls"), r.get("secs")))
# C3 the shared report equals the old road's report, field for field
o = probe("oldreport", db, os.path.join(d, "_nocache"))
check("C3 shared report == the old road's report", r.get("sig") and r.get("sig") == o.get("sig"), "len %s/%s" % (len(r.get("sig") or ""), len(o.get("sig") or "")))
# C4 amir_stage's answer is the same with and without the shared file (two copies of the db: amir_stage writes its events)
d4, db4, c4 = fresh("c4"); ctree(cache, c4)
s_new = probe("stage", db4, c4)
d5, db5, c5 = fresh("c5")
os.makedirs(os.path.join(FIN, "_off"), exist_ok=True); open(os.path.join(FIN, "_off", "S1266_OFF"), "w").close()
s_old = probe("stage", db5, c5)
os.remove(os.path.join(FIN, "_off", "S1266_OFF"))
check("C4 amir_stage's answer unchanged (shared vs old road)", s_new.get("sig") and s_new.get("sig") == s_old.get("sig") and s_new.get("calls") == 0,
      "new calls=%s old calls=%s" % (s_new.get("calls"), s_old.get("calls")))
# C5 a new Marg feed row -> the shared report is NOT used; rebuilt
d6, db6, c6 = fresh("c6"); ctree(cache, c6)
import sqlite3
cx = sqlite3.connect(db6); cx.execute("INSERT INTO stock_feed (as_on, source, item, qty, received_at) VALUES ('2026-12-13','walk','WALK ITEM',1,'2099-01-01T00:00:00')"); cx.commit(); cx.close()
r6 = probe("report", db6, c6)
r6b = probe("report", db6, c6)
check("C5 a new feed throws the shared report away, the next worker reads the rebuilt one", r6.get("calls") == 1 and r6b.get("calls") == 0, "calls %s then %s" % (r6.get("calls"), r6b.get("calls")))
# C6 600 s at most
d7, db7, c7 = fresh("c7"); ctree(cache, c7)
try:
    cx = sqlite3.connect(os.path.join(c7, "report_cache_s1266.db")); cx.execute("UPDATE rc SET at = at - 601"); cx.commit(); cx.close()
except sqlite3.Error as e:
    print("     (no shared file to age: %s)" % e)
r7 = probe("report", db7, c7)
check("C6 a shared report older than 600 s is rebuilt", r7.get("calls") == 1, "calls=%s" % r7.get("calls"))
# C7 the switch -> the old road exactly (builds in its own process, ignores the shared file)
d8, db8, c8 = fresh("c8"); ctree(cache, c8)
open(os.path.join(FIN, "_off", "S1266_OFF"), "w").close()
r8 = probe("report", db8, c8)
os.remove(os.path.join(FIN, "_off", "S1266_OFF"))
check("C7 switch S1266_OFF -> the old road", r8.get("calls") == 1 and r8.get("sig") == o.get("sig"), "calls=%s" % r8.get("calls"))
# C8 a broken side file -> the old road, the right answer, no fault
d9, db9, c9 = fresh("c9"); os.makedirs(c9)
open(os.path.join(c9, "report_cache_s1266.db"), "wb").write(b"not a database at all" * 50)
r9 = probe("report", db9, c9)
check("C8 a broken side file -> the old road, same report", r9.get("calls") == 1 and r9.get("sig") == o.get("sig"), "calls=%s err=%s" % (r9.get("calls"), r9.get("error", "")[:80]))
# C11 the count gone (or moved under another root) -> the shared report is not served; the old road answers
d11, db11, c11 = fresh("c11"); ctree(cache, c11)
cx = sqlite3.connect(db11); rt = cx.execute("SELECT MAX(count_id) FROM stock_voucher_line").fetchone()[0]; cx.execute("DELETE FROM stock_count WHERE id=?", (rt,)); cx.commit(); cx.close()
r11 = probe("report", db11, c11)
check("C11 a count that no longer resolves is never served from the shared file", r11.get("calls") == 1 and r11.get("sig") == "null", "calls=%s sig=%s" % (r11.get("calls"), (r11.get("sig") or "")[:20]))
shutil.rmtree(d11, ignore_errors=True)
# C9 Amir's day pages in a fresh worker after the warmer: every step under 0.4 s here
d10, db10, c10 = fresh("c10"); ctree(cache, c10)
if os.environ.get("WALK_SKIP_C9") == "1":                    # on the server: Amir's day pages run their syncs -- never there
    print("--   C9 skipped (WALK_SKIP_C9=1)")
else:
  a = probe("amirday", db10, c10)
  check("C9 Amir's steps 1/2/5/7 in a fresh worker (after its first imports), each < 0.2 s, 0 builds", a.get("secs") and max(a["secs"]) < 0.2 and a.get("calls") == 0, "secs=%s calls=%s" % (a.get("secs"), a.get("calls")))
# C10 a second warm right after is silent ('fresh')
w2 = probe("warm", db, cache)
check("C10 the warmer does nothing when the report stands", w2.get("got") == "fresh", str(w2))
for p in (d, d4, d5, d6, d7, d8, d9, d10):
    shutil.rmtree(p, ignore_errors=True)
n_ok = sum(1 for _, ok in R if ok)
print("WALK %d/%d %s" % (n_ok, len(R), "GREEN" if n_ok == len(R) else "RED"))
sys.exit(0 if n_ok == len(R) else 1)
