

# ================================================================ S1111 (S622, 06-Dec-2026; the S620 plan K3, his rulings 08:33 IST and
# his OK 08:43 on mock-up v1.1): THE FILM LOG -- a day-by-day table of both sizes, his wastage, a count is the morning's opening.
#  K3e  late_count is never true: every count saved on day D is D's opening figure, whatever the clock; spans run count day to count
#       day; 'check' only for a span with a box load across more than CHECK_GAP_DAYS uncounted working mornings.
#  K3c  NEW xf_waste (rows never deleted; a void is marked, audited): films he writes off -- his login only. Every gap is net of it
#       (spans), so the log, the machine check, the month card and every reader of log_spans see used - billed - wasted.
#  K3a  daily(): one row per day of the month, both sizes, from the slips; the machine reading on counted mornings; the gap on the
#       row of the morning a span starts. Drawn at the top of Film & stock for his login; the S981 table folds below it as
#       'Machine check -- count to count'. The Excel's first sheet is the same table.
#  K3f  'Morning counts saved': a double tap is one line; the study-size pointer reads 'Prices & films per X-ray'.
# Nothing above is edited; every change is a new definition below, read by the code above through its own global names.
S1111_VERSION = "S1111-FILM-DAY-1.0"
WASTE_WHY = (("repeat", "repeat exposure"), ("jam", "printer jam"), ("blank", "blank / fogged"), ("other", "other"))
WASTE_WHY_LABEL = dict(WASTE_WHY)
WASTE_MAX = 50                                                      # films in one wastage line
_S1111_SCHEMA = """
CREATE TABLE IF NOT EXISTS xf_waste (id INTEGER PRIMARY KEY, day TEXT NOT NULL, size TEXT NOT NULL CHECK (size IN ('8x10','11x14')),
  films INTEGER NOT NULL CHECK (films > 0), why TEXT NOT NULL DEFAULT 'other', saved_at TEXT NOT NULL, saved_by TEXT NOT NULL,
  void INTEGER NOT NULL DEFAULT 0, void_at TEXT NOT NULL DEFAULT '', void_by TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS xf_waste_day ON xf_waste (day);
"""
TABLES = TABLES + ("xf_waste",)
_s1111_ensure_was = ensure


def ensure(con):
    """S1111: the xf_* tables as before, and xf_waste."""
    _s1111_ensure_was(con)
    con.executescript(_S1111_SCHEMA)
    con.commit()


def _s1111_zero():
    return {k: 0 for k in SIZE_KEYS}


def waste_by_day(con, d0, d1):
    """{day: {size: films}} of the lines not voided, d0..d1. No table yet (a copy made before S1111): {}."""
    out = {}
    try:
        rows = con.execute("SELECT day, size, SUM(films) FROM xf_waste WHERE void=0 AND day>=? AND day<=? GROUP BY day, size",
                           (str(d0), str(d1))).fetchall()
    except sqlite3.Error:
        return out
    for r in rows:
        if r[1] in SIZE_KEYS:
            out.setdefault(r[0], _s1111_zero())[r[1]] = int(r[2] or 0)
    return out


def waste_sum(con, d0, d1, wb=None):
    """{size: films} wasted d0..d1 (from wb when given, read once by the caller)."""
    wb = waste_by_day(con, d0, d1) if wb is None else wb
    t = _s1111_zero()
    for d, v in wb.items():
        if str(d0) <= d <= str(d1):
            for k in SIZE_KEYS:
                t[k] += int(v.get(k) or 0)
    return t


def waste_lines(con, d0, d1, voided=False):
    try:
        return list(con.execute("SELECT * FROM xf_waste WHERE day>=? AND day<=?%s ORDER BY day DESC, id DESC"
                                % ("" if voided else " AND void=0"), (str(d0), str(d1))))
    except sqlite3.Error:
        return []


def late_count(con, day):
    """S1111 (K3e, his ruling 08:33 IST 06-Dec-2026): a count is the morning's opening, whatever the clock -- never late."""
    return False


_s1111_spans_was = spans


