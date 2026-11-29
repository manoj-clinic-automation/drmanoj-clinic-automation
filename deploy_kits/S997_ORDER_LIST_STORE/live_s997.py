#!/usr/bin/env python3
"""live_s997.py -- kit S997: the live-shape check. Each run on its OWN copy of finance.db (the spine read-only):
    python -B live_s997.py <old app dir> <new app dir> <finance.db copy> <spine.db> <YYYY-MM-DD>
For the day given (every clock set to it: order_rules._today, ORDER_TODAY, order_sheet.now = the day 09:00) the day's rows are taken off
the copy and prepare_day makes them: OLD files, NEW files order.s997=0, NEW files order.s997=1 -- then the same with ONE SEEDED open carry
(the first fixed line's dealer and medicine, 5 packs more) on marg_sheet and on system; then order_track.carry_pass OLD vs NEW.
Last line: S997 ok=1 ... -- ok=1 needs: NEW switched off writes EXACTLY the OLD rows; switched on, on marg_sheet, every row, line,
quantity, value and total is the OLD one -- only the old_also stamp added (qty_engine is NOT removed before the compare); the optional
lines kept are exactly the plan's S994 optional lines and no supplier has a row with no line; the seeded hit on marg_sheet is stamped
and changes nothing, on system it raises that one line (and its total) only; the engine wrote no order_s778_wd row; its read-only
old-line set equals order_s778.red_lines (+ D1053's filter) on the copy; carry_pass on marg_sheet writes exactly the OLD carry rows.
Counts and item names only; no person, no number."""
import json, os, shutil, subprocess, sys, tempfile
old, new, dbc, spine, day = sys.argv[1:6]
ASKED = day
RUN = r'''
import sys, os, json, sqlite3, datetime as dt
app, db, mode, day = sys.argv[1:5]
seed = json.loads(os.environ.get("S997_SEED") or "null")
D = dt.date.fromisoformat(day)
os.environ["ORDER_TODAY"] = D.isoformat()
sys.path.insert(0, app)
import order_rules as o
import order_sheet as OS
import order_track as OT
o._today = lambda: D
OS.now = lambda: dt.datetime(D.year, D.month, D.day, 9, 0)
NOW = dt.datetime(D.year, D.month, D.day, 9, 0)
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
def setv(k, v):
    con.execute("INSERT OR REPLACE INTO setting (key,value,note) VALUES (?,?,'live S997')", (k, v)); con.commit()
def has(t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone() is not None
out = dict(mode=mode)
if mode == "pickday":                                          # the next order day on or after the day asked, by the engine's own rule
    for i in range(0, 15):
        d = D + dt.timedelta(days=i)
        os.environ["ORDER_TODAY"] = d.isoformat()
        o._today = (lambda x: (lambda: x))(d)
        if any(o.is_order_day(con, r, d) for r in o.rules(con)):
            out["day"] = d.isoformat()
            break
elif mode.startswith(("prep", "seed")):
    if "_on" in mode or "_off" in mode:
        setv("order.s997", "0" if "_off" in mode else "1")
    if "_sys" in mode:
        setv("order.source", "system")
    con.execute("DELETE FROM order_proposal WHERE day=?", (D.isoformat(),)); con.commit()
    if seed:
        OT._ensure_carry(con)
        con.execute("INSERT INTO order_carry (vendor, supplier_norm, item, from_order_id, from_line_id, qty, pack_size, reason, at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (seed["vendor"], seed["sn"], seed["item"], -1, -997001, int(seed["qty"]), int(seed["ps"]), "marg_short", D.isoformat() + "T08:00:00"))
        con.commit()
    cap = {}
    _p = o.plan
    def plan(c, today=None, suppliers=None):
        d = _p(c, today, suppliers)
        cap["opt"] = {vn: sorted([l["item"], l.get("qty")] for l in (v.get("optional") or []))
                      for g in ("vendors", "optional_only") for vn, v in (d.get(g) or {}).items() if v.get("optional")}
        cap["engine"] = str(d.get("engine") or "")
        return d
    o.plan = plan
    wd0 = con.execute("SELECT COUNT(*), COALESCE(MAX(rowid),0) FROM order_s778_wd").fetchone() if has("order_s778_wd") else (0, 0)
    made = o.prepare_day(con, D)
    wd1 = con.execute("SELECT COUNT(*), COALESCE(MAX(rowid),0) FROM order_s778_wd").fetchone() if has("order_s778_wd") else (0, 0)
    rows = []
    for r in con.execute("SELECT * FROM order_proposal WHERE day=? ORDER BY supplier_norm, kind", (D.isoformat(),)):
        r = dict(r); r.pop("prepared_at", None); r.pop("id", None); rows.append(r)
    optk = {}
    if has("order_optional"):
        for r in con.execute("SELECT supplier_norm, lines FROM order_optional WHERE day=?", (D.isoformat(),)):
            optk[r[0]] = sorted([l["item"], l.get("qty")] for l in json.loads(r[1] or "[]"))
    out.update(made=made, rows=rows, opt=cap.get("opt", {}), kept_opt=optk, engine=cap.get("engine", ""), wd_same=int(tuple(wd0) == tuple(wd1)),
               cols=sorted(x[1] for x in con.execute("PRAGMA table_info(order_proposal)")))
    if mode == "prep_on":                                      # the read-only old-line set against order_s778's own reader (on the copy)
        mine = sorted((c["kind"], c["ref"]) for c in o._s997_old_lines(con))
        import order_s778, order_d1053
        theirs = sorted((c["kind"], c["ref"]) for c in order_d1053.red_lines_filter(con, order_s778.red_lines(con, False)))
        out.update(oldset=len(mine), oldset_same=int(mine == theirs))
else:
    if "sys" in mode:
        setv("order.source", "system")
    if mode.endswith("_fresh"):                                # every carry row taken off the copy: carry_pass writes them all again
        con.execute("DELETE FROM order_carry"); con.commit()
    res = OT.carry_pass(con, NOW)
    out.update(res=res, source=OS.source(con), carries=[dict(r) for r in con.execute("SELECT * FROM order_carry ORDER BY id")])
print("JSON" + json.dumps(out, default=str, sort_keys=True))
'''
CACHE, ONLY = os.environ.get("S997_CACHE", ""), os.environ.get("S997_ONLY", "")   # a rehearsal split into short steps (the box runs it whole)
def run(app, mode, seed=None):
    key = "%s_%s" % (mode, "new" if app == new else "old")
    cf = os.path.join(CACHE, key + ".json") if CACHE else ""
    if cf and os.path.exists(cf):
        return json.load(open(cf))
    if ONLY and ONLY != key:
        return None
    out = run1(app, mode, seed)
    if cf:
        json.dump(out, open(cf, "w"))
    if ONLY:
        print("S997 step %s done" % key); sys.exit(0)
    return out
