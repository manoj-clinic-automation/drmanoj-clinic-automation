#!/usr/bin/env python3
# walk_s1157.py NEWDIR OLDDIR COPYDB [--control] -- kit S1157_SYSORDER_ON_THE_WAY. Each check on a fresh copy of COPYDB (a copy of the live
# database) in its own python: NEWDIR (the kit laid over) beside OLDDIR (the live files); SPINE_DB from the environment; the day 07-12-2026.
# --control: NEWDIR is the live folder; the kit's own checks must go red. W_ONLY=W1,W2 runs those only. Last line "S1157 walk N/M" or
# "CONTROL: R/M went red as they must".
import json, os, sqlite3, subprocess, sys, tempfile
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1157_")
import atexit, shutil
atexit.register(shutil.rmtree, TMP, True)
ONLY = [x for x in os.environ.get("W_ONLY", "").split(",") if x]
DAY = os.environ.get("S1157_DAY", "2026-12-07")
PROBE = r'''
import json, os, sys, sqlite3, datetime as dt
sys.path.insert(0, os.getcwd())
import order_rules as R
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
day = dt.date.fromisoformat(os.environ["S1157_DAY"])
want = sys.argv[1].split(",")
o = {}
for b in ("count", "marg", "none"):
    if "way_" + b in want:
        o["way_" + b] = R._on_order_units(con, day, None if b == "none" else b)
if "plan" in want:
    d = R.plan(con, day); out = {}
    def walk(x, path=""):
        if isinstance(x, dict):
            if "item" in x and any(k in x for k in ("qty", "packs", "order_packs", "suggest", "units")):
                out[(path.split("/")[1] if "/" in path else "") + "|" + str(x["item"])] = [x.get(k) for k in ("qty", "packs", "order_packs", "suggest", "units") if k in x]
            for k, v in x.items():
                walk(v, path + "/" + str(k))
        elif isinstance(x, list):
            for v in x:
                walk(v, path)
    walk(d); o["plan"] = out
if "kit" in want:
    o["kit"] = getattr(R, "KIT_S1157", None)
print("JSON" + json.dumps(o, default=str, sort_keys=True))
'''
n = [0, 0]; red = []
def dbcopy(tag, sql=()):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, db, want):
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE, want], cwd=folder,
                       env=dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0", S1157_DAY=DAY), capture_output=True, text=True, timeout=600)
    j = [x for x in r.stdout.splitlines() if x.startswith("JSON")]
    if not j:
        raise RuntimeError((r.stderr or r.stdout)[-300:])
    return json.loads(j[-1][4:])
def chk(name, fn):
    if ONLY and name.split()[0] not in ONLY:
        return
    n[1] += 1
    try:
        ok, why = fn()
    except Exception as e:                                    # noqa: BLE001
        ok, why = False, "error %r" % (e,)
    if ok: n[0] += 1
    else: red.append(name)
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -- " + str(why)[:300]))
ON = "UPDATE setting SET value=value||',sysorder' WHERE key='book.pages'"
P_OFF, P_ON = dbcopy("off"), dbcopy("on", (ON,))
units = lambda w: {k: v["units"] for k, v in w.items()}
def w1():
    a, b = run(NEW, P_OFF, "way_count,way_marg,way_none"), run(OLD, P_OFF, "way_count,way_marg,way_none")
    return (a == b and b["way_count"], (units(a["way_count"]), units(b["way_count"])))
chk("W1 'sysorder' not in book.pages: the on-the-way identical to the live file on every basis (and not empty)", w1)
def w2():
    w = run(NEW, P_ON, "way_count")["way_count"]
    return (units(w) == {"DFO 4X GEL": 12, "TYRO BR": 100} and w["DFO 4X GEL"]["order_id"] == 152 and w["TYRO BR"]["sent"] == "2026-12-03", w)
chk("W2 'sysorder' on, count basis, the 07-Dec copy: DFO 4X GEL 12 (order 152) . TYRO BR 100 (10 strips still to come); the two dropped lines gone", w2)
def w3():
    a, b = run(NEW, P_ON, "way_marg,way_none"), run(OLD, P_ON, "way_marg,way_none")
    return (a == b, "differs")
chk("W3 'sysorder' on, any other basis (marg, none): the old reader exactly", w3)
def w4():
    p = dbcopy("drop", (ON, "UPDATE order_book_line SET state='dropped' WHERE line_id=370", "UPDATE order_book_line SET state='came' WHERE line_id=371"))
    return (run(NEW, p, "way_count")["way_count"] == {}, "not empty")
chk("W4 a dropped line and a line that came are not on the way", w4)
def w5():
    p = dbcopy("two", (ON, "INSERT INTO order_book_line (line_id, order_id, sn, vendor, item, item_key, day, at, packs, pack_size, came_packs, state, reason, drop_day) "
                           "SELECT 99001, 99001, 'SHIVAAZ FORMULATIONS', 'SHIVAAZ FORMULATIONS', item, item_key, '2026-12-05', '2026-12-05T12:00:00', 20, pack_size, 0, 'on_the_way', 'ordered 05-12', '2026-12-10' FROM order_book_line WHERE line_id=371"))
    w = run(NEW, p, "way_count")["way_count"]
    return (units(w).get("TYRO BR") == 300 and w["TYRO BR"]["order_id"] == 153, w.get("TYRO BR"))
chk("W5 two open orders for one item: units summed (100 + 200), the oldest order named", w5)
def w6():
    p = dbcopy("nobook", (ON, "DROP TABLE order_book_line"))
    a, b = run(NEW, p, "way_count"), run(OLD, p, "way_count")
    return (a == b and b["way_count"], "differs")
chk("W6 'sysorder' on but no order book table: the old reader exactly (fail-soft)", w6)
def w7():
    a, b = run(NEW, P_OFF, "plan"), run(OLD, P_OFF, "plan")
    return (a["plan"] == b["plan"] and len(b["plan"]) > 10, "differs")
chk("W7 'sysorder' off: the system order's whole plan identical to the live file", w7)
def w8():
    a, b = run(NEW, P_ON, "plan")["plan"], run(OLD, P_ON, "plan")["plan"]
    diff = {k: (b.get(k), a.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}
    return (list(diff) == ["vendors|ROSIKA FORTE"] and diff["vendors|ROSIKA FORTE"][0] is None and diff["vendors|ROSIKA FORTE"][1], diff)
chk("W8 'sysorder' on: the plan differs in ONE line -- ROSIKA FORTE now suggested (its 04-12 order was never supplied); the orthotic block unchanged", w8)
def w9():
    return (run(NEW, P_OFF, "kit")["kit"] == "S1157_SYSORDER_ON_THE_WAY", "kit")
chk("W9 the module loads with the block (order_rules.KIT_S1157)", w9)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(red), n[1]))
else:
    print("S1157 walk %d/%d" % (n[0], n[1]))
