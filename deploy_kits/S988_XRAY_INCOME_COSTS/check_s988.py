"""check_s988.py -- kit S988_XRAY_INCOME_COSTS. The X-rays page's tab 'Income & costs' (?tab=costs) on a COPY of the database:
every month from April is a closed row (the running month open); each month's X-rays and income equal the X-ray list's own figures
(clinic_lists.rows_for + summary, less the radd lines Docterz still bills); months before the list begins carry no income; the costs
are left to the Scan App's feed (the page names /scanapp/xray/api/fy and draws no cost figure itself); the Scan App's own page is
below, closed; other logins 403. Writes the drawn page to OUT_HTML for the browser-script test (counts and sums only -- no name).
Usage: check_s988.py MOD_DIR DB_COPY ASSETS_DB OUT_HTML [--expect-red]. Counts only."""
import os, re, shutil, sqlite3, sys, tempfile
mod, dbc, assets, outh = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
red = "--expect-red" in sys.argv
sys.path[:0] = [mod]; os.environ["ASSETS_DB"] = assets
from flask import Flask, request, g
app = Flask(__name__); app.config["TESTING"] = True
tmp = tempfile.mkdtemp(prefix="s988c_"); DB = os.path.join(tmp, "db"); shutil.copy(dbc, DB)
def db():
    if "con" not in g:
        g.con = sqlite3.connect(DB); g.con.row_factory = sqlite3.Row
    return g.con
U = {"manoj": ["checker"], "bhawna": ["checker"], "shavez": ["maker"]}
def require(*roles, unit=None):
    u = request.headers.get("X-T", "")
    return ({"user": u, "roles": U[u]}, None) if u in U and set(roles) & set(U[u]) else (None, ("no", 403))
import owner_sheets; owner_sheets.init(app, db, require, None, unit="clinic")
import xray_film; xray_film.init(app, db, require, None, unit="slips")
import clinic_lists; clinic_lists.init(app, db, require, None, unit="slips")
c = app.test_client()
r = c.get("/finance/slips/xray?tab=costs", headers={"X-T": "manoj"}); t = r.get_data(as_text=True)
rb = c.get("/finance/slips/xray?tab=costs&fy=1999", headers={"X-T": "manoj"}).get_data(as_text=True)
others = [c.get("/finance/slips/xray?tab=costs", headers={"X-T": u}).status_code for u in ("bhawna", "shavez", "nobody")]
open(outh, "w").write(t)
ok = []
def chk(n, cnd): ok.append(bool(cnd)); print(("PASS " if cnd else "FAIL ") + n)
rows = re.findall(r"<details class='ic' data-ym='(\d{4}-\d\d)' data-inc='(-?\d*)'( open)?><summary><span class='ic-row'><span>([^<]*)</span>"
                  r"<span class='ic-x'>([^<]*)</span><span>([^<]*)</span>", t)
with app.test_request_context("/finance/slips/xray"):
    con = db(); today = xray_film._today()
    fy = today.year if today.month >= 4 else today.year - 1
    want = []
    m = "%04d-04" % fy
    while m <= today.isoformat()[:7] and len(want) < 12:
        want.append(m); y, mm = int(m[:4]), int(m[5:7]) + 1
        m = "%04d-%02d" % (y + (mm > 12), mm - 12 if mm > 12 else mm)
    exp = {}
    for m in want:
        y, mm = int(m[:4]), int(m[5:7])
        import datetime as dt
        last = (dt.date(y + (mm == 12), 1 if mm == 12 else mm + 1, 1) - dt.timedelta(days=1))
        d0 = max(dt.date(y, mm, 1), dt.date.fromisoformat(clinic_lists.FROM)); d1 = min(last, today)
        if d1 < d0:
            exp[m] = None; continue
        rw = clinic_lists.rows_for(con, "xray", d0.isoformat(), d1.isoformat()); s = clinic_lists.summary(rw, "xray")
        try:
            import xray_place as XP0
            rp = XP0.radd_lines(con, clinic_lists, d0.isoformat(), d1.isoformat())[1]   # the rule itself is proved by I14 on made-up rows
        except Exception:                                              # noqa: BLE001
            rp = 0
        exp[m] = (s["n"], s["amt"] - rp, s["amt"])
    # I14: a made-up radd (a cancelled X-ray slip, approved, Docterz still billing the patient that day) -- on this copy only
    i14 = False
    try:
        import xray_place as XP
        dd = want[-1] + "-02"
        b0 = XP.income_month(con, clinic_lists, want[-1], today)
        def slip(no, cid, state, items):
            sid = con.execute("INSERT INTO slip(series, slip_no, day, clinic_id, state) VALUES('xp', ?, ?, ?, ?)", (no, dd, cid, state)).lastrowid
            for kind, p in items:
                con.execute("INSERT INTO slip_item(slip_id, kind, name, price_p) VALUES(?, ?, 'made-up', ?)", (sid, kind, p))
            return sid
        def radd(sid, cid, st, how):
            con.execute("INSERT INTO slip_adjust(slip_id, kind, cancel_how, clinic_id, day, made_by, made_at, state) VALUES(?, 'cancel', ?, ?, ?, 'w', 'w', ?)", (sid, how, cid, dd, st))
        def dz(sn, cid, p):
            con.execute("INSERT INTO clinic_day_line(business_date, section, sn, clinic_id, amount_p) VALUES(?, 'xray', ?, ?, ?)", (dd, sn, cid, p))
        radd(slip(98801, "WALK988A", "cancelled", [("xray", 50000)]), "WALK988A", "approved", "returned"); dz(98801, "WALK988A", 50000)
        radd(slip(98802, "WALK988B", "cancelled", []), "WALK988B", "approved", "never_taken"); dz(98802, "WALK988B", 30000)
        radd(slip(98803, "WALK988C", "cancelled", [("proc", 40000)]), "WALK988C", "pending", "returned"); dz(98803, "WALK988C", 40000)
        slip(98804, "WALK988D", "ok", [("proc", 20000)])
        radd(slip(98805, "WALK988D", "cancelled", [("xray", 60000)]), "WALK988D", "approved", "returned"); dz(98804, "WALK988D", 60000); dz(98805, "WALK988D", 70000)
        dz(98806, "WALK988E", 80000)
        radd(slip(98807, "WALK988F", "ok", [("xray", 60000)]), "WALK988F", "pending", "returned"); dz(98807, "WALK988F", 60000)
        slip(98808, "WALK988G", "ok", [("proc", 20000)])
        sg = slip(98809, "WALK988G", "cancelled", [])
        ig = con.execute("INSERT INTO slip_item(slip_id, kind, name, price_p, discount_p) VALUES(?, 'xray', 'made-up', 50000, 10000)", (sg,)).lastrowid
        con.execute("INSERT INTO slip_adjust(slip_id, item_id, kind, amount_p, day, made_by, made_at, state) VALUES(?, ?, 'discount', 10000, ?, 'w', 'w', 'rejected')", (sg, ig, dd))
        radd(sg, "WALK988G", "approved", "returned"); dz(98809, "WALK988G", 50000)
        b1 = XP.income_month(con, clinic_lists, want[-1], today)
        i14 = (b1["dz_p"] - b0["dz_p"] == 380000 and b1["dz_n"] - b0["dz_n"] == 7 and b1["radd_p"] - b0["radd_p"] == 290000
               and b1["radd_n"] - b0["radd_n"] == 6 and b1["income_p"] - b0["income_p"] == 150000)
    except Exception:                                                  # noqa: BLE001
        i14 = False
    con.rollback()
