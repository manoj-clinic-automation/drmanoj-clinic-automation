"""mk_clean.py -- S1603: assembles the clean order_rules.py from the live file (verbatim functions, by name and occurrence) and the merged
functions written below. Run: python mk_clean.py OLD NEW"""
import ast, re, sys

OLD, NEW = sys.argv[1], sys.argv[2]
SRC = open(OLD, encoding="utf-8").read()
L = SRC.split("\n")
T = ast.parse(SRC)
OCC = {}
for n in T.body:
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
        OCC.setdefault(n.name, []).append(n)
USED = set()


def lines(a, b):
    return "\n".join(L[a - 1:b])


def V(name, i=-1, rename=None, subs=()):
    """The source of the i-th definition of `name` (default: the last, the live one), decorators included, renamed if asked."""
    n = OCC[name][i]
    a = (n.decorator_list[0].lineno if n.decorator_list else n.lineno)
    s = lines(a, n.end_lineno)
    s = re.sub(r"\s*# noqa: F811( -- [^\n]*)?", "", s, count=1)
    if rename:
        s = s.replace("def %s(" % name, "def %s(" % rename, 1)
    for a_, b_ in subs:
        if a_ not in s:
            raise SystemExit("substitution not found in %s: %r" % (name, a_))
        s = s.replace(a_, b_)
    USED.add((name, i if i >= 0 else len(OCC[name]) + i))
    return s


def VS(*names):
    return "\n\n\n".join(V(x) for x in names)


def H(title):
    return "\n\n# " + "-" * 18 + " " + title + " " + "-" * max(4, 112 - len(title))


out = []
P = out.append

# ============================================================================================ the head
P('''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  order_rules.py  ·  v2.0  ·  kit S1603_ORDER_RULES_CLEAN  ·  Sanjeevni session 769  ·  25-Dec-2026  ·  plan v2.1 step 5, file 1
#
#  THE MEDICINE ORDERING ENGINE, WRITTEN ONCE. v1.0 was S410_MEDICINE_ORDERING (D626, 26-Sep-2026); 37 kits then wrapped it -- 41 functions
#  defined again over themselves, plan() four times, each layer calling the one before it by an alias (_before_s###). This file holds every
#  one of those layers ONCE, in the order the work runs, each function defined exactly once:
#
#    S410  the buying rules as settings: per-supplier rows, fixed order days, the ordering team's day (09:00 prepare, the reminder),
#          interim orders, the owner's Needs you, the Kedar review; orthotics are never this engine's medicines
#    S454  who decides the order (order.source), one reminder a day, the shelf figure on the count basis, order_sheet's cron pass
#    S470 / S593  the three numbers from the spine: Marg's item list, stock_figure's ONE stock function, the spine's sale and purchase lines
#    S644  the levels model (order.model): each supplier's own rhythm, the shop's lots, the rate ending on the last sale day, the large-sale
#          floor, between-review orders; the day's stamp and the re-make of an untouched list; the owner's fold
#    S704  the owner's fold in words; the inputs the list stood on kept beside it
#    S940  the purchase order flow's messages on the tick
#    S994  the carried shorts only on order.engine_carry, the large-sale floor's Nth day, the optional lines, the doctor's holds
#    S997  the optional lines and the day's edits kept (order_optional, order_proposal_edit), the goes-once stamp
#    S1024 braces on the orthotics vendor's day (ortho_par)       S1027 the Hub's 'Order not sent' lines on a Darpan-OK day
#    S1040 a newly read bill scan re-makes an untouched list; a dealer row the newest list no longer carries is held by itself
#    S1053 the return box is not stock                              S1157 the system order's "on the way" is the order book's
#
#  WHAT S1603 CHANGES (and nothing else -- proven old beside new on copies; only the lines below differ):
#    * ONE MEDICINE UNDER SEVERAL MARG PACKS (plan v2.1 step 2g, S760_RESTART_PLAN B4; F-2397, F-2402, F-2132, F-2118): the families come
#      from med_names.families() and nothing else. At the snapshot each family is ONE line on its current member (the pack bought now):
#      stock, on order and the sale rate summed across the family in units, the lot the current member's, the first buy the family's
#      earliest; a retired pack is never ordered. The line carries pack_family and one 'why'. Setting order.families ('0' = each pack on
#      its own, exactly as before).
#    * THE WINDOW SETTINGS RETIRE (D1651): "on the way" is the order book's open lines always (the one order reader, plan rule 0.3) --
#      order.on_order_days and the window readers it fed (S454 4.4, S644 B.4, S1040 2) are gone; order.in_transit_days and
#      order.engine_source went with the tables engine (the old reads behind the spine), which no longer runs: when the spine cannot be
#      read, the plan is EMPTY and says why (engine = 'none ...'), never a list from the old tables.
#
#  THE K-C SHADOW (order_kc.swapped, 09:12 daily) swaps these names of this module for the length of its block: rules, rule_for,
#  cover_days, model_qty, _today and _s644_shape_before_s994 (the levels quantity). Every call of them below goes by the module's name,
#  so the swap reaches them; keep those names.
#
#  WHAT THIS FILE IS
#    * the module porders.init mounts (fail-soft), under the porders unit (its paths all start /finance/porders/):
#        GET  /finance/porders/api/rules/state  the owner's page      POST /finance/porders/api/rules/set     {supplier, field, value}
#        POST /finance/porders/api/rules/item   per-item rules        GET  /finance/porders/api/rules/items?q= the add box (owner)
#        POST /finance/porders/api/rules/freeze {on, reason}          POST /finance/porders/api/rules/holiday {day, note, remove}
#        GET  /finance/porders/api/oos          out of stock both ends GET /finance/porders/api/new-items?month=
#        GET  /finance/porders/api/day          today's proposals     POST /finance/porders/api/day/send      {proposal_id, lines}
#    * the cron worker (venv python, every ten minutes 05:00-21:50): order_rules.py tick | status | seed
#    * read helpers the other pages call in-process, fail-soft: needs_you_lines(con) · day_summary(con) · days_left · plan · rule_for ...
#
#  NO phone number, no token, no patient data in this file. The vendor's number stays inside purchase_app's wa.me link.
#  ORDER_TODAY / ORDER_PUSH_STUB / ORDER_TICK / ORDER_CLOCK serve the walks; the service never sets them.
# =============================================================================
import copy as _s997_copy
import datetime as dt
import json
import math
import os
import re
import sqlite3
import statistics
import sys
import threading

from flask import Blueprint, jsonify, request

VERSION = "2.0"
KIT = "S1603_ORDER_RULES_CLEAN"                                  # the kit that last changed this file (S644_BUYING_MODEL before it)
bp = Blueprint("order_rules", __name__)
_db = _require = None
ACCESS_UNIT = "porders"
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# --- S430_DESK_FIRST_READ (D637 / F-650): a quantity in the item's own words -- strips / pcs by its packing, never 'units' ----
try:
    import qty_words as _qty                                   # noqa: PLC0415 -- beside this file (S427)
    QTY_WORDS_OK = True
except Exception:                                              # pragma: no cover
    _qty = None
    QTY_WORDS_OK = False
''')
P(lines(83, 92))          # SPINE_DIR .. SLOTS
# SETTINGS: S410's, then S470's three that stay, S644's, S994's, S997's, and S1603's one -- one dict
S = [lines(93, 118)]
S.append('    # S470 (04-Oct-2026): the day counts that were constants -- order.engine_source, order.on_order_days and order.in_transit_days retired by S1603')
S += [L[1909 - 1], L[1910 - 1], L[1913 - 1]]
S.append('    # S644 (25-Oct-2026): the levels model')
S.append(lines(2207, 2217))
S.append('    # S994 (29-Nov-2026): the ordering-engine fixes')
S.append(lines(3164, 3169))
S.append('    # S997 (29-Nov-2026): the system\'s order kept whole')
S.append(L[3489 - 1])
S.append('    # S1603 (25-Dec-2026): one medicine under several Marg packs')
S.append('    "order.families": ("1", "(S1603) one medicine under several Marg packs (med_names) is ordered as ONE line on the pack bought now; 0 = each pack on its own, as before"),')
S.append("}")
P("\n".join(S))
P(lines(120, 139))        # DDL
P('''RULE_FIELDS = ("cadence", "order_days", "anchor_date", "blocked_days", "lead_days", "safety_days", "cover_cap_days", "single_source_extra",
               "paused", "pause_reason", "review_on", "review_target", "min_order_p", "note", "rhythm_mode", "review_days")   # the last two S644's
ITEM_RULES = ("keep", "never", "on_demand", "max_shelf", "internal")
LIST_OF = {"never": "never_reorder", "on_demand": "on_demand", "internal": "internal_use"}
LEAD_MIN_N = 3                                                # S662: orders needed before a supplier's own lead replaces order.lead_days
S644_KEYS = ("order.model", "order.rate_short_days", "order.rate_short_cap_pct", "order.rate_short_min_sell_days", "order.big_day_days",
             "order.interim_margin_days", "order.relist_until", "order.new_item_days", "order.review_min_days", "order.review_max_days",
             "order.review_default_days")
S470_KEYS = ("order.pace_days", "order.dead_after_days", "order.lot_history_days") + S644_KEYS   # the owner's settings card (porders_s454)
S644_COLS = (("rhythm_mode", "TEXT"), ("review_days", "INTEGER"), ("bill_days90", "INTEGER"), ("rhythm_at", "TEXT"))
KIT_S994 = "S994_ORDER_ENGINE_FIX"
KIT_S997 = "S997_ORDER_LIST_STORE"
KIT_S1024 = "S1024_ORTHO_PAR"
KIT_S1040 = "S1040_ONE_ARRIVALS"
KIT_S1053 = "S1053_RETURN_BOX"
KIT_S1157 = "S1157_SYSORDER_ON_THE_WAY"
S1157_PAGE = "sysorder"
S997_EDITABLE = ("open", "held")
S997_ACTIONS = ("tick_on", "tick_off", "qty", "remove", "add")''')
P(lines(3493, 3497))     # S997_DDL
P('''_S470 = threading.local()                                      # the last inputs' note, per thread: which source made them
_S470_MOD = {"mtime": None, "mod": None}
_S593_INPUTS = {"val": None}                                    # S593: the process's last inputs note (the owner's api/day reads it)
_S644 = threading.local()                                      # S644: the plan's model numbers, the rhythm read once a minute
_S994 = threading.local()                                      # S994: on / plan / full (the holds by full name) / nth, inside one plan
_S1040 = {"force": None}                                        # S1040 3: a bill scan moved -> the day's stamp differs once
_S704_RELIST = re.compile(r"^made again at (\\d{1,2}:\\d{2}): (\\d+) rows, inputs (\\{.*\\})\\s*$")
_S704_STALE = re.compile(r"^the list was touched before newer inputs landed: (\\{.*\\})\\s*$")''')

