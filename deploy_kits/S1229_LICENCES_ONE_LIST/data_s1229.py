#!/usr/bin/env python3
"""data_s1229.py -- S1229's data step, run by the installer AFTER the new files are placed: licences.heal_s1229 on the live database
under one write lock (BEGIN IMMEDIATE), then the renewals state file rewritten. --dry: what it would change, nothing written.
The last line is 'DATA: <n> change(s)'.
    ASSETS_DB=<assets.db> python3 -B data_s1229.py --app <the app folder> [--dry]"""
import os, sys
ARGS = sys.argv[1:]
APP = ARGS[ARGS.index("--app") + 1]
DRY = "--dry" in ARGS
sys.path.insert(0, APP)
os.chdir(APP)
import asset_register as ar                                          # noqa: E402  (mounts the renewals list and licences.py)
import sqlite3                                                       # noqa: E402
LI = sys.modules.get("licences")
RN = sys.modules.get("renewals_one")
if LI is None or not LI.MOUNTED:
    print("DATA FAILED: licences.py is not mounted")
    sys.exit(1)
db = sqlite3.connect(ar.DB_PATH, timeout=60, isolation_level=None)
db.row_factory = sqlite3.Row
db.execute("BEGIN IMMEDIATE")
try:
    n, lines = LI.heal_s1229(db, dry=DRY)
    if DRY:
        db.execute("ROLLBACK")
    else:
        db.execute("COMMIT")
except Exception as ex:                                              # noqa: BLE001
    db.execute("ROLLBACK")
    print("DATA FAILED: %r (nothing written)" % ex)
    sys.exit(1)
if not DRY:
    RN._state_quiet(db)
print("\n".join(lines))
