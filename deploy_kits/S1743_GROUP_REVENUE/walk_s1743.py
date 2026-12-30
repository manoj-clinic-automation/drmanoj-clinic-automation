#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1743.py -- S1743_GROUP_REVENUE (the parent, S828, 30-Dec-2026). The real pages of $FIN on $DB (a COPY of finance.db); NK's month is a stand-in in its own
shapes (stublab.py), and when $REAL_LAB names lab.db the real one is read too, read-only, its day cache in $TMP. Prints 'N of M green'; the live (S1741) file: the control."""
import datetime as dt, io, json, os, re, sqlite3, sys
FIN, DB, TMP, KIT_ = os.environ["FIN"], os.environ["DB"], os.environ["TMP"], os.environ["KDIR"]
os.makedirs(TMP, exist_ok=True)
os.environ.update(FINANCE_DB=DB, FEED_LOCK=os.path.join(TMP, "lock"))
sys.path[:0] = [FIN, KIT_]
R, TOTAL = [], 28


def ok(n, c, why=""):
    R.append(bool(c)); print(("green " if c else "RED   ") + n + ("" if c else "  " + str(why)[:380]))


def end():
    while len(R) < TOTAL: ok("G%02d not reached" % (len(R) + 1), False)
    print("%d of %d green" % (sum(R), len(R))); sys.exit(0)


import expense_feed as F, group_revenue as G, clinic_revenue as CR, sanjeevni_revenue as SR, month_read as MR
if not hasattr(G, "lab_months"):
    ok("G01 the boards are there", False); end()
real = os.environ.get("REAL_LAB") or ""
if real and os.path.isfile(real):
    try:
        import lab_month as LM
        LM.J.LAB_DB, LM.J.LAB_HOME, LM.BUDGET = real, TMP, 60
        cur_, t0 = G.cur(), dt.datetime.now()
        a, h = G.lab_months([F.step(cur_, -1), cur_]), MR._nk_head(cur_)
        print("      the real lab: %s net %s, my patients %s; read in %.1f s" % (cur_, G.inr(a[cur_]["net"]), G.inr(a[cur_]["mine"]["net"]), (dt.datetime.now() - t0).total_seconds()))
        good, why = abs(a[cur_]["net"] - h["sub"]["total"]) <= 200 and sum(x["net"] for x in a[cur_]["src"]) == a[cur_]["all"]["net"] and a[cur_]["wait"] == 0, (a[cur_]["net"], h["sub"]["total"], a[cur_]["wait"])
        o = G.dth_owed(); good = good and len(o) == 2 and min(o) >= 0
    except Exception as ex:
        good, why = False, repr(ex)
    ok("G01 the REAL lab's month: this page's net is the console's own reading of it, the sources add up to the lab's total", good, why)
    for k in [k for k in sys.modules if k == "lab_month"]: del sys.modules[k]
else:
    ok("G01 (no lab.db given: the stand-in only)", True)
import stublab
ms = F.months(); CUR, P1 = ms[-1], ms[-2]
L = stublab.make(os.path.join(TMP, "lab.db"), F.today(), ms); sys.modules["lab_month"] = L
from flask import Flask
me, B = {"u": "manoj"}, "/finance/group"


def db():
    x = sqlite3.connect(DB); x.row_factory = sqlite3.Row; return x


app = Flask("fin"); G.init(app, db, lambda *a, **k: (dict(user=me["u"]), None)); cl = app.test_client()
F.read_all = lambda by="": dict(ok=True, at="x", rows=0, failed={}, secs=0)
con = db()
txt = lambda p: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<style.*?</style>|<script.*?</script>", "", cl.get(B + p).get_data(as_text=True), flags=re.S)))     # noqa: E731
snap = lambda: [(t, con.execute('SELECT COUNT(*), MAX(rowid) FROM "%s"' % t).fetchone()[:]) for t in ("expense_month", "expense_run", "sanj_rev_month", "slip_balance") if con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone()]     # noqa: E731
P = ("", "/practice", "/lab", "/profit", "/year", "/settings")
s0 = snap()
res = [cl.get(B + p) for p in P]; T = [r.get_data(as_text=True) for r in res]
ok("G02 the six boards open, each marked in the row of names, no error words", all(r.status_code == 200 for r in res) and all("class=on href='%s%s?" % (B, p) in t for p, t in zip(P, T)) and not any("Traceback" in t or "could not be read just now" in t for t in T), [r.status_code for r in res])
me["u"] = "bhawna"; k = [cl.get(B + p).status_code for p in P + ("/year.xlsx", "/api/month", "/api/profit")] + [cl.post(B + "/api/reread").status_code]; me["u"] = "shavez"; k += [cl.get(B + p).status_code for p in P + ("/year.xlsx", "/api/month")]; me["u"] = "manoj"
ok("G03 every other login is refused by every door", set(k) == {403}, k)
c_, s_, p_, q_ = CR.month(con, CUR)["tot"], SR.month_data(con, CUR), CR.month(con, P1)["tot"], SR.month_data(con, P1)
W, W1 = L.whole(None, {}, CUR), L.whole(None, {}, P1)
lab, labp, mine, minep = W["net"] * 100, W1["net"] * 100, W["mine"]["net"] * 100, W1["mine"]["net"] * 100
grp, grpp = c_["total"] + s_["profit_sales_p"] + lab, p_["total"] + q_["profit_sales_p"] + labp
i = G.inr
t0, t1, t2, t4 = txt(""), txt("/practice"), txt("/lab"), txt("/year")
ok("G04 Group revenue = the clinic + Sanjeevni's profit from sales + the lab's net, each its owner's own", "three together ₹ %s " % i(grp) in t0 and "Group revenue %s %s" % (i(grp), i(grpp)) in t0, (i(grp), t0[300:600]))
ok("G05 the sales of the three stand below, Sanjeevni at its net sale", "at its net sale %s %s" % (i(c_["total"] + s_["net_sale_p"] + lab), i(p_["total"] + q_["net_sale_p"] + labp)) in t0, "")
ok("G06 Sanjeevni's steps close: counter sales, off, net sale, purchase price, profit", s_["counter_sales_p"] - s_["returns_p"] - s_["home_proc_p"] - s_["losses_p"] - s_["net_sale_p"] in range(-3, 4) and "Net sale %s %s" % (i(s_["net_sale_p"]), i(q_["net_sale_p"])) in t0 and "Profit from sales %s" % i(s_["profit_sales_p"]) in t0, s_)
m_ = dict((k_, sum(c_["modes"][z][k_] for z in c_["modes"])) for k_ in CR.MODES)
import sanjeevni_cash as SC
d_ = next((x for x in SC.month_rows(con) if x["ym"] == CUR), None)
ok("G07 cash and bank are the clinic page's own and the drawer's own", "Clinic — Docterz %s %s %s" % (i(m_["cash"]), i(m_["online"]), i(c_["total"])) in t0 and (d_ is None or "after returns %s %s" % (i(d_["cash_p"]), i(d_["upi_p"])) in t0), d_ and (i(d_["cash_p"]), i(d_["upi_p"])))
ok("G08 the lab's line: work net of collection charges, DTH's share and sugar, its net revenue", "%d patients %s %s %s" % (W["lab"]["bills"], i(W["cash"] * 100), i(W["upi"] * 100), i(W["lab_after"] * 100)) in t0 and "Net revenue of the lab %s %s" % (i(lab), i(labp)) in t0, "")
ph = CR.physio(con, CUR)
ok("G09 physiotherapy, balances owed, the lab's dues and DTH's are shown apart, never in the total", ("days ₹ %s" % i(ph["total"]) in t0 or not ph) and "Clinic balances still owed ₹" in t0 and "due on this month's bills ₹ %s" % i(W["lab"]["du"] * 100) in t0 and "our share ₹ 43,650" in t0 and "older years ₹ 73,080" in t0, "")
ch = 100.0 * (grp - grpp) / grpp
ok("G10 the change against the month before", ("%s%.1f %%" % ("+" if ch >= 0 else "−", abs(ch))) in t0 and G.pct(90, 100) == "<b class=dn>−10.0 %</b>" and G.pct(5, 0) == "—" == G.pct(None, 4), ch)
pr, prp = c_["total"] + s_["profit_sales_p"] + mine, p_["total"] + q_["profit_sales_p"] + minep
ok("G11 My practice = the clinic + Sanjeevni's profit + the lab's net on HIS patients alone", "My practice, %s ₹ %s " % (G.fname(CUR), i(pr)) in t1 and "+ my lab patients %s %s" % (i(pr), i(prp)) in t1 and "lab whole %s %s" % (i(grp), i(grpp)) in t1, i(pr))
n, dn = c_["morning"] + c_["evening"], CR.month(con, CUR)["days_in"]
ok("G12 a clinic day's worth, a patient's worth, how many went to the lab", (not dn or "per clinic day %s " % i(pr / float(dn)) in t1) and (not n or "Per clinic patient %s " % i(pr / float(n)) in t1) and (not n or "%d of %d" % (W["mine"]["bills"], n) in t1), "")
fy = G.fy_months(CUR)[1]
X = [(CR.month(con, z)["tot"]["total"], SR.month_data(con, z), L.whole(None, {}, z)) for z in fy]
sp = sum(a + b["profit_sales_p"] + e["mine"]["net"] * 100 for a, b, e in X); sg = sum(a + b["profit_sales_p"] + e["net"] * 100 for a, b, e in X)
ok("G13 My practice's year: every month since April, the year so far, the monthly average", "Year so far %s" % i(sum(a for a, _b, _e in X)) in t1 and " %s Monthly average" % i(sp) in t1 and " %s " % i(sp / float(len(fy))) in t1, i(sp))
ok("G14 The year: six columns that add up; the average is the year by its months", "Year so far %s %s %s %s %s %s" % tuple(i(v) for v in (sum(a for a, _b, _e in X), sum(b["net_sale_p"] for _a, b, _e in X), sum(b["profit_sales_p"] for _a, b, _e in X), sum(e["net"] * 100 for _a, _b, e in X), sg, sum(a + b["net_sale_p"] + e["net"] * 100 for a, b, e in X))) in t4
   and i(sg / float(len(fy))) in t4 and T[4].count("<a href='%s?m=" % B) >= len(fy), i(sg))
wh = L.whole; L.whole = lambda c, D, m: dict(wh(c, D, m), net=wh(c, D, m)["net"] * (50 if m == CUR else 1)); t5 = txt("/year"); L.whole = wh
ok("G15 the best month is a month that has ended", ("Best month:" in t4) == (len(fy) > 1) and "Best month: %s," % G.fname(CUR) not in t5, "")
ok("G16 the lab board: his patients beside the whole lab, his share", "My patients, net to the lab ₹ %s " % i(mine) in t2 and "%d %% of the lab's net revenue" % G.part(mine, lab) in t2 and "Whole lab, net revenue ₹ %s " % i(lab) in t2 and "2 named doctors, 17 others" in t2, "")
g_, ch_ = (W["cash"] + W["upi"]) * 100, W["chg"]["cen"] * 100; gm = (W["mine"]["ca"] + W["mine"]["u"]) * 100
ok("G17 the collection basis: receipts, less the centres, plus DTH's share and sugar", "%s %s the lab's receipts" % (i(g_), i(gm)) in t2 and "Net after the centres %s %s" % (i(g_ - ch_), i(gm)) in t2 and "Net collection, %s %s %s" % (G.fname(CUR), i(g_ - ch_ + (W["dth_net"] + W["sugar_net"]) * 100), i(gm)) in t2, "")
ok("G18 where the work came from: every source, him first, the lab's total", t2.index("Dr Manoj — my patients") < t2.index("Dr A ") and "Lab total %d" % W["lab"]["bills"] in t2 and "Dr Manoj Kumar Agarwal" not in t2, "")
ok("G19 the lab's monthly averages, collection charges and DTH's share among them", "Collection charges %s " % i(sum(e["chg"]["cen"] for _a, _b, e in X) * 100 / float(len(fy))) in t2 and "DTH, our share %s " % i(sum(e["dth_net"] for _a, _b, e in X) * 100 / float(len(fy))) in t2, "")
ok("G20 Net profit is as S1741 made it, the pages of each owner linked below it", "4 · The three together" in T[3] and "Open the detail" in T[3] and "data-reread" in T[3] and "/finance/lab/tests/expenses" in T[3], "")
w0 = txt("?m=" + ms[0]); a1 = cl.get(B + "/api/month?m=2031-01").get_json(); w3 = txt("/practice?m=" + ms[0])
ok("G21 April 2026 has no month before it; a month to come is the running one", "‹ " not in w0.split("Print")[0].split("Settings")[1] and "Group revenue" in w0 and a1["m"] == CUR and a1["group_p"] == grp and "Year so far" in w3, a1)
L.fail = True; f0, f1, f2, f4 = txt(""), txt("/practice"), cl.get(B + "/lab"), txt("/year"); j = cl.get(B + "/api/month").get_json(); L.fail = False
ok("G22 the lab cannot be read: said, and no total is made without it", "NK Pathology not read" in f0 and "three together not read" in f0 and j["group_p"] is None and j["clinic_p"] == c_["total"] and f2.status_code == 503 and "Year so far" in f4 and "year so far not read" in f4 and "My practice, %s not read" % G.fname(CUR) in f1, f0[300:700])
keep, SR.month_data = SR.month_data, lambda con_, m: (_ for _ in ()).throw(RuntimeError("x")); f0 = txt(""); j = cl.get(B + "/api/month").get_json(); SR.month_data = keep
ok("G23 Sanjeevni cannot be read: the same", "Sanjeevni Medicos not read" in f0 and j["group_p"] is None and j["lab_net_p"] == lab, "")
L.missing = {L.span(CUR)[0]}; f0 = txt(""); f2 = txt("/lab"); L.missing = {L.span(ms[0])[0], L.span(ms[1])[0]}; f3, f4 = txt("/year"), txt("/practice"); L.missing = set()
ok("G24 days NK has not finished reading are said on every page that shows their month", "NK is still reading 1 day (%s)" % G.fname(CUR) in f0 and "NK is still reading 1 day" in f2 and all("NK is still reading 2 days (%s, %s)" % (G.fname(ms[0]), G.fname(ms[1])) in z for z in (f3, f4)) and "still reading" not in txt(""), "")
from openpyxl import load_workbook
x = cl.get(B + "/year.xlsx"); ws = load_workbook(io.BytesIO(x.data)).active; V = [[c.value for c in r] for r in ws.iter_rows()]
ok("G25 the year's Excel: a line a month, the year, the average; rupees", x.status_code == 200 and len(V) == len(fy) + 3 and V[-2][0] == "Year so far" and V[-2][V[0].index("Group revenue ₹")] == int(round(sg / 100.0)) and V[-2][V[0].index("My practice ₹")] == int(round(sp / 100.0)), V[-2])
ok("G26 the settings board says what each figure is and carries Re-read", "What each figure is" in T[5] and "data-reread" in T[5] and "Construction payments" in T[5], "")
ok("G27 opening the boards writes nothing", snap() == s0, (snap(), s0))
bad = [p for p, t in zip(P, T) if re.search(r">None<|\bnan\b|&amp;amp;|%\(|%s|%d", t)]
ok("G28 no stray code on any board; every one fits a phone (the side column folds, the small columns leave)", not bad and "@media (max-width:900px){.two{grid-template-columns:minmax(0,1fr)}" in T[0] and ".t .w,.wo,.sh u{display:none}" in T[0], bad)
end()
