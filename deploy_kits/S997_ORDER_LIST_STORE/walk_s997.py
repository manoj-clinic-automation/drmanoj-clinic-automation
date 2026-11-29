#!/usr/bin/env python3
"""walk_s997.py -- kit S997_ORDER_LIST_STORE, made-up figures only (no person's data; one throw-away file for the locked-database case).
    python -B walk_s997.py --app <folder holding order_rules.py, order_track.py, order_sheet.py, purchase_app.py, order_s778.py> [--dump F]
    python -B walk_s997.py --compare <FROM dump> <TO dump>
The scenario (prepare_day, the re-make, carry_pass) runs on whatever file --app holds: on the FROM files the S997 checks go red because
those calls do not do the new things (the CONTROL: 'FAIL B1 ' must appear). --compare then asserts the two files' outputs of the SAME
calls differ only where S997 means them to: the goes-once stamp (old_also) on marg_sheet, the raised quantity on system, the carry on
system. Exit 0 = every check passes."""
import argparse, copy, datetime as dt, json, os, sqlite3, sys, tempfile
ap = argparse.ArgumentParser(); ap.add_argument("--app"); ap.add_argument("--dump"); ap.add_argument("--compare", nargs=2); a = ap.parse_args()
R = []
def ck(name, ok, info=""):
    R.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name + ("  " + str(info) if info else ""))
def done(tag):
    n_ok = sum(1 for _, x in R if x)
    print("%s S997: %d/%d" % (tag, n_ok, len(R)))
    sys.exit(0 if n_ok == len(R) else 1)
def noold(rows):
    out = {}
    for k, r in rows.items():
        r = dict(r); r["lines"] = [{kk: vv for kk, vv in l.items() if kk != "old_also"} for l in r["lines"]]; out[k] = r
    return out
if a.compare:
    O, N = (json.load(open(p)) for p in a.compare)
    ck("X0 prepare_day's counts: S994's keys the same", all(O["made"].get(k) == N["made"].get(k) for k in ("fixed", "interim", "held", "skipped")), (O["made"], N["made"]))
    ck("X1 marg_sheet prepare: the same rows, columns, lines, quantities, values, totals -- only the old_also stamp added",
       noold(O["prep"]) == noold(N["prep"]) and sorted(O["prep"]) == sorted(N["prep"])
       and any(l.get("old_also") for r in N["prep"].values() for l in r["lines"]) and not any(l.get("old_also") for r in O["prep"].values() for l in r["lines"]))
    od, nd = noold(O["prep_sys"]), noold(N["prep_sys"])
    k = "DELTA|fixed"
    rest = sorted(x for x in od if x != k) == sorted(x for x in nd if x != k) and all(od[x] == nd[x] for x in od if x != k)
    dl = {l["item"]: l for l in nd.get(k, {}).get("lines", [])}; ol = {l["item"]: l for l in od.get(k, {}).get("lines", [])}
    d1 = dl.get("D1 TAB", {}); o1 = ol.get("D1 TAB", {})
    others = all(dl[i] == ol.get(i) for i in dl if i != "D1 TAB")
    ck("X2 system prepare: only DELTA's D1 differs (5 -> 8 strips, its value, qty_engine) and DELTA's total by the difference", rest and others
       and o1.get("qty") == 5 and d1.get("qty") == 8 and d1.get("qty_engine") == 5 and d1.get("value_p") == 7200
       and nd[k]["total_p"] - od[k]["total_p"] == 7200 - 4500, (o1.get("qty"), d1.get("qty"), nd.get(k, {}).get("total_p"), od.get(k, {}).get("total_p")))
    ck("X3 the re-make: the same rows as S994's re-make (the all-optional THETA kept, as S644 keeps a supplier no longer in the plan) "
       "-- only the old_also stamp added", noold(O["remake"]) == noold(N["remake"]) and O["remake"]["THETA|fixed"]["lines"][0]["item"] == "T1 TAB")
    ck("X4 carry_pass on marg_sheet: the same carry rows", O["carry_marg"] == N["carry_marg"])
    ck("X5 carry_pass on system: the one short Marg's open order carries now has its row (old: none)", O["carry_sys"] == [] and len(N["carry_sys"]) == 1)
    done("COMPARE")
