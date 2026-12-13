

# ============================================================================================== S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS
# S1260 (Scan App S684, 13-Dec-2026, the owner's word 12:35 IST). Three things, re-bound here as every block above:
#  1 NUMBERED: Remaining = the numbers still unused in the books entered -- the book in use from today's number, the books above it,
#    and a SPARE book numbered below the one in use (stk_print.state 'spare'; its used numbers read from the slip book). A book marked
#    'used' (finished, entered for the record) never counts. A books line under each item. A print entered below the number in use
#    is a spare by itself; the form can also say so.
#  2 the Lab (NK) has a monthly set like the others (the old 'no fixed set' box goes; its shelf is still counted monthly).
#  3 a set can be issued for several months at once (1-6): each month its own issue lines and its own row, voided one month at a time.
S1260 = "S1260"
S1260_ON = False
SETS_S1215 = tuple(x for x in SETS_S1215 if x[0] != "lab") + (("lab", "Lab (NK)"),)
SET_WORD_S1215 = dict(SETS_S1215)
MONTHS_S1260 = (1, 2, 3, 4, 6)
PRINT_STATES_S1260 = ("", "spare", "used")
_s1260_ensure_old = ensure


def ensure(db):                                                       # noqa: F811  (S1260: re-bound -- the old ensure, then stk_print.state)
    _s1260_ensure_old(db)
    try:
        cols = [r[1] for r in db.execute("PRAGMA table_info(stk_print)").fetchall()]
        if cols and "state" not in cols:
            db.execute("ALTER TABLE stk_print ADD COLUMN state TEXT NOT NULL DEFAULT ''")
            db.commit()
    except sqlite3.OperationalError as ex:
        if "duplicate column" not in str(ex).lower():
            raise


def _s1260_has_state(db):
    try:
        return "state" in [r[1] for r in db.execute("PRAGMA table_info(stk_print)").fetchall()]
    except sqlite3.Error:
        return False


def s1260_used_in(series, a, b):
    """How many slip numbers of [a, b] the slip book has used (the parent's finance.db, read only); None when it cannot be read."""
    c = _s1214_fin()
    if c is None:
        return None
    try:
        return int(c.execute("SELECT COUNT(DISTINCT slip_no) FROM slip WHERE series=? AND slip_no BETWEEN ? AND ?", (series, a, b)).fetchone()[0] or 0)
    except sqlite3.Error:
        return None
    finally:
        c.close()


def s1260_books(db, num):
    """Each numbered row gets 'books' (the books still holding unused numbers) and, where today's number is known, a true Remaining."""
    has = _s1260_has_state(db)
    prints = _s1214_rows(db, "SELECT * FROM stk_print WHERE voided_at='' ORDER BY from_no, id")
    meta = s1214_meta(db)
    for r in num:
        pr = [p for p in prints if p["item_id"] == r["id"]]
        if not pr:
            continue
        series = SLIP_SRC_S1214.get(_s1214_kind(meta, r["id"])[2])
        now, rem, ok, parts = r.get("now"), 0, r.get("now") is not None, []
        for p in pr:
            st = ((p["state"] if has else "") or "")
            a, b = int(p["from_no"]), int(p["to_no"])
            size = b - a + 1
            if st == "used":
                continue
            left, word = None, ""
            if st == "spare":
                word = "spare, below the one in use"
                if now is not None:
                    u = s1260_used_in(series, a, b) if series else None
                    if u is None:
                        ok = False
                    else:
                        left = max(0, size - u)
            elif now is not None:
                if b <= now:
                    continue
                if a <= now:
                    left, word = b - now, "in use"
                else:
                    left = size
            if left is not None:
                rem += left
            tail = [x for x in (word, ("%s left" % _grp(left)) if (left is not None and word) else "") if x]
            parts.append(({"in use": 0, "": 1}.get(word, 2), a, "%d–%d" % (a, b) + ((" (" + ", ".join(tail) + ")") if tail else "")))
        r["books"] = " · ".join(x[2] for x in sorted(parts))                # the book in use, the stock above it, then a spare
        if ok:
            r["rem"] = rem
            r["lasts"] = (rem / r["used"]) if r.get("used") else None
            r["is_low"] = r.get("low") is not None and rem <= r["low"]
    return num


_s1260_model_old = s1214_model


def s1214_model(db):                                                  # noqa: F811  (S1260: re-bound -- the books and the true Remaining)
    m = _s1260_model_old(db)
    try:
        s1260_books(db, m.get("num") or [])
    except Exception as ex:                                          # noqa: BLE001
        print("stationery S1260: the books line failed (%r) -- the old Remaining is shown" % ex, file=sys.stderr)
    return m


def _s1260_cut(t, pairs, what):
    for a, b in pairs:
        if t.count(a) != 1:
            raise ValueError("%s: %r found %d times" % (what, a[:50], t.count(a)))
        t = t.replace(a, b, 1)
    return t


