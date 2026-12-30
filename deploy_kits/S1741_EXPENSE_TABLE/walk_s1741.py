#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1741.py -- S1741_EXPENSE_TABLE (the parent, S828, 30-Dec-2026). The real modules found in $FIN on $DB (a COPY of finance.db), the register's
door on made-up locked months and, when $REGDB names a copy of the register, on the real ones; NK's sheet on a made-up lab.db. The Scan App's door and
the lab's month are stubs. Nothing outside $DB and $TMP is written. Prints 'N of M green'. The live (old) files have no expense_feed.py: the control."""
import datetime as dt, json, os, re, sqlite3, sys, types
FIN, DB, TMP, KITTO = os.environ["FIN"], os.environ["DB"], os.environ["TMP"], os.environ["KITTO"]
os.makedirs(TMP, exist_ok=True)
REG, LABDB, PORT = os.path.join(TMP, "reg.db"), os.path.join(TMP, "lab.db"), os.path.join(TMP, "portal")
os.makedirs(PORT, exist_ok=True)
DOOR = os.path.join(KITTO, "salary_door.py")
os.environ.update(FINANCE_DB=DB, FEED_REGISTER_DB=REG, FEED_REGISTER_DOOR=DOOR, FEED_WALK_PY=os.path.join(PORT, "login_walk.py"), FEED_LOCK=os.path.join(TMP, "lock"), LAB_DB=LABDB)
sys.path.insert(0, FIN)
R = []
TOTAL = 42


def ok(n, c, why=""):
    R.append(bool(c)); print(("green " if c else "RED   ") + n + ("" if c else "  " + str(why)[:400]))


def end():
    while len(R) < TOTAL: ok("W%02d not reached" % (len(R) + 1), False)
    print("%d of %d green" % (sum(R), len(R))); sys.exit(0)


try:
    import expense_feed as F, group_revenue as G
except ImportError as ex:
    ok("W01 the feed and the page are there", False, ex); end()
import importlib.util
sp = importlib.util.spec_from_file_location("sd", DOOR); D = importlib.util.module_from_spec(sp); sp.loader.exec_module(D)
ms = F.months(); CUR, P1, P2, P3 = ms[-1], ms[-2], ms[-3], ms[-4]

# ---------------------------------------------------------------- a made-up register
PEOPLE = [("Alisha", "11,000", "9,120"), ("Amir Sohail", "3,000", "3,000"), ("Shavez", "12,000", "-1,040"), ("Vikki", "9,000", "6,940")]


def sheet(rows, cls=" class='s3t'", own=""):
    h = "<table%s><tr><th>Name</th><th>Salary</th><th>Leaves</th><th>NET PAYABLE</th></tr>" % cls
    for n, b, x in rows: h += "<tr><td><b>%s</b></td><td class='n'>%s</td><td class='n'>1</td><td class='n'>%s</td></tr>" % (n, b, x)
    return h + "<tr class=\"tot\"><td>TOTAL</td><td class='n'>1</td><td class='n'>1</td><td class='n'>9</td></tr></table><table><tr><th>S.No</th><th>Name</th><th>Amount (Rs.)</th></tr></table>" + own


