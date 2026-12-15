#!/usr/bin/env python3
"""data_s1359.py <finance dir> <finance.db> close|reopen -- S1359's audited data step (counts only). Safe to run twice."""
import json, sqlite3, sys
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
import records as R
con = sqlite3.connect(sys.argv[2], timeout=30); con.row_factory = sqlite3.Row
def log(action, row):
    con.execute("INSERT INTO audit_log (table_name, row_id, action, before_json, after_json, by_whom, at) VALUES ('record_wa',0,?,?,?,'manoj',?)",
                (action, json.dumps({"state": "saved"}), json.dumps(row), R._stamp()))
if sys.argv[3] == "close":
    ids = R.s1359_close(con)
    if ids:
        log("s1359_close_all", {"n": len(ids), "rows": ids, "why": "his word 15-Dec-2026 09:51: close all WhatsApp photos"})
    con.commit(); print("DATA S1359 ok: closed %d . Patient records now: %s" % (len(ids), R.check_line(con)[0]))
else:
    n = R.s1359_reopen(con)
    if n:
        log("s1359_reopen", {"n": n})
    con.commit(); print("DATA S1359 ok: reopened %d" % n)
con.close()