P(H("small things"))
P(VS("_qw", "init", "_today", "now_iso", "_pa", "_dmy", "_dmy_short", "_rs", "_esc", "_has"))
P('''

def ensure(con):
    """The S410 tables and every setting's row (never overwritten); the four S644 columns (lazily); S997's two tables while order.s997 is 1."""
    for d in DDL:
        con.execute(d)
    con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    for k, (v, note) in SETTINGS.items():
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, "S410 D626 -- " + note))
    con.commit()
    try:
        _s644_columns(con)
    except sqlite3.Error:
        pass
    if _s997_on(con):
        try:
            _s997_schema(con)
        except sqlite3.Error as e:
            print("S997 store not made: %r" % (e,), file=sys.stderr)''')
P("\n\n" + VS("_setting", "_int_setting", "_set_setting", "_audit", "_who", "_short", "_ortho_norm", "_frozen", "_s470_days", "_k20"))
P("\n\n" + VS("_s454_source", "_s454_basis", "_s593_sf", "_s593_sw", "_s470_spine", "_s470_pack", "_s470_dmy", "_s470_master", "_s470_engine",
              "_s470_inputs_note", "_s470_missing"))

P(H("the switches"))
P(VS("_s644_on", "_s644_learnt", "_s994_on", "_s994_carry", "_s997_on", "_s997_ready", "_s997_system", "_s1040_on"))

P(H("the rhythm, the seed, the supplier rules"))
P(VS("nearest_cadence", "tier_cadence", "rhythm", "lead_learned", "_owner_fields", "_first_monday_on_or_after"))
P("\n\n" + V("reseed", 0, rename="_reseed_core"))
P('''

def reseed(con, today=None, who="seed"):
    """S410's seed; then (S644) the display columns bill_days90 and rhythm_at -- rhythm_mode is never rewritten here (its seeding is the
    columns' creation, once)."""
    n = _reseed_core(con, today, who)
    _s644_refresh_columns(con, today)
    return n''')
P("\n\n" + VS("_s644_columns", "_s644_refresh_columns", "rules", "rule_for"))
P("\n\n" + V("rule_words", 0, rename="_rule_words_fixed"))
P('''

def rule_words(con, r):
    """S410's one plain line; on levels (S644) the supplier's rhythm after it: 'reviewed every N days (how), cap C' or 'fixed days'."""
    s = _rule_words_fixed(con, r)
    if not _s644_on(con):
        return s
    if str(r.get("rhythm_mode") or "learnt") != "learnt":
        return s + " · fixed days (your ruling)"
    e = _s644_rhythm(con, _today()).get(r.get("supplier_norm")) or {}
    iv = review_interval(con, r)
    if r.get("review_days") not in (None, "", 0, "0"):
        how = "set by you"
    elif e.get("bill_days90", 0) >= _int_setting(con, "order.min_bills_for_rhythm") and e.get("gap") is not None:
        how = "learnt from %d bill days" % int(e["bill_days90"])
    else:
        how = "the default -- too few bills yet"
    return s + " · reviewed every %d day%s (%s), cap %d" % (iv, "" if iv == 1 else "s", how, cap_days(con, r))''')

