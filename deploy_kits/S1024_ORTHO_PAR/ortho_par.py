#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  ortho_par.py  ·  v1.0  ·  kit S1024_ORTHO_PAR  ·  Sanjeevni session 579  ·  30-Nov-2026  ·  D1186 (F-1867)
#
#  BRACES IN THE SYSTEM'S ORDER, BY A PAR PER SIZE (the owner's D-c, 22:08 IST 30-Nov-2026: "b, c are fine"; YUVIKA's day is MONDAY
#  by his D-a words 22:08-22:10 -- ordering clubbed, no Thursdays).
#
#  THE ENGINE'S OWN FIGURES, NOT A SECOND SHELF. The sizes are the engine's record (order_rules._snapshot_inputs: Marg's own current
#  names -- as Darpan orders them and the dealer bills them -- the shelf of record, the engine's on-order). S403's orthotic shelf
#  (porders.shelf, the 06-Sep section names) is NOT used: its names lag Marg's renames (the replay of 30-Nov: 'L S BELT CONT GRAY UNISON L'
#  there, 'L S BELT L CONT GRAY UNISON' on Darpan's sheet and the bill), so it ordered the same belts every week. S403's page, its seed and
#  Darpan's 'Orthotic kam hai' card are left exactly as they are (K-B settles the card).
#  The owner's own number on a size wins: the buying-rules page's per-item 'keep' (order_item_rule), else S403's owner keep on the exact
#  name. Otherwise the par is computed at every list from the spine's sales -- never stored.
#
#  THE PAR RULE (D-c)                                    settings, a data edit changes them
#    par 2  when the size sold ortho.par_two_sold (4) pieces or more in ortho.par_two_days (60) days
#    par 1  when it sold at least once in ortho.par_one_days (90) days
#    par 0  otherwise -- on demand: a sale since the last brace day offers ONE optional line (goes only if ticked; ortho.par_optional)
#
#  THE LINE (on YUVIKA's order day only, its row in order_supplier_rule: weekly MON fixed, lead 2, Thursday and Sunday blocked)
#    quantity = par - the HIGHER of the shelf of record and Marg's closing (below 0 taken as 0) - on order, pieces, never a lot. Where
#    only the record is short (Marg holds enough) the line is optional: 'a count settles it' (D-d: the record questioned, not obeyed).
#    A name Marg's closing list no longer holds (an old name) never makes a line.
#    A Darpan line on a brace is never refused anywhere: this file only ADDS the system's lines.
#
#  ortho.par_on (1). At 0: plan() is byte-for-byte the engine's (no brace block); the row stays
#  harmless (the engine never orders the orthotics vendor; nothing else reads its day). Undo removes the row (audited) and the settings.
# =============================================================================
import datetime as dt
import json
import math
import sqlite3
import sys

KIT = "S1024_ORTHO_PAR"
VERSION = "1.1"
NOTE = "S1024 orthotics: a par per size (D1186)"

SETTINGS = {
    "ortho.par_on": ("1", "S1024 (D1186): braces in the system's order by a par per size = 1; 0 = as before (the engine never orders braces; S403's seed 2/1/0)"),
    "ortho.par_two_sold": ("4", "S1024: par 2 when a size sold this many pieces or more in ortho.par_two_days days"),
    "ortho.par_two_days": ("60", "S1024: the window for par 2"),
    "ortho.par_one_days": ("90", "S1024: par 1 when a size sold at least once in this many days; else par 0 (on demand)"),
    "ortho.par_optional": ("1", "S1024: a par-0 size sold since the last brace day is offered as ONE optional line (goes only if ticked)"),
}

RULE = dict(cadence="weekly", order_days="MON", blocked_days="SUN,THU", lead_days=2, safety_days=0, cover_cap_days=0,
            single_source_extra=0, min_order_p=0, paused=0)
