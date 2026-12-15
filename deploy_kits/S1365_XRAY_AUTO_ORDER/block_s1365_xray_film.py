


# ==================================================================================================== S1365_XRAY_AUTO_ORDER
# Built by the Scan App chat (S711, 15-Dec-2026; a PLANNED line on the board), the owner's 'Build' 12:07 IST on the X-ray mock-up v5:
# film orders made and sent by themselves (xray_order.py, beside this file). One guarded mount after every earlier init; absent or
# failing, every page here serves exactly as before. Nothing above is changed.
_s1365_init_was = init


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):                # noqa: F811 -- S1365: then the automatic film order
    out = _s1365_init_was(app, db_getter, require_fn, audit_fn, unit)
    try:
        import xray_order                                                          # noqa: PLC0415
        xray_order.init(app, sys.modules[__name__])
    except Exception as _ex_s1365:                                                 # noqa: BLE001 -- the film pages keep serving
        print("xray_order NOT mounted: %s" % _ex_s1365, file=sys.stderr)
    return out
