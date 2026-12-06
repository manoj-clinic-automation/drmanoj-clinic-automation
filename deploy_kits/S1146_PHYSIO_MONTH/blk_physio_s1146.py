

# ==================================================================================================================================
# S1146_PHYSIO_MONTH (the parent, S640, 06-Dec-2026; F-2037; plan S638_MORNING_ENTRIES_PLAN s3, the owner's mock-up v6 FINAL,
# 'Okay' 19:03 IST -- built as S638's S1143, renumbered: S1143 is the Scan App's). Bhati's OWN month table, Roman Hinglish, read only:
#   /finance/physio/book/month[?ym=YYYY-MM]  a 'Mahina' tab beside Clinic / Home visit / Baaki din. Every day of the month up to today
#   (from the floor): his clinic slips (count + Rs), reception's figure of that day (clinic_physio_day, READ ONLY), the verdict the
#   day sheet and the report use (s1066_month / s1066_status / s1066_words -- one reader, never a second sum) and -- for a home-visit
#   keeper or a doctor -- that day's home visits and home money received. Red rows: Baaki, Farak, Cash / UPI alag, Date dekhiye.
#   A day opens its sheet. Below: slip numbers missing inside a day (missing_slips, the page's own reader). Month < > from the
#   floor's month to this month. Same gate as the book (maker or checker of the unit; a maker only while physio_book.on).
#   Writes nothing; no table; no setting; no other file.
# ==================================================================================================================================
S1146_KIT = "S1146_PHYSIO_MONTH"
import sys as _s1146_sys  # noqa: E402

S1146_TAB = "<a class='tab%s' href='/finance/physio/book/month'>Mahina</a>"
S1146_RED = ("baaki", "differs", "split", "shut")
S1146_SPAN = 500                                 # slip numbers inside one day walked for gaps, at most


def _s1146_ym(con, v):
    """The month asked, held between the floor's month and this month; this month when unreadable."""
    lo, hi = floor_day(con)[:7], _today().isoformat()[:7]
    v = str(v or "").strip()[:7]
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", v):
        return hi
    return min(max(v, lo), hi)


def _s1146_step(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) + k
    y, m = (y - 1, 12) if m == 0 else ((y + 1, 1) if m == 13 else (y, m))
    return "%04d-%02d" % (y, m)