def run1(app, mode, seed):
    tmp = tempfile.mkdtemp(prefix="s997_")
    try:
        c = os.path.join(tmp, "f.db"); shutil.copy2(dbc, c)
        env = dict(os.environ, SPINE_DB=os.path.abspath(spine), PYTHONDONTWRITEBYTECODE="1", S997_SEED=json.dumps(seed))
        r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", RUN, app, c, mode, day], cwd=tmp, env=env, capture_output=True, text=True, timeout=900)
        js = [l for l in r.stdout.splitlines() if l.startswith("JSON")]
        if r.returncode != 0 or not js:
            print("S997 ok=0 %s failed: %s" % (mode, (r.stderr.strip().splitlines() or ["?"])[-1][:200])); sys.exit(1)
        return json.loads(js[-1][4:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
def L(r):
    return json.loads(r["lines"] or "[]")
def noold(rows):
    out = {}
    for r in rows:
        r = dict(r); r["lines"] = [{k: v for k, v in l.items() if k != "old_also"} for l in L(r)]
        out[(r["supplier_norm"], r["kind"])] = r
    return out
def stamps(rows):
    return sorted((r["vendor"], l["item"], bool(l["old_also"].get("same"))) for r in rows for l in L(r) if l.get("old_also"))
diffs = []
PK = run(old, "pickday")                                       # S997 (second look): a Sunday / Thursday / holiday makes no list -- the
day = (PK or {}).get("day") or ASKED                           # check runs on the next order day, by the live engine's own rule
A = run(old, "prep_old"); B = run(new, "prep_off"); C = run(new, "prep_on")
same_off = int(A["rows"] == B["rows"] and A["made"] == B["made"] and A["cols"] == B["cols"])
on_same = int(noold(A["rows"]) == noold(C["rows"]) and A["cols"] == C["cols"] and all(C["made"].get(k) == A["made"].get(k) for k in A["made"]))
no_empty = int(all(L(r) for r in C["rows"]))
total_sum = int(all(r["total_p"] == sum(int(l.get("value_p") or 0) for l in L(r) if not l.get("held")) for r in C["rows"]))
opt_same = int(C["kept_opt"] == C["opt"])
hits = stamps(C["rows"])
for n_, v_ in (("same_off", same_off), ("on_same", on_same), ("no_empty", no_empty), ("total_sum", total_sum), ("opt_same", opt_same)):
    if not v_:
        diffs.append(n_)
# the seeded hit: the first fixed row's first line, its dealer, 5 packs more
fr = next((r for r in A["rows"] if r["kind"] == "fixed" and L(r)), None)
seed_ok, seed_txt = 0, "no fixed line to seed"
if fr:
    l0 = L(fr)[0]
    seed = dict(sn=fr["supplier_norm"], vendor=fr["vendor"], item=l0["item"], qty=int(l0.get("qty") or 0) + 5, ps=int(l0.get("pack_size") or 1))
    SO, SN = run(old, "seed_old", seed), run(new, "seed_on", seed)
    YO, YN = run(old, "seed_sys_old", seed), run(new, "seed_sys_on", seed)
    k = (fr["supplier_norm"], "fixed")
    m_ok = noold(SO["rows"]) == noold(SN["rows"]) and (fr["vendor"], l0["item"], True) in stamps(SN["rows"])
    yo, yn = noold(YO["rows"]), noold(YN["rows"])
    raw = {(r["supplier_norm"], r["kind"]): {l["item"]: l for l in L(r)} for r in YN["rows"]}
    raised, rest = [], sorted(yo) == sorted(yn)
    for x in yo:                                               # on system a line may change ONLY as a same-dealer goes-once raise
        lo = {l["item"]: l for l in yo[x]["lines"]}; ln = {l["item"]: l for l in yn.get(x, {}).get("lines", [])}
        delta = 0
        for i in set(lo) | set(ln):
            a_, b_ = lo.get(i), ln.get(i)
            if a_ == b_:
                continue
            oa = (raw.get(x, {}).get(i) or {}).get("old_also") or {}
            good = (a_ and b_ and oa.get("same") is True and b_.get("qty_engine") == a_.get("qty") and int(b_.get("qty") or 0) > int(a_.get("qty") or 0)
                    and b_.get("value_p") == int(b_.get("qty")) * int(b_.get("rate_p") or 0)
                    and {kk: vv for kk, vv in b_.items() if kk not in ("qty", "qty_engine", "value_p")} == {kk: vv for kk, vv in a_.items() if kk not in ("qty", "value_p")})
            rest = rest and bool(good)
            if good:
                raised.append(i); delta += int(b_["value_p"]) - int(a_["value_p"])
        if x in yn:
            rest = rest and yn[x]["total_p"] - yo[x]["total_p"] == delta and {kk: vv for kk, vv in yn[x].items() if kk not in ("lines", "total_p")} == \
                {kk: vv for kk, vv in yo[x].items() if kk not in ("lines", "total_p")}
    a0 = {l["item"]: l for l in yo.get(k, {}).get("lines", [])}.get(l0["item"], {})
    b0 = {l["item"]: l for l in yn.get(k, {}).get("lines", [])}.get(l0["item"], {})
    rate = int(a0.get("rate_p") or 0)
    s_ok = rest and b0.get("qty") == seed["qty"] and l0["item"] in raised
    seed_ok = int(m_ok and s_ok)
    seed_txt = ("%s (%s): marg_sheet stamped, rows/qty/value/total identical %d; system raised %s -> %s (+Rs %d); every system change a same-dealer "
                "raise %d (raised: %s)") % (l0["item"], fr["vendor"], int(m_ok), a0.get("qty"), b0.get("qty"), (5 * rate) // 100, int(s_ok), ", ".join(sorted(raised)) or "-")
    if not seed_ok:
        diffs.append("seed")
P = run(old, "carry_old"); Q = run(new, "carry_new"); PF = run(old, "carry_fresh"); QF = run(new, "carry_fresh")
carry_same = int(P["carries"] == Q["carries"] and P["res"] == Q["res"] and P["source"] == Q["source"] and PF["carries"] == QF["carries"] and PF["res"] == QF["res"])
S0 = run(old, "carry_sys"); S1 = run(new, "carry_sys"); SF0 = run(old, "carry_sys_fresh"); SF1 = run(new, "carry_sys_fresh")
if not carry_same:
    diffs.append("carry")
wd_same, oldset_same = int(C.get("wd_same", 0)), int(C.get("oldset_same", 0))
if not wd_same:
    diffs.append("order_s778_wd written")
if not oldset_same:
    diffs.append("old-line set")
ok = int(same_off and on_same and no_empty and total_sum and opt_same and seed_ok and carry_same and wd_same and oldset_same
         and str(A.get("engine")).startswith("spine"))
nopt = sum(len(v) for v in C["kept_opt"].values())
print("S997 day %s (asked %s; the next order day by the engine's rule) engine %s" % (day, ASKED, (A.get("engine") or "?").split()[0] if A.get("engine") else "?"))
print("   rows: old %d, new switched off %d (identical %d), new on %d (identical but the old_also stamp %d; no row without a line %d)" % (
    len(A["rows"]), len(B["rows"]), same_off, len(C["rows"]), on_same, no_empty))
print("   kept lines %d = %d; total_p old Rs %d, new on Rs %d; sum of the kept lines on every row %d" % (
    sum(len(L(r)) for r in A["rows"]), sum(len(L(r)) for r in C["rows"]), sum(r["total_p"] for r in A["rows"]) // 100, sum(r["total_p"] for r in C["rows"]) // 100, total_sum))
print("   optional kept in order_optional: %d lines on %d suppliers (%s) -- equal to the plan's own %d; all-optional suppliers %d (no row)" % (
    nopt, len(C["kept_opt"]), ", ".join("%s: %s" % (vn, ", ".join(x[0] for x in v)) for vn, v in sorted(C["kept_opt"].items())) or "-", opt_same,
    C["made"].get("optional_only", 0)))
print("   goes once (real old lines): %d hits (%s); the old-line set read only = order_s778.red_lines + D1053 filter %d (%d lines); order_s778_wd untouched %d" % (
    len(hits), ", ".join(h[1] for h in hits) or "-", oldset_same, C.get("oldset", 0), wd_same))
print("   seeded hit: " + seed_txt)
print("   carry_pass on %s: old wrote %s / new %s (rows %d / %d); from no carry: old %s / new %s; identical %d" % (
    P["source"], P["res"].get("written"), Q["res"].get("written"), len(P["carries"]), len(Q["carries"]), PF["res"].get("written"), QF["res"].get("written"), carry_same))
print("   on system (K-C, for the record): old wrote %d, new %d; from no carry: old %d, new %d" % (
    S0["res"].get("written", 0), S1["res"].get("written", 0), SF0["res"].get("written", 0), SF1["res"].get("written", 0)))
if diffs:
    print("   differences: " + "; ".join(diffs[:8]))
print("S997 ok=%d same_off=%d on_same=%d no_empty=%d opt_same=%d total_sum=%d seed=%d carry_same=%d wd_same=%d oldset_same=%d rows=%d/%d optional=%d hits=%d" % (
    ok, same_off, on_same, no_empty, opt_same, total_sum, seed_ok, carry_same, wd_same, oldset_same, len(A["rows"]), len(C["rows"]), nopt, len(hits)))
sys.exit(0 if ok else 1)
