"""S1234 walk -- Amir's messages.  python walk_s1234.py <finance_dir> <db_copy>   (works on a COPY of the database; changes nothing live)"""
import json, os, re, sqlite3, sys, datetime as dt, types
FIN, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, FIN)
import amir_visit as AV
IST = AV.IST
con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
AV.ensure(con); con.commit()
res = []
def ok(name, cond, why=""):
    res.append((name, bool(cond))); print("%s %s %s" % ("PASS" if cond else "FAIL", name, "" if cond else why))
FAKE_O, FAKE_A = "910000000001", "910000000002"
con.execute("INSERT INTO setting (key,value,note) VALUES ('amir_visit.wa_to',?,'walk') ON CONFLICT(key) DO UPDATE SET value=excluded.value", (FAKE_O,))
con.commit()
# A -- his report and Amir's copy, the 10-Dec visit
try:
    r = con.execute("SELECT start_json FROM amir_visit WHERE day='2026-12-10'").fetchone()
    rep = AV.build(con, "2026-12-10", json.loads(r[0]))
    t = AV.wa_text(rep)
    a = AV.amir_text(rep) if hasattr(AV, "amir_text") else ""
    ok("A1 no Batch Stock export in the list", "Batch Stock" not in t and not any(i["key"] == "batchstock" for i in rep["left"]), t)
    nret = sum(1 for i in rep["left"] if i["key"].startswith("ret:"))
    ok("A2 returns on one line, oldest first", (nret < 2 or re.search(r"Purchase returns to make in Marg: %d — " % nret, t)) and ("(oldest first)" in t or not rep["left"]), t)
    arr = [i for i in rep["left"] if i["key"].startswith("job:S927:arr:")]
    ok("A3 the order's bill says what and where", all("but the bill is not in Marg — enter it" in i["text"] for i in arr), t)
    ok("A4 Amir's copy: shop on top, day, sections, Band", a.startswith("*Sanjeevni Medicos, Rampur Garden, Bareilly*\n*10-Dec ka kaam*")
       and "*📥 Purchase bill — Marg entry*" in a and "*↩️ Purchase return — Marg mein banaiye*" in a and "Jaate samay *Band* dabaiye." in a, a[:300])
    ok("A5 Amir's copy lists every pending work", a.count("\n") > 0 and len(re.findall(r"^\d+\. ", a, re.M)) == len(rep["left"]), "")
except Exception as e:
    ok("A build", False, repr(e))
# B -- Amir's copy goes once with a report sent today; never without the switch
try:
    now = dt.datetime(2027, 1, 13, 11, 0, tzinfo=IST)
    rep["day"] = "2027-01-13"
    con.execute("INSERT OR REPLACE INTO amir_visit (day, sent_at, report_json, left_n) VALUES ('2027-01-13','2027-01-13 10:30:00',?,9)", (json.dumps(rep),))
    con.commit()
    ok("B0 the door saves masked", AV.save_amir_to(con, "manoj", "+91 00000 00002") == (True, "Saved: ending 0002"))
    ok("B0b the door refuses junk", AV.save_amir_to(con, "manoj", "abc")[0] is False)
    AV.tick(con, now); AV.tick(con, now)
    rows = con.execute("SELECT to_number, body, status FROM supplier_msg WHERE month='2027-01-13' AND vendor_norm='AMIRSELF'").fetchall()
    ok("B1 one copy to Amir, queued", len(rows) == 1 and rows[0][0] == FAKE_A and rows[0][2] == "queued" and rows[0][1].startswith("*Sanjeevni Medicos"), [tuple(x) for x in rows])
    con.execute("INSERT OR REPLACE INTO amir_visit (day, sent_at, report_json, left_n) VALUES ('2027-01-14','2027-01-14 09:00:00',?,9)", (json.dumps(rep),))
    con.execute("UPDATE setting SET value='off' WHERE key='amir_visit.amir_copy'"); con.commit()
    AV.tick(con, dt.datetime(2027, 1, 14, 9, 30, tzinfo=IST))
    ok("B2 switch off: no copy", con.execute("SELECT COUNT(*) FROM supplier_msg WHERE month='2027-01-14' AND vendor_norm='AMIRSELF'").fetchone()[0] == 0)
    con.execute("UPDATE setting SET value='on' WHERE key='amir_visit.amir_copy'"); con.commit()
    AV.tick(con, dt.datetime(2027, 1, 15, 9, 30, tzinfo=IST))
    ok("B3 a report older than 12 hours is not sent late", con.execute("SELECT COUNT(*) FROM supplier_msg WHERE month='2027-01-14' AND vendor_norm='AMIRSELF'").fetchone()[0] == 0)
