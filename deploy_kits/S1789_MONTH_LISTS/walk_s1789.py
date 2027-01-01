#!/usr/bin/env python3
"""walk_s1789.py <folder with purchase_statement.py> -- S1789 on a made-up month. 0 = all green. The file before S1789 is the control (red)."""
import datetime as dt, json, os, re, sqlite3, sys
R = os.path.abspath(sys.argv[1]); os.chdir(R); sys.path.insert(0, R); sys.dont_write_bytecode = True
import purchase_statement as P
bad = 0; TOT = [0]
def ck(what, ok):
    global bad; TOT[0] += 1
    bad += (not ok); print("%s  %s" % ("ok  " if ok else "FAIL", what))
M = "2026-12"; P.TODAY = dt.date(2027, 1, 1); CLK = [dt.datetime(2027, 1, 1, 9, 0)]
P.now_s = lambda: CLK[0].isoformat()
def later(**k):
    CLK[0] += dt.timedelta(**k); P.TODAY = CLK[0].date(); getattr(P, "_SCANS", {}).clear()
P.sup_key = lambda s: re.sub(r"\s+", " ", str(s or "").upper()).strip()
def bill(i, no, sup, day, rupees): return dict(id=i, date="2026-12-%02d" % day, bill_no=no, supplier=sup, sn=sup, amount_p=rupees * 100)
def world():
    con = sqlite3.connect(":memory:")
    con.executescript("CREATE TABLE purchase_bill (month); INSERT INTO purchase_bill VALUES ('2026-12'); CREATE TABLE purchase_scan_link (asset_bill_id, bill_id);"
                      "CREATE TABLE owner_notice (id INTEGER PRIMARY KEY, key TEXT UNIQUE, kind, title, body, made_at);"
                      "CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT);")
    P.ensure(con)
    W = dict(marg=[bill(1, "101", "ALPHA PHARMA", 1, 2000), bill(2, "102", "BETA AGENCIES", 5, 3510), bill(3, "103", "GAMMA DRUGS", 20, 900), bill(4, "104", "DELTA CO", 28, 4000)],
             scans=[], exp=None, newest="2026-12-31T09:37:00")
    P.current_rows = lambda c, m: [dict(r) for r in sorted(W["marg"], key=lambda r: (r["date"], r["id"]))]
    P.month_export = lambda c, m: W["exp"]; P.newest_billwise_at = lambda c: W["newest"]
    P.unentered_scans = lambda c, m: None if W["scans"] is None else [dict(x) for x in W["scans"]]
    P._month_bills = lambda c, m, pad_days=5: [dict(id=r["id"], bill_no=r["bill_no"], bill_date=r["date"], supplier=r["supplier"], supplier_norm=r["sn"], amount_p=r["amount_p"]) for r in W["marg"]]
    getattr(P, "_SCANS", {}).clear()
    return con, W
def scan(i, no, sup, rupees): return dict(id=i, stamp="B-%04d" % i, vendor=sup, bill_no=no, amount_p=rupees * 100 if rupees else None, amount="", day="2026-12-31")
def export(W, tag):
    W["exp"] = dict(md5=tag, type="BILLWISE"); W["newest"] = CLK[0].isoformat()
