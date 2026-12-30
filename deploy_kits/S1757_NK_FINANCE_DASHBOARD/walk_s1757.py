#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1757.py -- S1757_NK_FINANCE_DASHBOARD (NK Pathology, S829, 30-Dec-2026). The real pages of $FIN on COPIES of finance.db ($DB) and lab.db ($LABDB).
Every figure of the dashboard is compared with the page that owns it. The files before the kit are the control. Prints figures and counts only, never a name.
KEEP=<folder>: also writes the dashboard's html there (totals only)."""
import os, re, sqlite3, sys, time
FIN, DB, LABDB, ASSETS, TMP = (os.environ[k] for k in ("FIN", "DB", "LABDB", "ASSETS", "TMP"))
os.makedirs(os.path.join(TMP, "home", "cache", "month"), exist_ok=True)
os.environ.update(FINANCE_DB=DB, FIN_DB=DB, LAB_DB=LABDB, LAB_HOME=os.path.join(TMP, "home"), LAB_ASSETS_DB=ASSETS, ASSETS_DB=ASSETS, FEED_LOCK=os.path.join(TMP, "lock"), LAB_MONTH_BUDGET="300")
sys.path.insert(0, FIN); os.chdir(TMP)
R, TOTAL, T0 = [], 19, [time.time()]


def ok(n, c, why=""):
    R.append(bool(c)); d, T0[0] = time.time() - T0[0], time.time(); print(("green " if c else "RED   ") + n + ("  [%.0f s]" % d if d > 2 else "") + ("" if c else "  " + str(why)[:420]))


def end():
    while len(R) < TOTAL: ok("W%02d not reached" % (len(R) + 1), False)
    print("%d of %d green" % (sum(R), len(R))); sys.exit(0)


from flask import Blueprint, Flask
import expense_feed as F, group_revenue as G, lab_month as LM, lab_staff as LS, lab_owner as LO, lab_journey as J
me = {"u": "manoj"}


def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c


LS._fin_db = db; LS.user = lambda: me["u"]; LS.is_owner = lambda u=None: (me["u"] if u is None else u) == "manoj"
app = Flask("fin"); G.init(app, db, lambda *a, **k: (dict(user=me["u"], roles=["checker"]), None))
bp = Blueprint("lab_x", "lab_x"); LM.attach(bp); app.register_blueprint(bp); app.add_url_rule("/finance/lab/me", "me", LO.me)
cl = app.test_client(); ms = F.months(); CUR, P1 = ms[-1], ms[-2]
URL = "/finance/lab/month/dashboard"
get = lambda p: cl.get(p).get_data(as_text=True)                           # noqa: E731
num = lambda s: int(re.sub(r"[^0-9]", "", s) or 0) * (-1 if "−" in s else 1)                                                             # noqa: E731
txt = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))            # noqa: E731
sec = lambda h, i: (re.search(r"<section[^>]*id=%s>.*?</section>" % i, h, re.S) or [""])[0]                                               # noqa: E731
row = lambda h, w: num((re.search(r"<td>%s[^<]*</td><td class=r>(.*?)</td>" % w, h) or ["", "0"])[1])                                     # noqa: E731
lab = lambda m: next(x for x in cl.get("/finance/group/api/profit?m=" + m).get_json()["months"][0] if x["unit"] == "lab")                 # noqa: E731
near = lambda a, b, d=1.01: abs(a - b) <= d                                # noqa: E731

r0 = cl.get(URL)
ok("W01 the dashboard opens for him", r0.status_code == 200 and "To complete" in r0.get_data(as_text=True), r0.status_code)
if r0.status_code != 200: end()
import lab_dashboard as DH
H = dict((m, get(URL + "?m=" + m)) for m in ms); N = dict((m, lab(m)) for m in ms)
S = DH.spending(ms); fin = [m for m in ms if DH.final(m, S)]
KEEP = os.environ.get("KEEP")
if KEEP:
    for m in (CUR, P1): open(os.path.join(KEEP, "dash_%s.html" % m), "w", encoding="utf-8").write(H[m])