if os.path.abspath(a.app) == os.path.dirname(os.path.abspath(__file__)):
    sys.exit("the walk never imports from its own folder (F-1756)")
sys.path.insert(0, os.path.abspath(a.app))
import order_rules as o                                              # noqa: E402
import order_track as OT                                             # noqa: E402
import order_sheet as OS                                             # noqa: E402
has = hasattr(o, "KIT_S997")
DUMP = {}
ck("A0 the S997 block is in order_rules.py (for the record; the checks below are the scenario's own)", has)
T = dt.date(2027, 3, 31); TS = T.isoformat()
def L(item, qty, rate, ps=10, on_hand=50, **kw):
    d = dict(item=item, qty=qty, rate_p=rate, value_p=qty * rate, pack_size=ps, packing="1*%d" % ps, unit="strip", on_hand=on_hand, per_day=1.0,
             cover_after=20.0, why=["need"]); d.update(kw); return d
def Opt(item, qty, rate, **kw):
    return L(item, qty, rate, optional=True, **kw)
def vend(name, lines, opt=None, held=""):
    v = dict(vendor=name, lines=lines, total_p=sum(l["value_p"] for l in lines), held=held)
    if opt:
        v["optional"] = opt
    return v
PLAN1 = dict(today=TS, vendors={
    "ALPHA": vend("ALPHA PHARMA", [L("A1 TAB", 10, 1000)], [Opt("A2 CAP", 4, 500)]),
    "GAMMA": vend("GAMMA MED", [L("G1 TAB", 6, 2000), L("G2 SYP", 3, 1500)]),
    "DELTA": vend("DELTA PHARMA", [L("D1 TAB", 5, 900), L("D2 SYP", 2, 4000, ps=1), L("KNEE SUPPORT HINGED M", 1, 60000, ps=1)]),
    "IOTA": vend("IOTA DRUGS", [L("I1 TAB", 5, 1000)], [Opt("I2 GEL", 2, 3000)]),
    "THETA": vend("THETA MED", [L("T1 TAB", 8, 2500)])},
    optional_only={"BETA": dict(vendor="BETA AGENCIES", lines=[], total_p=0, held="", optional=[Opt("B1 TAB", 3, 700), Opt("B2 OINT", 1, 9000, ps=1)])})
IP1 = dict(today=TS, vendors={"EPS": dict(vendor="EPS PHARMA", lines=[L("E1 CAP", 3, 1200)], total_p=3600, next_order_day="2027-04-05")})
OLD = [dict(kind="carry", ref="11", sn="DELTA", vendor="DELTA PHARMA", item="D1 TAB", packs=8, pack_size=10, qty_text="8 strips", day="2027-03-25", age=4, fs=["D1 TAB"]),
       dict(kind="late", ref="5:6", sn="ZETA", vendor="ZETA MED", item="D2 SYP", packs=3, pack_size=1, qty_text="3", day="2027-03-26", age=3, fs=["D2 SYP"]),
       dict(kind="old", ref="77", sn="DELTA", vendor="DELTA PHARMA", item="KNEE SUPPORT HINGED L", packs=2, pack_size=1, qty_text="2", day="2027-03-24", age=5,
            fs=["KNEE SUPPORT HINGED L"]),
       dict(kind="carry", ref="12", sn="EPS", vendor="EPS PHARMA", item="E1 CAP", packs=1, pack_size=10, qty_text="1 strip", day="2027-03-27", age=3, fs=["E1 CAP"])]
PLAN2 = copy.deepcopy(PLAN1)
PLAN2["vendors"].pop("THETA"); PLAN2["optional_only"]["THETA"] = dict(vendor="THETA MED", lines=[], total_p=0, held="", optional=[Opt("T1 TAB", 8, 2500)])
PLAN2["vendors"]["IOTA"] = vend("IOTA DRUGS", [L("I1 TAB", 5, 1000), L("I2 GEL", 2, 3000)])
PLAN2["vendors"]["ALPHA"] = vend("ALPHA PHARMA", [L("A1 TAB", 12, 1000)], [Opt("A2 CAP", 4, 500)])
state = dict(plan=PLAN1, ip=IP1, old=OLD, boom=False, hook=None)
def _plan(con, today=None, suppliers=None):
    d = copy.deepcopy(state["plan"]); d["vendors"] = {k: v for k, v in d["vendors"].items() if suppliers is None or k in suppliers}; return d
