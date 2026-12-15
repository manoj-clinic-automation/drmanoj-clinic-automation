# ====================================================================================================== S1372_RM_CONSOLE_UPKEEP
# His words 07:36 IST 15-Dec-2026 on his console's R&M line (the parent's parent_S710_scanapp_rm_line): it named the Genset's service of
# May 2027 while the scooty's upkeep is due 09-Jan, and "Renewals should also come here". The line read only the repeating jobs; the
# scooty's date sits on its Service log (S1213), as the tile (S1226) and the R&M page (S1228) already know. Now:
#   'next upkeep' = the EARLIEST of the repeating jobs and the machines' service logs ('upkeep overdue' when it is past);
#   + 'next renewal' = the nearest open item of the Renewals list (R&M's own upkeep items left out: they are the line's first half).
# Read only. The parent's console loads this file by path and calls console_line(db) on a read-only connection, as before.
# Re-bound at load (F-2038): console_line only. Any fault: the line as it was. Nothing above this line changes.
K20 = "S1372"
_console_line_pre1372 = console_line


def s1372_next_upkeep(db, rows):
    """(due iso, what) of the earliest next upkeep -- a repeating job's or a service log's; ('', '') when there is none."""
    c = [(u["due"], u["title"]) for u in upkeep(db, True, rows)[:1]]
    ms = dict(machines(db, True))
    for aid in [r[0] for r in db.execute("SELECT DISTINCT asset_id FROM service_logs WHERE asset_id IS NOT NULL")]:
        if aid in ms:
            s, d = _s1213_log_due(_s1213_logs(db, aid))
            if d:
                c.append((d, _s1226_short(ms[aid]) + " service"))
    return min(c) if c else ("", "")


def s1372_next_renewal(db):
    r = db.execute("SELECT what, expires_on FROM renewal_item WHERE closed=0 AND COALESCE(source,'') NOT IN ('rm','rm_log') AND COALESCE(expires_on,'')<>'' "
                   "ORDER BY expires_on, what LIMIT 1").fetchone()
    return (r["expires_on"], r["what"]) if r is not None else ("", "")


def console_line(db):
    """'R&M: 0 open . Rs 0 unpaid . next upkeep Scooty service 09-01-2027 . next renewal Fire NOC 20-12-2026'. '' on any error."""
    try:
        rows = jobs(db, True)
        un = [v for v in rows if not v["paid"]]
        t = _today().isoformat()
        out = "R&M: %d open · %s unpaid" % (len(un), rs(sum(v["spend"] for v in un)))
        for word, f in (("upkeep", lambda: s1372_next_upkeep(db, rows)), ("renewal", lambda: s1372_next_renewal(db))):
            try:
                due, what = f()
            except sqlite3.Error:                                    # a table not there: that half is left out
                continue
            if due:
                w = str(what or "").strip()
                out += " · %s %s %s" % ((word + " overdue") if due < t else ("next " + word), (w[:47] + "…") if len(w) > 48 else w, dmy(due))
        return out
    except Exception:                                                # noqa: BLE001
        return _console_line_pre1372(db)
# ==================================================================================================== S1372 end
