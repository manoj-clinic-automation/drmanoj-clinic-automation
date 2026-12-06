

# ==================================================================================================== S1123_FILM_ESTIMATE
# S1123 (the parent, S626, 06-Dec-2026; his words 11:41-12:12): "8x10 new box was fitted yesterday ... how to update now, and how to
# update new box, and system needs to flag, suggest a new box and update stock accordingly"; "use this header" (the pharmacy's
# order header, as the medicine orders carry it).
#   1. s1123_estimate(): between two morning counts, the films left WORKED OUT from the last count minus the films on the slips (and
#      his wasted films) since that morning; when the slips run past the box, a new box is taken as fitted (one per box's films) and
#      the spare boxes go down by as many. Read only -- the count stays the record; the next count confirms or corrects it.
#   2. /finance/slips/film/owner/countadd -- HIS login only: a morning nobody counted (a past day with no count at all) gets its
#      figures, with the same checks as a correction (a higher figure needs the new-box tick or a note). Append-only (xf_save kind
#      'add' + xf_count rows), audited. The 'Correct a morning count' card gains the button 'Add as a missing morning'.


def s1123_estimate(con, size, today):
    """None when there is no count, or nothing billed or wasted since the last counted morning. Else {count_day, count_left, billed,
    wasted, used, est, boxes, spare, avg, days, due} -- est = films left now, worked out; boxes = new boxes taken as fitted."""
    rs = readings(con, size, today)
    if not rs:
        return None
    last = rs[-1]
    d0, d1 = str(last["day"]), today.isoformat()
    if d0 > d1:
        return None
    billed = int(slip_films(con, d0, d1).get(size) or 0)
    wasted = sum(int(v.get(size) or 0) for v in waste_by_day(con, d0, d1).values())
    used = billed + wasted
    if used <= 0:
        return None
    pb = int(_num_setting(con, "box.films"))
    left = int(last["left"])
    est, boxes = left - used, 0
    while est < 0 and boxes < 5 and pb > 0:
        est += pb
        boxes += 1
    st = size_state(con, size, today)
    spare = float(st["spare"]) - boxes
    avg = st["avg"]
    days = (est / avg) if (avg is not None and avg > 0) else None
    due = bool(avg is not None and avg > 0 and est < avg * st["nd"] and spare <= 0)
    return dict(count_day=d0, count_left=left, billed=billed, wasted=wasted, used=used, est=max(0, est), boxes=boxes, spare=spare,
                avg=avg, days=days, due=due, pb=pb)


def _s1123_next(con, size, day):
    """The first morning after `day` with a reading not voided: (day, films left, already a box load) or None."""
    prev = last_before(con, size, day)
    seen = set()
    for d, left, void in con.execute("SELECT day, remaining, void FROM xf_count WHERE size=? AND day>? ORDER BY day, id DESC",
                                     (size, str(day))).fetchall():
        if d in seen:
            continue
        seen.add(d)
        if void:
            continue
        return d, int(left), bool(prev is not None and int(left) > prev)
    return None


