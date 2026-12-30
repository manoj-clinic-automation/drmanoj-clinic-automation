#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1746.py -- S1746_NK_REAL_EXPENSES (NK Pathology, S829, 30-Dec-2026). The real pages of $FIN on COPIES of finance.db ($DB), lab.db ($LABDB) and
assets.db ($ASSETS). The Scan App's papers door is a stub that gives back the totals the live reading last had from it; nobody is signed in. The papers, entries and DTH
statements the checks are about are the walk's own, found by key. The live files are the control. Prints figures and counts only, never a name."""
import os, re, sqlite3, sys, time
FIN, DB, LABDB, ASSETS, TMP = (os.environ[k] for k in ("FIN", "DB", "LABDB", "ASSETS", "TMP"))
os.makedirs(os.path.join(TMP, "home", "cache", "month"), exist_ok=True)
os.environ.update(FINANCE_DB=DB, FIN_DB=DB, LAB_DB=LABDB, LAB_HOME=os.path.join(TMP, "home"), LAB_ASSETS_DB=ASSETS, FEED_LOCK=os.path.join(TMP, "lock"), LAB_MONTH_BUDGET="300")
sys.path.insert(0, FIN); os.chdir(TMP)
R, TOTAL, T0 = [], 24, [time.time()]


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
ONLY = ("salaries", "clinic_std", "petty", "sanjeevni", "lab", "lab_bills", "lab_misc", "lanes")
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
def lane0(self, door, m):                                                  # the Scan App's answer for the month, as the table had it before this kit
    if door != "/papers/api/lanes": raise RuntimeError("no other door is asked in this walk")
    o = was[m]; v = lambda u, h: int((o.get((u, h)) or {}).get("amount_p") or 0)                                                          # noqa: E731
    pa = re.search(r"bills of ₹ ([\d,]+) are scanned", (o.get(("lab", "lanes")) or {}).get("note") or "")
    return dict(ok=True, apart=[], lanes=[dict(lane=l, unit=n, paid_p=0, unpaid_p=p, no_amount=0) for l, n, p in (("consumables", "clinic", v("clinic", "lane_consumables")), ("repair_maintenance", "clinic", v("clinic", "lane_repair")),
                ("stationery", "clinic", v("clinic", "stationery_papers")), ("repair_maintenance", "lab", v("lab", "lane_repair")), ("mk_expense", "mk", v("clinic", "doctors_own")), ("repair_maintenance", "sanjeevni", v("sanjeevni", "lane_repair")),
                ("pathology", "lab", int(pa.group(1).replace(",", "")) * 100 if pa else 0))])


F.Run.scan = lane0
d = F.read_all("walk", only=ONLY) if X else dict(ok=True, failed={})
ok("W01 every source is read, none fails", d["ok"] and not d["failed"], d)
if X is None:
    ok("W02 the lab's bills are read", False, "no lab_expense.py"); end()
T = dict((m, rows(m)) for m in ms)
same = lambda m: dict((k, (r["amount_p"], r["basis"])) for k, r in T[m].items() if k[0] in ("clinic", "sanjeevni")) == dict((k, (r["amount_p"], r["basis"])) for k, r in was[m].items() if k[0] in ("clinic", "sanjeevni"))      # noqa: E731
ok("W02 the clinic's and Sanjeevni's rows are as they were, every month", all(same(m) for m in ms), [m for m in ms if not same(m)])
q = lambda m, h: T[m].get(("lab", h)) or {}                                # noqa: E731
ok("W03 no month carries the fixed 53,700 or the old waiting row; the lab's other heads are as they were", all(q(m, "reag") and q(m, "reag")["basis"] != "std" and not q(m, "lanes") for m in ms) and
   all((r["amount_p"], r["basis"]) == (T[m][k]["amount_p"], T[m][k]["basis"]) for m in ms for k, r in was[m].items() if k[0] == "lab" and k[1] not in ("reag", "lanes")), "")
