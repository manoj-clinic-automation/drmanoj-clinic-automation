"""walk_s1069.py -- S1069_SUNDAY_PHYSIO_BOX: the real clinic_register.py (and clinic_money.py beside it) behind a real Flask app on a COPY
of the database. usage: python walk_s1069.py <finance dir holding clinic_register.py (new) + the live *.py> <database copy>
Prints PASS/FAIL lines and 'RESULT a/b GREEN|RED'. Counts and words only -- no patient name or number is printed."""
import os, shutil, sqlite3, sys, tempfile
FIN, DBSRC = sys.argv[1], sys.argv[2]
res = []


def ok(name, cond, info=""):
    res.append(bool(cond))
    print("%s %s%s" % ("PASS" if cond else "FAIL", name, ("  -- " + str(info)[:200]) if (info and not cond) else ""))


tmp = tempfile.mkdtemp(prefix="w1069_")
db = os.path.join(tmp, "w.db")
shutil.copy(DBSRC, db)
try:
    from flask import Flask, request
    sys.path.insert(0, FIN)
    import clinic_register as C                  # noqa: E402
    audits = []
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
        audits.append((table, rid, action, who))

    app = Flask("w1069")
    app.config["TESTING"] = True
    C.init(app, dbget, require, audit, unit="clinic")
    cl = app.test_client()
    RC = {"X-User": "alisha", "X-Roles": "maker"}
    con = dbget()
    # the scene held still (the copy only): Tue 01-Dec an open day NOT yet entered, whatever the live register holds by now
    # (the first server run met 01-Dec's register written on the morning of 02-Dec -- its physio row tripped W09)
    con.execute("DELETE FROM clinic_register_day WHERE business_date='2026-12-01'")
    con.execute("DELETE FROM clinic_physio_day WHERE business_date='2026-12-01'")
    con.commit()

    def setalone(v):
        con.execute("DELETE FROM setting WHERE key='physio_book.sunday_alone_from'")
        if v:
            con.execute("INSERT INTO setting (key, value, note) VALUES ('physio_book.sunday_alone_from', ?, 'walk')", (v,))
        con.commit()

    def page(d):
        r = cl.get("/finance/clinic/register/%s" % d, headers=RC)
        return r.status_code, r.get_data(as_text=True)

    def reg(d):
        r = con.execute("SELECT * FROM clinic_register_day WHERE business_date=?", (d,)).fetchone()
        return tuple(r) if r is not None else None

    def phy(d):
        r = con.execute("SELECT cash_p, upi_p FROM clinic_physio_day WHERE business_date=?", (d,)).fetchone()
        return tuple(r) if r is not None else None

    # W01 (the control's red): Mon 30-Nov's register carries the box for Sun 29-Nov once the Sunday rule is on from 29-Nov
    setalone("2026-11-29")
    st, h = page("2026-11-30")
    ok("W01 30-Nov's page: 'Kal Ravivaar (Sun 29 Nov) ka physio' box", st == 200 and "Kal Ravivaar (Sun 29 Nov) ka physio" in h
       and h.count("name='s1069_day' value='2026-11-29'") == 1, st)
    # W02 the setting absent (today's live state): no box anywhere; the register page as before
    setalone("")
    st, h = page("2026-11-30")
    ok("W02 no setting: no box on 30-Nov", st == 200 and "s1069_day" not in h and "Save this day" in h, st)
    # W03 the boundary: a Sunday before the setting's day gets no box
    setalone("2026-11-30")
    st, h = page("2026-11-30")
    ok("W03 setting 30-Nov: Sun 29-Nov before it, no box", st == 200 and "s1069_day" not in h, st)
    setalone("2026-11-29")
    # W04 an open working day not yet entered (01-Dec: Docterz lines, no register) is its own page -- no box on 02-Dec
    cid0 = con.execute("SELECT id FROM physio_course WHERE kind='clinic' ORDER BY id LIMIT 1").fetchone()[0]
    con.execute("INSERT INTO physio_session (course_id, day, amount_p, mode) VALUES (?, '2026-12-01', 25000, 'cash')", (cid0,))
    con.commit()
    st, h = page("2026-12-02")
    ok("W04 02-Dec: 01-Dec open and not entered (even with Bhati's slip) -> no box", st == 200 and "s1069_day" not in h, st)
    con.execute("DELETE FROM physio_session WHERE day='2026-12-01' AND amount_p=25000 AND course_id=? AND slip_no IS NULL", (cid0,))
    con.commit()
    # W05 a holiday with Bhati's slips (Tue 03-Nov: slips, no Docterz, no register) on Wed 04-Nov's page; Mon 02-Nov (a register) stops the walk
    setalone("2026-11-01")
    st, h = page("2026-11-04")
    ok("W05 04-Nov: a 'Chhutti ka din (Tue 03 Nov)' box, nothing older", st == 200 and "Chhutti ka din (Tue 03 Nov) ka physio" in h
       and "value='2026-11-02'" not in h and "value='2026-11-01'" not in h and "Bhati ki is din ki slips: 7" in h, st)
    setalone("2026-11-29")
    # W06 the box's POST writes ONLY Sunday's physio row, under Sunday's date; both register rows and Monday's physio untouched; audited
    r28, r29, r30, p30 = reg("2026-11-28"), reg("2026-11-29"), reg("2026-11-30"), phy("2026-11-30")
    nphy0 = con.execute("SELECT COUNT(*) FROM clinic_physio_day").fetchone()[0]
    exp0 = C.expected_cash_p(con, "2026-11-30")
    import clinic_money as CM                    # noqa: E402 -- beside it, reads clinic_register by name
    hand0 = CM.expected_handover_p(con, "2026-11-30")
    r = cl.post("/finance/clinic/register/2026-11-30", headers=RC, data={"s1069_day": "2026-11-29", "s1069_cash": "1,500", "s1069_upi": "500"})
    h = r.get_data(as_text=True)
    ok("W06 the box saves Sun 29-Nov only: (150000, 50000); registers + Monday's physio unchanged; one insert audited",
       r.status_code == 200 and "Saved." in h and phy("2026-11-29") == (150000, 50000) and reg("2026-11-29") is None
       and reg("2026-11-30") == r30 and reg("2026-11-28") == r28 and r29 is None and phy("2026-11-30") == p30
       and con.execute("SELECT COUNT(*) FROM clinic_physio_day").fetchone()[0] == nphy0 + 1
       and [a for a in audits if a[0] == "clinic_physio_day"] == [("clinic_physio_day", "2026-11-29", "insert", "alisha")], audits[-2:])
    # W07 the drawer: Monday's expected cash and hand-over carry Sunday's physio cash (reception holds it on Monday), UPI not
    ok("W07 30-Nov drawer +Rs 1,500 (expected cash and clinic_money's hand-over)", C.expected_cash_p(con, "2026-11-30") == exp0 + 150000
       and (hand0 is None or CM.expected_handover_p(con, "2026-11-30") == hand0 + 150000), (exp0, C.expected_cash_p(con, "2026-11-30")))
    # W08 the box again: shows what was written; a correction updates the same row (audited as an update)
    st, h = page("2026-11-30")
    r = cl.post("/finance/clinic/register/2026-11-30", headers=RC, data={"s1069_day": "2026-11-29", "s1069_cash": "1600", "s1069_upi": "500"})
    ok("W08 the box shows 'Likha gaya'; a correction updates the row", "Likha gaya: Cash &#8377; 1,500" in h and phy("2026-11-29") == (160000, 50000)
       and audits[-1][:3] == ("clinic_physio_day", "2026-11-29", "update"), audits[-1:])
    # W09 refusals: a day that is not a box day; a figure that is not a number; no role -- nothing written
    before = phy("2026-11-28"), phy("2026-11-29")
    a1 = cl.post("/finance/clinic/register/2026-11-30", headers=RC, data={"s1069_day": "2026-11-28", "s1069_cash": "9", "s1069_upi": "0"})
    a2 = cl.post("/finance/clinic/register/2026-11-30", headers=RC, data={"s1069_day": "2026-11-29", "s1069_cash": "abc", "s1069_upi": "0"})
    a3 = cl.post("/finance/clinic/register/2026-11-30", data={"s1069_day": "2026-11-29", "s1069_cash": "9", "s1069_upi": "0"})
    a4 = cl.post("/finance/clinic/register/2026-12-02", headers=RC, data={"s1069_day": "2026-12-01", "s1069_cash": "9", "s1069_upi": "0"})
    ok("W09 refused: a day with a register / an open day not entered / not a number / no login -- nothing written",
       "Nothing was saved" in a1.get_data(as_text=True) and "Nothing was saved" in a4.get_data(as_text=True)
       and "Nothing was saved" in a2.get_data(as_text=True) and "Not permitted" in a3.get_data(as_text=True)
       and (phy("2026-11-28"), phy("2026-11-29")) == before and phy("2026-12-01") is None)
    # W10 a register POST without the box's field is NOT taken by the box (the register's own branches answer it)
    with app.test_request_context("/finance/clinic/register/2026-11-30", method="POST", data={"x": "1"}, headers=RC):
        ok("W10 a register POST without s1069_day passes to the register", C._s1069_post() is None)
    # W11 Bhati's slips beside the box: one made-up cash slip of Rs 1,600 on 29-Nov -> 'mil gaya' against the box's Rs 1,600 / UPI Rs 500 ...
    cid = con.execute("SELECT id FROM physio_course WHERE kind='clinic' ORDER BY id LIMIT 1").fetchone()[0]
    con.execute("INSERT INTO physio_session (course_id, day, amount_p, mode) VALUES (?, '2026-11-29', 160000, 'cash')", (cid,))
    con.execute("INSERT INTO physio_session (course_id, day, amount_p, mode) VALUES (?, '2026-11-29', 50000, 'upi')", (cid,))
    con.commit()
    st, h = page("2026-11-30")
    ok("W11 slips 2 · Rs 1,600 / Rs 500 -> 'mil gaya'", "Bhati ki is din ki slips: 2 · Cash &#8377; 1,600 · UPI &#8377; 500" in h and "<b>mil gaya &#10003;</b>" in h)
    con.execute("UPDATE clinic_physio_day SET cash_p=150000 WHERE business_date='2026-11-29'")
    con.commit()
    st, h = page("2026-11-30")
    ok("W12 ... and 'farak hai' when they differ", "<b>farak hai</b>" in h and "<b>mil gaya" not in h)
    con.execute("UPDATE clinic_physio_day SET cash_p=160000, upi_p=40000 WHERE business_date='2026-11-29'")
    con.commit()
    st, h = page("2026-11-30")
    ok("W12b ... and 'farak hai' when only the UPI differs", "<b>farak hai</b>" in h and "<b>mil gaya" not in h)
    # W13 history stays as it is: Sun 22-Nov (before the setting's 29-Nov) gets no box on Mon 23-Nov's page
    r = cl.get("/finance/clinic/register/2026-11-23", headers=RC)
    ok("W13 23-Nov: Sun 22-Nov before the setting -> no box", r.status_code == 200 and "s1069_day" not in r.get_data(as_text=True))
    # W14 the walk back is at most S1069_BACK days and only over days with no register
    ok("W14 S1069_BACK 3; box days for 30-Nov = [29-Nov]", C.S1069_BACK == 3 and [p for p, _ in C.s1069_box_days(con, "2026-11-30")] == ["2026-11-29"])
except Exception as ex:                          # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("W99 the walk ran to the end", False, repr(ex))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("RESULT %d/%d %s" % (sum(res), len(res), "GREEN" if res and all(res) else "RED"))
