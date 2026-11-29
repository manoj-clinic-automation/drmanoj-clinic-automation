"""make_s985.py -- kit S985_ONE_XRAY_PLACE (the parent, S549, 29-Nov-2026; D1120). Remakes the three changed files from their
LIVE bytes: /root/finance/xray_film.py (mount xray_place; his old /log -> the Film tab), /root/finance/clinic_lists.py (his old
/lists/xray -> the List tab), /root/portal/portal.py (tiles: NEW 'X-rays'; 'X-ray & procedures' -> 'Procedures').
Each anchor must occur exactly once. Usage: make_s985.py FROM_DIR OUT_DIR  (FROM_DIR holds xray_film.py clinic_lists.py portal.py)."""
import os
import sys


def rep(t, old, new, what):
    if t.count(old) != 1:
        raise SystemExit("ANCHOR %s found %d times" % (what, t.count(old)))
    return t.replace(old, new)


def xray_film(t):
    t = rep(t, "from flask import Blueprint, Response, redirect, request\n", "from flask import Blueprint, Response, g, redirect, request\n", "xf-import")
    t = rep(t, "import re\nimport sqlite3\nimport urllib.parse\n", "import re\nimport sqlite3\nimport sys\nimport urllib.parse\n", "xf-sys")
    t = rep(t, """    _db, _require, _audit, UNIT = db_getter, require_fn, audit_fn, unit
    app.register_blueprint(bp)
    return bp
""", """    _db, _require, _audit, UNIT = db_getter, require_fn, audit_fn, unit
    app.register_blueprint(bp)
    try:                                                               # S985: the owner's X-rays page, mounted beside the log
        import xray_place                                              # noqa: PLC0415
        xray_place.init(app, sys.modules[__name__])
    except Exception as _ex_xp:                                        # noqa: BLE001 -- the film log keeps serving
        print("xray_place NOT mounted: %s" % _ex_xp, file=sys.stderr)
    return bp
""", "xf-init")
    a = """def log_page():
    u, lang, own = _user()
    if u is None:
        return _denied()
"""
    t = rep(t, a, a + """    if own and not getattr(g, "xp_inner", False) and _xp_on():          # S985: his login only -> the X-rays page's tab
        return redirect("/finance/slips/xray?" + urllib.parse.urlencode(
            [("tab", "film")] + [(k, v) for k, v in request.args.items(multi=True) if k != "tab"]))
""", "xf-log")
    t = rep(t, "\n# ============================================================================================ the films-left figures\n",
            """
def _xp_on():
    \"\"\"S985: the X-rays page is mounted (its init ran) -- else his old addresses keep drawing here.\"\"\"
    return getattr(sys.modules.get("xray_place"), "XF", None) is not None


# ============================================================================================ the films-left figures
""", "xf-xpon")
    return t


def clinic_lists(t):
    t = rep(t, "from flask import Blueprint, Response, redirect, request\n", "from flask import Blueprint, Response, g, redirect, request\n", "cl-import")
    t = rep(t, "import re\nimport urllib.parse\n", "import re\nimport sys\nimport urllib.parse\n", "cl-sys")
    t = rep(t, """    if _owner() is None:
        return _deny()
    con = _db()
    today = _today()
    d0, d1, q, ym, how, bad = _args(today)
""", """    if _owner() is None:
        return _deny()
    if tab == "xray" and not getattr(g, "xp_inner", False) and \\
            getattr(sys.modules.get("xray_place"), "XF", None) is not None:   # S985: the X-rays now live on his X-rays page
        return redirect("/finance/slips/xray?" + urllib.parse.urlencode(
            [("tab", "list")] + [(k, v) for k, v in request.args.items(multi=True) if k != "tab"]))
    con = _db()
    today = _today()
    d0, d1, q, ym, how, bad = _args(today)
""", "cl-page")
    return t


def portal(t):
    t = rep(t, open(os.path.join(HERE, "portal_old_tile.txt"), encoding="utf-8").read(),
            open(os.path.join(HERE, "portal_new_tile.txt"), encoding="utf-8").read(), "pt-tile")
    t = rep(t, '    "X-ray & procedures": "Patients",                                                        # S689 (D812)\n',
            '    "X-rays": "Patients",                                                                    # S985 (D1120)\n'
            '    "Procedures": "Patients",                                                                # S689 (D812); S985 renamed\n',
            "pt-group")
    return t


HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for name, fn in (("xray_film.py", xray_film), ("clinic_lists.py", clinic_lists), ("portal.py", portal)):
        t = open(os.path.join(src, name), encoding="utf-8").read()
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="") as f:
            f.write(fn(t))
    print("MADE 3")


if __name__ == "__main__":
    main()
