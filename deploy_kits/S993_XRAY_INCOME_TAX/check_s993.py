"""check_s993.py -- kit S993_XRAY_INCOME_TAX. The refined X-rays page and his X-ray costing, on a COPY of the database (counts
and sums only -- no name is printed). Carries S987's C1-C6 and S988's I1-I13 onto the new markup, and adds the costing rules (D1133):
the seed, the lines of a month, the staff share, the capital paid back with interest, the replacement fund, a month with no report,
a month before the fund, a month inside the recovery; the settings POST (manoj only, audited, a bad figure saves nothing). Writes the
drawn Today and Income & costs pages and the expected figures to OUT_DIR for js_s992.js.
Usage: check_s993.py MOD_DIR DB_COPY ASSETS_DB OUT_DIR [--expect-red]"""
import datetime as dt, json, os, re, shutil, sqlite3, sys, tempfile
mod, dbc, assets, outd = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
red = "--expect-red" in sys.argv
sys.path[:0] = [mod]; os.environ["ASSETS_DB"] = assets
from flask import Flask, request, g
app = Flask(__name__); app.config["TESTING"] = True
tmp = tempfile.mkdtemp(prefix="s993c_"); DB = os.path.join(tmp, "db"); shutil.copy(dbc, DB)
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
ok = []
def chk(n, cnd):
    ok.append(bool(cnd)); print(("PASS " if cnd else "FAIL ") + n)
def raw(sql, *a):
    k = sqlite3.connect(DB)
    try:
        return k.execute(sql, a).fetchall()
    except sqlite3.Error:
        return []
    finally:
        k.close()
def cm_of(t):
    m = re.search(r"<script type='application/json' id='xp-cm'>(.*?)</script>", t, re.S)
    return json.loads(m.group(1).replace("<\\/", "</")) if m else None
_k = sqlite3.connect(DB); _k.execute("DROP TABLE IF EXISTS xray_cost_setting"); _k.execute("DROP TABLE IF EXISTS xray_cost_audit"); _k.commit(); _k.close()
had = raw("SELECT name FROM sqlite_master WHERE name IN ('xray_cost_setting','xray_cost_audit')")
chk("K0 the copy starts without S992's two tables (dropped on this copy, so a reinstall proves the seed too)", had == [])
r = c.get("/finance/slips/xray", headers={"X-T": "manoj"}); t = r.get_data(as_text=True)
open(os.path.join(outd, "today.html"), "w").write(t)
# ---- the seed
seed = raw("SELECT key, value_text, set_by FROM xray_cost_setting ORDER BY key")
aud = raw("SELECT key, who, old_text FROM xray_cost_audit")
want_seed = {"staff_month": "35000", "power_month": "3000", "clean_month": "500", "envelope_each": "4", "other_month": "0",
             "interest_pct": "7", "fund_price": "1200000", "fund_due": "2033-07", "fund_from": "2026-11",
             "tax_deemed_pct": "50", "tax_slab_pct": "30", "tax_cess_pct": "4"}
chk("K1 the first open seeds his settings once from the design's defaults, every row set_by 'seed'",
    len(seed) == 13 and all(s[2] == "seed" for s in seed) and all(dict((s[0], s[1]) for s in seed).get(k) == v for k, v in want_seed.items())
    and json.loads(dict((s[0], s[1]) for s in seed)["capital"]) == [["Fuji FDR system", 1200000, "2023-07", 3], ["Room AC", 30000, "2023-07", 3]])
