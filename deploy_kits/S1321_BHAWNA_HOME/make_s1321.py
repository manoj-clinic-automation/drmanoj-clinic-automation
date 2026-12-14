#!/usr/bin/env python3
"""make_s1321.py -- S1321_BHAWNA_HOME: remake the two changed files from their LIVE bytes (one exact anchor each, found once).

    python3 make_s1321.py finance <live finance_app.py> <out>
    python3 make_s1321.py portal  <live portal.py>      <out>
Refuses (exit 2) when the anchor is not there exactly once or the block is already in.
"""
import sys

FIN_ANCHOR = "# --- S1280_INCOME_TAX end ---\n"
FIN_BLOCK = '''# --- S1321_BHAWNA_HOME --- (the parent, S697, 14-Dec-2026; his FINAL 09:28 IST on mock-up M2RCeCApPEmLUaUe96GUxZ, PROCEED 09:34):
# Dr Bhawna's home /finance/mine (+ /finance/mine/api, /finance/mine/att) and the 'Portal home' bar on the pages she opens in this
# app (login bhawna only, display only). NEW module bhawna_home.py, read only (att_core's files, petty_book.figures, darpan_kal_day).
# Off: /root/finance/_off/S1321. GUARDED (S209): a fault inside the module is printed and every other page keeps serving.
IDENTITY_ONLY_PATHS = IDENTITY_ONLY_PATHS + ("/finance/mine", "/finance/mine/api", "/finance/mine/att")   # S1321: the module checks the login
try:
    import bhawna_home                                         # noqa: E402
    bhawna_home.init(app, db, require, current_user, unit=UNIT)
except Exception as _ex_bh:                                    # noqa: BLE001
    _MOUNT_FAILED.append(('bhawna_home', repr(_ex_bh)[:200]))
    print("bhawna_home NOT mounted: %s" % _ex_bh, file=sys.stderr)
# --- S1321_BHAWNA_HOME end ---
'''

POR_ANCHOR = '\n\nif __name__ == "__main__":\n'
POR_BLOCK = '''

# ================================================================ S1321 (the parent, S697, 14-Dec-2026; his FINAL 09:28 IST on mock-up
# M2RCeCApPEmLUaUe96GUxZ rev 6, PROCEED 09:34): DR BHAWNA'S HOME -- the login bhawna opening /portal goes to her own home,
# /finance/mine (lab . attendance . petty book . scan . Sanjeevni cash; its 'All my tiles' link is /portal?tiles=1, this home as
# before). Every other login, ?tiles=1, no SSO, or the off file /root/finance/_off/S1321: the home exactly as before. A fault: as before.
S1321_USERS = ("bhawna",)
S1321_HOME = "/finance/mine"
S1321_OFF = "/root/finance/_off/S1321"
_s1321_home_was = app.view_functions.get("home")


def _s1321_home():
    try:
        if request.args.get("tiles") != "1" and not os.path.exists(S1321_OFF) and _sso_ready():
            who = _sso_user(request)
            if who and str(who.get("user") or "").strip().lower() in S1321_USERS:
                return redirect(S1321_HOME)
    except Exception:                                    # noqa: BLE001 -- the home as before
        pass
    return _s1321_home_was()


if _s1321_home_was is not None:
    app.view_functions["home"] = _s1321_home
'''


def main():
    kind, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(src, "rb") as f:
        txt = f.read().decode("utf-8")
    if kind == "finance":
        if "S1321_BHAWNA_HOME" in txt or txt.count(FIN_ANCHOR) != 1:
            print("REFUSED finance: anchor x%d, block present %s" % (txt.count(FIN_ANCHOR), "S1321_BHAWNA_HOME" in txt))
            sys.exit(2)
        out = txt.replace(FIN_ANCHOR, FIN_ANCHOR + FIN_BLOCK, 1)
    elif kind == "portal":
        if "_s1321_home" in txt or txt.count(POR_ANCHOR) != 1:
            print("REFUSED portal: anchor x%d, block present %s" % (txt.count(POR_ANCHOR), "_s1321_home" in txt))
            sys.exit(2)
        out = txt.replace(POR_ANCHOR, POR_BLOCK + POR_ANCHOR, 1)
    else:
        print("REFUSED: kind %s" % kind)
        sys.exit(2)
    with open(dst, "wb") as f:
        f.write(out.encode("utf-8"))
    print("MADE %s" % kind)


if __name__ == "__main__":
    main()
