

# =====================================================================================================================
# S1071_PHYSIO_IN_RECORD (02-Dec-2026, the parent's session 598, on this file by a PLANNED line -- D646; S593_PHYSIO_PLAN_FINAL
# K3, D1220: "the data links to the patient's record"). Every physio session Bhati wrote for this clinic ID -- at the clinic and
# home visits, not voided -- joins the record as one line per day ("Physiotherapy" / "Physio -- home visit", the sessions, the
# amount, cash / UPI), in the same days list the Hub panel and the records page already draw. Read-only: physio_book's tables
# are read, nothing written. Without those tables the record is exactly as before.
ORDER["physio"] = 2.5                                     # after a procedure, before the blood report
_s1071_events = events


def s1071_sessions(con, cid):
    """[{day, amount_p, mode, kind}] of this clinic ID's physio sessions (not voided), oldest first; [] when none / no tables."""
    cid = str(cid or "").strip()
    if not cid or not all(_has(con, t) for t in ("physio_session", "physio_course", "physio_patient")):
        return []
    return _rows(con, "SELECT s.day AS day, s.amount_p AS amount_p, s.mode AS mode, c.kind AS kind FROM physio_session s "
                      "JOIN physio_course c ON c.id = s.course_id JOIN physio_patient p ON p.id = c.patient_id "
                      "WHERE UPPER(TRIM(p.clinic_id)) = UPPER(?) AND s.voided_at = '' ORDER BY s.day, s.id", (cid,))


def _s1071_lines(sess):
    """One event per (day, clinic|home)."""
    by = {}
    for s in sess:
        d = str(s["day"] or "")[:10]
        if not _d(d):
            continue
        by.setdefault((d, s["kind"]), []).append(s)
    out = []
    for (d, kind), ss in sorted(by.items()):
        n = len(ss)
        amt = sum(int(s["amount_p"] or 0) for s in ss)
        modes = []
        if kind != "home":                               # a home visit is paid on its course (physio_payment), never per visit
            for s in ss:
                w = _mode(s["mode"]) or "not paid yet"
                if w not in modes:
                    modes.append(w)
        head = "Physio — home visit" if kind == "home" else "Physiotherapy"
        text = ((" — %s" % _plural(n, "home visit" if kind == "home" else "session")) if n > 1 else "") + ((" · ₹%s" % rs(amt)) if amt else "")
        # money stays None: physio is its own money rail (clinic_register: kept out of the clinic's sums), so the page's day total
        # and the patient's money chip stay the clinic's; the amount is in the words.
        out.append((d, dict(kind="physio", icon="🤸", head=head, text=text, sub=" · ".join(modes),
                            money=None, sign="", opens=[], flag=None, ref="")))
    return out


def events(con, cid, unit="medical"):                # noqa: F811 -- S1071: the same record + the physio days
    r0 = _s1071_events(con, cid, unit)
    try:
        import copy as _copy                             # noqa: PLC0415 -- merged on a copy: an error returns the record untouched
        r = _copy.deepcopy(r0)
        sess = s1071_sessions(con, cid)
        lines = _s1071_lines(sess)
        if not lines:
            return r0
        days = r.get("days") or []
        at = {x["date"]: x for x in days}
        for d, e in lines:
            x = at.get(d)
            if x is None:
                dd = _d(d)
                x = at[d] = dict(date=d, dmy=dmy(d), dow=dd.strftime("%a") if dd else "", events=[])
                days.append(x)
            x["events"].append(e)
            x["events"].sort(key=lambda z: ORDER.get(z["kind"], 9))
        days.sort(key=lambda z: z["date"], reverse=True)
        r["days"] = days
        if days:
            r["first_seen"] = dmy(days[-1]["date"])
        r["physio_sessions"] = len(sess)
    except Exception:                                    # noqa: BLE001 -- the record as before, never a broken one
        return r0
    return r