RULE_OWNER_FIELDS = ["cadence", "order_days", "blocked_days", "lead_days", "safety_days", "cover_cap_days", "single_source_extra", "min_order_p"]


# ------------------------------------------------------------------ settings
def _has(con, t):
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())


def ensure(con):
    con.execute("CREATE TABLE IF NOT EXISTS setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    for k, (v, note) in SETTINGS.items():
        con.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, note))


def setting(con, key):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    except sqlite3.Error:
        r = None
    v = r[0] if r and r[0] is not None and str(r[0]).strip() != "" else SETTINGS[key][0]
    return str(v).strip()


def _int(con, key):
    try:
        return int(float(setting(con, key)))
    except (TypeError, ValueError):
        return int(SETTINGS[key][0])


def on(con):
    return setting(con, "ortho.par_on") == "1"


# ------------------------------------------------------------------ the par
def par_of(con, sold_two, sold_one):
    """The seeded par of one size: sold_two = pieces sold in par_two_days, sold_one = pieces sold in par_one_days (rounded by the caller)."""
    if sold_two >= max(1, _int(con, "ortho.par_two_sold")):
        return 2
    if sold_one >= 1:
        return 1
    return 0


# ------------------------------------------------------------------ YUVIKA's row in the rule table (a data change, audited, undo)
def _row(con, vn):
    if not _has(con, "order_supplier_rule"):
        return None
    r = con.execute("SELECT * FROM order_supplier_rule WHERE supplier_norm=?", (vn,)).fetchone()
    if r is None:
        return None
    return dict(zip([d[0] for d in con.execute("SELECT * FROM order_supplier_rule LIMIT 0").description], r))


def _audit(con, who, vn, field, old, new):
    con.execute("INSERT INTO order_rule_audit (at, who, supplier_norm, field, old, new) VALUES (?,?,?,?,?,?)",
                (dt.datetime.now().isoformat(timespec="seconds"), who, vn, field,
                 None if old is None else str(old), None if new is None else str(new)))


