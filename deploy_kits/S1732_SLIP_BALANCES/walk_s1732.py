"""walk_s1732.py -- S1732_SLIP_BALANCES (the parent, S824, 30-Dec-2026). The real modules found in $FIN mounted on a Flask app, on $DB (a COPY of
finance.db). Made-up patients (IDs 9900001..) are written onto two past days of the copy that the day check has read; every answer about those
days is compared with the answer before. Nothing is pushed (a stub), nothing outside $DB is written. Prints 'N of M green'.
The live (old) files have no slip_balance.py: every check after the first goes red -- the control."""
import datetime as dt, importlib, io, json, os, re, shutil, sqlite3, sys
FIN, DB = os.environ["FIN"], os.environ["DB"]
sys.path[:0] = [FIN, os.path.join(os.path.dirname(FIN), "shared")]
os.environ.setdefault("EVCHK_LIVE_DB", "/nonexistent/live.db")
os.environ["ONCE_DB"] = DB + ".once"
R, PUSH = [], []
def ok(n, c, why=""):
    R.append(bool(c)); print(("green " if c else "RED   ") + n + ("" if c else "  " + re.sub(r"\d{10}", "#", str(why))[:300]))
def db():
    c = sqlite3.connect(DB, timeout=30); c.row_factory = sqlite3.Row; return c
ME = {"u": "manoj"}
ROLES = {"manoj": ["checker"], "shavez": ["maker"], "reception": ["maker"], "bhawna": ["checker"]}
def req(*a, **k):
    return dict(user=ME["u"], role=ROLES[ME["u"]][0], roles=ROLES[ME["u"]]), None
AUD = []
def aud(con, table, row_id, action, before=None, after=None, who=""):
    AUD.append((table, action, who))
from flask import Flask
app = Flask("w1732"); app.secret_key = "w"
import slip_log as SL
SL.init(app, db, req, aud, "slips")
import day_check as DC, evening_check as EC, not_in_docterz as NID, clinic_money as CM, clinic_revenue as CR, month_read as MR, slip_adjust as SA, slip_correct as SC, desk_money as DM
CM._db = db
try:
    CR.init(app, db, req)
except Exception as ex:
    print("clinic_revenue mount:", ex)
cl = app.test_client()
D_ = "/finance/slips/desk/api"
try:
    import slip_balance as SB
    SB.PUSHER = lambda who, t, b, u, tag: (PUSH.append((tuple(who), t, b, u, tag)) or (1, ""))
except ImportError:
    SB = None
def at(day, hm="18:00"):
    n = dt.datetime.fromisoformat("%s %s:00" % (day, hm))
    SL._now = lambda: n
    SA._now = lambda: n
def as_(u):
    ME["u"] = u
def post(p, **b):
    r = cl.post(D_ + p, json=b); return r.status_code, (r.get_json(silent=True) or {})
def bal(p, **b):
    return post("/balance" + p, **b)
def box(q=""):
    r = cl.get(D_ + "/balance/list?q=" + q); return (r.get_json(silent=True) or {}).get("box") or {}
def one(sql, *a):
    c = db(); r = c.execute(sql, a).fetchone(); c.close(); return r
def chk(day):
    c = db(); x = DC.check_day(c, day); c.close(); return x
def shape(x):
    return (x.get("state"), sorted((c["key"], c["amount"]) for c in x.get("cards", [])), (x.get("top") or {}).get("left"), len(x.get("backdate") or []))
def match(day):
    c = db(); x = CM.match_day(c, day, dt.datetime.fromisoformat(day + " 23:50:00") + dt.timedelta(days=3)); c.close(); return x
def rev(m):
    return cl.get("/finance/clinic/revenue/api?m=" + m).get_json() or {}

