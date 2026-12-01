#!/usr/bin/env python3
"""order_kc.py -- S1056_KC_SHADOW (K-C, IN SHADOW; Sanjeevni session 591, 01-Dec-2026; D1189, D1190).

WHAT IT IS. The system's medicine order worked out with K-C's rules, every morning, BESIDE the live list -- nothing reception, Darpan or
the dealers see changes (order.source and the live engine are untouched). His rulings it carries:
  D1189 D-a  ordering on MONDAY + FRIDAY only, Thursdays skipped: KEDAR / SHIVAAZ / GUNINA both days; every other dealer and YUVIKA on
             Monday -- the mid dealers weekly, the rest every second Monday.
  D1189 D-b  quantities by the data: cover to the dealer's NEXT order day + lead + safety 7 days, rounded to the pack only -- no usual
             lot, no box of 10, no 14-day cover cap, no month-start stock-up (the engine has none; none is added).
  D1190      K-C in SHADOW first: computed every day and compared with the day's real order (Darpan's Marg sheet and any list Darpan
             OK'd); what reaches reception does not change until he switches it.

HOW (the build's own decisions, S1056):
  * The rhythm is DATA, one row per dealer in order_kc_rhythm (cadence, order_days, anchor) -- the live order_supplier_rule is never
    written. Seeded once by the kit (audited): the big three custom MON,FRI; weekly MON for YUVIKA, the four mid dealers the plan named
    (JANTA, MANNAT, L.K., A.A.) and every dealer with 6+ of our items on the sale data (L.K., RAVI, JANTA, YOGENDRA -- S578's own rule);
    every other dealer (and any dealer with no row) fortnightly MON from kc.anchor (07-Dec-2026).
  * The engine is the LIVE engine (order_rules.plan / interim_plan, S994 holds, optional lines, braces, S1040 arrivals, S1053 return box
    -- every judgment it makes today), run in its OWN process on an IN-MEMORY COPY of finance.db, with five things swapped for the run:
    the rule rows (the K-C rhythm laid over each dealer's row: rhythm fixed, safety kc.safety_days, cap 45), the cover (days to that
    dealer's next K-C day + lead + safety, + the single-source days where the row has them), the box (pack only), the usual lot and the
    cover cap (gone). The web server never imports this file; nothing is swapped in it.
  * Written: order_kc_line (one row per day + dealer + kind + medicine; kind fixed = as if the dealer ordered today, due = 1 when today
    IS its K-C day; interim = K-C's urgent line between days; optional = S994's optional lines) and order_kc_run (one per day). A re-run
    replaces the day. Read: compare(con, day) -- K-C against the day's real order, line by line.
  * kc.on = 0: nothing computed, nothing written. Undo: undo_s1056.sh (the cron line out, this file out; the three tables stay, unread).

    python3 -B order_kc.py shadow [YYYY-MM-DD]     (the cron: 09:10 Mon-Sat)
    python3 -B order_kc.py seed                    (the kit's data step; idempotent)
    python3 -B order_kc.py compare YYYY-MM-DD      (counts only)
"""
import contextlib
import datetime as dt
import json
import math
import os
import re
import sqlite3
import sys

KIT = "S1056_KC_SHADOW"
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

