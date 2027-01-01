#!/usr/bin/env python3
"""look_s1792.py <finance folder> <a COPY of finance.db> (ASSETS_DB = a copy of the scans) -- which bills turn to Amir today. Dealers and bill numbers only."""
import os, sqlite3, sys
R = os.path.abspath(sys.argv[1]); sys.path.insert(0, R); os.chdir(R); sys.dont_write_bytecode = True
import purchase_app as pa; pa._assets_db = os.environ["ASSETS_DB"]
import scan_register as S
con = sqlite3.connect("file:%s?mode=ro" % sys.argv[2], uri=True); con.row_factory = sqlite3.Row
n, out = 0, []
for m in S._s738_counted_months(con):
    for x in S.register(con, m)["rows"]:
        n += 1
        if x["state"] == "wrong_entry":
            out.append("%s %s (%s: paper %s, Marg %s)" % (x["supplier"], x["bill_no"], x["s1792"]["kind"], x["s1792"]["paper"], x["s1792"]["marg"]))
print("RED %d bills would turn: %s" % (len(out), "; ".join(out)) if len(out) > 4 else "OK %d of %d bills turn to Amir: %s" % (len(out), n, "; ".join(out) or "-"))