except Exception as e:
    ok("B copy", False, repr(e))
# C -- bills alert: from 10:00, at 5 or more, once a day, to both
try:
    import amir_day as AD
    real = AD.state
    def fake(n):
        return lambda *a, **k: types.SimpleNamespace(scans=[dict(read_vendor="KEDAR PHARMACEUTICAL", bill_no="A%03d" % i, scan_day="2026-12-%02d" % (5 + i)) for i in range(n)])
    AD.state = fake(6)
    AV.tick(con, dt.datetime(2027, 1, 20, 9, 50, tzinfo=IST))
    q = lambda d: con.execute("SELECT ref, to_number, body FROM supplier_msg WHERE month=? AND vendor_norm='AMIRBILLS' ORDER BY ref", (d,)).fetchall()
    ok("C1 before 10:00 nothing", len(q("2027-01-20")) == 0)
    AV.tick(con, dt.datetime(2027, 1, 20, 10, 5, tzinfo=IST))
    r = q("2027-01-20")
    ok("C2 at 6 bills: him and Amir", len(r) == 2 and r[0][1] == FAKE_O and r[1][1] == FAKE_A and "Marg entry pending: 6 purchase bills" in r[0][2]
       and r[1][2].startswith("*Sanjeevni Medicos, Rampur Garden, Bareilly*") and "and 3 more" in r[0][2], [tuple(x) for x in r])
    AV.tick(con, dt.datetime(2027, 1, 20, 16, 0, tzinfo=IST))
    ok("C3 once a day", len(q("2027-01-20")) == 2)
    AD.state = fake(4)
    AV.tick(con, dt.datetime(2027, 1, 21, 10, 5, tzinfo=IST))
    ok("C4 at 4 bills nothing", len(q("2027-01-21")) == 0)
    AD.state = fake(5)
    AV.tick(con, dt.datetime(2027, 1, 21, 10, 15, tzinfo=IST))
    ok("C5 looked at most every 30 minutes", len(q("2027-01-21")) == 0)
    AV.tick(con, dt.datetime(2027, 1, 21, 10, 40, tzinfo=IST))
    ok("C6 at 5 bills, next look, it goes", len(q("2027-01-21")) == 2)
    AD.state = real
except Exception as e:
    ok("C bills", False, repr(e))
# E -- the owner's door for Amir's number
try:
    import flask, amir_day as AD2
    app = flask.Flask("walk"); who = {"u": "manoj"}
    AD2.init(app, lambda: con, lambda *a, **k: ({"user": who["u"]}, None))
    c = app.test_client()
    r1 = c.post("/finance/amir/visit/amir-number", json={"number": "00000 00003"})
    ok("E1 the owner saves it, answered masked", r1.status_code == 200 and r1.get_json().get("message") == "Saved: ending 0003" and "0000000003" not in r1.get_data(as_text=True))
    who["u"] = "amir"
    r2 = c.post("/finance/amir/visit/amir-number", json={"number": "00000 00004"})
    ok("E2 anyone else is refused", r2.status_code == 403 and AV.setting(con, "amir_visit.amir_to").endswith("0003"))
except Exception as e:
    ok("E door", False, repr(e))
# D -- no number in any text; the page still reads
try:
    bodies = " ".join(str(x[0]) for x in con.execute("SELECT body FROM supplier_msg WHERE kind='amir_visit'"))
    ok("D1 no number in any message text", FAKE_O not in bodies and FAKE_A not in bodies)
    h = AV.page_html(con, "2026-12-10")
    ok("D2 his visit page still reads", "Amir" in h and len(h) > 500)
except Exception as e:
    ok("D page", False, repr(e))
n = sum(1 for _, g in res if g)
print("WALK %d/%d %s" % (n, len(res), "GREEN" if n == len(res) else "RED"))
print("FAILS %d" % (len(res) - n))
sys.exit(0 if n == len(res) else 1)
