#!/usr/bin/env python3
"""grants_s1369.py -- S1369 (the parent, S715, 15-Dec-2026; the owner 16:45: "Daily Sale tile - take it off Darpan's portal"):
/root/portal/tile_grants.json: 'Daily Sale' out of darpan's 'extra', version + 1, the same layout. Nothing else. The page itself
(/finance/daily) stays, and every other login keeps the tile.
  python3 grants_s1369.py check <file>               -> 'done' | 'not done'
  python3 grants_s1369.py apply|undo <in> <out>      -> writes the new file (the in file is never touched)"""
import json, sys
TILE, WHO = "Daily Sale", "darpan"


def main(a):
    raw = open(a[1], encoding="utf-8").read()
    j = json.loads(raw)
    x = j["users"][WHO]["extra"]
    if a[0] == "check":
        print("not done" if TILE in x else "done")
        return 0
    if raw.strip() != json.dumps(j, indent=1, ensure_ascii=False).strip():
        print("the file's layout is not the one this step writes -- refused")
        return 1
    if a[0] == "apply" and TILE in x:
        x.remove(TILE)
    elif a[0] == "undo" and TILE not in x:
        x.insert(1 if x and x[0] == "Kal ka hisaab" else 0, TILE)
    else:
        print("nothing to change")
        return 1
    j["version"] = int(j.get("version") or 0) + 1
    open(a[2], "w", encoding="utf-8").write(json.dumps(j, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print("version %d" % j["version"])
    return 0


sys.exit(main(sys.argv[1:]))
