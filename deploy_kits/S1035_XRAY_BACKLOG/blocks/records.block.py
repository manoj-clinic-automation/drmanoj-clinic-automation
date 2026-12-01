

# ================================================================ S1035 (S584, 01-Dec-2026; his "1st Oct" 10:09 IST, D1196 B): THE X-RAY BACKLOG CUT OFF.
# An X-ray with no photo from before record_setting 'xray_chase_from' (set to 2026-10-01 by the kit's one audited step; undone by
# removing it) is "old, not chased": off every X-ray-missing list (Check karein for every login, the red bar, Report baaki in
# slip_log's S1035 block). From that day on, Shavez (the lab logins) keeps every X-ray with no photo on his list whatever its age --
# S1028's 30 days no longer drops them (nor below the lists' own floor, S495) -- with its two answers ("File baad mein daalenge" comes
# back after 3 days; "X-ray nahi hua" or a photo closes it). Reception and the
# doctors as before. No setting: everything exactly as before. Nothing deleted, nothing answered. A fault here: the list as it was.
S1035_KEY = "xray_chase_from"


def s1035_chase_from(con):
    """The cut-off day ('YYYY-MM-DD'), or '' when not set (or unreadable)."""
    try:
        v = setting(con, S1035_KEY)
    except Exception:                                    # noqa: BLE001
        return ""
    return v if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v or "") else ""


_s1035_check_items_before = check_items


def check_items(con):                                    # noqa: F811 -- S1035: the old X-rays with no photo are not chased
    items = _s1035_check_items_before(con)
    try:
        cut = s1035_chase_from(con)
        if cut:
            items = [i for i in items if not (i.get("kind") == "xray_missing" and str(i.get("day") or "") < cut)]
    except Exception:                                    # noqa: BLE001 -- the list as it was
        pass
    return items


_s1035_floor_before = _floor_items


def _floor_items(con, u, items):                         # noqa: F811 -- S1035: Shavez keeps every X-ray with no photo since the cut-off
    out = _s1035_floor_before(con, u, items)
    try:
        cut = s1035_chase_from(con)
        if not cut or _s757 is None:
            return out
        lab = bool(_s757._lab_ok(con, u))
        if not lab or _s757._doctor(u):
            return out
        floor = ""
        try:                                             # cold review: never below the lists' own floor for a staff login (S495)
            import aaj_floor                             # noqa: PLC0415
            floor = str(aaj_floor.floor_for(con, _require, u) or "")
        except Exception:                                # noqa: BLE001
            floor = ""
        low = max(cut, floor)
        have = {i.get("key") for i in out}
        back = [i for i in items if i.get("kind") == "xray_missing" and str(i.get("day") or "") >= low and i.get("key") not in have]
        if back:
            out = sorted(out + back, key=lambda i: (str(i.get("day") or ""), str(i.get("key") or "")))
    except Exception:                                    # noqa: BLE001 -- the list as it was
        pass
    return out