SETTINGS = {
    "kc.on": ("1", "S1056: K-C computed in shadow every morning (1) / nothing (0)"),
    "kc.safety_days": ("7", "S1056 (D1189 D-b): safety days in K-C's cover"),
    "kc.anchor": ("2026-12-07", "S1056 (D1189 D-a): the first Monday of the every-second-Monday dealers"),
    "kc.cap_days": ("45", "S1056: the one sanity cap on K-C's cover (the old 14 / 21-day caps are gone)"),
}
DDL = (
    "CREATE TABLE IF NOT EXISTS order_kc_rhythm (supplier_norm TEXT PRIMARY KEY, cadence TEXT NOT NULL, order_days TEXT NOT NULL,"
    " anchor_date TEXT, why TEXT, by TEXT, at TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS order_kc_line (id INTEGER PRIMARY KEY, day TEXT NOT NULL, supplier_norm TEXT NOT NULL, vendor TEXT,"
    " kind TEXT NOT NULL, item TEXT NOT NULL, qty REAL, unit TEXT, pack_size INTEGER, units INTEGER, value_p INTEGER, on_hand INTEGER,"
    " per_day REAL, cover_days INTEGER, due INTEGER NOT NULL DEFAULT 0, next_day TEXT, why TEXT, UNIQUE (day, supplier_norm, kind, item))",
    "CREATE INDEX IF NOT EXISTS order_kc_line_day ON order_kc_line (day)",
    "CREATE TABLE IF NOT EXISTS order_kc_run (day TEXT PRIMARY KEY, at TEXT NOT NULL, due TEXT, n_lines INTEGER, value_p INTEGER,"
    " n_interim INTEGER, note TEXT)",
    "CREATE TABLE IF NOT EXISTS order_kc_audit (id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT, what TEXT, before TEXT, after TEXT)",
)
BIG3 = ("KEDAR PHARMACEUTICAL", "SHIVAAZ FORMULATIONS", "GUNINA PHARMACEUTICALS PVT LTD")
WEEKLY_NAMED = ("JANTA PHARMACEUTICALS", "MANNAT PHARMA", "L.K. DRUG HOUSE", "A.A. PHARMACEUTICALS")   # S578 D-a's words
MID_MIN_ITEMS = 6                                               # S578 sim_c's own mid rule: dealers with 6+ of our items
CAP_HARD = 45


def _now():
    return dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def _has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name=?", (t,)).fetchone() is not None


def setting(con, key):
    d = SETTINGS[key][0]
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        return d
    return d if (r is None or r[0] in (None, "")) else str(r[0])


def ensure(con):
    for s in DDL:
        con.execute(s)
    if _has(con, "setting"):
        for k, (v, note) in SETTINGS.items():
            con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, note))


def on(con):
    return setting(con, "kc.on") == "1"


# ------------------------------------------------------------------ the rhythm (data)
def _norm(s):
    s = re.sub(r"\s+", " ", (s or "").upper()).strip()
    return re.sub(r"[.\s]+$", "", s)


def mid_by_data(con, since="2026-04-01"):
    """Dealers (not the big three) that are the main dealer of 6+ of our selling medicines -- S578 sim_c's rule, on the live tables."""
    import collections
    if not (_has(con, "purchase_line_now") and _has(con, "mi_sale_line") and _has(con, "stock_rate")):
        return []
    ortho = set()
    if _has(con, "stock_item_section"):
        ortho = {_norm(r[0]) for r in con.execute("SELECT item FROM stock_item_section WHERE section='Orthotics'")}
    pack = {_norm(r[0]) for r in con.execute("SELECT item FROM stock_rate")}
    sup = collections.defaultdict(collections.Counter)
    for item, sn in con.execute("SELECT item, supplier_norm FROM purchase_line_now WHERE bill_date>=?", (since,)):
        if sn:
            sup[_norm(item)][sn] += 1
    sold = {_norm(r[0]) for r in con.execute("SELECT DISTINCT item_name FROM mi_sale_line WHERE is_return=0 AND bill_date>=?", (since,))}
    cnt = collections.Counter(sup[k].most_common(1)[0][0] for k in sold if k not in ortho and sup.get(k) and k in pack)
    return sorted(v for v, n in cnt.items() if v not in BIG3 and n >= MID_MIN_ITEMS)


