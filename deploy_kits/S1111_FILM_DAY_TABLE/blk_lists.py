

# ================================================================ S1111 (S622, 06-Dec-2026; the S620 plan K3b, mock-up board 3): each day
# line of his X-ray list says the films he wrote off that day and the machine's morning reading (or 'not counted'). Read only.
def _s1111_dayx(con, day):
    try:
        import xray_film as XF                                         # noqa: PLC0415 -- the film log beside this app
        w = sum(XF.waste_sum(con, day, day).values())
        rd, at = [], ""
        for k in XF.SIZE_KEYS:
            r = con.execute("SELECT remaining, void, saved_at FROM xf_count WHERE size=? AND day=? ORDER BY id DESC LIMIT 1",
                            (k, str(day))).fetchone()
            if r is None or r[1]:
                rd = []
                break
            rd.append(str(r[0]))
            at = str(r[2] or "")[11:16]
        m = ("machine %s at %s" % (" / ".join(rd), at)) if rd else "machine: not counted"
        return " <span class='mut' style='font-size:13px'>&middot; wasted %d &middot; %s</span>" % (w, _esc(m))
    except Exception:                                                  # noqa: BLE001 -- the day line as before
        return ""
