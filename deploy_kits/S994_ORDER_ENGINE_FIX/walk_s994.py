#!/usr/bin/env python3
"""walk_s994.py -- kit S994_ORDER_ENGINE_FIX, made-up figures only (no person's data, no database file).
    python -B walk_s994.py --app <folder holding order_rules.py, purchase_app.py, order_s778.py>
Exit 0 = every check passes. Run against the FROM order_rules.py the S994 checks go red (the CONTROL)."""
import argparse, datetime as dt, os, random, sqlite3, sys
ap = argparse.ArgumentParser(); ap.add_argument("--app", required=True); a = ap.parse_args()
if os.path.abspath(a.app) == os.path.dirname(os.path.abspath(__file__)):
    sys.exit("the walk never imports from its own folder (F-1756)")
sys.path.insert(0, os.path.abspath(a.app))
import order_rules as o                                              # noqa: E402
R = []
def ck(name, ok, info=""):
    R.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name + ("  " + str(info) if info else ""))
has = hasattr(o, "KIT_S994")
ck("A0 the S994 block is in the file", has)
E = dt.date(2027, 3, 31)
def series(vals):                                                  # newest first
    return {E - dt.timedelta(days=i): float(v) for i, v in enumerate(vals) if v}
# ---- F5: the bulk-sale rule was dropped in the proof; model_rate is S644's own
S = getattr(o, "_S994", None)
ck("B1 model_rate is S644's own (no S994 bulk rule)", has and not hasattr(o, "_model_rate_before_s994") and "def model_rate" in open(o.__file__, encoding="utf-8").read())
def flagged(fn, *x, **kw):
    if S is None:
        return fn(*x)
    S.nth = kw.get("nth", 1)
    try:
        return fn(*x)
    finally:
        S.nth = 1
rnd = random.Random(994)
# ---- F2 the floor: Nth largest day
bd = getattr(o, "_model_big_day_before_s994", o.model_big_day)
s4 = series([0, 5, 0, 9, 0, 9, 3] + [0] * 21)
ck("C1 nth=1: the largest day as S644", flagged(o.model_big_day, s4, E, 28, nth=1) == bd(s4, E, 28))
ck("C2 nth=2: the second largest day (9 on the earlier date)", flagged(o.model_big_day, s4, E, 28, nth=2) == (9.0, E - dt.timedelta(days=5)),
   flagged(o.model_big_day, s4, E, 28, nth=2))
s5 = series([0, 0, 3] + [0] * 25)
ck("C3 one large sale only: no floor at nth=2", flagged(o.model_big_day, s5, E, 28, nth=2) == (0.0, None))
# ---- settings on a made-up database
con = sqlite3.connect(":memory:"); con.row_factory = sqlite3.Row
o.ensure(con)
def setv(k, v):
    con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,'walk')", (k, v)); con.commit()
setv("order.model", "levels")
op = o._s644_opts(con)
ck("D1 levels + s994 on: nth 2, the rate cap untouched (200)", has and op.get("cap_pct") == 200 and op.get("nth") == 2 and "bulk" not in op, op)
if has:
    setv("order.s994", "0")
op0 = o._s644_opts(con)
ck("D2 s994=0: S644's own opts, no s994 keys", has and "s994" not in op0 and op0.get("cap_pct") == 200, op0)
if has:
    setv("order.s994", "1")
ck("E1 carry off by default (s994 on, engine_carry 0)", has and o._s994_carry(con) is False)
if has:
    setv("order.engine_carry", "1"); c1 = o._s994_carry(con); setv("order.engine_carry", "0")
    setv("order.s994", "0"); c2 = o._s994_carry(con); setv("order.s994", "1")
else:
    c1 = c2 = False
ck("E2 engine_carry=1 or s994=0: the carry back", c1 and c2)
src = open(os.path.join(os.path.abspath(a.app), "order_rules.py"), encoding="utf-8").read()
ck("E3 the plan() carry loop reads the switch (one line)", src.count("if _s994_carry(con) else {}).items()") == 1)
# ---- F2 optional (a fixed line that can wait: the shelf lasts past the next order day + lead + safety)
def L(item, on_hand, per_day, cover_after, sell_days, value_p=100000, qty=10):
    return dict(item=item, on_hand=on_hand, per_day=per_day, cover_after=cover_after, sell_days=sell_days, value_p=value_p, qty=qty, why=["need"])
