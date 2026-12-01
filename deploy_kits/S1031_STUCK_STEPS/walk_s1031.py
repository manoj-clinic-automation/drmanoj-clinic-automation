#!/usr/bin/env python3
"""walk_s1031.py -- S1031_STUCK_STEPS: the real finance modules on a COPY of the database (device VM only, D656); a made-up stuck filing
(in the list only, never the database). python3 walk_s1031.py <dir: /root/finance's *.py with the kit's records.py> <finance.db copy>
Counts only. The control: the FROM records.py -- RED at T01. Last line: "RESULT <passed>/<all> GREEN|RED"."""
import os, shutil, sqlite3, sys, tempfile
SRC, DB0 = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ["TZ"] = "Asia/Kolkata"
import time; time.tzset()                                   # noqa: E702
T = tempfile.mkdtemp(prefix="w1031."); CODE = os.path.join(T, "finance")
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
    from flask import Flask
    con = sqlite3.connect(DB, check_same_thread=False); con.row_factory = sqlite3.Row
    R.ensure(con); R.drive_list = lambda fid: (None, "walk: no Drive")
    STUCK = {"key": "xs:walkstuck01", "kind": "xray_stuck", "clinic_id": "", "day": "2026-11-28", "name": "", "hi": "Filing ruki hui hai: walk.jpg",
             "en": "X-ray filing stuck (walk.jpg)", "why": "re-planned 2026-11-29 10:00, still not filed", "seen": False}
    h = R._old_item_html(STUCK)
    ok("T01 the stuck filing carries the fix steps, once, above its button", h.count("Kya karein:") == 1 and h.find("Kya karein:") < h.find('<div class="ckb">')
       and "Dekh liya" in h and "X-ray upload" in h and "Dr sahab" in h
       and "_filed" in h and "X-ray check" in h and "Google Drive" not in h)
    ok("T02 still drawn red (S1025) and still a form to /finance/checks/answer", "b42318" in h and 'action="/finance/checks/answer"' in h)
    others = [i for i in R.check_items(con) if i["kind"] not in ("xray_stuck", "xray_file")][:20]
    ok("T03 every other kind exactly as before", all(R._old_item_html(i) == R._s1031_old_item_html_before(i) for i in others), "%d items" % len(others))
    real = R.check_items
    R.check_items = lambda con: real(con) + [STUCK]
    USER = {"u": {"user": "shavez", "roles": ["maker"]}}
    app = Flask("w1031"); app.secret_key = "walk"
    R.init(app, lambda: con, lambda *a, **k: (USER["u"], None), None)
    pg = app.test_client().get("/finance/checks").get_data(as_text=True)
    ok("T04 Shavez's Check karein page shows the steps with the item", pg.count("Kya karein:") == 1)
    USER["u"] = {"user": "reception", "roles": ["maker"]}
    pg2 = app.test_client().get("/finance/checks").get_data(as_text=True)
    ok("T05 reception never sees a stuck filing (S1025's rule unchanged)", "Kya karein:" not in pg2)
    USER["u"] = {"user": "manoj", "roles": ["checker", "admin", "doctor"]}
    pg3 = app.test_client().get("/finance/checks").get_data(as_text=True)
    ok("T05b the doctor's Check karein shows the steps with the item", pg3.count("Kya karein:") == 1)
    R.check_items = real
    bad = dict(STUCK); R.S1031_STEPS = None
    try:
        h2 = R._old_item_html(bad)
    finally:
        pass
    ok("T06 a fault in the steps: the item as before", h2 == R._s1031_old_item_html_before(bad))
except Exception as e:                                       # noqa: BLE001
    import traceback; tb = traceback.extract_tb(sys.exc_info()[2])[-1]
    ok("T99 the walk ran to its end", False, "%s at %s:%s" % (type(e).__name__, os.path.basename(tb.filename), tb.lineno))
end()
