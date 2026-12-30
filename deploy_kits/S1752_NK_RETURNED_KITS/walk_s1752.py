#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1752.py -- S1752_NK_RETURNED_KITS (NK Pathology, S829, 30-Dec-2026). The real pages of $FIN on COPIES of finance.db ($DB), lab.db ($LABDB) and assets.db ($ASSETS).
The papers the checks add are the walk's own, found by key. The files before the kit are the control. Prints figures and counts only, never a name."""
import os, re, sqlite3, sys, time
FIN, DB, LABDB, ASSETS, TMP = (os.environ[k] for k in ("FIN", "DB", "LABDB", "ASSETS", "TMP"))
os.makedirs(os.path.join(TMP, "home", "cache", "month"), exist_ok=True)
os.environ.update(FINANCE_DB=DB, FIN_DB=DB, LAB_DB=LABDB, LAB_HOME=os.path.join(TMP, "home"), LAB_ASSETS_DB=ASSETS, ASSETS_DB=ASSETS, FEED_LOCK=os.path.join(TMP, "lock"), LAB_MONTH_BUDGET="300")
sys.path.insert(0, FIN); os.chdir(TMP)
R, TOTAL, T0 = [], 16, [time.time()]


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
import json, subprocess
import lab_master as M, lab_masters_page as P, lab_test_costs as TC, lab_costs as LC, lab_bottles as LB
KD = os.path.dirname(os.path.abspath(__file__)); SEP = "2026-09"
P.user = lambda: me["u"]
S = lambda f: sqlite3.connect(f)                                           # noqa: E731
def ap(what): return subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(KD, "apply_s1752.py"), what], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=FIN + ":" + os.environ.get("PYTHONPATH", ""))).stdout.strip()
def costs():
    c = P.con_ro()
    try:
        L = M.master(c); return dict((t["id"], dict(t["cost"])) for t in L["tests"]), dict((t["id"], t["rate"]) for t in L["tests"]), sorted((p["name"], str(p["price"])) for p in L["packs"]), TC.bills(L["ans"])
    finally: c.close()
def read(): return F.read_all("walk", only=("lab_bills",))
def asset(*q):
    a = S(ASSETS)
    for x in q: a.execute(*x)
    a.commit(); a.close(); read(); return rows(SEP)[("lab", "reag")]