bad = [(m, N[m]["net_p"]) for m in fin if not near(num(re.search(r"id=net>.*?<b>(.*?)</b>", H[m], re.S).group(1)), N[m]["net_p"] / 100.0)]
ok("W02 every final month's net profit is Net profit's own (%d months)" % len(fin), len(fin) >= 1 and not bad, bad)
bad = [m for m in ms if not near(row(sec(H[m], "from"), "Work done"), N[m]["revenue_p"] / 100.0) or not near(num(re.search(r"<span>Work done</span><b>(.*?)</b>", H[m]).group(1)), N[m]["revenue_p"] / 100.0)]
ok("W03 every month's work done is Net profit's own revenue", not bad, bad)
bad = [m for m in ms if not near(row(sec(H[m], "spent"), "Expenses"), N[m]["expenses_p"] / 100.0) or not near(S[m]["exp"], N[m]["expenses_p"] / 100.0, 0.01) or not near(S[m]["reag"] + S[m]["other"] + S[m]["once"], S[m]["exp"], 0.01)]
ok("W04 every month's expenses are Net profit's own, and their parts add up", not bad, bad)
foot = lambda h: num(re.search(r"<tr class=to><td>Net profit</td><td class=r>(.*?)</td>", h).group(1))                                   # noqa: E731
bad = [m for m in fin if not near(foot(get("/finance/lab/month?m=" + m)), N[m]["net_p"] / 100.0)]
ok("W05 My revenue's net profit is the same too", not bad, bad)
ok("W06 the running month is never called final, and no profit figure stands as its headline", all("<b>Not final</b>" in H[m] for m in ms if m not in fin) and CUR not in fin and all("<b>Not final</b>" not in H[m] for m in fin), "")
V = sec(H[P1], "versus"); a, b = re.findall(r"<div data-view=\w+(?: hidden)?>.*?</tbody></table></div>", V, re.S)
c = sqlite3.connect("file:%s?mode=ro" % LABDB, uri=True)
with app.test_request_context("/"):
    D, left = LM.days(c, [d for m in ms for d in LM.span(m)]); W = dict((m, LM.whole(c, D, m)) for m in ms)
rev, ex, cen = sum(N[m]["revenue_p"] for m in fin) / 100.0, sum(N[m]["expenses_p"] for m in fin) / 100.0, sum(W[m]["chg"]["cen"] for m in fin)
ok("W07 revenue and expenses, the charges taken off: Net profit's own totals", near(row(a, "Revenue"), rev) and near(row(a, "Expenses"), ex) and near(row(a, "Net profit"), rev - ex), (row(a, "Revenue"), rev, row(a, "Expenses"), ex))
ok("W08 the charges included: in the revenue and in the expenses, the profit the same", cen > 0 and near(row(b, "Revenue"), rev + cen) and near(row(b, "Expenses with"), ex + cen) and row(b, "Net profit") == row(a, "Net profit"), (row(b, "Revenue"), rev + cen))
ok("W09 one view is hidden, and each button names its view", V.count("hidden>") == 1 and "data-v=net" in V and "data-v=all" in V and DH.JS in H[P1], "")
cy = [m for m in ms if LM.fy_of(m) == LM.fy_of(P1)]
with app.test_request_context("/"):
    Q = DH.estimate(c, LM.fy_of(P1), [W[m] for m in cy], S)
ok("W10 the estimate: twelve months, the final ones as they are, inside its range, on a whole earlier year", len(Q["rows"]) == 12 and near(Q["got"], sum(N[m]["net_p"] for m in Q["done"]) / 100.0) and Q["lo"] <= Q["net"] <= Q["hi"] and DH.lakh(Q["net"]) in H[P1] and Q["base"] in H[P1], Q["net"])
print("       estimate: %s (%s to %s), as in %s; to come: %s" % (DH.lakh(Q["net"]), DH.lakh(Q["lo"]), DH.lakh(Q["hi"]), Q["base"], [(m, round(w), round(x)) for m, w, x, d in Q["rows"] if not d]))
S2 = dict((m, dict(S[m])) for m in S); S2[fin[-1]]["exp"] += 12000; S2[fin[-1]]["once"] += 12000
with app.test_request_context("/"):
    q2 = DH.estimate(c, LM.fy_of(P1), [W[m] for m in cy], S2)