shutil.rmtree(tmp, ignore_errors=True)
def rs(p):
    v = int(round(p / 100.0)); s = str(abs(v))
    if len(s) > 3:
        h, tl = s[:-3], s[-3:]; parts = []
        while len(h) > 2: parts.insert(0, h[-2:]); h = h[:-2]
        if h: parts.insert(0, h)
        s = ",".join(parts + [tl])
    return ("-" if v < 0 else "") + "Rs " + s
got = {m: (inc, op, nm, n, ic) for m, inc, op, nm, n, ic in rows}
for m in want:
    got.setdefault(m, ("x", "", "", "x", "x"))
chk("I1 the tab answers 200 for him, titled Income & costs", r.status_code == 200 and "Income &amp; costs</a>" in t and "Traceback" not in t)
chk("I2 every month from April to this month is a row, newest first", [x[0] for x in rows] == list(reversed(want)))
chk("I3 only the running month is open", [m for m, x in got.items() if x[1]] == [want[-1]])
chk("I4 each month's X-rays = the X-ray list's own count", all((exp[m] is None and got[m][3] == "&mdash;") or (exp[m] is not None and got[m][3] == "%d" % exp[m][0]) for m in want))
chk("I5 each month's income = the X-ray list's own total, less the radd lines it shows", all((exp[m] is None and got[m][0] == "") or (exp[m] is not None and got[m][0] == str(exp[m][1]) and got[m][4] == rs(exp[m][1])) for m in want))
chk("I6 at least one month holds income (the list begins 1-Oct)", any(exp[m] for m in want))
chk("I7 the months before the list begins say so and carry no income", all(got[m][0] == "" for m in want if exp[m] is None) and ("The X-ray list begins on" in t if any(exp[m] is None for m in want) else True))
yi = sum(exp[m][1] for m in want if exp[m]); yn = sum(exp[m][0] for m in want if exp[m])
chk("I8 the year's X-rays and income = the months added up", ("<p class='sz'><b>%d</b></p>" % yn) in t and ("<p class='sz'><b>%s</b></p>" % rs(yi)) in t)
costs = re.findall(r"data-ic='cost'>([^<]*)</span>", t)
chk("I9 costs are read from the Scan App's feed, never drawn here", ("/scanapp/xray/api/fy?ym=%s" % want[-1]) in t and len(costs) == len(want) and all(x in ("&hellip;", "&mdash;") for x in costs))
chk("I10 the Scan App's own page is below, closed", re.search(r"<details class='card'><summary><b>The Scan App's own X-ray costs page</b>.*?<iframe src='/scanapp/xray'", t, re.S) is not None)
chk("I11 a year before the list falls back to this year", rb.count("<details class='ic'") == len(want))
chk("I12 every other login refused 403", others == [403, 403, 403])
chk("I13 each open month links its own X-ray list", all(("tab=list&amp;m=%s'" % m) in t for m in want if exp[m]))
chk("I14 radd lines Docterz still bills are taken out as the morning check holds them: an X-ray radd, an unwritten parchi's radd, a pending procedure radd, only the radd's own amount beside a live parchi (a rejected chhoot at full rate); a pending radd on a written parchi takes its own lines out; a plain Docterz-only line stays (made-up, this copy)", i14)
n_ok = sum(ok); print("CHECK S988: %d/%d, %d FAIL" % (n_ok, len(ok), len(ok) - n_ok))
sys.exit((0 if n_ok < len(ok) else 1) if red else (0 if n_ok == len(ok) else 1))