P(H("the calendar: fixed days (S410) and each supplier's own rhythm (S644)"))
P(VS("_holidays", "_blocked_set", "_nominal", "order_days_between", "blocked_today", "_s644_rhythm", "review_interval", "last_buy",
     "_s644_allowed", "_s644_forward", "_s644_due", "_s644_next", "cap_days"))
P('''

def is_order_day(con, r, d):
    """Levels + a learnt rhythm: due when the interval has passed since the last buy (S644). Else the fixed calendar (S410)."""
    if _s644_learnt(con, r):
        return _s644_due(con, r, d)
    return d in set(order_days_between(con, r, d, d))


def next_order_day(con, r, after):
    if _s644_learnt(con, r):
        return _s644_next(con, r, after)
    ds = order_days_between(con, r, after + dt.timedelta(days=1), after + dt.timedelta(days=60))
    return ds[0] if ds else after + dt.timedelta(days=GAP.get(r["cadence"], 7))


def gap_days(r, con=None, today=None):
    """Fixed: weekly 7 · fortnightly 14 · monthly 30 · custom = the longest gap in the week cycle. Levels + learnt (with con): the first
    allowed day on or after today + interval, minus today."""
    if con is not None and _s644_learnt(con, r):
        today = today or _today()
        iv = review_interval(con, r, today)
        return (_s644_forward(con, r, today + dt.timedelta(days=iv)) - today).days
    if r["cadence"] in GAP:
        return GAP[r["cadence"]]
    days = sorted({DOW.index(x.strip().upper()) for x in str(r.get("order_days") or "MON").split(",") if x.strip().upper() in DOW})
    if len(days) <= 1:
        return 7
    gaps = [days[i + 1] - days[i] for i in range(len(days) - 1)] + [7 - days[-1] + days[0]]
    return max(gaps)


def cover_days(con, r, single_source, today=None):
    """Days one order must cover: the gap + lead + safety (+ the single-source extra unless waived), capped -- the row's cap on fixed days,
    cap_days() on a learnt rhythm."""
    learnt = _s644_learnt(con, r)
    c = (gap_days(r, con, today) if learnt else gap_days(r)) + int(r.get("lead_days") or 1) + int(r.get("safety_days") or 3)
    if single_source and int(r.get("single_source_extra") or 0):
        c += _int_setting(con, "order.single_source_extra_days")
    return min(c, cap_days(con, r, today) if learnt else int(r.get("cover_cap_days") or 45))''')

P(H("the lists, the per-item rules, the holds"))
P(VS("load_lists", "_write_lists", "item_rules"))
P('''

def held_sets(con):
    """{k20: reason} for every item the lists or the per-item rules hold back; inside a plan with order.engine_hidden (S994 F3), also the
    items order_s778 holds (asked of the doctor, stopped, a name Marg no longer prints)."""
    j = load_lists()
    out = {}
    for lst, word in (("never_reorder", "never re-ordered (your list)"), ("internal_use", "internal use, not sold"), ("on_demand", "on demand only (your list)")):
        for n in j.get(lst) or []:
            out[_k20(n)] = word
    for k, r in item_rules(con).items():
        if r["rule"] in ("never", "on_demand", "internal"):
            out[_k20(r["item"])] = {"never": "never re-ordered (your list)", "on_demand": "on demand only (your list)", "internal": "internal use, not sold"}[r["rule"]]
    if getattr(_S994, "plan", False):
        if not isinstance(getattr(_S994, "full", None), set):
            _S994.full = set()
        for k, why in _s994_hidden(con).items():
            out.setdefault(k, why)
    return out''')
P("\n\n" + VS("_s994_hidden", "set_item_rule", "rule_counts", "item_names", "candidates"))

P(H("the pure arithmetic (no database, no clock; the replay and selftest_spine run these)"))
P(VS("model_rate"))
P('''

def model_big_day(daily_units, end, days):
    """(units, date) of the floor's day in the `days` days ending on `end`: the largest single day's net sale (S644), or -- inside a plan
    with S994 on -- the Nth largest (N = order.floor_repeat_days, read once per plan into _S994.nth). (0.0, None) when days is 0, nothing
    sold, or fewer than N days sold."""
    n = int(getattr(_S994, "nth", 1) or 1)
    if n <= 1:
        best, on = 0.0, None
        for i in range(int(days or 0)):
            d = end - dt.timedelta(days=i)
            q = float(daily_units.get(d, 0.0) or 0.0)
            if q > best:
                best, on = q, d
        return best, on
    vals = []
    for i in range(int(days or 0)):
        d = end - dt.timedelta(days=i)
        q = float(daily_units.get(d, 0.0) or 0.0)
        if q > 0:
            vals.append((q, d))
    vals.sort(key=lambda x: -x[0])                              # stable: among equal days the latest first, as S644's strict '>' keeps it
    if len(vals) < n:
        return 0.0, None
    return vals[n - 1]''')
P("\n\n" + VS("model_lot", "model_interval", "model_cap_days", "model_level", "model_qty", "model_interim_due"))

P(H("the inputs: Marg's list, the one stock function, the spine's sales and purchases, the book's on the way, the families"))
P(V("_s470_snap", 0, rename="_s470_marg_snap"))
P('''

def _s470_snap(con, pa, sw, ctx, today):
    """_s470_marg_snap, less the return box (S1053): from the moment a medicine is set aside until Amir's Marg purchase return its units
    leave Marg's figure (purchase_return.box_lines). Never below 0. Each row so changed carries _s1053 = dict(units, after_count, lines).
    Switch: preturn.box = 0 (the box reads empty)."""
    as_on, snap, missing = _s470_marg_snap(con, pa, sw, ctx, today)
    try:
        import purchase_return as _PR1053                            # noqa: PLC0415 -- beside this file
        B = _PR1053.box_by(con, pa.norm)
        for k, s in snap.items():
            ls = B.get(k)
            if not ls:
                continue
            pack, _base = _s1053_rec(con, s["item"])
            lines = [[_PR1053.box_units(ln, pack or s.get("pack_size")), ln["at"], ln["rno"]] for ln in ls]
            u = sum(x[0] for x in lines)
            s["qty"] = max(0, int(round(float(s["qty"]) - u)))
            s["_s1053"] = dict(units=u, after_count=None, lines=lines)
    except Exception as _e1053:                                       # noqa: BLE001 -- the list as before, never a broken order
        print("order_rules S1053 box on Marg's figure skipped: %s" % str(_e1053)[:160], file=sys.stderr)
    return as_on, snap, missing''')
