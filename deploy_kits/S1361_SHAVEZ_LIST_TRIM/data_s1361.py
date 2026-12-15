#!/usr/bin/env python3
"""data_s1361.py <finance.db> do|undo -- S1361's two audited data changes, on his words of 15-Dec-2026 11:12. Counts only; safe to run twice.
(1) record_setting xray_chase_from 2026-10-01 -> 2026-11-01: an October X-ray with no photo is not chased any more ("no longer needed").
(2) the open ask for the sale report of 08 to 10-Nov is closed ("already done"; the day files of 9 to 11-Nov are there)."""
import datetime as dt, json, sqlite3, sys
con = sqlite3.connect(sys.argv[1], timeout=30); con.row_factory = sqlite3.Row
now = dt.datetime.now().replace(microsecond=0); HOW = "the owner 15-Dec-2026: already done (S1361)"
def log(t, i, a, b, c):
    con.execute("INSERT INTO audit_log (table_name, row_id, action, before_json, after_json, by_whom, at) VALUES (?,?,?,?,?,'manoj',?)", (t, i, a, json.dumps(b), json.dumps(c), now.isoformat(sep=" ")))
has = lambda t: con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone()
a, b = ("2026-10-01", "2026-11-01") if sys.argv[2] == "do" else ("2026-11-01", "2026-10-01")
n1 = con.execute("UPDATE record_setting SET value=? WHERE key='xray_chase_from' AND value=?", (b, a)).rowcount
if n1:
    log("record_setting", 0, "s1361_xray_chase_from", {"value": a}, {"value": b})
n2 = 0
if has("marg_watch_report"):
    if sys.argv[2] == "do":
        ids = [r[0] for r in con.execute("SELECT id FROM marg_watch_report WHERE closed_at IS NULL AND kind='SALE' AND day_from='2026-11-08' AND day_to='2026-11-10'")]
        for i in ids:
            n2 += con.execute("UPDATE marg_watch_report SET closed_at=?, closed_how=? WHERE id=?", (now.isoformat(sep=" "), HOW, i)).rowcount; log("marg_watch_report", i, "s1361_ask_closed", {"closed_at": None}, {"closed_how": HOW})
    else:
        n2 = con.execute("UPDATE marg_watch_report SET closed_at=NULL, closed_how=NULL WHERE closed_how=?", (HOW,)).rowcount
con.commit()
v = con.execute("SELECT value FROM record_setting WHERE key='xray_chase_from'").fetchone()
print("DATA S1361 ok: X-rays with no photo chased from %s (%d changed) . sale-report asks changed %d" % (v[0] if v else "-", n1, n2)); con.close()
