#!/usr/bin/env python3
"""walk_s1029.py -- S1029_XRAY_ONE_ANSWER: the real finance modules on a COPY of the database (device VM only, D656), through the real doors.
    python3 walk_s1029.py <dir: /root/finance's *.py with the kit's three files in it> <finance.db copy>
Nothing real is written (both copied to a temp folder). Counts only -- never a name, a phone number or a clinic ID.
The control: run it on the FROM files -- it must go RED. Last line: "RESULT <passed>/<all> GREEN|RED"."""
import os, shutil, sqlite3, sys, tempfile, types
SRC, DB0 = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ["TZ"] = "Asia/Kolkata"
import time; time.tzset()                                   # noqa: E702
T = tempfile.mkdtemp(prefix="w1029."); CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*", "*.gz", "*.log"))
DB = os.path.join(T, "finance.db"); shutil.copy(DB0, DB); sys.path.insert(0, CODE)
res = []
def ok(n, c, why=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (("  [%s]" % why) if why != "" else ""))
def end():
    shutil.rmtree(T, ignore_errors=True); bad = res.count(False)
    print("RESULT %d/%d %s" % (len(res) - bad, len(res), "GREEN" if not bad else "RED")); sys.exit(1 if bad else 0)
try:
    import records as R, slip_log as SL, slip_adjust as SA, day_check as DC
    from flask import Flask
    con = sqlite3.connect(DB, check_same_thread=False); con.row_factory = sqlite3.Row
    R.ensure(con); SL.ensure(con); SL.pend_ensure(con); R.drive_list = lambda fid: (None, "walk: no Drive")
    USER = {"u": {"user": "shavez", "roles": ["maker"]}}
    app = Flask("w1029"); app.secret_key = "walk"
    R.init(app, lambda: con, lambda *a, **k: (USER["u"], None), None)
    SL.init(app, lambda: con, lambda *a, **k: (USER["u"], None), None)
    c = app.test_client()
    # ---- X: one answer for an X-ray with no photo
    xs = SL.xray_pending(con)
    ck = {i["key"] for i in R.check_items(con) if i["kind"] == "xray_missing"}
    both = [o["key"] for o in xs if o["key"] in ck]
    ok("X01 the copy has X-rays open on both Report baaki and Check karein (three needed)", len(both) >= 3, "report baaki %d, both %d" % (len(xs), len(both)))
    k1, k2 = both[0], both[1]
    n_rc = con.execute("SELECT COUNT(*) FROM record_check").fetchone()[0]
    USER["u"] = {"user": "shavez", "roles": ["maker"]}
    r = c.post(R.CP + "/answer", data={"key": k1, "a": "not_done"})
    got = con.execute("SELECT answer FROM record_check WHERE key=?", (k1,)).fetchone()
    ok("X02 Shavez answers 'X-ray nahi hua' on Check karein (the real door)", r.status_code in (200, 302, 303) and got is not None and got[0] == "not_done")
    xs2 = SL.xray_pending(con)
    ok("X03 ... and it leaves reception's Report baaki at once", k1 not in {o["key"] for o in xs2} and len(xs2) == len(xs) - 1)
    USER["u"] = {"user": "reception", "roles": ["maker"]}
    h = c.get("/finance/slips/pending?t=xray").get_data(as_text=True)
    main = h.split('id="xa"')[0]
    ok("X04 the Report baaki page itself: one row fewer in its list", main.count('<div class="lrow') == len(SL._floor_pend(con, USER["u"], xs2)[0]),
       "rows %d" % main.count('<div class="lrow'))
    ok("X04b ... and stands for 2 days in its own closed section with who wrote it (the safety net)",
       'id="xa"' in h and "(Check karein)" in h and '<details class="sec" open' in h.split('id="xa"')[0] and h.count('id="xa"') == 1)
    pc = SL.pending_counts(con)
    ok("X05 the console's Report baaki count follows", int(pc.get("xray") or 0) == len(xs2), "xray %s" % pc.get("xray"))
    con.execute("INSERT OR REPLACE INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?)",
                (k2, "xray_missing", "", "asked", "walk", "walk", "2026-12-01 07:00:00")); con.commit()
    ok("X06 'File baad mein daalenge' on Check karein does not hide it from Report baaki", k2 in {o["key"] for o in SL.xray_pending(con)})
    USER["u"] = {"user": "reception", "roles": ["maker"]}
    r = c.post("/finance/slips/pending/act", data={"key": k1, "act": "put"})
    ok("X06b reception's 'Photo daal di' on the safety-net row opens it again (Report baaki and Check karein)",
       r.status_code in (200, 302, 303) and k1 in {o["key"] for o in SL.xray_pending(con)} and
       con.execute("SELECT answer FROM record_check WHERE key=?", (k1,)).fetchone()[0] == "asked")
    con.execute("UPDATE record_check SET answer='not_done', answered_at='2026-11-01 10:00:00' WHERE key=?", (k1,)); con.commit()
    h2 = c.get("/finance/slips/pending?t=xray").get_data(as_text=True)
    xa2 = h2.split('id="xa"')[1] if 'id="xa"' in h2 else ""
    ok("X06c an answer older than 2 days: no longer on Report baaki at all", k1 not in {o["key"] for o in SL.xray_pending(con)} and
       ('value="%s"' % k1) not in h2)
    k3 = next((o["key"] for o in xs2 if o["key"] in ck and o["key"] != k2), None)
    USER["u"] = {"user": "reception", "roles": ["maker"]}
    r = c.post("/finance/slips/pending/act", data={"key": k3, "act": "not_done"}) if k3 else None
    ok("X07 the other way (as before): 'X-ray nahi hua' on Report baaki leaves Check karein", k3 and r.status_code in (200, 302, 303) and
       k3 not in {i["key"] for i in R.check_items(con)})
    real = SL._s1029_xray_pending_before
    con2 = types.SimpleNamespace(execute=lambda *a, **k: 1 / 0)
    SL._s1029_xray_pending_before = lambda con: [{"key": "xm:a"}]
    try:
        f = SL.xray_pending(con2)
    finally:
        SL._s1029_xray_pending_before = real
    ok("X08 a fault reading the answers: the list as it was", f == [{"key": "xm:a"}])
    # ---- D: the digits test at the last two doors (F-1879)
    calls = []
    SA._s1029_add_cancel_before = lambda *a, **k: (calls.append(a[3]), 77)[1]
    mem = sqlite3.connect(":memory:"); mem.execute("CREATE TABLE slip(id INTEGER, clinic_id TEXT)")
    mem.execute("INSERT INTO slip VALUES (1, ''), (2, 'OLD7')")
    try:
        SA.add_cancel(mem, "w", 1, "ab12", "never_taken"); ok("D01 radd on a parchi with no ID: a lettered ID refused", False)
    except SA.AdjustError as e:
        ok("D01 radd on a parchi with no ID: a lettered ID refused, in the radd form's own words (no 'ID nahi hai' there)", str(e) == SA.S1029_RADD_MSG and "Docterz" in str(e))
    ok("D02 ... digits pass", SA.add_cancel(mem, "w", 1, "123456", "never_taken") == 77)
    ok("D03 a parchi that already carries an old lettered ID can still be refunded", SA.add_cancel(mem, "w", 2, "OLD7", "returned") == 77 and calls == ["123456", "OLD7"])
    con.execute("INSERT INTO patient_ref(clinic_id, name) VALUES ('WALKAB1', 'walk')")   # a made-up lettered patient, in the copy only
    kp = "WALKAB1" if SL._s1025_id_ok(con, "WALKAB1") else None
    class Px:                                            # the copy, but the parchi asked about has no ID yet
        def execute(self, sql, *a):
            return mem.execute("SELECT '' ") if sql.startswith("SELECT clinic_id FROM slip WHERE id=?") else con.execute(sql, *a)
    ok("D04 a known patient's lettered ID passes (the clinic's own list; a made-up one on the copy)", kp is not None and SA.add_cancel(Px(), "w", 1, kp, "never_taken") == 77)
    fx = []
    DC._s1029_fix_id_before = lambda *a: (fx.append(a[3]), ("ok", ""))[1]
    a = DC._fix_id(con, {}, 1, "zz9", "w", False); b = DC._fix_id(con, {}, 1, "4567", "w", True); e = DC._fix_id(con, {}, 1, "zz9", "w", True)
    ok("D05 the day check's 'ID theek karein': a lettered unknown ID refused (Hindi / English); digits go on",
       a[0] == "" and "Docterz" in a[1] and e[0] == "" and "digits only" in e[1] and b == ("ok", "") and fx == ["4567"])
    ok("D06 nothing of the X-ray walk wrote outside its two answers", con.execute("SELECT COUNT(*) FROM record_check").fetchone()[0] <= n_rc + 4)
except Exception as e:                                       # noqa: BLE001
    import traceback; tb = traceback.extract_tb(sys.exc_info()[2])[-1]
    ok("Z99 the walk ran to its end", False, "%s at %s:%s" % (type(e).__name__, os.path.basename(tb.filename), tb.lineno))
end()
