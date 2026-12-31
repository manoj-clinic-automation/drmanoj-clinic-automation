#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1760.py -- S1760_NK_DTH_MONEY (NK Pathology, S829, 31-Dec-2026). The real pages of $FIN on COPIES of finance.db ($DB) and lab.db ($LABDB), every lab module mounted as on
the server. The files before the kit are the control. Prints figures only, never a name. KEEP=<folder>: also writes the pages (totals only) and the Excel file."""
import io, os, re, sqlite3, subprocess, sys, time, zipfile
FIN, DB, LABDB, ASSETS, TMP, DTH = (os.environ[k] for k in ("FIN", "DB", "LABDB", "ASSETS", "TMP", "DTH"))
os.makedirs(os.path.join(TMP, "home", "cache", "month"), exist_ok=True)
os.environ.update(FINANCE_DB=DB, FIN_DB=DB, LAB_DB=LABDB, LAB_HOME=os.path.join(TMP, "home"), LAB_ASSETS_DB=ASSETS, ASSETS_DB=ASSETS, FEED_LOCK=os.path.join(TMP, "lock"), LAB_MONTH_BUDGET="300")
sys.path.insert(0, FIN); os.chdir(TMP)
R, TOTAL, T0 = [], 22, [time.time()]


def ok(n, c, why=""):
    R.append(bool(c)); d, T0[0] = time.time() - T0[0], time.time(); print(("green " if c else "RED   ") + n + ("  [%.0f s]" % d if d > 2 else "") + ("" if c else "  " + str(why)[:420]), flush=True)


def end():
    while len(R) < TOTAL: ok("W%02d not reached" % (len(R) + 1), False)
    print("%d of %d green" % (sum(R), len(R))); sys.exit(0)


import atexit
atexit.register(lambda: None if len(R) >= TOTAL else print("%d of %d green" % (sum(R), TOTAL)))
FILE = dict((x.split()[0], (float(x.split()[1]), float(x.split()[2]))) for x in open(DTH, encoding="utf-8").read().split("\n") if x)
e = sqlite3.connect(LABDB); B = os.path.join(FIN, "lab_dthmoney.py")
start = e.execute("SELECT 1 FROM sqlite_master WHERE name='lab_dth_month'").fetchone()                                                  # a second run of the installer finds his later corrections: they stay
out = [subprocess.run([sys.executable, "-B", B, "load", DTH, LABDB], capture_output=True, text=True).stdout.strip() for _i in (1, 2)] if os.path.exists(B) else ["", ""]
got = dict((m, (p, t)) for m, p, t in e.execute("SELECT month, paid, tds FROM lab_dth_month")) if e.execute("SELECT 1 FROM sqlite_master WHERE name='lab_dth_month'").fetchone() else {}
ok("W01 his eight months are in: received 8,46,143, TDS 94,015; a second load writes nothing", (start or got == FILE) and got and out[1].endswith(" 0 written") and (start or (sum(p for p, _t in got.values()), sum(t for _p, t in got.values())) == (846143, 94015)), (got, out))

from flask import Flask
import lab_staff as LS
me = {"u": "manoj"}


def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c


LS._fin_db = db; LS.user = lambda: me["u"]; LS.is_owner = lambda u=None: (me["u"] if u is None else u) == "manoj"
import group_revenue as G, lab_dashboard as DA, lab_door, lab_journey as J, lab_month as LM
app = Flask("fin"); lab_door.init(app, db); G.init(app, db, lambda *a, **k: (dict(user=me["u"], roles=["checker"]), None))
cl = app.test_client(); URL = "/finance/lab/month"
get = lambda p: cl.get(p).get_data(as_text=True)                           # noqa: E731
bare = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()   # noqa: E731
num = lambda s: int(re.sub(r"[^0-9]", "", re.sub(r"<div class=sm>.*?</div>|<[^>]+>", "", s)) or 0) * (-1 if re.search("[−-]", bare(s)) else 1)                                         # noqa: E731
sec = lambda h, i: (re.search(r"<section[^>]*id=%s>.*?</section>" % i, h, re.S) or [""])[0]                                               # noqa: E731
t, ms = J.today(), LM.months(LM.fy_of(J.today()[:7])); CUR = ms[-1]
c = sqlite3.connect("file:%s?mode=ro" % LABDB, uri=True)
with app.test_request_context("/"):
    D, left = LM.days(c, [d for m in ms for d in LM.span(m)]); M = dict((m, LM.whole(c, D, m)) for m in ms); S = DA.spending(ms)
p = lambda m: next((l["p"] for l in S[m]["lines"] if l["key"] == "salaries"), None)                                                      # noqa: E731
import calendar
last = [m for m in ms if p(m)][-1]
sal = dict((m, p(m) / 100.0 if p(m) else p(last) / 100.0 * (int(t[8:10]) / float(calendar.monthrange(int(m[:4]), int(m[5:7]))[1]) if m == t[:7] else 1)) for m in ms)
W = {}
for m in ms:
    a, b = got.get(m, (None, None)); q = lambda v: int(round(v))           # noqa: E731
    w = [q(M[m]["cash"]), q(M[m]["upi"]), 0, q(M[m]["chg"]["cen"]), a if a is None else q(a), b if b is None else q(b), q(sal[m])]
    w[2] = w[0] + w[1]; W[m] = w + [w[1] + (w[4] or 0) + (w[5] or 0), w[0] - w[6] - w[3]]
H = get(URL + "/dashboard"); N = sec(H, "nine"); T = re.findall(r"<table>.*?</table>", N, re.S)
hd = [bare(x) for x in re.findall(r"<th[^>]*>(.*?)</th>", T[0], re.S)] if T else []
ok("W02 the dashboard has his nine columns in his order, with 'Cash − Salary − CC' under Net cash", hd == ["Month", "NK cash", "NK UPI by the bank", "NK total Cash + UPI", "Collection centre CC", "DTH payment received", "DTH TDS", "Salary", "Total UPI + DTH + TDS", "Net cash Cash − Salary − CC"], hd)
body = lambda x: [re.findall(r"<td[^>]*>(.*?)</td>", r, re.S) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", x.split("<tbody>")[1], re.S)] if x else []                                   # noqa: E731
b1, b2 = (body(T[0]), body(T[1])) if len(T) == 2 else ([], [])
bad = [(m, i) for m, r in zip(ms, b1) for i in range(9) if W[m][i] is not None and num(r[i + 1]) != W[m][i]] if len(b1) == len(ms) + 1 else ["rows %d" % len(b1)]
ok("W03 every month's nine figures are right (%d months)" % len(ms), not bad, bad)
tot = [sum(W[m][i] or 0 for m in ms) for i in range(9)]
ok("W04 the total till now", b1 and [num(x) for x in b1[-1][1:]] == tot, (b1 and [num(x) for x in b1[-1][1:]], tot))
print("       " + " . ".join("%s %d" % (k, v) for k, v in zip(("cash", "upi", "nk", "cc", "dth", "tds", "salary", "total", "net"), tot)))
bad = [(m, i) for k, m in enumerate(ms) for i in range(9) if not b2 or num(b2[k][i + 1]) != sum(W[x][i] or 0 for x in ms[:k + 1])]
ok("W05 the running total of every month", not bad, bad[:5])
ap = "2026-04"
ok("W06 April as he has it: 2,23,230, 76,100, 2,99,330, 60,486, 1,08,724, 12,080, 70,000, 1,96,904, 92,744", b1 and [num(x) for x in b1[0][1:]][:9] == [223230, 76100, 299330, 60486, 108724, 12080, 70000, 196904, 92744] if not start else bool(b1), b1 and b1[0])
ok("W07 a salary not made yet is marked an estimate, a payment of DTH still to come says when", b1 and ("estimate" in b1[len(ms) - 1][7]) == (not p(CUR)) and (CUR in got or bare(b1[len(ms) - 1][5]).startswith("in ")), b1 and b1[-2])
x = cl.get(URL + "/dashboard/year.xlsx"); z = None
try:
    import openpyxl
    z = openpyxl.load_workbook(io.BytesIO(x.data), data_only=True); f = openpyxl.load_workbook(io.BytesIO(x.data))
except Exception as ex:                                                    # noqa: BLE001
    print("       no workbook: %r" % ex)
A = z.worksheets[0] if z else None
i0 = lambda m: 5 + [LM.step(ms[0], i) for i in range(12)].index(m)         # noqa: E731
bad = [(m, i) for m in ms for i in range(9) if W[m][i] is not None and A.cell(i0(m), i + 2).value != W[m][i]] if A else ["none"]
ok("W08 the Excel: every month's figures are the dashboard's", not bad and x.headers["Content-Disposition"].endswith(".xlsx"), bad)
come = [LM.step(ms[0], i) for i in range(len(ms), 12)]
ok("W09 the Excel has all twelve months; the %d to come are marked and empty" % len(come), A and [A.cell(5 + i, 1).value.startswith(LM.name(LM.step(ms[0], i))) for i in range(12)] == [True] * 12 and all("to come" in A.cell(i0(m), 1).value and A.cell(i0(m), 2).value is None for m in come), "")
ok("W10 the Excel: totals and running totals, as working formulas", A and [A.cell(17, i + 2).value for i in range(9)] == tot and f.worksheets[0].cell(17, 2).value == "=SUM(B5:B16)" and [A.cell(16 + i0(m), k + 2).value for m in ms for k in range(9)] == [sum(W[q_][k] or 0 for q_ in ms[:n + 1]) for n, m in enumerate(ms) for k in range(9)]
   and f.worksheets[0].cell(5, 10).value == "=B5-H5-E5", A and [A.cell(17, i + 2).value for i in range(9)])
Z = z.worksheets[1] if z else None
ok("W11 the Excel's second sheet: UPI entered beside the bank's", Z and [Z.cell(5 + i, 2).value for i in range(len(ms))] == [int(round(M[m]["upi_in"])) for m in ms] and [Z.cell(5 + i, 3).value for i in range(len(ms))] == [W[m][1] for m in ms], "")
P = get(URL + "?m=2026-12"); q = sec(P, "dthpaid")
ok("W12 My revenue, December: DTH's payment for November's work, 1,37,970 less TDS 13,797, 1,24,173 into the bank", start or all(v in q for v in ("1,37,970", "13,797", "1,24,173", "November")), bare(q)[:300])
ok("W13 the dashboard's tile has the same, and DTH's payments are off the list of what is left", ("1,24,173" in H and "TDS 13,797" in H and "DTH&#x27;s payment not entered" not in H and "DTH's payment not entered" not in H and "DTH payments not entered" not in H) if CUR == "2026-12" and not start else "Paid by DTH" in H, "")
Y = get(URL + "/year")
ok("W14 The year: DTH received and TDS by month of work", ">DTH received ₹<" in Y and LM.inr(sum(a for a, _b in got.values())) in Y and LM.inr(sum(b for _a, b in got.values())) in Y, "")
g = bare(get("/finance/group/lab?m=2026-12"))
ok("W15 the Group revenue lab page has DTH's payment received in December", start or "1,24,173" in g, g[-300:])
with app.test_request_context("/"):
    M2 = dict((m, LM.whole(c, D, m)) for m in ms)
ok("W16 the work done and the profit are not moved by what DTH paid", all(M2[m]["net"] == M[m]["net"] for m in ms) and "Work done</span><b>₹ %s" % LM.inr(M[CUR]["net"]) in H and N, "")
say = lambda **j: cl.post(URL + "/do", json=j)                             # noqa: E731
row = lambda m: e.execute("SELECT paid, tds FROM lab_dth_month WHERE month=?", (m,)).fetchone() if got else None                         # noqa: E731
r = say(dth="2026-06", paid="74,321", tds="8258"); log = e.execute("SELECT was_paid, paid FROM lab_dth_month_log ORDER BY id DESC LIMIT 1").fetchone() if got else None
ok("W17 he corrects a month: saved, shown, and the old figure kept", r.status_code == 200 and row("2026-06") == (74321.0, 8258.0) and log and log[1] == 74321 and "74,321" in sec(get(URL + "/dashboard"), "nine"), (r.status_code, log))
no = [say(dth="2026-06", paid="abc", tds="1"), say(dth="2026-06", paid="100", tds=""), say(dth="2031-01", paid="5", tds="0"), say(dth="2026-06", paid="100", tds="900"), say(dth="2026-06", paid="0", tds="0")]
ok("W18 what is wrong is not saved, and he is told", [x_.status_code for x_ in no] == [400] * 5 and all("Not saved" in x_.get_json()["error"] for x_ in no) and row("2026-06") == (74321.0, 8258.0), [x_.status_code for x_ in no])
say(dth="2026-06", paid="74321", tds="9999"); w1 = "TDS is not 10%" in get(URL + "/dashboard"); say(dth="2026-06", paid="", tds=""); w2 = get(URL + "/dashboard")
ok("W19 a TDS that is not 10% is pointed out; a month emptied says it is not entered", got and w1 and "not entered" in sec(w2, "nine") and "for the work of: Jun" in w2, w1)
keep = (e.execute("SELECT paid, tds FROM lab_dth_month").fetchall() if got else [])
me["u"] = "shavez"; s1 = [cl.get(URL + "/dashboard").status_code, cl.get(URL + "/dashboard/year.xlsx").status_code, say(dth="2026-06", paid="1", tds="0").status_code]; me["u"] = "manoj"
ok("W20 any other login: no table, no Excel, no entry", s1 == [403] * 3 and got and keep == e.execute("SELECT paid, tds FROM lab_dth_month").fetchall(), s1)
s0 = DA.spending; DA.spending = lambda *a: (_ for _ in ()).throw(RuntimeError("closed")); h2 = sec(get(URL + "/dashboard"), "nine"); x2 = cl.get(URL + "/dashboard/year.xlsx"); DA.spending = s0
ok("W21 the expenses cannot be read: the table stands, salary and net cash say 'not known', never a wrong figure", "2,23,230" in h2 and "not known" in h2 and x2.status_code == 200 and "92,744" not in h2, bare(h2)[:200])
names = set(r_["name"] for d in D for r_ in D[d]["rows"] if len(r_["name"]) > 6)
KEEP = os.environ.get("KEEP")
if got and not start: say(dth="2026-06", paid="74320", tds="8258")
if KEEP:
    for k, h in (("dash", get(URL + "/dashboard")), ("year", Y)): open(os.path.join(KEEP, k + ".html"), "w", encoding="utf-8").write(h)
    if z: open(os.path.join(KEEP, "nine.xlsx"), "wb").write(cl.get(URL + "/dashboard/year.xlsx").data)
whole = "".join(zipfile.ZipFile(io.BytesIO(x.data)).read(n).decode("utf-8", "replace") for n in zipfile.ZipFile(io.BytesIO(x.data)).namelist()) if z else ""
ok("W22 no patient's name in the table or the Excel", N and whole and not [n for n in names if n in N or n in whole], "")
end()
