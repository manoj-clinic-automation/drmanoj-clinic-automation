

# ================================================================ S1575_OT_LIBRARY (the parent, S765, 23-Dec-2026; D1636, his screens OK'd 21:1x
# https://claude.ai/artifact/6oNfSN16hUVECUYHP9M7cM): THE OT ORDER-SET LIBRARY -- ot_library.py beside this file (/finance/ot, his edit page;
# /finance/ot/api/library, the Scan App's read door), mounted here after everything before (no finance_app.py edit, as S1145 mounted
# morning_entry). A failure is printed ('ot_library NOT mounted') and every other page stands exactly as before.
_s1575_init_was = init


def init(app, db_getter, require_fn, current_user_fn):
    """Mount only; touches no database (F-303). S1575: everything before, then the OT library."""
    import sys as _sys_s1575                                           # noqa: PLC0415
    out = _s1575_init_was(app, db_getter, require_fn, current_user_fn)
    try:
        import ot_library                                              # noqa: PLC0415
        ot_library.init(app, db_getter, require_fn, current_user_fn)
        print("ot_library mounted S1575", file=_sys_s1575.stderr)
    except Exception as _ex_s1575:                                     # noqa: BLE001 -- everything else as it was, and said
        print("ot_library NOT mounted: %s" % _ex_s1575, file=_sys_s1575.stderr)
    return out
# ================================================================ S1575 end