@bp.route(BASE + "/owner/countadd", methods=["POST"])
def owner_countadd():
    """S1123: his figures for a morning nobody counted -- a past day with no count at all. A day that has one: refused ('exists',
    use the correction). Today: refused ('today', the morning count page takes it). The figures pass _figures as his own (a higher
    figure than the count before needs the new-box tick or a note). Append-only; audited; every figure after it is worked out again."""
    u = _owner()
    if u is None:
        return _denied()
    con = _db()
    _ensure(con)
    day = (request.form.get("day") or "").strip()
    try:                                                                 # review M: a real date only (2026-11-31 never)
        if not DAY_RE.match(day) or dt.date.fromisoformat(day).isoformat() != day:
            return redirect(BASE + "/log?msg=bad")
    except ValueError:
        return redirect(BASE + "/log?msg=bad")
    if day >= _today().isoformat():
        return redirect(BASE + "/log?msg=s1123today")
    if day < str(setting(con, "count.from")):                            # review: before the morning counts began
        return redirect(BASE + "/log?msg=s1123early")
    rd = [day_reading(con, k, day) for k in SIZE_KEYS]
    if any(r is not None and r[1] for r in rd):                          # review: a voided morning -- un-void puts it back
        return redirect(BASE + "/log?msg=s1123void")
    if any(r is not None for r in rd):
        return redirect(BASE + "/log?msg=s1123exists")
    got, msg, _what = _figures(con, True, day, request.form)
    if msg:
        return redirect(BASE + "/log?msg=" + msg)
    vals, note = got
    if not note:                                                         # review: a figure below the next count (no load
        for k in SIZE_KEYS:                                              # there now) would make one -- a note says it is so
            nx = _s1123_next(con, k, day)
            if nx is not None and vals[k] < nx[1] and not nx[2]:
                return redirect(BASE + "/log?msg=s1123next")
    at, who = _stamp(), _who(u)
    sid = con.execute("INSERT INTO xf_save (day, saved_at, saved_by, kind, note) VALUES (?,?,?,'add',?)", (day, at, who, note)).lastrowid
    for k in SIZE_KEYS:
        con.execute("INSERT INTO xf_count (save_id, day, size, remaining, saved_at, saved_by) VALUES (?,?,?,?,?,?)",
                    (sid, day, k, vals[k], at, who))
    con.commit()
    _audit_safe(con, "xf_save", sid, "count_add", "none", dict(day=day, left=vals, note=note), who)
    return _owner_post("count")


_s1123_msg_was = _msg


def _msg(lang):
    """S1123: the two refusals of 'Add as a missing morning', then every message as before."""
    m = request.args.get("msg") or ""
    mine = {"s1123exists": ("Us din ki ginti pehle se hai.", "That day already has a count -- use Save correction for it."),
            "s1123today": ("Aaj ki ginti subah ki ginti wale page par.", "Today's count goes on the morning count page -- add only a "
                                                                          "past morning nobody counted."),
            "s1123early": ("Ginti shuru hone se pehle ka din.", "That day is before the morning counts began."),
            "s1123void": ("Us din ki ginti void hai.", "That morning's count is voided -- tap Un-void to put its figures back."),
            "s1123next": ("Agle din ki ginti se kam.", "That figure is below the next morning's count, so it would read as a new box "
                                                       "fitted. Check it -- or add a note if a box really went in.")}
    if m in mine:
        return "<div class='bad'>%s</div>" % (mine[m][0] if lang == "hi" else mine[m][1])
    return _s1123_msg_was(lang)


_S1123_BTN_AFTER = "<button class='mini' name='op' value='edit' type='submit'>Save correction</button>"
_S1123_BTN = ("<button class='mini' formaction='%s/owner/countadd' name='op' value='add' type='submit'>Add as a missing morning"
              "</button>" % BASE)
_S1123_TIP_OLD = "<p class='mut'>The old figure is kept; a voided morning joins the next count; un-void puts it back.</p>"
_S1123_TIP_NEW = ("<p class='mut'>The old figure is kept; a voided morning joins the next count; un-void puts it back. A morning nobody "
                  "counted: type its figures and tap Add as a missing morning.</p>")
_s1123_log_page_was = log_page


def log_page():
    """S1123: the film log as before; on his page the correction card gains 'Add as a missing morning', and an added morning reads
    'added' in Morning counts saved. Any fault: the page as before."""
    resp = _s1123_log_page_was()
    if not isinstance(resp, str):
        return resp
    try:
        u, lang, own = _user()
        if not own or lang != "en" or _S1123_BTN_AFTER not in resp:
            return resp
        out = resp.replace(_S1123_BTN_AFTER, _S1123_BTN_AFTER + _S1123_BTN, 1).replace(_S1123_TIP_OLD, _S1123_TIP_NEW, 1)
        out = re.sub(r"(<li>[^<]*?) — add: ", r"\1 — added (a missing morning): ", out)
        return out
    except Exception as _ex_s1123:                                       # noqa: BLE001 -- the page as before, and said
        print("xray_film S1123 log card NOT drawn: %s" % _ex_s1123, file=sys.stderr)
        return resp
