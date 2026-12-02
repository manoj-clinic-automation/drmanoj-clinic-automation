

# =====================================================================================================================
# S1069_SUNDAY_PHYSIO_BOX (02-Dec-2026, the parent's session 598; S593_PHYSIO_PLAN_FINAL K2, D1220; mock-up board 7 passed
# by the owner 08:07-08:24: "Sunday's collection and slips stay on Sunday only"). Reception's register for a day D shows, on
# top, one box per physio day just before D that has no register of its own -- a Sunday, or a holiday on which Bhati wrote
# slips -- walking back from D-1 to the last day with a register (at most S1069_BACK days), from the setting
# physio_book.sunday_alone_from on (laid by this kit's installer to the next Sunday; never before it, so the history written
# into Monday stays as it is). The box writes ONLY clinic_physio_day for that day, under that day's own date (a new row, or
# the box's own row corrected; audited). It never touches the register row of either day. Bhati's slips of that day are shown
# beside it. The drawer is unchanged in practice: the box day's physio cash reaches the counter with D's money, so D's
# expected cash counts it (expected_cash_p below), exactly as when reception wrote it into D's own figure.
S1069_ALONE_KEY = "physio_book.sunday_alone_from"
S1069_BACK = 3


def _s1069_alone_from(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (S1069_ALONE_KEY,)).fetchone()
        v = str(r[0] if r and r[0] else "").strip()
    except Exception:                            # noqa: BLE001
        v = ""
    return v if _iso_ok(v) and len(v) == 10 else "9999-12-31"


def _s1069_slips(con, d):
    """Bhati's clinic slips of a day (physio_book's tables, read only): (n, cash_p, upi_p); (0, 0, 0) when there are none."""
    try:
        r = con.execute("SELECT COUNT(*), COALESCE(SUM(CASE WHEN s.mode='cash' THEN s.amount_p END),0), "
                        "COALESCE(SUM(CASE WHEN s.mode='upi' THEN s.amount_p END),0) FROM physio_session s "
                        "JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' AND s.voided_at='' AND s.day=?", (d,)).fetchone()
        return int(r[0] or 0), int(r[1] or 0), int(r[2] or 0)
    except Exception:                            # noqa: BLE001
        return 0, 0, 0


def _s1069_open(con, d):
    """Docterz holds lines of that day -> the clinic was open (physio_book's own S1066 rule)."""
    try:
        return con.execute("SELECT 1 FROM clinic_day_line WHERE business_date=? LIMIT 1", (d,)).fetchone() is not None
    except Exception:                            # noqa: BLE001
        return False


def s1069_box_days(con, d):
    """[(day, physio row or None)] -- the physio days just before d with no register of their own, oldest first."""
    if not _iso_ok(d):
        return []
    alone = _s1069_alone_from(con)
    base = dt.date(int(d[:4]), int(d[5:7]), int(d[8:10]))
    out = []
    for k in range(1, S1069_BACK + 1):
        p = (base - dt.timedelta(days=k)).isoformat()
        if register_row(con, p) is not None:
            break
        if p < alone:
            break
        ph = physio_row(con, p)
        if _s1069_open(con, p):                  # an open day (a Sunday too) not yet entered: its own page, never a box here
            break
        if (base - dt.timedelta(days=k)).weekday() == 6:
            out.append((p, ph))
            continue
        if ph is not None or _s1069_slips(con, p)[0]:
            out.append((p, ph))
    return list(reversed(out))


_s1069_expected_cash_p = expected_cash_p


def expected_cash_p(con, d):                    # noqa: F811 -- S1069: the box days' physio cash reaches the counter with d's money
    total = _s1069_expected_cash_p(con, d)
    if total is None:
        return None
    try:
        for _p, ph in s1069_box_days(con, d):
            if ph is not None:
                total += ph["cash_p"] or 0
    except Exception:                            # noqa: BLE001 -- the drawer as before
        pass
    return total