def _ip(con, today=None):
    if state["hook"]:
        h, state["hook"] = state["hook"], None; h(con)
    return copy.deepcopy(state["ip"])
def _old(con):
    if state["boom"]:
        raise RuntimeError("made-up reader fault")
    return copy.deepcopy(state["old"])
o.plan, o.interim_plan = _plan, _ip
o.rules = lambda con: [dict(supplier_norm=k) for k in ("ALPHA", "BETA", "GAMMA", "DELTA", "IOTA", "THETA")]
o.is_order_day = lambda con, r, d: True
o._s470_inputs_note = lambda process=False: None
REAL_OLD = getattr(o, "_s997_old_lines", None)                     # the block's own read-only reader, walked in G
o._s997_old_lines = _old                                             # the walk's old lines for the scenario
def db(s997="1", model="fixed", source="marg_sheet", path=":memory:"):
    c = sqlite3.connect(path, timeout=0.2); c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    for k, v in (("order.s997", s997), ("order.model", model), ("order.source", source)):
        c.execute("INSERT INTO setting VALUES (?,?,'walk')", (k, v))
    c.commit(); o.ensure(c); return c
def setv(c, k, v):
    c.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,'walk')", (k, v)); c.commit()
def cols(c):
    return sorted(r[1] for r in c.execute("PRAGMA table_info(order_proposal)"))
def rows(c, day=TS):
    out = {}
    for r in c.execute("SELECT * FROM order_proposal WHERE day=? ORDER BY supplier_norm, kind", (day,)):
        r = dict(r); r.pop("prepared_at", None); r.pop("id", None); r["lines"] = json.loads(r["lines"] or "[]")
        out["%s|%s" % (r["supplier_norm"], r["kind"])] = r
    return out
class Row(dict):
    def __missing__(self, k):
        return None
def row(c, sn, kind="fixed"):
    r = c.execute("SELECT * FROM order_proposal WHERE day=? AND supplier_norm=? AND kind=?", (TS, sn, kind)).fetchone()
    return Row(dict(r)) if r else Row()
def its(js):
    return [l["item"] for l in json.loads(js or "[]")]
def opt(c, sn):
    try:
        r = c.execute("SELECT lines FROM order_optional WHERE day=? AND supplier_norm=?", (TS, sn)).fetchone()
    except sqlite3.Error:
        return None
    return its(r[0]) if r else None
def edits(c):
    try:
        return c.execute("SELECT COUNT(*) FROM order_proposal_edit").fetchone()[0]
    except sqlite3.Error:
        return -1
def call(fn, *x, **kw):
    f = getattr(o, fn, None)
    return f(*x, **kw) if f else ({}, 0)
# ---- A: the store
c = db("1")
ck("A1 s997 on: ensure makes order_optional and order_proposal_edit; order_proposal is not altered", o._has(c, "order_optional") and o._has(c, "order_proposal_edit")
   and "optional_lines" not in cols(c))
try:
    o.ensure(c); o.ensure(c); twice = True
except Exception as e:                                               # noqa: BLE001
    twice = e
ck("A2 ensure twice: idempotent", twice is True)
c0 = db("0")
ck("A3 s997=0: ensure makes no table", not o._has(c0, "order_optional") and not o._has(c0, "order_proposal_edit"))
# ---- B: prepare_day on marg_sheet (the live source)
m = o.prepare_day(c, T)
DUMP["made"], DUMP["prep"] = m, rows(c)
a1 = row(c, "ALPHA")
ck("B1 the optional line kept in order_optional, the row as S994 writes it", its(a1["lines"]) == ["A1 TAB"] and opt(c, "ALPHA") == ["A2 CAP"] and a1["total_p"] == 10000,
   (its(a1["lines"]), opt(c, "ALPHA")))
ck("B2 an all-optional supplier: NO order_proposal row; its optional lines kept", not row(c, "BETA") and opt(c, "BETA") == ["B1 TAB", "B2 OINT"], opt(c, "BETA"))
allr = rows(c)
ck("B3 every row: total_p = the sum of its lines; no optional line in lines; no row with no line", allr and all(
    r["total_p"] == sum(l["value_p"] for l in r["lines"]) and r["lines"] and not any(l.get("optional") for l in r["lines"]) for r in allr.values()))
