#!/usr/bin/env python3
# walk_s1024.py -- S1024_ORTHO_PAR walk on a COPY of finance.db (never the live file). Counts and item names only.
#   python3 walk_s1024.py <app dir> <finance.db copy> <spine.db> <monday YYYY-MM-DD>
# Exit 0 = every check green. The control is the same walk with the FROM order_rules.py in <app dir> (ortho_par.py beside it): W1 goes red.
import contextlib
import datetime as dt
import io
import json
import os
import shutil
import sqlite3
import sys

APP, DB, SPINE, MON = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, APP)
os.environ["SPINE_DB"] = SPINE
D = dt.date.fromisoformat(MON)
assert D.weekday() == 0, "the walk needs a Monday"
os.environ["ORDER_TODAY"] = D.isoformat()
import order_rules as o                                       # noqa: E402
import ortho_par as op                                        # noqa: E402

o._today = lambda: D
WORK = os.path.join(os.path.dirname(os.path.abspath(DB)), "walk_s1024_tmp")
os.makedirs(WORK, exist_ok=True)
res = []


def ok(name, cond, note=""):
    res.append((name, bool(cond), note))
    print("%-4s %s  %s" % ("PASS" if cond else "FAIL", name, note))


def fresh(tag):
    p = os.path.join(WORK, "w_%s.db" % tag)
    shutil.copy(DB, p)
    c = sqlite3.connect(p)
    c.row_factory = sqlite3.Row
    o.ensure(c)
    op.ensure(c)
    c.commit()
    return c


