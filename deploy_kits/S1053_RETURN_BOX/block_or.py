

# ---- S1053_RETURN_BOX (01-Dec-2026, Sanjeevni session 589; purchase returns part 3, his "ok" 20:08 IST) ---------------------------------
#  The order list does not count the return box as stock: from the moment a medicine is set aside until Amir's Marg purchase return,
#  its units leave the item's figure (purchase_return.box_lines). Marg's figure (_s470_snap) loses every box unit; where the shelf figure
#  replaces it (_s454_shelf_snap, the count basis) it loses only the units set aside AFTER the count it stands on (stock_of_record.base_at;
#  a count made after the set-aside already left them out). Never below 0. Each row carries _s1053 = dict(units, after_count, lines).
#  Switch: preturn.box = 0 (the box reads empty: exactly as before).
KIT_S1053 = "S1053_RETURN_BOX"
_s470_snap_before_s1053 = _s470_snap
_s454_shelf_snap_before_s1053 = _s454_shelf_snap


def _s1053_rec(con, item):
    """(pack, base_at) of the stock of record for this item; (None, '') when it does not hold it."""
    try:
        r = con.execute("SELECT pack, base_at FROM stock_of_record WHERE item=?", (item,)).fetchone()
    except sqlite3.Error:
        return None, ""
    if not r:
        return None, ""
    return (int(r[0]) if r[0] else None), str(r[1] or "").replace(" ", "T")[:19]


def _s470_snap(con, pa, sw, ctx, today):                             # noqa: F811 -- S1053: the return box is not stock
    as_on, snap, missing = _s470_snap_before_s1053(con, pa, sw, ctx, today)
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
    return as_on, snap, missing


def _s454_shelf_snap(con, snap, ctx=None):                           # noqa: F811 -- S1053
    out = _s454_shelf_snap_before_s1053(con, snap, ctx)
    try:
        for k, d in out.items():
            b = d.get("_s1053")
            if not b or "marg_qty" not in d:                           # not counted: Marg's figure already lost the whole box above
                continue
            _pack, base = _s1053_rec(con, d["item"])
            after = sum(x[0] for x in b["lines"] if not base or str(x[1]) > base)
            d["qty"] = max(0, int(round(float(d["qty"]) - after)))
            d["_s1053"] = dict(b, after_count=after)
    except Exception as _e1053:                                       # noqa: BLE001
        print("order_rules S1053 box on the shelf figure skipped: %s" % str(_e1053)[:160], file=sys.stderr)
    return out
# ---- S1053 end --------------------------------------------------------------------------------------------------------------------------


