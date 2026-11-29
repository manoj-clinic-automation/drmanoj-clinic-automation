#!/usr/bin/env python3
"""live_s994.py -- kit S994: the live-shape check. On a COPY of finance.db (each run its own copy) and the spine read-only, today's plan()
and interim_plan() made three ways: the OLD file, the NEW file with order.s994=0, the NEW file with order.s994=1.
    python -B live_s994.py <old app dir> <new app dir> <finance.db copy> <spine.db> [YYYY-MM-DD]
Last line: S994 ok=1 same=1 ... -- ok=1 needs: the new file switched off makes EXACTLY the old file's lists (the control), the fix on
carries no short-supplied line, the plan made on the spine. Counts only; no item name, no person."""
import json, os, shutil, subprocess, sys, tempfile
old, new, dbc, spine = sys.argv[1:5]
day = sys.argv[5] if len(sys.argv) > 5 else ""
RUN = r'''
import sys, os, json, sqlite3, datetime as dt
app, db, s994, day = sys.argv[1:5]
sys.path.insert(0, app)
import order_rules as o
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
if s994 != "-":
    o.ensure(con)
    con.execute("INSERT OR REPLACE INTO setting (key,value,note) VALUES ('order.s994',?,'live S994')", (s994,)); con.commit()
d = dt.date.fromisoformat(day) if day else o._today()
p = o.plan(con, d); i = o.interim_plan(con, d)
for x in (p, i):
    x.pop("inputs", None)
print("JSON" + json.dumps(dict(plan=p, interim=i), default=str, sort_keys=True))
'''
def run(app, s994, tag):
    tmp = tempfile.mkdtemp(prefix="s994_")
    try:
        c = os.path.join(tmp, "f.db"); shutil.copy2(dbc, c)
        env = dict(os.environ, SPINE_DB=os.path.abspath(spine), PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", RUN, app, c, s994, day], cwd=tmp, env=env, capture_output=True, text=True, timeout=900)
        js = [l for l in r.stdout.splitlines() if l.startswith("JSON")]
        if r.returncode != 0 or not js:
            print("S994 ok=0 %s failed: %s" % (tag, (r.stderr.strip().splitlines() or ["?"])[-1][:200])); sys.exit(1)
        return js[-1][4:]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
a = run(old, "-", "old"); b = run(new, "0", "new-off"); c = run(new, "1", "new-on")
same = int(a == b)
A, C = json.loads(a), json.loads(c)
def n(d, opt=False):
    k = "optional" if opt else "lines"
    t = sum(len(v.get(k) or []) for v in (d.get("vendors") or {}).values())
    return t + (sum(len(v.get("optional") or []) for v in (d.get("optional_only") or {}).values()) if opt else 0)
def carried(d):
    return sum(1 for v in (d.get("vendors") or {}).values() for l in v.get("lines") or [] if any("carried" in str(w) for w in l.get("why") or []))
def val(d):
    return sum(int(v.get("total_p") or 0) for v in (d.get("vendors") or {}).values())
eng = str(A["plan"].get("engine") or "")
ok = int(same == 1 and carried(C["plan"]) == 0 and eng.startswith("spine") and str(C["plan"].get("engine") or "").startswith("spine"))
print("S994 ok=%d same=%d engine=%s old_lines=%d old_carried=%d old_rs=%d new_lines=%d new_optional=%d new_rs=%d interim_old=%d interim_new=%d held_old=%d held_new=%d" % (
    ok, same, eng.split()[0] if eng else "?", n(A["plan"]), carried(A["plan"]), val(A["plan"]) // 100, n(C["plan"]), n(C["plan"], True),
    val(C["plan"]) // 100, n(A["interim"]), n(C["interim"]), len(A["plan"].get("held_items") or []), len(C["plan"].get("held_items") or [])))
sys.exit(0 if ok else 1)