def seed(con, who="kit S1056"):
    """The kit's data step: one order_kc_rhythm row per dealer in order_supplier_rule (and the big three / named mid dealers), never
    overwriting a row already there. Audited. Returns {made, kept}."""
    ensure(con)
    pa_vendor = None
    try:
        r = con.execute("SELECT value FROM setting WHERE key='porders.ortho_vendor'").fetchone()
        pa_vendor = r[0] if r and r[0] else None
    except sqlite3.Error:
        pass
    anchor = setting(con, "kc.anchor")
    weekly = set(WEEKLY_NAMED) | set(mid_by_data(con))
    dealers = [r[0] for r in con.execute("SELECT supplier_norm FROM order_supplier_rule")] if _has(con, "order_supplier_rule") else []
    for x in BIG3 + tuple(sorted(weekly)):
        if x not in dealers:
            dealers.append(x)
    made = kept = 0
    for sn in dealers:
        if con.execute("SELECT 1 FROM order_kc_rhythm WHERE supplier_norm=?", (sn,)).fetchone():
            kept += 1
            continue
        if sn in BIG3:
            row = ("custom", "MON,FRI", None, "big three: Monday + Friday (D1189 D-a)")
        elif pa_vendor and _norm(sn) == _norm(pa_vendor) or "YUVIKA" in sn.upper():
            row = ("weekly", "MON", None, "braces: weekly on Monday (D1189 D-a)")
        elif sn in weekly:
            row = ("weekly", "MON", None, "mid dealer: weekly on Monday (D1189 D-a; %s)" % (
                "named in the plan" if sn in WEEKLY_NAMED else "main dealer of %d+ of our medicines" % MID_MIN_ITEMS))
        else:
            row = ("fortnightly", "MON", anchor, "every second Monday from %s (D1189 D-a)" % anchor)
        con.execute("INSERT INTO order_kc_rhythm (supplier_norm, cadence, order_days, anchor_date, why, by, at) VALUES (?,?,?,?,?,?,?)",
                    (sn,) + row + (who, _now()))
        con.execute("INSERT INTO order_kc_audit (at, who, what, before, after) VALUES (?,?,?,?,?)",
                    (_now(), who, "rhythm " + sn, None, json.dumps(dict(cadence=row[0], order_days=row[1], anchor=row[2]))))
        made += 1
    con.commit()
    return dict(made=made, kept=kept)


def rhythm_rows(con):
    if not _has(con, "order_kc_rhythm"):
        return {}
    return {r[0]: dict(cadence=r[1], order_days=r[2], anchor_date=r[3]) for r in
            con.execute("SELECT supplier_norm, cadence, order_days, anchor_date FROM order_kc_rhythm")}


def overlay(r, rows, safety, anchor):
    """A dealer's live rule row with the K-C rhythm laid over it (a copy; nothing written)."""
    r = dict(r)
    k = rows.get(r.get("supplier_norm")) or dict(cadence="fortnightly", order_days="MON", anchor_date=anchor)
    days = {x.strip().upper() for x in str(k["order_days"]).split(",") if x.strip()}
    blocked = sorted(({x.strip().upper() for x in str(r.get("blocked_days") or "").split(",") if x.strip()} | {"SUN", "THU"}) - days)   # D1189: Thursdays skipped, for every dealer (KEDAR's live row blocks only SUN)
    r.update(cadence=k["cadence"], order_days=k["order_days"], anchor_date=k.get("anchor_date") or anchor, rhythm_mode="fixed",
             blocked_days=",".join(blocked), safety_days=int(safety), cover_cap_days=CAP_HARD, review_on=None, review_target=None,
             review_days=None, _kc=True)
    return r