def spans(con, upto):
    """S1111: the spans as before, each carrying the films he wrote off inside it (waste{size}); gap = used - billed - wasted."""
    sp, ds = _s1111_spans_was(con, upto)
    wb = waste_by_day(con, "2000-01-01", str(upto))
    for x in sp:
        w = waste_sum(con, x["p"], x["end"], wb)
        x["waste"] = w
        x["gap"] = {k: x["gap"][k] - w[k] for k in SIZE_KEYS}
    return sp, ds


def _s1111_uncounted(p, q, dset):
    """Working mornings (not Sunday) strictly between two counted mornings that were not counted."""
    a, b = _d(p), _d(q)
    return sum(1 for i in range(1, (b - a).days)
               if (a + dt.timedelta(days=i)).weekday() != 6 and (a + dt.timedelta(days=i)).isoformat() not in dset)


def log_spans(con, upto):
    """S1111 (K3e): spans run count day to count day -- no late join, nothing held back; 'check' only for a span with a box load
    across more than CHECK_GAP_DAYS uncounted working mornings (two boxes could have gone in)."""
    sp, ds = spans(con, upto)
    dset = set(ds)
    for x in sp:
        x["late"] = x["pending"] = False
        x["check"] = any(x["load"].values()) and _s1111_uncounted(x["p"], x["q"], dset) > CHECK_GAP_DAYS
    return sp, ds


def s1111_gapdays(con, ym, today):
    """Spans that START in the month (K3d) with a gap left after his wastage."""
    sp, _ds = log_spans(con, today)
    return sum(1 for s in sp if s["p"][:7] == ym and any(s["gap"][k] != 0 for k in SIZE_KEYS))


_s1111_gapw_was = _gapw


def _gapw(s, lang):
    """S1111: the gap words as before; the films he wrote off named beside them -- staff are told, never asked."""
    out = _s1111_gapw_was(s, lang)
    try:
        w = sum(int(v or 0) for v in (s.get("waste") or {}).values())
    except Exception:                                                  # noqa: BLE001
        w = 0
    if w:
        out += " <span class='sm'>· %s</span>" % (("kharab film %d (Dr Manoj ne likha)" % w) if lang == "hi"
                                                  else ("%s wasted (yours)" % films_w(w)))
    return out


_s1111_s981_was = _s981_daily


def _s981_daily(con, today, ym, lang):
    """S1111: the S981 table as before; in English folded, named 'Machine check -- count to count', its difference net of wastage."""
    h = _s1111_s981_was(con, today, ym, lang)
    if lang == "hi":
        return h.replace("parchi se zyada film lagi.", "parchi se zyada film lagi. Dr Manoj ki likhi kharab film Farq mein se ghata di "
                         "gayi hai.", 1)
    h = h.replace("Difference (used − billed)", "Difference (used − billed − wasted)").replace(
        "Difference = films used minus films billed, the log's own gap", "Difference = films used minus films billed minus the films you "
        "wrote off, the log's own gap")
    return ("<details class='card' id='xf-check'><summary><b>Machine check — count to count</b> <span class='sm'>opening · billed · "
            "expected · actual · used · difference, one table per size — the proof behind the daily table</span></summary>%s</details>" % h)


def _s1111_billed(con, d0, d1):
    """{day: {size or '': films}} on the X-ray slips, d0..d1 (slip_lines, the film log's own rule)."""
    out = {}
    for e in slip_lines(con, d0, d1, paid=False):
        t = out.setdefault(e["day"], dict(_s1111_zero(), **{"": 0}))
        t[e["size"] if e["size"] in SIZE_KEYS else ""] += int(e["films"] or 0)
    return out


