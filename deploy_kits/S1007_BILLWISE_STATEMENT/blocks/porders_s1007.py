

# ---- S1007_BILLWISE_STATEMENT (30-Nov-2026, Sanjeevni session 564; the owner's 'Looks ok' 09:28 on the screens) -------------------------
#  Mounts purchase_statement's staff doors on this unit (reception marks, Darpan supervises): /finance/porders/bws, its state, its taps, the
#  printed statement; and one Hindi line at the top of the Purchase orders page when a month waits for them. A fault mounts nothing and every
#  page keeps serving as before.
_init_before_s1007 = init


def init(app, db_getter, require_fn, unit="medical"):         # noqa: F811 -- S1007
    rv = _init_before_s1007(app, db_getter, require_fn, unit=unit)
    try:
        import purchase_statement as _s1007_bws                # noqa: PLC0415
        _s1007_bws.init(app, _auth)
    except Exception as _e1007:                                # noqa: BLE001
        print("porders S1007: the bill-wise statement NOT mounted: %r" % (_e1007,), file=sys.stderr)
    return rv
# ---- S1007 end ---------------------------------------------------------------------------------------------------------------------------
