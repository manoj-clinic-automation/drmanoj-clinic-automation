"""probe.py CODE_DIR DB DAY OUT [families=1|0] -- runs the engine's doors in CODE_DIR on a private copy of DB for DAY and writes every answer
as JSON to OUT (timestamps dropped). S1603's walk runs it once per code dir (old, new) and compares."""
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys

CODE, DB, DAY, OUT = sys.argv[1:5]
FAM = sys.argv[5] if len(sys.argv) > 5 else ""
sys.path.insert(0, CODE)
os.chdir(CODE)
os.environ["ORDER_TODAY"] = DAY
os.environ["ORDER_PUSH_STUB"] = OUT + ".push"
os.environ["ORDER_CLOCK"] = "10:00"
W = OUT + ".db"
shutil.copyfile(DB, W)
con = sqlite3.connect(W, timeout=30)
con.row_factory = sqlite3.Row
if FAM:
    con.execute("INSERT INTO setting (key, value, note) VALUES ('order.families', ?, 'walk') ON CONFLICT(key) DO UPDATE SET value=excluded.value", (FAM,))
    con.commit()
import order_rules as OR                                              # noqa: E402
day = dt.date.fromisoformat(DAY)
DROP = {"made_at", "prepared_at", "at", "updated_at", "sent_at", "kit", "set_at", "learnt_at"}


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items() if k not in DROP}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, set):
        return sorted(clean(v) for v in x)
    if isinstance(x, (dt.date, dt.datetime)):
        return x.isoformat()
    if isinstance(x, sqlite3.Row):
        return clean(dict(x))
    return x


R = {}


def run(name, f, *a, **k):
    try:
        R[name] = clean(f(*a, **k))
    except Exception as e:                                             # noqa: BLE001
        R[name] = "EXC %s: %s" % (type(e).__name__, str(e)[:200])


def rows(sql, a=()):
    try:
        return [clean(dict(r)) for r in con.execute(sql, a)]
    except sqlite3.Error as e:
        return "SQLERR %s" % e


run("plan", OR.plan, con, day)
run("interim", OR.interim_plan, con, day)
run("inputs_note", OR._s470_inputs_note)
run("missing", OR._s470_missing)
run("engine", OR._s470_engine)
run("rules", OR.rules, con)
due = set()
try:
    due = {r["supplier_norm"] for r in OR.rules(con) if OR.is_order_day(con, r, day)}
except Exception as e:                                                 # noqa: BLE001
    R["due_exc"] = repr(e)
R["due"] = sorted(due)
run("plan_due", OR.plan, con, day, suppliers=due)
run("next_days", lambda: {r["supplier_norm"]: [OR.next_order_day(con, r, day).isoformat(), OR.gap_days(r, con, day), OR.cover_days(con, r, True, day),
                                              OR.cover_days(con, r, False), OR.rule_words(con, r)] for r in OR.rules(con)})
run("on_order", OR._on_order_units, con, day, "count")
run("on_order_none", OR._on_order_units, con, day)
run("held", OR.held_sets, con)
run("day_state", OR.day_state, con, day)
run("day_summary", OR.day_summary, con)
run("needs_you", OR.needs_you_lines, con)
run("owner_state", OR.owner_state, con, day)
run("candidates", OR.candidates, con, day)
run("item_names", OR.item_names, con, "PARA")
run("days_left", lambda: [OR.days_left(a, b) for a, b in ((10, 2), (0, 1), (5, 0), ("x", 1), (7, 3.3))])
run("models", lambda: [OR.model_big_day({day: 3.0, day - dt.timedelta(days=1): 5.0}, day, 5), OR.model_qty(37, 10, 4, 1.5, 20, False),
                       OR.model_interval([day - dt.timedelta(days=i * 3) for i in range(6)], day, 3, 7, 2, 30), OR.model_lot([(day, 20), (day, 30)], day, 9)])
# the day: prepare, its rows; the re-make forced (the stamp cleared); a second prepare is a no-op
run("prepare", OR.prepare_day, con, day)
q = (DAY,)
R["rows_after_prepare"] = rows("SELECT day, supplier_norm, vendor, kind, status, lines, total_p, reason, carried_from FROM order_proposal WHERE day=? ORDER BY supplier_norm, kind", q)
R["opt_after_prepare"] = rows("SELECT day, supplier_norm, kind, vendor, lines FROM order_optional WHERE day=? ORDER BY supplier_norm, kind", q)
R["notice_after_prepare"] = rows("SELECT day, slot, text FROM order_notice WHERE day=? AND slot NOT IN ('inputs_note') ORDER BY slot", q)
try:
    _n = con.execute("SELECT text FROM order_notice WHERE day=? AND slot='inputs_note'", q).fetchone()
    R["inputs_note_kept"] = clean(json.loads(_n[0])) if _n else None
except (sqlite3.Error, ValueError, TypeError) as e:
    R["inputs_note_kept"] = "ERR %r" % (e,)
run("prepare_again", OR.prepare_day, con, day)
try:
    con.execute("UPDATE order_notice SET text='{\"forced\": 1}' WHERE day=? AND slot='made_through'", q)
    con.commit()