def _s1260_top_tpl(t):
    return _s1260_cut(t, (
        ("Remaining = the last printed number less the number in use today (read from the slip book / the lab's booking). No counting.",
         "Remaining = the numbers still unused in the books entered: the book in use (from today's number), the books above it, and a spare "
         "book numbered below it (its used numbers read from the slip book). A finished book entered for the record does not count. No counting."),
        ('{% for r in m.num %}<tr{% if not r.lab %} class=nl{% endif %} data-item="{{r.id}}"><td>{{r.name}}</td>',
         '{% for r in m.num %}<tr{% if not r.lab %} class=nl{% endif %} data-item="{{r.id}}"><td>{{r.name}}'
         '{% if r.books %}<div class=grey style="font-size:12px" data-books>{{r.books}}</div>{% endif %}</td>'),
        ('<button class="btn small">Save the print</button>',
         '<label>This book<select name=state><option value="">new (or found by its number)</option><option value="spare">a spare, numbered below '
         'the one in use</option><option value="used">already finished (for the record)</option></select></label>'
         '<button class="btn small">Save the print</button>')), "S1214_TOP_TPL")


def _s1260_sets_tpl(t):
    i, j = t.find("<div class=box id=s1215lab>"), t.find("\n</div>\n<section class=box")
    if t.count("<div class=box id=s1215lab>") != 1 or t.count("\n</div>\n<section class=box") != 1 or not 0 <= i < j:
        raise ValueError("SETS_TPL: the Lab box")
    t = t[:i] + t[j:]
    return _s1260_cut(t, (
        ("Reception, Sanjeevni and the X-ray room get a fixed set every month", "Reception, Sanjeevni, the X-ray room and the Lab (NK) get a fixed set every month"),
        ("The Lab (NK, main) has no set: ad hoc issues, and its shelf is counted monthly.",
         "A set can be issued for several months at once: each month is kept apart and can be voided on its own. The Lab's shelf is still counted monthly."),
        ("{{v.month}} · {{('issued ' ~ s.issued) if s.issued else 'not issued'}}</span>",
         "{{v.month}} · {{('issued ' ~ s.issued) if s.issued else 'not issued'}}{% if s.ahead %} · ahead to {{s.ahead[-1].word}}{% endif %}</span>"),
        ('<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">{% if s.issued %}',
         '{% if s.ahead %}<div class=s1260ahead style="font-size:13px;color:#2b6e4f;margin:0 0 6px">Issued ahead: {% for a in s.ahead %}{{a.word}} ({{a.day}})'
         '{% if owner %}<button class=x formaction="{{url_for(\'s1215_unissue\')}}" name=sid value="{{a.id}}" title="void this month\'s issue">×</button>{% endif %}'
         '{{\', \' if not loop.last}}{% endfor %}</div>{% endif %}'
         '<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">{% if s.issued %}'),
        ("\n{% else %}<button class=go{% if not s.lines %} disabled{% endif %}>Issue {{v.month}}'s set</button>{% endif %}</div>",
         "{% endif %}{% if s.next_ym %}<label style=\"margin:0;font-size:13px\">for <select name=months style=\"height:36px\">{% for k in v.months %}"
         "<option value=\"{{k}}\">{{k}} month{{'s' if k > 1}}</option>{% endfor %}</select></label>"
         "<input type=hidden name=start value=\"{{s.next_ym}}\"><button class=go{% if not s.lines %} disabled{% endif %}>Issue {{s.next_word}}'s set{% if s.issued %} (ahead){% endif %}</button>{% endif %}</div>")),
        "SETS_TPL_S1215")


try:
    S1214_TOP_TPL = _s1260_top_tpl(S1214_TOP_TPL)
    SETS_TPL_S1215 = _s1260_sets_tpl(SETS_TPL_S1215)
    S1260_TPL_OK = True
except (ValueError, NameError) as _ex1260:
    S1260_TPL_OK = False
    print("stationery S1260: a template could not be cut (%s) -- the pages are served as before" % _ex1260, file=sys.stderr)


