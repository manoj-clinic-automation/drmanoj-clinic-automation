#!/usr/bin/env python3
"""make_s1144.py -- S1144_VEHICLES_TILE (the parent, S640, 06-Dec-2026): remakes the TO files from the live FROM bytes.
portal.py 5421ed9d (S1116's TO): one block before __main__ (the Vehicles tile, roles none, granted by name to manoj; his Assets &
papers folder line). tile_grants.json v51 71d4aaa8 (S1110's TO): manoj's 'extra' + "Vehicles", version 52, one sentence on _note --
written in its usual shape (indent 1, UTF-8, a closing newline); every other byte as it was.
Usage: make_s1144.py <live portal.py> <live tile_grants.json> <out dir>"""
import hashlib
import json
import os
import sys

PIN = {"portal.py": "5421ed9d", "tile_grants.json": "71d4aaa8"}
BLK = '''

# ================================================================ S1144 (S640, 06-Dec-2026; the S638 plan s2, his mock-up v6 FINAL, 'Okay' 19:03
# IST): HIS VEHICLES TILE -- in his Assets & papers folder, opening the Scan App's Vehicles page (/scanapp/rm/vehicles: five vehicles,
# their papers, petrol, battery; live since S1120). No role carries it: granted by name to manoj in tile_grants.json v52 (and in the
# fallback dict, so a lost grants file still shows it to him); every other login never sees it. His folder's line names it. The page's
# own gate is the Scan App's, unchanged. The morning line under the tile comes with S1145. A fault here: the home as before.
S1144_TILE = {"icon": "\\U0001F697", "name": "Vehicles", "desc": "Five vehicles \\u00b7 papers \\u00b7 petrol \\u00b7 battery",
              "live": True, "url": "/scanapp/rm/vehicles", "roles": []}
S1144_GROUP = "Assets & papers"


def _s1144_add_tile():
    if any(t.get("name") == S1144_TILE["name"] for t in TILES):
        return
    t = dict(S1144_TILE, roles=[], group=S1144_GROUP)
    _TILE_GROUP[t["name"]] = S1144_GROUP
    TILES.append(t)
    USER_TILE_EXTRA.setdefault("manoj", set()).add(t["name"])


try:
    _s1144_add_tile()
    S1110_GROUP_DESC_EN[S1144_GROUP] = "Forms \\u00b7 asset register \\u00b7 procedure room \\u00b7 vehicles"
except Exception as _ex_s1144:                           # noqa: BLE001 -- the home as before, and said
    import sys as _s1144_sys                             # noqa: PLC0415
    _s1144_sys.stderr.write("portal S1144: the Vehicles tile was not added: %s\\n" % _ex_s1144)
'''
NOTE = (" S1144 v52 (S640, 06-Dec-2026, the parent; the S638 plan s2, his mock-up v6 FINAL): the NEW tile 'Vehicles' (/scanapp/rm/vehicles,"
        " the Scan App's page) granted to manoj by name, in his Assets & papers folder. No other login is changed.")
MAIN = '\n\nif __name__ == "__main__":\n'


def rd(path, name):
    b = open(path, "rb").read()
    h = hashlib.md5(b).hexdigest()[:8]
    if h != PIN[name]:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (name, h, PIN[name]))
    return b.decode("utf-8")


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: make_s1144.py <live portal.py> <live tile_grants.json> <out dir>")
    p = rd(sys.argv[1], "portal.py")
    if "S1144_TILE" in p:
        sys.exit("REFUSED: portal.py already carries S1144")
    if p.count(MAIN) != 1:
        sys.exit("REFUSED: the __main__ anchor is found %d times" % p.count(MAIN))
    p = p.replace(MAIN, BLK + MAIN, 1)
    raw = rd(sys.argv[2], "tile_grants.json")
    d = json.loads(raw)
    if json.dumps(d, indent=1, ensure_ascii=False) + "\n" != raw:
        sys.exit("REFUSED: tile_grants.json is not in its usual shape (indent 1, UTF-8)")
    if d.get("version") != 51:
        sys.exit("REFUSED: tile_grants.json is version %r, not 51" % d.get("version"))
    m = d["users"]["manoj"]
    if "Vehicles" in (m.get("extra") or []) or "Vehicles" in (m.get("mask") or []):
        sys.exit("REFUSED: manoj already names Vehicles")
    m.setdefault("extra", []).append("Vehicles")
    d["version"] = 52
    d["_note"] = str(d.get("_note") or "") + NOTE
    os.makedirs(sys.argv[3], exist_ok=True)
    open(os.path.join(sys.argv[3], "portal.py"), "w", encoding="utf-8", newline="\n").write(p)
    open(os.path.join(sys.argv[3], "tile_grants.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print("made portal.py %s tile_grants.json %s" % tuple(
        hashlib.md5(open(os.path.join(sys.argv[3], n), "rb").read()).hexdigest()[:8] for n in ("portal.py", "tile_grants.json")))


if __name__ == "__main__":
    main()
