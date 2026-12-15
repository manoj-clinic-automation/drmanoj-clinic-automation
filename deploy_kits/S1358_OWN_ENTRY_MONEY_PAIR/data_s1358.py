#!/usr/bin/env python3
"""data_s1358.py <finance dir> <finance.db> -- S1358's data step, through the placed files' own functions, every change audited:
(1) the owner's own entries still waiting are approved in his name (XP 1700 of 11-Dec); (2) the last 14 days and every day with an
open bank flag are matched again on the new reading. Prints counts only. Safe to run twice."""
import json, sqlite3, sys
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import slip_adjust as SA, clinic_money as CM
con = sqlite3.connect(sys.argv[2], timeout=30); con.row_factory = sqlite3.Row
def audit(c, table, row_id, action, before=None, after=None, who=""):
    c.execute("INSERT INTO audit_log (table_name, row_id, action, before_json, after_json, by_whom, at) VALUES (?,?,?,?,?,?,?)",
              (table, row_id, action, json.dumps(before) if before is not None else None, json.dumps(after) if after is not None else None, who, CM._stamp()))
SA._audit = audit
q = lambda: con.execute("SELECT COUNT(*) FROM clinic_money_flag WHERE code IN ('not_in_bank','bank_extra') AND status NOT IN ('reconciled','cleared')").fetchone()[0]
CM._ensure(con)
n = SA.settle_owner_waiting(con); b = q(); r = CM.money_sync(con, 14)
mine = [x for x in SA.pending(con) if SA.is_owner(con, x["made_by"])]
print("DATA S1358 ok: own entries settled %d, still waiting %d . bank flags open %d -> %d (%d days read)" % (len(n), len(mine), b, q(), len(r)))
con.close()