before = (rows(c), opt(c, "ALPHA"), opt(c, "BETA")); o.prepare_day(c, T)
ck("B5 prepare_day again: nothing changes", (rows(c), opt(c, "ALPHA"), opt(c, "BETA")) == before)
cA, cB = db("0"), db("0")
mA = o.prepare_day(cA, T); mB = o._prepare_day_before_s997(cB, T) if has else None
ck("B6 s997=0: prepare_day writes exactly what S994's prepare_day writes", has and rows(cA) == rows(cB) and mA == mB)
ck("B7 s997=0: no table made by the prepare", not o._has(cA, "order_optional") and not o._has(cA, "order_proposal_edit"))
cZ = db("1"); o.prepare_day(cZ, T); cZ0 = db("0"); o.prepare_day(cZ0, T)
ck("B8 s997 on vs off, marg_sheet: every row and its quantities the same but the old_also stamp", noold(rows(cZ)) == noold(rows(cZ0)) and has)
# ---- D: goes once
dl = {l["item"]: l for l in json.loads(row(c, "DELTA")["lines"] or "[]")}
d1 = dl.get("D1 TAB", {})
ck("D1 marg_sheet, same dealer: stamped ONLY -- qty 5, value, total unchanged, no qty_engine", (d1.get("old_also") or {}).get("same") is True and d1.get("qty") == 5
   and d1.get("value_p") == 4500 and "qty_engine" not in d1 and row(c, "DELTA")["total_p"] == 4500 + 8000 + 60000, {k: d1.get(k) for k in ("qty", "value_p", "qty_engine")})
d2 = dl.get("D2 SYP", {})
ck("D2 another dealer: stamped, the old line named", d2.get("qty") == 2 and (d2.get("old_also") or {}).get("supplier") == "ZETA MED"
   and (d2.get("old_also") or {}).get("same") is False, d2.get("old_also"))
ck("D3 a loose name (HINGED M vs the old HINGED L, one 20-character clip): not matched", dl and "old_also" not in dl.get("KNEE SUPPORT HINGED M", {"old_also": 1}))
e1 = json.loads(row(c, "EPS", "interim")["lines"] or "[{}]")[0]
ck("D4 interim line: stamped, quantity kept", e1.get("qty") == 3 and (e1.get("old_also") or {}).get("ref") == "12")
cov = call("s997_covered_old", c, TS)
ck("D5 s997_covered_old names the three covered old lines", sorted(x["ref"] for x in (cov if isinstance(cov, list) else [])) == ["11", "12", "5:6"])
ck("D6 the counts: optional_only 1, old_also 3, S994's counts as S994 counts them", m.get("optional_only") == 1 and m.get("old_also") == 3 and m.get("skipped") == 1, m)
state["boom"] = True
cF = db("1"); o.prepare_day(cF, T)
state["boom"] = False
ck("D7 the old-line reader fails: the list is made, nothing stamped", has and noold(rows(cF)) == noold(rows(c)) and not any(l.get("old_also") for r in rows(cF).values() for l in r["lines"]))
if has:
    g0 = o._s997_guard; o._s997_guard = lambda d, old, rq: (d["vendors"].__setitem__("DELTA", None), 1 / 0)
cG = db("1"); o.prepare_day(cG, T)
if has:
    o._s997_guard = g0
ck("D7b the guard itself fails half way: no guard today, the list exactly as the engine made it", has and rows(cG) == noold(rows(c)))
cS = db("1", source="system"); o.prepare_day(cS, T); DUMP["prep_sys"] = rows(cS)
s1 = next((l for l in json.loads(row(cS, "DELTA")["lines"] or "[]") if l["item"] == "D1 TAB"), {})
ck("D9 system: the same dealer's line takes the larger quantity (5 -> 8), value, qty_engine and total follow", s1.get("qty") == 8 and s1.get("value_p") == 7200
   and s1.get("qty_engine") == 5 and row(cS, "DELTA")["total_p"] == 7200 + 8000 + 60000, {k: s1.get(k) for k in ("qty", "qty_engine")})
