#!/usr/bin/env python3
"""walk_s1028.py -- S1028_CLEAN_LIST's LIVE-SHAPE walk: the real finance modules on a COPY of the database (device VM only, D656).
    python3 walk_s1028.py <dir: /root/finance's *.py with the kit's records.py in it> <finance.db copy>
Nothing real is written (both copied to a temp folder). Counts only -- never a name, a phone number or a clinic ID.
The control: run it on the FROM records.py -- it must go RED. Last line: "RESULT <passed>/<all> GREEN|RED"."""
import collections, os, shutil, sqlite3, sys, tempfile
SRC, DB0 = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ["TZ"] = "Asia/Kolkata"
import time; time.tzset()                                   # noqa: E702
T = tempfile.mkdtemp(prefix="w1028."); CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*", "*.gz", "*.log"))
DB = os.path.join(T, "finance.db"); shutil.copy(DB0, DB); sys.path.insert(0, CODE)
res = []
def ok(n, c, why=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (("  [%s]" % why) if why != "" else ""))
def end():
    shutil.rmtree(T, ignore_errors=True); bad = res.count(False)
    print("RESULT %d/%d %s" % (len(res) - bad, len(res), "GREEN" if not bad else "RED")); sys.exit(1 if bad else 0)
try:
    import records as R
    import check_screens as CS
    from flask import Flask
    con = sqlite3.connect(DB, check_same_thread=False); con.row_factory = sqlite3.Row
    R.ensure(con); R.drive_list = lambda fid: (None, "walk: no Drive")
    n_rc0 = con.execute("SELECT COUNT(*) FROM record_check").fetchone()[0]
    ALL = R.check_items(con)
    import datetime as _dt
    def _ago(n):
        return (_dt.date.fromisoformat(R._today()) - _dt.timedelta(days=n)).isoformat()
    MADE = [{"key": "wa:walk0001", "kind": "wa", "clinic_id": "", "day": _ago(3), "name": "", "hi": "", "en": "", "why": ""},
            {"key": "xm:walk:new", "kind": "xray_missing", "clinic_id": "", "day": _ago(5), "name": "", "hi": "", "en": "", "why": ""},
            {"key": "xm:walk:old", "kind": "xray_missing", "clinic_id": "", "day": _ago(40), "name": "", "hi": "", "en": "", "why": ""}]
    ALL = ALL + MADE                                         # made-up items (in the list only, never the database): every rule is tested every day
    allk = collections.Counter(i["kind"] for i in ALL)
    U = {"reception": {"user": "reception", "roles": ["maker"]}, "alisha": {"user": "alisha", "roles": ["maker"]},
         "shavez": {"user": "shavez", "roles": ["maker"]}, "manoj": {"user": "manoj", "roles": ["checker"]}}
    K = {w: collections.Counter(i["kind"] for i in R._floor_items(con, u, ALL)) for w, u in U.items()}
    print("MEASURE all " + str(sorted(allk.items())))
    for w in U:
        print("MEASURE %s %s" % (w, sorted(K[w].items())))
    ok("S01 the list to judge holds WhatsApp items and X-rays with no photo, young and old (the made-up three at least)",
       allk["wa"] >= 1 and sum(1 for i in ALL if i["kind"] == "xray_missing" and R._age(i["day"]) > 30) >= 1 and
       sum(1 for i in ALL if i["kind"] == "xray_missing" and R._age(i["day"]) <= 30) >= 1, "real %d" % len(R.check_items(con)))
    for w in ("reception", "alisha"):
        ok("S02 %s: no WhatsApp item, no X-ray-with-no-photo item on Check karein" % w, K[w]["wa"] == 0 and K[w]["xray_missing"] == 0)
        bw = collections.Counter(i["kind"] for i in R._s1028_floor_before(con, U[w], ALL))
        ok("S03 %s: every other kind exactly as before (blood, lab ID, X-ray files)" % w,
           all(K[w][k] == v for k, v in bw.items() if k not in ("wa", "xray_missing")))
    young = sum(1 for i in ALL if i["kind"] == "xray_missing" and R._age(i["day"]) <= 30)
    ok("S04 shavez: no WhatsApp item; the X-rays with no photo of the last 30 days are his, older ones not",
       K["shavez"]["wa"] == 0 and K["shavez"]["xray_missing"] == young and young < allk["xray_missing"], "his %d of %d" % (young, allk["xray_missing"]))
    ok("S05 the doctors (his login): everything kept, WhatsApp too", K["manoj"]["wa"] == allk["wa"] and K["manoj"]["xray_missing"] == allk["xray_missing"])
    before = collections.Counter(i["kind"] for i in R._s1028_floor_before(con, U["shavez"], ALL))
    ok("S06 nothing else moved for shavez (only WhatsApp and the old X-rays left his list)",
       before["wa"] > 0 and K["shavez"]["wa"] == 0 and all(K["shavez"][k] == v for k, v in before.items() if k not in ("wa", "xray_missing")))
    c0 = R.check_line(con)[1]; ok("S07 his console line counts as before (every item)", c0 == len(R.check_items(con)), "n %d" % c0)
    # the page and the red bar, through the real doors
    USER = {"u": U["reception"]}
    app = Flask("w1028"); app.secret_key = "walk"
    R.init(app, lambda: con, lambda *a, **k: (USER["u"], None), None)
    c = app.test_client()
    for w in ("reception", "shavez"):
        USER["u"] = U[w]
        h = c.get("/finance/checks").get_data(as_text=True)
        nforms = h.count('<form class="ck"')
        d = c.get("/finance/checks/api/bar").get_json() or {}
        exp = sum(1 for i in R._floor_items(con, U[w], R.check_items(con)) if i["kind"] != "xray_file")
        ok("S08 %s: Check karein's 'Aur sawaal' and the red bar's count agree with the cleaned list" % w,
           nforms == exp and d.get("open", -1) >= exp, "forms %d bar %s" % (nforms, d.get("open")))
    ok("S09 nothing written or answered (record_check rows the same)", con.execute("SELECT COUNT(*) FROM record_check").fetchone()[0] == n_rc0)
    real = CS._lab_ok
    CS._lab_ok = lambda con, u: 1 / 0
    try:
        f = R._floor_items(con, U["reception"], ALL)
    finally:
        CS._lab_ok = real
    ok("S10 a fault in the cleaning: the list as it was (nothing lost)", len(f) == len(R._s1028_floor_before(con, U["reception"], ALL)))
    real757 = R._s757; R._s757 = None
    try:
        f2 = R._floor_items(con, U["manoj"], ALL); b2 = R._s1028_floor_before(con, U["manoj"], ALL)
    finally:
        R._s757 = real757
    ok("S11 no check_screens: the list exactly as the rules before this kit give it, WhatsApp kept", len(f2) == len(b2) and any(i["kind"] == "wa" for i in f2))
except Exception as e:                                       # noqa: BLE001
    import traceback; tb = traceback.extract_tb(sys.exc_info()[2])[-1]
    ok("S99 the walk ran to its end", False, "%s at %s:%s" % (type(e).__name__, os.path.basename(tb.filename), tb.lineno))
end()