def setv(c, k, v):
    c.execute("INSERT INTO setting (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
    c.commit()


def due(c, day):
    return {r["supplier_norm"] for r in o.rules(c) if o.is_order_day(c, r, day)}


def strip(d):
    d = json.loads(json.dumps(d, default=str, sort_keys=True))
    d.pop("s1024", None)
    (d.get("inputs") or {}).pop("made_at", None)              # the engine stamps its own clock: two runs differ there only
    return d


con = fresh("a")
vn = o._ortho_norm(con)
# W6 the row: made once, audited, fixed Monday
r1 = op.install_row(con, vn, "YUVIKA SURGICALS", "walk")
r2 = op.install_row(con, vn, "YUVIKA SURGICALS", "walk")
con.commit()
row = o.rule_for(con, vn)
aud = con.execute("SELECT COUNT(*) FROM order_rule_audit WHERE supplier_norm=? AND field='*row'", (vn,)).fetchone()[0]
ok("W6 row made once + audited", r1 == "made" and r2 == "there" and aud == 1, "%s/%s audit %d" % (r1, r2, aud))
ok("W6b Monday is its day, Tuesday is not", o.is_order_day(con, row, D) and not o.is_order_day(con, row, D + dt.timedelta(days=1)))
ok("W6c learnt calendar never moves it", str(row.get("rhythm_mode") or "fixed") == "fixed", str(row.get("rhythm_mode")))

ds = due(con, D)
ok("W0 the vendor is due on Monday", vn in ds, "%d suppliers due" % len(ds))
# one size with the owner's number set high, so the day has a line whatever the shelf (W1, W7, W9 stand on it)
pa = o._pa()
_as, snap, _pc, purch, _tr, ortho = o._snapshot_inputs(con, D)
cand = sorted((s for k, s in snap.items() if k in ortho and not ("marg_qty" in s and s.get("marg_qty") is None)
               and o._k20(s["item"]) not in o.held_sets(con)), key=lambda s: s["item"])
FORCE = cand[0] if cand else None
F_KEEP = (max(0, int(FORCE.get("qty") or 0), int(FORCE.get("marg_qty") if FORCE.get("marg_qty") is not None else 0)) + 2) if FORCE else 0
if FORCE:
    con.execute("INSERT OR REPLACE INTO order_item_rule (item_norm, item, rule, value, set_by, set_at) VALUES (?,?,?,?,?,?)",
                (pa.norm(FORCE["item"]), FORCE["item"], "keep", F_KEEP, "walk", "now"))
    con.commit()
ok("W0b a brace size to stand the walk on", FORCE is not None, (FORCE or {}).get("item", "none"))
# W1 par on: the brace block is in the plan
setv(con, "ortho.par_on", "1")
p_on = o.plan(con, D, suppliers=ds)
v = (p_on.get("vendors") or {}).get(vn) or (p_on.get("optional_only") or {}).get(vn)
nl = len((v or {}).get("lines") or [])
no = len((v or {}).get("optional") or [])
ok("W1 braces in the Monday list", v is not None and (nl + no) > 0, "lines %d optional %d" % (nl, no))
lines = (v or {}).get("lines") or []
ok("W1b every line: qty = par - max(record, Marg) - on order > 0", all(
    l["qty"] > 0 and l["qty"] == l["par"] - max(0, int(l["on_hand"]), int(l.get("marg_qty") if l.get("marg_qty") is not None else l["on_hand"])) - int(l["on_order"])
    for l in lines), "%d lines" % len(lines))
ok("W1c every line carries the words and the screen's fields", all(l.get("why") and l.get("unit") and "item" in l and l.get("src") == "ortho" for l in lines + ((v or {}).get("optional") or [])))
# W2 par off: the engine's dict exactly
setv(con, "ortho.par_on", "0")
p_off = o.plan(con, D, suppliers=ds)
p_eng = o._plan_before_s1024(con, D, suppliers=ds) if hasattr(o, "_plan_before_s1024") else p_off
ok("W2 par off = the engine's plan", strip(p_off) == strip(p_eng))
# W4 the medicine vendors identical with the block on
setv(con, "ortho.par_on", "1")
p_on2 = o.plan(con, D, suppliers=ds)
med_on = {k: x for k, x in strip(p_on2)["vendors"].items() if k != vn}
med_off = {k: x for k, x in strip(p_off)["vendors"].items() if k != vn}
ok("W4 medicine lines untouched", med_on == med_off, "%d medicine vendors" % len(med_off))
# W3 Tuesday: no block
tue = D + dt.timedelta(days=1)
o._today = lambda: tue
os.environ["ORDER_TODAY"] = tue.isoformat()
pt = o.plan(con, tue, suppliers=due(con, tue))
ok("W3 not its day: no brace block", vn not in (pt.get("vendors") or {}) and vn not in (pt.get("optional_only") or {}))
o._today = lambda: D
os.environ["ORDER_TODAY"] = D.isoformat()
# W5 suppliers without the vendor
p5 = o.plan(con, D, suppliers=ds - {vn})
ok("W5 a supplier set without the vendor: no block", vn not in (p5.get("vendors") or {}) and vn not in (p5.get("optional_only") or {}))
# W12 the par rule and its settings
ok("W12 par_of 4/4=2 3/3=1 0/0=0", (op.par_of(con, 4, 4), op.par_of(con, 3, 3), op.par_of(con, 0, 0)) == (2, 1, 0))
setv(con, "ortho.par_two_sold", "3")
ok("W12b a data edit moves the threshold", op.par_of(con, 3, 3) == 2)
setv(con, "ortho.par_two_sold", "4")
# W7 the owner's number wins (the forced size: keep = its higher figure + 2)
l7 = next((l for l in lines if FORCE and l["item"] == FORCE["item"]), None)
ok("W7 the owner's keep wins", l7 is not None and l7["par"] == F_KEEP and "your number" in l7["why"][0] and l7["qty"] == 2 - int(l7["on_order"]) or
   (l7 is not None and int(l7["on_order"]) >= 2), "%s par %s qty %s" % ((FORCE or {}).get("item"), l7 and l7["par"], l7 and l7["qty"]))
# W8 the record short, Marg holding: optional, never a line
optl = (v or {}).get("optional") or []
cnt = [l for l in optl if "a count settles it" in l["why"][0]]
ok("W8 record-short / Marg-holding sizes are optional only", all(l.get("optional") for l in cnt) and not any(
    l["item"] in {x["item"] for x in cnt} for l in lines), "%d such" % len(cnt))
# W9 a held size makes no line (the forced size on the never list)
if FORCE:
    o.set_item_rule(con, "walk", FORCE["item"], "never", True)
    con.commit()
    p9 = o.plan(con, D, suppliers=ds)
    got9 = {l["item"] for l in (((p9.get("vendors") or {}).get(vn) or (p9.get("optional_only") or {}).get(vn) or {}).get("lines") or [])}
    ok("W9 a held size (never list) makes no line", FORCE["item"] not in got9, FORCE["item"])
    o.set_item_rule(con, "walk", FORCE["item"], "never", False)
    con.commit()
else:
    ok("W9 a held size makes no line", False, "no size")
# W10 a fault in the block: the engine's plan, one line on stderr
keep = op.block
op.block = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("walk fault"))
err = io.StringIO()
with contextlib.redirect_stderr(err):
    p10 = o.plan(con, D, suppliers=ds)