# ---- C: the edits
n0 = edits(c)
r1, s1_ = call("s997_tick", c, TS, "ALPHA", "A2 CAP", True, "owner"); a1 = row(c, "ALPHA")
ck("C1 tick on: the line joins the row, total recomputed, optional emptied, one edit row", s1_ == 200 and its(a1["lines"]) == ["A1 TAB", "A2 CAP"] and a1["total_p"] == 12000
   and opt(c, "ALPHA") == [] and edits(c) == n0 + 1, (s1_, r1))
r2, s2 = call("s997_tick", c, TS, "ALPHA", "A2 CAP", False, "owner"); a1 = row(c, "ALPHA")
ck("C2 tick off: back to optional, total back", s2 == 200 and its(a1["lines"]) == ["A1 TAB"] and a1["total_p"] == 10000 and opt(c, "ALPHA") == ["A2 CAP"])
r3, s3 = call("s997_tick", c, TS, "BETA", "B2 OINT", True, "darpan"); b = row(c, "BETA")
ck("C3 tick on a supplier with no row: the row made in S994's shape (open, fixed, no reason), the line only", s3 == 200 and b["status"] == "open" and b["kind"] == "fixed"
   and b["reason"] == "" and b["vendor"] == "BETA AGENCIES" and its(b["lines"]) == ["B2 OINT"] and b["total_p"] == 9000 and opt(c, "BETA") == ["B1 TAB"], (s3, r3))
snap = row(c, "BETA"); r4, s4 = call("s997_tick", c, TS, "BETA", "B2 OINT", False, "darpan")
ck("C4 tick off the last line: refused (409 last_line), the row kept (S644: a row is never emptied)", s4 == 409 and r4.get("error") == "last_line" and row(c, "BETA") == snap)
r5, s5 = call("s997_remove", c, TS, "THETA", "T1 TAB", "owner")
ck("C4b remove the last line: refused the same way", s5 == 409 and r5.get("error") == "last_line" and its(row(c, "THETA")["lines"]) == ["T1 TAB"])
for stt in ("sent", "darpan_ok", "merged"):
    c.execute("UPDATE order_proposal SET status=? WHERE day=? AND supplier_norm='ALPHA' AND kind='fixed'", (stt, TS)); c.commit()
    snap = row(c, "ALPHA"); k = edits(c)
    rr, ss = call("s997_tick", c, TS, "ALPHA", "A2 CAP", True, "owner"); rq, sq = call("s997_set_qty", c, TS, "ALPHA", "A1 TAB", 3, "owner")
    ck("C5 %s: tick and quantity refused (409 final), nothing written" % stt, ss == 409 and rr.get("error") == "final" and sq == 409 and row(c, "ALPHA") == snap
       and edits(c) == k and opt(c, "ALPHA") == ["A2 CAP"])
c.execute("UPDATE order_proposal SET status='open' WHERE day=? AND supplier_norm='ALPHA' AND kind='fixed'", (TS,)); c.commit()
setv(c, "order.s997", "0"); snap = rows(c); k = edits(c)
rr, ss = call("s997_tick", c, TS, "ALPHA", "A2 CAP", True, "owner"); ra, sa = call("s997_add", c, TS, "ALPHA", "NEW TAB", 2, "owner", rate_p=100)
ck("C6 s997=0: the edits refuse (409 off) and write nothing", ss == 409 and rr.get("error") == "off" and sa == 409 and rows(c) == snap and edits(c) == k)
setv(c, "order.s997", "1")
rq, sq = call("s997_set_qty", c, TS, "GAMMA", "G2 SYP", 9, "owner"); rr, sr = call("s997_remove", c, TS, "GAMMA", "G1 TAB", "owner")
ra, sa = call("s997_add", c, TS, "GAMMA", "NEW TAB", 2, "owner", pack_size=10, rate_p=450)
g = row(c, "GAMMA"); gl = {l["item"]: l for l in json.loads(g["lines"] or "[]")}
ck("C7 quantity, remove, add: the list and total follow", (sq, sr, sa) == (200, 200, 200) and sorted(gl) == ["G2 SYP", "NEW TAB"] and gl["G2 SYP"]["qty"] == 9
   and g["total_p"] == 13500 + 900, (sq, sr, sa, g["total_p"]))