def act(con, role, who, **b): return P.act(con, role, who, dict(month=M, **b))
def fin(con): return act(con, "reception", "shivani", action="finalise", ver=P.summary(con, M)["ver"])
st = lambda con: (P.summary(con, M)["stage"], P.summary(con, M).get("list"))
try:
    # ---- the whole month as it should go
    con, W = world(); W["scans"] = [scan(91, "105", "ALPHA PHARMA", 1108), scan(92, "", "", 0)]
    ck("W01 the 1st: the first list, with reception", st(con) == ("reception", 1))
    h = P.print_html(con, M)
    ck("W02 its print: 'pehli list', no tick, the scanned bill below it, no word of 'final'", "पहली लिस्ट" in h and "✓</td>" not in h and "105" in h and "पक्की" not in h and "FINAL" not in h)
    r = P.summary(con, M)["rows"]
    ck("W03 a wrong amount is written", act(con, "reception", "shivani", action="mark", bill_id=2, kind="amount", value="3150")[0])
    ok, msg, _c = fin(con)
    s = P.summary(con, M)
    ck("W04 first list finished: it waits for Amir, Darpan is not asked", ok and s["stage"] == "amir" and not s["mrow"].get("rec_done_at") and "darpan" not in json.dumps(P.s1041_line(con, "darpan")["darpan_text"]) and not P.s1041_line(con, "darpan")["darpan_open"])
    ck("W05 what it waits for: 1 bill, 1 correction, the report; the unread paper is not Amir's", len(s["waits"]["scans"]) == 1 and len(s["waits"]["fixes"]) == 1 and s["waits"]["report"])
    ck("W06 the red line: nothing for her while Amir works", P.red_jobs(con, "shivani") == [])
    ck("W07 she cannot change the finished first list", not act(con, "reception", "shivani", action="mark", bill_id=1, kind="amount", value="5")[0])
    later(days=1); W["marg"].append(bill(5, "105", "ALPHA PHARMA", 30, 1108)); W["scans"] = []; export(W, "e1")
    ck("W08 the bill is in, the correction is not: still waiting", st(con) == ("amir", 1))
    later(hours=1); W["marg"][1]["amount_p"] = 315000; export(W, "e2")
    s = P.summary(con, M)
    ck("W09 all of Amir's work is in: the second list makes itself", s["stage"] == "reception" and s["list"] == 2 and len(s["rows"]) == 5)
    ck("W10 two bills to verify: one new, one corrected with its old figure", {k: v[0] for k, v in s["flags"].items()} == {5: "new", 2: "fixed"} and P.was_word(s["rows"][1], s["flags"][2][1]) == "पहले ₹3,510")
    h = P.print_html(con, M)
    ck("W11 its print: every bill, 3 ticked, 2 boxed with the word", "दूसरी लिस्ट" in h and h.count('<td class="b">✓') == 3 and h.count('class="hl"') == 2 and "नया" in h and "पहले ₹3,510" in h)
    j = P.red_jobs(con, "shavez")
    ck("W12 the red line names it: 2 bills", len(j) == 1 and j[0]["short"] == "December list" and "दूसरी लिस्ट: 2" in j[0]["text"])
    ck("W13 her Aaj ka kaam names both bills", "105" in P.s1041_line(con, "shivani")["mark_text"] and "102" in P.s1041_line(con, "shivani")["mark_text"])
    ck("W14 finished: Darpan's red line, not hers", fin(con)[0] and P.red_jobs(con, "shivani") == [] and len(P.red_jobs(con, "darpan")) == 1)
    ck("W15 Darpan's OK: FINAL", act(con, "darpan", "darpan", action="ok")[0] and st(con)[0] == "done")
    h = P.print_html(con, M)
    ck("W16 the final print: all ticked, nothing boxed, both names", "फ़ाइनल लिस्ट" in h and h.count('<td class="b">✓') == 5 and 'class="hl"' not in h and "Shivani" in h and "Darpan ·" in h)
    ck("W17 the lock may go on", P.gate_reason(con, M) == "")
    # ---- a bill after the final list
    later(days=2); W["scans"] = [scan(93, "106", "GAMMA DRUGS", 700)]
    ck("W18 a bill of the month scanned after it: no longer final, and the lock waits", st(con)[0] == "late" and P.gate_reason(con, M) != "")
    later(hours=1); W["scans"] = []; W["marg"].append(bill(6, "106", "GAMMA DRUGS", 29, 700)); export(W, "e3")
    s = P.summary(con, M)
    ck("W19 entered: back to her, that one bill alone", s["stage"] == "reception" and list(s["flags"]) == [6] and len(P.red_jobs(con, "alisha")) == 1)
    fin(con); act(con, "darpan", "darpan", action="ok"); ck("W20 verified and seen: FINAL again", st(con)[0] == "done")
    # ---- Marg's report leaves out a checked bill
    later(hours=1); keep = W["marg"].pop(0); export(W, "e4"); s = P.summary(con, M)
    ck("W21 a later report leaves out a checked bill: still FINAL, on the list, told to the owner", s["stage"] == "done" and len(s["rows"]) == 6 and [x["id"] for x in s["left_out"]] == [1] and "Remove from the list" in P.owner_card(con, M))
    ck("W22 staff are not asked", P.red_jobs(con, "shivani") == [] and not P.s1041_line(con, "shivani")["mark_open"])
    ck("W23 his Remove takes it off", act(con, "owner", "manoj", action="drop_left_out", mark_id=1)[0] and len(P.summary(con, M)["rows"]) == 5 and st(con)[0] == "done")
    # ---- still wrong on the second list
    con, W = world(); later(hours=1); export(W, "f1"); fin(con)
    s = P.summary(con, M)
    ck("W24 nothing to correct, nothing pending: the second list at once", s["stage"] == "reception" and s["list"] == 2 and s["flags"] == {})
    act(con, "reception", "shivani", action="mark", bill_id=3, kind="bill_no", value="1033"); fin(con); act(con, "darpan", "darpan", action="ok")
    ck("W25 a bill still wrong on it: with Amir, not final", st(con)[0] == "marks")
    later(hours=1); W["marg"] = [r for r in W["marg"] if r["id"] != 3] + [bill(7, "1033", "GAMMA DRUGS", 20, 900)]; export(W, "f2"); s = P.summary(con, M)
    ck("W26 corrected (a new row in Marg): it alone comes back to her, as corrected; nothing left out", s["stage"] == "reception" and {k: v[0] for k, v in s["flags"].items()} == {7: "fixed"} and s["left_out"] == [] and len(s["rows"]) == 4)
    # ---- Amir works before she has finished the first list
    con, W = world(); P.summary(con, M); later(hours=5); W["marg"].append(bill(5, "105", "ALPHA PHARMA", 30, 1108)); W["marg"][1]["amount_p"] = 315000; export(W, "g1"); s = P.summary(con, M)
    ck("W27 the first list does not change under her hands; the later bill is named below", s["list"] == 1 and len(s["rows"]) == 4 and s["rows"][1]["amount_p"] == 351000 and [x["id"] for x in s["later"]] == [5])
    act(con, "reception", "shivani", action="mark", bill_id=2, kind="amount", value="3150"); act(con, "reception", "shivani", action="extra", supplier="Alpha Pharma", bill_no="105", amount="1108")
    later(minutes=5); ck("W28 she marks what Marg already has right: closed by itself, the second list at once", fin(con)[0] and st(con) == ("reception", 2) and sorted(P.summary(con, M)["flags"]) == [2, 5])
    # ---- not ready on the 6th
    con, W = world(); W["scans"] = [scan(91, "105", "ALPHA PHARMA", 1108)]; fin(con); CLK[0] = dt.datetime(2027, 1, 5, 20); later(hours=0); P.summary(con, M)
    a = con.execute("SELECT COUNT(*) FROM owner_notice").fetchone()[0]; later(hours=13); P.summary(con, M); P.summary(con, M)
    n = con.execute("SELECT title, body FROM owner_notice").fetchall()
    ck("W29 the 5th: no notice; the 6th: one, saying what is pending", a == 0 and len(n) == 1 and "1 bill to enter" in n[0][1] and "December reports" in n[0][1])
    # ---- scans unreadable, switch back, Darpan sends back
    con, W = world(); export(W, "h1"); W["scans"] = None; fin(con)
    ck("W30 the scans cannot be read: no second list is made", st(con)[0] == "amir")
    W["scans"] = []; later(minutes=2); P.summary(con, M); fin(con); act(con, "darpan", "darpan", action="back", note="bill 104 phir dekhiye"); s = P.summary(con, M)
    ck("W31 Darpan sends it back: with her, with his words", s["stage"] == "reception" and "104" in P.payload(con, M, "reception")["back_note"] and "Darpan ji ne lautaya" in P.s1041_line(con, "shivani")["mark_text"])
    con, W = world(); con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('bws.two_from', '2099-01')"); con.commit()
    fin(con); ck("W32 the switch put far away: the one list as before, to Darpan", st(con)[0] == "darpan" and "Version 1" in P.print_html(con, M))
    con.execute("UPDATE setting SET value='2026-12' WHERE key='bws.two_from'"); con.commit(); W["scans"] = [scan(91, "105", "ALPHA PHARMA", 1108)]; later(minutes=2)
    s = P.summary(con, M); ck("W34 she had finished the old one list before the kit: it counts as the first, and waits for Amir", s["stage"] == "amir" and s["mrow"]["first_by"] == "shivani" and not P.s1041_line(con, "darpan")["darpan_open"])
    ck("W33 the page's payload carries the tag and the old figure", "was_word" in dir(P))