P("\n\n" + V("_s1053_rec"))
P("\n\n" + V("_s454_shelf_snap", 0, rename="_s454_shelf_figures"))
P('''

def _s454_shelf_snap(con, snap, ctx=None):
    """The count basis (S454 P3): each counted item's qty is its shelf figure (_s454_shelf_figures); and the return box (S1053) takes off
    only the units set aside AFTER the count the figure stands on (stock_of_record.base_at) -- a later count already left them out."""
    out = _s454_shelf_figures(con, snap, ctx)
    try:
        for k, d in out.items():
            b = d.get("_s1053")
            if not b or "marg_qty" not in d:                           # not counted: Marg's figure already lost the whole box
                continue
            _pack, base = _s1053_rec(con, d["item"])
            after = sum(x[0] for x in b["lines"] if not base or str(x[1]) > base)
            d["qty"] = max(0, int(round(float(d["qty"]) - after)))
            d["_s1053"] = dict(b, after_count=after)
    except Exception as _e1053:                                       # noqa: BLE001
        print("order_rules S1053 box on the shelf figure skipped: %s" % str(_e1053)[:160], file=sys.stderr)
    return out''')
P('''

def _s644_opts(con):
    """The levels model's numbers for this plan, read once; None on fixed. With S994 on: s994 and nth (the floor's Nth day)."""
    if not _s644_on(con):
        return None
    o = dict(short=_s470_days(con, "order.rate_short_days"), cap_pct=_s470_days(con, "order.rate_short_cap_pct", 100),
             min_sell=_s470_days(con, "order.rate_short_min_sell_days"), big=max(0, _int_setting(con, "order.big_day_days")),
             new=_s470_days(con, "order.new_item_days"), margin=max(0, _int_setting(con, "order.interim_margin_days")))
    if _s994_on(con):
        o["s994"] = True
        o["nth"] = max(1, _int_setting(con, "order.floor_repeat_days"))
    return o


def _s470_pace(sp, snap, today, pace_days, opts=None, groups=None):
    """The sale rate of every item with any sale in the spine's history, from the spine's sale lines (returns deducted), each 20-letter
    key's sales shared equally among the master names under it (S470, F-719):
      * fixed (opts None) -- purchase_app._pace's formula: the window today - pace_days .. today, both ends.
      * levels (opts, S644) -- the windows END on the spine's last sale day, never today; long = pace_days, short = opts['short'] (model_rate);
        the entry carries rate_long, rate_short, window_end, big_day, big_day_on (model_big_day: the Nth largest day under S994, nth).
      * groups (S1603) {current key: [member keys]}: a pack family's current member takes the family's sales, day by day, summed in units;
        a retired member gets no entry (it is never ordered)."""
    if opts and opts.get("s994"):
        _S994.nth = int(opts.get("nth") or 1)
        try:
            return _s470_pace_read(sp, snap, today, pace_days, opts, groups)
        finally:
            _S994.nth = 1
    return _s470_pace_read(sp, snap, today, pace_days, opts, groups)


def _s470_pace_read(sp, snap, today, pace_days, opts, groups):
    groups = groups or {}
    retired = {m for cur, ms in groups.items() for m in ms if m != cur}
    if opts:
        try:
            lsd = sp.last_sale_day()
        except Exception:                                        # noqa: BLE001 -- an older spine_read: today - 1
            lsd = None
        end = today - dt.timedelta(days=1)
        if lsd:
            try:
                end = min(end, dt.date.fromisoformat(str(lsd)[:10]))
            except ValueError:
                pass
        reach = max(int(pace_days), int(opts["big"] or 0), int(opts["short"]))
        since, upto = (end - dt.timedelta(days=reach)).isoformat(), end.isoformat()
    else:
        end = None
        since, upto = (today - dt.timedelta(days=pace_days)).isoformat(), today.isoformat()
    done = {}

    def series(s):
        x = s["_s470"]
        if x["key"] not in done:
            if opts:
                days = {}
                for r in sp.sales_daily(s["item"], since, upto):
                    try:
                        days[dt.date.fromisoformat(str(r["date"])[:10])] = float(r["units"] or 0)
                    except ValueError:
                        pass
            else:
                days = {r["date"]: float(r["units"] or 0) for r in sp.sales_daily(s["item"], since, upto)}
            done[x["key"]] = (days, sp.last_sale(s["item"]))
        return done[x["key"]]

    def since_sale(e, ls):
        if ls:
            try:
                e["days_since_sale"] = (today - dt.date.fromisoformat(ls["date"])).days
            except ValueError:
                e["days_since_sale"] = 999

    out = {}
    for k, s in snap.items():
        if k in retired:
            continue
        x = s["_s470"]
        if k in groups:                                          # S1603: the family's sales on its current member, in units
            merged, last, nmax = {}, None, 1
            for m in groups[k]:
                ms = snap[m]
                days, ls = series(ms)
                n = max(1, int(ms["_s470"]["family"]))
                nmax = max(nmax, n)
                for d, v in days.items():
                    merged[d] = merged.get(d, 0.0) + v / n
                if ls and (last is None or str(ls["date"]) > str(last["date"])):
                    last = ls
            if not merged and not last:
                continue
            if opts:
                rate, rl, rs, sl, ss, peak = model_rate(merged, end, pace_days, opts["short"], opts["min_sell"], opts["cap_pct"])
                tot = rl * pace_days
                bd, bd_on = model_big_day(merged, end, opts["big"]) if opts["big"] else (0.0, None)
                e = dict(rate_per_day=rate, sell_days=sl, peak_share=(peak / tot) if tot > 0 else 0.0, rate_long=round(rl, 4), rate_short=round(rs, 4),
                         sell_days_short=ss, window_end=end.isoformat(), big_day=bd, big_day_on=bd_on.isoformat() if bd_on else None)
            else:
                total = max(0.0, sum(merged.values()))
                peak = max(merged.values()) if merged else 0.0
                e = dict(rate_per_day=total / pace_days, sell_days=sum(1 for v in merged.values() if v > 0), peak_share=(peak / total) if total > 0 else 0.0)
            if nmax > 1:
                e["approx_shared"] = nmax
            e["pack_family"] = len(groups[k])
            since_sale(e, last)
            out[k] = e
            continue
        days, ls = series(s)
        if not days and not ls:
            continue
        n = max(1, int(x["family"]))
        if opts:
            shared = {d: v / n for d, v in days.items()}
            rate, rl, rs, sl, ss, peak = model_rate(shared, end, pace_days, opts["short"], opts["min_sell"], opts["cap_pct"])
            tot = rl * pace_days
            bd, bd_on = model_big_day(shared, end, opts["big"]) if opts["big"] else (0.0, None)
            e = dict(rate_per_day=rate, sell_days=sl, peak_share=(peak / tot) if tot > 0 else 0.0, rate_long=round(rl, 4), rate_short=round(rs, 4),
                     sell_days_short=ss, window_end=end.isoformat(), big_day=bd, big_day_on=bd_on.isoformat() if bd_on else None)
        else:
            total = max(0.0, sum(days.values())) / n
            peak = (max(days.values()) / n) if days else 0.0
            e = dict(rate_per_day=total / pace_days, sell_days=sum(1 for v in days.values() if v > 0), peak_share=(peak / total) if total > 0 else 0.0)
        if n > 1:
            e["approx_shared"] = n
        since_sale(e, ls)
        out[k] = e
    return out


def _s470_purch(pa, sp, snap, today, lot_days):
    """purchase_app._last_purchase's fields from the spine's PURCHASE lines over all history (S470): vendor (the normalised key every rule,
    proposal and phone lookup is keyed by -- never the spine's supkey), vendor_disp (the printed name), suppliers, rate_p (the latest line's
    cost per pack: net amount / quantity, else amount / quantity), box (the GCD of the quantities; 0 when none), free (the median free per
    bought over the last lot_days); the lot through model_lot -- THE one median, in units, over lot_days -- and first_buy, the item's
    earliest PURCHASE day (the new-item test) (S644)."""
    since = (today - dt.timedelta(days=lot_days)).isoformat()
    out, done = {}, {}
    for k, s in snap.items():
        x = s["_s470"]
        if x["key"] not in done:
            e = dict(vendor=None, vendor_disp=None, rate_p=None, suppliers=set(), qtys=[], packing=s["packing"])
            frees, buys, first = [], [], None
            for l in sp.purchase_lines(s["item"]):
                if l["direction"] != "PURCHASE":
                    continue
                vn = pa.supplier_key(l["supplier"]) if l["supplier"] else ""
                if vn:
                    e["suppliers"].add(vn)
                    e["vendor"], e["vendor_disp"] = vn, l["supplier"]
                q = float(l["qty"] or 0)
                if q:
                    amt = l["net_amount_p"] or l["amount_p"]
                    if amt:
                        e["rate_p"] = int(round(float(amt) / q))
                    e["qtys"].append(int(q))
                    if l["date"] >= since:
                        frees.append(float(l["free"] or 0) / q)
                if q > 0:
                    try:
                        d = dt.date.fromisoformat(str(l["date"])[:10])
                    except ValueError:
                        continue
                    first = d if first is None or d < first else first
                    buys.append((d, q * s["pack_size"]))
            if e["vendor"] or e["qtys"]:
                g = 0
                for q in e["qtys"]:
                    g = math.gcd(g, q)
                e["box"] = g if g > 1 else 0
                e["lot"] = model_lot(buys, today, lot_days)
                e["free"] = round(statistics.median(frees), 3) if frees else None
                e["first_buy"] = first.isoformat() if first else None
                done[x["key"]] = e
            else:
                done[x["key"]] = None
        e = done[x["key"]]
        if e:
            out[k] = e
            x["lot"], x["free"] = e["lot"], e["free"]
    return out''')
