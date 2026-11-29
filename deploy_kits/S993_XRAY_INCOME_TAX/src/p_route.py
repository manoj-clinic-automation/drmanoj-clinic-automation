# ============================================================================================ the route
@bp.route(BASE)
def page():
    today = XF._today()
    if not _owner():
        body = "<div class='card'><h2>Not permitted</h2><p>This page is Dr Manoj's alone.</p></div>"
        return Response(XF._shell("X-rays", body, "en"), status=403, mimetype="text/html")
    tab = (request.args.get("tab") or "today").strip().lower()
    if tab not in TAB_KEYS:
        tab = "today"
    if tab == "today":
        return page_today(today)
    if tab == "costs":
        msg = (request.args.get("msg") or "").strip().lower()
        return page_costs(today, request.args.get("fy"), msg if msg in ("saved", "bad", "same") else "")
    if tab == "film":
        html, code = _inner(XF.log_page)
        if html is None:
            return code
        out = _framed(html, "film", today)
        return Response(out, status=code, mimetype="text/html") if out else _cannot("film", today, "The film log", XF.BASE + "/log")
    if tab == "list":
        CL = _mod("clinic_lists")
        if CL is None:
            return _cannot("list", today, "The X-ray list", "/finance/slips/lists/xray")
        html, code = _inner(CL.page, "xray")
        if html is None:
            return code
        out = _framed(html, "list", today)
        return Response(out, status=code, mimetype="text/html") if out else _cannot("list", today, "The X-ray list",
                                                                                  "/finance/slips/lists/xray")
    OS = _mod("owner_sheets")
    if OS is None:
        return _cannot("prices", today, "Procedures & prices", "/finance/clinic/sheets?kind=xray")
    html, code = _inner(OS.page)
    if html is None:
        return code
    out = _framed(html, "prices", today, base=SHEETS)
    return Response(out, status=code, mimetype="text/html") if out else _cannot("prices", today, "Procedures & prices",
                                                                                "/finance/clinic/sheets?kind=xray")


_MON_IN = {m.lower(): i + 1 for i, m in enumerate(MON)}
_MON_IN.update({m.lower(): i + 1 for i, m in enumerate(MONTHS)})
_FIG_RE = re.compile(r"^\d{1,9}(\.\d{1,2})?$")
_BOX = {"staff_month": "Staff, whole clinic", "power_month": "Electricity and generator", "clean_month": "Cleaning and maintenance",
        "other_month": "Other (your estimate)", "fund_price": "Next machine price", "envelope_each": "Envelope, per X-ray",
        "interest_pct": "Interest a year", "fund_due": "Next machine due", "tax_deemed_pct": "Income taxed as profit",
        "tax_slab_pct": "Your tax slab", "tax_cess_pct": "Health and education cess"}


def _fig_in(s, top=None):
    """A typed figure -> its stored text ('' for an empty box), or None when it is not a plain number (commas, 'Rs' and spaces
    are fine)."""
    s = re.sub(r"(?i)^(rs\.?|₹)", "", str(s or "").strip()).replace(",", "").replace(" ", "").rstrip("%")
    if s == "":
        return ""
    if not _FIG_RE.match(s):
        return None
    v = float(s)
    if top is not None and v > top:
        return None
    return ("%d" % v) if v == int(v) else ("%.2f" % v).rstrip("0").rstrip(".")


def _ym_in(s):
    """'Jul 2023', 'July 2023', '2023-07', '07/2023', '7-2023' -> '2023-07'; '' for an empty box; None when not a month."""
    s = str(s or "").strip()
    if s == "":
        return ""
    m = re.match(r"^([A-Za-z]{3,9})\.?[\s,/-]*(\d{4})$", s)
    w = m.group(1).lower() if m else ""
    hit = [i + 1 for i, nm in enumerate(MONTHS) if m and len(w) >= 3 and nm.lower().startswith(w)]
    if m and len(hit) == 1:
        mo, y = hit[0], int(m.group(2))
    else:
        m = re.match(r"^(\d{4})[-/.](\d{1,2})$", s) or None
        if m:
            y, mo = int(m.group(1)), int(m.group(2))
        else:
            m = re.match(r"^(\d{1,2})[-/.](\d{4})$", s)
            if not m:
                return None
            mo, y = int(m.group(1)), int(m.group(2))
    if not (1 <= mo <= 12 and 2000 <= y <= 2100):
        return None
    return "%04d-%02d" % (y, mo)


def _bad_settings(box="", msg="bad"):
    """A refused save: the page drawn again with what he typed and the box named (nothing written)."""
    return page_costs(XF._today(), None, msg, posted=request.form, badbox=box)