except Exception as e:
    import traceback; traceback.print_exc(); ck("the walk ran to its end: %r" % e, False)
# ---- the red line, the cards, Darpan's box
try:
    import staff_jobs as J
    one = [dict(key="bws:2026-12", short="December list", text="X: 4 bill", sub="", href="/finance/porders/bws?month=2026-12", since="2027-01-01")]
    v = dict(ok=True, bar=True, open=3, big="Check karein: 3 kaam baaki", small="X-ray 3", go="/finance/checks?go=first", btn="Kholo")
    b = J.bar(v, one)
    ck("W35 the red line counts it and names it first, beside what it carries", b["open"] == 4 and b["small"] == "December list \u00b7 X-ray 3" and b["big"] == "Check karein: 4 kaam baaki" and b["bar"])
    ck("W36 no job: the line is the very same", J.bar(v, []) is v and J.cards([]) == "")
    ck("W37 a line that was empty shows for it alone", J.bar(dict(ok=True, bar=False, open=0, big="", small=""), one)["bar"])
    c = J.cards(one, dt.date(2027, 1, 3)); ck("W38 the card: its words, its age, its page", "X: 4 bill" in c and "2 \u0926\u093f\u0928" in c and "month=2026-12" in c)
    J.SOURCES = (("no_such_module", "x"),); ck("W39 a source that fails says nothing", J.jobs(None, "shivani") == [])
    t = open("check_screens.py", encoding="utf-8").read(); d = open("darpan_home.py", encoding="utf-8").read()
    ck("W40 the red line and Check karein ask for the jobs", t.count("staff_jobs.bar(") == 1 and t.count("staff_jobs.cards(") == 1)
    ck("W41 Darpan's red box has them, and his month tile not twice", 'PARTS = (("jobs", jobs)' in d and d.count("darpan.bws_check'&&!failed('jobs')") == 1)
except Exception as e:
    ck("the red line: %r" % e, False)
print("RESULT %d/%d" % (TOT[0] - bad, TOT[0])); sys.exit(1 if bad else 0)
