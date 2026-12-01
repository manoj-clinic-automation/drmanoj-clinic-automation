#!/usr/bin/env python3
# make_s1038.py -- kit S1038_SIGNIN_DOOR: remakes the five changed files from their LIVE bytes (every anchor must occur exactly
# once) + copies the new signin_guard.py. usage: make_s1038.py <folder with the five live files> <kit dir> <out dir>
import hashlib
import os
import sys

SRC, KD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
FROM = {"clinic_users.py": "2e85a7c85d047d400b0417e7aca9f3b7", "clinic_sso.py": "6344e09c07c0506924d19824d5604b3a",
        "portal.py": "12f60b11df1a94fb3634cc675011e976", "staff_register.py": "eccef586473c5648f8647347e8c8ceeb",
        "clinic_health_report.py": "02b909e77fb6aa51286dc2973da5e8fd"}
GUARD = 'if __name__ == "__main__":'


def rd(n):
    b = open(os.path.join(SRC, n), "rb").read()
    if hashlib.md5(b).hexdigest() != FROM[n]:
        sys.exit("REFUSED: %s is not at its FROM pin" % n)
    return b.decode("utf-8")


def block(n):
    return open(os.path.join(KD, "blocks", n), encoding="utf-8").read()


def one(t, old, new, n):
    if t.count(old) != 1:
        sys.exit("REFUSED: anchor in %s occurs %d times: %r" % (n, t.count(old), old[:70]))
    return t.replace(old, new)


def before_guard(t, blk, n):
    if t.count(GUARD) != 1:
        sys.exit("REFUSED: %s has %d __main__ guards" % (n, t.count(GUARD)))
    i = t.rindex(GUARD)
    return t[:i].rstrip("\n") + "\n" + blk.rstrip("\n") + "\n\n\n" + t[i:]


os.makedirs(OUT, exist_ok=True)
out = {}
out["clinic_users.py"] = before_guard(rd("clinic_users.py"), block("clinic_users.block.py"), "clinic_users.py")
out["clinic_sso.py"] = before_guard(rd("clinic_sso.py"), block("clinic_sso.block.py"), "clinic_sso.py")

t = rd("portal.py")
t = one(t, """            role = None
            try:
                role = clinic_users.verify_password(STORE, user, pw)
            except Exception:
                role = None
            if role:
                resp = make_response(redirect("/portal"))""", """            role = None
            _g = _s1038_guard()                          # S1038 (AF-43): a door being guessed is paused, every try written down
            _ip = _g.client_ip(request) if _g else ""
            _wait = _g.wait_minutes(user, _ip) if _g else 0
            if _wait:
                _g.record(user, _ip, "blocked", "portal")
                error = _g.message(_wait)
            else:
                try:
                    role = clinic_users.verify_password(STORE, user, pw)
                except Exception:
                    role = None
                if _g:
                    _g.record(user, _ip, "ok" if role else "fail", "portal")
            if role:
                resp = make_response(redirect("/portal"))""", "portal.py")
t = one(t, """            error = "Wrong username or password."
""", """            if not error:
                error = "Wrong username or password."
""", "portal.py")
t = one(t, """    user = request.form.get("user", ""); pw = request.form.get("password", "")
    try:
        clinic_users.set_password(STORE, user, pw)
        return _users_redir("password reset for %s" % user.strip().lower())""", """    user = request.form.get("user", ""); pw = request.form.get("password", "")
    me = ((_sso_user(request) or {}).get("user") or "")    # S1038: read before the change voids it
    try:
        clinic_users.set_password(STORE, user, pw)
        return _s1038_after_passwd(user, me)""", "portal.py")
out["portal.py"] = before_guard(t, block("portal.block.py"), "portal.py")

t = rd("staff_register.py")
t = one(t, """        role = _verify_local_login(user, pw)
        if role:
            session["sr_user"] = user
            session["sr_role"] = role
""", """        role = None
        _g = _s1038_guard()                              # S1038 (AF-43): a door being guessed is paused, every try written down
        _ip = _g.client_ip(request) if _g else ""
        _wait = _g.wait_minutes(user, _ip) if _g else 0
        if _wait:
            _g.record(user, _ip, "blocked", "register")
            error = _g.message(_wait)
        else:
            role = _verify_local_login(user, pw)
            if _g:
                _out = "ok" if role else "fail"
                if not role and _SSO_LIBS:               # cold review: the right password with no place here is not a guess
                    try:
                        if clinic_users.verify_password(_STORE, user, pw):
                            _out = "norole"
                    except Exception:                    # noqa: BLE001
                        pass
                _g.record(user, _ip, _out, "register")
        if role:
            session["sr_user"] = user
            session["sr_role"] = role
            session["sr_at"] = _s1038_now()              # S1038: a later password change ends this session
""", "staff_register.py")
t = one(t, """        error = "Wrong username or password."
""", """        if not error:
            error = "Wrong username or password."
""", "staff_register.py")
t = one(t, """    lu = session.get("sr_user")
    if lu:
""", """    lu = session.get("sr_user")
    if lu and not _s1038_local_ok(lu):                   # S1038: the store voided this sign-in since
        session.clear()
        lu = None
    if lu:
""", "staff_register.py")
out["staff_register.py"] = before_guard(t, block("staff_register.block.py"), "staff_register.py")

t = rd("clinic_health_report.py")
t = one(t, """    # --- watchman actions in last 24h ---
""", """    # --- S1038 (AF-43): the sign-in doors' wrong tries in the last 24h (/root/portal/signin_log.db, read-only) ---
    try:
        if "/root/portal" not in sys.path:
            sys.path.insert(0, "/root/portal")
        import signin_guard                              # noqa: PLC0415
        sg = signin_guard.summary(24)
        if sg is None:
            signin_line = u"\\u2014 no record yet"
        else:
            signin_line = u"%d wrong, %d paused tries" % (sg["fail"], sg["blocked"])
            if sg["top_n"]:
                signin_line += u" (most: %s %d)" % (sg["top"], sg["top_n"])
            if sg["paused"] or sg["fail"] >= 20:
                signin_line = u"\\u26a0\\ufe0f " + signin_line
                attention.append("Sign-in: %d wrong passwords in 24 h, %d paused -- someone may be guessing" % (sg["fail"], sg["paused"]))
            else:
                signin_line = u"\\u2705 " + signin_line
    except Exception as _ex:
        signin_line = u"\\u26a0\\ufe0f could not read the sign-in record"
        attention.append("Sign-in record unreadable (%s)" % str(_ex)[:80])

    # --- watchman actions in last 24h ---
""", "clinic_health_report.py")
t = one(t, """    lines.append("DISK SPACE ............... %s" % disk_line)
""", """    lines.append("DISK SPACE ............... %s" % disk_line)
    lines.append("SIGN-INS (24h) ........... %s" % signin_line)
""", "clinic_health_report.py")
out["clinic_health_report.py"] = t

for n, txt in out.items():
    open(os.path.join(OUT, n), "w", encoding="utf-8", newline="").write(txt)
open(os.path.join(OUT, "signin_guard.py"), "wb").write(open(os.path.join(KD, "src", "signin_guard.py"), "rb").read())
for n in sorted(os.listdir(OUT)):
    print(hashlib.md5(open(os.path.join(OUT, n), "rb").read()).hexdigest(), n)
