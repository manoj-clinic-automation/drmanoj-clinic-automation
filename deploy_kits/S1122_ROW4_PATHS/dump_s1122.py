#!/usr/bin/env python3
# dump_s1122.py -- kit S1122: one side of the side by side. args: FIN_DIR DB ASSETS OUT.json. Reads only (copies of the live data).
import json, sqlite3, sys
fin, db, adb, out = sys.argv[1:5]
sys.path.insert(0, fin)
import purchase_app as PA  # noqa: E402
PA._assets_db = adb
import scan_register as S  # noqa: E402
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
cx = S.Ctx(con)
months = sorted(set(S._s738_counted_months(con)) | {"2026-10", "2026-11", "2026-12"})
d = dict(months={}, err=[])
for m in months:
    try:
        r = S.register(con, m); g = S._s749_groups(con, r, cx)
        d["months"][m] = dict(rec=sorted(int(x["id"]) for x in g["reception"]), amir=sorted(int(x["id"]) for x in g["amir"]),
                              you=sorted(int(x["id"]) for x in g["you"]), confirm=sorted(int(x["id"]) for x in g["confirm"]),
                              typo=sorted(int(x["id"]) for x in g["amir"] if x.get("s1122_no")))
    except Exception as e:  # noqa: BLE001
        d["err"].append("%s: %r" % (m, e))
try:
    d["pend"] = sorted([x["key"], (x.get("mb") or {}).get("id"), x.get("stage"), x.get("item") or ""] for x in S.s740_pending(con))
except Exception as e:  # noqa: BLE001
    d["err"].append("pend: %r" % (e,)); d["pend"] = []
try:
    d["fixes"] = sorted([int(f["bill_id"]), f["kind"]] for f in S.s738_fixes(con))
except Exception as e:  # noqa: BLE001
    d["err"].append("fixes: %r" % (e,)); d["fixes"] = []
json.dump(d, open(out, "w"), sort_keys=True)
print("dump: months %d . pending %d . fixes %d . errors %d" % (len(d["months"]), len(d["pend"]), len(d["fixes"]), len(d["err"])))
