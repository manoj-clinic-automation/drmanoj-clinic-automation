

# ==================================================================================================== S1123_FILM_ESTIMATE
# S1123 (the parent, S626, 06-Dec-2026): between two morning counts each size card on Today shows the films left WORKED OUT from the
# last count and the slips since (xray_film.s1123_estimate) -- the big number, the level bar, the days left and the spare boxes --
# with one line saying what it was worked from; when the slips ran past the box, "a new box has likely gone in"; when the worked-out
# figure says an order is due and the count does not yet, one amber line. Nothing is written; the next count is the record.
_s1123_size_card_was = _size_card


def _s1123_lines(con, size, today, e, st):
    """The card's words from the estimate e (xray_film.s1123_estimate) and the count's state st."""
    cnt = ("the count of %s" % _day_words(e["count_day"])) if e["count_day"] < today.isoformat() else "this morning&rsquo;s count"
    what = "%d film%s on the slips since" % (e["billed"], "" if e["billed"] == 1 else "s")
    if e["wasted"]:
        what += " and %d wasted" % e["wasted"]
    out = ["<p class='xp-s'>Worked out from %s (%d left) and %s.</p>" % (cnt, e["count_left"], what)]
    if e["boxes"]:
        out.append("<p class='xp-14'><b>A new box has likely gone in</b> &mdash; the slips ran past the %d films left. The next "
                   "morning count confirms it.</p>" % e["count_left"])
    if e["due"] and not st["due"]:
        out.append("<p class='xp-14 xp-neg'><b>An order may be due</b> &mdash; the next morning count confirms it.</p>")
    return "".join(out)


def _size_card(con, size, today):
    """S1123: the size card as before when nothing was billed since the last count; else its figures worked out to now."""
    h = _s1123_size_card_was(con, size, today)
    try:
        e = XF.s1123_estimate(con, size, today)
        if e is None:
            return h
        st = XF.size_state(con, size, today)
        if st["left"] is None:
            return h
        old_big = "<b class='xp-big'>%s</b> <span class='xp-m'>films left in the machine</span>" % _num(st["left"])
        new_big = "<b class='xp-big'>about %s</b> <span class='xp-m'>films left now</span>" % _num(e["est"])
        if old_big not in h:
            return h
        h = h.replace(old_big, new_big, 1)
        lv = _level(con, size, dict(st, left=float(e["est"])))
        if lv is not None:
            h = re.sub(r"<i style='width:\d+%'></i>", "<i style='width:%d%%'></i>" % lv, h, count=1)
        if e["due"] and not st["due"]:                                   # review: the chip and the bar say it too
            h = h.replace("<span class='xp-chip ok'>%sNo order needed</span>" % _svg("tick", 13, 3),
                          "<span class='xp-chip bad'>%sOrder may be due</span>" % _svg("bang", 13, 3), 1)
            h = h.replace("<div class='xp-bar'", "<div class='xp-bar bad'", 1)
        bits = []
        if e["days"] is not None:
            bits.append("About <b>%d day%s</b> left" % (int(e["days"]), "" if int(e["days"]) == 1 else "s"))
        elif st["why"] == "little":
            bits.append("Too few mornings counted to say the days left")
        elif st["why"] == "nouse":
            bits.append("No films used in the last 30 days")
        sp = e["spare"]
        if sp < 0:
            bits.append(_esc(XF.spare_words(sp, "en")))
        elif sp > 0:
            bits.append("%s spare box%s" % (_num(sp), "" if sp == 1 else "es"))
        else:
            bits.append("no spare box")
        h = re.sub(r"<p class='xp-14'>.*?</p>", "<p class='xp-14'>%s</p>" % " &middot; ".join(bits), h, count=1, flags=re.S)
        add = _s1123_lines(con, size, today, e, st)
        if h.endswith("</section>"):
            h = h[:-len("</section>")] + add + "</section>"
        return h
    except Exception as _ex_s1123:                                       # noqa: BLE001 -- the card as before, and said
        print("xray_place S1123 estimate NOT drawn: %s" % _ex_s1123, file=sys.stderr)
        return _s1123_size_card_was(con, size, today)