def _s1069_box_html(con, date):
    out = []
    for p, ph in s1069_box_days(con, date):
        pd = dt.date(int(p[:4]), int(p[5:7]), int(p[8:10]))
        name = ("Kal Ravivaar" if (dt.date(int(date[:4]), int(date[5:7]), int(date[8:10])) - pd).days == 1 and pd.weekday() == 6
                else ("Ravivaar" if pd.weekday() == 6 else "Chhutti ka din"))
        n, bc, bu = _s1069_slips(con, p)
        v = lambda x: "" if not x else "%d" % int(round(x / 100.0))     # noqa: E731
        line = ""
        if n:
            line = "Bhati ki is din ki slips: %d · Cash &#8377; %s · UPI &#8377; %s" % (n, _r(bc), _r(bu))
            if ph is not None:
                line += (" — <b>mil gaya &#10003;</b>" if (bc == (ph["cash_p"] or 0) and bu == (ph["upi_p"] or 0)) else " — <b>farak hai</b>")
        done = ("<p class='mut'>Likha gaya: Cash &#8377; %s · UPI &#8377; %s (%s). Galat ho to badal kar dobara save karein.</p>"
                % (_r(ph["cash_p"] or 0), _r(ph["upi_p"] or 0), _esc(ph["updated_by"] or ph["entered_by"] or ""))) if ph is not None else ""
        out.append("<div class='card noprint' style='border-color:var(--accent)'><h2>%s (%s) ka physio</h2>"
                   "<p class='mut'>Is din ki physio slips ka paisa — <b>%s ki tareekh par</b> jaata hai, aaj ke din mein nahi. Iska cash aaj ke drawer mein gina jaata hai.</p>%s"
                   "<form method='post'><input type='hidden' name='s1069_day' value='%s'>"
                   "<table class='grid entry'><thead><tr><th>Cash</th><th>UPI</th></tr></thead><tbody><tr class='boxes'>"
                   "<td><input name='s1069_cash' value='%s' inputmode='numeric' pattern='[0-9]*' autocomplete='off' class='amt'></td>"
                   "<td><input name='s1069_upi' value='%s' inputmode='numeric' pattern='[0-9]*' autocomplete='off' class='amt'></td>"
                   "</tr></tbody></table>%s<button type='submit' class='save'>%s ka physio save karo</button></form></div>" % (
                       name, pd.strftime("%a %d %b"), pd.strftime("%d %b"), done, p,
                       v(ph["cash_p"] if ph is not None else 0), v(ph["upi_p"] if ph is not None else 0),
                       ("<p class='mut'>%s</p>" % line) if line else "", name))
    return "".join(out)


_s1069_card_html = _card_html


def _card_html(con, date, u, msg):              # noqa: F811 -- S1069: the box on top; the register below exactly as before
    try:
        box = _s1069_box_html(con, date)
    except Exception:                            # noqa: BLE001 -- the register as before
        box = ""
    return box + _s1069_card_html(con, date, u, msg)


@bp.before_request
def _s1069_post():
    """The box's own POST, answered before the register's view (whose other branches would read it as a whole day)."""
    if request.method != "POST" or request.endpoint != "clinic_register.register_card" or not request.form.get("s1069_day"):
        return None
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return _shell("Register", _denied())
    date = (request.view_args or {}).get("date") or ""
    p = request.form.get("s1069_day") or ""
    if not _iso_ok(date) or len(date) != 10:
        return _shell("Register", "<div class='bad'><b>Nothing was saved.</b> Not a date.</div>")
    con = _db()
    _ensure(con)
    days = dict(s1069_box_days(con, date)) if _iso_ok(date) else {}
    if p not in days:
        return _shell("Register — %s" % _human(date), _card_html(con, date, u, "<div class='bad'><b>Nothing was saved.</b> "
                      "Yeh din yahan se nahi likha ja sakta.</div>"))
    cash, e1 = _paise(request.form.get("s1069_cash"))
    upi, e2 = _paise(request.form.get("s1069_upi"))
    if e1 or e2:
        return _shell("Register — %s" % _human(date), _card_html(con, date, u, "<div class='bad'><b>Nothing was saved.</b> %s</div>"
                      % _esc(e1 or e2)))
    who = u.get("user", "")
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    before = physio_row(con, p)
    if register_row(con, p) is not None:           # a register written for that day since the page opened: never touched from here
        return _shell("Register — %s" % _human(date), _card_html(con, date, u, "<div class='bad'><b>Nothing was saved.</b> "
                      "Us din ka register ab likha hua hai — wahin badlein.</div>"))
    con.execute("INSERT INTO clinic_physio_day (business_date, cash_p, upi_p, entered_by, entered_at, updated_by, updated_at) "
                "VALUES (?,?,?,?,?,?,?) ON CONFLICT(business_date) DO UPDATE SET cash_p=excluded.cash_p, upi_p=excluded.upi_p, "
                "updated_by=excluded.updated_by, updated_at=excluded.updated_at", (p, cash, upi, who, now, who, now))
    con.commit()
    if _audit:
        try:
            _audit(con, "clinic_physio_day", p, "update" if before is not None else "insert",
                   before=(dict(cash_p=before["cash_p"], upi_p=before["upi_p"]) if before is not None else None),
                   after=dict(cash_p=cash, upi_p=upi, via="S1069 box on %s" % date), who=who)
            con.commit()
        except Exception:                        # noqa: BLE001
            pass
    pd = dt.date(int(p[:4]), int(p[5:7]), int(p[8:10]))
    return _shell("Register — %s" % _human(date), _card_html(con, date, u, "<div class='ok'><b>Saved.</b> %s ka physio %s ki tareekh par likha gaya: "
                  "Cash &#8377; %s · UPI &#8377; %s.</div>" % (pd.strftime("%a %d %b"), pd.strftime("%d %b"), _r(cash), _r(upi))))