ck("C7b a changed quantity keeps the engine's beside it (qty_engine 3)", gl.get("G2 SYP", {}).get("qty_engine") == 3)
rz, sz = call("s997_set_qty", c, TS, "GAMMA", "G2 SYP", 0, "owner"); rn, sn_ = call("s997_tick", c, TS, "GAMMA", "G2 SYP", True, "owner")
rd, sd = call("s997_add", c, TS, "GAMMA", "NEW TAB", 1, "owner", rate_p=1); rx, sx = call("s997_tick", c, TS, "ALPHA", "A2 CAP'; DROP TABLE order_proposal; --", True, "owner")
ck("C8 refused: quantity 0 (400), tick of a line not optional, a second add, a name with SQL in it", (sz, sn_, sd, sx) == (400, 409, 409, 409) and o._has(c, "order_proposal"))
lg = [r[0] for r in c.execute("SELECT action FROM order_proposal_edit ORDER BY id")] if o._has(c, "order_proposal_edit") else []
ck("C9 the edit log: one row per change made", lg == ["tick_on", "tick_off", "tick_on", "qty", "remove", "add"], lg)
if has:                                                              # the row changed between the read and the write
    _do = o._s997_do
    def _do2(lines, op, action, item, after=None, who=""):
        r = _do(lines, op, action, item, after, who)
        c.execute("UPDATE order_proposal SET lines=? WHERE day=? AND supplier_norm='ALPHA' AND kind='fixed'", (json.dumps([L("A1 TAB", 11, 1000)]), TS))
        return r
    o._s997_do = _do2
snap, k = row(c, "ALPHA"), edits(c)
rc, sc = call("s997_tick", c, TS, "ALPHA", "A2 CAP", True, "owner")
if has:
    o._s997_do = _do
ck("C11 the row changed under the edit: 409 changed, rolled back whole (row, optional, log)", sc == 409 and rc.get("error") == "changed" and row(c, "ALPHA") == snap
   and edits(c) == k and opt(c, "ALPHA") == ["A2 CAP"] and not c.in_transaction, rc)
c.execute("CREATE TABLE IF NOT EXISTS walk_scratch (x INTEGER)"); c.commit(); c.execute("INSERT INTO walk_scratch VALUES (1)")
rb, sb = call("s997_tick", c, TS, "ALPHA", "A2 CAP", True, "owner")
pend = c.in_transaction and c.execute("SELECT COUNT(*) FROM walk_scratch").fetchone()[0] == 1
c.rollback()
ck("C12 an open transaction on the connection: 503 busy, the caller's work neither committed nor rolled back", sb == 503 and rb.get("error") == "busy" and pend
   and c.execute("SELECT COUNT(*) FROM walk_scratch").fetchone()[0] == 0)
tmpd = tempfile.mkdtemp(prefix="walk_s997_"); fp = os.path.join(tmpd, "w.db")
cl = db("1", path=fp); o.prepare_day(cl, T)
c2 = sqlite3.connect(fp, timeout=0.2); c2.execute("BEGIN IMMEDIATE")
rl, sl = call("s997_tick", cl, TS, "ALPHA", "A2 CAP", True, "owner")
c2.rollback(); c2.close()
ck("C13 a locked database: 503 busy, no exception, nothing written", sl == 503 and rl.get("error") == "busy" and opt(cl, "ALPHA") == ["A2 CAP"] and not cl.in_transaction, (sl, rl))
cl.close()
for f in os.listdir(tmpd):
    os.remove(os.path.join(tmpd, f))
os.rmdir(tmpd)
# ---- E: the re-make (S644's relist)
def remake(cc, s997="1"):
    setv(cc, "order.model", "levels"); setv(cc, "order.s997", s997)
    cc.execute("INSERT OR REPLACE INTO order_notice (day, slot, text, sent, at) VALUES (?,?,?,?,?)", (TS, "made_through", '{"x": 1}', None, "2027-03-31T09:00:00")); cc.commit()
    state["plan"] = PLAN2
    o._s644_inputs_now = lambda con, today: '{"x": 2}'
    try:
        return o._s644_relist(cc, T, dt.datetime(2027, 3, 31, 10, 0))
    finally:
        state["plan"] = PLAN1