def install_row(con, vn, vendor, who="S1024"):
    """YUVIKA's row: made once (weekly MON, lead 2). A row already there is left as it is (the owner may have set it). -> 'made' | 'there'."""
    import order_rules as o                                   # noqa: PLC0415
    o.ensure(con)
    ensure(con)
    if _row(con, vn) is not None:
        return "there"
    now = dt.datetime.now().isoformat(timespec="seconds")
    have = {x[1] for x in con.execute("PRAGMA table_info(order_supplier_rule)")}
    cols = ["supplier_norm", "supplier"] + list(RULE) + ["owner_fields", "note", "cadence_how", "seeded_at", "updated_at"]
    vals = [vn, vendor] + list(RULE.values()) + [json.dumps(RULE_OWNER_FIELDS), NOTE, "S1024 (D1186): his D-a / D-c words", now, now]
    if "rhythm_mode" in have:                                 # S644's learnt calendar never moves the brace day: Mondays, his word
        cols.append("rhythm_mode")
        vals.append("fixed")
    con.execute("INSERT INTO order_supplier_rule (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), vals)
    _audit(con, who, vn, "*row", None, json.dumps(dict(RULE, note=NOTE)))
    return "made"


def remove_row(con, vn, who="S1024-undo"):
    """Undo: the row goes only if it is still S1024's own (its note), with the vendor's unsent brace lists. -> 'removed ...' | 'kept' | 'absent'."""
    r = _row(con, vn)
    if r is None:
        return "absent"
    if str(r.get("note") or "") != NOTE:
        return "kept"
    con.execute("DELETE FROM order_supplier_rule WHERE supplier_norm=?", (vn,))
    _audit(con, who, vn, "*row", json.dumps({k: r.get(k) for k in RULE}), None)
    # the brace lists nobody sent (the engine never makes a row for this vendor: every such row is S1024's) -- else the nightly would carry
    # them into the next Monday by the default rule and 'Order not sent' would stand on Needs you
    # Only the system's own lines go: a 'fixed' row nobody sent (open / held / darpan_ok); a line Darpan added into it (not src 'ortho')
    # stays, the row kept with his lines; a 'darpan' row is never touched (his brace line is never refused).
    n1 = n_strip = n2 = 0
    if _has(con, "order_proposal"):
        for row in con.execute("SELECT id, lines FROM order_proposal WHERE supplier_norm=? AND kind='fixed' AND status IN ('open','held','darpan_ok') "
                               "AND sent_order_id IS NULL", (vn,)).fetchall():
            try:
                ls = json.loads(row[1] or "[]")
            except ValueError:
                continue
            his = [l for l in ls if not (isinstance(l, dict) and l.get("src") == "ortho")]
            if not his:
                con.execute("DELETE FROM order_proposal WHERE id=?", (row[0],))
                n1 += 1
            elif len(his) != len(ls):
                con.execute("UPDATE order_proposal SET lines=?, total_p=? WHERE id=?",
                            (json.dumps(his, ensure_ascii=False), sum(int((l or {}).get("value_p") or 0) for l in his), row[0]))
                n_strip += 1
    if _has(con, "order_optional"):
        n2 = con.execute("DELETE FROM order_optional WHERE supplier_norm=?", (vn,)).rowcount
    if n1 or n_strip or n2:
        _audit(con, who, vn, "*unsent_lists", None, "system brace rows %d out, %d kept with Darpan's own lines, optional sets %d out" % (n1, n_strip, n2))
    return "removed (unsent brace lists %d, kept for Darpan's lines %d, optional %d)" % (n1, n_strip, n2)


# ------------------------------------------------------------------ the lines
def _rates(con, vn, pa):
    """{item norm: newest rate in paise per piece (rate_p, the engine's own basis)} from the vendor's live purchase lines (Marg's names)."""
    out = {}
    try:
        for r in con.execute("SELECT l.item, l.rate_p FROM purchase_line l WHERE l.supplier_norm=? AND " + pa.EFF_LINE +
                             " AND UPPER(COALESCE(l.direction,'')) NOT LIKE 'RET%' ORDER BY l.bill_date", (vn,)):
            if r[1]:
                out[pa.norm(r[0])] = int(r[1])
    except Exception:                                         # noqa: BLE001 -- a rate is for the owner's eyes; a line never waits on it
        pass
    return out


def _last_day(con, o, r, today):
    """The vendor's previous effective order day before today (the window of 'sold since the last brace day')."""
    try:
        ds = o.order_days_between(con, r, today - dt.timedelta(days=21), today - dt.timedelta(days=1))
        if ds:
            return ds[-1]
    except Exception:                                         # noqa: BLE001
        pass
    return today - dt.timedelta(days=7)


def _sales(o, ia, d0, d1):
    """{20-letter sale key: pieces sold, returns netted} in [d0, d1] from the spine's one read door (Marg's sale export prints 20 letters)."""
    sp = o._s470_spine()
    out = {}
    try:
        for r in sp.q("SELECT name20, units, bill FROM sp_sale_line WHERE date>=? AND date<=?", d0.isoformat(), d1.isoformat()):
            k = ia.sale_key(r["name20"])
            u = abs(float(r["units"] or 0))
            out[k] = out.get(k, 0.0) + (-u if str(r["bill"] or "").startswith("CN") else u)
    finally:
        try:
            sp.con.close()                                    # as rhythm() closes its own
        except Exception:                                     # noqa: BLE001
            pass
    return out


def _owner_pars(con, pa, o):
    """The owner's own number on a size: the engine's per-item 'keep' rule (the buying-rules page), else S403's owner keep on the same
    exact name. {item norm: n}."""
    out = {}
    try:
        for r in con.execute("SELECT item_norm, item, value FROM order_item_rule WHERE rule='keep'"):
            out[pa.norm(r[1] or r[0])] = int(r[2] or 0)
    except sqlite3.Error:
        pass
    try:
        for r in con.execute("SELECT item, keep FROM porder_keep WHERE source='owner'"):
            out.setdefault(pa.norm(r[0]), int(r[1] or 0))
    except sqlite3.Error:
        pass
    return out


def block(con, today, kind="fixed", inputs=None):
    """The orthotics vendor's block for the day's fixed list, or None / (vendor_norm, None).
    The sizes are the engine's own record (its snapshot, the shelf of record -- Marg's own names, as Darpan orders them); the
    on-order is the engine's own; the par is the owner's number, else par_of on the spine's sales of the size's 20-letter key (a key two
    sizes share is split between them and the line says so)."""
    if kind != "fixed" or not on(con):
        return None
    import order_rules as o                                   # noqa: PLC0415
    import item_alias as ia                                   # noqa: PLC0415
    pa = o._pa()
    vn = o._ortho_norm(con)
    r = _row(con, vn)
    if r is None or int(r.get("paused") or 0):
        return None
    if not o.is_order_day(con, r, today):
        return None
    keep_note = dict(vars(o._S470)) if hasattr(o, "_S470") else None   # the engine's own 'last inputs' note: the brace read never replaces it
    try:
        as_on, snap, _pace, purch, _transit, ortho = inputs or o._snapshot_inputs(con, today)
    finally:
        if keep_note is not None:
            for _k, _v in keep_note.items():
                setattr(o._S470, _k, _v)
    sizes = {k: s for k, s in snap.items() if k in ortho and ((purch.get(k) or {}).get("vendor") in (None, "", vn)
                                                                or pa.supplier_key((purch.get(k) or {}).get("vendor") or "") == vn)}
    if not sizes:
        return vn, None
    held = o.held_sets(con)
    basis = o._s454_basis(con)
    onord = o._on_order_units(con, today, basis)
    two_days, one_days = _int(con, "ortho.par_two_days"), _int(con, "ortho.par_one_days")
    s_two = _sales(o, ia, today - dt.timedelta(days=two_days), today - dt.timedelta(days=1))
    s_one = _sales(o, ia, today - dt.timedelta(days=one_days), today - dt.timedelta(days=1))
    since = _last_day(con, o, r, today)
    s_since = _sales(o, ia, since, today - dt.timedelta(days=1)) if setting(con, "ortho.par_optional") == "1" else {}
    key = {k: ia.sale_key(ia.clip(s["item"], ia.SALE_CLIP)) for k, s in sizes.items()}
    share = {}
    for k, kk in key.items():
        share[kk] = share.get(kk, 0) + 1
    owner = _owner_pars(con, pa, o)
    rates = _rates(con, vn, pa)
    vendor = next(((purch.get(k) or {}).get("vendor") for k in sizes if (purch.get(k) or {}).get("vendor")), None) or vn
    lines, opt = [], []
    for k, s in sorted(sizes.items(), key=lambda x: x[1]["item"]):
        if o._k20(s["item"]) in held:
            continue                                          # the owner's never / internal / on-demand lists stand for braces too
        kk, n = key[k], share[key[k]]
        two, one, got = (round(m.get(kk, 0.0) / n) for m in (s_two, s_one, s_since))
        if k in owner:
            par, src = owner[k], "your number"
        else:
            par, src = par_of(con, two, one), "sold %d in %d days" % (one, one_days)
        rec = int(s.get("qty") or 0)
        if "marg_qty" in s and s.get("marg_qty") is None:
            continue                                          # Marg's closing list no longer holds this name (an old name): never a line
        marg = int(s.get("marg_qty")) if s.get("marg_qty") is not None else rec
        oo = int((onord.get(k) or {}).get("units") or 0)
        unit = pa._unit_word(s.get("packing") or "1*1", 1)
        rate_p = rates.get(k, int((purch.get(k) or {}).get("rate_p") or 0))
        base = dict(item=s["item"], on_hand=max(0, rec), unit=unit, pack_size=1, packing=s.get("packing") or "1*1", rate_p=rate_p,
                    per_day=None, cover_after=None, cover_days=None, days_left=None, confirm=False, model="par", src="ortho",
                    par=par, par_source=("owner" if k in owner else "seed"), on_order=oo, marg_qty=s.get("marg_qty", rec),
                    shelf_qty=(rec if "marg_qty" in s else None), sell_days=None, vendor_norm=vn)
        shelf_words = ("%d" % rec) if rec >= 0 else "0 (the record reads %d: more sold than counted and bought -- a count settles it)" % rec
        split = ("; Marg prints one 20-letter name for %d sizes -- the sales are split between them, check the shelf" % n) if n > 1 else ""
        qty_rec = max(0, par - max(0, rec) - oo)
        qty = max(0, par - max(0, rec, marg) - oo)               # D-d: the record questioned -- a brace goes when Marg agrees it is short
        if par > 0 and qty > 0:
            why = ["keep %d on the shelf (%s); shelf %s%s%s -- order %d%s" % (par, src, shelf_words, (", Marg %d" % marg) if marg != rec else "",
                                                                         ("; %d already on order" % oo) if oo else "", qty, split)]
            lines.append(dict(base, qty=qty, value_p=qty * rate_p, why=why))
        elif par > 0 and qty_rec > 0:
            opt.append(dict(base, qty=qty_rec, value_p=qty_rec * rate_p, optional=True,
                            why=["optional: keep %d (%s); the record says %s but Marg says %d -- a count settles it; goes only if you or Darpan "
                                 "tick it%s" % (par, src, shelf_words, marg, split)]))
        elif par <= 0 and got >= 1 and rec <= 0 and marg <= 0 and oo <= 0 and setting(con, "ortho.par_optional") == "1":
            q = int(got)
            opt.append(dict(base, qty=q, value_p=q * rate_p, optional=True,
                            why=["optional: on demand (keep 0) -- sold %d since %s, none on the shelf; goes only if you or Darpan tick it%s"
                                 % (q, o._dmy_short(since), split)]))
    if not lines and not opt:
        return vn, None
    v = dict(vendor=vendor, vendor_norm=vn, lines=lines, total_p=sum(int(l["value_p"]) for l in lines), held="",
             rule=dict(cadence=r["cadence"], order_days=r["order_days"], words=o.rule_words(con, r)), s1024=KIT, as_on=as_on)
    try:
        v["has_phone"] = bool(pa._wa_digits(pa._phone_for(con, v["vendor"])))
    except Exception:                                         # noqa: BLE001
        v["has_phone"] = False
    if opt:
        v["optional"] = opt
        v["optional_p"] = sum(int(l["value_p"]) for l in opt)
    return vn, v


def add_block(con, d, today=None, suppliers=None):
    """Into an engine plan dict d (S994's shape): the brace block in d['vendors'], or in d['optional_only'] when every line is optional.
    Never raises; a fault leaves d as the engine made it (one line on stderr)."""
    try:
        if not on(con):
            return d
        if today is None:
            try:
                today = dt.date.fromisoformat(str(d.get("today") or "")[:10])
            except ValueError:
                return d
        got = block(con, today)
        if not got:
            return d
        vn, v = got
        if v is None or (suppliers is not None and vn not in suppliers):
            return d
        vendors = d.setdefault("vendors", {})
        if vn in vendors:                                     # the engine never lists the orthotics vendor; if it ever does, its lines stand
            return d
        if v["lines"]:
            vendors[vn] = v
        else:
            d.setdefault("optional_only", {})[vn] = v
        d["s1024"] = KIT
    except Exception as e:                                    # noqa: BLE001 -- the day's medicine list is never stopped by braces
        print("S1024 brace block skipped: %r" % (e,), file=sys.stderr)
    return d


if __name__ == "__main__":
    print("%s %s" % (KIT, VERSION))
