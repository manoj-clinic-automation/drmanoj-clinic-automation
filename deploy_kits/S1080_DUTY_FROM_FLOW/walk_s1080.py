# walk_s1080.py -- kit S1080_DUTY_FROM_FLOW: the walk on a COPY of finance.db (never the live file).
#   python3 walk_s1080.py <finance dir with the new files> <copy.db> <DUTY_MAP v29> <DUTY_MAP v28> <old aaj_seed.py> [--control]
#   --control: the same checks against the live folder (no order_flow_due.py, the old aaj_seed) and the v28 map -- they must go red.
import datetime as dt, json, os, shutil, sqlite3, subprocess, sys, tempfile

FD, DB, MAP_NEW, MAP_OLD, SEED_OLD = [os.path.abspath(x) for x in sys.argv[1:6]]
CONTROL = "--control" in sys.argv
MAP = MAP_OLD if CONTROL else MAP_NEW
PY = sys.executable
ENV = dict(os.environ, TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1")
IDS = ("reception.order_arrival", "shavez.order_followup")
res = []


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok  " if cond else "RED ") + code + " " + what)


def run(args, db, cwd=FD, env=None):
    e = dict(ENV, FINANCE_DB=db, **(env or {}))
    p = subprocess.run([PY, "-B"] + args, cwd=cwd, env=e, capture_output=True, text=True, timeout=600)
    return p.returncode, p.stdout.strip().splitlines()[-1] if p.stdout.strip() else "", p.stderr


AAJ = r'''
import os, sys, json, datetime as dt
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
import aaj_kaam as A
rd = A.build_all(sys.argv[2], dt.datetime.now())
out = {}
for o in rd["items"]:
    if o.get("kind") == "sql" and o.get("id"):
        out[o["id"]] = [o.get("n"), o.get("since"), o.get("err")]
print(json.dumps(out, sort_keys=True))
'''


def aaj(fdir, db, mapf):
    p = subprocess.run([PY, "-B", "-c", AAJ, fdir, db], cwd=fdir, env=dict(ENV, DUTY_MAP_JSON=mapf), capture_output=True, text=True, timeout=600)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:                                         # noqa: BLE001
        return {"_err": p.stderr[-300:]}


FLOW = r'''
import sys, sqlite3, json, datetime as dt
sys.path.insert(0, sys.argv[1]); import order_flow as OF
con = sqlite3.connect(sys.argv[2]); now = dt.datetime.now(); G = OF.groups(con, now, with_bills=False)
fl = sys.argv[3]
late = sorted(int(r["id"]) for r in G["late"] if str(r["day"]) >= fl)
sh = set(late)
for g in ("arr", "gap"):
    for r in G[g]:
        if str(r["day"]) >= fl and r["due_at"] and now > r["due_at"] and [l for l in r["missing"] if l["state"] in ("short", "part")]:
            sh.add(int(r["id"]))
st = {int(l["id"]): l["state"] for g in ("late","way","arr","gap","done") for r in G[g] for l in r["lines"]}
print(json.dumps(dict(late=late, sh=sorted(sh), st=st)))
'''


def flow(db, floor="2026-10-01"):
    p = subprocess.run([PY, "-B", "-c", FLOW, FD, db, floor], cwd=FD, env=ENV, capture_output=True, text=True, timeout=600)
    return json.loads(p.stdout.strip().splitlines()[-1])


def table(db):
    try:
        c = sqlite3.connect(db)
        r = {d: (n, s) for d, n, s in c.execute("SELECT duty, n, since FROM order_flow_due")}
        c.close()
        return r
    except sqlite3.Error:
        return {}


tmp = tempfile.mkdtemp(prefix="s1080w_")
try:
    a = os.path.join(tmp, "a.db"); shutil.copy(DB, a)
    rc, out, err = run(["order_flow_due.py", "write"], a)
    T = table(a)
    ok("W01", rc == 0 and set(T) == set(IDS), "order_flow_due.py write on the copy -> two rows (%s)" % out[:120])
    F = flow(a)
    ok("W02", T.get(IDS[0], (None,))[0] == len(F["late"]), "reception's row = groups() late orders (%s vs %d)" % (T.get(IDS[0]), len(F["late"])))
    ok("W03", T.get(IDS[1], (None,))[0] == len(F["sh"]), "Shavez's row = late + short past due by groups() (%s vs %d)" % (T.get(IDS[1]), len(F["sh"])))
    m29, m28 = json.load(open(MAP)), json.load(open(MAP_OLD))
    d29 = {x["id"]: x for x in m29["duties"]}; d28 = {x["id"]: x for x in m28["duties"]}
    changed = sorted(i for i in d28 if d28[i] != d29.get(i))
    ok("W04", m29.get("version") == 29 and changed == sorted(IDS) and set(d28) == set(d29), "map v29, only the two order duties changed (%s)" % changed)
    c = sqlite3.connect("file:%s?mode=ro" % a, uri=True)
    bad = []
    for x in m29["duties"]:
        try:
            r = c.execute(x["due_sql"]).fetchone(); assert r is not None and len(r) >= 2
        except Exception as e:                                # noqa: BLE001
            bad.append((x["id"], str(e)[:60]))
    c.close()
    ok("W05", not bad, "every duty's due_sql of the map runs on the copy (%d duties; bad %s)" % (len(m29["duties"]), bad[:3]))
    sys.path.insert(0, FD)
    import aaj_seed as S                                      # the kit's aaj_seed (or the live one under --control)
    misfit = [k for k, v in S.REWRITE.items() if sum(1 for x in m29["duties"] if x["id"] == k and x["due_sql"].count(v[0]) == 1) != 1]
    ok("W06", not misfit and not (set(IDS) & set(S.REWRITE)), "aaj_seed.REWRITE: every piece fits once; the two order duties carry none (misfit %s)" % misfit)
    NEW = aaj(FD, a, MAP)
    ok("W07", all(NEW.get(i, [None])[0] == T.get(i, (-1,))[0] and NEW.get(i, [0, 0, "x"])[2] is None for i in IDS),
       "Aaj ka kaam (build_all) reads the two counts from the table (%s)" % {i: NEW.get(i) for i in IDS})
    old_dir = os.path.join(tmp, "old"); shutil.copytree(FD, old_dir); shutil.copy(SEED_OLD, os.path.join(old_dir, "aaj_seed.py"))
    OLD = aaj(old_dir, a, MAP_OLD)
    diff = sorted(k for k in set(OLD) | set(NEW) if k not in IDS and OLD.get(k) != NEW.get(k))
    ok("W08", OLD and "_err" not in OLD and not diff, "every other Aaj ka kaam duty reads the same, old vs new (%d duties; differ %s)" % (len(OLD), diff[:4]))
    # the F-1931 case, made up: a late order, then the same medicine ordered again
    b = os.path.join(tmp, "b.db"); shutil.copy(DB, b)
    c = sqlite3.connect(b)
    d8 = (dt.date.today() - dt.timedelta(days=8)).isoformat()
    c.execute("INSERT INTO purchase_order (created_at, created_by, vendor, status, total_p, supplier_norm, order_src, order_via, section) "
              "VALUES (?, 'walk', 'S1080 TEST DEALER', 'sent', 0, 'S1080 TEST DEALER', 's454', 'whatsapp', 'Medicines')", (d8 + "T14:00:00",))
    o1 = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.execute("INSERT INTO purchase_order_line (order_id, item, packs, pack_size, units, short, missing) VALUES (?, 'S1080 TESTMED', 10, 10, 100, 0, 0)", (o1,))
    l1 = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.commit(); c.close()
    base = T.get(IDS[0], (0,))[0]
    rc, out, err = run(["order_flow_due.py", "write"], b); T2 = table(b); A2 = aaj(FD, b, MAP)
    ok("W09", rc == 0 and T2.get(IDS[0], (0,))[0] == base + 1 and T2[IDS[0]][1] <= d8 and A2.get(IDS[0], [0])[0] == base + 1,
       "a made-up late order: reception %s -> %s, since %s; her line %s" % (base, T2.get(IDS[0]), d8, A2.get(IDS[0])))
    c = sqlite3.connect(b)
    c.execute("INSERT INTO purchase_order (created_at, created_by, vendor, status, total_p, supplier_norm, order_src, order_via, section) "
              "VALUES (?, 'walk', 'S1080 TEST DEALER', 'sent', 0, 'S1080 TEST DEALER', 's454', 'whatsapp', 'Medicines')", (dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),))
    o2 = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    c.execute("INSERT INTO purchase_order_line (order_id, item, packs, pack_size, units, short, missing) VALUES (?, 'S1080 TESTMED', 10, 10, 100, 0, 0)", (o2,))
    c.commit(); c.close()
    rc, out, err = run(["order_flow_due.py", "write"], b); T3 = table(b); A3 = aaj(FD, b, MAP); F3 = flow(b)
    ok("W10", rc == 0 and F3["st"].get(str(l1)) == "settled" and T3.get(IDS[0], (0,))[0] == base and A3.get(IDS[0], [-1])[0] == base,
       "ordered again (the Ravi 20-Nov case): the old line %s, reception back to %s (her line %s)" % (F3["st"].get(str(l1)), T3.get(IDS[0]), A3.get(IDS[0])))
    c = sqlite3.connect(b); c.execute("DELETE FROM purchase_order_line WHERE order_id=?", (o2,)); c.execute("DELETE FROM purchase_order WHERE id=?", (o2,))
    c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('aaj.from', ?)", ((dt.date.today() - dt.timedelta(days=3)).isoformat(),)); c.commit(); c.close()
    rc, out, err = run(["order_flow_due.py", "write"], b); T4 = table(b)
    fl = flow(b, (dt.date.today() - dt.timedelta(days=3)).isoformat())
    ok("W11", rc == 0 and T4.get(IDS[0], (-1,))[0] == len(fl["late"]) and o1 not in fl["late"], "the staff's floor: an order before aaj.from is never counted (%s)" % (T4.get(IDS[0]),))
    bad_dir = os.path.join(tmp, "bad"); shutil.copytree(FD, bad_dir)
    open(os.path.join(bad_dir, "order_flow.py"), "w").write("raise RuntimeError('walk: groups out')\n")
    before = table(b)
    rc, out, err = run(["order_flow_due.py", "write"], b, cwd=bad_dir)
    ok("W12", rc == 1 and table(b) == before and "write failed" in out, "a fault in groups(): exit 1, the stored rows untouched (%s)" % out[:90])
finally:
    shutil.rmtree(tmp, ignore_errors=True)

n_ok = sum(1 for _, v in res if v)
if CONTROL:
    red = len(res) - n_ok
    print("CONTROL: %d/%d went red as they must" % (red, len(res)) if red else "CONTROL: nothing went red -- the walk proves nothing")
else:
    print("S1080 walk %d/%d" % (n_ok, len(res)))