ok("W11 a one-time purchase counts once in the estimate, not again in the months to come", near(Q["net"] - q2["net"], 12000), Q["net"] - q2["net"])
tod = J.today; bk = dict((r[0], r[1] / 100.0) for r in db().execute("SELECT txn_date, SUM(amount_p) FROM upi_txn WHERE unit='lab' GROUP BY 1")); lo, hi = min(bk), max(bk)
U = dict((m, (num(x), num(y))) for m, x, y in re.findall(r"work\?m=(\d{4}-\d\d)'>[^<]*</a></td><td class=r>(.*?)</td><td class=r>(.*?)</td>", sec(H[P1], "upi")))
day = lambda d: sum(r["u"] for r in D[d]["rows"]) + D[d]["late"][1]        # noqa: E731
bad = [m for m in U if not near(U[m][1], sum(v for d, v in bk.items() if d[:7] == m)) or not near(U[m][0], sum(day(d) for d in D if d[:7] == m and lo <= d <= hi))]
ok("W12 the UPI entered and the bank's, month by month, only over the bank's days (%d months)" % len(U), len(U) >= 3 and not bad, bad)
dd = max(d for d in bk if d[:7] == P1); x = sqlite3.connect(DB); x.execute("UPDATE upi_txn SET amount_p=amount_p+77700 WHERE rowid=(SELECT MIN(rowid) FROM upi_txn WHERE unit='lab' AND txn_date=?)", (dd,)); x.commit()
u2 = dict((m, num(y)) for m, y in re.findall(r"work\?m=(\d{4}-\d\d)'>[^<]*</a></td><td class=r>.*?</td><td class=r>(.*?)</td>", sec(get(URL + "?m=" + P1), "upi")))
x.execute("UPDATE upi_txn SET amount_p=amount_p-77700 WHERE rowid=(SELECT MIN(rowid) FROM upi_txn WHERE unit='lab' AND txn_date=?)", (dd,)); x.commit()
ok("W13 777 more in the bank shows as 777 more", u2[P1] - U[P1][1] == 777, (u2.get(P1), U.get(P1)))
T = txt(sec(H[P1], "todo")); ask, wait = (sum(W[m]["chg"][k] for m in cy) for k in ("ask", "wait"))
ok("W14 what is left to complete: the charges to type, the places to mark, the expenses to come", (not ask or "tests that go out: %d patient" % ask in T) and (not wait or "to mark: %d patient" % wait in T) and all(w in T for m in cy for w in S[m]["wait"]), (ask, wait))
O = sec(H[CUR], "owed"); q = LM.owed(c); fy = LM.fy_of(CUR); L = J.ledger(c)
s = [sum(z[2] for y in q if (y == fy) == k for v in q[y].values() for z in v.values()) for k in (True, False)]
t = [num(v) for v in re.findall(r"<td class=r>(.*?)</td>", O)]
ok("W15 to come: DTH's list and the patients' balances, each from its own page", near(t[0], s[0]) and near(t[1], s[1]) and near(t[2], L["total"]), (t[:3], s, L["total"]))
x = sqlite3.connect(DB); keep = x.execute("SELECT amount_p, basis FROM expense_month WHERE unit='lab' AND head='salaries' AND ym=?", (P1,)).fetchone()
x.execute("UPDATE expense_month SET amount_p=NULL, basis='wait' WHERE unit='lab' AND head='salaries' AND ym=?", (P1,)); x.commit(); h = get(URL + "?m=" + P1)
x.execute("UPDATE expense_month SET amount_p=?, basis=? WHERE unit='lab' AND head='salaries' AND ym=?", keep + (P1,)); x.commit()
ok("W16 a closed month whose salaries are missing: not final, out of the totals, named in the list", "<b>Not final</b>" in h and "Salaries" in sec(h, "todo") and near(row(sec(h, "versus"), "Revenue"), rev - N[P1]["revenue_p"] / 100.0), "")
ok("W17 his home has the button, Monthly accounts the tab, first", 'href="/finance/lab/month/dashboard"' in get("/finance/lab/me") and re.search(r"<nav class=tb><a href='/finance/lab/month/dashboard[^>]*>Dashboard</a>", get("/finance/lab/month")), "")
sh = LM.shared; LM.shared = lambda: True; wd = LM.W.desk_logins; LM.W.desk_logins = lambda: ["bhawna"]; me["u"] = "bhawna"
a1, a2 = cl.get(URL), cl.get("/finance/lab/month")
me["u"] = "vikky"; a3 = cl.get(URL); me["u"] = "manoj"; LM.shared, LM.W.desk_logins = sh, wd
ok("W18 any other login: the page is closed, and one who may see the accounts has no tab of it", a1.status_code == a3.status_code == 403 and a2.status_code == 200 and "Dashboard" not in a2.get_data(as_text=True), (a1.status_code, a2.status_code, a3.status_code))
names = set(r["name"] for d in D for r in D[d]["rows"] if len(r["name"]) > 6)
ok("W19 no patient's name and no phone number on the page", not [n for n in names if any(n in H[m] for m in ms)] and not any(re.search(r"(?<!\d)[6-9]\d{9}(?!\d)", H[m]) for m in ms), "")
end()
