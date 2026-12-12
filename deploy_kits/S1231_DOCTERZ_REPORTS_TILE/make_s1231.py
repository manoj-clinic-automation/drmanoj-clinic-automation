#!/usr/bin/env python3
"""make_s1231.py -- S1231_DOCTERZ_REPORTS_TILE (the parent, S663, 12-Dec-2026; his word 16:35 IST 'need flow from portal' for the Docterz
reports page): remakes the TO files from the live FROM bytes.
portal.py c8a2b261 (S1224's TO): one block before __main__ -- the 'Docterz reports' tile (roles none; granted by name to manoj, also in
the fallback dict) last in his 'Docterz & clinic day' folder, opening /finance/console/docterz-reports (the one door for any Docterz
CSV: consultation report, follow-up log, clinical data report, patient list -- its own gate is the owner console's, unchanged); that
folder's line names 'reports upload'. tile_grants.json v54 199f8b80: manoj's 'extra' + "Docterz reports", version 55, one sentence on
_note -- written in its usual shape (indent 1, UTF-8, a closing newline); every other byte as it was.
Usage: make_s1231.py <live portal.py> <live tile_grants.json> <out dir>"""
import hashlib
import json
import os
import sys

PIN = {"portal.py": "c8a2b261", "tile_grants.json": "199f8b80"}
NAME = "Docterz reports"
BLK = '''

# ================================================================ S1231 (the parent, S663, 12-Dec-2026; his word 16:35 IST: the Docterz
# reports page 'is buried deep -- need flow from portal'): HIS 'DOCTERZ REPORTS' TILE -- last in his Docterz & clinic day folder, opening
# the one door for any Docterz CSV (/finance/console/docterz-reports, S897: consultation report, follow-up log, clinical data report,
# patient list; any period, any file name). No role carries it: granted by name to manoj in tile_grants.json v55 (and in the fallback
# dict, so a lost grants file still shows it to him); every other login never sees it. The page's own gate (the owner console's) is
# unchanged. His folder's line names the upload. A fault here: the home as before, and said.
S1231_TILE = {"icon": "\\U0001F4E5", "name": "Docterz reports", "desc": "Upload a Docterz report \\u00b7 clinical data \\u00b7 any period",
              "live": True, "url": "/finance/console/docterz-reports", "roles": []}
S1231_GROUP = "Docterz & clinic day"


def _s1231_add_tile():
    if any(t.get("name") == S1231_TILE["name"] for t in TILES):
        return
    t = dict(S1231_TILE, roles=[], group=S1231_GROUP)
    _TILE_GROUP[t["name"]] = S1231_GROUP
    TILES.append(t)
    USER_TILE_EXTRA.setdefault("manoj", set()).add(t["name"])


try:
    _s1231_add_tile()
    S1110_GROUP_DESC_EN[S1231_GROUP] = "Collections \\u00b7 morning match \\u00b7 physio \\u00b7 petty \\u00b7 reports upload"
except Exception as _ex_s1231:                           # noqa: BLE001 -- the home as before, and said
    import sys as _s1231_sys                             # noqa: PLC0415
    _s1231_sys.stderr.write("portal S1231: the Docterz reports tile was not added: %s\\n" % _ex_s1231)
'''
NOTE = (" S1231 v55 (the parent S663, 12-Dec-2026, his word 16:35): the NEW tile 'Docterz reports' (/finance/console/docterz-reports,"
        " the one door for Docterz CSVs) granted to manoj by name, in Docterz & clinic day. No other login is changed.")
MAIN = '\n\nif __name__ == "__main__":\n'


def rd(path, name):
    b = open(path, "rb").read()
    h = hashlib.md5(b).hexdigest()[:8]
    if h != PIN[name]:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (name, h, PIN[name]))
    return b.decode("utf-8")


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: make_s1231.py <live portal.py> <live tile_grants.json> <out dir>")
    p = rd(sys.argv[1], "portal.py")
    if "S1231_TILE" in p:
        sys.exit("REFUSED: portal.py already carries S1231")
    if p.count(MAIN) != 1:
        sys.exit("REFUSED: the __main__ anchor is found %d times" % p.count(MAIN))
    if "S1110_GROUP_DESC_EN[S1231_GROUP]" in p or '"Docterz & clinic day": "' in p.split("S1110_GROUP_DESC_EN = ", 1)[-1][:400]:
        sys.exit("REFUSED: the folder's English line is already set elsewhere")
    p = p.replace(MAIN, BLK + MAIN, 1)
    raw = rd(sys.argv[2], "tile_grants.json")
    d = json.loads(raw)
    if json.dumps(d, indent=1, ensure_ascii=False) + "\n" != raw:
        sys.exit("REFUSED: tile_grants.json is not in its usual shape (indent 1, UTF-8)")
    if d.get("version") != 54:
        sys.exit("REFUSED: tile_grants.json is version %r, not 54" % d.get("version"))
    m = d["users"]["manoj"]
    if NAME in (m.get("extra") or []) or NAME in (m.get("mask") or []) or (m.get("only") and NAME not in m["only"]):
        sys.exit("REFUSED: manoj already names %s (or an 'only' list would hide it)" % NAME)
    m.setdefault("extra", []).append(NAME)
    d["version"] = 55
    d["_note"] = str(d.get("_note") or "") + NOTE
    os.makedirs(sys.argv[3], exist_ok=True)
    open(os.path.join(sys.argv[3], "portal.py"), "w", encoding="utf-8", newline="\n").write(p)
    open(os.path.join(sys.argv[3], "tile_grants.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print("made portal.py %s tile_grants.json %s" % tuple(
        hashlib.md5(open(os.path.join(sys.argv[3], n), "rb").read()).hexdigest()[:8] for n in ("portal.py", "tile_grants.json")))


if __name__ == "__main__":
    main()
