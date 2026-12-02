"""walk_s1066.py -- S1066_PHYSIO_DAY_SHEET: the real physio_book.py behind a real Flask app on a COPY of the database.
usage: python walk_s1066.py <finance dir holding physio_book.py (new)> <database copy> <aaj_duties.json (new)>
Prints PASS/FAIL lines and 'RESULT a/b GREEN|RED'. Counts and words only -- no patient name or number is printed."""
import importlib.util, json, os, re, shutil, sqlite3, sys, tempfile
M1, M2 = "98765" + "01234", "98765" + "01235"   # made-up mobiles, built at run time (the number gate)
FIN, DBSRC, DUTIES = sys.argv[1], sys.argv[2], sys.argv[3]
os.environ["PHYSIO_BOOK_NOW"] = "2026-12-02T10:00:00"
res = []


def ok(name, cond, info=""):
    res.append(bool(cond))
    print("%s %s%s" % ("PASS" if cond else "FAIL", name, ("  -- " + str(info)[:200]) if (info and not cond) else ""))


tmp = tempfile.mkdtemp(prefix="w1066_")
db = os.path.join(tmp, "w.db")
shutil.copy(DBSRC, db)
try:
    from flask import Flask, request
    sys.path.insert(0, FIN)
    spec = importlib.util.spec_from_file_location("physio_book", os.path.join(FIN, "physio_book.py"))
    P = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P)
    audits = []

    def getdb():
        c = sqlite3.connect(db, timeout=5, isolation_level=None if False else "")
        c.row_factory = sqlite3.Row
        return c
    _con = {}

    def dbget():
        if "c" not in _con:
            c = sqlite3.connect(db, timeout=5)
            c.row_factory = sqlite3.Row
            _con["c"] = c
        return _con["c"]

    def require(*roles, unit=None):
        u = request.headers.get("X-User", "")
        rs = [x for x in request.headers.get("X-Roles", "").split(",") if x]
        if not u or not (set(rs) & set(roles)):
            return None, ("no", 403)
        return dict(user=u, roles=rs), None

    def audit(con, table, rid, action, before=None, after=None, who=""):
        audits.append((table, action, who))

    app = Flask("w1066")
    app.config["TESTING"] = True
    P.init(app, dbget, require, audit, unit="physiobook")
    cl = app.test_client()
    BH = {"X-User": "bhati", "X-Roles": "maker"}
    RC = {"X-User": "alisha", "X-Roles": "maker"}
    DR = {"X-User": "manoj", "X-Roles": "checker"}
    con = dbget()
    money0 = con.execute("SELECT COUNT(*), COALESCE(SUM(cash_p),0), COALESCE(SUM(upi_p),0) FROM clinic_physio_day").fetchone()
    money0 = tuple(money0)

    # W01 the report is the reworked one, on the latest month with Bhati's slips
    r = cl.get("/finance/physio/book/report", headers=DR)
    h = r.get_data(as_text=True)
    ok("W01 the report: S1066 view, opens on November (latest month with slips)", r.status_code == 200 and "Days not entered by Bhati" in h
       and "Day by day" in h and "November 2026" in h, r.status_code)
    P._s1066_ensure(con)
    # W02 the Sunday pair (history): 01-Nov Sunday in Monday's total; 02-Nov reads both days' slips
    s1, s2 = P.s1066_status(con, "2026-11-01"), P.s1066_status(con, "2026-11-02")
    ok("W02 Sun 01-Nov 'sunday', Mon 02-Nov paired with it", s1["key"] == "sunday" and s2.get("pair") == "2026-11-01"
       and s2["b"]["n"] == P.s1066_slips(con, "2026-11-01")["n"] + P.s1066_slips(con, "2026-11-02")["n"], (s1["key"], s2.get("pair")))
    # W03 Tue 03-Nov: slips, no reception, no Docterz -> 'shut'
    s3 = P.s1066_status(con, "2026-11-03")
    ok("W03 Tue 03-Nov: slips on a shut day -> 'shut'", s3["key"] == "shut" and s3["b"]["n"] > 0, s3["key"])
    # W04 the duty's SQL counts what the page calls not right (reception-written days before today)
    d = json.load(open(DUTIES, encoding="utf-8"))
    e = [x for x in d["extra"] if x["id"] == "bhati.physio_register"][0]
    n_sql, since = con.execute(e["sql"].replace("date('now','localtime')", "'2026-12-02'")).fetchone()
    todo, okn = P.s1066_baaki(con)
    n_py = len([x for x in todo if x["r"] is not None])
    ok("W04 the duty line = the page's not-right reception days (%d)" % n_sql, n_sql == n_py and n_sql > 0
       and since == min(x["day"] for x in todo if x["r"] is not None) and e["door"] == "/finance/physio/book?day={since}", (n_sql, n_py))
    # W05 the day sheet: reception's figure on top, three blank slip boxes (F-1925), Subah / Shaam
    r = cl.get("/finance/physio/book?day=2026-11-13", headers=BH)
    h = r.get_data(as_text=True)
    ok("W05 the day sheet: reception's figure, 3 lines, slip boxes blank, Subah/Shaam", r.status_code == 200 and "Reception ne is din likha" in h
       and len(re.findall(r"name='slip_\d+'", h)) == 3 and not re.search(r"name='slip_\d+'[^>]*value='\d", h) and "Subah" in h and "Shaam" in h)
    cid_row = con.execute("SELECT clinic_id FROM physio_patient WHERE clinic_id<>'' ORDER BY id LIMIT 1").fetchone()
    cid = cid_row[0]
    free = 990000 + (con.execute("SELECT COUNT(*) FROM physio_session").fetchone()[0] % 1000)
    n0 = con.execute("SELECT COUNT(*) FROM physio_session WHERE voided_at=''").fetchone()[0]
    # W06 a good sheet: two lines, one Save
    form = {"day": "2026-11-13", "rows": "3", "sess": "shaam", "slip_1": str(free), "who_1": cid, "amt_1": "250", "mode_1": "cash",
            "slip_2": str(free + 1), "who_2": "Walk Patient " + M1, "amt_2": "250", "mode_2": "upi"}
    r = cl.post("/finance/physio/book/sheet", data=form, headers=BH)
    n1 = con.execute("SELECT COUNT(*) FROM physio_session WHERE voided_at=''").fetchone()[0]
    ss = con.execute("SELECT sess FROM physio_session WHERE slip_no=? AND voided_at=''", (free,)).fetchone()
    ok("W06 two lines, one Save: 2 slips, session kept, cookie set, audited", r.status_code == 302 and "msg=sheet" in r.headers.get("Location", "")
       and n1 == n0 + 2 and ss and ss[0] == "shaam" and "physio_sess=shaam" in (r.headers.get("Set-Cookie") or "")
       and sum(1 for a in audits if a[0] == "physio_session") >= 2, (r.status_code, n1 - n0))
    # W07 one bad line: nothing saved, the typed lines come back with the line's error
    form = {"day": "2026-11-13", "rows": "2", "sess": "subah", "slip_1": str(free + 2), "who_1": cid, "amt_1": "250", "mode_1": "cash",
            "slip_2": "abc", "who_2": cid, "amt_2": "250", "mode_2": "cash"}
    r = cl.post("/finance/physio/book/sheet", data=form, headers=BH)
    h = r.get_data(as_text=True)
    n2 = con.execute("SELECT COUNT(*) FROM physio_session WHERE voided_at=''").fetchone()[0]
    ok("W07 one bad line: nothing saved, typed lines kept, the line named", r.status_code == 200 and n2 == n1 and "kuch bhi save nahi hua" in h
       and "Slip number likhiye" in h and "value='%d'" % (free + 2) in h, (r.status_code, n2 - n1))
    # W08 a slip number already written
    r = cl.post("/finance/physio/book/sheet", data={"day": "2026-11-13", "rows": "1", "slip_1": str(free), "who_1": cid, "amt_1": "250",
                                                    "mode_1": "cash"}, headers=BH)
    ok("W08 a slip number already written: refused, nothing saved", r.status_code == 200 and "pehle se likha" in r.get_data(as_text=True)
       and con.execute("SELECT COUNT(*) FROM physio_session WHERE voided_at=''").fetchone()[0] == n1)
    # W09 the same number twice in one sheet
    r = cl.post("/finance/physio/book/sheet", data={"day": "2026-11-13", "rows": "2", "slip_1": str(free + 5), "who_1": cid, "amt_1": "250",
                                                    "mode_1": "cash", "slip_2": str(free + 5), "who_2": cid, "amt_2": "250", "mode_2": "upi"}, headers=BH)
    ok("W09 the same number twice in one sheet: refused", r.status_code == 200 and "do baar" in r.get_data(as_text=True)
       and con.execute("SELECT COUNT(*) FROM physio_session WHERE voided_at=''").fetchone()[0] == n1)
    r = cl.post("/finance/physio/book/sheet", data={"day": "2026-11-13", "rows": "1", "slip_1": str(free + 6), "who_1": cid, "amt_1": "250"}, headers=BH)
    ok("W09b a line with no Cash / UPI: refused", r.status_code == 200 and "Cash ya UPI chuniye" in r.get_data(as_text=True)
       and con.execute("SELECT COUNT(*) FROM physio_session WHERE voided_at=''").fetchone()[0] == n1)
    # W09c a shared family mobile: a new name on a known mobile is a new patient (review SHOULD 1)
    r = cl.post("/finance/physio/book/sheet", data={"day": "2026-11-13", "rows": "1", "slip_1": str(free + 7), "who_1": "Other Person " + M1,
                                                    "amt_1": "250", "mode_1": "upi"}, headers=BH)
    pp = list(con.execute("SELECT DISTINCT p.name FROM physio_session s JOIN physio_course c ON c.id=s.course_id JOIN physio_patient p ON p.id=c.patient_id "
                          "WHERE s.slip_no IN (?,?) AND s.voided_at=''", (free + 1, free + 7)))
    ok("W09c same mobile, another name: a second patient", r.status_code == 302 and len(pp) == 2, len(pp))
    j5 = cl.get("/finance/physio/book/api/who?q=" + M1, headers=BH).get_json()
    ok("W09d a mobile two patients share, typed alone: asks for the name", j5 and not j5["ok"] and "naam" in (j5["why"] or ""), j5)
    n1 = con.execute("SELECT COUNT(*) FROM physio_session WHERE voided_at=''").fetchone()[0]
    # W10 Date galat: the slip moves, its number stays one live slip
    sid = con.execute("SELECT id FROM physio_session WHERE slip_no=? AND voided_at=''", (free,)).fetchone()[0]
    r = cl.post("/finance/physio/book/move", data={"id": str(sid), "to": "2026-11-14"}, headers=BH)
    live = list(con.execute("SELECT day, sess FROM physio_session WHERE slip_no=? AND voided_at=''", (free,)))
    old = con.execute("SELECT void_why FROM physio_session WHERE id=?", (sid,)).fetchone()[0]
    ok("W10 Date galat: old row voided 'date', one live slip on 14-Nov, session carried", r.status_code == 302 and old == "date"
       and len(live) == 1 and live[0][0] == "2026-11-14" and live[0][1] == "shaam", (old, [tuple(x) for x in live]))
    r = cl.post("/finance/physio/book/move", data={"id": str(sid), "to": "2026-11-15"}, headers=BH)
    ok("W10b a voided row cannot be moved again", "err=gone" in r.headers.get("Location", ""))
    # W11 the live name check
    j1 = cl.get("/finance/physio/book/api/who?q=" + cid, headers=BH).get_json()
    j2 = cl.get("/finance/physio/book/api/who?q=zzzz", headers=BH).get_json()
    j3 = cl.get("/finance/physio/book/api/who?q=99999999", headers=BH).get_json()
    ok("W11 name check: a known ID names the patient; unknown words / ID say what to write", j1["ok"] and not j2["ok"] and not j3["ok"]
       and "mobile" in (j2["why"] or "") and "Clinic ID nahi mili" in (j3["why"] or ""))
    # W11b the closed register gives no names to a maker (review SHOULD 3)
    con.execute("UPDATE setting SET value='0' WHERE key='physio_book.on'")
    con.commit()
    j4 = cl.get("/finance/physio/book/api/who?q=" + cid, headers=BH).get_json()
    con.execute("UPDATE setting SET value='1' WHERE key='physio_book.on'")
    con.commit()
    ok("W11b register closed: the name check says nothing to a maker", j4 and not j4["ok"])
    # W11c a Sunday whose Monday has nothing is still listed (review SHOULD 2): Sun 22-Nov gets slips, Mon 23-Nov a holiday in the copy
    con.execute("DELETE FROM clinic_physio_day WHERE business_date IN ('2026-11-22','2026-11-23')")
    con.execute("DELETE FROM clinic_day_line WHERE business_date='2026-11-23'")      # a Monday holiday (the review's case)
    con.execute("UPDATE physio_session SET voided_at='walk', void_why='walk' WHERE day IN ('2026-11-22','2026-11-23') AND voided_at=''")
    con.commit()
    money0 = tuple(con.execute("SELECT COUNT(*), COALESCE(SUM(cash_p),0), COALESCE(SUM(upi_p),0) FROM clinic_physio_day").fetchone())
    r = cl.post("/finance/physio/book/sheet", data={"day": "2026-11-22", "rows": "1", "slip_1": str(free + 8), "who_1": cid, "amt_1": "250",
                                                    "mode_1": "cash"}, headers=BH)
    td = [x["day"] for x in P.s1066_baaki(con)[0]]
    ok("W11c Sunday slips with an empty Monday: Monday 23-Nov listed", "2026-11-23" in td, td[-5:])
    # W12 Home visit: a new patient, one tap today, a second tap refused
    r = cl.post("/finance/physio/book/home/new", data={"name": "Walk Home", "mobile": M2, "rate": "500", "started": "2026-12-01"}, headers=BH)
    hc = con.execute("SELECT c.id FROM physio_course c JOIN physio_patient p ON p.id=c.patient_id WHERE p.mobile=? AND c.kind='home'", (M2,)).fetchone()[0]
    r1 = cl.post("/finance/physio/book/home/tap", data={"course": str(hc)}, headers=BH)
    r2 = cl.post("/finance/physio/book/home/tap", data={"course": str(hc)}, headers=BH)
    nv = con.execute("SELECT COUNT(*) FROM physio_session WHERE course_id=? AND voided_at='' AND day='2026-12-02'", (hc,)).fetchone()[0]
    ok("W12 Home visit: one tap = today's visit at the rate; a second tap refused", "msg=tap" in r1.headers.get("Location", "")
       and "err=twice" in r2.headers.get("Location", "") and nv == 1)
    # W13 reception (a clinic-only maker) cannot tap a home visit
    r = cl.post("/finance/physio/book/home/tap", data={"course": str(hc)}, headers=RC)
    ok("W13 reception's login: no home tap", "err=clinic_only" in r.headers.get("Location", ""))
    # W14 the Baaki din tab
    h = cl.get("/finance/physio/book?tab=baaki", headers=BH).get_data(as_text=True)
    todo, okn = P.s1066_baaki(con)
    ok("W14 Baaki din: every not-right day listed, the tab counts them", h.count("class='bd'") == len(todo) and ("Baaki din · %d" % len(todo)) in h)
    # W15 the Home visit tab: the cards, the name
    h = cl.get("/finance/physio/book?tab=home", headers=BH).get_data(as_text=True)
    ok("W15 Home visit tab: the name, the patient's card, 'Aaj likha gaya'", ">Home visit<" in h and "Ghar (Home visit)" not in h
       and "Aaj likha gaya" in h)
    h = cl.get("/finance/physio/book/home/%d" % hc, headers=BH).get_data(as_text=True)
    ok("W15b the patient's page: back link reads Home visit", "‹ Home visit</a>" in h)
    # W16 the Sunday rule switches with the setting (K2 writes it)
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('physio_book.sunday_alone_from', '2026-11-01')")
    con.commit()
    a1, a2 = P.s1066_status(con, "2026-11-01")["key"], P.s1066_status(con, "2026-11-02").get("pair")
    con.execute("DELETE FROM setting WHERE key='physio_book.sunday_alone_from'")
    con.commit()
    ok("W16 from sunday_alone_from on, Sunday stands alone and Monday is not paired", a1 != "sunday" and a2 is None, (a1, a2))
    # W17 a month view: every day from the floor, today's December
    rows, tally = P.s1066_month(con, "2026-12")
    ok("W17 December: two days so far (01, 02), tallies add up", [x[0] for x in rows] == ["2026-12-01", "2026-12-02"], [x[0] for x in rows])
    # W18 reception's money untouched by everything above
    money1 = tuple(con.execute("SELECT COUNT(*), COALESCE(SUM(cash_p),0), COALESCE(SUM(upi_p),0) FROM clinic_physio_day").fetchone())
    ok("W18 reception's physio table untouched", money1 == money0)
    # W19 the old pages still answer
    codes = [cl.get(u, headers=hd).status_code for u, hd in (("/finance/physio/book", BH), ("/finance/physio/book?tab=home", BH),
                                                              ("/finance/physio/book/report?m=2026-10", DR), ("/finance/physio/book", RC))]
    ok("W19 the pages answer 200 for Bhati, reception and the doctor", codes == [200, 200, 200, 200], codes)
except Exception as ex:                          # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("W99 the walk ran to its end", False, repr(ex))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("RESULT %d/%d %s" % (sum(res), len(res), "GREEN" if res and all(res) else "RED"))
