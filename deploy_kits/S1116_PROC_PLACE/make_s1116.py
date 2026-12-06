"""make_s1116.py -- remakes the S1116 TO files from the live FROM bytes (clinic_lists 46efe805, portal a092b105). Run: python make_s1116.py FROMDIR TODIR"""
import hashlib, sys, os
FROMD, TOD = sys.argv[1], sys.argv[2]
PIN = {"clinic_lists.py": "46efe805", "portal.py": "a092b105"}
def rd(n):
    b = open(os.path.join(FROMD, n), "rb").read()
    h = hashlib.md5(b).hexdigest()[:8]
    if h != PIN[n]:
        sys.exit("FROM %s is %s, not %s" % (n, h, PIN[n]))
    return b.decode("utf-8")
def one(s, old, new):
    if s.count(old) != 1:
        sys.exit("anchor found %d times: %r" % (s.count(old), old[:80]))
    return s.replace(old, new, 1)
# ---- clinic_lists.py: the owner redirect for the procedures tab + the mount block
c = rd("clinic_lists.py")
OLD = """        return redirect("/finance/slips/xray?" + urllib.parse.urlencode(
            [("tab", "list")] + [(k, v) for k, v in request.args.items(multi=True) if k != "tab"]))
"""
NEW = OLD + """    if tab == "proc" and not getattr(g, "xp_inner", False) and \\
            getattr(sys.modules.get("proc_place"), "CL", None) is not None:  # S1116: the procedures now live on his Procedures page
        return redirect("/finance/slips/proc?" + urllib.parse.urlencode(
            [("tab", "list")] + [(k, v) for k, v in request.args.items(multi=True) if k != "tab"]))
"""
c = one(c, OLD, NEW)
c = c.rstrip("\n") + '''


# ================================================================ S1116 (S622, 06-Dec-2026; the S620 plan v1.1 K2, his OK 08:43 IST on mock-up v1.1):
# HIS PROCEDURES PLACE -- /finance/slips/proc (proc_place.py beside this file): this list, his rate page's procedure half and the Scan
# App's procedure-room tiles as three tabs under one header, his login only. Mounted here, after this module's own init; a failure is
# printed ('proc_place NOT mounted') and the list stands as it was (its old address then draws as before -- the redirect above waits
# for proc_place.CL, set only by a mount that worked).
_s1116_init_was = init


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount only; touches no database (F-303). S1116: this module's own init, then his Procedures page."""
    out = _s1116_init_was(app, db_getter, require_fn, audit_fn, unit)
    try:
        import proc_place                                # noqa: PLC0415
        proc_place.init(app, sys.modules[__name__])
        print("proc_place mounted S1116", file=sys.stderr)
    except Exception as _ex_s1116:                       # noqa: BLE001 -- the list as it was, and said
        print("proc_place NOT mounted: %s" % _ex_s1116, file=sys.stderr)
    return out
'''
open(os.path.join(TOD, "clinic_lists.py"), "w", encoding="utf-8", newline="\n").write(c)
# ---- portal.py: his Procedures tile opens the place, its line in the mock-up's words (display only, his login)
p = rd("portal.py")
MAIN = '\n\nif __name__ == "__main__":\n'
BLK = '''

# ================================================================ S1116 (S622, 06-Dec-2026; the S620 plan v1.1 K2, mock-up v1.1 board 1): his
# 'Procedures' tile opens his Procedures place (/finance/slips/proc -- list . prices & consumables . procedure room) and reads "List .
# prices & consumables . procedure room". Display only, the login manoj only: the tile's own dict, roles and every other home unchanged;
# the old address /finance/slips/lists/proc sends him there anyway. A fault here: the home as S1110 draws it.
S1110_DESC_EN["Procedures"] = "List \\u00b7 prices & consumables \\u00b7 procedure room"
S1116_URL = {"Procedures": "/finance/slips/proc"}
_s1116_home_blocks_was = _home_blocks


def _home_blocks(sections, folders):
    """S1116: the S1110 blocks; for the login manoj, the Procedures tile opens his Procedures place (display only)."""
    out = _s1116_home_blocks_was(sections, folders)
    try:
        if _s1110_user() not in S1110_USERS:
            return out
        return [(label, [dict(t, url=S1116_URL.get(t.get("name"), t.get("url"))) for t in items], folded, slug, icon, desc)
                for label, items, folded, slug, icon, desc in out]
    except Exception:                                    # noqa: BLE001 -- the home as before
        return out
'''
p = one(p, MAIN, BLK + MAIN)
open(os.path.join(TOD, "portal.py"), "w", encoding="utf-8", newline="\n").write(p)
print("made clinic_lists.py portal.py")