cQ = db("1"); o.prepare_day(cQ, T); remake(cQ); DUMP["remake"] = rows(cQ)
cR = db("1"); o.prepare_day(cR, T)
call("s997_tick", cR, TS, "ALPHA", "A2 CAP", True, "owner"); call("s997_tick", cR, TS, "IOTA", "I2 GEL", True, "owner")
call("s997_set_qty", cR, TS, "GAMMA", "G2 SYP", 9, "owner"); call("s997_add", cR, TS, "GAMMA", "NEW TAB", 2, "owner", rate_p=450)
state["hook"] = lambda con: call("s997_set_qty", con, TS, "DELTA", "D2 SYP", 4, "owner")   # an edit landing while the re-make computes
word = remake(cR)
a1, i1, t1, g1, dd = row(cR, "ALPHA"), row(cR, "IOTA"), row(cR, "THETA"), row(cR, "GAMMA"), row(cR, "DELTA")
ck("E0 the re-make ran", str(word).startswith("relisted"), word)
ck("E1 a tick survives the re-make (still optional): A2 in the row, A1's new quantity, total = both", its(a1["lines"]) == ["A1 TAB", "A2 CAP"] and a1["total_p"] == 14000
   and opt(cR, "ALPHA") == [], (its(a1["lines"]), a1["total_p"]))
ck("E2 a ticked line no longer optional after the re-make: once, not twice", its(i1["lines"]) == ["I1 TAB", "I2 GEL"] and opt(cR, "IOTA") == [])
ck("E3 F-1804 as ruled: THETA, now all-optional, keeps its row as S644 keeps a supplier no longer in the plan; T1 not also optional",
   its(t1["lines"]) == ["T1 TAB"] and opt(cR, "THETA") == [], (its(t1["lines"]), opt(cR, "THETA")))
gl = {l["item"]: l for l in json.loads(g1["lines"] or "[]")}
ck("E4 a quantity and an add survive the re-make", gl.get("G2 SYP", {}).get("qty") == 9 and "NEW TAB" in gl and g1["total_p"] == sum(l["value_p"] for l in gl.values()))
d2 = next((l for l in json.loads(dd["lines"] or "[]") if l["item"] == "D2 SYP"), {})
ck("E5 an edit committed while the re-make was computing is not lost (D2 4)", d2.get("qty") == 4 and dd["total_p"] == sum(l["value_p"] for l in json.loads(dd["lines"])), d2.get("qty"))
cS1, cT1 = db("0"), db("0"); o.prepare_day(cS1, T); o.prepare_day(cT1, T)
wS = remake(cS1, "0")
setv(cT1, "order.model", "levels"); cT1.execute("INSERT OR REPLACE INTO order_notice (day, slot, text, sent, at) VALUES (?,?,?,?,?)", (TS, "made_through", '{"x": 1}', None, "x")); cT1.commit()
state["plan"] = PLAN2
wT = o._s644_relist_before_s997(cT1, T, dt.datetime(2027, 3, 31, 10, 0)) if has else None
state["plan"] = PLAN1
ck("E6 s997=0: the re-make is S994's, row for row", has and wS == wT and rows(cS1) == rows(cT1), (wS, wT))
ck("E7 no row with no line anywhere", all(r["lines"] for cc in (c, cR, cQ, cS) for r in rows(cc).values()))
# ---- F: order_track.carry_pass (F-1805)
def carry_db(src, s997="1"):
    cc = sqlite3.connect(":memory:"); cc.row_factory = sqlite3.Row
    cc.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    for k_, v_ in (("order.source", src), ("order.s997", s997), ("order.track_since", "2027-03-01")):
        cc.execute("INSERT INTO setting VALUES (?,?,'walk')", (k_, v_))
    cc.commit(); return cc
SH = [dict(id=1, sn="DELTA", vendor="DELTA PHARMA", created_at="2027-03-20T10:00:00", lines=[dict(id=101, state="short", item="D1 TAB", short=3, short_text="3 strips",
                                                                                            pack_size=10, reason="marg_short")])]
OT.light_all = lambda con, now, oids=None, since_d=None: copy.deepcopy(SH)
OT._marg_items = lambda con: {"DELTA": {"D1 TAB"}}
OT._ordered_since = lambda con, sn, item, at, exclude=None: None
OT.gone = lambda con: ({}, {})
OS.audit = lambda *x, **k: None
NOW = dt.datetime(2027, 3, 31, 9, 0)
def carries(cc):
    return [dict(r) for r in cc.execute("SELECT item, qty, dropped_by, done_at FROM order_carry ORDER BY id")]