read(); r0 = dict((m, rows(m)) for m in ms); n0 = dict((m, lab(m)["net_p"]) for m in ms); c0, p0, k0, b0 = costs()
said = ap("apply"); read()
r = rows(SEP)[("lab", "reag")]
ok("W01 the kits returned are taken off September, 10,149, the bill's own total and the reason beside it", said.startswith("APPLIED 1 return, 5 tests") and r["amount_p"] == r0[SEP][("lab", "reag")]["amount_p"] - 1014900 and all(x in r["note"] for x in ("52,067", "10,149", "41,918", "returned", "2217")), (said, r["amount_p"], r["note"]))
if not hasattr(X, "returned"): end()
ok("W02 the whole reason fits on the line", r["note"].rstrip().endswith("given)"), r["note"])
D = [(m, k) for m in ms for k in set(r0[m]) | set(rows(m)) if (m, k) != (SEP, ("lab", "reag")) and [(r0[m].get(k) or {}).get(z) for z in ("amount_p", "basis", "note")] != [(rows(m).get(k) or {}).get(z) for z in ("amount_p", "basis", "note")]]
ok("W03 no other line of any month or business moves", not D, D[:5])
foot = lambda h: int(re.sub(r"[^0-9]", "", re.search(r"<tr class=to><td>Net profit</td><td class=r>(.*?)</td>", h).group(1)))            # noqa: E731
h, g = nk(SEP), gp(SEP).get_data(as_text=True)
ok("W04 both pages say it, and their net is the same, 10,149 more", "10,149" in h and "10,149" in g and "52,067" in h and lab(SEP)["net_p"] == n0[SEP] + 1014900 and abs(foot(h) - lab(SEP)["net_p"] / 100.0) <= 1.01, (foot(h), lab(SEP)["net_p"]))
ok("W05 a second run takes nothing off again", ap("apply").startswith("STOP") and read()["ok"] and rows(SEP)[("lab", "reag")]["amount_p"] == r["amount_p"] and db().execute("SELECT COUNT(*) FROM lab_expense_entry WHERE kind='return' AND gone_at IS NULL").fetchone()[0] == 1, "")
at = "2026-12-30 21:00:00"; NEW = "INSERT INTO bills (id, kind, vendor, bill_no, bill_date, bill_month, total_amount, source_stored, created_by, created_at, stamp_no, status, lane, doc_kind) VALUES (?,'Lab','GAURAV SCIENTIFIC TRADERS',?,'2026-09-29','2026-09',?,'walk.pdf','walk',?,?,'captured','lab_purchase',?)"
made = S(ASSETS).execute("SELECT COALESCE(created_at,'') FROM bills WHERE id=494").fetchone()[0]
x = asset((NEW, (900001, "CN-1", 10149, at, "W-1", "credit_note")), ("INSERT INTO credit_note (cn_bill_id, cn_created_at, against_bill_id, against_created_at, on_account, amount, by_whom, at, voided_at) VALUES (900001,?,494,?,0,10149,'walk',?,'')", (at, made, at)))
ok("W06 a credit note joined to the bill later: taken off once", x["amount_p"] == r["amount_p"] and "kits returned" not in x["note"], (x["amount_p"], x["note"]))
asset(("DELETE FROM credit_note WHERE cn_bill_id=900001",), ("DELETE FROM bills WHERE id=900001",))
x = asset(("UPDATE bills SET total_amount=41918 WHERE id=494",))
ok("W07 the bill's amount put right later: taken off once", x["amount_p"] == r["amount_p"] and "kits returned" not in x["note"], (x["amount_p"], x["note"]))
asset(("UPDATE bills SET total_amount=52067 WHERE id=494",))
x = asset((NEW, (900002, "2217", 41918, at, "W-2", "bill")))
ok("W08 a changed bill with the same number scanned later: it counts, once, and the month stays final", x["amount_p"] == r["amount_p"] and x["basis"] == "feed" and "later paper" in x["note"], (x["amount_p"], x["note"]))
x = asset(("DELETE FROM bills WHERE id=900002",)); ok("W09 back as it was", (x["amount_p"], x["note"]) == (r["amount_p"], r["note"]), x["note"])
c1, p1, k1, (best, rest, part) = costs()
ok("W10 the cost page reads the joined first pages: no bill is short of its first page", len(b0[2] or []) == 0 and part == [] and any(d["no"] == "2217" and "TROP T" in d["item"] for d in rest) and best["cpk mb"]["no"] == "2560", part)
want = {"lm:G08S02T13": 9.0, "lm:G08S01T20": 87.0, "vitamin d": 258.28, "lm:G06S01T10": 114.4, "lm:G08S02T23": 24.0}
ch = dict((i, c1[i]["now"]) for i in c1 if c1[i]["now"] != c0[i]["now"])
ok("W11 five costs change, each to its bill's figure; every other cost is as it was", ch == want and not [i for i in c1 if i not in want and c1[i] != c0[i]], ch)
ok("W12 no patient price and no package price moves", p1 == p0 and k1 == k0, "")
OLD = os.path.join(TMP, "old.db"); a, o = S(ASSETS), S(OLD); a.backup(o); o.execute("DELETE FROM bills WHERE lane='lab_purchase' AND id<>494 AND COALESCE(page_of,0)<>494"); o.commit(); o.close(); a.close()
z = TC.bills({}, OLD)[0]
ok("W13 of 2217 the returned kits set no cost, the vitamin D that stayed does", "vitamin d" in z and not [i for i in ("lm:G01S03T18", "lm:G06S02T03", "lm:G07S01T01") if i in z], list(z))
with app.test_request_context("/"):
    pg = TC.page(LC); t = pg if isinstance(pg, str) else (pg[0] if isinstance(pg, tuple) else pg); t = t if isinstance(t, str) else t.get_data(as_text=True)
ok("W14 the cost page opens with the bill beside each, and no 'scanned in part'", "Bill 2925, 30 Nov" in t and "Bills scanned in part" not in t, t[:200])
u = ap("undo"); read(); c2 = costs()[0]
ok("W15 undone: September and every cost as before", u.startswith("UNDONE 1 return, 10 cost") and rows(SEP)[("lab", "reag")]["amount_p"] == r0[SEP][("lab", "reag")]["amount_p"] and dict((i, v["now"]) for i, v in c2.items()) == dict((i, v["now"]) for i, v in c0.items()), u)
a = S(ASSETS); a.execute("UPDATE bill_items SET amount=amount*2 WHERE bill_id=514"); a.commit(); a.close(); s = ap("apply")
ok("W16 when a bill says another figure nothing at all is written", s.startswith("STOP") and db().execute("SELECT COUNT(*) FROM lab_expense_entry WHERE kind='return' AND gone_at IS NULL").fetchone()[0] == 0 and costs()[0] == c2, s)
print("%d of %d green" % (sum(R), len(R)))