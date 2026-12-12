#!/usr/bin/env python3
"""make_s1224.py -- S1224_RM_TILE (Scan App S676, 12-Dec-2026; the parent's files, PLANNED line planned_S676_portal): remakes the TO
files from the live FROM bytes.
portal.py f52b1821 (S1203's TO): one block before __main__ -- the 'Repair & maintenance' tile (roles none; granted by name to manoj and
shavez, also in the fallback dict; drawn for shavez only while the Scan App's rm.quick_on is ON, read read-only from assets.db), his
Assets & papers folder line + 'repairs', and one script on the home page (the tile's line from /scanapp/rm/api/tile, kit S1225, and
'Open the full R&M page'). tile_grants.json v53 dffe6eb4: manoj's and shavez's 'extra' + "Repair & maintenance", version 54, one
sentence on _note -- written in its usual shape (indent 1, UTF-8, a closing newline); every other byte as it was.
Usage: make_s1224.py <live portal.py> <live tile_grants.json> <out dir>"""
import hashlib
import json
import os
import sys

PIN = {"portal.py": "f52b1821", "tile_grants.json": "dffe6eb4"}
NAME = "Repair & maintenance"
BLK = '''

# ================================================================ S1224 (Scan App S676, 12-Dec-2026; mock-up v3 FINAL board 0, D1364,
# https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR; his 'Build here if possible' 06:38 IST): THE 'REPAIR & MAINTENANCE' TILE -- for Dr
# Manoj and Shavez, in Assets & papers, opening the Scan App's quick log (/scanapp/rm/log: log a service in 3 taps, no bill needed).
# No role carries it: granted by name to manoj and shavez in tile_grants.json v54 (and in the fallback dict). Shavez's is drawn ONLY
# while the Scan App's switch rm.quick_on is ON (read read-only from assets.db; unreadable = not drawn) -- a tile that only refuses is
# a trap (S223, S497). One script on the home page gives the tile its line from /scanapp/rm/api/tile (S1225: '2 unpaid . upkeep due
# 14-Dec'; nothing to say or no answer = no line) and 'Open the full R&M page' (/scanapp/rm). His folder's line names repairs. Every
# other login unchanged. A fault here: the home as before, and said.
S1224_TILE = {"icon": "\\U0001F527", "name": "Repair & maintenance", "desc": "Log a service in 3 taps \\u00b7 no bill needed",
              "live": True, "url": "/scanapp/rm/log", "roles": []}
S1224_GROUP = "Assets & papers"
S1224_ASSETS_DB = os.environ.get("S1224_ASSETS_DB", "/root/assetapp/assets.db")
S1224_ALWAYS = ("manoj",)                                # the owner: the quick log is always his; anyone else only while it is ON
S1224_JS = r"""<script>/* S1224 */(function(){
var as=document.querySelectorAll('a.tile[href$="/scanapp/rm/log"]');if(!as.length)return;
Array.prototype.forEach.call(as,function(a){var tx=a.querySelector('.tx')||a;
 var f=document.createElement('div');f.className='s1224full';f.setAttribute('role','link');f.tabIndex=0;
 f.style.cssText='font-size:13px;margin-top:6px;font-weight:600;text-decoration:underline;cursor:pointer';
 f.textContent='Open the full R&M page \\u203a';
 function go(e){e.preventDefault();e.stopPropagation();var w=window.open('/scanapp/rm','_blank');if(w){w.opener=null;}}
 f.addEventListener('click',go);f.addEventListener('keydown',function(e){if(e.key==='Enter'){go(e);}});tx.appendChild(f);});
fetch('/scanapp/rm/api/tile',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(j){
 if(!j||!j.ok||!j.line)return;Array.prototype.forEach.call(as,function(a){var tx=a.querySelector('.tx')||a;
 var b=document.createElement('div');b.className='s1224line';
 b.style.cssText='display:inline-block;font-size:12px;font-weight:600;margin-top:5px;padding:2px 9px;border-radius:999px;border:1px solid currentColor';
 b.textContent=j.line;var f=tx.querySelector('.s1224full');tx.insertBefore(b,f);});
}).catch(function(){});})();</script>"""


def _s1224_quick_on():
    try:
        import sqlite3 as _s1224_sq                      # noqa: PLC0415
        c = _s1224_sq.connect("file:%s?mode=ro" % S1224_ASSETS_DB, uri=True, timeout=2)
        try:
            r = c.execute("SELECT value FROM settings WHERE key='rm.quick_on'").fetchone()
        finally:
            c.close()
        return bool(r) and str(r[0]).strip().lower() == "on"
    except Exception:                                    # noqa: BLE001 -- fail closed
        return False


def _s1224_add_tile():
    if any(t.get("name") == S1224_TILE["name"] for t in TILES):
        return
    t = dict(S1224_TILE, roles=[], group=S1224_GROUP)
    _TILE_GROUP[t["name"]] = S1224_GROUP
    TILES.append(t)
    for _u in ("manoj", "shavez"):
        USER_TILE_EXTRA.setdefault(_u, set()).add(t["name"])


def _s1224_add_js():
    global PORTAL_HTML
    if "/* S1224 */" in PORTAL_HTML:
        return
    if PORTAL_HTML.count("</body>") != 1:
        raise RuntimeError("PORTAL_HTML has %d </body>" % PORTAL_HTML.count("</body>"))
    PORTAL_HTML = PORTAL_HTML.replace("</body>", S1224_JS + "</body>", 1)


_s1224_visible_before = _visible_sections


def _s1224_visible(role, pc, user=""):
    out = _s1224_visible_before(role, pc, user)
    try:
        if (user not in S1224_ALWAYS and any(t.get("name") == S1224_TILE["name"] for _g, ts in out for t in ts)
                and not _s1224_quick_on()):
            out = [(g, [t for t in ts if t.get("name") != S1224_TILE["name"]]) for g, ts in out]
            out = [(g, ts) for g, ts in out if ts]
    except Exception:                                    # noqa: BLE001
        pass
    return out


try:
    _s1224_add_tile()
    _visible_sections = _s1224_visible
    S1110_GROUP_DESC_EN[S1224_GROUP] = "Forms \\u00b7 asset register \\u00b7 procedure room \\u00b7 vehicles \\u00b7 repairs"
    _s1224_add_js()
except Exception as _ex_s1224:                           # noqa: BLE001 -- the home as before, and said
    import sys as _s1224_sys                             # noqa: PLC0415
    _s1224_sys.stderr.write("portal S1224: the Repair & maintenance tile was not added: %s\\n" % _ex_s1224)
'''
NOTE = (" S1224 v54 (Scan App S676, 12-Dec-2026, mock-up v3 FINAL board 0): the NEW tile 'Repair & maintenance' (/scanapp/rm/log, the Scan"
        " App's quick log) granted to manoj and shavez by name, in Assets & papers; shavez's drawn only while the Scan App's rm.quick_on is"
        " ON. No other login is changed.")
