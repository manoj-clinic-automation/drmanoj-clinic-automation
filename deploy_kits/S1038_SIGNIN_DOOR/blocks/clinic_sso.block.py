

# ================================================================ S1038 (S587, 01-Dec-2026; AF-43 of the weekly audit, his word 11:11 IST):
# EVERY APP REFUSES A SIGN-IN THE USER STORE HAS SINCE VOIDED FOR THAT PERSON. When a shim checks the epoch (current_epoch given --
# every app does), the token's person is also looked up in the user store (CLINIC_USERS_FILE, else clinic_users.json beside this
# file): refused when the person is no longer there, is switched off, or the token was issued before that person's own
# "tokens_from" (a password change / a switch-off, clinic_users S1038). A store that cannot be read changes nothing here (the
# epoch read already refuses then). Read fresh, cached only while the file is unchanged (its size and time).
_s1038_cache = {"key": None, "users": None}


def _s1038_users():
    p = os.environ.get("CLINIC_USERS_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "clinic_users.json"))
    try:
        st = os.stat(p)
        key = (p, st.st_size, st.st_mtime_ns)
        if _s1038_cache["key"] != key:
            with open(p, "r", encoding="utf-8") as f:
                users = (json.load(f) or {}).get("users")
            if not isinstance(users, dict):
                return None
            _s1038_cache["key"], _s1038_cache["users"] = key, users
        return _s1038_cache["users"]
    except Exception:                                    # noqa: BLE001 -- unreadable: no opinion here
        return None


def _s1038_user_ok(data):
    users = _s1038_users()
    if users is None:
        return True
    u = users.get(norm_user(data.get("user")))
    if not isinstance(u, dict) or not u.get("active", False):
        return False
    try:
        iat = int(data.get("iat") or 0)
        floor = int(u.get("tokens_from", 0) or 0)
    except (TypeError, ValueError):
        return False
    return iat >= floor


_s1038_verify_before = verify_token


def verify_token(token, secret, current_epoch=None, now=None):   # noqa: F811 -- S1038: and the person's own floor
    data = _s1038_verify_before(token, secret, current_epoch=current_epoch, now=now)
    if data is None or current_epoch is None:
        return data
    return data if _s1038_user_ok(data) else None


_s1038_selftest_before = _selftest


def _selftest():                                         # noqa: F811 -- S1038: the person's own floor
    import tempfile
    d = tempfile.mkdtemp()
    p = os.path.join(d, "clinic_users.json")
    old = os.environ.get("CLINIC_USERS_FILE")
    now = int(time.time())
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"epoch": 3, "users": {"manoj": {"active": True, "role": "doctor"}, "amir": {"active": True, "role": "staff"}}}, f)
    os.environ["CLINIC_USERS_FILE"] = p
    try:
        n = _s1038_selftest_before()
        S, m = "test-secret", 0
        t = make_token("amir", "staff", 3, S, ttl=100, now=now)
        assert verify_token(t, S, current_epoch=3, now=now) is not None, "FAIL: no floor -> accepted"; m += 1
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"epoch": 3, "users": {"amir": {"active": True, "role": "staff", "tokens_from": now + 1}}}, f)
        assert verify_token(t, S, current_epoch=3, now=now) is None, "FAIL: issued before the floor -> refused"; m += 1
        assert verify_token(t, S, now=now) is not None, "FAIL: no epoch check -> no floor check (as before)"; m += 1
        t2 = make_token("amir", "staff", 3, S, ttl=100, now=now + 1)
        assert verify_token(t2, S, current_epoch=3, now=now + 1) is not None, "FAIL: issued at the floor -> accepted"; m += 1
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"epoch": 3, "users": {"amir": {"active": False, "role": "staff"}}}, f)
        assert verify_token(t2, S, current_epoch=3, now=now + 1) is None, "FAIL: switched off -> refused"; m += 1
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"epoch": 3, "users": {}}, f)
        assert verify_token(t2, S, current_epoch=3, now=now + 1) is None, "FAIL: no longer a user -> refused"; m += 1
        os.remove(p)
        assert verify_token(t2, S, current_epoch=3, now=now + 1) is not None, "FAIL: no store -> no opinion"; m += 1
        print("clinic_sso S1038 selftest: %d/%d PASSED" % (m, m))
        return n + m
    finally:
        if old is None:
            os.environ.pop("CLINIC_USERS_FILE", None)
        else:
            os.environ["CLINIC_USERS_FILE"] = old
        try:
            if os.path.exists(p):
                os.remove(p)
            os.rmdir(d)
        except OSError:
            pass