def s1146_home_day(con, d):
    """Home visits written for a day, and the home money received that day (paise)."""
    v = con.execute("SELECT COUNT(*) FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                    "WHERE c.kind='home' AND s.day=? AND s.voided_at=''", (d,)).fetchone()[0]
    p = con.execute("SELECT COALESCE(SUM(p.amount_p),0) FROM physio_payment p JOIN physio_course c ON c.id=p.course_id "
                    "WHERE c.kind='home' AND p.day=? AND p.voided_at=''", (d,)).fetchone()[0]
    return v or 0, p or 0


def s1146_month_html(con, ym, show_home):
    rows, t = s1066_month(con, ym)
    lo, hi = floor_day(con)[:7], _today().isoformat()[:7]
    prv, nxt = _s1146_step(ym, -1), _s1146_step(ym, 1)
    title = dt.date.fromisoformat(ym + "-01").strftime("%B %Y")
    nav = ("<div class='navr s1146nav'>%s<b class='big'>%s</b>%s</div>" % (
        ("<a class='nv' href='/finance/physio/book/month?ym=%s' aria-label='pichhla mahina'>&lsaquo;</a>" % prv) if prv >= lo
        else "<span class='nv off'>&lsaquo;</span>",
        _esc(title),
        ("<a class='nv' href='/finance/physio/book/month?ym=%s' aria-label='agla mahina'>&rsaquo;</a>" % nxt) if nxt <= hi
        else "<span class='nv off'>&rsaquo;</span>"))
    body, hv, hp, gaps, nred = [], 0, 0, [], 0
    for di, st, own in rows:
        pill, cls = s1066_words(st)
        r = st["r"]
        mine = ("%d · %s" % (own["n"], _r(own["cash"] + own["upi"]))) if own["n"] else "—"
        if st.get("pair"):                       # a Monday judged with its Sunday: the slips the verdict compares, said so
            b = st["b"]
            mine = "%d · %s (Ravivaar %s ke saath)" % (b["n"], _r(b["cash"] + b["upi"]), dt.date.fromisoformat(st["pair"]).strftime("%d"))
        rec = _r(r["cash"] + r["upi"]) if r else "—"
        home = ""
        if show_home:
            v, p = s1146_home_day(con, di)
            hv, hp = hv + v, hp + p
            txt = (("%d" % v) if v else "") + ((" · %s mile" % _r(p)) if p else "")
            home = "<td class='r'>%s</td>" % (txt.strip(" ·") or "—")
        try:
            lohi = con.execute("SELECT MIN(s.slip_no), MAX(s.slip_no) FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                               "WHERE c.kind='clinic' AND s.day=? AND s.voided_at='' AND s.slip_no IS NOT NULL", (di,)).fetchone()
            if lohi[0] is not None and lohi[1] - lohi[0] > S1146_SPAN:
                inside = []                      # a mistyped number would make a span too long to walk; the day sheet names it
            else:
                inside, _before = missing_slips(con, di)
        except Exception:                        # noqa: BLE001 -- the table stands without the gap line
            inside = []
        gaps.extend(inside)
        bad = st["key"] in S1146_RED
        nred += 1 if bad else 0
        body.append("<tr%s><td class='d'><a href='/finance/physio/book?day=%s'>%s</a></td><td class='r'>%s</td><td class='r'>%s</td>"
                    "<td><span class='pill %s'>%s</span></td>%s</tr>" % (
                        " class='s1146bad'" if bad else "", di, dt.date.fromisoformat(di).strftime("%a %d"), mine, rec, cls,
                        _esc(pill), home))
    if not body:
        body.append("<tr><td colspan='%d' class='mut'>Is mahine abhi koi din nahi.</td></tr>" % (5 if show_home else 4))
    foot = "<tr><td>Mahina</td><td class='r'>%d · %s</td><td class='r'>%s</td><td>%d din mile · %d din dekhne hain</td>%s</tr>" % (
        t["bn"], _r(t["bp"]), _r(t["rec"]), t["ok"], nred, ("<td class='r'>%d · %s mile</td>" % (hv, _r(hp))) if show_home else "")
    head = "<tr><th>Din</th><th>Meri slips</th><th>Reception</th><th>Milaan</th>%s</tr>" % ("<th>Ghar</th>" if show_home else "")
    gl = ""
    if gaps:
        g = sorted(set(gaps))
        gl = "<p class='mut s1146gap'>Chhooti slip number (din ke beech): %s%s</p>" % (
            ", ".join(str(x) for x in g[:30]), " …" if len(g) > 30 else "")
    return ("<style>tr.s1146bad td{background:#fdecea}tr.s1146bad td a{color:#9c2a20}"
            ".s1146nav{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:8px}"
            ".s1146nav .nv{font-size:30px;text-decoration:none;padding:0 14px}.s1146nav .off{color:#b8c2c9}"
            "table.s1146 td.r{text-align:right;white-space:nowrap}table.s1146 td.d{white-space:nowrap}</style>"
            "<div class='card'>%s<p class='mut'>Aapki slips din ba din, reception ke jod ke saath. "
            "Din par tap karein — us din ki sheet khulti hai.</p>"
            "<table class='grid s1146'><thead>%s</thead><tbody>%s</tbody><tfoot>%s</tfoot></table>%s</div>" % (
                nav, head, "".join(body), foot, gl))


@bp.route("/finance/physio/book/month")
def s1146_month_page():
    u, roles, err = _gate()
    if err:
        return err
    con = _db()
    _ensure(con)
    _s1066_ensure(con)
    checker = "checker" in roles
    if not is_on(con) and not checker:
        return _shell("Physio register", "<div class='card'><h2>Physio register</h2><p class='big'>%s</p></div>" % OFF_LINE)
    co = _clinic_only(con, u, roles)
    head = _head(con, "month", checker, {}, co)
    return _shell("Physio register", head + s1146_month_html(con, _s1146_ym(con, request.args.get("ym")), not co))


_s1146_head0 = _head


def _s1146_head(con, tab, checker, a, clinic_only=False):   # S1146: the 'Mahina' tab, just before 'Baaki din'
    h = _s1146_head0(con, tab, checker, a, clinic_only)
    mark = "<a class='tab bk"
    if mark in h and "/finance/physio/book/month" not in h:
        h = h.replace(mark, (S1146_TAB % (" on" if tab == "month" else "")) + mark, 1)
    return h


_head = _s1146_head
_s1146_init = init


def init(app, db_getter, require_fn, audit_fn=None, unit="physiobook"):   # noqa: F811 -- S1146: Bhati's month table
    b = _s1146_init(app, db_getter, require_fn, audit_fn, unit)
    if "physio_book.s1146_month_page" in app.view_functions:
        print("physio_book mounted S1146", file=_s1146_sys.stderr)
    else:
        print("S1146 NOT mounted: the month door is missing", file=_s1146_sys.stderr)
    return b