chk("K2 every seed row audited who='seed', old empty", len(aud) == 13 and all(a[1] == "seed" and a[2] is None for a in aud))
c.get("/finance/slips/xray?tab=costs", headers={"X-T": "manoj"})
chk("K3 a second open seeds nothing more", len(raw("SELECT * FROM xray_cost_audit")) == 13 and len(raw("SELECT * FROM xray_cost_setting")) == 13)
# ---- S987's C1-C6 on the refined month card
with app.test_request_context("/finance/slips/xray"):
    con = db(); today = xray_film._today(); sp, ds = xray_film.log_spans(con, today)
    ym = today.isoformat()[:7]; ms = [x for x in sp if x["end"][:7] == ym]
    pending = bool(ms) and any(x.get("pending") for x in ms)
    want_sl = want_ma = want_n = None
    if ms:
        sf = xray_film.slip_films(con, today.replace(day=1).isoformat(), ms[-1]["end"]); want_sl = sum(int(sf.get(k) or 0) for k in xray_film.SIZE_KEYS)
        want_ma = sum(int(x["machine"].get(k) or 0) for x in ms for k in xray_film.SIZE_KEYS)
        want_n = clinic_lists.summary(clinic_lists.rows_for(con, "xray", today.replace(day=1).isoformat(), ms[-1]["end"]), "xray")["n"]
MON = ("JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER")
hm = re.search(r"<h3 class='xp-mo'>([A-Z]+) &middot; [A-Z]{3} 01-[A-Z]{3} TO [A-Z]{3} \d\d-[A-Z]{3}</h3>", t)
none = "FROM THE 1ST</h3>" in t and "No morning counted this month yet." in t
chk("C1 the month card starts on the 1st (or says none counted yet)", (hm is not None and hm.group(1) in MON) or none)
strip = re.search(r"<div class='xp-strip'><div><p class='xp-k'>X-rays</p><p class='xp-v'>([^<]*)</p></div><div><p class='xp-k'>Films on the "
                  r"slips</p><p class='xp-v'>([^<]*)</p></div><div><p class='xp-k'>Used by the machine</p><p class='xp-v'>([^<]*)</p></div>", t)
fu = re.search(r"Films used</p><p class='xp-v20'>(\d+) <span class='xp-s'>[^<]*</span> &middot; (\d+) <span", t)
chk("C2 the card's machine films = the month's Films used = the spans' own", none or (strip and fu and int(strip.group(3)) == int(fu.group(1)) + int(fu.group(2)) == want_ma))
chk("C3 the page answered with no error, X-rays header", r.status_code == 200 and "Traceback" not in t and "X-rays</p>" in t)
chk("C4 films on the slips from the 1st = xray_film's own slip_films; X-rays = the X-ray list's own count",
    (not ms) or (strip is not None and int(strip.group(2)) == want_sl and int(strip.group(1)) == want_n))
chk("C5 a late count still waiting: its gap held back", (not pending) or ("its gap is held back" in t))
chk("C6 no false 'No morning counted' when this month has a count", not (any(d[:7] == ym for d in ds) and "No morning counted this month yet" in t))
# ---- the refined look (D1133)
head = t.split("<div class='xp-head'>", 1)[-1].split("</nav></div>", 1)[0]
chk("L1 the header: Portal a solid pill with an icon, the X-ray icon tile, 5 icon tabs, the current one on",
    "<a class='xp-back' href='/portal'><svg" in head and "class='xp-ic'><svg" in head and head.count("<svg") == 7
    and head.count("href='/finance/slips/xray?tab=") == 5 and head.count("class='on'") == 1)
chk("L2 the page is 1440 px wide on every tab and has no emoji", "html body{max-width:1440px" in t and not re.search("[\U0001F300-\U0001FAFF]", t))
chk("L3 every action on Today is a rounded button (pill), none a bare text link",
    all(a.startswith("<a class='xp-pill") or a.startswith("<a class='xp-back") or "aria-current" in a or "href='/finance/slips/xray?tab=" in a
        for a in re.findall(r"<a [^>]*>", t)))
chk("L4 Today: two film cards with a status chip, the month card spans two, Needs you, the month so far with net + the two eye openers",
    t.count("<section class='xp-card' aria-label='") >= 3 and "xp-span2" in t and "aria-label='Needs you'" in t
    and all(("data-xc='%s'" % k) in t for k in ("net", "per", "be")) and "Real cost of one X-ray" in t and "Break-even" in t)
