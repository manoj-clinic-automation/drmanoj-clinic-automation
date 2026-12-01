

# ================================================================ S1029 (S582, 01-Dec-2026; F-1879, S1025's K3 carried to the last door): a parchi with no clinic
# ID takes one at a radd (cancel / refund) only as digits, or as an ID the clinic already knows (slip_log._s1025_id_ok -- the same test as
# the parchi, blood and Report baaki forms). A parchi that already carries its ID is never stopped here (an old lettered ID can still be
# refunded). A fault in the test: the radd goes on as before.
S1029_RADD_MSG = "Clinic ID mein sirf number likhein — Docterz mein jis ID par bill bana tha."   # the radd form has no 'ID nahi hai'
_s1029_add_cancel_before = add_cancel


def add_cancel(con, who, slip_id, clinic_id, how, note="", tender="", _commit=True):   # noqa: F811 -- S1029
    msg = ""
    try:
        SL = _SL()
        typed = SL._clean_id(clinic_id)
        row = con.execute("SELECT clinic_id FROM slip WHERE id=?", (slip_id,)).fetchone() if typed else None
        if row is not None and not (row[0] or "") and not SL._s1025_id_ok(con, typed):
            msg = S1029_RADD_MSG
    except Exception:                                    # noqa: BLE001
        msg = ""
    if msg:
        raise AdjustError(msg)
    return _s1029_add_cancel_before(con, who, slip_id, clinic_id, how, note=note, tender=tender, _commit=_commit)
