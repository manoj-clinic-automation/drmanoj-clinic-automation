#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1304.py -- install 2 (S1304 . S1305 . S1306), step [5/6]: on a COPY of the live lab.db -- the new table made,
the open home bookings counted, the switch read (off until his word), the default logins looked up in the portal's
tile_grants.json. Counts only; nothing written to the live files.
  python3 live_s1304.py <finance dir> <live lab.db> <scratch dir> [tile_grants.json]   -> 'LIVE ok' last, exit 0."""
import json
import os
import sqlite3
import sys

FIN, LIVE_DB, SCR = sys.argv[1], sys.argv[2], sys.argv[3]
TG = sys.argv[4] if len(sys.argv) > 4 else "/root/portal/tile_grants.json"
COPY = os.path.join(SCR, "lab_copy_s1304.db")
src = sqlite3.connect("file:%s?mode=ro" % LIVE_DB, uri=True, timeout=30)
dst = sqlite3.connect(COPY)
src.backup(dst)
src.close()
dst.close()
os.environ["LAB_DB"] = COPY
sys.path.insert(0, FIN)
import lab_collect as C                                                    # noqa: E402

c = C.con()
try:
    t = C.J.today()
    home = C.home_bookings(c, C.since(7), None)
    n_tab = c.execute("SELECT COUNT(*) FROM lab_collect").fetchone()[0]
    alerts = C.home_alerts(c)
finally:
    c.close()
os.remove(COPY)
print("   lab_collect made on the copy (%d rows) . open home bookings %d . alerts raised with the switch as it is %d" % (
    n_tab, len(home), alerts))
try:
    users = set(k.lower() for k in (json.load(open(TG, encoding="utf-8")).get("users") or {}))
except Exception as ex:                                                    # noqa: BLE001
    users = None
    print("   WARN the portal's logins not read (%s)" % type(ex).__name__)
if users is not None:
    for what, lst in (("collectors", C.DEF_COLLECT), ("centres", C.DEF_CENTRE), ("DTH", C.DEF_DTH)):
        miss = [x for x in lst.split(",") if x not in users]
        print("   %-10s %s%s" % (what, lst, ("  -- WARN not a portal login: %s" % ",".join(miss)) if miss else "  (all logins there)"))
if n_tab != 0:
    print("LIVE red: lab_collect already holds rows on a first install")
    sys.exit(1)
print("LIVE ok")