cm = cm_of(t)
chk("L5 Today carries this month's cost model and asks the Scan App's feed for this month only",
    cm is not None and list(cm["m"]) == [ym] and ("/scanapp/xray/api/fy?ym=%s" % ym) in t)
# ---- Income & costs: S988's I1-I13 on the new markup
r2 = c.get("/finance/slips/xray?tab=costs", headers={"X-T": "manoj"}); t2 = r2.get_data(as_text=True)
open(os.path.join(outd, "costs.html"), "w").write(t2)
rb = c.get("/finance/slips/xray?tab=costs&fy=1999", headers={"X-T": "manoj"}).get_data(as_text=True)
others = [c.get("/finance/slips/xray?tab=costs", headers={"X-T": u}).status_code for u in ("bhawna", "shavez", "nobody")]
rows = re.findall(r"<details class='ic' data-ym='(\d{4}-\d\d)' data-inc='(-?\w*)'( open)?><summary><span class='ic-row'><span class='ic-mo'>([^<]*)"
                  r"</span><span class='ic-x'>([^<]*)</span><span>([^<]*)</span>", t2)
with app.test_request_context("/finance/slips/xray"):
    con = db(); today = xray_film._today()
    fy = today.year if today.month >= 4 else today.year - 1
    want, m = [], "%04d-04" % fy
    while m <= today.isoformat()[:7] and len(want) < 12:
        want.append(m); y, mm = int(m[:4]), int(m[5:7]) + 1
        m = "%04d-%02d" % (y + (mm > 12), mm - 12 if mm > 12 else mm)
    import xray_place as XP
    exp = {}
    for m in want:
        y, mm = int(m[:4]), int(m[5:7])
        last = dt.date(y + (mm == 12), 1 if mm == 12 else mm + 1, 1) - dt.timedelta(days=1)
        d0 = max(dt.date(y, mm, 1), dt.date.fromisoformat(clinic_lists.FROM)); d1 = min(last, today)
        if d1 < d0:
            exp[m] = None; continue
        s = clinic_lists.summary(clinic_lists.rows_for(con, "xray", d0.isoformat(), d1.isoformat()), "xray")
        rp = XP.radd_lines(con, clinic_lists, d0.isoformat(), d1.isoformat())[1]
        exp[m] = (s["n"], s["amt"] - rp)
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
chk("I1 the tab answers 200 for him, titled Income & costs", r2.status_code == 200 and "Income &amp; costs</a>" in t2 and "Traceback" not in t2)
chk("I2 every month from April to this month is a row, newest first", [x[0] for x in rows] == list(reversed(want)))
chk("I3 only the running month is open", [m for m, x in got.items() if x[1]] == [want[-1]])
chk("I4 each month's X-rays = the X-ray list's own count", all((exp[m] is None and got[m][3] == "&mdash;") or (exp[m] is not None and got[m][3] == "%d" % exp[m][0]) for m in want))
chk("I5 each month's income = the X-ray list's own total, less the radd lines it shows", all((exp[m] is None and got[m][0] == "") or (exp[m] is not None and got[m][0] == str(exp[m][1]) and got[m][4] == rs(exp[m][1])) for m in want))
chk("I6 at least one month holds income (the list begins 1-Oct)", any(exp[m] for m in want))
chk("I7 the months before the list begins say so and carry no income", all(got[m][0] == "" for m in want if exp[m] is None) and ("The X-ray list begins on" in t2 if any(exp[m] is None for m in want) else True))
yi = sum(exp[m][1] for m in want if exp[m]); yn = sum(exp[m][0] for m in want if exp[m])
chk("I8 the year's X-rays and income = the months added up", ("<p class='xp-v20'><b>%d</b></p>" % yn) in t2 and ("<p class='xp-v20'><b>%s</b></p>" % rs(yi)) in t2)
costs = re.findall(r"data-ic='cost'>([^<]*)</span>", t2)
chk("I9 the Scan App's bills are read from its feed, never drawn here", ("/scanapp/xray/api/fy?ym=%s" % want[-1]) in t2 and len(costs) == len(want) and all(x in ("&hellip;", "&mdash;") for x in costs))
chk("I10 the Scan App's own page is below, closed, with a Show it pill", re.search(r"<details class='xp-card'><summary><span class='xp-ti'><svg.*?</svg></span><b>The Scan App's own X-ray costs page</b>.*?Show it.*?<iframe src='/scanapp/xray'", t2, re.S) is not None)
chk("I11 a year before the list falls back to this year", rb.count("<details class='ic'") == len(want))
chk("I12 every other login refused 403", others == [403, 403, 403])
chk("I13 each month with income links its own X-ray list (a pill)", all(("<a class='xp-pill' href='/finance/slips/xray?tab=list&amp;m=%s'" % m) in t2 for m in want if exp[m]))
cm2 = cm_of(t2)
chk("I14 the page carries one cost model month for every row, with the X-ray list's own count and income", cm2 is not None and sorted(cm2["m"]) == want
    and all(cm2["m"][m]["n"] == (exp[m][0] if exp[m] else None) and cm2["m"][m]["inc"] == (exp[m][1] if exp[m] else None) for m in want))
