

# ================================================================ S1038 (S587, 01-Dec-2026; AF-43 of the weekly audit, his word 11:11 IST):
# THE SIGN-IN DOOR COUNTS WRONG PASSWORDS AND PAUSES WHEN IT IS BEING GUESSED (signin_guard.py beside this file: 5 wrong for one
# name from one address in 15 minutes, 20 from one address, or 20 for one name in an hour -> 15 minutes' pause; every try written
# down, a name only when it is a real login). A password reset on the users page signs that person out on every device
# (clinic_users S1038); when it is your own, this browser is signed in again at once. A broken guard never stops a sign-in.
def _s1038_guard():
    try:
        import signin_guard                              # noqa: PLC0415 -- /root/portal, beside this file
        return signin_guard
    except Exception as ex:                              # noqa: BLE001
        try:
            import sys as _sys                           # noqa: PLC0415
            _sys.stderr.write("portal S1038: the sign-in guard did not load (door left open): %s\n" % ex)
        except Exception:                                # noqa: BLE001
            pass
        return None


def _s1038_after_passwd(user, me):
    name = (user or "").strip().lower()
    if me and me == name:
        resp = make_response(_users_redir("your password is changed -- your other devices are signed out"))
        try:
            role = clinic_users.load_store(STORE)["users"][name]["role"]
            token = clinic_sso.make_token(name, role, clinic_users.get_epoch(STORE), SSO_SECRET)
            resp.set_cookie(clinic_sso.COOKIE_NAME, token, **clinic_sso.cookie_kwargs())
        except Exception:                                # noqa: BLE001 -- he signs in again with the new password
            pass
        return resp
    return _users_redir("password reset for %s -- signed out on every device" % name)
