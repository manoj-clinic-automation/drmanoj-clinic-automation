#!/usr/bin/env python3
# clinic_sso.py -- Clinic SSO signed-token + cookie helper (Step 1 of the portal SSO broker).
# Pure standard library. No Flask, no third-party deps -> the VPS venv needs nothing new.
# S444 (01-Oct-2026, F-669 / D647): the name a token carries and returns is the store's own -- small letters, no spaces
#   around it (norm_user). 'Amir', 'AMIR', ' amir ' sign in as 'amir'; a token issued earlier as 'Amir' reads as 'amir'.
#
# ROLE IN THE DESIGN
#   - The BROKER (portal) calls make_token(...) on a successful login and sets the cookie.
#   - EVERY app's verify-shim (attendance / ledger / asset -- later steps) calls verify_token(...).
#   This module is the "one thing to trust" that all apps share.
#
# SECURITY (F-31 / D176)
#   - The signing secret is read from the environment (CLINIC_SSO_SECRET). It is NEVER hardcoded,
#     never logged, never printed. get_secret() fails LOUD if it is missing.
#   - Signatures are verified in constant time (hmac.compare_digest).
#
# TOKEN FORMAT:  <payload_b64url> "." <sig_b64url>
#   payload = {"u": user, "r": role, "e": epoch, "iat": issued_at, "exp": expires_at}  (UTC seconds)
#   sig     = HMAC-SHA256(secret, payload_b64url)

import os
import json
import time
import hmac
import base64
import hashlib

COOKIE_NAME = "clinic_sso"
COOKIE_DOMAIN = ".dr-manoj.in"
DEFAULT_TTL = 30 * 24 * 3600            # ~30 days, matches the design
SECRET_ENV = "CLINIC_SSO_SECRET"