a = X.open_bills(); B, blank = X.bills(a); a.close()
ok("W04 each month's reagents are the sum of that month's reagent bills; none = no figure, never 0", all((q(m, "reag")["amount_p"] or 0) == sum(x["p"] for x in B if x["ym"] == m and x["kind"] == "reag" and x["p"]) and not (q(m, "reag")["amount_p"] == 0) for m in ms), "")
ok("W05 the lane's total agrees with the Scan App's own, every month", not any("Scan App counts" in q(m, "reag")["note"] for m in ms), [q(m, "reag")["note"] for m in ms])
ok("W06 the waste company's bill, the AMC and the machine are not reagents", all(X.kind_of(v, i)[0] == k for v, i, k in (("ENVIRAD MEDICARE", [], "waste"), ("BioMérieux India", ["MINI VIDAS AMC"], "amc"), ("GAURAV SCIENTIFIC", ["ELECTROLYTE MACHINE", "PACK"], "machine"), ("GAURAV SCIENTIFIC", ["CRP KIT"], "reag"), ("Shivam Communication", [], "ads"), ("New shop", ["Chair"], "other"))), "")
if "-v" in sys.argv:
    for m in ms: print("MONTH", m, [(k[0], k[1], r["amount_p"] and r["amount_p"] // 100, r["basis"], r["note"][:200]) for k, r in T[m].items() if r["src"] in ("lab_bills", "lab_misc")])
    print("AFTER", [(m, lab(m)["revenue_p"] // 100, lab(m)["expenses_p"] // 100, lab(m)["net_p"] // 100, lab(m)["figured"], lab(m)["of"]) for m in ms])
short = [m for m in ms[:-1] if q(m, "reag")["basis"] == "part"]
ok("W07 a month without its regular supplier's bill is marked incomplete", short and all("INCOMPLETE" in q(m, "reag")["note"] for m in short), short)
s = short[-1]
h, g = nk(s), gp(s)
ok("W08 both pages open and both say it", g.status_code == 200 and "Not final:" in h and "c-part'>incomplete" in g.get_data(as_text=True) and "Traceback" not in h, g.status_code)
num = lambda t: int(re.sub(r"[^0-9]", "", t) or 0) * (-1 if "−" in t else 1)                                                               # noqa: E731
sec = lambda h, a, b: h[h.index(a):h.index(b)]                                                                                            # noqa: E731
foot = lambda h: num(re.search(r"<tr class=to><td>Net profit</td><td class=r>(.*?)</td>", h).group(1))                                     # noqa: E731
N9 = [(m, foot(nk(m)), lab(m)["net_p"]) for m in ms]
ok("W09 the net of My revenue = the lab's net on Net profit, every month, to the rupee", all(abs(a - b / 100.0) <= 1.01 for _m, a, b in N9), N9)
ok("W10 the same lines on both pages", all(G.esc(x["name"]) in nk(s) for x in lab(s)["lines"]), "")
# a bill scanned later
A = sqlite3.connect(ASSETS); at = F.now().strftime("%Y-%m-%d %H:%M:%S")
A.execute("INSERT INTO bills (kind, vendor, bill_no, bill_date, bill_month, total_amount, source_stored, created_by, created_at, stamp_no, status, lane) VALUES ('Lab','GAURAV SCIENTIFIC TRADERS','WALK-1',?,?,41234,'walk.pdf','walk',?,'W-1','captured','lab_purchase')", (s + "-20", s, at)); A.commit()
f0 = F.Run.scan


def scan(self, door, m):                                                   # the door as it would answer with the walk's own bill in it
    r = f0(self, door, m)
    if door != "/papers/api/lanes" or m != s or not r: return r
    L = [dict(x, unpaid_p=x["unpaid_p"] + 4123400) if x["lane"] == "pathology" and x["unit"] == "lab" else x for x in r["lanes"]]
    return dict(r, lanes=L)


n0 = lab(s)["net_p"]
F.Run.scan = scan; r = post({"read": 1})
ok("W11 a bill scanned later reaches both pages by 'Read the scanned bills now', and the month is no longer short of it", r.status_code == 200 and lab(s)["net_p"] == n0 - 4123400 and "no bill of Gaurav" not in rows(s)[("lab", "reag")]["note"] and abs(foot(nk(s)) - lab(s)["net_p"] / 100.0) <= 1.01, (r.get_json(), lab(s)["net_p"], n0))
F.Run.scan = f0; post({"read": 1})
ok("W12 when the lane and this reading differ, the month says so", "the Scan App counts" in rows(s)[("lab", "reag")]["note"] and rows(s)[("lab", "reag")]["basis"] == "part", rows(s)[("lab", "reag")])
F.Run.scan = scan; post({"read": 1})
# typed by hand
n1, o1 = lab(P1)["net_p"], lab(s)["net_p"]
bad = [post(b).status_code for b in ({"m": P1, "what": "Walk", "amount": "abc"}, {"m": P1, "what": "", "amount": "10"}, {"m": P1, "what": "Walk", "amount": "-5"}, {"m": "2031-01", "what": "Walk", "amount": "5"}, {"m": P1, "what": "Walk", "amount": "nan"})]
r = post({"m": P1, "what": "WALK <b>courier</b>", "amount": "1,250.50"})
h = nk(P1)
ok("W13 a typed expense is kept, counted once on both pages at once, and shown safely; a wrong one is refused", r.status_code == 200 and bad == [400] * 5 and lab(P1)["net_p"] == n1 - 125050 and "WALK &lt;b&gt;courier" in h and "<b>courier" not in h and line(P1, "misc").get("p") == sum(x["p"] for x in X.typed(db(), P1)), (bad, r.get_json()))
i = db().execute("SELECT MAX(id) FROM lab_expense_entry WHERE kind='misc'").fetchone()[0]
F.read_all("walk 2", only=ONLY); two_ = lab(P1)["net_p"]
ok("W14 the night's reading neither loses nor doubles it", two_ == n1 - 125050, two_)
r = post({"drop": i})
ok("W15 removed: the net is back, and the line is kept as removed", r.status_code == 200 and lab(P1)["net_p"] == n1 and db().execute("SELECT gone_at IS NOT NULL FROM lab_expense_entry WHERE id=?", (i,)).fetchone()[0] == 1, "")
none = next((m for m in ms[:-1] if rows(m)[("lab", "reag")]["amount_p"] is None), short[0])
r = post({"m": none, "complete": 1}); b1 = rows(none)[("lab", "reag")]; post({"m": none, "complete": 0}); b2 = rows(none)[("lab", "reag")]
ok("W16 'all bills are scanned' clears the mark, and can be taken back; not for the running month", r.status_code == 200 and b1["basis"] == "feed" and b1["amount_p"] is not None and b2["basis"] in ("wait", "part") and post({"m": CUR, "complete": 1}).status_code == 400, (b1, b2))
me["u"] = "shavez"; st = [post({"m": P1, "what": "Walk", "amount": "5"}).status_code, cl.get("/finance/lab/month").status_code, gp(P1).status_code]; me["u"] = "manoj"
ok("W17 nobody else types or reads", st == [403, 403, 403], st)
# work done and DTH's payment
L = sqlite3.connect(LABDB); W0 = LM.whole(L, LM.days(L, LM.span(P1))[0], P1)["net"]; n2 = lab(P1)["net_p"]
h = nk(P1); g = gp(P1).get_data(as_text=True)
ok("W18 no statement: 'not entered', never 0", "No payment of DTH is entered" in h and "not entered" in g and "Not added: DTH" in g and "still due today" in g, "")
L.execute("INSERT INTO dthpay_stmt (paid_on, total, tds, credited, cash, closed_at, who, at, scheme) VALUES (?,?,?,?,?,?,?,?,?)", (P1 + "-15", 100000, 10000, 90000, 30000, at, "walk", at, "ayushman"))
L.execute("INSERT INTO dthpay_stmt (paid_on, total, who, at) VALUES (?,?,?,?)", (P1 + "-16", 77777, "walk", at)); L.commit()
z = LM.dth_paid(L, P1); h = nk(P1); t = sec(h, "id=dthpaid", "Enter DTH")
ok("W19 its cash patients and its Ayushman and TPA list apart, the TDS, what came in; an open statement is named, not counted", (z["cash"], z["cases"], z["credited"], z["n"], z["open"]) == (30000, 70000, 90000, 1, 1) and "30,000" in t and "70,000" in t and "90,000" in t and "77,777" not in t and "not closed" in t and "Still due today" in t, z)
ok("W20 the list is of the month before", "cash patients of %s" % LM.name(LM.step(P1, -1)) in t, "")
ok("W21 a payment moves neither the revenue nor the net", LM.whole(L, LM.days(L, LM.span(P1))[0], P1)["net"] == W0 and lab(P1)["net_p"] == n2, "")
v = cl.get("/finance/group/lab?m=" + P1).get_data(as_text=True); v0 = cl.get("/finance/group/lab?m=" + short[0]).get_data(as_text=True)
x = G.lab_months([P1])[P1]
ok("W22 the collection basis takes the payment, not the work done; without a statement it says so", "Net collection, %s</td><td class='r'>%s" % (G.fname(P1), G.inr(x["cash"] + x["upi"] - x["chg"] + 9000000 + x["sugar"])) in v and ", without DTH</td>" in v0, "")
pages = [cl.get(p).status_code for p in ("/finance/group", "/finance/group/practice", "/finance/group/lab", "/finance/group/year", "/finance/group/settings", "/finance/lab/month/year", "/finance/lab/month/work", "/finance/lab/month/due", "/finance/lab/month/settings", "/finance/lab/month/charges")]
ok("W23 the other pages of both reports open", pages == [200] * 10, pages)
k = X.PAPERS; X.PAPERS = "/nonexistent"; keep = rows(s)[("lab", "reag")]["amount_p"]; X._M["at"] = None; e = F.read_all("walk 3", only=ONLY); X.PAPERS = k
ok("W24 when the bills cannot be read the earlier figures stand and the run says so", "lab_bills" in e["failed"] and rows(s)[("lab", "reag")]["amount_p"] == keep, e["failed"])
print("%d of %d green" % (sum(R), len(R)))