def daily(con, ym, today):
    """K3a: the month's rows, newest first, every day from the 1st to today. Each: billed{size,''} . waste{size} . why[] . reading
    {size: films left} on a counted morning (both sizes) . who/at . kind: 'span' (a span starts this morning: s, its gap) . 'wait'
    (the newest count, or after it: waits for the next count) . 'in' (inside a span that started earlier this month) . 'prev' (inside a
    span that started in an earlier month: counted with it) . 'none' (before any count). And the month's foot."""
    first, last = month_days(ym)
    end = min(last, today)
    sp, ds = log_spans(con, today)
    dset = set(ds)
    by_p = {s["p"]: s for s in sp}
    inside = {}
    for s in sp:
        d = _d(s["p"]) + dt.timedelta(days=1)
        while d <= _d(s["end"]):
            inside[d.isoformat()] = s
            d += dt.timedelta(days=1)
    rd = {k: {r["day"]: r for r in readings(con, k, today)} for k in SIZE_KEYS}
    bl = _s1111_billed(con, first, end) if end >= first else {}
    wb = waste_by_day(con, first, end)
    why = {}
    for r in waste_lines(con, first, end):
        why.setdefault(r["day"], []).append("%s %d %s" % (SIZE_LABEL.get(r["size"], r["size"]), int(r["films"]), WASTE_WHY_LABEL.get(r["why"], r["why"])))
    rows = []
    d = end
    while d >= first:
        k = d.isoformat()
        b = bl.get(k) or dict(_s1111_zero(), **{"": 0})
        rdg = {z: rd[z][k]["left"] for z in SIZE_KEYS if k in rd[z]}
        w0 = [rd[z][k] for z in SIZE_KEYS if k in rd[z]]
        e = dict(day=k, billed=b, waste=wb.get(k) or _s1111_zero(), why=why.get(k, []), reading=rdg or None,
                 who=name_of(w0[0]["by"]) if w0 else "", at=str(w0[0]["at"] or "")[11:16] if w0 else "", s=None)
        if k in by_p:
            e.update(kind="span", s=by_p[k])
        elif ds and k >= ds[-1]:
            e["kind"] = "wait"
        elif k in inside:
            e.update(kind="in" if inside[k]["p"] >= first.isoformat() else "prev", s=inside[k])
        else:
            e["kind"] = "none"
        rows.append(e)
        d -= dt.timedelta(days=1)
    tb = dict(_s1111_zero(), **{"": 0})
    tw = _s1111_zero()
    for e in rows:
        for z in tb:
            tb[z] += int(e["billed"].get(z) or 0)
        for z in SIZE_KEYS:
            tw[z] += int(e["waste"].get(z) or 0)
    c0 = max(first, _d(setting(con, "count.from")))
    work = [x for x in (c0 + dt.timedelta(days=i) for i in range(max(0, (end - c0).days + 1)))
            if x.weekday() != 6 and (x < today or x.isoformat() in dset)]
    gaps = [s for s in sp if s["p"][:7] == ym and any(s["gap"][z] != 0 for z in SIZE_KEYS)]
    pb = int(_num_setting(con, "box.films"))
    bought = _s1111_zero()
    for r in con.execute("SELECT size, boxes FROM xf_purchase WHERE gone_at='' AND held=0 AND bill_day>=? AND bill_day<=?",
                         (first.isoformat(), last.isoformat())):
        if r[0] in SIZE_KEYS:
            bought[r[0]] += int(round((float(r[1]) if r[1] is not None else 1.0) * pb))
    return dict(rows=rows, billed=tb, waste=tw, counted=sum(1 for x in work if x.isoformat() in dset), working=len(work),
                gaps=gaps, bought=bought, ym=ym)


def _s1111_sizes(v, fmt="%d"):
    return " · ".join("%s %s" % (SIZE_LABEL[k], fmt % v[k]) for k in SIZE_KEYS)


def _s1111_gapcell(s):
    """'8×10 0 · 11×14 +1 (02→03-Dec: used 9 − billed 8 − wasted 1 · used 1 − billed 0)'."""
    g, parts, ex = s["gap"], [], []
    for k in SIZE_KEYS:
        v = int(g[k])
        parts.append("%s <b%s>%s</b>" % (SIZE_LABEL[k], " class='gapc'" if v else "", ("%+d" % v) if v else "0"))
        w = int((s.get("waste") or {}).get(k) or 0)
        ex.append("used %d − billed %d%s" % (int(s["machine"][k]), int(s["slips"][k]), (" − wasted %d" % w) if w else ""))
    return "%s <span class='sm'>(%s→%s: %s)</span>%s" % (" · ".join(parts), dm(s["p"]), dm(s["q"]), " · ".join(ex),
                                                       (" <span class='gapc'>· check: several mornings uncounted — may be off by a box</span>"
                                                        if s.get("check") else ""))


