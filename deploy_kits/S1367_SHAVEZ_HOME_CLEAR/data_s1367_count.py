#!/usr/bin/env python3
"""data_s1367_count.py <finance.db> do|undo -- the owner 15-Dec-2026 16:17: Stock milaan is REQUIRED on Shavez's home. The doctor's 'who may count'
switch (section_count.api_access, S769) for shavez: (stockcount, maker) -- counting only -- and (stockmatch, viewer), which passes
finance_app's front gate (unit by path) and nothing else: Stock milaan's own page and every write there ask maker / checker. The unit 'stockcount' was never
in business_unit, so the switch itself failed on the foreign key: the unit row is laid too (and stays on undo). Audited."""
import datetime as dt, json, sqlite3, sys
con = sqlite3.connect(sys.argv[1], timeout=30); con.execute("PRAGMA foreign_keys = ON"); do = sys.argv[2] == "do"
now = dt.datetime.now().replace(microsecond=0).isoformat(); NOTE = "S1367 his word 15-Dec-2026 16:17: Stock milaan required for Shavez"
if do and not con.execute("SELECT 1 FROM business_unit WHERE code='stockcount'").fetchone():
    con.execute("INSERT INTO business_unit (code, name) VALUES ('stockcount', 'Stock count - who may count')")
n = 0
for unit, role in (("stockcount", "maker"), ("stockmatch", "viewer")):
    r = con.execute("SELECT id, active FROM unit_role WHERE unit=? AND lower(username)='shavez' AND role=?", (unit, role)).fetchone()
    if do and not r: con.execute("INSERT INTO unit_role (unit, username, role, active, note) VALUES (?,'shavez',?,1,?)", (unit, role, NOTE)); n += 1
    elif r and int(r[1]) != int(do): con.execute("UPDATE unit_role SET active=?, note=? WHERE id=?", (int(do), NOTE, r[0])); n += 1
if n: con.execute("INSERT INTO audit_log (table_name, row_id, action, before_json, after_json, by_whom, at) VALUES ('section_count',NULL,'access',NULL,?,'manoj',?)", (json.dumps(dict(user="shavez", on=do, kit="S1367")), now))
con.commit(); on = con.execute("SELECT COUNT(*) FROM unit_role WHERE unit IN ('stockcount','stockmatch') AND username='shavez' AND active=1").fetchone()[0] == 2; con.close()
print("DATA S1367C ok: Shavez's stock counting %s (%d changed)" % ("on" if on else "off", n))
