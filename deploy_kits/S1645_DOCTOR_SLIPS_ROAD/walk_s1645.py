#!/usr/bin/env python3
"""walk_s1645.py -- S1645_DOCTOR_SLIPS_ROAD: the doctor's 'slips-book' and 'road' checks, on a COPY of finance.db and made-up logs.
    walk_s1645.py <dir with doctor_core.py (+ the finance files)> <dir with S1644's slip_log.py> <a finance.db to COPY>
Last line: RESULT S1645 n/m."""
import importlib, os, shutil, sqlite3, sys, tempfile
D, SLD, SRC = (os.path.abspath(x) for x in sys.argv[1:4])
W = tempfile.mkdtemp(prefix="w1645_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT S1645 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
def copy(name):
    p = os.path.join(W, name); s = sqlite3.connect(SRC); d = sqlite3.connect(p); s.backup(d); d.close(); s.close()
    c = sqlite3.connect(p); c.row_factory = sqlite3.Row; return c
os.environ["DOCTOR_NOW"] = "2026-12-27 08:00:00"
os.environ["DOCTOR_BUNDLE_LOG"] = os.path.join(W, "code_bundle.log")
sys.path.insert(0, D)
DC = importlib.import_module("doctor_core")
if not hasattr(DC, "check_slips"):
    ok("the doctor carries the two checks", False, "no check_slips in this doctor_core.py"); fin()
t = DC.now()
c0 = copy("unkeyed.db"); c0.execute("DROP TABLE IF EXISTS slip_book_log"); c0.commit()      # as before S1644, whatever the copy
try:
    DC.check_slips(c0, t); g = "read"
except DC.Blind as b:
    g = "Blind: %s" % b
ok("D01 before S1644's key: the check is blind and says why", g.startswith("Blind") and "S1644" in g, g)
sys.path.insert(0, SLD); SL = importlib.import_module("slip_log")
c = copy("keyed.db"); SL._schema_done = False; SL.ensure(c)
items, src = DC.check_slips(c, t)
ok("D02 the live shape after S1644 (26-Dec copy): nothing found", items == [], items)
c.execute("UPDATE slip SET book_id=0 WHERE id=(SELECT MAX(id) FROM slip WHERE state='ok')"); c.commit()
items, _ = DC.check_slips(c, t)
ok("D03 a live slip without its book -> S2 'no book'", [(i["key"], i["severity"]) for i in items] == [("no book", "S2")], items)
c.execute("UPDATE slip SET book_id=(SELECT book_id FROM slip_book WHERE series='opd') WHERE book_id=0 AND series='opd'")
c.execute("UPDATE slip SET book_id=(SELECT book_id FROM slip_book WHERE series='xp') WHERE book_id=0 AND series='xp'"); c.commit()
c.execute("INSERT INTO slip_book_log(series, first_no, last_no, began_day) VALUES ('opd', 1, 2, '2026-12-26')"); c.commit()
items, _ = DC.check_slips(c, t)
ok("D04 two open OPD books -> S2 'open opd'", [(i["key"], i["severity"]) for i in items] == [("open opd", "S2")], items)
c.execute("DELETE FROM slip_book_log WHERE first_no=1 AND last_no=2"); c.commit()
m = c.execute("SELECT MAX(slip_no) FROM slip WHERE series='opd' AND state<>'void' AND book_id=(SELECT book_id FROM slip_book WHERE series='opd')").fetchone()[0]
c.execute("UPDATE slip_book SET last_no=? WHERE series='opd'", (m,)); c.execute("UPDATE slip_book_log SET last_no=? WHERE id=(SELECT book_id FROM slip_book WHERE series='opd')", (m,)); c.commit()
items, _ = DC.check_slips(c, t)
ok("D05 the OPD book written to its last number -> S3 'full opd' with the desk's address", [(i["key"], i["severity"]) for i in items] == [("full opd", "S3")]
   and "slips/desk" in items[0].get("need", ""), items)
c.execute("UPDATE slip_book SET last_no=18800 WHERE series='opd'"); c.commit()
items, _ = DC.check_slips(c, t)
ok("D06 the pointer and its book row disagree -> S2 'pointer opd'", ("pointer opd", "S2") in [(i["key"], i["severity"]) for i in items], items)
c.execute("UPDATE slip_book_log SET last_no=18800 WHERE id=(SELECT book_id FROM slip_book WHERE series='opd')"); c.commit()
c.execute("DROP INDEX slip_live_no_book")
r = c.execute("SELECT * FROM slip WHERE state='ok' AND series='opd' ORDER BY id DESC LIMIT 1").fetchone()
c.execute("INSERT INTO slip(series, slip_no, day, state, book_id) VALUES ('opd', ?, ?, 'ok', ?)", (r["slip_no"], r["day"], r["book_id"])); c.commit()
items, _ = DC.check_slips(c, t)
ok("D07 a number twice inside one book -> S1 'twice'", ("twice", "S1") in [(i["key"], i["severity"]) for i in items], items)
ok("D08 no patient field in any evidence (no clinic ID, no 10-digit number)", all(r["clinic_id"] not in str(i) for i in items) and
   not any(__import__("re").search(r"\d{10}", str(i)) for i in items))
c.close()
L = os.environ["DOCTOR_BUNDLE_LOG"]
def log(text):
    open(L, "w").write(text)
log("[2026-12-27 01:35:18] shipped -> code_nightly.tar.gz . 14 bytes . md5 x . verified by read-back\n[2026-12-27 01:35:30] S758 shipped -> code_money_road.tar.gz . 253333 bytes . md5 y\n[2026-12-27 01:35:30] S1638 code_money_road.tar.gz : 7 files\n")
items, src = DC.check_road(t)
ok("R01 the road shipped after the night's bundle -> nothing, the source time is the bundle's", items == [] and src == "2026-12-27 01:35:18", (items, src))
log("[2026-12-27 01:35:18] shipped -> code_nightly.tar.gz . 14 bytes\n[2026-12-27 01:35:30] S758 WARNING: slot code_money_road.tar.gz missing in the Drive folder -- id 1234567890abc\n")
items, _ = DC.check_road(t)
ok("R02 its WARNING line -> S3 'money road' carrying the line, numbers of 6+ digits masked", [(i["key"], i["severity"]) for i in items] == [("money road", "S3")]
   and "missing" in items[0]["evidence"] and "1234567890" not in items[0]["evidence"], items)
log("[2026-12-27 01:35:18] shipped -> code_nightly.tar.gz . 14 bytes\n[2026-12-27 01:35:30] S758 shipped -> finance_summary.json\n")
items, _ = DC.check_road(t)
ok("R03 a bundle from 27-Dec with no S1638 line -> S3 (an older code_bundle.py)", [(i["key"], i["severity"]) for i in items] == [("money road", "S3")], items)
log("[2026-12-26 01:35:18] shipped -> code_nightly.tar.gz . 14 bytes\n[2026-12-26 01:35:30] S758 shipped -> finance_summary.json\n")
items, _ = DC.check_road(t)
ok("R04 the 26-Dec bundle (before S1638's first night) -> nothing", items == [], items)
log("[2026-12-27 01:35:18] shipped -> code_nightly.tar.gz\n[2026-12-27 01:35:30] S1638 code_money_road.tar.gz : 7 files\n[2026-12-28 01:35:18] shipped -> code_nightly.tar.gz\n[2026-12-28 01:35:29] S1638 WARNING: the money road was not shipped: OSError\n")
items, _ = DC.check_road(t)
ok("R05 only the LAST night counts (28-Dec's WARNING after 27-Dec's good night)", len(items) == 1 and "OSError" in items[0]["evidence"], items)
os.remove(L)
try:
    DC.check_road(t); g = "read"
except DC.Blind as b:
    g = "Blind: %s" % b
ok("R06 no log -> blind, said", g.startswith("Blind") and "cannot be read" in g, g)
log("[2026-12-27 01:35:18] shipped -> code_nightly.tar.gz\n[2026-12-27 01:35:30] S1638 code_money_road.tar.gz : 7 files\n")
cc = copy("run.db"); SL._schema_done = False; SL.ensure(cc)
said = DC.run_all(cc, t, only=("slips-book", "road"))
rows = {r[0]: r[1] for r in cc.execute('SELECT "check", ok FROM clinic_check')}
ok("R07 run_all writes both checks' marks (ok)", rows.get("slips-book") == 1 and rows.get("road") == 1, (said, rows))
ok("R08 the card names them", "'slips-book':'The parchi books'" in open(os.path.join(D, "doctor_core.py")).read() and "road:'The money road" in open(os.path.join(D, "doctor_core.py")).read())
cc.close()
fin()
