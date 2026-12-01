

# ---------------------------------------------------------------------------------------------- S1053_RETURN_BOX (purchase returns, part 3)
# 01-Dec-2026, Sanjeevni session 589; his "ok" 20:08 IST on boards 5 + 6 of https://claude.ai/artifact/NiDXtGiVqDn8AbxTTwZhLZ (the
# outline approved 30-Nov, D1167). THE RETURN BOX: a line of a return set aside (open, printed or not) or picked up whose purchase return
# Marg does not hold yet (no marg_ref) -- removed lines and withdrawn / closed returns are not in it. Read by three screens: the Expiry
# watch (its chips), Stock check (a shortfall the box explains is never a loss) and the order list (the box is not shelf stock).
# Switch: setting preturn.box = 0 -- the box reads empty everywhere (preturn.on = 0 does the same).
KIT_S1053 = "S1053_RETURN_BOX"


def box_on(con):
    try:
        return on(con) and str(_setting(con, "preturn.box", "1")).strip() != "0"
    except Exception:                                             # noqa: BLE001
        return False


def box_lines(con):
    """READ ONLY. [dict(item, qty, packing, batch, at, rno, supplier, status)] -- every line in the return box, oldest first; [] when the
    tables are not there or the box is switched off. qty is whole packs (strips) as the slip says; at is when the line was set aside."""
    try:
        if not (_has(con, "preturn") and _has(con, "preturn_line")) or not box_on(con):
            return []
        rows = con.execute("SELECT l.item, l.qty, l.packing, l.batch, l.at, p.rno, p.supplier, p.status FROM preturn_line l JOIN preturn p ON p.id=l.rid "
                           "WHERE l.removed_at IS NULL AND p.status IN ('open','picked') AND COALESCE(p.marg_ref,'')='' ORDER BY l.id").fetchall()
    except sqlite3.Error:
        return []
    return [dict(item=str(r[0] or ""), qty=int(r[1] or 0), packing=str(r[2] or ""), batch=str(r[3] or ""), at=str(r[4] or "").replace(" ", "T")[:19],
                 rno=str(r[5] or ""), supplier=str(r[6] or ""), status=str(r[7] or "")) for r in rows if int(r[1] or 0) > 0]


def box_by(con, keyfn):
    """{keyfn(item): [line, ...]} -- the return box keyed the reader's own way (its norm of a Marg name)."""
    out = {}
    for ln in box_lines(con):
        try:
            k = keyfn(ln["item"])
        except Exception:                                         # noqa: BLE001
            continue
        out.setdefault(k, []).append(ln)
    return out


def box_units(ln, pack=None):
    """A box line in units (tablets): whole packs x the record's pack (else the line's own packing)."""
    try:
        pk = int(pack or 0)
    except (TypeError, ValueError):
        pk = 0
    return int(ln["qty"]) * (pk if pk > 0 else pack_of(ln.get("packing")))


def box_words(lines):
    """'R-0007 to Kedar Pharmaceutical, set aside 30-11' (one per return)."""
    seen, out = set(), []
    for ln in lines:
        if ln["rno"] in seen:
            continue
        seen.add(ln["rno"])
        out.append("%s to %s, %s %s" % (ln["rno"], ln["supplier"] or "the dealer", "picked up" if ln["status"] == "picked" else "set aside",
                                        ddmm(ln["at"])))
    return "; ".join(out)
# ---- S1053 end --------------------------------------------------------------------------------------------------------------------------
