"""gate_s1156.py -- S1156 [2/6]: READ-ONLY proof that the kit's veh_papers.py reads the LIVE Renewals rows for every live vehicle.
usage: gate_s1156.py <finance.db> <assets.db> <renewals_one.py> <the kit's veh_papers.py> [min dated]
Both databases are opened read-only. Prints one line; exit 0 only when every active Monthly-jobs vehicle has its vehicle on the
Renewals list and at least <min dated> (default 10, the count on 07-Dec) of its papers carry a Renewals date."""
import datetime as dt
import importlib.util
import sqlite3
import sys

FDB, ADB, RO, VPP = sys.argv[1:5]
MIN = int(sys.argv[5]) if len(sys.argv) > 5 else 10
PAPERS = (("pollution", "Pollution kaagaz", "Pollution"), ("insurance", "Insurance kaagaz", "Insurance"), ("rc", "RC", "RC"))
spec = importlib.util.spec_from_file_location("_g1156_vp", VPP)
VP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(VP)
VP.RENEWALS_PY, VP.ASSETS_DB = RO, ADB
con = sqlite3.connect("file:%s?mode=ro" % FDB, uri=True)
con.row_factory = sqlite3.Row


def vehicles(c, active_only=True):
    return list(c.execute("SELECT * FROM mj_vehicle" + (" WHERE active=1" if active_only else "") + " ORDER BY active DESC, pos, id"))


bad = []
a = VP.adb()
try:
    for v in vehicles(con):
        k = VP.vkey_of(v["name"])
        if not k:
            bad.append("%s: no Renewals key" % v["name"])
        elif VP.rm_vehicle(a, k) is None:
            bad.append("%s: %s not an active vehicle on the Renewals side" % (v["name"], k))
finally:
    a.close()
rows = VP.paper_rows(con, dt.date.today(), vehicles, PAPERS, strict=True)
dated = sum(1 for r in rows if r["expiry"])
print("gate: %d vehicles . %d papers . %d dated on the Renewals list (need %d)%s"
      % (len(vehicles(con)), len(rows), dated, MIN, (" . " + " ; ".join(bad)) if bad else ""))
sys.exit(1 if bad or dated < MIN else 0)