def s1111_daily_html(con, ym, today):
    D = daily(con, ym, today)
    th = ("Day", "8×10 billed", "11×14 billed", "8×10 wasted", "11×14 wasted", "Machine reading (films left)",
          "Gap when a count closes (used − billed − wasted)")
    body = []
    for e in D["rows"]:
        b, w = e["billed"], e["waste"]
        extra = (" <span class='sm'>· %s with no size</span>" % films_w(b[""])) if b.get("") else ""
        if e["reading"]:
            rdc = "%s%s" % (" · ".join("%s %d" % (SIZE_LABEL[z], e["reading"][z]) for z in SIZE_KEYS if z in e["reading"]),
                            (" · %s %s" % (_esc(e["who"]), _esc(e["at"]))) if e["who"] else "")
        else:
            rdc = "<span class='sm'>not counted</span>"
        if e["kind"] == "span":
            gc = _s1111_gapcell(e["s"])
        elif e["kind"] == "wait":
            gc = "<span class='sm'>waits for the next count</span>"
        elif e["kind"] == "in":
            gc = "<span class='sm'>in the count from %s</span>" % _esc(ddm(e["s"]["p"]))
        elif e["kind"] == "prev":
            gc = "<span class='sm'>%s → %s counted with %s</span>" % (dm(e["s"]["p"]), dm(e["s"]["end"]), mname(e["s"]["p"][:7]).split()[0])
        else:
            gc = "<span class='sm'>no count yet</span>"
        wc = []
        for z in SIZE_KEYS:
            if w[z]:
                ws = [x for x in e["why"] if x.startswith(SIZE_LABEL[z] + " ")]
                wc.append("<td class='r'><b>%d</b> <span class='sm'>%s</span></td>" % (w[z], _esc("; ".join(x.split(" ", 2)[2] for x in ws))))
            else:
                wc.append("<td class='r'>—</td>")
        gp = e["kind"] == "span" and any(e["s"]["gap"][z] != 0 for z in SIZE_KEYS)
        body.append("<tr%s><td>%s%s</td><td class='r'>%d</td><td class='r'>%d</td>%s<td>%s</td><td>%s</td></tr>" % (
            " class='gp'" if gp else "", _esc(ddm(e["day"])), extra, b["8x10"], b["11x14"], "".join(wc), rdc, gc))
    gw = ", ".join("%s %s" % (dm(s["p"]), "/".join(SIZE_LABEL[z] for z in SIZE_KEYS if s["gap"][z] != 0)) for s in D["gaps"])
    tb = sum(D["bought"].values())
    body.append("<tr style='font-weight:700;background:#f7f9fb'><td>%s so far</td><td class='r'>%d</td><td class='r'>%d</td>"
                "<td class='r'>%d</td><td class='r'>%d</td><td><span class='sm'>counted %d of %d working mornings</span></td>"
                "<td><span class='sm'>days with a gap %d%s · films bought %s</span></td></tr>" % (
                    _esc(mname(ym).split()[0]), D["billed"]["8x10"], D["billed"]["11x14"], D["waste"]["8x10"], D["waste"]["11x14"],
                    D["counted"], D["working"], len(D["gaps"]), (" (%s)" % _esc(gw)) if gw else "",
                    (_s1111_sizes(D["bought"]) if tb else "0")))
    return ("<div class='card' id='xf-daily'><h3>Daily film consumption — both sizes, every day</h3><p class='mut'>Films on the X-ray "
            "slips, by size · your wastage beside it · the machine's reading on the mornings it was counted.</p>"
            "<table class='grid'><thead><tr>%s</tr></thead><tbody>%s</tbody></table><p class='mut'>Sundays and days with no X-ray "
            "show 0. The row of the morning a count opens carries that span's gap, worked out at the next count; a gap your "
            "wastage explains is not a gap.</p></div>" % ("".join("<th>%s</th>" % h for h in th), "".join(body)))


