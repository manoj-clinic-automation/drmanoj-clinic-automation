#!/usr/bin/env python3
"""look_s1791.py <finance folder> <a COPY of finance.db> (ASSETS_DB = a copy of the scans) -- which scans would stand in the red line today. Stamps only."""
import os, sqlite3, sys
R = os.path.abspath(sys.argv[1]); sys.path.insert(0, R); os.chdir(R); sys.dont_write_bytecode = True
import purchase_app as pa; pa._assets_db = os.environ["ASSETS_DB"]
import scan_register as S, wrong_paper as W
con = sqlite3.connect(sys.argv[2]); con.row_factory = sqlite3.Row
a = len(S.asset_scans(con)); W.find(con, True); L = [r for r in W._all(con) if not r["answer"]]; b = len(S.asset_scans(con))
ok = a > 0 and len(L) <= 6 and a - b == len(L)
print("%s %d of %d scans: %s" % ("OK" if ok else "RED", len(L), a, ", ".join("%s (%s)" % (r["stamp"], str(r["by_name"] or "").split(" (")[0]) for r in L) or "-"))