# ---- the costing rules (D1133), each line worked again here by plain arithmetic
rev = {r[0]: (r[1], r[2]) for r in raw("SELECT substr(business_date,1,7), SUM(xray_amount_p), SUM(cons_amount_p+xray_amount_p+proc_amount_p) FROM clinic_day_revenue GROUP BY 1")}
def ymn(s): return int(s[:4]) * 12 + int(s[5:7]) - 1
def share(m):
    if m in rev and rev[m][1]: return rev[m][0] / rev[m][1]
    x = tt = 0
    for k in (1, 2, 3):
        n = ymn(m) - k; p = rev.get("%04d-%02d" % (n // 12, n % 12 + 1))
        if p: x += p[0]; tt += p[1]
    return x / tt if tt else None
I = 1.07 ** (1 / 12.0) - 1
FUND = 1200000 * I / ((1 + I) ** 80 - 1)
ANN = lambda P: P * 0.07 / (1 - 1.07 ** -3) / 12
_tdy = None
with app.test_request_context("/finance/slips/xray"):
    _tdy = xray_film._today()
def _frac(m):
    if m != _tdy.isoformat()[:7]:
        return 1.0
    y, mo = int(m[:4]), int(m[5:7])
    dim = ((dt.date(y + (mo == 12), 1 if mo == 12 else mo + 1, 1)) - dt.timedelta(days=1)).day
    return _tdy.day / float(dim)
def yours(m, n, inc=None):
    var = (n or 0) * 4 + ((inc / 100.0) * 0.5 * 0.30 * 1.04 if inc else 0)
    fx = 3000 + 500 + 0
    sh = share(m)
    fx += 35000 * sh if sh is not None else 0
    if ymn("2026-11") <= ymn(m) < ymn("2033-07"): fx += FUND
    if ymn("2023-07") <= ymn(m) < ymn("2023-07") + 36: fx += ANN(1200000) + ANN(30000)
    return var, fx * _frac(m)
expv = {}
for m in want:
    e = cm2["m"][m] if cm2 else None
    yv = sum(x[2] for x in e["v"] if not str(x[1]).startswith("bill:")) if e else None
    yf = sum(x[2] for x in e["f"] if not str(x[1]).startswith("bill:")) if e else None
    expv[m] = yours(m, exp[m][0] if exp[m] else None, exp[m][1] if exp[m] else None)
    expv[m] = (expv[m][0], expv[m][1], yv, yf)
chk("R1 every month's running costs = the rules worked again by plain arithmetic (variable and fixed, to the paisa)",
    all(v[2] is not None and abs(v[0] - v[2]) < 0.02 and abs(v[1] - v[3]) < 0.05 for v in expv.values()))
nov = cm2["m"].get("2026-11") if cm2 else None
if nov:
    lab = [x[0] for x in nov["f"]]
    chk("R2 November: fund Rs 11,904 (80 months to Jul 2033 at 7 %), staff = Nov's own X-ray share of Rs 35,000, machine + AC Rs 0 after Jun 2026",
        abs([x[2] for x in nov["f"] if x[0].startswith("Replacement fund")][0] - 11904.05 * _frac("2026-11")) < 0.011
        and abs([x[2] for x in nov["f"] if x[0].startswith("Staff")][0] - 35000 * rev["2026-11"][0] / rev["2026-11"][1] * _frac("2026-11")) < 0.011
        and [x for x in nov["f"] if "paid back with interest, Jul 2023 – Jun 2026" in x[0]][0][2] == 0)
    chk("R3 the lines in his order: variable films . envelopes . papers; fixed fund . staff . AMC . electricity . batteries . cleaning . machine+AC . other",
        [x[1] for x in nov["v"]] == ["bill:films", "yours", "bill:papers", "yours"]
        and [x[0].split(" ·")[0] for x in nov["f"]] == ["Replacement fund", "Staff", "AMC and service", "Electricity and generator",
                                                              "Batteries", "Cleaning and maintenance", "Fuji FDR system and Room AC", "Other (your estimate)"])
else:
    chk("R2 November present", False); chk("R3 November present", False)
try:
    S = XP.cost_settings(sqlite3.connect(DB))
except Exception:  # noqa: BLE001
    S = None
try:
    v, f, notes = XP.month_costs(S, rev, "2024-03", 100)
    chk("R4 a month inside the recovery (Mar 2024): the machine + AC charge Rs 39,058 (38,105 + 953), no fund yet",
        abs([x[2] for x in f if "paid back" in x[0]][0] - (ANN(1200000) + ANN(30000))) < 0.01 and int(round(ANN(1200000))) == 38105
        and int(round(ANN(30000))) == 953 and not any(x[0].startswith("Replacement fund") for x in f))
    v, f, notes = XP.month_costs(S, rev, "2026-10", 50)
    chk("R5 a month before the fund's month (Oct 2026): no fund line, nothing set aside", not any(x[0].startswith("Replacement fund") for x in f))
    rv2 = dict(rev); rv2.pop("2026-12", None)
    v, f, notes = XP.month_costs(S, rv2, "2026-12", 10)
    s3 = sum(rev[k][0] for k in ("2026-09", "2026-10", "2026-11")) / sum(rev[k][1] for k in ("2026-09", "2026-10", "2026-11"))
    chk("R6 a month with no Docterz report (Dec 2026): the staff share is the last three months', said on the line and in a note",
        abs([x[2] for x in f if x[0].startswith("Staff")][0] - 35000 * s3) < 0.01 and "last three months" in [x[0] for x in f if x[0].startswith("Staff")][0]
        and any("last three months" in n for n in notes))
    v, f, notes = XP.month_costs(S, {}, "2026-05", 10)
    chk("R7 no report in the month or the three before it: the staff share left out and told", any("not known" in x[0] for x in f) and any("left out" in n for n in notes))
    S2 = dict(S); S2["power_month"] = None
    v, f, notes = XP.month_costs(S2, rev, "2026-11", 10)
    chk("R8 a running cost not set: its line says 'not set' and the totals say they are without it", any(x[0] == "Electricity and generator · not set" for x in f)
        and any("not set" in n for n in notes))
except Exception:  # noqa: BLE001
    for _n in ("R4", "R5", "R6", "R7", "R8"):
        chk(_n + " the costing rules are not there", False)
try:
    chk("R9 months typed as Sept 2023 / Jun 2023 / 2023-07 / 07/2023 read; Ju 2023 and Smarch 2023 refused",
        [XP._ym_in(x) for x in ("Sept 2023", "Jun 2023", "2023-07", "07/2023", "Ju 2023", "Smarch 2023", "")] == ["2023-09", "2023-06", "2023-07", "2023-07", None, None, ""])
    _k = sqlite3.connect(DB); _old = _k.execute("SELECT value_text FROM xray_cost_setting WHERE key='capital'").fetchone()[0]
    _k.execute("UPDATE xray_cost_setting SET value_text=? WHERE key='capital'", ('[{"name": "x"}, ["Room AC", 30000, "2023-07", 3]]',)); _k.commit()
    _r = c.get("/finance/slips/xray?tab=costs", headers={"X-T": "manoj"})
    _k.execute("UPDATE xray_cost_setting SET value_text=? WHERE key='capital'", (_old,)); _k.commit(); _k.close()
    chk("R10 a capital item that is not a list (a hand edit) is skipped, the page still answers", _r.status_code == 200 and "Traceback" not in _r.get_data(as_text=True))
    chk("R11 before his first save both pages say the costs are still the starting figures", "still the starting figures" in t2 and "CM.saved" in t)
    _k = sqlite3.connect(DB); _k.row_factory = sqlite3.Row
    with app.test_request_context("/finance/slips/xray"):
        _full = XP.cost_model(_k, clinic_lists, ["2026-11"], dt.date(2026, 11, 30))["m"]["2026-11"]
        _half = XP.cost_model(_k, clinic_lists, ["2026-11"], dt.date(2026, 11, 15))["m"]["2026-11"]
    _k.close()
    _fy = lambda m: [x for x in m["f"] if x[1] in ("yours", "")]
    chk("R12 the running month: his fixed running costs counted for the days so far (15 of 30 = half), each line saying so; the whole month kept for the break-even",
        abs(_half["frac"] - 0.5) < 1e-9 and _full["frac"] == 1 and all(abs(a[2] - b[2] * 0.5) < 0.011 for a, b in zip(_fy(_half), _fy(_full)))
        and all("15 of 30 days" in a[0] for a in _fy(_half) if a[2]) and abs(_half["fxfull"] - sum(b[2] for b in _fy(_full))) < 0.02
        and [x for x in _half["f"] if x[1].startswith("bill:")] == [x for x in _full["f"] if x[1].startswith("bill:")])
except Exception:  # noqa: BLE001
    for _n in ("R9", "R10", "R11", "R12"):
        chk(_n + " not there", False)
# ---- the settings POST
form = {"staff_month": "36,000", "power_month": "3000", "clean_month": "500", "envelope_each": "4.5", "other_month": "250", "interest_pct": "7",
        "fund_price": "12,00,000", "fund_due": "Jul 2033", "tax_deemed_pct": "50", "tax_slab_pct": "30", "tax_cess_pct": "4", "cap_name": ["Fuji FDR system", "Room AC", "Lead apron"],
        "cap_price": ["12,00,000", "30000", "8000"], "cap_bought": ["Jul 2023", "2023-07", "Jan 2025"], "cap_years": ["3", "3", "2"]}
before = raw("SELECT key, value_text FROM xray_cost_setting ORDER BY key")
st_staff = [c.post("/finance/slips/xray/costs/settings", data=form, headers={"X-T": u}).status_code for u in ("bhawna", "shavez", "nobody")]
chk("P1 the settings POST is refused 403 for every login but manoj, and writes nothing", st_staff == [403, 403, 403]
    and raw("SELECT key, value_text FROM xray_cost_setting ORDER BY key") == before and len(raw("SELECT * FROM xray_cost_audit")) == 13)
bad = dict(form); bad["staff_month"] = "35k"
rbad = c.post("/finance/slips/xray/costs/settings", data=bad, headers={"X-T": "manoj"})
bad2 = dict(form); bad2["cap_years"] = ["3", "3", ""]
rbad2 = c.post("/finance/slips/xray/costs/settings", data=bad2, headers={"X-T": "manoj"})
_b1, _b2 = rbad.get_data(as_text=True), rbad2.get_data(as_text=True)
chk("P2 a figure not understood (or a half-filled item) saves nothing, names the box and keeps what he typed",
    rbad.status_code == 200 and "Not saved" in _b1 and "<b>Staff, whole clinic</b>" in _b1 and "value='35k'" in _b1 and "value='Lead apron'" in _b1
    and rbad2.status_code == 200 and "<b>the item Lead apron</b>" in _b2 and raw("SELECT key, value_text FROM xray_cost_setting ORDER BY key") == before)
rok = c.post("/finance/slips/xray/costs/settings", data=form, headers={"X-T": "manoj"})
after = dict(raw("SELECT key, value_text FROM xray_cost_setting"))
au = raw("SELECT key, old_text, new_text, who FROM xray_cost_audit WHERE who='manoj' ORDER BY id")
chk("P3 manoj saves: only the changed keys written, each audited old -> new with his login",
    rok.status_code == 302 and "msg=saved" in rok.headers.get("Location", "") and after["staff_month"] == "36000" and after["envelope_each"] == "4.5"
    and after["other_month"] == "250" and json.loads(after["capital"])[2] == ["Lead apron", 8000, "2025-01", 2]
    and sorted(a[0] for a in au) == ["capital", "envelope_each", "other_month", "staff_month"] and all(a[3] == "manoj" for a in au)
    and [a for a in au if a[0] == "staff_month"][0][1:3] == ("35000", "36000"))
rsame = c.post("/finance/slips/xray/costs/settings", data=form, headers={"X-T": "manoj"})
chk("P4 saving again with nothing changed writes no setting and says so", "msg=same" in rsame.headers.get("Location", "")
    and dict(raw("SELECT key, value_text FROM xray_cost_setting")) == after)
t3 = c.get("/finance/slips/xray?tab=costs&msg=saved", headers={"X-T": "manoj"}).get_data(as_text=True)
chk("P5 after his first save the settings box is shut by default, the saved note shows, the new item is listed",
    "<details class='xp-card' id='my-costs' open>" in t3 and "Saved &mdash;" in t3 and "value='Lead apron'" in t3
    and "<details class='xp-card' id='my-costs'><summary>" in c.get("/finance/slips/xray?tab=costs", headers={"X-T": "manoj"}).get_data(as_text=True))
chk("P6 before his first save the box opens by itself (the seed is not his save)", "<details class='xp-card' id='my-costs' open>" in t2)
hz = c.get("/finance/slips/xray/api/healthz", headers={"X-T": "manoj"}).get_json()
chk("P7 healthz names S993 with the costing and the income tax", hz and hz.get("kit") == "S993" and hz.get("costing") is True and hz.get("income_tax") is True)
# ---- S993: the income tax line and the seed of its keys on a store S992 left
try:
    tx = [x for x in nov["v"] if x[0].startswith("Income tax")]
    chk("X1 November: income tax = 50% of the X-ray income at 30% + 4% cess = Rs 13,946 (44ADA, no surcharge), a variable line tagged yours",
        len(tx) == 1 and abs(tx[0][2] - 89400 * 0.5 * 0.30 * 1.04) < 0.01 and tx[0][1] == "yours" and "44ADA" in tx[0][0] and exp["2026-11"][1] == 8940000)
    early = [cm2["m"][m] for m in want if exp[m] is None]
    chk("X2 a month with no income carries no tax line", all(not any(x[0].startswith("Income tax") for x in e["v"]) for e in early))
    _k = sqlite3.connect(DB)
    for _key in ("tax_deemed_pct", "tax_slab_pct", "tax_cess_pct"):
        _k.execute("DELETE FROM xray_cost_setting WHERE key=?", (_key,))
    _k.execute("UPDATE xray_cost_setting SET value_text='37000', set_by='manoj' WHERE key='staff_month'"); _k.commit()
    _a0 = _k.execute("SELECT COUNT(*) FROM xray_cost_audit").fetchone()[0]; _k.close()
    c.get("/finance/slips/xray?tab=costs", headers={"X-T": "manoj"})
    _s = dict(raw("SELECT key, value_text FROM xray_cost_setting")); _a1 = raw("SELECT key, who FROM xray_cost_audit ORDER BY id")[_a0:]
    chk("X3 a store S992 seeded gets the three tax keys once (audited 'seed'); his own figures untouched",
        _s.get("tax_deemed_pct") == "50" and _s.get("tax_slab_pct") == "30" and _s.get("tax_cess_pct") == "4" and _s.get("staff_month") == "37000"
        and sorted(a[0] for a in _a1) == ["tax_cess_pct", "tax_deemed_pct", "tax_slab_pct"] and all(a[1] == "seed" for a in _a1))
    badt = dict(form); badt["tax_slab_pct"] = "60"
    rb3 = c.post("/finance/slips/xray/costs/settings", data=badt, headers={"X-T": "manoj"}).get_data(as_text=True)
    chk("X4 a slab over 50 % is refused, the box named", "<b>Your tax slab</b>" in rb3 and dict(raw("SELECT key, value_text FROM xray_cost_setting")).get("tax_slab_pct") == "30")
    _before = dict(raw("SELECT key, value_text FROM xray_cost_setting"))
    _old = {k: v for k, v in form.items() if not k.startswith("tax_") and not k.startswith("cap_")}
    c.post("/finance/slips/xray/costs/settings", data=_old, headers={"X-T": "manoj"})
    _after = dict(raw("SELECT key, value_text FROM xray_cost_setting"))
    chk("X5 a page opened before the install (no tax boxes, no item list) saves without wiping the tax rates or the items",
        all(_after.get(k) == _before.get(k) for k in ("tax_deemed_pct", "tax_slab_pct", "tax_cess_pct", "capital")))
    pct = dict(form); pct["tax_slab_pct"] = "30%"
    rp = c.post("/finance/slips/xray/costs/settings", data=pct, headers={"X-T": "manoj"})
    chk("X6 '30%' typed in a box is read as 30", rp.status_code == 302 and dict(raw("SELECT key, value_text FROM xray_cost_setting")).get("tax_slab_pct") == "30")
    _v, _f, _n2 = XP.month_costs(S or XP.cost_settings(sqlite3.connect(DB)), rev, "2026-11", 165, None, True)
    chk("X7 a month whose income could not be read: a muted 'income not read' tax line and a note", any(x[0].endswith("income not read") and x[3] for x in _v) and any("without the income tax" in n for n in _n2))
except Exception as _e:  # noqa: BLE001
    for _n in ("X1", "X2", "X3", "X4", "X5", "X6", "X7"):
        chk(_n + " the income tax is not there", False)
json.dump({"want": want, "nov_yours": [expv.get("2026-11", (0, 0))[0], expv.get("2026-11", (0, 0))[1]],
           "yours": {m: [v[0], v[1]] for m, v in expv.items()}, "inc": {m: (exp[m][1] if exp[m] else None) for m in want},
           "n": {m: (exp[m][0] if exp[m] else None) for m in want}, "ym": want[-1]}, open(os.path.join(outd, "expect.json"), "w"))
shutil.rmtree(tmp, ignore_errors=True)
n_ok = sum(ok); print("CHECK S993: %d/%d, %d FAIL" % (n_ok, len(ok), len(ok) - n_ok))
sys.exit((0 if n_ok < len(ok) else 1) if red else (0 if n_ok == len(ok) else 1))