# ---- two read days of the copy, a week apart at most
c = db()
days = [r[0] for r in c.execute("SELECT r.business_date FROM clinic_register_day r JOIN clinic_day_revenue v USING(business_date) ORDER BY 1 DESC LIMIT 12")]
c.close()
good = [d for d in days if chk(d).get("state") == "checked"]
D2 = next((d for d in good[:-1] if (chk(d).get('top') or {}).get('left') == 0), good[0]); D1 = good[good.index(D2) + 1]
print("the slip's day %s, the day the money comes %s" % (D1, D2))
c = db()
XR = c.execute("SELECT id FROM slip_item LIMIT 1").fetchone()
xr, pr = SL.services(c)
X = next(s for s in xr if s["price_p"] >= 30000); P = next(s for s in pr if s["price_p"] >= 100000)
c.close()
base1, base2, m1, m2 = chk(D1), chk(D2), match(D1), match(D2)
ym = D2[:7]; r0 = rev(ym)
def save(cid, items, no=None, noid=""):
    n = no or (one("SELECT MAX(slip_no) FROM slip WHERE series='xp' AND state<>'void' AND book_id=(SELECT book_id FROM slip WHERE series='xp' ORDER BY id DESC LIMIT 1)")[0] + 1)
    return post("/save", series="xp", slip_no=str(n), clinic_id=cid, day=SL._today(), today_pick=True, id_ok=True, gap_ok=True, items=items)
xit = dict(id=X["id"], k="xray", side="R" if X["side"] else "")
pit = dict(id=P["id"], k="proc", side="R" if P["side"] else "")

at(D1); as_("reception")
s, j = save("9900001", [dict(xit, balance=1)])
ok("W01 reception cannot mark a balance; nothing is saved", not j.get("ok") and "Only Dr Manoj and Shavez" in j.get("err", "") and not one("SELECT 1 FROM slip WHERE clinic_id='9900001'"), j)
as_("shavez")
s, j = save("9900001", [dict(xit, balance=1)])
sid1 = j.get("id"); b1 = SB and one("SELECT * FROM slip_balance WHERE slip_id=?", sid1 or 0)
ok("W02 Shavez saves a line to pay later: one row, waiting, the full rate owed", j.get("ok") and b1 and b1["state"] == "pending" and b1["amount_p"] == X["price_p"] and "waiting Dr Manoj's OK" in j["msg"], j)
ok("W03 his phone rings once, to manoj alone, opening the desk's box", len(PUSH) == 1 and PUSH[0][0] == ("manoj",) and PUSH[0][3].endswith("?bal=1") and "needs your OK" in PUSH[0][1], PUSH)
as_("manoj"); n0 = len(PUSH)
s, j = save("9900002", [dict(pit, disc="600", why="doctor", balance=1), dict(xit)])
sid2 = j.get("id"); b2 = SB and one("SELECT * FROM slip_balance WHERE slip_id=?", sid2 or 0)
ok("W04 his own stands at once: rate - discount, one line of two, no ring", j.get("ok") and b2 and b2["state"] == "open" and b2["amount_p"] == P["price_p"] - 60000 and b2["kind"] == "proc" and len(PUSH) == n0, (j, b2 and dict(b2)))
if not SB:
    for i in range(5, 40): ok("W%02d needs slip_balance.py" % i, False)
    print("%d of %d green" % (sum(R), len(R))); sys.exit(0)