except sqlite3.Error:
    pass
run("relist", OR._s644_relist, con, day, dt.datetime.combine(day, dt.time(10, 0)))
R["rows_after_relist"] = rows("SELECT day, supplier_norm, vendor, kind, status, lines, total_p, reason FROM order_proposal WHERE day=? ORDER BY supplier_norm, kind", q)
R["opt_after_relist"] = rows("SELECT day, supplier_norm, kind, vendor, lines FROM order_optional WHERE day=? ORDER BY supplier_norm, kind", q)
R["notice_after_relist"] = rows("SELECT day, slot, text FROM order_notice WHERE day=? AND slot NOT IN ('inputs_note','relist') ORDER BY slot", q)
# the edits: a quantity, a remove, a tick, an add -- on the first open row with two lines or more
try:
    pr = con.execute("SELECT supplier_norm, kind, lines FROM order_proposal WHERE day=? AND status IN ('open','held') ORDER BY supplier_norm, kind", q).fetchall()
    try:                                                               # S1603 27-Dec: the edits go on a row with no pack-family line, so old and new
        import med_names as _MN                                        # edit the SAME items (on a family row the two engines list a different count)
        _FAM = {m for v in (_MN.families(con) or {}).values() for m in v.get("members") or []}
    except Exception:                                                  # noqa: BLE001
        _FAM = set()
    pick = next((r for r in pr if len(json.loads(r[2] or "[]")) >= 2 and not any(l.get("item") in _FAM for l in json.loads(r[2] or "[]"))), None)
    if pick:
        ls = json.loads(pick[2])
        run("edit_qty", OR.s997_set_qty, con, DAY, pick[0], ls[0]["item"], int(ls[0]["qty"] or 1) + 5, "walk", pick[1])
        run("edit_remove", OR.s997_remove, con, DAY, pick[0], ls[1]["item"], "walk", pick[1])
        run("edit_add", OR.s997_add, con, DAY, pick[0], "WALK ITEM", 3, "walk", pack_size=10, packing="1*10", rate_p=1200, unit="strip", kind=pick[1])
    op = con.execute("SELECT supplier_norm, lines FROM order_optional WHERE day=? ORDER BY supplier_norm", q).fetchall()
    o1 = next((r for r in op if json.loads(r[1] or "[]")), None)
    if o1:
        run("edit_tick", OR.s997_tick, con, DAY, o1[0], json.loads(o1[1])[0]["item"], True, "walk")
    R["rows_after_edits"] = rows("SELECT supplier_norm, kind, status, lines, total_p FROM order_proposal WHERE day=? ORDER BY supplier_norm, kind", q)
    R["edits"] = rows("SELECT supplier_norm, kind, item, action, before, after, who FROM order_proposal_edit WHERE day=? ORDER BY id", q)
except Exception as e:                                                 # noqa: BLE001
    R["edits_exc"] = repr(e)
run("covered_old", OR.s997_covered_old, con, DAY)
run("optional_read", OR.s997_optional, con, DAY)
run("nightly", OR.nightly, con, day + dt.timedelta(days=1))
R["rows_after_nightly"] = rows("SELECT day, supplier_norm, kind, status, merged_into FROM order_proposal WHERE day>=? ORDER BY day, supplier_norm, kind", q)
run("set_rule_bad", OR.set_rule, con, "walk", "NO SUCH", "lead_days", 2)
# the family check of the nightly (med_names.doctor_checks) on the day's prepared rows; the K-C shadow's swap of this module (order_kc)
try:
    import med_names                                                   # noqa: E402
    R["family_order"] = [list(x) for x in med_names.doctor_checks(con) if x[0] == "FAMILY_ORDER"]
except Exception as e:                                                 # noqa: BLE001
    R["family_order"] = "EXC %r" % (e,)
try:
    import order_kc                                                    # noqa: E402
    if order_kc.on(con):
        run("kc_compute", order_kc.compute, con, day)
except Exception as e:                                                 # noqa: BLE001
    R["kc_exc"] = repr(e)[:200]
# the doors other files call: data_doctor's ORDER_AGREE reads _on_order_units(count); Darpan's book and tab read _s470_inputs (no families)
try:
    import data_doctor                                                 # noqa: E402
    R["doctor_agree"] = [list(x) for x in data_doctor.b_book(con) if x[0] != "BOOK_STALE"] if hasattr(data_doctor, "b_book") else "no b_book"
except Exception as e:                                                 # noqa: BLE001
    R["doctor_agree"] = "EXC %r" % (e,)
run("s470_inputs_plain", lambda: [len(x) if hasattr(x, "__len__") else x for x in OR._s470_inputs(con, day)])
con.close()
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, sort_keys=True, ensure_ascii=False, default=str, indent=0)
os.remove(W)
print("PROBE %s %s %s lines=%s" % (os.path.basename(CODE.rstrip("/")), DAY, FAM or "-",
                                   sum(len(v.get("lines") or []) for v in (R["plan"] or {}).get("vendors", {}).values()) if isinstance(R["plan"], dict) else R["plan"]))