MAIN = '\n\nif __name__ == "__main__":\n'


def rd(path, name):
    b = open(path, "rb").read()
    h = hashlib.md5(b).hexdigest()[:8]
    if h != PIN[name]:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (name, h, PIN[name]))
    return b.decode("utf-8")


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: make_s1224.py <live portal.py> <live tile_grants.json> <out dir>")
    p = rd(sys.argv[1], "portal.py")
    if "S1224_TILE" in p:
        sys.exit("REFUSED: portal.py already carries S1224")
    if p.count(MAIN) != 1:
        sys.exit("REFUSED: the __main__ anchor is found %d times" % p.count(MAIN))
    if p.count('S1110_GROUP_DESC_EN[S1144_GROUP] = "Forms \\u00b7 asset register \\u00b7 procedure room \\u00b7 vehicles"') != 1:
        sys.exit("REFUSED: his folder's line is not S1144's")
    p = p.replace(MAIN, BLK + MAIN, 1)
    raw = rd(sys.argv[2], "tile_grants.json")
    d = json.loads(raw)
    if json.dumps(d, indent=1, ensure_ascii=False) + "\n" != raw:
        sys.exit("REFUSED: tile_grants.json is not in its usual shape (indent 1, UTF-8)")
    if d.get("version") != 53:
        sys.exit("REFUSED: tile_grants.json is version %r, not 53" % d.get("version"))
    for u in ("manoj", "shavez"):
        m = d["users"][u]
        if NAME in (m.get("extra") or []) or NAME in (m.get("mask") or []) or (m.get("only") and NAME not in m["only"]):
            sys.exit("REFUSED: %s already names %s (or an 'only' list would hide it)" % (u, NAME))
        m.setdefault("extra", []).append(NAME)
    d["version"] = 54
    d["_note"] = str(d.get("_note") or "") + NOTE
    os.makedirs(sys.argv[3], exist_ok=True)
    open(os.path.join(sys.argv[3], "portal.py"), "w", encoding="utf-8", newline="\n").write(p)
    open(os.path.join(sys.argv[3], "tile_grants.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print("made portal.py %s tile_grants.json %s" % tuple(
        hashlib.md5(open(os.path.join(sys.argv[3], n), "rb").read()).hexdigest()[:8] for n in ("portal.py", "tile_grants.json")))


if __name__ == "__main__":
    main()
