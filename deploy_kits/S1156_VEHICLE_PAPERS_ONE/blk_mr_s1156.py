

# ================================================================ S1156 (S641, 07-Dec-2026; F-2045): his month view's vehicle-paper line reads the
# Renewals rows (veh_papers.py, the Scan App's own functions), never the dates typed on Monthly jobs. The old line ("Vehicle paper dates
# not typed" / "N vehicle papers due within 45 days" / "Paper reminders . none due") is replaced by the Renewals line(s). Fail-soft:
# the group as S1078 left it (the Renewals rows unreadable where the month is read: the old line stays), and said.
import sys as _sys1156
_g_darpan_before_s1156 = g_darpan
_RE1156 = _re1078.compile(r"^(Vehicle paper dates not typed|\d+ vehicle papers? due within 45 days|Paper reminders · )")


def g_darpan(con, env, ym, today, state, un):            # noqa: F811 -- S1156
    g = _g_darpan_before_s1156(con, env, ym, today, state, un)
    try:
        rows = list(g.get("rows") or [])
        i = next((n for n, r in enumerate(rows) if _RE1156.match(str(r.get("text") or ""))), None)
        if i is None:
            return g
        import month_jobs as MJ                                        # noqa: PLC0415
        import veh_papers as VP                                        # noqa: PLC0415
        ref = _last(ym) if state == "ended" else today
        new = [row(d, t, href=h or P["mj"], who=w) for d, t, w, h in VP.month_lines(con, ref, MJ.vehicles, MJ.PAPERS, assets=(env or {}).get("assets"))]
        rows = rows[:i] + new + rows[i + 1:]
        act = next((r for r in rows if r["dot"] == "w" and r.get("act")), None)          # as g_darpan itself chooses it, from the new rows
        return group("darpan", 3, g.get("title") or "Darpan's month jobs", g.get("href"), rows, act=act["act"] if act else None,
                     act_href=act["act_href"] if act else None, act_cls=act["act_cls"] if act else "", sub=_sub_from_rows(rows),
                     extra=dict(list_href=g.get("list_href")))
    except Exception as e:                               # noqa: BLE001
        print("S1156 vehicle papers line: %r" % (e,), file=_sys1156.stderr)
    return g