# ------------------------------------------------------------------ the swap (inside this process only)
@contextlib.contextmanager
def swapped(con, day):
    """order_rules with K-C's five changes, for the length of the block. Only ever entered in a process of its own (the cron's, a walk's)."""
    import order_rules as o
    pa = o._pa()
    ensure(con)
    rows = rhythm_rows(con)
    safety = int(setting(con, "kc.safety_days"))
    anchor = setting(con, "kc.anchor")
    cap = int(setting(con, "kc.cap_days"))
    keep = dict(rules=o.rules, rule_for=o.rule_for, cover_days=o.cover_days, shape=o._s644_shape_before_s994, model_qty=o.model_qty,
                plan_line=pa.plan_line, today=o._today, env=os.environ.get("ORDER_TODAY"))
    real_rule_for = keep["rule_for"]

    def kc_rule_for(con_, sn):
        return overlay(real_rule_for(con_, sn), rows, safety, anchor)

    def kc_rules(con_):
        o.ensure(con_)
        out, seen = [], set()
        for r in con_.execute("SELECT * FROM order_supplier_rule ORDER BY supplier_norm"):
            r = overlay(dict(r), rows, safety, anchor)
            seen.add(r["supplier_norm"])
            out.append(r)
        for sn in sorted(set(rows) - seen):
            out.append(kc_rule_for(con_, sn))
        return out

    def kc_cover(con_, r, single_source, today=None):
        if not r.get("_kc"):
            return keep["cover_days"](con_, r, single_source, today)
        t = today or o._today()
        nxt = o.next_order_day(con_, r, t)
        c = (nxt - t).days + int(r.get("lead_days") or 1) + int(r.get("safety_days") or safety)
        if single_source and int(r.get("single_source_extra") or 0):
            c += o._int_setting(con_, "order.single_source_extra_days")
        return min(c, cap)

    def kc_shape(con_, s, it, p, lp, r, line, cov, dead_after, cost_unit):
        """S644's level (rate x cover, never below the largest day's sale) with NO lot and NO cap: the need, rounded to the pack."""
        if not o._s644_on(con_):
            return
        rate = float(p.get("rate_per_day") or 0)
        size = max(1, int(s["pack_size"] or 1))
        line["model"] = "kc"
        line["level_days"] = cov
        if rate <= 0:
            return
        big = float(p.get("big_day") or 0.0)
        level = o.model_level(rate, min(cov, pa.MAX_COVER_DAYS), big)
        on_hand = float(it["on_hand"])
        big_word = "kept for one large sale (%s on %s)" % (o._qw(int(round(big)), s), o._dmy(p.get("big_day_on")))
        if line["order_strips"] <= 0:
            if line.get("why") or it.get("days_since_sale", 0) > (dead_after or pa.DEAD_AFTER_DAYS) or on_hand >= big or big <= 0:
                return
            line["why"] = list(line.get("why") or []) + [big_word]
        elif big > rate * min(cov, pa.MAX_COVER_DAYS):
            line["why"] = list(line.get("why") or []) + [big_word]
        strips = int(math.ceil(max(0.0, level - on_hand) / float(size)))
        if strips > line["order_strips"]:
            line["order_strips"] = strips
            line["value_p"] = int(strips * size * (cost_unit or 0))

    def kc_model_qty(need_units, lot_units, on_hand_units, rate, cap_days, is_new):
        return float(need_units), []

    def kc_plan_line(it, cad_days, dead_after=None):
        it = dict(it)
        it["box"] = 1
        was = pa.DEFAULT_BOX
        pa.DEFAULT_BOX = 1
        try:
            return keep["plan_line"](it, cad_days, dead_after)
        finally:
            pa.DEFAULT_BOX = was

    o.rules, o.rule_for, o.cover_days = kc_rules, kc_rule_for, kc_cover
    o._s644_shape_before_s994, o.model_qty, pa.plan_line = kc_shape, kc_model_qty, kc_plan_line
    o._today = lambda: day
    os.environ["ORDER_TODAY"] = day.isoformat()
    try:
        yield o
    finally:
        o.rules, o.rule_for, o.cover_days = keep["rules"], keep["rule_for"], keep["cover_days"]
        o._s644_shape_before_s994, o.model_qty, pa.plan_line = keep["shape"], keep["model_qty"], keep["plan_line"]
        o._today = keep["today"]
        if keep["env"] is None:
            os.environ.pop("ORDER_TODAY", None)
        else:
            os.environ["ORDER_TODAY"] = keep["env"]


def _lines_of(d, kind_list="lines"):
    for vn, v in (d.get("vendors") or {}).items():
        for l in v.get(kind_list) or []:
            yield vn, v.get("vendor") or vn, l
    if kind_list == "optional":
        for vn, v in (d.get("optional_only") or {}).items():
            for l in v.get("optional") or []:
                yield vn, v.get("vendor") or vn, l


