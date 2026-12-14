#!/usr/bin/env python3
"""make_s1332.py <bhawna_home.py (S1331's)> <portal.py (live, S1321's)> OUTDIR -- S1332_LAB_STAFF_HOMES (the parent, S704, 14-Dec-2026):
(1) bhawna_home.py: /finance/mine and /finance/mine/api hand the logins sukhveer and ranjit to staff_home.py (their own home), and the
    owner's preview /finance/mine?as=<login>; staff_home's Home bar hook is mounted from init. Guarded: staff_home missing or faulty ->
    exactly S1331's behaviour.
(2) portal.py: one block before __main__ -- the logins sukhveer and ranjit opening /portal go to /finance/mine (?tiles=1, no SSO or the
    off file /root/finance/_off/S1332: the tile home as before).
Each edit must match exactly once, else STOP."""
import os, sys

def once(s, old, new, what):
    n = s.count(old)
    if n != 1:
        sys.exit("STOP: %s matched %d times" % (what, n))
    return s.replace(old, new)

bh = open(sys.argv[1], encoding="utf-8").read()
po = open(sys.argv[2], encoding="utf-8").read()
out = sys.argv[3]

bh = once(bh, 'VERSION = "S1331"  #', 'VERSION = "S1332"  # + S1332 (the lab staff homes, through staff_home.py) .', "VERSION")
bh = once(bh, "    app.after_request(_bar_hook)\n    app.before_request(_ckbar_hook)\n",
          "    app.after_request(_bar_hook)\n    app.before_request(_ckbar_hook)\n"
          "    try:                                                 # S1332: the lab staff homes' Home bar (staff_home.py beside this file)\n"
          "        import staff_home                                # noqa: PLC0415\n"
          "        staff_home.init(app, _login)\n"
          "    except Exception as ex:                              # noqa: BLE001 -- her home and every page as before\n"
          "        print(\"S1332 staff_home NOT mounted: %r\" % (ex,), file=sys.stderr)\n", "init")
HELP = '''

def _s1332():
    """S1332: staff_home.py, or None when it is missing or faulty (then everything as S1331)."""
    try:
        import staff_home                                # noqa: PLC0415
        return staff_home
    except Exception:                                    # noqa: BLE001
        return None


def _s1332_who():
    """(staff_home, login, preview) for a lab staff login, or the owner's ?as=<login> preview; (None, None, False) otherwise."""
    sh = _s1332()
    if sh is None:
        return None, None, False
    lg = _login()
    if sh.is_staff(lg):
        return sh, lg, False
    a = str(request.args.get("as") or "").strip().lower()
    if lg == "manoj" and sh.is_staff(a):
        return sh, a, True
    return None, None, False


# ------------------------------------------------------------------ routes
'''
bh = once(bh, "\n\n# ------------------------------------------------------------------ routes\n", HELP, "routes marker")
bh = once(bh, '@bp.route("/finance/mine")\ndef home():\n    if _off():\n',
          '@bp.route("/finance/mine")\ndef home():\n'
          '    sh, sl, pv = _s1332_who()                           # S1332: the lab staff homes\n'
          '    if sh is not None:\n'
          '        try:\n'
          '            return sh.old_home() if (sh.off() and not pv) else sh.page(sl, preview=pv)\n'
          '        except Exception:                                # noqa: BLE001 -- their tile home, as before\n'
          '            return redirect(OLD_HOME)\n'
          '    if _off():\n', "home()")
bh = once(bh, '@bp.route("/finance/mine/api")\ndef api():\n',
          '@bp.route("/finance/mine/api")\ndef api():\n'
          '    sh, sl, pv = _s1332_who()                           # S1332\n'
          '    if sh is not None:\n'
          '        return jsonify(sh.build(sl, _now().date()))\n', "api()")

PBLOCK = '''

# ================================================================ S1332 (the parent, S704, 14-Dec-2026; his FINAL 12:49 IST on the LAB
# STAFF row of mock-up M2RCeCApPEmLUaUe96GUxZ rev 10, his 'yes' 13:52): THE LAB STAFF HOMES, batch 1 -- the logins sukhveer and ranjit
# opening /portal go to their own home, /finance/mine (served by staff_home.py through bhawna_home.py; its 'Saare tiles' link is
# /portal?tiles=1, this home as before). Every other login, ?tiles=1, no SSO, or the off file /root/finance/_off/S1332: as before.
S1332_USERS = ("sukhveer", "ranjit")
S1332_HOME = "/finance/mine"
S1332_OFF = "/root/finance/_off/S1332"
_s1332_home_was = app.view_functions.get("home")


def _s1332_home():
    try:
        if request.args.get("tiles") != "1" and not os.path.exists(S1332_OFF) and _sso_ready():
            who = _sso_user(request)
            if who and str(who.get("user") or "").strip().lower() in S1332_USERS:
                return redirect(S1332_HOME)
    except Exception:                                    # noqa: BLE001 -- the home as before
        pass
    return _s1332_home_was()


if _s1332_home_was is not None:
    app.view_functions["home"] = _s1332_home
'''
po = once(po, '\n\nif __name__ == "__main__":\n', PBLOCK + '\n\nif __name__ == "__main__":\n', "portal __main__ anchor")

os.makedirs(os.path.join(out, "finance"), exist_ok=True); os.makedirs(os.path.join(out, "portal"), exist_ok=True)
open(os.path.join(out, "finance", "bhawna_home.py"), "w", encoding="utf-8", newline="").write(bh)
open(os.path.join(out, "portal", "portal.py"), "w", encoding="utf-8", newline="").write(po)
print("made: bhawna_home.py, portal.py")
