#!/usr/bin/env python3
# walk_s1184.py NEWDIR OLDDIR COPYDB [--control] -- kit S1184_OTHER_DEALER_FIX. Each probe in its own python on its own copy of the data:
# order_flow._other_dealer for every (medicine, dealer) ordered since the 1st of last month, the team lists (team_s920 / team_s926) his
# Purchase orders page draws, and their time -- from NEWDIR (the kit laid over) beside OLDDIR (the live files). ORACLE by SQL alone: the
# newest Marg purchase line of the medicine's forms whose dealer is another. Last line "S1184 walk N/M" or "CONTROL: R/M went red as they
# must". Prints no phone number.
import json, os, sqlite3, subprocess, sys, tempfile, shutil, time, datetime as dt
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1184_")
PROBE = r'''
import json, os, sys, sqlite3, time, datetime as dt
sys.path.insert(0, os.getcwd())
c = sqlite3.connect(os.environ["FINANCE_DB"], timeout=60)
import order_flow as OF, order_s778 as S7
since = (dt.date.today().replace(day=1) - dt.timedelta(days=1)).replace(day=1).isoformat()
pairs = [tuple(r) for r in c.execute("SELECT DISTINCT l.item, o.supplier_norm FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id "
                                     "WHERE substr(o.created_at,1,10)>=? ORDER BY 1, 2", (since,))]
out = {"pairs": pairs, "forms": {}}
t = time.time()
out["other"] = [OF._other_dealer(c, i, s) for i, s in pairs]
out["t_pairs"] = time.time() - t
for i, s in pairs:
    out["forms"]["%s|%s" % (i, s)] = sorted(OF._forms(c, i, s))
c.row_factory = sqlite3.Row
def strip(rows):
    return [{k: v for k, v in dict(r).items() if k != "other"} for r in rows]
t = time.time()
try:
    t920 = OF.team_s920(c)
except Exception as e:
    t920 = [dict(err=repr(e)[:100])]
try:
    t926 = OF.team_s926(c)
except Exception as e:
    t926 = [dict(err=repr(e)[:100])]
out["t_team"] = time.time() - t
out["team"] = json.loads(json.dumps(dict(s920=[(r.get("item"), r.get("sn"), r.get("other")) for r in t920], s926=[(r.get("item"), r.get("sn"), r.get("other")) for r in t926]), default=str))
out["team_rest"] = json.loads(json.dumps(dict(s920=strip(t920), s926=strip(t926)), default=str))
print("JSON" + json.dumps(out, default=str))
'''
def run(d, db):
    e = dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE], cwd=d, env=e, capture_output=True, text=True, timeout=900)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON"):
            return json.loads(ln[4:])
    return {"ERR": (p.stderr or p.stdout)[-500:]}
def copy(tag):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); t = sqlite3.connect(p); s.backup(t); t.close(); s.close()
    return p
R = []
def check(n, ok, what):
    R.append(bool(ok)); print(("ok   " if ok else "FAIL ") + n + " " + str(what)[:400])
try:
    newd = OLD if CONTROL else NEW
    A = run(OLD, copy("a")); B = run(newd, copy("b"))
    for X in (A, B):
        if "ERR" in X:
            print("     probe:", X["ERR"][-400:])
    c0 = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    rows = c0.execute("SELECT supplier_norm, item FROM purchase_line WHERE UPPER(COALESCE(direction,'PURCHASE'))='PURCHASE' AND COALESCE(supplier_norm,'')<>'' "
                      "ORDER BY bill_date DESC, id DESC LIMIT 20000").fetchall()
    import re
    nm = lambda s: re.sub(r"\s+", " ", str(s or "").upper()).strip()
    exp = []
    for (i, s) in [tuple(p) for p in A.get("pairs") or []]:
        fs = set(A["forms"]["%s|%s" % (i, s)])
        hit = None
        for supn, it in rows:
            if supn != s and supn not in (None, "") and (nm(it) in fs or it in fs):
                hit = [supn, supn]; break
        exp.append(hit)
    got = B.get("other") or []
    bad = [(p, g, e) for p, g, e in zip(A.get("pairs") or [], got, exp) if g != e]
    check("O1", got and not bad and any(exp), "the dealer who last billed it, other than the ordering one: %d of %d medicines (oracle %d); differing %d%s"
          % (sum(1 for g in got if g), len(got), sum(1 for e in exp if e), len(bad), (" first: %s" % (bad[0],)) if bad else ""))
    check("O2", A.get("team_rest") == B.get("team_rest") and "team_rest" in A, "the team lists unchanged outside 'other' (%d + %d rows)" % (len((A.get("team_rest") or {}).get("s920") or []), len((A.get("team_rest") or {}).get("s926") or [])))
    tb = (B.get("team") or {}); exp_t = {}
    for (i, s), e in zip([tuple(p) for p in A.get("pairs") or []], exp):
        exp_t[(i, s)] = e
    tw = [(r[0], r[1], r[2]) for r in (tb.get("s920") or []) + (tb.get("s926") or [])]
    check("O3", all((r[2] is None) == (e is None) for r in tw for e in [exp_t.get((r[0], r[1]), r[2])]), "each team-list row names the other dealer exactly when Marg shows one (%d rows, %d with a dealer)" % (len(tw), sum(1 for r in tw if r[2])))
    check("O4", (B.get("t_pairs") or 99) < 30 and (B.get("t_team") or 99) - (A.get("t_team") or 0) < 5, "time: %d medicines %.1fs; the team lists %.1fs (live %.1fs)" % (len(got), B.get("t_pairs") or -1, B.get("t_team") or -1, A.get("t_team") or -1))
finally:
    shutil.rmtree(TMP, ignore_errors=True)
n = len(R); ok = sum(R)
print(("CONTROL: %d/%d went red as they must" % (n - ok, n)) if CONTROL else ("S1184 walk %d/%d" % (ok, n)))
