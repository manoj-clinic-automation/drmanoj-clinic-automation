"""walk_s1713.py -- S1713_REVENUE_TODAY_AND_LINK (the parent, S812, 29-Dec-2026): S1712's twelve checks kept, and two new ones. Mounts the clinic_money.py found in $FIN on a Flask app (which mounts
clinic_revenue.py beside it), signed in as the owner, on $DB (a COPY of finance.db; one day is taken out of the copy for W9).
  W1-W3   the mount and the four pages open for every month from April
  W4-W6   one number: the month's figures equal clinic_day_revenue's own sums; the modes add up to the total; the export's days
  W7-W10  the month's work: Sundays, days off, a shift off, a working day not in (made on the copy)
  W11-W12 the gate refuses another login; the JSON door
  W13     today, with its evening still to come, is never judged 'evening off' (made on the copy)
  W14     the console's month view links the clinic's head to the revenue page
Prints 'N of M green'. On the live (S1712) files W13 and W14 go red -- the control."""
import datetime as dt, importlib.util, json, os, sqlite3, sys
FIN, DB = os.environ["FIN"], os.environ["DB"]
sys.path[:0] = [FIN, os.path.join(os.path.dirname(FIN), "shared")]
R = []
def ok(n, c, why=""):
    R.append((n, bool(c))); print(("green " if c else "RED   ") + n + ("" if c else "  " + str(why)[:220]))
def db():
    c = sqlite3.connect(DB, timeout=30); c.row_factory = sqlite3.Row; return c
OWN = (dict(user="manoj", role="checker", roles=["checker"]), None)
gate = {"refuse": False}
def req(*a, **k):
    if gate["refuse"]:
        from flask import jsonify
        return None, (jsonify(ok=False, error="not_permitted"), 403)
    return OWN
from flask import Flask
app = Flask("w1712"); app.secret_key = "w"
try:
    spec = importlib.util.spec_from_file_location("clinic_money", os.path.join(FIN, "clinic_money.py"))
    CM = importlib.util.module_from_spec(spec); sys.modules["clinic_money"] = CM; spec.loader.exec_module(CM)
    CM.init(app, db, req, None, unit="clinic")
except Exception as ex:
    ok("W0 clinic_money mounts", False, "%s: %s" % (type(ex).__name__, ex))