P('''

def _on_order_units(con, today, basis=None):
    """{norm(item): dict(units, order_id, sent)} -- what is still on the way, counted as stock so the list never orders it twice: the order
    book's open lines (on_the_way + still_to_come), packs ordered less packs come, x pack size, per item, the oldest open order's id and day
    (S1157). The book is the one order reader (plan v2 rule 0.3; D1651): no window, no other reader. Raises when there is no book -- the
    callers' own fail-soft says so (an empty plan, a CHECK_FAILED), never a list that orders twice. today / basis: the callers' calls kept."""
    return s1157_on_order(con)''')
P("\n\n" + V("s1157_on_order"))
P('''

def _s1603_families(con):
    """med_names.families(con) -- {name_norm: family} -- or None (order.families '0', no med_names, or a fault: each pack on its own)."""
    if _setting(con, "order.families", "1") == "0":
        return None
    try:
        import med_names                                       # noqa: PLC0415 -- beside this file (S1594)
        return med_names.families(con)
    except Exception as e:                                     # noqa: BLE001
        print("S1603 families not read (each pack on its own): %r" % (e,), file=sys.stderr)
        return None


def _s1603_groups(pa, snap, fams, master=None):
    """{current key: [member keys]} for every family whose current member and at least one other member stand on Marg's list.
    A current member Marg's list names but no capture holds yet (a new pack, first printed after the closing the figures stand on) joins
    the list at 0 from the list's own row, so the family's need is ordered on it; a family whose current member Marg's list does not name
    at all stays as it was, each pack on its own (its order line needs that pack). master: {norm: (item, packing, pack_size)}."""
    out = {}
    if not fams:
        return out
    master = master or {}
    seen = set()
    for f in fams.values():
        cur = f.get("current")
        if not cur or cur in seen:
            continue
        seen.add(cur)
        ck = pa.norm(cur)
        ms = [m for m in sorted({pa.norm(m) for m in f.get("members") or []} - {ck}) if m in snap]
        if not ms:
            continue
        if ck not in snap:
            if ck not in master:
                continue
            item, packing, size = master[ck]
            snap[ck] = dict(item=item, qty=0, packing=packing, pack_size=size,
                            _s470=dict(key="S1603:" + ck, family=1, lot=None, free=None, marg=0.0, by="new pack", approx=False))
        out[ck] = [ck] + ms
    return out


def _s1603_collapse(snap, pace, purch, transit, groups):
    """Each family becomes ONE row on its current member: the stock (and Marg's figure beside a shelf one) summed in units, the on the way
    summed, the suppliers joined, the lot the current member's (else a member's that has one), the first buy the family's earliest (a new
    pack of an old medicine is not a new medicine); the pace was summed by _s470_pace. The retired members leave the list. Mutates all four."""
    for ck, ms in groups.items():
        rows = [snap[m] for m in ms]
        cur = snap[ck]
        new = dict(cur)
        new["qty"] = sum(int(r["qty"] or 0) for r in rows)
        if any("marg_qty" in r for r in rows):
            new["marg_qty"] = sum(int(r.get("marg_qty", r["qty"]) or 0) for r in rows)
        x = dict(cur["_s470"])
        ps = [purch[m] for m in ms if m in purch]
        pc = purch.get(ck) or (ps[0] if ps else None)
        if pc:
            pc = dict(pc)
            pc["suppliers"] = set().union(*[set(p.get("suppliers") or ()) for p in ps]) if ps else set(pc.get("suppliers") or ())
            if not pc.get("lot"):
                pc["lot"] = next((p.get("lot") for p in ps if p.get("lot")), None)
            fb = [p.get("first_buy") for p in ps if p.get("first_buy")]
            pc["first_buy"] = min(fb) if fb else pc.get("first_buy")
            purch[ck] = pc
            x["lot"], x["free"] = pc.get("lot"), pc.get("free")
        ways = [(m, transit[m]) for m in ms if m in transit]
        if ways:
            units = sum(int(t.get("units") or 0) for _m, t in ways)
            first = min(ways, key=lambda mt: (str((mt[1].get("on_way") or {}).get("sent") or ""), int(mt[1].get("order_id") or 0)))[1]
            ow = dict(first.get("on_way") or {})
            ow["units"] = units
            transit[ck] = dict(units=units, order_id=first.get("order_id"), vendor="", on_way=ow)
        new["_s470"] = x
        new["_family"] = dict(current=cur["item"], members=[r["item"] for r in rows],
                              units={r["item"]: int(r["qty"] or 0) for r in rows},
                              way={m_item: int(transit_m.get("units") or 0) for m_item, transit_m in ((snap[m]["item"], t) for m, t in ways)})
        snap[ck] = new
        for m in ms:
            if m != ck:
                snap.pop(m, None)
                pace.pop(m, None)
                purch.pop(m, None)
                transit.pop(m, None)


def _s470_inputs(con, today, fams=None):
    """(as_on, snap, pace, purch, transit, ortho) -- S470 / S593: TWO spine handles -- spine_read's (sales_daily / last_sale /
    purchase_lines, for _s470_pace and _s470_purch) and stock_watch.Spine() (the handle stock_figure is written for), the latter inside ONE
    stock_figure.Ctx that _s470_snap and _s454_shelf_snap share, so every item is figured once per plan. transit = the book's on the way.
    The inputs note (plan()['inputs'], the owner's api/day) says what the stock side stood on; on levels (S644) the pace is model-aware.
    fams (S1603, _snapshot_inputs gives med_names' families): each pack family on one row -- see _s1603_collapse. Without fams (the
    other pages that call this: Darpan's book and tab) every pack stands on its own, as before."""
    opts = _s644_opts(con)
    if opts:
        _S644.opts = opts
    pa = _pa()
    SF = _s593_sf()
    sp = _s470_spine()
    sw = _s593_sw().Spine()
    ctx = SF._ctx(con, sw, None)
    try:
        as_on, snap, missing = _s470_snap(con, pa, sw, ctx, today)
        if _s454_basis(con) == "count":                          # the shelf figure, through the same context; Marg's pure figure as marg_qty
            snap = _s454_shelf_snap(con, snap, ctx)
        groups = _s1603_groups(pa, snap, fams, {pa.norm(i): (i, pk, ps) for i, pk, ps in _s470_master(con, pa)} if fams else None)
        pace = _s470_pace(sp, snap, today, _s470_days(con, "order.pace_days"), opts, groups)
        purch = _s470_purch(pa, sp, snap, today, _s470_days(con, "order.lot_history_days"))
        cap = SF.capture_at(sw, today.isoformat(), ctx) or {}
        try:
            built = str((sw.q("SELECT value FROM sp_meta WHERE key='built'") or [{"value": ""}])[0]["value"] or "")
        except Exception:                                        # noqa: BLE001
            built = ""
        note = dict(sales_through=str((SF._reach_once(sw, ctx) or {}).get("last_sale") or ""),
                    capture=dict(md5=str(cap.get("md5") or "")[:8], as_on=cap.get("as_on"), end_day=cap.get("end_day"), stamp=cap.get("stamp")),
                    spine_built=built, counted=sum(1 for s in snap.values() if "marg_qty" in s),
                    marg=sum(1 for s in snap.values() if "marg_qty" not in s and (s.get("_s470") or {}).get("by") != "new pack"),
                    absent=sum(1 for s in snap.values() if (s.get("_s470") or {}).get("by") == "absent"), made_at=now_iso())
        if opts:
            note.update(model="levels", window_end=next((p.get("window_end") for p in pace.values() if p.get("window_end")), None))
    finally:
        for h in (sp, sw):
            try:
                h.con.close()
            except Exception:                                    # noqa: BLE001
                pass
    transit = {}
    for k, e in _on_order_units(con, today, "count").items():    # on the way, counted as stock
        t = transit.setdefault(k, dict(units=0, order_id=e["order_id"], vendor=""))
        t["units"] = int(t.get("units") or 0) + e["units"]
        t["on_way"] = e
    ortho = {pa.norm(r[0]) for r in con.execute("SELECT item FROM stock_item_section WHERE section='Orthotics'")} if _has(con, "stock_item_section") else set()
    _S470.missing = sorted(m for m in missing if pa.norm(m) not in ortho)   # an orthotic is S403's, never this engine's
    if groups:
        _s1603_collapse(snap, pace, purch, transit, groups)
        note["families"] = len(groups)
    _S470.inputs = note
    _S593_INPUTS["val"] = note
    return as_on, snap, pace, purch, transit, ortho


def _snapshot_inputs(con, today):
    """The plan's inputs, from the spine with the pack families (S1603). When the spine cannot be read the inputs are EMPTY and the plan
    says why (engine = 'none ...') -- the old tables behind it (S470's fallback) retired with order.engine_source: a list is never made
    from them."""
    _S470.missing = []
    _S470.inputs = None
    try:
        out = _s470_inputs(con, today, _s1603_families(con))
        _S470.engine = "spine"
        return out
    except Exception as e:                                       # noqa: BLE001 -- the page stands; the list is empty and says why
        _S470.engine = "none (the spine could not be read: %s) -- no list" % (str(e) or type(e).__name__)[:120]
        print("order_rules: %s" % _S470.engine, file=sys.stderr)
        return None, {}, {}, {}, {}, set()''')

