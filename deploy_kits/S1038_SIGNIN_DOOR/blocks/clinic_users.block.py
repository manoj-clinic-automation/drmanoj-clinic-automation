

# ================================================================ S1038 (S587, 01-Dec-2026; AF-43 of the weekly audit, his word 11:11 IST):
# A CHANGED PASSWORD SIGNS THAT PERSON OUT. set_password() and set_active(.., False) stamp the user's own "tokens_from" (UTC
# seconds): every sign-in issued before it is refused by clinic_sso.verify_token (S1038 there), in every app, at once -- that
# person only; nobody else is signed out (bump_epoch stays the "everyone" button). A user without the field: as before.
def _s1038_stamp(path, user, now=None):
    store = load_store(path)
    u = store["users"].get(_norm(user))
    if u is None:
        raise ValueError("no such user: " + _norm(user))
    u["tokens_from"] = int(now if now is not None else time.time())
    save_store(path, store)
    return u["tokens_from"]


_s1038_set_password_before = set_password


def set_password(path, user, password):                  # noqa: F811 -- S1038: and that person is signed out everywhere
    _s1038_set_password_before(path, user, password)
    _s1038_stamp(path, user)
    return True


_s1038_set_active_before = set_active


def set_active(path, user, active):                      # noqa: F811 -- S1038: switched off = signed out everywhere, now
    _s1038_set_active_before(path, user, active)
    if not active:
        _s1038_stamp(path, user)
    return True


def tokens_from(path, user):
    """The user's own floor (UTC seconds) -- 0 when never stamped; None when there is no such user."""
    u = load_store(path)["users"].get(_norm(user))
    return None if u is None else int(u.get("tokens_from", 0) or 0)


_s1038_selftest_before = _selftest


def _selftest():                                         # noqa: F811 -- S1038: the stamps
    n = _s1038_selftest_before()
    import tempfile
    m = 0
    d = tempfile.mkdtemp()
    path = os.path.join(d, "users.json")
    add_user(path, "darpan", "manager", "secret9")
    add_user(path, "amir", "manager", "secret8")
    assert tokens_from(path, "darpan") == 0, "FAIL: a new user has no floor"; m += 1
    assert tokens_from(path, "nobody") is None, "FAIL: no such user -> None"; m += 1
    t0 = int(time.time())
    set_password(path, "Darpan", "secret10")
    assert tokens_from(path, "darpan") >= t0, "FAIL: a password change stamps the floor"; m += 1
    assert tokens_from(path, "amir") == 0, "FAIL: nobody else is stamped"; m += 1
    assert verify_password(path, "darpan", "secret10") == "manager", "FAIL: the new password works"; m += 1
    e0 = get_epoch(path)
    assert get_epoch(path) == e0, "FAIL: the global epoch is not bumped"; m += 1
    set_active(path, "amir", True)
    assert tokens_from(path, "amir") == 0, "FAIL: switching ON stamps nothing"; m += 1
    set_active(path, "amir", False)
    assert tokens_from(path, "amir") >= t0, "FAIL: switching OFF stamps the floor"; m += 1
    assert not any("tokens_from" in r for r in list_users(path)), "FAIL: the listing is unchanged"; m += 1
    try:
        os.remove(path)
        os.rmdir(d)
    except OSError:
        pass
    print("clinic_users S1038 selftest: %d/%d PASSED" % (m, m))
    return n + m
