

# ==================================================================================================== S1128_FILM_ADD_SAFE
# S1128 (the parent, S626, 06-Dec-2026, his words 12:37-12:50): (1) his film log's 'Correct a morning count' form -- the Enter key no
# longer sends 'Save correction' (a missing morning typed and Entered was refused 'no count on that day'); the refusal names 'Add
# as a missing morning'. (2) the morning count page (staff, and his): when the films on the slips since the last count ran past the
# films left (s1123_estimate takes a new box as fitted), that size's card says so in one amber line with the worked-out figure, and
# the new-box tick is set already. Staff still type what the machine shows; the tick can be cleared. Nothing is written by itself.
# (3) his wastage reasons gain 'first film of a new box' (his word 13:02: the printer uses the first film of every new box).
WASTE_WHY = (("newbox", "first film of a new box"),) + tuple(x for x in WASTE_WHY if x[0] != "newbox")   # his word 13:02: the printer
WASTE_WHY_LABEL = dict(WASTE_WHY)                                       # uses the first film of every new box
_S1128_FORM = "<form class='row' method='post' action='%s/owner/count'>" % BASE
_S1128_FORM_NEW = ("<form class='row' method='post' action='%s/owner/count' onkeydown=\"if(event.key==='Enter'&amp;&amp;"
                   "event.target.tagName==='INPUT'){event.preventDefault();}\">" % BASE)
_s1128_log_page_was = log_page


def log_page():
    """S1128: the film log as before; on his page the correction form ignores the Enter key (a button must be tapped)."""
    resp = _s1128_log_page_was()
    if not isinstance(resp, str):
        return resp
    try:
        u, lang, own = _user()
        if not own or _S1128_FORM not in resp:
            return resp
        return resp.replace(_S1128_FORM, _S1128_FORM_NEW, 1)
    except Exception as _ex_s1128:                                      # noqa: BLE001 -- the page as before, and said
        print("xray_film S1128 log NOT drawn: %s" % _ex_s1128, file=sys.stderr)
        return resp


_s1128_msg_was = _msg


def _msg(lang):
    """S1128: 'no count on that day' names the Add button on his page; every other message as before."""
    if (request.args.get("msg") or "") == "nocount" and lang != "hi":
        return ("<div class='bad'>There is no count on that day to correct -- for a morning nobody counted, type its figures and tap "
                "Add as a missing morning; a voided morning comes back with Un-void that day.</div>")
    return _s1128_msg_was(lang)


def s1128_hints(con, today):
    """{size: estimate} for the sizes whose slips since the last count ran past the films left (a box taken as fitted), when
    today has no count yet. Read only."""
    if counted_today(con, today):
        return {}
    out = {}
    for k in SIZE_KEYS:
        e = s1123_estimate(con, k, today)
        if e and e["boxes"] >= 1:
            out[k] = e
    return out


_s1128_subah_was = subah


def subah():
    """S1128: the morning count page as before; a size whose slips ran past the box carries one amber line and the new-box tick set."""
    resp = _s1128_subah_was()
    if not isinstance(resp, str):
        return resp
    orig = resp
    try:
        if (request.args.get("msg") or "") in ("boxlow", "sure", "risen", "tick", "risenote"):
            return resp                                                  # review M: a refusal page stays exactly as S980 drew it
        u, lang, own = _user()
        if u is None:
            return resp
        con = _db()
        hints = s1128_hints(con, _today())
        if not hints:
            return resp
        hi = lang == "hi"
        for k, e in hints.items():
            head = "<b class='sz'>%s film</b></div><p class='mut'>" % SIZE_LABEL[k]
            i = resp.find(head)
            if i < 0:
                continue
            j = resp.find("</p>", i + len(head))
            if j < 0:
                continue
            wz = ((" + %d kharab" if hi else " + %d wasted") % e["wasted"]) if e["wasted"] else ""
            t = (("Parchi ke hisaab se naya box lag chuka hai (%d bachi thi, %d film parchi par%s). Lagbhag <b>%d</b> film bachi honi "
                  "chahiye — machine par jo dikhe wahi likhiye.") if hi else
                 ("By the slips a new box has gone in (%d were left, %d films on the slips since%s). About <b>%d</b> films should be "
                  "left — type what the machine shows.")) % (e["count_left"], e["billed"], wz, e["est"])
            resp = resp[:j + 4] + "<div class='warn'>%s</div>" % t + resp[j + 4:]
            tick = "name='newbox_%s' value='1' form='cf'>" % k
            resp = resp.replace(tick, "name='newbox_%s' value='1' form='cf' checked>" % k, 1)
        return resp
    except Exception as _ex_s1128b:                                     # noqa: BLE001 -- the page as before, and said
        print("xray_film S1128 subah NOT drawn: %s" % _ex_s1128b, file=sys.stderr)
        return orig


_s1128_init_was = init


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount only; touches no database (F-303). S1128: the earlier inits, then the morning count page and the film log's own address
    serve their wrapped views (the X-rays page's Film & stock tab already calls log_page by name)."""
    out = _s1128_init_was(app, db_getter, require_fn, audit_fn, unit)
    try:
        app.view_functions["xray_film.subah"] = subah
        app.view_functions["xray_film.log_page"] = log_page
        print("xray_film mounted S1128", file=sys.stderr)
    except Exception as _ex_s1128c:                                      # noqa: BLE001
        print("xray_film S1128 NOT mounted: %s" % _ex_s1128c, file=sys.stderr)
    return out