P(H("the line: the levels quantity (S644, S994), the line's row"))
P(VS("days_left"))
P("\n\n" + V("_s644_shape", 0, rename="_s644_levels_shape"))
P('''

_s644_shape_before_s994 = _s644_levels_shape                     # THE K-C SHADOW'S HOOK: order_kc.swapped replaces this one name


def _s644_shape(con, s, it, p, lp, r, line, cov, dead_after, cost_unit):
    """On levels, for a line plan_line judged: the level with its floor, the need, the lot (_s644_shape_before_s994 -- by the module's
    name, so the K-C shadow's swap reaches it); then (S994 F2) the floor's words say the large sale was seen on N days."""
    _s644_shape_before_s994(con, s, it, p, lp, r, line, cov, dead_after, cost_unit)
    opts = getattr(_S644, "opts", None) or {}
    n = int(opts.get("nth") or 1) if opts.get("s994") else 1
    if n > 1 and line.get("why"):
        line["why"] = [("kept for a large sale seen on %d days (" % n) + w[len("kept for one large sale ("):]
                       if str(w).startswith("kept for one large sale (") else w for w in line["why"]]''')
P("\n\n" + VS("_s644_interim", "_s644_interim_keys", "_S644NoRound"))
P('''

def _s1603_word(units, s):
    p = str((s or {}).get("packing") or "")
    return "%d %s" % (int(units or 0), "tabs" if re.match(r"^\\d+\\*\\d+", p) else "pcs")


def _line_out(pa, s, it, line, cost_unit, p, why_extra=None):
    """The row every screen reads: the quantity in the owner's 10-then-tens (S410) -- a lot-based line keeps its lot (S644, no rounding);
    the lot and free (S470), family = n for a 20-letter key shared by n names (S470, F-719), the model keys for the owner's eyes (S644),
    sell_days inside an S994 plan, and (S1603) pack_family with one 'why' for a family's line."""
    q = _S644NoRound(pa) if line.get("lot_based") else pa
    unit = q._unit_word(s.get("packing"), s["pack_size"])
    strips = int(line["order_strips"])
    rounded = q._staff_qty(strips, unit)
    rate_p = int(round(cost_unit * s["pack_size"]))
    cover_after = (round((s["qty"] + rounded * s["pack_size"]) / p["rate_per_day"], 1) if p["rate_per_day"] > 0 else None)
    why = list(line.get("why") or [])
    if rounded != strips:
        why.append("rounded to %d %ss (the owner's rule: 10, then tens)" % (rounded, unit))
    if why_extra:
        why.extend(why_extra)
    fam = s.get("_family")
    if fam:
        for m in fam["members"]:
            if m == fam["current"]:
                continue
            u, w = fam["units"].get(m, 0), fam.get("way", {}).get(m, 0)
            if u or w:
                why.append("one medicine with the older pack %s: its %s counted here%s" % (m, _s1603_word(u, s),
                           (" (+%s on the way)" % _s1603_word(w, s)) if w else ""))
    out = dict(item=s["item"], on_hand=it["on_hand"], qty=rounded, unit=unit, pack_size=s["pack_size"], packing=s.get("packing") or "",
               rate_p=rate_p, per_day=round(p["rate_per_day"], 2), cover_after=cover_after, cover_days=line.get("cover_days"),
               value_p=int(rounded * rate_p), confirm=bool(line.get("confirm")), why=why)
    out["days_left"] = days_left(out["on_hand"], out["per_day"])   # S593: the one figure, on the row the screens read
    x = s.get("_s470")
    if x:
        out["lot"], out["free"] = x.get("lot"), x.get("free")
        if int(x.get("family") or 1) > 1:
            out["family"] = int(x["family"])
    for k in ("model", "rate_long", "rate_short", "review_days", "level_days", "window_end", "lot_based", "lot_units"):
        if k in line:
            out[k] = line[k]
    if "model" not in out:
        out["model"] = "fixed"
    if getattr(_S994, "on", False):
        out["sell_days"] = (p or {}).get("sell_days")
    if fam:
        out["pack_family"] = [m for m in fam["members"] if m != fam["current"]]
    return out''')