@bp.route(BASE + "/costs/settings", methods=["POST"])
def costs_settings_post():
    """S992: his X-ray running costs saved (manoj only; every other login 403). Each changed key is written with who and when, and
    audited old -> new. A figure not understood saves nothing and says so."""
    from flask import redirect                                         # noqa: PLC0415
    if not _owner():
        body = "<div class='card'><h2>Not permitted</h2><p>This page is Dr Manoj's alone.</p></div>"
        return Response(XF._shell("X-rays", body, "en"), status=403, mimetype="text/html")
    u, _lang, _own = XF._user()
    who = str(u.get("user") or OWNER)
    f = request.form
    new = {}
    # a box the form does not carry (a page opened before an install) leaves its setting as it is (S993 cold review)
    for k in ("staff_month", "power_month", "clean_month", "other_month", "fund_price"):
        if k not in f:
            continue
        v = _fig_in(f.get(k), 10 ** 9)
        if v is None:
            return _bad_settings(_BOX[k])
        new[k] = v
    for k, top in (("envelope_each", 10 ** 5), ("interest_pct", 30)):
        if k not in f:
            continue
        v = _fig_in(f.get(k), top)
        if v is None:
            return _bad_settings(_BOX[k])
        new[k] = v
    if "fund_due" in f:
        v = _ym_in(f.get("fund_due"))
        if v is None:
            return _bad_settings(_BOX["fund_due"])
        new["fund_due"] = v
    for k, top in (("tax_deemed_pct", 100), ("tax_slab_pct", 50), ("tax_cess_pct", 10)):
        if k not in f:
            continue
        v = _fig_in(f.get(k), top)
        if v is None:
            return _bad_settings(_BOX[k])
        new[k] = v
    names, prices, boughts, years = (f.getlist("cap_name"), f.getlist("cap_price"), f.getlist("cap_bought"), f.getlist("cap_years"))
    if not (len(names) == len(prices) == len(boughts) == len(years)) or len(names) > MAX_CAPITAL + 1:
        return _bad_settings("the bought-once list")
    caps = []
    for nm, pr, bo, yr in zip(names, prices, boughts, years):
        nm = re.sub(r"[\x00-\x1f<>]", "", str(nm or "")).strip()[:40]
        if nm == "" and str(pr or "").strip() == "":
            continue                                                   # an empty row, or an item taken off
        p, b = _fig_in(pr, 10 ** 9), _ym_in(bo)
        y = str(yr or "").strip()
        if not nm or not p or b in (None, "") or not re.match(r"^\d{1,2}$", y) or not (1 <= int(y) <= 30) or float(p) <= 0:
            return _bad_settings("the item %s" % (nm or "with no name"))
        caps.append([nm, float(p) if "." in p else int(p), b, int(y)])
    if len(caps) > MAX_CAPITAL:
        return _bad_settings("the bought-once list (at most %d items)" % MAX_CAPITAL)
    if "cap_name" in f:                                                # a form without the list leaves the list as it is
        new["capital"] = json.dumps(caps, ensure_ascii=False)
    con = XF._db()
    try:
        ensure_cost(con)
        old = {r[0]: r[1] for r in con.execute("SELECT key, value_text FROM xray_cost_setting")}
        ff = old.get("fund_from") or ""
        if new.get("fund_due") and _YM_RE.match(ff) and _ym_n(new["fund_due"]) <= _ym_n(ff):
            return _bad_settings("Next machine due (after %s)" % _mw(ff))   # the next machine is due after the fund begins
        at = XF._stamp()
        changed = 0
        for k, v in new.items():
            o = old.get(k)
            if k == "capital":
                try:
                    same = json.loads(o or "[]") == json.loads(v)
                except ValueError:
                    same = False
            else:
                same = (o or "") == v
            if same:
                continue
            cur = con.execute("UPDATE xray_cost_setting SET value_text=?, set_by=?, set_at=? WHERE key=?", (v, who, at, k))
            if cur.rowcount == 0:
                con.execute("INSERT INTO xray_cost_setting (key, value_text, set_by, set_at) VALUES (?,?,?,?)", (k, v, who, at))
            con.execute("INSERT INTO xray_cost_audit (key, old_text, new_text, who, at) VALUES (?,?,?,?,?)", (k, o, v, who, at))
            changed += 1
        if not changed:
            con.execute("INSERT INTO xray_cost_audit (key, old_text, new_text, who, at) VALUES ('(saved, nothing changed)',NULL,NULL,?,?)",
                        (who, at))
        con.commit()
    except sqlite3.Error:
        try:
            con.rollback()
        except sqlite3.Error:
            pass
        return _bad_settings(msg="busy")
    return redirect(BASE + "?tab=costs&msg=%s#my-costs" % ("saved" if changed else "same"))


@bp.route(BASE + "/api/healthz")
def healthz():
    from flask import jsonify                                          # noqa: PLC0415
    return jsonify(ok=True, kit="S993", version=VERSION, income_costs=True, costing=True, income_tax=True, costs_feed=SCANAPP_FY, tabs=list(TAB_KEYS),
                   owner_only=True, film_log=XF is not None, clinic_lists=_mod("clinic_lists") is not None,
                   owner_sheets=_mod("owner_sheets") is not None)


