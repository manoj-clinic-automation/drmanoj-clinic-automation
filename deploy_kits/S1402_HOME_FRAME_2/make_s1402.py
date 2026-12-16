"""make_s1402.py <portal.py> <staff_register.py> -- the two files put on the common frame, in place, from their own live bytes."""
import sys
class S:
    def __init__(s, p): s.p = p; s.t = open(p, encoding="utf-8", newline="").read()
    def one(s, a, b):
        assert s.t.count(a) == 1, (s.p, s.t.count(a), a[:70]); s.t = s.t.replace(a, b)
    def cut(s, a, b, new):
        assert s.t.count(a) == 1, (s.p, s.t.count(a), a[:70]); i = s.t.index(a); j = s.t.index(b, i + len(a)); s.t = s.t[:i] + new + s.t[j:]
    def save(s): open(s.p, "w", encoding="utf-8", newline="").write(s.t)
RULE = "# ================================================================ "
p = S(sys.argv[1])
# ---- the home's three layers of _home_blocks: one
p.one('        out.append((label, items, folded, _group_slug(label), icon, desc))\n    return out\n# ---- S586 end',
      '        out.append((label, items, folded, _group_slug(label), icon, desc))\n    return _s1110_english(out)                                                                # was S1110 + S1116\n# ---- S586 end')
p.one('_s1110_home_blocks_was = _home_blocks\n\n\n', '\n')
p.cut('def _home_blocks(sections, folders):\n    """S1110:', RULE + 'S1116 (S622', '''def _s1110_english(out):
    """For the login manoj: every name shown in English (S1110), and the Procedures tile opens his Procedures place (S1116). Display only."""
    try:
        if _s1110_user() not in S1110_USERS:
            return out
        new = []
        for label, items, folded, slug, icon, desc in out:
            its = [dict(t, name=S1110_LABEL_EN.get(t.get("name"), t.get("name")),
                        desc=S1110_DESC_EN.get(t.get("name"), t.get("desc"))) for t in items]
            its = [dict(t, url=S1116_URL.get(t["name"], t.get("url"))) for t in its]
            new.append((label, its, folded, slug, icon, S1110_GROUP_DESC_EN.get(label, desc)))
        return new
    except Exception:                                    # noqa: BLE001 -- the home as before
        return out


''')
p.cut('_s1116_home_blocks_was = _home_blocks\n', RULE + 'S1144 (S640', '\n\n')
# ---- the four re-bindings of home, the bar, the line on the old tiles: one block
p.cut(RULE + 'S1321 (the parent, S697', "# S1397, his 20:53 (messages/nkpath_S709_activity_links)", RULE + '''S1402_HOME_FRAME_2 (the parent, S722, 16-Dec-2026; clean-up step 3)
# WHO HAS A HOME OF THEIR OWN is home_frame.py's table (beside this file), for the portal, the finance app and the staff register. Here:
#   . /portal opens that login's own home (S1321 Dr Bhawna . S1332 Sukhveer, Ranjit . S1353 Shavez); /portal?tiles=1 is its old tiles, with one
#     line at the top that leads back (S1397). Every other login, no SSO, a home switched off (/root/finance/_off/<S13..>): the tiles as they are.
#   . on the portal's own pages the frame's way-back bar, for the logins that have one (S1353).
# The frame missing or faulty: everyone's tiles, no bar, and one line on stderr.
try:
    import home_frame as _frame
except Exception as _ex_s1402:                           # noqa: BLE001
    import sys as _s1402_sys                             # noqa: PLC0415
    _s1402_sys.stderr.write("portal S1402: home_frame NOT loaded: %r\\n" % (_ex_s1402,))
    _frame = None
_s1402_tiles = app.view_functions["home"]


def _s1402_who():
    try:
        who = _sso_user(request) if _sso_ready() else None
        return str((who or {}).get("user") or "").strip().lower()
    except Exception:                                    # noqa: BLE001
        return ""


def _s1402_home():
    lg, to = _s1402_who(), None
    try:
        to = _frame.home_for(lg)
    except Exception:                                    # noqa: BLE001 -- the tiles
        pass
    if to and request.args.get("tiles") != "1":
        return redirect(to)
    resp = make_response(_s1402_tiles())
    if to and resp.status_code == 200 and resp.mimetype == "text/html":
        resp.set_data(_frame.put(resp.get_data(as_text=True), _frame.back_line(lg)))
    return resp


if _frame is not None:
    app.view_functions["home"] = _s1402_home
    app.after_request(lambda resp: _frame.after(resp, request, _s1402_who, "portal"))


''')
p.save()
r = S(sys.argv[2])
r.cut(RULE + 'S1355_SHAVEZ_PART2', 'if __name__ == "__main__":\n', RULE + '''S1402_HOME_FRAME_2 (the parent, S722, 16-Dec-2026; clean-up step 3):
# the way-back bar on this app's pages (S1355 Shavez . S1369 + S1397 the lab staff, Dr Bhawna) is home_frame.py's (/root/portal, on the path for
# clinic_users): who, which look, which switch. Display only; the frame missing or faulty: no bar, and one line on stderr.
try:
    import home_frame as _frame


    @app.after_request
    def _s1402_bar_hook(resp):
        return _frame.after(resp, request, lambda: str((current_user(request) or {}).get("user") or "").strip().lower(), "register")
except Exception as _ex_s1402:                           # noqa: BLE001
    print("staff_register S1402: home_frame NOT loaded: %r" % (_ex_s1402,), file=sys.stderr)


''')
r.save()