P(H("the plan: the fixed-day list (S410 + S644 + S704 + S994 + S1024) and the interim list"))
P(V("plan", 0, rename="_plan_core"))
P('''

def _s704_model_word(con, d):
    """S704 (c): a line that carries no model word (a carried short-supplied line, built in the plan's own loop) takes the day's word."""
    try:
        word = "levels" if _s644_on(con) else "fixed"
        for v in (d.get("vendors") or {}).values():
            for l in v.get("lines") or []:
                if isinstance(l, dict) and "model" not in l:
                    l["model"] = word
    except Exception:                                            # noqa: BLE001 -- a word for the owner's eyes never breaks a plan
        pass
    return d


def plan(con, today=None, suppliers=None):
    """The fixed-day plan: per supplier (never the orthotics vendor, never a held item), the lines the rules would order today. With S994 on,
    the doctor's holds inside it and, after it, the holds by full name and the optional lines (_s994_after); then the braces on the
    orthotics vendor's day (S1024, ortho_par)."""
    if _s994_on(con):
        _S994.on, _S994.plan, _S994.full = True, _setting(con, "order.engine_hidden", "1") == "1", set()
        try:
            d = _s704_model_word(con, _plan_core(con, today, suppliers))
        finally:
            _S994.on, _S994.plan = False, False
        try:
            d = _s994_after(con, d, "fixed")
        finally:
            _S994.full = set()
    else:
        d = _s704_model_word(con, _plan_core(con, today, suppliers))
    try:
        import ortho_par                                      # noqa: PLC0415
        if ortho_par.on(con):
            ortho_par.add_block(con, d, today, suppliers)
    except Exception as e:                                    # noqa: BLE001 -- the medicine list is never stopped by braces
        print("S1024 brace block skipped: %r" % (e,), file=sys.stderr)
    return d''')
P("\n\n" + V("interim_plan", 0, rename="_interim_core"))
P('''

def interim_plan(con, today=None):
    """Items whose cover would fall under lead + safety before their supplier's next order day (S410; S644's test on levels); with S994 on,
    the doctor's holds inside it and the holds by full name after it (an interim line is never optional)."""
    if not _s994_on(con):
        return _interim_core(con, today)
    _S994.on, _S994.plan, _S994.full = True, _setting(con, "order.engine_hidden", "1") == "1", set()
    try:
        d = _interim_core(con, today)
    finally:
        _S994.on, _S994.plan = False, False
    try:
        return _s994_after(con, d, "interim")
    finally:
        _S994.full = set()''')
P("\n\n" + VS("_s994_optional_why", "_s994_optional", "_s994_rejudge", "_s994_hold_full", "_s994_after"))

P(H("the day: prepare (S410 / S997), the stamp, the re-make (S644 / S997 / S1040), the merge, the notices"))
P(V("prepare_day", 0, rename="_prepare_plain"))
P('''

def prepare_day(con, today=None, who="cron"):
    """09:00: one proposal per supplier due today (fixed) + the interim ones; idempotent (a row already there is left alone). With S997 on
    and its store in place: also the optional lines in order_optional and the goes-once stamp (_s997_prepare); any fault there is rolled
    back, said on stderr, and the plain prepare runs."""
    if not _s997_on(con):
        return _prepare_plain(con, today, who)
    today = today or _today()
    ensure(con)
    if not _s997_ready(con):
        return _prepare_plain(con, today, who)
    try:
        return _s997_prepare(con, today)
    except Exception as e:                                     # noqa: BLE001 -- the day's list is never stopped by S997
        try:
            con.rollback()
        except sqlite3.Error:
            pass
        print("S997 prepare fell back to S994's: %r" % (e,), file=sys.stderr)
        return _prepare_plain(con, today, who)''')