def s1111_waste_card(con, today):
    """His wastage form and the lines written (this month and the last), each voidable by two taps."""
    lo = setting(con, "list.from")
    d0 = (today.replace(day=1) - dt.timedelta(days=1)).replace(day=1)
    rows = waste_lines(con, max(d0.isoformat(), lo), today.isoformat(), voided=True)
    li = []
    for r in rows:
        if r["void"]:
            act = "<span class='sm'>voided %s</span>" % _esc(when(r["void_at"]))
        else:
            act = ("<details class='bx' style='display:inline-block'><summary class='mini'>Void</summary><form class='inl' method='post' "
                   "action='%s/owner/waste'><input type='hidden' name='op' value='void'><input type='hidden' name='id' value='%d'>"
                   "<button class='mini' type='submit'>Yes, void this line</button></form></details>" % (BASE, int(r["id"])))
        li.append("<tr%s><td>%s</td><td>%s</td><td>%s</td><td class='r'>%d</td><td>%s</td><td>%s</td></tr>" % (
            " class='off'" if r["void"] else "", _esc(when(r["saved_at"])), _esc(ddm(r["day"])), SIZE_LABEL.get(r["size"], r["size"]),
            int(r["films"]), _esc(WASTE_WHY_LABEL.get(r["why"], r["why"])), act))
    opts = "".join("<option value='%s'>%s</option>" % (k, v) for k, v in WASTE_WHY)
    return ("<div class='card' id='xf-waste'><h3>Wasted films — yours only</h3><p class='mut'>A spoilt or repeated film, written by "
            "you. Staff see the gap net of it, with “kharab film n (Dr Manoj ne likha)”; nobody is asked for a reason.</p>"
            "<form class='row' method='post' action='%s/owner/waste'><input type='hidden' name='op' value='add'>"
            "<label class='ld'>Day <input type='date' name='day' value='%s' min='%s' max='%s'></label>"
            "<label class='ld'>Size <select name='size'>%s</select></label>"
            "<label class='ld'>Films <input class='tx sm2' name='films' value='1' inputmode='numeric'></label>"
            "<label class='ld'>Why <select name='why'>%s</select></label>"
            "<button class='mini' type='submit'>Save wastage</button></form>"
            "<table class='grid'><thead><tr><th>Written</th><th>Day</th><th>Size</th><th>Films</th><th>Why</th><th></th></tr></thead>"
            "<tbody>%s</tbody></table></div>" % (
                BASE, today.isoformat(), _esc(lo), today.isoformat(),
                "".join("<option value='%s'>%s</option>" % (k, SIZE_LABEL[k]) for k in SIZE_KEYS), opts,
                "".join(li) or "<tr><td colspan='6'>None written yet.</td></tr>"))


@bp.route(BASE + "/owner/waste", methods=["POST"])
def owner_waste():
    """S1111: he writes off films (op add) or voids a line (op void) -- his login only; audited; nothing deleted."""
    u = _owner()
    if u is None:
        return _denied()
    con = _db()
    _ensure(con)
    op = request.form.get("op") or ""
    at, who = _stamp(), _who(u)
    if op == "add":
        day = (request.form.get("day") or "").strip()
        size = request.form.get("size") or ""
        films = (request.form.get("films") or "").strip()
        why = request.form.get("why") or ""
        if (not DAY_RE.match(day) or day > _today().isoformat() or day < setting(con, "list.from") or size not in SIZE_KEYS
                or not CNT_RE.match(films) or not 1 <= int(films) <= WASTE_MAX or why not in WASTE_WHY_LABEL):
            return redirect(BASE + "/log?msg=bad")
        try:                                                             # a double tap within a minute writes one line
            near = (_now() - dt.timedelta(seconds=60)).strftime("%Y-%m-%d %H:%M:%S")
            if con.execute("SELECT 1 FROM xf_waste WHERE day=? AND size=? AND films=? AND why=? AND saved_by=? AND void=0 AND saved_at>=?",
                           (day, size, int(films), why, who, near)).fetchone():
                return _owner_post("waste")
        except sqlite3.Error:
            pass
        rid = con.execute("INSERT INTO xf_waste (day, size, films, why, saved_at, saved_by) VALUES (?,?,?,?,?,?)",
                          (day, size, int(films), why, at, who)).lastrowid
        con.commit()
        _audit_safe(con, "xf_waste", rid, "waste_add", "none", {"day": day, "size": size, "films": int(films), "why": why}, who)
    elif op == "void":
        rid = (request.form.get("id") or "").strip()
        r = con.execute("SELECT * FROM xf_waste WHERE id=?", (int(rid),)).fetchone() if (rid.isdecimal() and rid.isascii()) else None
        if r is None or r["void"]:
            return redirect(BASE + "/log?msg=bad")
        con.execute("UPDATE xf_waste SET void=1, void_at=?, void_by=? WHERE id=? AND void=0", (at, who, int(rid)))
        con.commit()
        _audit_safe(con, "xf_waste", int(rid), "waste_void", {"day": r["day"], "size": r["size"], "films": r["films"], "why": r["why"]},
                    "void", who)
    else:
        return redirect(BASE + "/log?msg=bad")
    return _owner_post("waste")