cm = carry_db("marg_sheet"); OT.carry_pass(cm, NOW); OT.carry_pass(cm, NOW); DUMP["carry_marg"] = carries(cm)
ck("F1 marg_sheet (live): a short line on Marg's open order gets no carry row (as before)", carries(cm) == [] and OT.carries_plan(cm, NOW) == [])
cy = carry_db("system"); r1 = OT.carry_pass(cy, NOW); r2 = OT.carry_pass(cy, NOW); DUMP["carry_sys"] = carries(cy)
ck("F2 system + s997 on: the carry row written once, not dropped as marg_order", carries(cy) == [dict(item="D1 TAB", qty=3, dropped_by=None, done_at=None)]
   and r1.get("written") == 1 and r2.get("written") == 0, carries(cy))
cz = carry_db("system", "0"); OT.carry_pass(cz, NOW); cd = carry_db("darpan"); OT.carry_pass(cd, NOW)
ck("F3 system with s997=0, and darpan: no carry row (as before)", carries(cz) == [] and carries(cd) == [])
cp = carry_db("system"); OT._ensure_carry(cp)
ck("F4 carries_plan says the same as carry_pass on system", len(OT.carries_plan(cp, NOW)) == 1)
# ---- G: the read-only old-line set against order_s778.red_lines itself (made-up sources; order.d1053 = 0 and 1)
import order_s778 as S7                                              # noqa: E402
import order_d1053 as D53                                            # noqa: E402
CARRIES = [dict(id=21, supplier_norm="DELTA", vendor="DELTA PHARMA", item="D1 TAB", qty=8, pack_size=10, from_at="2027-03-25T10:00:00", at="2027-03-26T09:00:00",
                from_order_id=301),
           dict(id=22, supplier_norm="ZETA", vendor="ZETA MED", item="Z9 CAP", qty=2, pack_size=10, from_at="2027-03-24T10:00:00", at="2027-03-25T09:00:00",
                from_order_id=302)]
OT.open_carries = lambda con, sn=None: copy.deepcopy(CARRIES)
OT.late_orders = lambda con, now, rows=None: []
OT._ordered_since = lambda con, sn, item, at, exclude=None: None
OS.open_order = lambda con, t=None: dict(groups=dict(old=[], to_order=[], in_line=[], ordered=[]))
OS.entries = lambda con, t=None, with_ortho=True: []
OS.qty_of = lambda l, en=False, pend=False, recv=False, con=None: str(l.get("qty"))
S7.forms = lambda con, item, sn=None: {S7.norm(item)}
D53.arrived = lambda con, c, cache=None: ("marg", "B1", "2027-03-30") if c.get("item") == "Z9 CAP" else None   # Z9 came
os.environ["ORDER_TODAY"] = TS
OS.now = lambda: dt.datetime(2027, 3, 31, 9, 0)
def gset(d1053):
    cc = sqlite3.connect(":memory:"); cc.row_factory = sqlite3.Row
    cc.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    for k_, v_ in (("order.d1053", d1053), ("order.source", "marg_sheet"), ("order.carry_on_card", "0"), ("order.old_show_days", "60")):
        cc.execute("INSERT INTO setting VALUES (?,?,'walk')", (k_, v_))
    cc.commit(); S7.ensure(cc); cc.commit()
    key = lambda L_: sorted((x["kind"], x["ref"], x["sn"], x["item"], x["packs"], x["pack_size"], x["day"]) for x in L_)
    mine = key(REAL_OLD(cc)) if REAL_OLD else None
    theirs = key(D53.red_lines_filter(cc, S7.red_lines(cc, False)))
    return mine, theirs
m0, t0 = gset("0"); m1, t1 = gset("1")
ck("G1 order.d1053=0: the read-only old-line set equals order_s778.red_lines exactly (the came line kept, as red_lines keeps it)",
   m0 == t0 and len(t0) == 2, (len(m0 or []), len(t0)))
ck("G2 order.d1053=1: it equals red_lines with D1053's filter (the came line out)", m1 == t1 and len(t1) == 1, (len(m1 or []), len(t1)))
if a.dump:
    json.dump(DUMP, open(a.dump, "w"), default=str, sort_keys=True)
done("WALK")