T = "2027-03-31"
_nod = o.next_order_day
o.next_order_day = lambda c, r, after: dt.date(2027, 4, 5)        # a made-up rhythm (the walk has no spine): wait = 5 + lead 1 + safety 3
d = dict(today=T, vendors={"A": dict(vendor="A", lines=[L("P1", 50, 1, 60, 10), L("P2", 0, 1, 90, 1), L("P3", 40, 1, 20, 2), L("P4", 40, 1, 20, 8, 80000),
                                                      L("P5", 10, 3.79, 66, 19)], total_p=480000, held=""),
                           "B": dict(vendor="B", lines=[L("Q1", 50, 1, 80, 10)], total_p=100000, held="")})
if has:
    o._s994_optional(con, d, "fixed")
A = d["vendors"].get("A") or {}
oi = [l["item"] for l in A.get("optional", [])]; ki = [l["item"] for l in A.get("lines", [])]
ck("F1 can wait, cover after 60 > 45: optional", "P1" in oi, oi)
ck("F2 zero stock never optional (P2 kept though cover 90, 1 sell day)", "P2" in ki)
ck("F3 can wait, sold on 2 days: optional", "P3" in oi)
d5 = dict(today=T, vendors={"G": dict(vendor="G", lines=[L("W1", 1, 0.05, 900, 2), L("W2", 30, 1, 60, 10)], total_p=200000, held="")})
if has:
    o._s994_optional(con, d5, "fixed")
ck("F4b a residue (under two packs on the shelf) is never optional, a full shelf is", has and [l["item"] for l in d5["vendors"]["G"]["lines"]] == ["W1"]
   and [l["item"] for l in d5["vendors"]["G"].get("optional", [])] == ["W2"])
ck("F4 the shelf runs out before the next order day: kept though one box is 66 days (the 3 ml syringe case)", "P5" in ki, ki)
ck("F5 the total is the kept lines only", A.get("total_p") == 280000, A.get("total_p"))
ck("F6 a vendor left with no line goes to optional_only", "B" not in d["vendors"] and "B" in d.get("optional_only", {}))
d2 = dict(today=T, vendors={"C": dict(vendor="C", lines=[L("R1", 50, 1, 60, 10), L("R2", 50, 1, 10, 10, 20000)], total_p=120000)})
if has:
    o._s994_optional(con, d2, "interim")
ck("F7 an interim line is never optional (the vendor untouched)", "C" in d2["vendors"] and len(d2["vendors"]["C"]["lines"]) == 2 and has)
d3 = dict(today=T, vendors={"D": dict(vendor="D", lines=[L("S1", 50, 1, 60, 10), L("S2", 50, 1, 10, 10, 20000)], total_p=120000, held="")})
if has:
    o._s994_optional(con, d3, "fixed")
ck("F8 fixed: under the minimum after the move -> held words", str((d3["vendors"].get("D") or {}).get("held", "")).startswith("under "))
o.next_order_day = _nod
d4 = dict(today=T, vendors={"E": dict(vendor="E", lines=[L("U1", 50, 1, 60, 10)], total_p=100000, held="")})
if has:
    o._s994_optional(con, d4, "fixed")
ck("F9 no next order day known (no spine): nothing optional -- fail-safe", has and "E" in d4["vendors"] and not d4["vendors"]["E"].get("optional"))
# ---- F3 the holds
import order_s778                                                    # noqa: E402
order_s778.ensure(con)
cols = [r[1] for r in con.execute("PRAGMA table_info(order_s778_na)")]
row = {c: None for c in cols}
row.update(item="TESTMED 500 TAB", item_norm="TESTMED 500 TAB", status="asked", at="2027-03-30T10:00:00")
for c in ("max_line",):
    if c in row:
        row[c] = 0
con.execute("INSERT INTO order_s778_na (%s) VALUES (%s)" % (",".join(row), ",".join("?" * len(row))), list(row.values())); con.commit()
h0 = o.held_sets(con)
ck("G1 outside plan(): held_sets as before (no hold added)", "TESTMED 500 TAB" not in h0)
if has:
    o._S994.plan = True
h1 = o.held_sets(con)
if has:
    o._S994.plan = False