net = lambda rows: sum(int(x[2].replace(",", "")) for x in rows)
OWN = "<div class='sub'>SHEET 5 · DARPAN — FULL WORKING — x</div><table class='ownt'><tr><td>Salary</td><td class='n'>20000</td></tr><tr class='net'><td><b>NET PAYABLE</b></td><td class='n'><b>-1940</b></td></tr></table>"
if os.path.exists(REG): os.remove(REG)
c = sqlite3.connect(REG)
c.execute("CREATE TABLE locked_run (ym TEXT PRIMARY KEY, total_payout INTEGER, report_html TEXT, locked_by TEXT, locked_ts TEXT, status TEXT DEFAULT 'locked')")
put = lambda ym, t, h, s="locked": c.execute("INSERT INTO locked_run VALUES (?,?,?,'m','2026-12-02 14:54:00',?)", (ym, t, h, s))
c.execute("CREATE TABLE staff (staff_id INTEGER PRIMARY KEY, name TEXT, base_salary INTEGER)"); c.executemany("INSERT INTO staff (name, base_salary) VALUES (?,?)", [("Alisha", 99999), ("Darpan", 26000)])
put(P1, net(PEOPLE), sheet(PEOPLE)); put(P2, net(PEOPLE) - 1940 + 570, sheet(PEOPLE + [("Arjun", "3,200", "570")], own=OWN)); put(P3, net(PEOPLE) + 900, sheet([(a, b.replace(",", ""), n.replace(",", "")) for a, b, n in PEOPLE], cls=""))
c.commit(); c.close()
d0 = D.month(sqlite3.connect(REG), P1)
ok("W01 before the names are placed nobody is guessed: all 'unplaced'", d0["ok"] and d0["units"]["unplaced"] == 3500000 and d0["units"]["lab"] == 0, d0)
D.seed(REG, lambda s: None); D.seed(REG, lambda s: None)
con = sqlite3.connect(REG)
a, b, e, z = D.month(con, P1), D.month(con, P2), D.month(con, P3), D.month(con, CUR)
ok("W02 a locked month: base salaries by business from the frozen sheet", a["locked"] and a["units"] == dict(clinic=1200000, lab=2000000, sanjeevni=300000, unplaced=0) and a["adds_up"], a)
ok("W03 a person with a sheet of his own that month is read too; a name with no business is told apart", b["units"]["sanjeevni"] == 2900000 and b["units"]["unplaced"] == 320000 and b["adds_up"], b)
ok("W37 a loan's instalment is never taken off: the full salary of the person with a private loan page, nobody else's touched", "Darpan: the full salary" in b["note"] and [x["base_p"] for x in b["people"] if x["name"] in ("Darpan", "Alisha")] == [1100000, 2600000], b)
ok("W04 the older frozen form is read; nets that do not add up are said", e["units"]["lab"] == 2000000 and e["adds_up"] is False and "do not add up" in e["note"], e)
ok("W05 a month not locked gives no figure at all", z["ok"] and not z["locked"] and z["total_p"] is None and not z["people"], z)
con.execute("INSERT INTO locked_run VALUES ('2025-01',1,'<p>nothing</p>','m','x','locked')"); bad = D.month(con, "2025-01"); con.rollback()
ok("W06 a frozen sheet that cannot be read is an error, never a zero; a wrong month is refused", not bad["ok"] and bad["error"] == "frozen" and D.month(con, "2026-13")["error"] == "month", bad)
con.close()
rd = os.environ.get("REGDB") or ""
if rd:
    D.seed(rd, lambda s: None); rc = sqlite3.connect("file:%s?mode=ro" % rd, uri=True)
    lk = [r[0] for r in rc.execute("SELECT ym FROM locked_run WHERE status='locked' ORDER BY ym")]; got = [D.month(rc, m) for m in lk]; rc.close()
    for m, g in zip(lk, got): print("      the register, %s: %s" % (m, {k: v // 100 for k, v in (g.get("units") or {}).items()} if g["ok"] else g.get("note")), "" if g.get("adds_up") else "(nets do not add up)")
    ok("W07 the REAL locked months of the register: every one read, the newest with every name placed", got and all(g["ok"] and g["total_p"] == sum(g["units"].values()) > 0 for g in got) and got[-1]["units"]["unplaced"] == 0, [g.get("note") for g in got])
else:
    ok("W07 (no copy of the register given: the made-up months only)", True)

# ---------------------------------------------------------------- the door on a stand-in of the register's app
from flask import Flask
who = {"u": "manoj"}
ap = Flask("reg"); D.install(ap, types.SimpleNamespace(DB_PATH=REG, APP_PREFIX="/register", current_user=lambda r: dict(user=who["u"]) if who["u"] else None))
rc = ap.test_client(); U = "/register/salary/api/month?ym="
x1 = rc.get(U + P1); who["u"] = "shavez"; x2 = rc.get(U + P1); who["u"] = None; x3 = rc.get(U + P1); who["u"] = "manoj"
ok("W08 the register's door: him alone, GET alone, no-store", x1.status_code == 200 and x1.get_json()["units"]["lab"] == 2000000 and x2.status_code == x3.status_code == 403 and rc.post(U + P1).status_code == 405 and x1.headers["Cache-Control"] == "no-store" and rc.get(U + "x").status_code == 400, (x1.status_code, x2.status_code, x3.status_code))

# ---------------------------------------------------------------- the Scan App's door, a stand-in; NK's sheet, a made-up one
FY = [dict(ym=m, films=1000.0 + i, papers=0.0, machines=50.25, batteries=10.0) for i, m in enumerate(ms)]
open(os.path.join(PORT, "fy.json"), "w").write(json.dumps(dict(ok=True, rows=FY)))
open(os.path.join(PORT, "clinic_sso.py"), "w").write("def make_token(u, r, e, s, ttl=0): return 'a.b'\n")
open(os.path.join(PORT, "login_walk.py"), "w").write("import os\nPORTAL=os.path.dirname(os.path.abspath(__file__)); OWNER='manoj'\ndef store(): return dict(epoch=1, users=dict(manoj=dict(role='doctor')))\ndef secret(): return 'made-up'\n"
    "def get(p, c):\n    if os.path.exists(os.path.join(PORTAL,'down')): return 502, '', 'x'\n    door, m = p.split('?ym='); f = os.path.join(PORTAL, door.strip('/').replace('/', '_') + '.' + m)\n"
    "    if door.endswith('/xray/api/fy'): return 200, '', open(os.path.join(PORTAL,'fy.json')).read()\n    if not os.path.exists(os.path.join(PORTAL,'doors')): return 404, '', 'x'\n    return 200, '', open(f if os.path.exists(f) else os.path.join(PORTAL, door.strip('/').replace('/', '_') + '.any')).read()\n")
DOWN = os.path.join(PORT, "down")
DOORS = os.path.join(PORT, "doors")
for x in (DOWN, DOORS):
    if os.path.exists(x): os.remove(x)
if os.path.exists(LABDB): os.remove(LABDB)
import lab_masters_page as LP, lab_costs as L
lc = sqlite3.connect(LABDB); lc.execute(LP.ANSWER_SCHEMA)
doc = json.loads(json.dumps(L.START)); h = dict((x["id"], x) for x in doc["heads"])
h["sal"]["v"] = {P3: 66000}; h["net"]["v"] = {P2: 2600}; doc["heads"].append(dict(id="x9", name="Courier", lab="NK", std=None, v={P1: 700}))
yr = lambda m, k: L._ym(int(m[:4]), int(m[5:]) + k)
doc["bills"] = [dict(what="AMC A", kind="amc", lab="NK", amt=12000, yearly=1, **{"from": P1}), dict(what="Old repair", kind="fix", lab="NK", amt=2400, yearly=0, **{"from": yr(CUR, -12)}), dict(what="Laptop", kind="other", lab="DTH", amt=1200, yearly=1, **{"from": ms[0]})]
lc.execute("INSERT INTO lab_answer (kind, key, field, value) VALUES ('m_exp','doc','all',?)", (json.dumps(doc),)); lc.commit()
LP._fin_db = lambda: fc
fc = sqlite3.connect(DB); fc.row_factory = sqlite3.Row
g = lambda m: dict((x["id"], x) for x in L.month(lc, m)["heads"])
q0, q1, q2 = g(CUR), g(P1), g(P2)
ok("W09 NK's month: typed, the last typed before it, a yearly bill from its own month on, a one-time bill for twelve months", q2["net"]["amount"] == 2600 and q2["net"]["basis"] == "feed" and q1["net"]["amount"] == 2600 and q1["net"]["basis"] == "std"
   and q2["amc"]["amount"] == 0 and q1["amc"]["amount"] == 1000 == q0["amc"]["amount"] and q1["fix"]["amount"] == 200 and q0["fix"]["amount"] == 0, (q0["fix"], q1["amc"], q1["net"]))
ele = L.electricity([m for m in ms]); k = [m for m in ms if m in ele]
ok("W10 NK's month: electricity is the lab's part of the bank's bill, the average where the bank has none yet", (not k or abs(g(k[-1])["ele"]["amount"] - ele[k[-1]] / 3) <= 1) and all(g(m)["ele"]["basis"] == ("feed" if m in ele else "std") for m in ms[-3:]), (k, q0["ele"]))
sh = L.sheet(lc)
ok("W11 NK's own sheet is as it was (its months, its total, its share)", CUR not in sh[2] and len(sh[5]["rows"]) == len(doc["heads"]) + 8 and sh[5]["all"], sh[2])
LP._fin_db = None

# ---------------------------------------------------------------- the feed
r1 = F.read_all("walk"); fc.close(); fc = sqlite3.connect(DB); fc.row_factory = sqlite3.Row
M = lambda m: F.month_rows(fc, m); amt = lambda m, u, k: (M(m).get((u, k)) or {}).get("amount_p", "absent")
print("      read: %s rows, %s s, not read: %s" % (r1.get("rows"), r1.get("secs"), r1.get("failed")))
ok("W12 every source read for every month since April", r1["ok"] and not r1["failed"] and fc.execute("SELECT COUNT(DISTINCT ym) FROM expense_month").fetchone()[0] == len(ms), r1)
ok("W13 salaries: the locked month by business; the running month none, and it says when it locks", amt(P1, "clinic", "salaries") == 1200000 and amt(P1, "lab", "salaries") == 2000000 and amt(CUR, "clinic", "salaries") is None and "locks from 1 " in M(CUR)[("clinic", "salaries")]["note"] and amt(P2, "clinic", "salaries_unplaced") == 320000, M(CUR).get(("clinic", "salaries")))
ok("W14 before the first locked month the lab's salary is NK's own figure; the clinic's says why there is none", amt(ms[0], "lab", "salaries") == 7000000 and amt(ms[0], "clinic", "salaries") is None and "no salary month" in M(ms[0])[("clinic", "salaries")]["note"], M(ms[0]).get(("lab", "salaries")))
import xray_place as X, clinic_lists as CL, sanjeevni_revenue as SR
ok("W15 X-ray: films, machine and batteries are the Scan App's own figures, to the paisa", all(amt(m, "clinic", "xray_films") == 100000 + 100 * i and amt(m, "clinic", "xray_machines") == 5025 and amt(m, "clinic", "xray_batteries") == 1000 for i, m in enumerate(ms)), M(P1).get(("clinic", "xray_films")))
S = X.cost_settings(fc); inc = X.income_month(fc, CL, P1, F.today()); v, f, _n = X.month_costs(S, X._revenue(fc), P1, inc["n"] if inc else None)
mine = sum(r["amount_p"] or 0 for (u, h_), r in M(P1).items() if h_ in ("xray_envelopes", "xray_fund", "xray_payback") or h_.startswith("xray_more"))
his = sum(int(round(x[2] * 100)) for x in v + f if x[1] in ("yours", "") and x[2] and not x[0].startswith(("Staff", "Electricity", "Cleaning", "Income tax")))
ok("W16 X-ray: envelopes, the set-aside and the rest equal his X-ray page's lines; its staff, electricity, cleaning and tax are not in them", mine == his and not any(w in r["note"] + r["name"] for (u, h_), r in M(P1).items() if h_.startswith("xray_") for w in ("Staff ·", "Income tax")), (mine, his))
ok("W17 electricity and cleaning are his own figures, once", amt(P1, "clinic", "power") == int(S["power_month"] * 100) and amt(P1, "clinic", "clean") == int(S["clean_month"] * 100) and M(P1)[("clinic", "power")]["basis"] == "std", "")
q = lambda s, *a: fc.execute(s, a).fetchone()[0]
good = True
for m in ms:
    for c_ in [r[0] for r in fc.execute("SELECT code FROM petty_payee WHERE head='monthly'")]:
        s_ = q("SELECT COALESCE(SUM(amount_p),0) FROM petty_entry WHERE kind='pay' AND party=? AND void_at='' AND entry_date LIKE ?", c_, m + "%"); good &= (amt(m, "clinic", "petty_" + c_) or 0) == s_
    s_ = q("SELECT COALESCE(SUM(amount_p),0) FROM petty_entry WHERE kind='pay' AND void_at='' AND entry_date LIKE ? AND party IN (SELECT code FROM petty_payee WHERE head='construction')", m + "%"); good &= amt(m, "clinic", "construction") == s_ and M(m)[("clinic", "construction")]["basis"] == "apart"
ok("W18 the petty book: each monthly payee; construction apart", good, "")
good = True
for m in ms:
    e_ = SR.expenses(fc, m); s_ = sum(r["amount_p"] for (u, h_), r in M(m).items() if u == "sanjeevni" and r["basis"] != "apart"); good &= abs(s_ - e_["total_p"]) <= 20 and abs(SR.month_data(fc, m)["expenses_p"] - s_) <= 20
ok("W19 Sanjeevni: its heads add up to its own page's total, every month", good, (s_, e_["total_p"]))
ok("W20 NK's sheet: reagents, small heads, a head he added; the DTH lab's lines apart", amt(P1, "lab", "reag") == 5370000 and amt(P1, "lab", "x9") == 70000 and amt(P1, "dth", "dth_other") == 10000 and M(P1)[("dth", "dth_other")]["basis"] == "apart", "")
ok("W21 while the Scan App has no such door, what waits for the Scan App has no figure, never a zero", "to come from the Scan App" in M(P1)[("clinic", "lanes")]["note"] and all(amt(m, u, h_) is None and M(m)[(u, h_)]["basis"] == "wait" for m in ms for u, h_ in (("clinic", "procroom"), ("clinic", "lanes"), ("clinic", "stationery"), ("lab", "lanes"))), "")

# ---------------------------------------------------------------- changes at the source, a source down, two readings at once
mo = fc.execute("SELECT code FROM petty_payee WHERE head='monthly' ORDER BY sort LIMIT 1").fetchone()[0]; was = amt(CUR, "clinic", "petty_" + mo) or 0
for v_ in ("", "bhati"): fc.execute("INSERT INTO petty_entry (entry_date, kind, party, amount_p, by_whom, at, void_by, void_at) VALUES (?,?,?,?,?,?,?,?)", (CUR + "-01", "pay", mo, 12300, "walk", "x", v_, "x" if v_ else ""))
fc.commit(); open(DOWN, "w").close(); at0 = M(CUR)[("clinic", "xray_films")]["read_at"]; import time; time.sleep(1.1)
r2 = F.read_all("walk"); lr = F.last_run(fc)
ok("W22 the Scan App's door down: its earlier figures stand with their time, the run says so, the rest is read", sorted(r2["failed"]) == ["lanes", "procroom", "stationery", "xray_bills"] and "502" in r2["failed"]["xray_bills"] and amt(CUR, "clinic", "xray_films") == 100000 + 100 * (len(ms) - 1) and M(CUR)[("clinic", "xray_films")]["read_at"] == at0 and lr["failed"] and M(CUR)[("clinic", "power")]["read_at"] > at0, r2)
ok("W23 a new payment is in at the next reading; a cancelled one is not", amt(CUR, "clinic", "petty_" + mo) == was + 12300, (was, amt(CUR, "clinic", "petty_" + mo)))
w = sqlite3.connect(REG); w.execute("UPDATE locked_run SET status='unlocked' WHERE ym=?", (P1,)); w.commit()
F.read_all("walk"); u1 = (amt(P1, "clinic", "salaries"), amt(P1, "lab", "salaries"), M(P1)[("clinic", "salaries")]["note"])
w.execute("UPDATE locked_run SET status='locked' WHERE ym=?", (P1,)); w.commit(); w.close(); os.remove(DOWN); r3 = F.read_all("walk")
ok("W24 a month he unlocks loses its salary figure until it is locked again", u1[0] is None and u1[1] is None and "not locked yet" in u1[2] and amt(P1, "clinic", "salaries") == 1200000 and not r3["failed"], (u1, r3))
import fcntl
lk = open(os.environ["FEED_LOCK"], "a"); fcntl.flock(lk, fcntl.LOCK_EX); r4 = F.read_all("walk"); lk.close()
ok("W25 two readings never run together", r4 == dict(ok=False, error="busy"), r4)

# ---------------------------------------------------------------- the page
import month_read as MR, clinic_revenue as CR
NKP = 25000000
MR._nk_head = lambda m: dict(sub=dict(total=NKP), empty=None)
me, req = {"u": "manoj"}, lambda *a_, **k_: (dict(user=me["u"], roles=["checker"]), None) if me["u"] in ("manoj", "bhawna") else (None, ("no", 403))
def db():
    x = sqlite3.connect(DB); x.row_factory = sqlite3.Row; return x
app = Flask("fin"); G.init(app, db, req); cl = app.test_client()
A = lambda m: cl.get("/finance/group/api/profit?m=" + m).get_json()
snap = lambda: [tuple(r) for r in fc.execute("SELECT * FROM expense_month ORDER BY 1,2,3")] + [q("SELECT COUNT(*) FROM expense_run")]
s0 = snap(); j = A(CUR); pg = cl.get("/finance/group/profit?m=" + CUR); t = pg.get_data(as_text=True)
B = dict((x["unit"], x) for x in j["months"][1]); N = dict((x["unit"], x) for x in j["months"][0])
ok("W26 the page opens: three businesses and the group, revenue less the expenses that are in", pg.status_code == 200 and all(x["net_p"] == x["revenue_p"] - x["expenses_p"] for x in list(B.values()) + list(N.values())) and "4 · The three together" in t and "Traceback" not in t, "")
ok("W27 each revenue is its owner's own figure", B["clinic"]["revenue_p"] == CR.month(fc, P1)["tot"]["total"] and B["sanjeevni"]["revenue_p"] == SR.month_data(fc, P1)["profit_sales_p"] and B["lab"]["revenue_p"] == NKP, B["clinic"]["revenue_p"])
exp = lambda m, u: sum(r["amount_p"] or 0 for (x, h_), r in M(m).items() if x == u and r["basis"] != "apart")
ok("W28 the expenses are the table's, every row once: no row lost in the grouping", all(z_[u]["expenses_p"] == exp(m, u) and z_[u]["of"] == len(z_[u]["lines"]) for m, z_ in ((P1, B), (CUR, N)) for u in B), [(u, B[u]["expenses_p"], exp(P1, u)) for u in B])
ok("W29 the headline is the last month that has ended; the running month says 'so far'", j["headline"] == P1 and "Group net profit, %s<" % G.fname(P1) in t and "%s so far ₹ %s" % (G.fname(CUR), G.inr(sum(x["net_p"] for x in N.values()))) in t and "₹ " + G.inr(j["net_p"]) in t and "(complete)" not in t, j["headline"])
c0 = [x for x in N["clinic"]["lines"] if x["p"] is None]
ok("W30 a line with no figure says what it waits for and counts as not figured", {"salaries", "procroom", "lanes", "stationery"} <= set(x["key"] for x in c0) and N["clinic"]["figured"] == N["clinic"]["of"] - len(c0) and "to come from the Scan App" in t and "locks from 1 " in t, c0)
a1, a2 = A(P1), cl.get("/finance/group/profit?m=" + ms[0])
ok("W31 an ended month stands on its own; April 2026 has no month before it; a month to come is the running one", a1["headline"] == P1 and len(A(ms[0])["months"]) == 1 and a2.status_code == 200 and A("2031-01")["m"] == CUR and A("junk")["m"] == CUR, a1["headline"])
ok("W32 opening the pages writes nothing", snap() == s0, "")
me["u"] = "bhawna"; k1 = [cl.get("/finance/group" + p).status_code for p in ("", "/profit", "/api/profit")] + [cl.post("/finance/group/api/reread").status_code]
me["u"] = "shavez"; k2 = [cl.get("/finance/group" + p).status_code for p in ("", "/profit", "/api/profit")] + [cl.post("/finance/group/api/reread").status_code]; me["u"] = "manoj"
ok("W33 every other login is refused, by every door", set(k1 + k2) == {403}, (k1, k2))
open(DOWN, "w").close(); y = cl.post("/finance/group/api/reread"); t2 = cl.get("/finance/group/profit").get_data(as_text=True); os.remove(DOWN); y2 = cl.post("/finance/group/api/reread").get_json(); t3 = cl.get("/finance/group/profit").get_data(as_text=True)
ok("W34 Re-read reads now; what could not be read is said on the page in words, and goes when it is read", y.get_json()["ok"] and "so the earlier figures stand" in t2 and "The Scan App&#x27;s X-ray costs" in t2 and y2["ok"] and not y2["failed"] and "role=alert" not in t3, t2[t2.find("role=alert"):][:200])

# ---------------------------------------------------------------- the Scan App's three doors, once they are there (S1742's own shapes)
put_ = lambda door, m, d: open(os.path.join(PORT, "scanapp_" + door + "." + m), "w").write(json.dumps(dict(ok=True, **d)))
L_ = lambda lane, unit, paid, unpaid, n=1, na=0: dict(lane=lane, unit=unit, paid_p=paid, unpaid_p=unpaid, n=n, no_amount=na)
put_("procroom_api_fy", "any", dict(rows=[dict(ym=m, bought_p=200000, slips=2, no_rate=1 if m == P1 else 0) for m in ms]))
put_("papers_api_lanes", "any", dict(lanes=[], apart=[]))
put_("papers_api_lanes", P1, dict(lanes=[L_("consumables", "clinic", 100000, 50000), L_("repair_maintenance", "clinic", 30000, 0), L_("repair_maintenance", "lab", 7000, 0), L_("repair_maintenance", "sanjeevni", 9000, 0), L_("stationery", "clinic", 4000, 0),
                                  L_("pathology", "lab", 1200000, 0), L_("mk_expense", "mk", 555500, 0), L_("mk_expense", "bhawna", 100, 0), L_("new_lane", "clinic", 600, 0)], apart=[dict(L_("to_sort", "clinic", 0, 8000), why="x"), dict(L_("construction", "clinic", 990000, 0), why="x")]))
put_("stationery_api_month", "any", dict(rows=[], waiting=[]))
put_("stationery_api_month", P1, dict(rows=[dict(supplier="Shop A", unit="clinic", statement=P2, paid_p=310000, basis="bill"), dict(supplier="Shop A", unit="lab", statement=P2, paid_p=20000, basis="part")], waiting=[]))
lab0, cl0 = exp(P1, "lab"), exp(P1, "clinic"); open(DOORS, "w").close(); r5 = F.read_all("walk"); B2 = dict((x["unit"], x) for x in A(CUR)["months"][1]); t5 = cl.get("/finance/group/profit?m=" + P1).get_data(as_text=True)
K = dict((x["key"], x) for x in B2["clinic"]["lines"]); KL = dict((x["key"], x) for x in B2["lab"]["lines"])
ok("W38 the doors are there: the clinic's papers, repairs, procedure room and stationery come in, paid or not, once each", r5["ok"] and not r5["failed"] and K["lanes"]["p"] == 180600 and K["procroom"]["p"] == 200000 and K["stationery"]["p"] == 314000 and B2["clinic"]["expenses_p"] == cl0 + 694600
   and B2["clinic"]["figured"] == B2["clinic"]["of"], (r5, K))
ok("W39 the lab: its repairs and its paid statements come in; the lane's bills stand inside the reagents' standard, named, never added", B2["lab"]["expenses_p"] == lab0 + 27000 and KL["lanes"]["p"] is None and "₹ 12,000" in KL["lanes"]["note"] and "inside the standard" in KL["lanes"]["note"], KL)
ok("W40 what is not the store's own page or a month's expense is never added: the doctors' papers, Sanjeevni's repairs, construction, unsorted papers", M(P1)[("clinic", "doctors_own")]["basis"] == "apart" and amt(P1, "clinic", "doctors_own") == 555600 and M(P1)[("sanjeevni", "lane_repair")]["basis"] == "apart"
   and "not sorted yet" in M(P1)[("clinic", "lane_consumables")]["note"] and "₹ 500 of it not paid yet" in M(P1)[("clinic", "lane_consumables")]["note"], M(P1).get(("clinic", "lane_consumables")))
ok("W41 a month with no papers is a real nothing: figured, 0", amt(P2, "clinic", "lane_consumables") == 0 and amt(P2, "clinic", "stationery") == 0 and ("clinic", "lanes") not in M(P2), "")
ok("W42 the page says the small print of these lines", "1 slip with a rate still to come" in t5 and "Shop A, " in t5 and "Traceback" not in t5, "")

# ---------------------------------------------------------------- F-2527: the month view's total without physiotherapy; the console's line agrees
td = F.today(); un = []
rv = MR.revenue(fc, {}, P1, td, "ended", un, None); hd = dict((x["key"], x) for x in rv["heads"])
ok("W35 the console's month view: physiotherapy shown, kept apart, not in the grand total", hd["physio"]["sub"]["total"] > 0 and "kept apart" in hd["physio"]["sub"]["label"] and rv["total"]["total"] == sum(x["sub"]["total"] for k_, x in hd.items() if k_ != "physio"), (rv["total"], un))
try:
    import owner_console as OC
    rr = MR.revenue(fc, {}, CUR, td, "running", un, None)
    ln = OC.s1272_month_line(OC.L("n", "Dec so far: clinic x"), dict(month=dict(months=[dict(state="running", ym=CUR, revenue=rr)])))
    good, why = "the parts make" not in ln["text"] and "kept apart: physiotherapy" in ln["text"], ln["text"]
except Exception as ex:
    good, why = False, repr(ex)
ok("W36 the console's own line of the month adds up with it", good, why)
end()
