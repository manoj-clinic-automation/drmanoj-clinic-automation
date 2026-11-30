

# ---- S1007_BILLWISE_STATEMENT (30-Nov-2026, Sanjeevni session 564; the owner's 'Looks ok' 09:28 + his word 08:56) -----------------------
#  The staff paper check of the bill-wise statement is STEP 1 of the month: the ONE lock gate (_lock_gate) waits for it from bws.from_month
#  (purchase_statement.gate_reason; bws.gate = 0 switches the wait off). Its reason comes first. A check that cannot be read holds the lock
#  with a plain reason. The owner's taps on a mark (Accept . Ask dealer . Carry . Undo) at POST /api/bws/act, the doctor only.
_lock_gate_before_s1007 = _lock_gate


def _lock_gate(con, month, s):                                 # noqa: F811 -- S1007
    can, reasons = _lock_gate_before_s1007(con, month, s)
    try:
        import purchase_statement as _bws1007                  # noqa: PLC0415
        why = _bws1007.gate_reason(con, month)
    except Exception as e:                                     # noqa: BLE001 -- fail closed, in words
        import sys as _sys1007                                 # noqa: PLC0415
        print("purchase_app S1007: the staff paper check could not be read: %r" % (e,), file=_sys1007.stderr)
        why = "the staff paper check (step 1) could not be read"
    if why:
        reasons = [why] + list(reasons)
    return (not reasons), reasons


@bp.route("/api/bws/act", methods=["POST"])
def api_s1007_bws_act():
    u, err = _person("checker")
    if err:
        return err
    if not _is_doctor(u):
        return _refuse("This is for the doctor only.")
    con = _db()
    if con.in_transaction:                                     # the request's own bookkeeping first (as S1005's doors)
        con.commit()
    try:
        import purchase_statement as _bws1007                  # noqa: PLC0415
        ok, msg, code = _bws1007.act(con, "owner", _who(u), request.get_json(silent=True) or {})
    except Exception as e:                                     # noqa: BLE001
        if con.in_transaction:
            con.rollback()
        return jsonify(ok=False, error="failed", message=str(e)[:160]), 500
    return jsonify(ok=ok, message=msg), code
# ---- S1007 end ---------------------------------------------------------------------------------------------------------------------------
