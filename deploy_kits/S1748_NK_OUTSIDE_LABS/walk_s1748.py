#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1748.py -- S1748_NK_OUTSIDE_LABS (NK Pathology, S829, 30-Dec-2026). The real pages of $FIN on COPIES of finance.db ($DB), lab.db ($LABDB) and assets.db ($ASSETS).
The papers, bills and rates the checks add are the walk's own, found by key. The files before the kit are the control. Prints figures and counts only, never a name."""
import os, re, sqlite3, sys, time
FIN, DB, LABDB, ASSETS, TMP = (os.environ[k] for k in ("FIN", "DB", "LABDB", "ASSETS", "TMP"))
os.makedirs(os.path.join(TMP, "home", "cache", "month"), exist_ok=True)
os.environ.update(FINANCE_DB=DB, FIN_DB=DB, LAB_DB=LABDB, LAB_HOME=os.path.join(TMP, "home"), LAB_ASSETS_DB=ASSETS, FEED_LOCK=os.path.join(TMP, "lock"), LAB_MONTH_BUDGET="300")
sys.path.insert(0, FIN); os.chdir(TMP)
R, TOTAL, T0 = [], 18, [time.time()]


def ok(n, c, why=""):
    R.append(bool(c)); dt_, T0[0] = time.time() - T0[0], time.time(); print(("green " if c else "RED   ") + n + ("  [%.0f s]" % dt_ if dt_ > 2 else "") + ("" if c else "  " + str(why)[:420]))


def end():
    while len(R) < TOTAL: ok("W%02d not reached" % (len(R) + 1), False)
    print("%d of %d green" % (sum(R), len(R))); sys.exit(0)


from flask import Blueprint, Flask
import expense_feed as F, group_revenue as G, lab_month as LM, lab_staff as LS
try:
    import lab_expense as X
except ImportError as ex:
    X = None
ONLY = ("salaries", "clinic_std", "petty", "sanjeevni", "lab", "lab_bills", "lab_misc") + (("lab_out",) if any(s[0] == "lab_out" for s in F.SOURCES) else ())
me = {"u": "manoj"}


def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c


