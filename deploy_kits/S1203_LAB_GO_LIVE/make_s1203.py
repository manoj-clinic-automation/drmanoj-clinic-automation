#!/usr/bin/env python3
"""make_s1203.py -- S1203_LAB_GO_LIVE (NK Pathology, S664, 09-Dec-2026; K3's go-live, the parent's files under PLANNED
planned_S661_k3): remakes the TO files from the live FROM bytes.
portal.py cde012ce: one block before __main__ -- the 'Lab' tile (the lab staff app, /finance/lab/subah) in Patients, no role,
granted by name to ranjit and sukhveer (also in the fallback dict), and drawn ONLY while the finance setting lab.staff.on = 1
(a tile that only refuses is a trap, S223; S497's rule) -- read-only, fail closed. tile_grants.json v52 151c1bad -> v53: sukhveer's
'extra' + "Lab"; a new entry ranjit {"mask": sukhveer's mask (Attendance, Staff Register -- the clinic's, not the lab's), "extra": ["Lab"]}; one sentence on _note; every other byte as it was (indent 1, UTF-8, newline).
Usage: make_s1203.py <live portal.py> <live tile_grants.json> <out dir>"""
import hashlib
import json
import os
import sys

PIN = {"portal.py": "cde012ce", "tile_grants.json": "151c1bad"}
LOGINS = ("ranjit", "sukhveer")
BLK = '''

# ================================================================ S1203 (NK Pathology S664, 09-Dec-2026; K3's go-live, his word 05:50 'Ranjit
# login done, stamp number set'): THE LAB TILE -- the lab staff app (/finance/lab/subah: the morning list, the discharge with its stamp
# number; lab_staff.py, S1198) for the lab staff logins ranjit and sukhveer, in Patients beside Report baaki. No role carries it:
# granted by name in tile_grants.json v53 (and in the fallback dict). Drawn ONLY while the finance setting lab.staff.on = 1, read
# read-only from finance.db (a tile that only refuses is a trap -- S223, S497); unreadable = not drawn. Every other login unchanged.
# A fault here: the home as before.
S1203_TILE = {"icon": "\\U0001F52C", "name": "Lab", "desc": "Subah ki list \\u00b7 discharge \\u00b7 stamp number",
              "live": True, "url": "/finance/lab/subah", "roles": []}
S1203_GROUP = "Patients"
S1203_FIN_DB = os.environ.get("S1203_FIN_DB", "/root/finance/finance.db")


def _s1203_lab_on():
    try:
        import sqlite3 as _s1203_sq                      # noqa: PLC0415
        c = _s1203_sq.connect("file:%s?mode=ro" % S1203_FIN_DB, uri=True, timeout=2)
        try:
            r = c.execute("SELECT value FROM setting WHERE key='lab.staff.on'").fetchone()
        finally:
            c.close()
        return bool(r) and str(r[0]).strip() == "1"
    except Exception:                                    # noqa: BLE001 -- fail closed
        return False


def _s1203_add_tile():
    if any(t.get("name") == S1203_TILE["name"] for t in TILES):
        return
    t = dict(S1203_TILE, roles=[], group=S1203_GROUP)
    _TILE_GROUP[t["name"]] = S1203_GROUP
    TILES.append(t)
    for _u in ("ranjit", "sukhveer"):
        USER_TILE_EXTRA.setdefault(_u, set()).add(t["name"])


_s1203_visible_before = _visible_sections


def _s1203_visible(role, pc, user=""):
    out = _s1203_visible_before(role, pc, user)
    try:
        if any(t.get("name") == S1203_TILE["name"] for _g, ts in out for t in ts) and not _s1203_lab_on():
            out = [(g, [t for t in ts if t.get("name") != S1203_TILE["name"]]) for g, ts in out]
            out = [(g, ts) for g, ts in out if ts]
    except Exception:                                    # noqa: BLE001
        pass
    return out


try:
    _s1203_add_tile()
    _visible_sections = _s1203_visible
except Exception as _ex_s1203:                           # noqa: BLE001 -- the home as before, and said
    import sys as _s1203_sys                             # noqa: PLC0415
    _s1203_sys.stderr.write("portal S1203: the Lab tile was not added: %s\\n" % _ex_s1203)
'''
NOTE = (" S1203 v53 (NK Pathology S664, 09-Dec-2026; K3's go-live): the NEW tile 'Lab' (/finance/lab/subah, the lab staff app)"
        " granted to ranjit (new entry, sukhveer's mask) and sukhveer by name; drawn only while lab.staff.on = 1. No other login is changed.")
MAIN = '\n\nif __name__ == "__main__":\n'


def rd(path, name):
    b = open(path, "rb").read()
    h = hashlib.md5(b).hexdigest()[:8]
    if h != PIN[name]:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (name, h, PIN[name]))
    return b.decode("utf-8")


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: make_s1203.py <live portal.py> <live tile_grants.json> <out dir>")
    p = rd(sys.argv[1], "portal.py")
    if "S1203_TILE" in p:
        sys.exit("REFUSED: portal.py already carries S1203")
    if p.count(MAIN) != 1:
        sys.exit("REFUSED: the __main__ anchor is found %d times" % p.count(MAIN))
    if "\nimport os\n" not in p and "\nimport os," not in p:
        sys.exit("REFUSED: portal.py does not import os at module level")
    p = p.replace(MAIN, BLK + MAIN, 1)
    raw = rd(sys.argv[2], "tile_grants.json")
    d = json.loads(raw)
    if json.dumps(d, indent=1, ensure_ascii=False) + "\n" != raw:
        sys.exit("REFUSED: tile_grants.json is not in its usual shape (indent 1, UTF-8)")
    if d.get("version") != 52:
        sys.exit("REFUSED: tile_grants.json is version %r, not 52" % d.get("version"))
    if "ranjit" in d["users"]:
        sys.exit("REFUSED: tile_grants.json already has an entry for ranjit")
    s = d["users"]["sukhveer"]
    if "Lab" in (s.get("extra") or []) or "Lab" in (s.get("mask") or []):
        sys.exit("REFUSED: sukhveer already names Lab")
    s.setdefault("extra", []).append("Lab")
    d["users"]["ranjit"] = {"mask": list(s.get("mask") or []), "extra": ["Lab"]}      # as sukhveer, the other lab login
    d["version"] = 53
    d["_note"] = str(d.get("_note") or "") + NOTE
    os.makedirs(sys.argv[3], exist_ok=True)
    open(os.path.join(sys.argv[3], "portal.py"), "w", encoding="utf-8", newline="\n").write(p)
    open(os.path.join(sys.argv[3], "tile_grants.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print("made portal.py %s tile_grants.json %s" % tuple(
        hashlib.md5(open(os.path.join(sys.argv[3], n), "rb").read()).hexdigest()[:8] for n in ("portal.py", "tile_grants.json")))


if __name__ == "__main__":
    main()