def _s1111_saves_html(con):
    """K3f: 'Morning counts saved' -- a save repeated within a minute with the same figures (a double tap) is one line."""
    out, last = [], None
    for h in con.execute("SELECT * FROM xf_save ORDER BY id DESC LIMIT 60"):
        cs = {r[0]: r[1] for r in con.execute("SELECT size, remaining FROM xf_count WHERE save_id=?", (h["id"],))}
        key = (h["day"], h["kind"], h["saved_by"], tuple(cs.get(k) for k in SIZE_KEYS), h["note"])
        try:
            near = last is not None and key == last["key"] and abs((dt.datetime.fromisoformat(last["at"]) -
                                                                     dt.datetime.fromisoformat(h["saved_at"])).total_seconds()) <= 60
        except ValueError:
            near = False
        if near:
            last["n"] += 1
            last["at"] = h["saved_at"]
            continue
        if len(out) >= 12:
            break
        last = dict(key=key, h=h, cs=cs, n=1, at=h["saved_at"])
        out.append(last)
    li = ["<li>%s — %s: %s · %s, %s%s%s</li>" % (
        dm(x["h"]["day"]), {"count": "count", "edit": "corrected", "void": "voided", "unvoid": "un-voided"}.get(x["h"]["kind"], x["h"]["kind"]),
        " · ".join("%s %s left" % (SIZE_LABEL[k], x["cs"].get(k, "—")) for k in SIZE_KEYS), name_of(x["h"]["saved_by"]),
        when(x["h"]["saved_at"]), (" · note: " + _esc(x["h"]["note"])) if x["h"]["note"] else "",
        (" <span class='sm'>(saved %d times within a minute)</span>" % x["n"]) if x["n"] > 1 else "") for x in out]
    return "<div class='card'><h3>MORNING COUNTS SAVED</h3><ul class='hist'>%s</ul></div>" % ("".join(li) or "<li>none yet</li>")


_S1111_PTR_OLD = ("<div class='card'><h3>FILM SIZE AND FILMS PER STUDY</h3><p class='mut'>Set on your X-rays &amp; procedures page "
                  "&mdash; tap an X-ray there. <a href='/finance/clinic/sheets?kind=xray'>Open it</a></p></div>")
_S1111_PTR_NEW = ("<div class='card'><h3>FILM SIZE AND FILMS PER STUDY</h3><p class='mut'>Set under X-rays › Prices &amp; films per "
                  "X-ray &mdash; tap an X-ray there. <a href='/finance/slips/xray?tab=prices&amp;kind=xray'>Open it</a></p></div>")
_s1111_log_page_was = log_page


def log_page():
    """S1111: the film log as before; for his login the daily table and his wastage open the page, the S981 table folded below
    (by _s981_daily), the saves one line each, the pointer renamed. Any fault: the page as before."""
    resp = _s1111_log_page_was()
    if not isinstance(resp, str):
        return resp
    try:
        u, lang, own = _user()
        if not own or lang != "en":
            return resp
        con = _db()
        today = _today()
        ym = _month_arg(con, today)
        if ym is None:
            return resp
        add = s1111_daily_html(con, ym, today) + s1111_waste_card(con, today)
        i = resp.find("<div class='two'>")
        if i < 0:
            return resp
        out = resp[:i] + add + resp[i:]
        a = out.find("<div class='card'><h3>MORNING COUNTS SAVED</h3>")
        b = out.find("</ul></div>", a) if a >= 0 else -1
        if a >= 0 and b >= 0:
            out = out[:a] + _s1111_saves_html(con) + out[b + len("</ul></div>"):]
        out = out.replace(_S1111_PTR_OLD, _S1111_PTR_NEW)
        out = out.replace("Days with a gap: <b>%d</b>" % month_log(con, ym, today)["gapdays"],          # the card counts spans by
                          "Days with a gap: <b>%d</b>" % s1111_gapdays(con, ym, today), 1)              # the day they start (K3d)
        if (request.args.get("what") or "") == "waste":
            out = out.replace("<tr><td>Change</td><td><b>saved</b></td></tr>", "<tr><td>Wasted films</td><td><b>saved</b></td></tr>", 1)
        return out
    except Exception as _ex_s1111:                                       # noqa: BLE001 -- the page as before, and said
        print("xray_film S1111 daily table NOT drawn: %s" % _ex_s1111, file=sys.stderr)
        return resp