def _b64u_encode(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64u_decode(txt):
    pad = "=" * (-len(txt) % 4)
    return base64.urlsafe_b64decode(txt + pad)


def _sign(payload_b64, secret):
    mac = hmac.new(secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256)
    return _b64u_encode(mac.digest())


def norm_user(user):
    """S444 (F-669): ONE sign-in name whatever was typed. clinic_users already looks a user up by strip().lower(); the token
    now carries -- and returns -- that same name, so every app keys grants, masks and roles by the name the store holds.
    A value that is not text passes through unchanged."""
    return user.strip().lower() if isinstance(user, str) else user


def get_secret(env=SECRET_ENV):
    """Read the shared SSO secret from the environment. Fail LOUD if absent (never a default)."""
    val = os.environ.get(env, "")
    if not val or not val.strip():
        raise RuntimeError(env + " is not set -- refusing to run without the SSO signing secret")
    return val


def make_token(user, role, epoch, secret, ttl=DEFAULT_TTL, now=None):
    """Broker call: build a signed token for a logged-in user."""
    if now is None:
        now = int(time.time())
    payload = {"u": norm_user(user), "r": role, "e": int(epoch), "iat": int(now), "exp": int(now) + int(ttl)}   # S444: the store's name
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_b64 = _b64u_encode(body)
    sig = _sign(payload_b64, secret)
    return payload_b64 + "." + sig


def verify_token(token, secret, current_epoch=None, now=None):
    """Shim call: return {user, role, epoch, iat, exp} if the token is valid, else None.

    Rejects on: bad shape, bad signature, expiry, or an epoch older than current_epoch
    (that is how 'sign out everywhere' invalidates every existing token at once).
    """
    if not token or not isinstance(token, str) or token.count(".") != 1:
        return None
    payload_b64, sig = token.split(".", 1)
    expected = _sign(payload_b64, secret)
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        payload = json.loads(_b64u_decode(payload_b64).decode("utf-8"))
    except Exception:
        return None
    if now is None:
        now = int(time.time())
    try:
        exp = int(payload["exp"])
        tok_epoch = int(payload["e"])
    except (KeyError, ValueError, TypeError):
        return None
    if now > exp:
        return None
    if current_epoch is not None and tok_epoch < int(current_epoch):
        return None
    return {"user": norm_user(payload.get("u")), "role": payload.get("r"),          # S444: an old "Amir" token reads as amir
            "epoch": tok_epoch, "iat": payload.get("iat"), "exp": exp}


def cookie_kwargs(ttl=DEFAULT_TTL):
    """Flags for resp.set_cookie(COOKIE_NAME, token, **cookie_kwargs()). Flask-agnostic."""
    return {"domain": COOKIE_DOMAIN, "secure": True, "httponly": True,
            "samesite": "Lax", "max_age": int(ttl), "path": "/"}


def clear_cookie_kwargs():
    """Flags to expire the cookie on logout (this device)."""
    return {"domain": COOKIE_DOMAIN, "secure": True, "httponly": True,
            "samesite": "Lax", "max_age": 0, "expires": 0, "path": "/"}


# ------------------------------------------------------------------------------- selftest
def _selftest():
    n = 0
    S = "test-secret-not-real"

    def ok(cond, label):
        nonlocal n
        assert cond, "FAIL: " + label
        n += 1

    # round trip
    now = 1_000_000
    t = make_token("manoj", "doctor", 3, S, ttl=100, now=now)
    d = verify_token(t, S, current_epoch=3, now=now)
    ok(d is not None, "round-trip verifies")
    ok(d["user"] == "manoj", "user preserved")
    # S444: one sign-in name
    ok(verify_token(make_token(" Amir ", "staff", 3, S, ttl=100, now=now), S, now=now)["user"] == "amir", "S444: a typed ' Amir ' is signed as amir")
    _old = _b64u_encode(json.dumps({"u": "AMIR", "r": "staff", "e": 3, "iat": now, "exp": now + 100}, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    ok(verify_token(_old + "." + _sign(_old, S), S, now=now)["user"] == "amir", "S444: a token minted before S444 as 'AMIR' reads as amir")
    ok(d["role"] == "doctor", "role preserved")
    ok(d["epoch"] == 3, "epoch preserved")
    ok(d["exp"] == now + 100, "exp computed")

    # tamper payload
    body, sig = t.split(".", 1)
    bad_payload = _b64u_encode(b'{"u":"attacker","r":"doctor","e":3,"iat":1,"exp":9999999999}') + "." + sig
    ok(verify_token(bad_payload, S, now=now) is None, "tampered payload rejected")

    # tamper signature
    ok(verify_token(body + ".AAAABBBBCCCC", S, now=now) is None, "tampered signature rejected")

    # wrong secret
    ok(verify_token(t, "wrong-secret", current_epoch=3, now=now) is None, "wrong secret rejected")

    # expiry
    ok(verify_token(t, S, current_epoch=3, now=now + 101) is None, "expired token rejected")
    ok(verify_token(t, S, current_epoch=3, now=now + 100) is not None, "exact-exp still valid")

    # epoch / sign-out-everywhere
    ok(verify_token(t, S, current_epoch=4, now=now) is None, "older epoch rejected (signed out)")
    ok(verify_token(t, S, current_epoch=3, now=now) is not None, "same epoch accepted")
    ok(verify_token(t, S, current_epoch=None, now=now) is not None, "no epoch check accepted")

    # malformed
    for bad in ["", "no-dot", "a.b.c", None, 12345]:
        ok(verify_token(bad, S, now=now) is None, "malformed rejected: " + repr(bad))

    # get_secret
    saved = os.environ.pop(SECRET_ENV, None)
    raised = False
    try:
        get_secret()
    except RuntimeError:
        raised = True
    ok(raised, "get_secret fails loud when unset")
    os.environ[SECRET_ENV] = "x"
    ok(get_secret() == "x", "get_secret returns env value")
    if saved is None:
        os.environ.pop(SECRET_ENV, None)
    else:
        os.environ[SECRET_ENV] = saved

    # cookie flags
    ck = cookie_kwargs()
    ok(ck["domain"] == COOKIE_DOMAIN and ck["secure"] and ck["httponly"] and ck["samesite"] == "Lax",
       "cookie flags correct")
    ok(clear_cookie_kwargs()["max_age"] == 0, "clear cookie expires")

    # secret never appears in the token
    ok(S not in t, "secret not embedded in token")

    print("clinic_sso selftest: " + str(n) + "/" + str(n) + " PASSED")
    return n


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


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print("clinic_sso.py -- import me. Run with --selftest to verify.")