P("\n\n" + V("_s997_prepare"))
P('''

def _s644_stamp_day(con, today):
    """After the day's list is made: on levels the inputs it was made from (order_notice slot made_through, S644); the inputs note kept
    beside it (slot inputs_note, S704); and on levels with S1040 the bills' mark (slot s1040_bills)."""
    if _s644_on(con):
        st = _s644_stamp_of(_s470_inputs_note())
        if st:
            con.execute("INSERT INTO order_notice (day, slot, text, sent, at) VALUES (?,?,?,?,?) ON CONFLICT(day, slot) DO UPDATE SET text=excluded.text, at=excluded.at",
                        (today.isoformat(), "made_through", st, None, now_iso()))
            con.commit()
    _s704_keep_note(con, today)
    try:
        if _s644_on(con) and _s1040_on(con):
            sig = _s1040_sig(con)
            if sig:
                _s1040_note(con, today.isoformat(), sig)
                con.commit()
    except sqlite3.Error:
        pass''')
P("\n\n" + VS("_s644_stamp_of", "_s704_keep_note"))
P("\n\n" + V("_s644_inputs_now", 0, rename="_s644_inputs_read"))
P('''

def _s644_inputs_now(con, today):
    """The three stamps as they stand now (_s644_inputs_read); while S1040 forces a re-make (a bill scan moved), the bills' mark too --
    so the stamp differs once."""
    cur = _s644_inputs_read(con, today)
    if _S1040.get("force"):
        try:
            j = json.loads(cur)
            j["bills"] = _S1040["force"]
            return json.dumps(j, sort_keys=True)
        except (TypeError, ValueError):
            return cur
    return cur''')
P("\n\n" + V("_s644_untouched"))
P("\n\n" + V("_s644_relist", 0, rename="_s644_relist_core"))
P('''

def _relist_plain(con, today, now):
    """S644's re-make (its own store: order_proposal only); after a re-make the inputs note is kept (S704)."""
    r = _s644_relist_core(con, today, now)
    if str(r).startswith("relisted"):
        _s704_keep_note(con, today)
    return r


def _s644_relist(con, today, now):
    """The tick's re-make, before order.relist_until, on levels: with S997 on and its store in place, S997's (the optional sets, the day's
    edits re-applied, the goes-once stamp) inside S1040's (a new bill scan re-makes too; a dealer row the newest list no longer carries is
    held by itself); any fault there is rolled back and S644's runs. Else S644's."""
    if not _s644_on(con) or not _s997_on(con):
        return _relist_plain(con, today, now)
    ensure(con)
    if not _s997_ready(con):
        return _relist_plain(con, today, now)
    try:
        r = _s997_relist(con, today, now)
    except Exception as e:                                     # noqa: BLE001 -- the tick never stops for S997
        try:
            con.rollback()
        except sqlite3.Error:
            pass
        print("S997 re-make fell back to S994's: %r" % (e,), file=sys.stderr)
        return _relist_plain(con, today, now)
    if str(r).startswith("relisted"):
        _s704_keep_note(con, today)
    return r''')
P("\n\n" + V("_s997_relist", 0, rename="_s997_relist_core"))
P("\n\n" + V("_s997_relist", 1, subs=(("_s997_relist_before_s1040(", "_s997_relist_core("),)))
P("\n\n" + VS("_s1040_sig", "_s1040_note", "_s1040_hold"))
P("\n\n" + VS("nightly", "day_state", "day_summary", "_stamp", "_rules_ok", "notice_text", "_push", "send_notice", "darpan_list_time",
              "darpan_list_open", "_s485_notice", "_s500_reports"))
P("\n\n" + V("_s454_pass", 0, rename="_s454_pass_core"))
P("\n\n" + V("_s454_pass", 1, subs=(("_s940_s454_pass_before(", "_s454_pass_core("),)))
P("\n\n" + VS("_s454_remind", "tick"))

P(H("sending a proposal (the S403 wa.me flow)"))
P(VS("send_proposal", "_within"))

P(H("the owner's blocks"))
P(VS("oos_both_ends", "new_items", "_month_spend", "kedar_review"))
P("\n\n" + V("needs_you_lines", 0, rename="_needs_you_core"))
P("\n\n" + V("needs_you_lines", 1, subs=(("_s1027_needs_you_before(", "_needs_you_core("),)))

P(H("the owner's edits"))
P(V("set_rule", 0, rename="_set_rule_core"))
P("\n\n" + V("set_rule", 1, subs=(("set_rule_before_s644(", "_set_rule_core("),)))
P("\n\n" + VS("set_freeze", "set_holiday"))
P("\n\n" + V("owner_state", 0, rename="_owner_state_core"))
P("\n\n" + V("owner_state", 1, subs=(("owner_state_before_s644(", "_owner_state_core("),)))
P("\n\n" + V("_s644_owner", 0, rename="_s644_owner_core"))
P("\n\n" + V("_s644_owner", 1, subs=(("_s644_owner_before_s704(", "_s644_owner_core("),)))
P("\n\n" + VS("_s704_stamp_words", "_s704_words"))

P(H("S997: the system's order kept whole -- the optional lines, the day's edits, the goes-once stamp"))
P(VS("_s997_schema", "_s997_js", "_s997_dump", "_s997_sum", "_s997_norm", "_s997_find", "_s997_value", "_s997_do", "_s997_edits",
     "_s997_reapply", "_s997_opt_row", "_s997_put_optional", "s997_optional", "_s997_old_lines", "_s997_old_safe", "_s997_guard",
     "_s997_guard_safe", "s997_covered_old", "_s997_begin", "_s997_busy", "_s997_edit", "_s997_edit_tx", "s997_tick", "s997_set_qty",
     "s997_remove", "s997_add"))

P(H("routes"))
P(VS("_auth", "api_rules_state", "api_rules_set", "api_rules_item", "api_rules_items", "api_rules_freeze", "api_rules_holiday", "api_oos",
     "api_new_items", "api_day", "api_day_send"))

P(H("the cron worker"))
P(VS("_con", "main"))
P('''


if __name__ == "__main__":                                   # last in the file, so every definition above it exists when the cron runs it
    sys.exit(main(sys.argv))''')

text = "\n".join(out) + "\n"
open(NEW, "w", encoding="utf-8").write(text)
# what of the old file was not carried (for the README and the walk's own check)
left = []
for name, ns in OCC.items():
    for i, n in enumerate(ns):
        if (name, i) not in USED:
            left.append("%s #%d (lines %d-%d)" % (name, i, n.lineno, n.end_lineno))
print("NOT CARRIED (%d):" % len(left))
for x in left:
    print("  " + x)
