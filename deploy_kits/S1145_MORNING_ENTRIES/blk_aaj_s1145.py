

# ================================================================ S1145 (S641, 07-Dec-2026; the S638 plan s1, mock-up v6 FINAL, his 'Okay'
# 19:03 06-Dec): the staff's SUBAH KI ENTRY card and his 7-morning strip -- morning_entry.py beside this file, mounted here after
# this module's own init (no finance_app.py edit, as S1116 mounted proc_place through clinic_lists). A failure is printed
# ('morning_entry NOT mounted') and Aaj ka kaam stands exactly as before.
_s1145_init_was = init


def init(app, db_getter, require_fn, current_user_fn):
    """Mount only; touches no database (F-303). S1145: this module's own init, then the morning card."""
    import sys as _sys_s1145                                           # noqa: PLC0415
    out = _s1145_init_was(app, db_getter, require_fn, current_user_fn)
    try:
        import morning_entry                                           # noqa: PLC0415
        morning_entry.init(app, db_getter, require_fn, current_user_fn)
        print("morning_entry mounted S1145", file=_sys_s1145.stderr)
    except Exception as _ex_s1145:                                     # noqa: BLE001 -- Aaj ka kaam as it was, and said
        print("morning_entry NOT mounted: %s" % _ex_s1145, file=_sys_s1145.stderr)
    return out