def compute(con, day):
    """K-C's lists for `day` on THIS connection (a copy): {due, rows, interim_n, value_p}. Every dealer as if it ordered today (kind
    fixed, due marks its K-C day); K-C's urgent lines (interim); S994's optional lines (optional)."""
    with swapped(con, day) as o:
        due = sorted(r["supplier_norm"] for r in o.rules(con) if not int(r.get("paused") or 0) and o.is_order_day(con, r, day))
        nxt = {}
        full = o.plan(con, day)
        ip = o.interim_plan(con, day)
        rows = []
        for kind, d, part in (("fixed", full, "lines"), ("optional", full, "optional"), ("interim", ip, "lines")):
            for vn, vendor, l in _lines_of(d, part):
                if vn not in nxt:
                    nxt[vn] = o.next_order_day(con, o.rule_for(con, vn), day).isoformat()
                ps = int(l.get("pack_size") or 1)
                q = float(l.get("qty") or 0)
                unit = l.get("unit") or ""
                units = int(round(q * ps)) if unit not in ("pcs", "piece", "tab", "tabs") else int(round(q))
                rows.append(dict(supplier_norm=vn, vendor=vendor, kind=kind, item=l["item"], qty=q, unit=unit, pack_size=ps, units=units,
                                 value_p=int(l.get("value_p") or 0), on_hand=int(l.get("on_hand") or 0), per_day=l.get("per_day"),
                                 cover_days=l.get("cover_days"), due=1 if (kind == "interim" or vn in due) else 0, next_day=nxt[vn],
                                 why=json.dumps(l.get("why") or [], ensure_ascii=False)))
    val = sum(r["value_p"] for r in rows if r["kind"] == "fixed" and r["due"])
    return dict(day=day.isoformat(), due=due, rows=rows, interim_n=sum(1 for r in rows if r["kind"] == "interim"), value_p=val)


def store(con, res, note=""):
    """Replace the day's K-C rows in ONE transaction."""
    ensure(con)
    t = res["day"]
    con.execute("BEGIN IMMEDIATE")
    try:
        con.execute("DELETE FROM order_kc_line WHERE day=?", (t,))
        for r in res["rows"]:
            con.execute("INSERT OR REPLACE INTO order_kc_line (day, supplier_norm, vendor, kind, item, qty, unit, pack_size, units, value_p,"
                        " on_hand, per_day, cover_days, due, next_day, why) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (t, r["supplier_norm"], r["vendor"], r["kind"], r["item"], r["qty"], r["unit"], r["pack_size"], r["units"], r["value_p"],
                         r["on_hand"], r["per_day"], r["cover_days"], r["due"], r["next_day"], r["why"]))
        n = sum(1 for r in res["rows"] if r["kind"] == "fixed" and r["due"])
        con.execute("INSERT OR REPLACE INTO order_kc_run (day, at, due, n_lines, value_p, n_interim, note) VALUES (?,?,?,?,?,?,?)",
                    (t, _now(), ",".join(res["due"]), n, res["value_p"], res["interim_n"], note))
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise


def shadow(db_path, day=None):
    """The cron's run: an in-memory copy of finance.db, K-C computed on it, the day's rows written to the real file. Returns counts."""
    day = day or dt.date.today()
    live = sqlite3.connect(db_path, timeout=60, isolation_level=None)
    try:
        live.execute("PRAGMA busy_timeout=60000")
        if not on(live):
            return dict(day=day.isoformat(), off=True)
        mem = sqlite3.connect(":memory:")
        live.backup(mem)
        mem.row_factory = sqlite3.Row
        res = compute(mem, day)
        mem.close()
        store(live, res, KIT)
        return dict(day=res["day"], due=len(res["due"]), lines=sum(1 for r in res["rows"] if r["kind"] == "fixed" and r["due"]),
                    interim=res["interim_n"], value_p=res["value_p"])
    finally:
        live.close()