st = (cl.get(D_ + "/state?day=" + D1).get_json() or {}).get("state") or {}
w = {e["id"]: (e.get("bal") or {}).get("w", "") for e in st.get("xp", [])}
ok("W05 the day's rows say it; the button counts 2 open, 1 needs him", "waiting OK" in w.get(sid1, "") and w.get(sid2, "").startswith("balance ₹") and st["bal"]["n"] == 2 and st["bal"]["need"] == 1, (w.get(sid1), w.get(sid2), st.get("bal")))
as_("reception")
st = (cl.get(D_ + "/state?day=" + D1).get_json() or {}).get("state") or {}
h = cl.get("/finance/slips/desk").get_data(as_text=True)
ok("W06 reception's desk: the rows' words, no button, no box, no figures", st.get("bal") is None and any((e.get("bal") or {}).get("w") for e in st.get("xp", [])) and 'id="balb"' not in h and "Parchi" in h, st.get("bal"))
codes = [cl.get(D_ + "/balance/list").status_code, cl.get(D_ + "/balance/month").status_code] + [bal("/" + k, id=1)[0] for k in ("mark", "ok", "back", "pay", "accept", "query", "answer", "undo", "forgive")]
as_("bhawna"); codes += [cl.get(D_ + "/balance/list").status_code, bal("/ok", id=b1["id"])[0]]
ok("W07 every door refuses reception and Dr Bhawna (403)", set(codes) == {403}, codes)
as_("shavez")
h = cl.get("/finance/slips/desk").get_data(as_text=True)
ok("W08 Shavez's desk carries the button and the box; his own OK is refused", 'id="balb"' in h and 'id="balp"' in h and '"bal": "staff"' in h and not bal("/ok", id=b1["id"])[1].get("ok"), "")
ok("W09 no payment before his OK", "waits for Dr Manoj" in bal("/pay", id=b1["id"], amount=100, mode="cash")[1].get("err", ""), "")
# ---- the slip's day: as if the slips were not there, for the money of these lines
as_("manoj")
c = db(); rows1 = [r for r in NID.rows(c, D1, D1) if r["slip_id"] in (sid1, sid2)]
car = {}; ms = [r for r in EC.missing_slips(c, D1, car) if r["slip_id"] in (sid1, sid2)]; sh = [x for x in EC.shape_lines(c, D1, car, {}) if x["slip_id"] in (sid1, sid2)]
eh = SB.evening_html(c, D1); c.close()
ok("W10 'Slips not in Docterz' and the evening list ask only for the line that is not a balance", [(r["slip_id"], r["kind"]) for r in rows1] == [(sid2, "xray")] and [(r["slip_id"], r["kind"]) for r in ms] == [(sid2, "xray")], (rows1, ms))
ok("W11 the evening's one grey line names both, with no button", eh.count("slip ") == 2 and "<button" not in eh, eh)
c = db(); c.execute("DELETE FROM slip_item WHERE slip_id=? AND kind='xray'", (sid2,)); c.commit(); c.close()   # the ordinary line out: only balances left
x1 = chk(D1)
ok("W12 the day check of the slip's day: the same cards, the same sum, nothing to back-date; two notes", shape(x1) == shape(base1) and sum("Balance (pay later)" in n[0] for n in x1["notes"]) == 2, (shape(base1), shape(x1)))
y = match(D1)
ok("W13 the money match of the slip's day is unchanged", (y["verdict"], y.get("p1"), len(y["flags"])) == (m1["verdict"], m1.get("p1"), len(m1["flags"])), (m1.get("p1"), y.get("p1")))
c = db(); lm = SL.match_day(c, D1); c.close()
bad = [f for f in lm["flags"] if "9900001" in f or "9900002" in f]
ok("W14 the old day list raises no 'not in Docterz' for them", not bad, bad)
# ---- OK, back, the guards
n0 = len(PUSH); s, j = bal("/ok", id=b1["id"])
ok("W15 his OK opens it and rings Shavez alone", j.get("ok") and one("SELECT state FROM slip_balance WHERE id=?", b1["id"])[0] == "open" and [p[0] for p in PUSH[n0:]] == [("shavez",)], (j, PUSH[n0:]))
ok("W16 a second mark on the same line is refused", not bal("/mark", slip_id=sid1, items=[b1["item_id"]])[1].get("ok"), "")
s, j = bal("/pay", id=b1["id"], amount=100, mode="cash")
ok("W17 no part on the slip's own day", "own day" in j.get("err", ""), j)
c = db()
try:
    SC._stop_if_tied(c, dict(c.execute("SELECT * FROM slip WHERE id=?", (sid1,)).fetchone())); g = "let through"
except SC.CorrectError as ex:
    g = ex.en
held = DM.slip_lines(c, dict(c.execute("SELECT * FROM slip WHERE id=?", (sid1,)).fetchone())); c.close()
ok("W18 Correct and Refund / Discount leave a balance line alone", "balance" in g and "balance" in held[0]["held"].lower(), (g, held))
# ---- the money comes on D2
at(D2, "10:12"); as_("shavez"); n0 = len(PUSH)
full, prt = X["price_p"] // 100, 1000 if P["price_p"] - 60000 > 100000 else (P["price_p"] - 60000) // 200
s, j = bal("/pay", id=b1["id"], amount=full, mode="upi")
s2, j2 = bal("/pay", id=b1["id"], amount=full, mode="upi")
ok("W19 Shavez takes it by UPI: paid, told to him to accept; the second tap writes nothing", j.get("ok") and not j2.get("ok") and one("SELECT COUNT(*) FROM slip_balance_pay WHERE balance_id=?", b1["id"])[0] == 1
   and one("SELECT state FROM slip_balance WHERE id=?", b1["id"])[0] == "paid" and len(PUSH) == n0 + 1 and "accept" in PUSH[-1][1], (j, j2, PUSH[n0:]))