cl = app.test_client()
B = "/finance/clinic/revenue"
ok("W1 the page is mounted by clinic_money.init", any(str(r.rule).startswith(B) for r in app.url_map.iter_rules()), "no %s rule" % B)
today = (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).date()
ms, x = [], dt.date(2026, 4, 1)
while x <= today:
    ms.append(x.isoformat()[:7]); x = (x.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
bad = []
for m in ms:
    for p in ("", "/year", "/work"):
        r = cl.get("%s%s?m=%s" % (B, p, m)); h = r.get_data(as_text=True)
        if r.status_code != 200 or "Traceback" in h or "could not be read" in h:
            bad.append((p or "/", m, r.status_code))
ok("W2 My revenue, the year and the month's work open for every month from April (%d pages)" % (3 * len(ms)), not bad, bad[:4])
r = cl.get(B + "/settings")
ok("W3 Settings opens", r.status_code == 200 and "What runs by itself" in r.get_data(as_text=True), r.status_code)
def api(m):
    return cl.get("%s/api?m=%s" % (B, m)).get_json() or {}
c = db()
bad = []
for m in ms:
    if m < "2026-07":
        continue
    s = c.execute("SELECT COALESCE(SUM(total_amount_p),0), COALESCE(SUM(cons_amount_p),0), COALESCE(SUM(xray_amount_p),0), COALESCE(SUM(proc_amount_p),0) "
                  "FROM clinic_day_revenue WHERE substr(business_date,1,7)=?", (m,)).fetchone()
    a = api(m)
    if (a.get("total_p"), a.get("cons_p"), a.get("xray_p"), a.get("proc_p")) != tuple(s):
        bad.append((m, a.get("total_p"), s[0]))
ok("W4 one number: July onwards equal clinic_day_revenue's own sums, head by head", not bad, bad[:3])
bad = [(m, a.get("total_p"), sum((a.get("modes") or {}).values())) for m in ms for a in [api(m)] if a.get("total_p") != sum((a.get("modes") or {}).values())]
ok("W5 every month's payment modes add up to its total", not bad, bad[:3])
apr, jun = api("2026-04"), api("2026-06")
sj = c.execute("SELECT COALESCE(SUM(total_amount_p),0) FROM clinic_day_revenue WHERE business_date BETWEEN '2026-06-15' AND '2026-06-30'").fetchone()[0]
ok("W6 the export's days: April Rs 3,88,250; June = the server's 15-30 Jun + the export's 1-14 and 17 Jun (Rs 1,77,600)",
   apr.get("total_p") == 38825000 and jun.get("total_p") == sj + 17760000 and "2026-06-17" not in (jun.get("missing") or []), (apr.get("total_p"), jun.get("total_p"), sj))
d = api("2026-12")
suns = [x.isoformat() for x in (dt.date(2026, 12, k) for k in range(1, 32)) if x.weekday() == 6 and x <= today]
ok("W7 every Sunday of December stands as a Sunday", d.get("sundays") == suns, (d.get("sundays"), suns))
offs = [r[0] for r in c.execute("SELECT day FROM clinic_off_day WHERE day LIKE '2026-12%' ORDER BY day")] if c.execute("SELECT 1 FROM sqlite_master WHERE name='clinic_off_day'").fetchone() else []
w = cl.get(B + "/work?m=2026-12").get_data(as_text=True)
ok("W8 his days off are marked, not missing (December: %s)" % (", ".join(offs) or "none"), d.get("off") == offs and not set(offs) & set(d.get("missing") or []) and ("your day off" in w) == bool(offs), (d.get("off"), d.get("missing")))
so = [r[0] for r in c.execute("SELECT business_date FROM clinic_day_revenue WHERE business_date LIKE '2026-12%' AND strftime('%w', business_date) <> '0' "
                               "AND morning + evening > 0 AND (morning = 0 OR evening = 0) AND business_date < ? ORDER BY 1", (today.isoformat(),))]   # S1713: today is never judged
ok("W9 a shift off is marked (December: %s)" % (", ".join(so) or "none"), [x[0] for x in d.get("shift_off") or []] == so and (("evening off" in w or "morning off" in w) == bool(so)), d.get("shift_off"))
gone = c.execute("SELECT business_date FROM clinic_day_revenue WHERE business_date LIKE '2026-12%' AND strftime('%w', business_date) BETWEEN '1' AND '6' ORDER BY 1 LIMIT 1").fetchone()[0]
c.execute("DELETE FROM clinic_day_revenue WHERE business_date=?", (gone,)); c.commit()
d2 = api("2026-12"); w2 = cl.get(B + "/work?m=2026-12").get_data(as_text=True)
ok("W10 a working day with no report shows red as 'not in' (%s taken out of the copy)" % gone, gone in (d2.get("missing") or []) and "not in" in w2 and d2.get("total_p", 0) < d.get("total_p", 0), d2.get("missing"))
gate["refuse"] = True
r1, r2 = cl.get(B + "?m=2026-12"), cl.get(B + "/api?m=2026-12")
gate["refuse"] = False
ok("W11 another login is refused (the page 403, the door 403), no figure shown", r1.status_code == 403 and r2.status_code == 403 and "₹" not in r1.get_data(as_text=True), (r1.status_code, r2.status_code))
ok("W12 the JSON door answers the month (ok, the kit's name)", d.get("ok") is True and str(d.get("kit")).startswith("S171"), d.get("kit"))
tk = today.isoformat()
cols = [r[1] for r in c.execute("PRAGMA table_info(clinic_day_revenue)")]
src = c.execute("SELECT business_date FROM clinic_day_revenue WHERE business_date < ? AND morning > 0 ORDER BY business_date DESC LIMIT 1", (tk,)).fetchone()[0]
c.execute("DELETE FROM clinic_day_revenue WHERE business_date=?", (tk,))
c.execute("INSERT INTO clinic_day_revenue (%s) SELECT %s FROM clinic_day_revenue WHERE business_date=?" % (",".join(cols), ",".join("?" if x == "business_date" else ("0" if x == "evening" else x) for x in cols)), (tk, src))
c.commit()
dt_ = api(tk[:7])
ok("W13 today (%s, morning only so far) is not judged 'evening off'" % tk, tk not in [x[0] for x in dt_.get("shift_off") or []] and dt_.get("days_in", 0) >= 1, dt_.get("shift_off"))
try:
    spec2 = importlib.util.spec_from_file_location("month_read", os.path.join(FIN, "month_read.py"))
    MR = importlib.util.module_from_spec(spec2); sys.modules["month_read"] = MR; spec2.loader.exec_module(MR)
    rv = MR.revenue(c, {}, "2026-12", today, "running", [], None)
    hd = [h for h in rv["heads"] if h.get("key") == "clinic"]
    ok("W14 the month view's clinic head links to the revenue page", hd and any(l.get("href", "").startswith("/finance/clinic/revenue?m=2026-12") for l in hd[0].get("links") or []), hd and hd[0].get("links"))
except Exception as ex:
    ok("W14 the month view's clinic head links to the revenue page", False, "%s: %s" % (type(ex).__name__, ex))
red = [n for n, c_ in R if not c_]
print("\n%d of %d green; red: %s" % (len(R) - len(red), len(R), [x.split()[0] for x in red][:12]))