# ------------------------------------------------------------------ K-C against the day's real order
def real_order(con, day):
    """{norm item: dict(item, supplier_norm, units, src)} -- the day's real order: Darpan's Marg sheet lines dated that day, and the
    system list Darpan OK'd that day (S1027's road)."""
    pa = None
    try:
        import order_rules as o
        pa = o._pa()
    except Exception:                                           # noqa: BLE001
        pa = None
    nm = (lambda s: pa.norm(s)) if pa else _norm
    t = day.isoformat() if hasattr(day, "isoformat") else str(day)
    out = {}
    if _has(con, "order_sheet_line"):
        for item, sn, units, qty, ps in con.execute("SELECT COALESCE(item, item_printed), supplier_norm, units, qty, pack_size FROM order_sheet_line "
                                                     "WHERE line_date=?", (t,)):
            u = int(units or 0) or int(round(float(qty or 0) * int(ps or 1)))
            k = nm(item)
            e = out.setdefault(k, dict(item=item, supplier_norm=sn, units=0, src="sheet"))
            e["units"] += u
    road = None
    if _has(con, "order_day_road"):
        r = con.execute("SELECT road FROM order_day_road WHERE day=?", (t,)).fetchone()
        road = r[0] if r else None
    if road == "darpan" and _has(con, "order_proposal"):
        for sn, lines in con.execute("SELECT supplier_norm, lines FROM order_proposal WHERE day=? AND status IN ('darpan_ok','sent')", (t,)):
            for l in json.loads(lines or "[]"):
                ps = int(l.get("pack_size") or 1)
                u = int(round(float(l.get("qty") or 0) * ps))
                k = nm(l.get("item"))
                if k in out:
                    continue
                out[k] = dict(item=l.get("item"), supplier_norm=sn, units=u, src="system_ok")
    return out


def compare(con, day):
    """K-C (kind fixed, every dealer as if ordering today) against the day's real order. Counts + the line lists."""
    try:
        import order_rules as o
        nm = o._pa().norm
    except Exception:                                           # noqa: BLE001
        nm = _norm
    t = day.isoformat() if hasattr(day, "isoformat") else str(day)
    kc = {}
    for r in con.execute("SELECT supplier_norm, item, units, due, value_p, next_day FROM order_kc_line WHERE day=? AND kind='fixed'", (t,)):
        kc[nm(r[1])] = dict(supplier_norm=r[0], item=r[1], units=int(r[2] or 0), due=int(r[3] or 0), value_p=int(r[4] or 0), next_day=r[5])
    real = real_order(con, t)
    both = [k for k in kc if k in real]
    hi = sum(1 for k in both if kc[k]["units"] > real[k]["units"])
    eq = sum(1 for k in both if kc[k]["units"] == real[k]["units"])
    lo = sum(1 for k in both if kc[k]["units"] < real[k]["units"])
    kc_only = [kc[k] for k in kc if k not in real and kc[k]["due"]]
    real_only = [dict(real[k], kc_due=None) for k in real if k not in kc]
    return dict(day=t, shared=len(both), kc_higher=hi, equal=eq, kc_lower=lo, kc_only=len(kc_only), real_only=len(real_only),
                real_lines=len(real), kc_due_lines=sum(1 for v in kc.values() if v["due"]), kc_only_list=kc_only, real_only_list=real_only)


def main(argv):
    what = argv[1] if len(argv) > 1 else "shadow"
    dbp = os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")
    if what == "shadow":
        day = dt.date.fromisoformat(argv[2]) if len(argv) > 2 else None
        print("%s %s" % (_now(), json.dumps(shadow(dbp, day))))
        return 0
    con = sqlite3.connect(dbp, timeout=60)
    try:
        if what == "seed":
            print(json.dumps(seed(con)))
            return 0
        if what == "compare":
            c = compare(con, argv[2])
            c.pop("kc_only_list")
            c.pop("real_only_list")
            print(json.dumps(c))
            return 0
    finally:
        con.close()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