def _ym_add_s1260(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) - 1 + k
    return "%04d-%02d" % (y + m // 12, m % 12 + 1)


_s1260_sets_old = s1215_sets


def s1215_sets(db, ym=None):                                         # noqa: F811  (S1260: re-bound -- months ahead, the next month to issue)
    ym = ym or _ym()
    v = _s1260_sets_old(db, ym)
    rows = _s1214_rows(db, "SELECT * FROM stk_set_issue WHERE ym>? AND voided_at='' ORDER BY ym, id", (ym,))
    for s in v["sets"]:
        done = {r["ym"]: r for r in rows if r["place"] == s["key"]}
        s["ahead"] = [{"id": done[k]["id"], "ym": k, "word": _ym_word(k), "day": _dmy(done[k]["day"])} for k in sorted(done)]
        nxt = ym if not s["issued"] else ""
        if not nxt:
            for i in range(1, 13):
                k = _ym_add_s1260(ym, i)
                if k not in done:
                    nxt = k
                    break
        s["next_ym"], s["next_word"] = nxt, (_ym_word(nxt) if nxt else "")
    v["months"] = MONTHS_S1260
    return v


def s1260_issue_post():
    """One tap: the section's set for 1-6 months from the first month not yet issued -- each month its own issue lines and its own
    stk_set_issue row, ONE transaction, all or none. A month already issued in the range refuses the whole tap."""
    db = AR.get_db()
    if not may_issue(db):
        return OFF_LINE, 403
    place = (request.form.get("place") or "").strip()
    if place not in SET_WORD_S1215:
        abort(400)
    try:
        n = int(request.form.get("months") or 1)
    except ValueError:
        n = 1
    n = n if n in MONTHS_S1260 else 1
    s = [x for x in s1215_sets(db)["sets"] if x["key"] == place][0]
    if not s["next_ym"]:
        flash("%s's set is issued for the next twelve months already. Nothing was issued." % SET_WORD_S1215[place])
        return _s1215_back()
    want = (request.form.get("start") or "").strip() or _ym()          # no month on the tap (an older page): this month only, as before
    if want and want != s["next_ym"]:                              # a second tap on a page that showed an earlier month
        flash("%s's set was already issued for %s. Nothing was issued again." % (SET_WORD_S1215[place], _ym_word(want) if re.fullmatch(r"\d{4}-\d{2}", want) else want[:10]))
        return _s1215_back()
    yms = [_ym_add_s1260(s["next_ym"], i) for i in range(n)]
    taken = [k for k in yms if db.execute("SELECT 1 FROM stk_set_issue WHERE place=? AND ym=? AND voided_at=''", (place, k)).fetchone()]
    if taken:
        flash("%s's set is already issued for %s. Nothing was issued." % (SET_WORD_S1215[place], ", ".join(_ym_word(k) for k in taken)))
        return _s1215_back()
    extra, bad = {}, []
    for k, val in request.form.items():
        if k.startswith("x") and k[1:].isdigit() and str(val).strip():
            q = _num(val)
            if q is None or q < 0:
                bad.append(val)
            else:
                extra[int(k[1:])] = q
    if bad or (extra and place != "dth"):
        flash("“%s” is not a number. Nothing was issued." % str((bad or ["?"])[0])[:20])
        return _s1215_back()
    live = [l for l in s["lines"] if l["active"]]
    if not live:
        flash("%s's set has no item to issue." % SET_WORD_S1215[place])
        return _s1215_back()
    first = []
    try:
        for j, k in enumerate(yms):
            ids = []
            for l in live:
                q = l["qty"] + (extra.get(l["item_id"], 0) if j == 0 else 0)
                if q <= 0:
                    continue
                it, qq, _b = issue(db, l["item_id"], q, place)
                ids.append(db.execute("SELECT MAX(id) FROM stationery_move").fetchone()[0])
                if j == 0:
                    first.append((it, qq))
            db.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES(?,?,?,?,?,?)",
                       (place, k, _today().isoformat(), json.dumps(ids), _who(), _now()))
            _audit(db, "stationery_set_issued", {"place": place, "ym": k, "moves": ids, "s1260_months": n})
        db.commit()
    except (ValueError, sqlite3.Error) as e:
        db.rollback()
        flash("%s Nothing was issued." % (str(e) if isinstance(e, ValueError) else "The database refused."))
        return _s1215_back()
    words = ", ".join(_ym_word(k) for k in yms)
    flash("Issued — %s's set for %s: %s%s." % (SET_WORD_S1215[place], words, ", ".join("%s %s %s" % (it["name"], _plain(q), it["unit"] or "") for it, q in first),
                                              " (each month)" if n > 1 else ""))
    return _s1215_back()


_s1260_print_old = s1214_print_post


def s1214_print_post():                                               # noqa: F811  (S1260: re-bound -- the old Save, then the book's state)
    db = AR.get_db()
    top = db.execute("SELECT COALESCE(MAX(id), 0) FROM stk_print").fetchone()[0]
    out = _s1260_print_old()
    try:
        row = db.execute("SELECT * FROM stk_print WHERE id>? ORDER BY id DESC LIMIT 1", (top,)).fetchone()
        if row is not None and _s1260_has_state(db):
            st = (request.form.get("state") or "").strip()
            st = st if st in PRINT_STATES_S1260 else ""
            if not st:
                ser = SLIP_SRC_S1214.get(_s1214_kind(s1214_meta(db), row["item_id"])[2])
                now = s1214_slips(_today()).get(ser, (None, None))[0] if ser else None
                if now is not None and row["to_no"] < now:
                    st = "spare"
            if st:
                db.execute("UPDATE stk_print SET state=? WHERE id=?", (st, row["id"]))
                db.commit()
    except sqlite3.Error as ex:
        print("stationery S1260: the book's state was not kept (%r)" % ex, file=sys.stderr)
    return out


_s1260_init_old = init


def init(ar):                                                         # noqa: F811  (S1260: re-bound -- the whole mount, then two posts re-pointed)
    global S1260_ON
    v = _s1260_init_old(ar)
    vf = ar.app.view_functions
    if "s1215_issue" in vf and "s1214_print" in vf:
        vf["s1215_issue"] = ar.checker_required(s1260_issue_post)
        vf["s1214_print"] = ar.owner_required(s1214_print_post)
        S1260_ON = True
    else:
        print("stationery S1260: the sets or print route is not mounted -- left as before", file=sys.stderr)
    return v
