#!/usr/bin/env python3
"""S1274_AMIR_PROOF_SHARED walk. python walk_s1274.py <finance dir under test> <finance.db copy> <spine.db copy>
Each probe runs in a FRESH process (a fresh gunicorn worker) on its own copies of the database and the spine, with its own side-cache folder.
Pushes are stubbed (ORDER_PUSH_STUB). WALK_SKIP_P8=1 on the server (P8 runs Amir's day syncs)."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, time

FIN, DB, SPINE0 = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
SPD = tempfile.mkdtemp(prefix="w1274_spine_")                 # ONE spine path for every probe: the path is part of the proof's key, as on the server
SPINE = os.path.join(SPD, "spine.db"); shutil.copy(SPINE0, SPINE)

PROBE = r'''
import json, os, sqlite3, sys, time
FIN, DB, CACHE, act = sys.argv[1:5]
os.environ["FINANCE_CACHE_DIR"] = CACHE
sys.path.insert(0, FIN); os.chdir(FIN)
import flask
import stock_app as SA
calls = [0]
_t = SA._s524_table
def cnt(*a, **k):
    calls[0] += 1
    return _t(*a, **k)
SA._s524_table = cnt
con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
root = int(con.execute("SELECT MAX(count_id) FROM stock_voucher_line").fetchone()[0])
out = {}
if act == "warm":
    rc = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); rc.row_factory = sqlite3.Row
    if hasattr(SA, "s1266_warm"):
        SA.s1266_warm(rc, root)
    out["got"] = list(SA.s1274_warm(rc, root)) if hasattr(SA, "s1274_warm") else "no_warmer"
elif act == "stage":
    t = time.time(); st = SA.amir_stage(con, root); out["secs"] = round(time.time() - t, 3)
    out["sig"] = json.dumps(st, sort_keys=True, default=str)
elif act == "amirday":
    import amir_day as A
    app = flask.Flask("w")
    with app.test_request_context("/finance/amir/step/1"):
        A.ensure(con); A.settle(con, A.state(con, "2026-12-13", "amir", step=1))
    calls[0] = 0
    for m in (SA._S446_PROOF_CACHE, SA._S524_REPORT_CACHE):
        m.clear()                                              # as a worker whose own caches have just run out
    ts = []
    for n in (1, 2, 5, 7):
        with app.test_request_context("/finance/amir/step/%d" % n):
            t = time.time(); A.ensure(con); S = A.state(con, "2026-12-13", "amir", step=n); A.settle(con, S); ts.append(round(time.time() - t, 3))
    out["secs"] = ts
out["calls"] = calls[0]
print("JSON:" + json.dumps(out))
'''


def probe(act, d, env_extra=None):
    env = dict(os.environ)
    env.setdefault("ORDER_PUSH_STUB", os.path.join(d, "push_stub.jsonl"))
    env["SPINE_DB"] = SPINE
    env.update(env_extra or {})
    p = subprocess.run([sys.executable, "-B", "-c", PROBE, FIN, os.path.join(d, "finance.db"), os.path.join(d, "_cache"), act],
                       capture_output=True, text=True, timeout=300, env=env)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON:"):
            return json.loads(ln[5:])
    return {"error": (p.stderr or p.stdout)[-400:]}


def fresh(tag, cache_from=None):
    d = tempfile.mkdtemp(prefix="w1274_%s_" % tag)
    shutil.copy(DB, os.path.join(d, "finance.db"))
    if cache_from and os.path.isdir(os.path.join(cache_from, "_cache")):
        shutil.copytree(os.path.join(cache_from, "_cache"), os.path.join(d, "_cache"))
    return d


def age(d, secs):
    try:
        c = sqlite3.connect(os.path.join(d, "_cache", "report_cache_s1266.db")); c.execute("UPDATE pc SET at = at - ?", (secs,)); c.commit(); c.close()
    except sqlite3.Error as e:
        print("     (no shared proofs to age: %s)" % e)


def md5(p):
    import hashlib
    return hashlib.md5(open(p, "rb").read()).hexdigest()[:8]


R = []
def check(name, ok, detail=""):
    R.append((name, bool(ok)))
    print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))


def switch(on):
    os.makedirs(os.path.join(FIN, "_off"), exist_ok=True)
    p = os.path.join(FIN, "_off", "S1274_OFF")
    if on:
        open(p, "w").close()
    elif os.path.exists(p):
        os.remove(p)


W = fresh("w"); m0 = md5(os.path.join(W, "finance.db"))
w = probe("warm", W)
check("P1 the warmer keeps the spine proofs, finance.db unchanged", isinstance(w.get("got"), list) and w["got"][0] >= 1 and md5(os.path.join(W, "finance.db")) == m0, str(w))
d2 = fresh("p2", W); s_new = probe("stage", d2)
switch(True); d2o = fresh("p2o"); s_old = probe("stage", d2o); switch(False)
check("P2 a second worker reads the proofs (0 spine tables) and amir_stage's answer is unchanged",
      s_new.get("calls") == 0 and s_new.get("sig") and s_new.get("sig") == s_old.get("sig") and s_old.get("calls", 0) >= 1,
      "new calls=%s old calls=%s equal=%s" % (s_new.get("calls"), s_old.get("calls"), s_new.get("sig") == s_old.get("sig")))
d3 = fresh("p3", W); age(d3, 301); s3 = probe("stage", d3)
check("P3 a shared proof older than 300 s is built again", s3.get("calls", 0) >= 1 and s3.get("sig") == s_old.get("sig"), "calls=%s" % s3.get("calls"))
d4 = fresh("p4", W); switch(True); s4 = probe("stage", d4); switch(False)
check("P4 switch S1274_OFF -> the old per-worker cache", s4.get("calls", 0) >= 1, "calls=%s" % s4.get("calls"))
d5 = fresh("p5"); os.makedirs(os.path.join(d5, "_cache"))
open(os.path.join(d5, "_cache", "report_cache_s1266.db"), "wb").write(b"not a database at all" * 50)
s5 = probe("stage", d5)
check("P5 a broken side file -> the old road, the same answer", s5.get("calls", 0) >= 1 and s5.get("sig") == s_old.get("sig"), "calls=%s err=%s" % (s5.get("calls"), s5.get("error", "")[:80]))
d6 = fresh("p6", W)
c = sqlite3.connect(SPINE); c.execute("UPDATE sp_meta SET value = value || 'x' WHERE key='built'"); c.commit(); c.close()
s6 = probe("stage", d6)
shutil.copy(SPINE0, SPINE)                                     # the spine back as it was
check("P6 a new spine build -> the old proofs are not served", s6.get("calls", 0) >= 1, "calls=%s" % s6.get("calls"))
d7 = fresh("p7", W); age(d7, 60); w7a = probe("warm", d7)
age(d7, 200); w7b = probe("warm", d7)
check("P7 the warmer leaves a 1-minute-old proof alone and rebuilds a 3-minute-old one",
      isinstance(w7a.get("got"), list) and w7a["got"][0] == 0 and isinstance(w7b.get("got"), list) and w7b["got"][0] >= 1, "%s / %s" % (w7a.get("got"), w7b.get("got")))
if os.environ.get("WALK_SKIP_P8") == "1":
    print("--   P8 skipped (WALK_SKIP_P8=1)")
    ds = [W, d2, d2o, d3, d4, d5, d6, d7]
else:
    d8 = fresh("p8", W); a = probe("amirday", d8)
    check("P8 Amir's steps 1/2/5/7 in a worker whose own caches ran out: 0 spine tables, each < 0.3 s",
          a.get("secs") and a.get("calls") == 0 and max(a["secs"]) < 0.3, "secs=%s calls=%s" % (a.get("secs"), a.get("calls")))
    ds = [W, d2, d2o, d3, d4, d5, d6, d7, d8]
for p in ds + [SPD]:
    shutil.rmtree(p, ignore_errors=True)
n_ok = sum(1 for _, ok in R if ok)
print("WALK %d/%d %s" % (n_ok, len(R), "GREEN" if n_ok == len(R) else "RED"))
sys.exit(0 if n_ok == len(R) else 1)