LS._fin_db = db; LS.user = lambda: me["u"]; LS.is_owner = lambda u=None: (me["u"] if u is None else u) == "manoj"
app = Flask("fin"); G.init(app, db, lambda *a, **k: (dict(user=me["u"], roles=["checker"]), None))
bp = Blueprint("lab_x", "lab_x"); LM.attach(bp); app.register_blueprint(bp)
cl = app.test_client(); ms = F.months(); CUR, P1 = ms[-1], ms[-2]
nk = lambda m: cl.get("/finance/lab/month?m=" + m).get_data(as_text=True)                                                                 # noqa: E731
gp = lambda m: cl.get("/finance/group/profit?m=" + m)                                                                                    # noqa: E731
api = lambda m: cl.get("/finance/group/api/profit?m=" + m).get_json()                                                                     # noqa: E731
rows = lambda m: F.month_rows(db(), m)                                                                                                    # noqa: E731
lab = lambda m: next(x for x in api(m)["months"][0] if x["unit"] == "lab")                                                                # noqa: E731
line = lambda m, k: next((x for x in lab(m)["lines"] if x["key"] == k), {})                                                               # noqa: E731
post = lambda b, **k: cl.post("/finance/lab/month/expense", json=b, **k)                                                                  # noqa: E731
was = dict((m, rows(m)) for m in ms)
if "-v" in sys.argv: print("BEFORE", [(m, lab(m)["revenue_p"] // 100, lab(m)["expenses_p"] // 100, lab(m)["net_p"] // 100) for m in ms])
def lane0(self, door, m):                                                  # the Scan App's own total for the lane (the live reading asks its door for real)
    a = X.open_bills()
    try: p = sum(x["p"] for x in X.bills(a)[0] if x["ym"] == m and x["p"])
    finally: a.close()
    return dict(ok=True, apart=[], lanes=[dict(lane="pathology", unit="lab", paid_p=0, unpaid_p=p, no_amount=0)])


F.Run.scan = lane0
rev0 = dict((m, lab(m)["revenue_p"]) for m in ms)
d = F.read_all("walk", only=ONLY)
ok("W01 every source is read, none fails", d["ok"] and not d["failed"], d)
if not hasattr(X, "outside"):
    ok("W02 what outside labs charge is read", False, "the files before this kit"); end()
T = dict((m, rows(m)) for m in ms)
NEW = (("lab", "outside"), ("lab", "bills_machine"), ("dth", "bills_machine"))
diff = [(m, k) for m in ms for k in set(was[m]) | set(T[m]) if k not in NEW and (was[m].get(k) or {}).get("amount_p", -1) != (T[m].get(k) or {}).get("amount_p", -1)]
ok("W02 every other row of every business is as it was, every month", not diff, diff[:6])
O = "2026-10"
ok("W03 the machine is NK's, once, in October, a line of its own; reagents as before", T[O][("lab", "bills_machine")]["amount_p"] == 5000000 and T[O][("lab", "bills_machine")]["basis"] == "feed" and not any(("dth", "bills_machine") in T[m] for m in ms)
   and T[O][("lab", "reag")]["amount_p"] == 6446800 and [m for m in ms if ("lab", "bills_machine") in T[m]] == [O], "")
S = db().execute("SELECT * FROM lab_outside_month").fetchall()
ag = dict(db().execute("SELECT substr(test_date,1,7), SUM(amount_paise) FROM agilus_line WHERE test_date>='2026-04' GROUP BY 1").fetchall())
est = lambda m: sum((r["n"] - r["billed"]) * (r["rate_p"] or 0) for r in S if r["ym"] == m)                                               # noqa: E731
q = lambda m: rows(m)[("lab", "outside")]                                  # noqa: E731
ok("W04 a month = all of Agilus's own bills + the tests on no bill at their rate", all((q(m)["amount_p"] or 0) == ag.get(m, 0) + est(m) for m in ms), [(m, q(m)["amount_p"], ag.get(m), est(m)) for m in ms])
nl = db().execute("SELECT COUNT(*) FROM agilus_line WHERE test_date>='2026-03-22'").fetchone()[0]
ok("W05 a bill's line answers for one test only", 0 < sum(r["billed"] for r in S) <= nl and all(r["billed"] <= r["n"] for r in S), (sum(r["billed"] for r in S), nl))
L = sqlite3.connect(LABDB)
cul = set(tuple(r) for r in L.execute("SELECT b.source, b.refno FROM bill_tests t JOIN bills b ON b.source=t.source AND b.refno=t.refno WHERE t.code='G00S03T05' AND b.bill_date>='2026-04' AND COALESCE(b.cancelled,0)=0"))
for s, r in L.execute("SELECT source, refno FROM bills b WHERE bill_date>='2026-04' AND COALESCE(cancelled,0)=0 AND NOT EXISTS (SELECT 1 FROM bill_tests t WHERE t.source=b.source AND t.refno=b.refno)").fetchall():       # a bill with no test line: Labmate's log has its tests
    x = L.execute("SELECT booked_test FROM lm_activity WHERE source=? AND refno=? AND act IN ('A','M') AND TRIM(COALESCE(booked_test,''))<>'' ORDER BY id DESC LIMIT 1", (s, r)).fetchone()
    if x and "PUS CULTURE" in [y.strip() for y in x[0].upper().split("|")]: cul.add((s, r))
cul = len(cul)                                                             # by the test booked: Labmate lays every culture's form under any one of them
ok("W06 the count is Labmate's own (pus cultures, counted straight from its bills and its log)", cul > 0 and sum(r["n"] for r in S if r["key"] == "lm:G09S01T03") == cul, (cul, [(r["ym"], r["n"]) for r in S if r["key"] == "lm:G09S01T03"]))
ok("W07 a test without a rate is named and counted, the month is incomplete, never 0 for not known", all("INCOMPLETE" in q(m)["note"] and q(m)["basis"] in ("part", "wait") and q(m)["amount_p"] != 0 for m in ms if any(r["rate_p"] is None and r["n"] for r in S if r["ym"] == m)), [(m, q(m)["basis"], q(m)["note"]) for m in ms])
if "-v" in sys.argv:
    for m in ms: print("MONTH", m, q(m)["amount_p"], q(m)["basis"], q(m)["note"])
    print("NO RATE", [(x["name"], x["lab"], x["n"], x["left"]) for x in X.no_rate(db(), P1)[0]]); print("RATES", [(x["name"], x["n"], x["rate"], x["how"]) for x in X.no_rate(db(), P1)[1]])
    print("AFTER", [(m, lab(m)["revenue_p"] // 100, lab(m)["expenses_p"] // 100, lab(m)["net_p"] // 100) for m in ms])
num = lambda t: int(re.sub(r"[^0-9]", "", t) or 0) * (-1 if "−" in t else 1)                                                               # noqa: E731
foot = lambda h: num(re.search(r"<tr class=to><td>Net profit</td><td class=r>(.*?)</td>", h).group(1))                                     # noqa: E731
N = [(m, foot(nk(m)), lab(m)["net_p"]) for m in ms]
ok("W08 the net is the same on both pages, every month", all(abs(a - b / 100.0) <= 1.01 for _m, a, b in N), N)
h, g = nk(O), gp(O).get_data(as_text=True)
ok("W09 both pages show both new lines", all(x in h and x in g for x in ("Tests sent to outside labs", "Machine bought, one time", "50,000")) and "without a rate" in h and "Not taken off" not in h and "Traceback" not in h, "")
ok("W10 the work done is not touched", all(lab(m)["revenue_p"] == rev0[m] for m in ms), "")
no = X.no_rate(db(), P1)[0]; U = no[0]; e0 = dict((m, lab(m)["expenses_p"]) for m in ms)
bad = [post({"rates": b}).status_code for b in ({U["id"]: "abc"}, {U["id"]: "0"}, {U["id"]: "-4"}, {U["id"]: "nan"}, {"creatinine": "10"}, {}, "x")]
me["u"] = "shavez"; st = post({"rates": {U["id"]: "300"}}).status_code; me["u"] = "manoj"
ok("W11 a wrong rate, another test, or anybody else is refused", bad == [400] * 7 and st == 403, (bad, st))
r = post({"rates": {U["id"]: "300"}}); per = dict((x["ym"], x["n"] - x["billed"]) for x in S if x["key"] == U["key"])
ok("W12 a rate typed counts at once in every month, on both pages, and leaves the list", r.status_code == 200 and all(lab(m)["expenses_p"] - e0[m] == 30000 * per.get(m, 0) for m in ms) and U["key"] not in [x["key"] for x in X.no_rate(db(), P1)[0]] and abs(foot(nk(P1)) - lab(P1)["net_p"] / 100.0) <= 1.01, (r.get_json(), [(m, lab(m)["expenses_p"] - e0[m], per.get(m)) for m in ms]))
got = sqlite3.connect(LABDB).execute("SELECT value, who FROM lab_answer WHERE kind='m_cost' AND key=? ORDER BY id DESC LIMIT 1", (U["id"],)).fetchone()
ok("W13 it is kept in the test master, the one place for a cost, with who typed it", got and got[0] == "300" and got[1] == "manoj", got)
r = post({"rates": dict((x["id"], "250") for x in X.no_rate(db(), P1)[0])})
ok("W14 with every rate typed no month is incomplete for it", r.status_code == 200 and all(q(m)["basis"] == "feed" and "INCOMPLETE" not in q(m)["note"] for m in ms) and not X.no_rate(db(), P1)[0], [(m, q(m)["note"]) for m in ms if q(m)["basis"] != "feed"])
w = next(x for x in S if x["key"] == "ana" and x["n"] > x["billed"]); c = db()
day = L.execute("SELECT substr(b.bill_date,1,10) FROM bill_tests t JOIN bills b ON b.source=t.source AND b.refno=t.refno WHERE t.code='G08S01T34' AND substr(b.bill_date,1,7)=? AND COALESCE(b.cancelled,0)=0 ORDER BY 1 LIMIT 1", (w["ym"],)).fetchone()[0]
p0 = q(w["ym"])["amount_p"]
c.execute("INSERT INTO agilus_line (file_id, line_no, test_date, test, amount_paise) VALUES (-1, 1, ?, '- ANA (ANTI 1400.00', 40000)", (day,)); c.commit()
post({"read": 1})
ok("W15 Agilus's bill for a test counted at its rate takes its place, never twice", q(w["ym"])["amount_p"] == p0, (p0, q(w["ym"])["amount_p"]))
A = sqlite3.connect(ASSETS); at = F.now().strftime("%Y-%m-%d %H:%M:%S"); p0 = q(P1)["amount_p"]; z0 = lab(P1)["expenses_p"]
A.execute("INSERT INTO bills (kind, vendor, bill_no, bill_date, bill_month, total_amount, source_stored, created_by, created_at, stamp_no, status, lane) VALUES ('Lab','MDC','WALK-2',?,?,5000,'walk.pdf','walk',?,'W-2','captured','lab_purchase')", (P1 + "-20", P1, at)); A.commit()
post({"read": 1}); mdc = sum((x["n"] - x["billed"]) * x["rate_p"] for x in db().execute("SELECT * FROM lab_outside_month WHERE ym=? AND lab='MDC'", (P1,)))
ok("W16 a scanned bill of MDC takes the place of its tests' rates that month, and is in no other line", mdc > 0 and q(P1)["amount_p"] == p0 - mdc + 500000 and lab(P1)["expenses_p"] == z0 - mdc + 500000, (p0, mdc, q(P1)))
r = post({"m": P1, "what": "Walk courier", "amount": "120"}); n1 = lab(P1)["expenses_p"]
ok("W17 the miscellaneous box still works", r.status_code == 200 and n1 == z0 - mdc + 500000 + 12000, n1)
pages = [cl.get(p).status_code for p in ("/finance/group", "/finance/group/practice", "/finance/group/lab", "/finance/group/year", "/finance/lab/month/year", "/finance/lab/month/work", "/finance/lab/month/due", "/finance/lab/month/charges", "/finance/lab/month/settings")]
ok("W18 the other pages of both reports open", pages == [200] * 9, pages)
print("%d of %d green" % (sum(R), len(R)))