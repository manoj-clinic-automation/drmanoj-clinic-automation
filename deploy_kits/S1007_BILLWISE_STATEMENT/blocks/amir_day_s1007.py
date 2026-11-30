

# ---- S1007_BILLWISE_STATEMENT (30-Nov-2026, Sanjeevni session 564) -------------------------------------------------------------------------
#  "Bill-wise milaan: Marg mein theek karein" on his card: every mark reception made against the paper that is a Marg entry (amount, bill
#  number, date, dealer, a bill in the file not in Marg). Proved only by his own next bill-wise export; 'Marg sahi hai, kaagaz alag hai'
#  sends it to the owner (POST /finance/amir/bws/act, Amir's logins only). Fail-soft: his day never waits on it.
_state_before_s1007 = state


def state(cx, day, who="", step=None, owner=False):           # noqa: F811 -- S1007
    S = _state_before_s1007(cx, day, who, step, owner)
    S.s1007 = []
    try:
        import purchase_statement as _bws1007                  # noqa: PLC0415
        S.s1007 = _bws1007.amir_lines(cx)
    except Exception as e:                                     # noqa: BLE001
        print("amir_day S1007: the bill-wise marks could not be read: %s" % str(e)[:200], file=sys.stderr)
    if S.s1007:
        _derive(S)
    return S


_card_rows_before_s1007 = _card_rows


def _card_rows(S):                                            # noqa: F811 -- S1007
    rows = _card_rows_before_s1007(S)
    fx = getattr(S, "s1007", None) or []
    if not fx:
        return rows
    try:
        import purchase_statement as _bws1007                  # noqa: PLC0415
        mine = any(f.get("amir_said") != "marg_right" for f in fx)          # a line waiting on the owner is not his to tick
        add = ("s1007", _bws1007.amir_card(fx), "bill-wise marks: %d" % len(fx), mine)
    except Exception:                                          # noqa: BLE001
        return rows
    at = None
    for i, r in enumerate(rows):
        if r[0] == "s738":
            at = i + 1
    if at is None:
        at = 0
        for i, r in enumerate(rows):
            if r[0] in ("stage", "sunday", "fixes", "scans"):
                at = i + 1
    return rows[:at] + [add] + rows[at:]


@bp.route("/finance/amir/bws/act", methods=["POST"])
def s1007_bws_act():
    from flask import redirect                                 # noqa: PLC0415
    u, err = _require(*_roles, unit=_unit)
    if err:
        return _denied()
    cx = _db()
    try:
        import purchase_statement as _bws1007                  # noqa: PLC0415
        login = str((u or {}).get("user") or "").lower()
        if login not in _bws1007.logins(cx, "bws.amir_logins"):
            return _denied()
        mid = request.form.get("mark_id") or ""
        m = cx.execute("SELECT month FROM bws_mark WHERE id=?", (int(mid) if str(mid).isdigit() else -1,)).fetchone()
        if m is not None:
            if cx.in_transaction:                              # the request's own bookkeeping first (as S1005's doors)
                cx.commit()
            _bws1007.act(cx, "amir", _who(u), dict(month=m[0], mark_id=mid, action=request.form.get("action") or ""))
    except Exception as e:                                     # noqa: BLE001
        if cx.in_transaction:
            cx.rollback()
        print("amir_day S1007 act: %r" % (e,), file=sys.stderr)
    back = "/finance/amir"
    try:
        from urllib.parse import urlparse                      # noqa: PLC0415 -- only back to one of his own pages
        pth = urlparse(request.referrer or "").path or ""
        if re.match(r"^/finance/amir(/[A-Za-z0-9/_-]*)?$", pth):
            back = pth
    except Exception:                                          # noqa: BLE001
        pass
    return redirect(back + "#bws", code=303)
# ---- S1007 end ---------------------------------------------------------------------------------------------------------------------------
