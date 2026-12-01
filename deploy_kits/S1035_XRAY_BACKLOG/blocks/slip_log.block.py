

# ================================================================ S1035 (S584, 01-Dec-2026; his "1st Oct" 10:09 IST): Report baaki's X-ray list does not
# chase an X-ray from before records' setting 'xray_chase_from' (set by kit S1035's one audited step) -- the same cut-off as Check
# karein. No setting, or a fault: the list as it was.
_s1035_xray_pending_before = xray_pending


def _s1035_cut(con):
    try:
        r = con.execute("SELECT value FROM record_setting WHERE key='xray_chase_from'").fetchone()
    except Exception:                                    # noqa: BLE001 -- no records table on this box
        return ""
    v = str(r[0] if r else "")
    return v if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else ""


def xray_pending(con):                                   # noqa: F811 -- S1035
    rows = _s1035_xray_pending_before(con)
    try:
        cut = _s1035_cut(con)
        if cut:
            rows = [o for o in rows if str(o.get("day") or "") >= cut]
    except Exception:                                    # noqa: BLE001
        pass
    return rows
