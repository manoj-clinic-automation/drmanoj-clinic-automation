#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""grants_s1320.py -- S1320_LAB_GO_LIVE (NK Pathology, session 701, 14-Dec-2026; his 'PORTAL TILES ?' 08:09). THE
PARENT'S /root/portal/tile_grants.json (PLANNED line planned_S701_tiles): the 'Lab' tile granted by name to the people
who work the new lab pages. The tile (portal.py S1203, /finance/lab/subah) already sends each login to its own page.
Nothing else in the file changes: 'Lab' added to each listed user's 'extra' (once), 'version' + 1, the same layout.
  python3 grants_s1320.py check <file>              -> 'S1320 GRANTS: done' | 'S1320 GRANTS: not done' (exit 0) / bad (1)
  python3 grants_s1320.py apply <in file> <out file> -> writes the new file (the in file never touched)"""
import json
import sys

USERS = ("vikky", "shavez", "surendra", "shivani", "alisha", "sandeep", "bhawna", "manoj")
TILE = "Lab"


def dump(j):
    return json.dumps(j, indent=1, ensure_ascii=False) + "\n"


def done(j):
    return all(TILE in ((j.get("users") or {}).get(u) or {}).get("extra", []) for u in USERS)


def main(a):
    j = json.load(open(a[1], encoding="utf-8"))
    if not isinstance(j, dict) or not isinstance(j.get("users"), dict):
        print("S1320 GRANTS: the file is not a grants file")
        return 1
    if a[0] == "check":
        print("S1320 GRANTS: %s (version %s)" % ("done" if done(j) else "not done", j.get("version")))
        return 0
    if a[0] != "apply":
        return 2
    for u in USERS:
        e = j["users"].setdefault(u, {})
        x = e.setdefault("extra", [])
        if TILE in e.get("mask", []):
            print("S1320 GRANTS: %s has Lab masked -- refused" % u)
            return 1
        if TILE not in x:
            x.append(TILE)
    j["version"] = int(j.get("version") or 0) + 1
    open(a[2], "w", encoding="utf-8").write(dump(j))
    print("S1320 GRANTS: Lab added for %s; version %s" % (", ".join(USERS), j["version"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
