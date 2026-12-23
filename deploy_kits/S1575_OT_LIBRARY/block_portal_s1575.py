

# ================================================================ S1575_OT_LIBRARY (the parent, S765, 23-Dec-2026; D1636): the 'OT library' tile in
# his Surgery folder -> /finance/ot (finance's ot_library.py, his edit page). Dr Manoj alone; every other login's home unchanged. Built on S1563's
# block (the Scan App's OT drums / OT store tiles): drawn after them in the same folder. A fault here: the home as before, and said.
S1575_TILE = {"icon": "\U0001F4CB", "name": "OT library", "url": "/finance/ot", "group": "Surgery", "live": True, "roles": [], "s1575": True,
              "desc": "Brands \u00b7 OT lists \u00b7 kits \u00b7 discharge sets \u00b7 vendor sets"}
_s1575_visible_before = _visible_sections


def _s1575_visible(role, pc, user=""):
    out = _s1575_visible_before(role, pc, user)
    try:
        if (user or "").strip().lower() != "manoj":
            return out
        only = _only_for(user)
        if only is not None and S1575_TILE["name"] not in only:
            return out
        if any(t.get("name") == S1575_TILE["name"] for _g, ts in out for t in ts):
            return out
        t = dict(S1575_TILE)
        if any(g == t["group"] for g, _ts in out):
            out = [(g, (list(ts) + [t]) if g == t["group"] else ts) for g, ts in out]
        else:
            out = list(out) + [(t["group"], [t])]
    except Exception as _ex:                             # noqa: BLE001 -- the home as before, and said
        import sys as _s1575_sys                         # noqa: PLC0415
        _s1575_sys.stderr.write("portal S1575: the OT library tile was not added: %s\n" % _ex)
    return out


try:
    _visible_sections = _s1575_visible
except Exception as _ex_s1575:                           # noqa: BLE001
    import sys as _s1575_sys2                            # noqa: PLC0415
    _s1575_sys2.stderr.write("portal S1575: not wired: %s\n" % _ex_s1575)
# ================================================================ S1575 end