ok("W20 more than is left is refused", "Only" in bal("/pay", id=b2["id"], amount=99999, mode="cash")[1].get("err", ""), "")
s, j = bal("/pay", id=b2["id"], amount=prt, mode="cash")
bb = one("SELECT * FROM slip_balance WHERE id=?", b2["id"])
ok("W21 a part in cash: the rest stays open", j.get("ok") and bb["state"] == "open" and bb["paid_p"] == prt * 100, (j, dict(bb)))
z = chk(D2)
ok("W22 before the register holds it: said in a note, no card", shape(z) == shape(base2) and any("does not hold it" in n[0] for n in z["notes"]), (shape(base2), shape(z)))
c = db(); c.execute("UPDATE clinic_register_day SET xray_upi_p=xray_upi_p+?, proc_cash_p=proc_cash_p+? WHERE business_date=?", (full * 100, prt * 100, D2)); c.commit(); c.close()
z = chk(D2); got = full * 100 + prt * 100
ok("W23 the register holds it: the same cards and sum as before, 'balances received' in the line", shape(z) == shape(base2) and z["top"]["bal"] == got and z["top"]["doc"] == base2["top"]["doc"]
   and "balances received %s" % DC.rs(got) in DC._s962_line(z, True) and "balances received" in DC.breakdown(z, True), (shape(base2), shape(z), z.get("top")))
y = match(D2)
ok("W24 the money match: counter and Docterz side both up by it, the same difference; named", y["p1"]["diff_p"] == m2["p1"]["diff_p"] and y["p1"]["docterz_p"] == m2["p1"]["docterz_p"] + got and y["expected_bank_p"] == m2["expected_bank_p"] + full * 100
   and sum(e["code"] == "balance_received" for e in y["explained"]) == 2, (m2["p1"], y["p1"]))
r1 = rev(ym)
ok("W25 the revenue: counted on the day it came, under its head; still owed apart", r1["total_p"] == r0["total_p"] + got and r1["xray_p"] == r0["xray_p"] + full * 100 and r1["proc_p"] == r0["proc_p"] + prt * 100 and r1["balances_p"] == got
   and r1["owed_p"] == b2["amount_p"] - prt * 100, (r0.get("total_p"), r1.get("total_p"), r1.get("owed_p")))
h = cl.get("/finance/clinic/revenue?m=" + ym).get_data(as_text=True)
ok("W26 the revenue page says so", "of which balances received" in h and ("still owed" in h or ym != CR.today().isoformat()[:7]), "")
c = db(); heads = []
un = []
try:
    v = MR.revenue(c, {}, ym, dt.date.fromisoformat(D2), {}, un, None)
except Exception as ex:
    v = ex
c.close(); hx = [k for k in ((v or {}).get("heads") if isinstance(v, dict) else []) or [] if k.get("key") == "clinic"]
ok("W27 the console's month: one line 'Balances received' in the clinic head", hx and [r["total"] for r in hx[0]["rows"] if r["label"] == "Balances received"] == [got], (type(v), str(v)[:150], un))
# ---- accept / ask / undo / forgive
p1, p2 = one("SELECT id FROM slip_balance_pay WHERE balance_id=?", b1["id"])[0], one("SELECT id FROM slip_balance_pay WHERE balance_id=?", b2["id"])[0]
as_("manoj"); n0 = len(PUSH)
c = db(); nl = SB.needs_lines(c); dl = SB.day_lines(c, D1); c.close()
ok("W28 the console's words: 2 payments to accept; the day's marks", len(nl) == 1 and nl[0].startswith("2 balance payments taken by Shavez") and dl[0].startswith("Balances marked: 2"), (nl, dl))
j = bal("/query", id=p2, text="Who paid?")[1]; as_("shavez"); q = [p for p in box().get("wait", []) if p["st"] == "queried"]; j2 = bal("/answer", id=p2, text="His son")[1]; as_("manoj")
q2 = [p for p in box()["wait"] if p["id"] == p2]
ok("W29 Ask and answer, each rings the other; the money stays counted", j.get("ok") and j2.get("ok") and len(q) == 1 and q2[0]["a"] == "His son" and [p[0][0] for p in PUSH[n0:]] == ["shavez", "manoj"], (j, j2, PUSH[n0:]))
j = bal("/accept", id=p1)[1]; as_("shavez"); j2 = bal("/undo", id=p1)[1]; j3 = bal("/undo", id=p2)[1]
bb = one("SELECT * FROM slip_balance WHERE id=?", b2["id"])
ok("W30 accepted stands; Shavez undoes his own of today that is not accepted", j.get("ok") and not j2.get("ok") and j3.get("ok") and bb["paid_p"] == 0 and bb["state"] == "open", (j, j2, j3))
ok("W31 only he forgives", bal("/forgive", id=b2["id"], reason="poor")[0] in (200, 403) and one("SELECT state FROM slip_balance WHERE id=?", b2["id"])[0] == "open", "")
bal("/pay", id=b2["id"], amount=prt, mode="cash"); as_("manoj")
s, j = bal("/forgive", id=b2["id"], reason="poor")
bb = one("SELECT * FROM slip_balance WHERE id=?", b2["id"]); aj = one("SELECT * FROM slip_adjust WHERE item_id=? AND state='approved' ORDER BY id DESC", b2["item_id"]); it = one("SELECT * FROM slip_item WHERE id=?", b2["item_id"])
ok("W32 forgiven: the rest is his approved discount beside the first one", j.get("ok") and bb["state"] == "forgiven" and bb["forgiven_p"] == b2["amount_p"] - prt * 100 and aj and aj["amount_p"] == 60000 + bb["forgiven_p"]
   and aj["checked_by"] == "manoj" and it["discount_p"] == aj["amount_p"], (j, dict(bb), aj and dict(aj)))
