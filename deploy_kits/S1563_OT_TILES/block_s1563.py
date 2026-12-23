

# ================================================================ S1563_OT_TILES (the Scan App, S745, 23-Dec-2026; his 'proceed' 09:54 on mock-up v4,
# https://claude.ai/artifact/Uu1Wr6Wttx8VjtiUFwd7BJ, and 'proceed with remaining builds' 11:07; PLANNED line take_S745_kit2): THE TWO OT TILES
# in the Surgery folder -- 'OT drums' (the Scan App's /scanapp/ot/drums, kit S1562) and 'OT store' (/scanapp/ot/store, kit S1564).
# Dr Manoj: both, always, opening his own pages (/ot/drums/admin, /ot/store/admin). Shavez and the staff logins he puts on each module's
# list (on the Scan App's own pages: otd_people, ots_people) -- each tile only while that module's switch is ON (otd.on, ots.on), read
# read-only from assets.db; unreadable = not drawn: a tile that only refuses is a trap (S223, S497). A login's 'only' list is kept.
# No role and no grants line carries them: the list he keeps on his OT page is the grant, so adding an OT assistant there is enough
# (a login whose only work is OT is not shown S444's "no work set" page).
# Every other login unchanged. A fault here: the home as before, and said.
S1563_ASSETS_DB = os.environ.get("S1563_ASSETS_DB", "/root/assetapp/assets.db")
S1563_GROUP = "Surgery"
S1563_OWNER = "manoj"
S1563_NAMED = ("shavez",)                                # the manager: opens both modules by his Scan App role while each is ON
S1563_TILES = (
    {"icon": "\U0001F9FA", "name": "OT drums", "key": "otd.on", "table": "otd_people", "url": "/scanapp/ot/drums",
     "own_url": "/scanapp/ot/drums/admin", "desc": "Drum bharein \u00b7 check \u00b7 autoclave",
     "own_desc": "Drums \u00b7 autoclave dates \u00b7 photos"},
    {"icon": "\U0001F489", "name": "OT store", "key": "ots.on", "table": "ots_people", "url": "/scanapp/ot/store",
     "own_url": "/scanapp/ot/store/admin", "desc": "Store ginti \u00b7 saamaan aaya / laga \u00b7 kits",
     "own_desc": "Store \u00b7 kits \u00b7 to order \u00b7 laptop page"},
)


def _s1563_open_for(user):
    """{tile name: True} for a login other than the owner: switch ON and (Shavez, or listed and active). Fail closed."""
    out = {}
    try:
        import sqlite3 as _s1563_sq                      # noqa: PLC0415
        c = _s1563_sq.connect("file:%s?mode=ro" % S1563_ASSETS_DB, uri=True, timeout=2)
        try:
            for t in S1563_TILES:
                try:
                    r = c.execute("SELECT value FROM settings WHERE key=?", (t["key"],)).fetchone()
                    if not (r and str(r[0]).strip().lower() in ("on", "1", "yes", "true")):
                        continue
                    if user in S1563_NAMED or c.execute("SELECT 1 FROM %s WHERE username=? AND active=1" % t["table"],
                                                         (user,)).fetchone():
                        out[t["name"]] = True
                except Exception:                        # noqa: BLE001 -- a module not installed: its tile not drawn
                    continue
        finally:
            c.close()
    except Exception:                                    # noqa: BLE001 -- fail closed
        return {}
    return out


_s1563_visible_before = _visible_sections


def _s1563_visible(role, pc, user=""):
    out = _s1563_visible_before(role, pc, user)
    try:
        u = (user or "").strip().lower()
        if not u:
            return out
        own = u == S1563_OWNER
        ok = None if own else _s1563_open_for(u)
        only = _only_for(user)
        have = set(t.get("name") for _g, ts in out for t in ts)
        add = []
        for t in S1563_TILES:
            if t["name"] in have or (only is not None and t["name"] not in only):
                continue
            if own or ok.get(t["name"]):
                add.append({"icon": t["icon"], "name": t["name"], "desc": t["own_desc"] if own else t["desc"], "live": True,
                            "url": t["own_url"] if own else t["url"], "roles": [], "group": S1563_GROUP, "s1563": True})
        if add:
            if any(g == S1563_GROUP for g, _ts in out):
                out = [(g, (list(ts) + add) if g == S1563_GROUP else ts) for g, ts in out]
            else:
                out = list(out) + [(S1563_GROUP, add)]
    except Exception as _ex:                             # noqa: BLE001 -- the home as before, and said
        import sys as _s1563_sys                         # noqa: PLC0415
        _s1563_sys.stderr.write("portal S1563: the OT tiles were not added: %s\n" % _ex)
    return out


_s1563_s444_before = _s444_home


def _s1563_s444(who, role, sections):
    """S444 shows a staff login with no granted tile 'no work set'. An OT tile is his grant (his list on the OT page): a login whose only
    work is OT keeps its OT tiles and its own punch page, nothing else changes."""
    out = _s1563_s444_before(who, role, sections)
    try:
        if out.get("nowork"):
            mine = [(g, [t for t in items if t.get("s1563") or t["name"] in S444_OWN_TILES]) for g, items in sections]
            mine = [(g, items) for g, items in mine if items]
            if any(t.get("s1563") for _g, items in mine for t in items):
                out["sections"] = mine
                out["nowork"] = False
    except Exception:                                    # noqa: BLE001
        pass
    return out


try:
    _visible_sections = _s1563_visible
    _s444_home = _s1563_s444
except Exception as _ex_s1563:                           # noqa: BLE001
    import sys as _s1563_sys2                            # noqa: PLC0415
    _s1563_sys2.stderr.write("portal S1563: not wired: %s\n" % _ex_s1563)
# ================================================================ S1563 end