op.block = keep
ok("W10 a fault leaves the engine's plan", strip(p10) == strip(p_eng) and "S1024" in err.getvalue(), err.getvalue().strip()[:80])
# W11 the 09:00 prepare: a fixed row for the vendor, medicine rows as the control's
cA, cB = fresh("p_on"), fresh("p_off")
for c, val in ((cA, "1"), (cB, "0")):
    op.install_row(c, vn, "YUVIKA SURGICALS", "walk")
    setv(c, "ortho.par_on", val)
    if FORCE:
        c.execute("INSERT OR REPLACE INTO order_item_rule (item_norm, item, rule, value, set_by, set_at) VALUES (?,?,?,?,?,?)",
                  (pa.norm(FORCE["item"]), FORCE["item"], "keep", F_KEEP, "walk", "now"))
    c.execute("DELETE FROM order_proposal WHERE day=?", (D.isoformat(),))
    c.execute("DELETE FROM order_optional WHERE day=?", (D.isoformat(),)) if o._has(c, "order_optional") else None
    c.commit()
    o.prepare_day(c, D)
rowsA = {(r["supplier_norm"], r["kind"]): (r["lines"], r["status"]) for r in cA.execute("SELECT * FROM order_proposal WHERE day=?", (D.isoformat(),))}
rowsB = {(r["supplier_norm"], r["kind"]): (r["lines"], r["status"]) for r in cB.execute("SELECT * FROM order_proposal WHERE day=?", (D.isoformat(),))}
optA = {r["supplier_norm"] for r in cA.execute("SELECT supplier_norm FROM order_optional WHERE day=?", (D.isoformat(),))} if o._has(cA, "order_optional") else set()
brace = rowsA.get((vn, "fixed"))
ok("W11 prepare writes the brace row (or its optional set)", (brace is not None and brace[1] == "open" and json.loads(brace[0])) or (nl == 0 and vn in optA),
   "row %s optional %s" % (brace is not None, vn in optA))
ok("W11b medicine rows = the control's", {k: x for k, x in rowsA.items() if k[0] != vn} == rowsB, "%d rows" % len(rowsB))
# W6d undo: the row goes, only S1024's own
r3 = op.remove_row(con, vn, "walk-undo")
con.commit()
r4 = op.remove_row(con, vn, "walk-undo")
ok("W6d undo removes the row once, audited", str(r3).startswith("removed") and r4 == "absent" and o.rule_for(con, vn).get("_default"), "%s/%s" % (r3, r4))
# a line Darpan added into the system's brace row, and a 'darpan' row of his own: both must survive the undo
br = cA.execute("SELECT id, lines FROM order_proposal WHERE day=? AND supplier_norm=? AND kind='fixed'", (D.isoformat(), vn)).fetchone()
if br:
    ls = json.loads(br[1]) + [dict(item="DARPAN WALK BRACE", qty=1, value_p=100, added=True)]
    cA.execute("UPDATE order_proposal SET lines=? WHERE id=?", (json.dumps(ls), br[0]))
cA.execute("INSERT INTO order_proposal (day, supplier_norm, vendor, kind, status, lines, total_p, prepared_at) VALUES (?,?,?,?,?,?,?,?)",
           ((D - dt.timedelta(days=1)).isoformat(), vn, "YUVIKA SURGICALS", "darpan", "open", json.dumps([dict(item="DARPAN OWN", qty=1)]), 0, "now"))
cA.commit()
r5 = op.remove_row(cA, vn, "walk-undo")
cA.commit()
left_rows = [json.loads(x[0]) for x in cA.execute("SELECT lines FROM order_proposal WHERE supplier_norm=? AND status IN ('open','held','darpan_ok')", (vn,))]
left = sum(1 for ls in left_rows for l in ls if l.get("src") == "ortho")
his_kept = sum(1 for ls in left_rows for l in ls if l.get("item") in ("DARPAN WALK BRACE", "DARPAN OWN"))
med_left = cA.execute("SELECT COUNT(*) FROM order_proposal WHERE day=? AND supplier_norm<>?", (D.isoformat(), vn)).fetchone()[0]
ok("W6e undo takes out the system's unsent brace lines, nothing else", str(r5).startswith("removed") and left == 0 and med_left == len([k for k in rowsB])
   and his_kept == (2 if br else 1), "%s; system brace lines left %d; Darpan's kept %d; other rows %d" % (r5, left, his_kept, med_left))
for c in (con, cA, cB):
    c.close()
shutil.rmtree(WORK, ignore_errors=True)
bad = [n for n, g, _x in res if not g]
print("WALK %d/%d%s" % (len(res) - len(bad), len(res), (" -- RED: " + ", ".join(bad)) if bad else ""))
sys.exit(1 if bad else 0)