_s1111_xlsx_was = _xlsx


def _xlsx(sheets):
    """S1111: the Excel of the film log opens on the daily table (a sheet put first by log_xlsx's view); every other Excel as before."""
    extra = getattr(g, "s1111_sheet", None)
    if extra:
        g.s1111_sheet = None
        sheets = [extra] + list(sheets)
    return _s1111_xlsx_was(sheets)


def _s1111_sheet(con, ym, today):
    D = daily(con, ym, today)
    rows = []
    for e in reversed(D["rows"]):
        r = e["reading"] or {}
        s = e["s"] if e["kind"] == "span" else None
        note = {"wait": "waits for the next count", "none": "no count yet"}.get(e["kind"], "")
        if e["kind"] == "in":
            note = "in the count from %s" % e["s"]["p"]
        elif e["kind"] == "prev":
            note = "%s to %s counted with %s" % (e["s"]["p"], e["s"]["end"], mname(e["s"]["p"][:7]).split()[0])
        elif s is not None:
            note = "%s to %s" % (s["p"], s["q"])
        rows.append([e["day"], e["billed"]["8x10"], e["billed"]["11x14"], e["waste"]["8x10"], e["waste"]["11x14"],
                     _num(r.get("8x10")), _num(r.get("11x14")), _num(s["gap"]["8x10"] if s else None), _num(s["gap"]["11x14"] if s else None),
                     "; ".join(e["why"]), note])
    rows.append(["%s so far" % mname(ym).split()[0], D["billed"]["8x10"], D["billed"]["11x14"], D["waste"]["8x10"], D["waste"]["11x14"],
                 "", "", "", "", "counted %d of %d working mornings" % (D["counted"], D["working"]), "days with a gap %d" % len(D["gaps"])])
    return ("Daily films", "X-ray films day by day — %s" % mname(ym),
            ["Day", "8x10 billed", "11x14 billed", "8x10 wasted", "11x14 wasted", "8x10 left (morning)", "11x14 left (morning)",
             "8x10 gap", "11x14 gap", "Wasted why", "Span"], rows, [12, 11, 11, 11, 11, 14, 14, 10, 10, 30, 30])


def _s1111_xlsx_view(was):
    def log_xlsx_s1111():
        try:
            u, _lang, own = _user()
            if u is not None and own:                                    # the daily sheet (his wastage) is his alone
                con = _db()
                _ensure(con)
                today = _today()
                ym = _month_arg(con, today)
                if ym is not None:
                    g.s1111_sheet = _s1111_sheet(con, ym, today)
        except Exception as _ex_s1111:                                   # noqa: BLE001 -- the Excel as before
            g.s1111_sheet = None
            print("xray_film S1111 Excel sheet NOT made: %s" % _ex_s1111, file=sys.stderr)
        return was()
    return log_xlsx_s1111


_s1111_init_was = init


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount only; touches no database (F-303). S1111: the film log's own init, then its Excel view opens on the daily table."""
    out = _s1111_init_was(app, db_getter, require_fn, audit_fn, unit)
    try:
        was = app.view_functions["xray_film.log_xlsx"]
        app.view_functions["xray_film.log_xlsx"] = _s1111_xlsx_view(was)
        print("xray_film mounted S1111", file=sys.stderr)
    except Exception as _ex_s1111:                                       # noqa: BLE001
        print("xray_film S1111 NOT mounted: %s" % _ex_s1111, file=sys.stderr)
    return out
