

# ================================================================ S1038 (S587, 01-Dec-2026; AF-43 of the weekly audit, his word 11:11 IST):
# THIS APP'S OWN SIGN-IN DOOR (/register/login) IS COUNTED AND PAUSED LIKE THE PORTAL'S (signin_guard.py in /root/portal), and a
# session it made is ended when that person's password is changed or the login switched off afterwards (clinic_users S1038's
# tokens_from against the session's own sign-in time). Its own local users (not in the clinic user store) as before.
def _s1038_guard():
    try:
        import signin_guard                              # noqa: PLC0415 -- /root/portal (on the path for clinic_users)
        return signin_guard
    except Exception as ex:                              # noqa: BLE001
        sys.stderr.write("staff_register S1038: the sign-in guard did not load (door left open): %s\n" % ex)
        return None


def _s1038_now():
    import time as _t                                    # noqa: PLC0415
    return int(_t.time())


def _s1038_local_ok(lu):
    """False when the clinic user store has voided this session's sign-in since it was made."""
    if not _SSO_LIBS:
        return True
    try:
        u = (clinic_users.load_store(_STORE).get("users") or {}).get((lu or "").strip().lower())
        if not isinstance(u, dict):
            return True                                  # this app's own local user
        if not u.get("active", False):
            return False
        return int(session.get("sr_at") or 0) >= int(u.get("tokens_from", 0) or 0)
    except Exception:                                    # noqa: BLE001 -- unreadable: as before
        return True
