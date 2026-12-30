#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1745.py -- S1745_ONE_EXPENSE_FIGURE (the parent, S828, 30-Dec-2026). The real X-ray page, month view and Group board of $FIN on $DB (a COPY of finance.db
that already holds expense_month). The live files: the control. No network; nothing live is written."""
import json, os, re, sqlite3, sys
FIN, DB, TMP, HTML = os.environ["FIN"], os.environ["DB"], os.environ["TMP"], os.environ["HTML"]
os.makedirs(TMP, exist_ok=True); os.environ.update(FINANCE_DB=DB); sys.path.insert(0, FIN); os.chdir(TMP)
R, TOTAL = [], 14


def ok(n, c, why=""):
    R.append(bool(c)); print(("green " if c else "RED   ") + n + ("" if c else "  " + str(why)[:360]))


from flask import Flask
import expense_feed as F, group_revenue as G, month_read as MR, clinic_lists as CL, xray_film as XF, xray_place as X
me = {"u": "manoj"}


def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c


app = Flask("fin"); XF.init(app, db, lambda *a, **k: (dict(user=me["u"], roles=["checker"]), None)); cl = app.test_client()
con, today = db(), F.today()
ms, CUR = F.months(), F.months()[-1]
T = dict((m, F.month_rows(con, m)) for m in ms)
xr = lambda m: [r for (u, h), r in T[m].items() if u == "clinic" and h.startswith("xray_")]                                               # noqa: E731
tot = lambda m: sum(r["amount_p"] or 0 for r in xr(m))                                                                                    # noqa: E731
ok("W01 the table holds the X-ray's rows of every month since April, the films' figure in each", all(any(r["head"] == "xray_films" and r["amount_p"] is not None for r in xr(m)) for m in ms), ms)
b = [cl.get(X.BASE + q) for q in ("", "?tab=costs")]; H = [r.get_data(as_text=True) for r in b]
ok("W02 both boards of the X-ray page open", all(r.status_code == 200 for r in b) and not any("Traceback" in h for h in H), [r.status_code for r in b])
cm = [json.loads((re.search(r"id='xp-cm'>(.*?)</script>", h, re.S) or [0, "{}"])[1].replace("<\\/", "</")) for h in H]
t = cm[1].get("t") or {}
ok("W03 Income & costs carries the table's films, papers, AMC and batteries for every month", set(t) == set(ms) and all(abs(sum(t[m].values()) * 100 - sum(T[m][("clinic", h)]["amount_p"] for h in ("xray_films", "xray_papers", "xray_machines", "xray_batteries"))) < 1 for m in ms), t)
ok("W04 Today carries the running month's", set(cm[0].get("t") or {}) == {CUR} and (cm[0]["t"][CUR] == t.get(CUR)), cm[0].get("t"))
ok("W05 the running month says when the bills were read, the others do not", any("as Net profit has them, read on" in n for n in cm[1]["m"][CUR]["notes"]) and not any("as Net profit has them" in n for m in ms[:-1] for n in cm[1]["m"][m]["notes"]), cm[1]["m"][CUR]["notes"])
ok("W06 his own lines are as they were (staff, electricity, fund, tax ...)", all([x[0] for x in cm[1]["m"][m]["v"] + cm[1]["m"][m]["f"] if str(x[1]).startswith("bill:")] == ["X-ray films", "Papers marked for X-ray", "AMC and service", "Batteries"] for m in ms) and "Net after all costs" in H[0], "")
ok("W07 both boards ask the one reader, which falls back when the Scan App does not answer", all(h.count("XC.feed('") == 1 and "function feed(u)" in h and "@FEED@" not in h for h in H), "")
me["u"] = "shavez"; s = [cl.get(X.BASE + q).status_code for q in ("", "?tab=costs")]; me["u"] = "manoj"
ok("W08 nobody else opens it", s == [403, 403], s)
V = dict((m, MR.xray(con, {}, m, today, "ended" if m != CUR else "running", [], None)) for m in ms)
ok("W09 the month view: expenses = the table's X-ray rows, every month; revenue less expenses follows", all(V[m].get("table") and V[m]["expense_p"] == tot(m) and sum(f["amount_p"] for f in V[m]["fixed"]) == tot(m) and V[m]["margin_p"] == V[m]["revenue_p"] - tot(m) for m in ms), [(m, V[m]["expense_p"], tot(m)) for m in ms])
g = lambda m: next(x for x in G.lines("clinic", T[m]) if x["key"] == "xray")                                                              # noqa: E731
ok("W10 the same figure as the X-ray line of Net profit, to the paisa; a cost with no figure yet is named", all(g(m)["p"] == V[m]["expense_p"] and any("No figure yet for" in n for n in V[m]["notes"]) == any(r["amount_p"] is None for r in xr(m)) for m in ms), "")
h = open(HTML, encoding="utf-8").read()
ok("W11 the month page: films used are information, their worth said and not added; the expenses named as on Net profit", "', not added'" in h and "Expenses, as on Net profit" in h and "x.table?'<td class=\"amt\"></td>':amtTD(f.amount_p)" in h, "")
class Z(dict): pass
d = dict(upto="2026-04-10", days=1); day = con.execute("SELECT MAX(business_date) FROM v_day_cash WHERE unit='medical' AND substr(business_date,1,7)='2026-04' AND revenue_p>0").fetchone()[0]
f = getattr(G, "drawer_to", None)
ok("W12 the Group board says when the shop's cash runs past Marg's last sale day, and only then", f and "run to %s; the sales to 10 Apr" % G.dm(day) in f(con, "2026-04", d) and f(con, "2026-04", dict(upto=day)) == "" and f(con, "2031-01", d) == "", day)
con.execute("ALTER TABLE expense_month RENAME TO em_away"); con.commit()
cm2 = json.loads(re.search(r"id='xp-cm'>(.*?)</script>", cl.get(X.BASE + "?tab=costs").get_data(as_text=True), re.S)[1].replace("<\\/", "</"))
v2 = MR.xray(con, {}, CUR, today, "running", [], None); con.execute("ALTER TABLE em_away RENAME TO expense_month"); con.commit()
ok("W13 without the table both pages are as they were before", hasattr(X, "_s1745_bills") and cm2.get("t") == {} and "table" not in v2 and cm2["m"].keys() == cm[1]["m"].keys(), "")
con.execute("UPDATE expense_month SET amount_p=NULL WHERE ym=? AND head='xray_films'", (ms[0],)); con.commit()
v3 = MR.xray(con, {}, ms[0], today, "ended", [], None); t3 = getattr(X, "_s1745_bills", lambda *a: ({ms[0]: 1}, ""))(con, ms)[0]
ok("W14 a month whose films are not read is never shown as nothing spent: it is read the old way", "table" not in v3 and ms[0] not in t3 and ms[1] in t3, "")
print("%d of %d green" % (sum(R), len(R)))
