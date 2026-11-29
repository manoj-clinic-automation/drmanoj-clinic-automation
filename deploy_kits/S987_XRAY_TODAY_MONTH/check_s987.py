"""check_s987.py -- kit S987_XRAY_TODAY_MONTH. The Today page's count card runs from the 1st of the month: its heading names the
month and starts on the 1st (or says no morning is counted yet this month), and its machine films equal the 'Films used' of the
month-so-far card (the same spans). Usage: check_s987.py MOD_DIR DB_COPY ASSETS_DB [--expect-red]. Counts only."""
import os, re, shutil, sqlite3, sys, tempfile
mod, dbc, assets = sys.argv[1], sys.argv[2], sys.argv[3]
red = "--expect-red" in sys.argv
sys.path[:0] = [mod]; os.environ["ASSETS_DB"] = assets
from flask import Flask, request, g
app = Flask(__name__); app.config["TESTING"] = True
tmp = tempfile.mkdtemp(prefix="s987c_"); DB = os.path.join(tmp, "db"); shutil.copy(dbc, DB)
def db():
    if "con" not in g:
        g.con = sqlite3.connect(DB); g.con.row_factory = sqlite3.Row
    return g.con
def require(*roles, unit=None):
    return ({"user": "manoj", "roles": ["checker"]}, None) if request.headers.get("X-T") == "manoj" else (None, ("no", 403))
import owner_sheets; owner_sheets.init(app, db, require, None, unit="clinic")
import xray_film; xray_film.init(app, db, require, None, unit="slips")
import clinic_lists; clinic_lists.init(app, db, require, None, unit="slips")
t = app.test_client().get("/finance/slips/xray", headers={"X-T": "manoj"}).get_data(as_text=True)
import datetime as _dt
with app.test_request_context("/finance/slips/xray"):
    con = db(); today = xray_film._today(); sp, ds = xray_film.log_spans(con, today)
    ym = today.isoformat()[:7]; ms = [x for x in sp if x["end"][:7] == ym]
    want_sl = None; pending = bool(ms) and any(x.get("pending") for x in ms)
    if ms:
        sf = xray_film.slip_films(con, today.replace(day=1).isoformat(), ms[-1]["end"])
        want_sl = sum(int(sf.get(k) or 0) for k in xray_film.SIZE_KEYS)
shutil.rmtree(tmp, ignore_errors=True)
MON = ("JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER")
ok = []
def chk(n, c): ok.append(bool(c)); print(("PASS " if c else "FAIL ") + n)
m = re.search(r"<h3>([A-Z]+) &middot; [A-Z]{3} 01-[A-Z]{3} TO [A-Z]{3} \d\d-[A-Z]{3}</h3>", t) or \
    re.search(r"<h3>([A-Z]+) &middot; [A-Z]{3} \d\d-[A-Z]{3} TO [A-Z]{3} \d\d-[A-Z]{3}</h3><p class='mut'>From [A-Z][a-z]{2} \d\d-[A-Z][a-z]{2}, the first morning counted this month", t)
none = "FROM THE 1ST</h3><p>No morning counted this month yet." in t
chk("C1 the count card starts on the 1st of the month (or names its first count, or says none counted yet)", (m is not None and m.group(1) in MON) or none)
a = re.search(r"used by the machine <b>(\d+)</b>", t)
b = re.search(r"Films used \(morning counts ending this month\)</p><p class='sz'><b>(\d+) <span class='sm'>[^<]*</span> &middot; (\d+) <span", t)
chk("C2 the card's machine films = the month's Films used", bool(none or (a and b and int(a.group(1)) == int(b.group(1)) + int(b.group(2)))))
chk("C3 the page answered with no error", "Traceback" not in t and "X-rays</p>" in t)
cs = re.search(r"<b>(\d+)</b> films? on the slips</p>", t)
chk("C4 the films on the slips from the 1st = xray_film's own slip_films(1st, last day)", (not ms) or (cs is not None and int(cs.group(1)) == want_sl))
chk("C5 a late count still waiting: its gap held back, not shown as the gap", (not pending) or ("its gap is held back" in t))
chk("C6 no false 'No morning counted' when this month has a count", not (any(d[:7] == ym for d in ds) and "No morning counted this month yet" in t))
n_ok = sum(ok)
print("CHECK S987: %d/%d, %d FAIL" % (n_ok, len(ok), len(ok) - n_ok))
sys.exit((0 if n_ok < len(ok) else 1) if red else (0 if n_ok == len(ok) else 1))