ck("G2 inside plan(): the asked item held, with its words", "TESTMED 500 TAB" in h1 and "doctor" in str(h1.get("TESTMED 500 TAB")), h1.get("TESTMED 500 TAB"))
real_master = o._s470_master
o._s470_master = lambda c, pa: [("TESTMED 500 TAB", "1*10", 10), ("KNEE SUPPORT HINGED L", "1", 1), ("KNEE SUPPORT HINGED M", "1", 1)]
row.update(item="KNEE SUPPORT HINGED L", item_norm="KNEE SUPPORT HINGED L", status="stop")
con.execute("INSERT INTO order_s778_na (%s) VALUES (%s)" % (",".join(row), ",".join("?" * len(row))), list(row.values())); con.commit()
if has:
    o._S994.plan = True
h3 = o.held_sets(con)
if has:
    o._S994.plan = False
o._s470_master = real_master
full = set(getattr(o, "_S994", None).full) if has else set()
ck("G2c ... and named for the full-name hold after the plan", "KNEE SUPPORT HINGED L" in full, sorted(full))
dd = dict(vendors={"K": dict(vendor="K", lines=[dict(item="KNEE SUPPORT HINGED L", value_p=500), dict(item="KNEE SUPPORT HINGED M", value_p=700)], total_p=1200)})
if has:
    o._S994.full = {"KNEE SUPPORT HINGED L"}; o._s994_hold_full(con, dd, "fixed"); o._S994.full = set()
ck("G2d the full-name hold: L off the list (held_items), M stays, the total follows", has and [l["item"] for l in dd["vendors"]["K"]["lines"]] == ["KNEE SUPPORT HINGED M"]
   and dd["vendors"]["K"]["total_p"] == 700 and dd.get("held_items"))
dk = dict(today=T, vendors={"H": dict(vendor="H", lines=[dict(L("K1", 50, 1, 60, 10), why=["need", "keep-in-stock 50 tabs (your rule)"])], total_p=100000, held="")})
if has:
    o.next_order_day = lambda c, r, after: dt.date(2027, 4, 5); o._s994_optional(con, dk, "fixed"); o.next_order_day = _nod
di = dict(vendors={"N": dict(vendor="N", lines=[dict(item="KNEE SUPPORT HINGED L", value_p=500, on_hand=0), dict(item="KNEE SUPPORT HINGED M", value_p=700, on_hand=4)], total_p=1200, held="")})
df = dict(vendors={"N": dict(vendor="N", lines=[dict(item="KNEE SUPPORT HINGED L", value_p=500, on_hand=0), dict(item="KNEE SUPPORT HINGED M", value_p=700, on_hand=4)], total_p=1200, held="")})
if has:
    o._S994.full = {"KNEE SUPPORT HINGED L"}; o._s994_hold_full(con, di, "interim"); o._s994_hold_full(con, df, "fixed"); o._S994.full = set()
ck("G2e a held zero-stock line removed: under the minimum the fixed vendor is held, the interim vendor waits", has and "N" not in di["vendors"]
   and str(df["vendors"]["N"].get("held", "")).startswith("under "))
ck("F10 a keep-in-stock line (his rule) is never optional", has and [l["item"] for l in dk["vendors"]["H"]["lines"]] == ["K1"])
ck("G2b a 20-character clip shared with a live size (L stopped, M live): not held", has and o._k20("KNEE SUPPORT HINGED L") == o._k20("KNEE SUPPORT HINGED M")
   and o._k20("KNEE SUPPORT HINGED L") not in h3 and "TESTMED 500 TAB" in h3, sorted(k for k in h3 if "KNEE" in k or "TESTMED" in k))
con2 = sqlite3.connect(":memory:"); con2.row_factory = sqlite3.Row; o.ensure(con2)
if has:
    o._S994.plan = True
try:
    h2 = o.held_sets(con2); okk = True
except Exception as e:                                               # noqa: BLE001
    okk = False; h2 = e
if has:
    o._S994.plan = False
ck("G3 no hold table: fail-soft, the plan goes on", okk, h2 if not okk else "")
n_ok = sum(1 for _, x in R if x)
print("WALK S994: %d/%d" % (n_ok, len(R)))
sys.exit(0 if n_ok == len(R) else 1)