ok("W33 the slip's day still asks for nothing", shape(chk(D1)) == shape(base1), shape(chk(D1)))
# ---- taken off; the slip taken off; a saved line marked later; the finder; Excel
at(D2, "11:00"); as_("shavez")
s, j = save("9900003", [dict(xit)]); sid3 = j["id"]; i3 = one("SELECT id FROM slip_item WHERE slip_id=?", sid3)[0]
j = bal("/mark", slip_id=sid3, items=[i3])[1]; b3 = one("SELECT * FROM slip_balance WHERE slip_id=?", sid3)
j2 = bal("/back", id=b3["id"])[1]; j3 = bal("/mark", slip_id=sid3, items=[i3])[1]
c = db(); s3 = dict(c.execute("SELECT * FROM slip WHERE id=?", (sid3,)).fetchone()); c.close()
j4 = post("/void", id=sid3, day=D2, why="")[1]
ok("W34 a saved line marked, taken off, marked again; removing the slip takes the unpaid balance with it", j.get("ok") and j2.get("ok") and j3.get("ok") and j4.get("ok") and one("SELECT COUNT(*) FROM slip_balance WHERE slip_id=? AND state<>'back'", sid3)[0] == 0, (j, j2, j3, j4))
as_("manoj"); j = post("/void", id=sid1, day=D2, why="test")[1]
ok("W35 a slip whose balance has money on it is not removed", not j.get("ok") and "money" in j.get("err", "").lower() and one("SELECT state FROM slip WHERE id=?", sid1)[0] == "ok", j)
s, j = save("9900004", [dict(xit, balance=1)])
c = db(); c.execute("UPDATE slip SET name_seen='Zztest Kumari' WHERE clinic_id='9900004'"); c.commit(); c.close()
ok("W36 the finder: name, ID, slip number; a stranger finds nothing", len(box("zztest")["open"]) == 1 and len(box("9900004")["open"]) == 1 and len(box("nobodyhere")["open"]) == 0, "")
r = cl.get(D_ + "/balance/month?m=" + ym); wb = None
try:
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(r.data)).active
except Exception as ex:
    wb = ex
ok("W37 the month's Excel opens: a head and the month's rows", r.status_code == 200 and getattr(wb, "max_row", 0) >= 4 and wb["A1"].value == "Slip day", wb)
at(D2, "11:30"); full4 = X["price_p"] // 100; b4 = one("SELECT id FROM slip_balance WHERE slip_id=(SELECT id FROM slip WHERE clinic_id='9900004')")[0]
j = bal("/pay", id=b4, amount=full4, mode="cash")[1]
ok("W38 the full money on the slip's own day is taken; his own needs no accept", j.get("ok") and one("SELECT state FROM slip_balance_pay WHERE balance_id=?", b4)[0] == "accepted", j)
ok("W39 every write is audited", {a for _t, a, _w in AUD} >= {"slip_balance_marked", "slip_balance_ok", "slip_balance_back", "slip_balance_paid", "slip_balance_pay_accepted", "slip_balance_pay_asked", "slip_balance_pay_answered", "slip_balance_pay_undone", "slip_balance_forgiven"}, sorted({a for _t, a, _w in AUD}))
print("%d of %d green" % (sum(R), len(R)))
