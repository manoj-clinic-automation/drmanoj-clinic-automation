#!/usr/bin/env python3
"""step_s1371.py <assets.db> check|apply|undo [--mod <folder with stationery.py>] -- kit S1371's data step (stationery.s1371_seed / unseed): his
names per place, 'Expense copy' merged into the Anmol copy, his page ON. Once; undoable from its own record. The last line is the verdict."""
import os, sqlite3, sys
db, what = sys.argv[1], sys.argv[2]
mod = sys.argv[sys.argv.index("--mod") + 1] if "--mod" in sys.argv else "/root/assetapp"
if not os.path.isfile(db):
    sys.exit("NO DATABASE: %s" % db)
if what == "check":
    c = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=30)
    g = lambda q: (c.execute(q).fetchone() or [None])[0]
    print("STATE marker=%s items=%s issues=%s" % ("yes" if g("SELECT 1 FROM settings WHERE key='stationery.s1371_seed'") else "no",
          g("SELECT COUNT(*) FROM stationery_item WHERE active=1"), g("SELECT COUNT(*) FROM stationery_move WHERE voided_at=''")))
    sys.exit(0)
sys.path.insert(0, mod)
import stationery as ST                                               # noqa: E402
sys.exit({"apply": ST.s1371_seed, "undo": ST.s1371_unseed}[what](db))
