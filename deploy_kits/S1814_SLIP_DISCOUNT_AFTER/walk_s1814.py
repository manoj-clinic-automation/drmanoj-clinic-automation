"""walk_s1814.py -- S1814_SLIP_DISCOUNT_AFTER (the parent, S831, 2-Jan-2027). The real modules found in $FIN mounted on a Flask app, on $DB (a COPY of
finance.db). Made-up patients (IDs 9900001..) are written onto two past days of the copy the day check has read. Nothing is pushed (a stub), nothing
outside $DB is written. Prints 'N of M green'. The live (old) files have no slip_discount.py: almost every check goes red -- the control."""
import datetime as dt, json, os, re, sqlite3, sys
FIN, DB = os.environ["FIN"], os.environ["DB"]
sys.path[:0] = [FIN, os.path.join(os.path.dirname(FIN), "shared")]
os.environ.setdefault("EVCHK_LIVE_DB", "/nonexistent/live.db")
os.environ["ONCE_DB"] = DB + ".once"
R, PUSH, AUD = [], [], []
def ok(n, c, why=""):
    R.append(bool(c)); print(("green " if c else "RED   ") + n + ("" if c else "  " + re.sub(r"\d{10}", "#", str(why))[:300]))
def db():
    c = sqlite3.connect(DB, timeout=30); c.row_factory = sqlite3.Row; return c
ME = {"u": "manoj"}
ROLES = {"manoj": ["checker"], "shavez": ["maker"], "reception": ["maker"], "bhawna": ["checker"]}
def req(*a, **k):
    return dict(user=ME["u"], role=ROLES[ME["u"]][0], roles=ROLES[ME["u"]]), None
def aud(con, table, row_id, action, before=None, after=None, who=""):
    AUD.append((table, action, who))
from flask import Flask
app = Flask("w1814"); app.secret_key = "w"
import slip_log as SL
SL.init(app, db, req, aud, "slips")
import day_check as DC, slip_adjust as SA, desk_money as DM, slip_balance as SB
push = lambda who, t, b, u, tag: (PUSH.append((tuple(who), t, b, u, tag)) or (1, ""))
SB.PUSHER = DM.PUSHER = push
try:
    import slip_discount as SD
    SD.PUSHER = push
except ImportError:
    SD = None
cl = app.test_client()
D_ = "/finance/slips/desk/api"
def at(day, hm="18:00"):
    n = dt.datetime.fromisoformat("%s %s:00" % (day, hm)); SL._now = lambda: n; SA._now = lambda: n
def as_(u):
    ME["u"] = u
def post(p, **b):
    r = cl.post(D_ + p, json=b); return r.status_code, (r.get_json(silent=True) or {})
def dis(p, **b):
    return post("/discount" + p, **b)
def one(sql, *a):
    c = db(); r = c.execute(sql, a).fetchone(); c.close(); return r
def state(day):
    return (cl.get(D_ + "/state?day=" + day).get_json() or {}).get("state") or {}
def row(day, sid, k="xp"):
    return next((e for e in state(day).get(k, []) if e["id"] == sid), {})
def chk(day):
    c = db(); x = DC.check_day(c, day); c.close(); return x
def adj(sid):
    c = db(); r = [dict(x) for x in c.execute("SELECT * FROM slip_adjust WHERE slip_id=? ORDER BY id", (sid,))]; c.close(); return r
c = db()
c.execute("UPDATE slip_adjust SET state='approved' WHERE state='pending'")          # what waits on the live desk is not this walk's (the copy only)
c.execute("DELETE FROM setting WHERE key IN ('slips.own_limit','slips.own_logins')"); c.commit()
days = [r[0] for r in c.execute("SELECT r.business_date FROM clinic_register_day r JOIN clinic_day_revenue v USING(business_date) ORDER BY 1 DESC LIMIT 12")]
xr, pr = SL.services(c)
X = next(s for s in xr if s["price_p"] >= 30000); P = next(s for s in pr if s["price_p"] >= 100000)
c.close()
good = [d for d in days if chk(d).get("state") == "checked"]
D2, D1 = good[0], good[1]
def nxt(series):
    return one("SELECT MAX(slip_no) FROM slip WHERE series=? AND state<>'void' AND book_id=(SELECT book_id FROM slip WHERE series=? ORDER BY id DESC LIMIT 1)", series, series)[0] + 1
def save(cid, items=None, series="xp"):
    b = dict(series=series, slip_no=str(nxt(series)), clinic_id=cid, day=SL._today(), today_pick=True, id_ok=True, gap_ok=True)
    if items is not None:
        b["items"] = items
    return post("/save", **b)[1]
xit, pit = dict(id=X["id"], k="xray", side="R" if X["side"] else ""), dict(id=P["id"], k="proc", side="R" if P["side"] else "")
def item(sid, kind):
    r = one("SELECT id FROM slip_item WHERE slip_id=? AND kind=?", sid, kind); return r and r[0]
def it_(day, sid, iid):
    return next((i for i in row(day, sid).get("items", []) if i["i"] == iid), {})

at(D1); as_("shavez")
s1 = save("9900001", [xit, pit]).get("id"); s2 = save("9900002", [xit]).get("id"); o1 = save("9900001", series="opd").get("id")
ok("W00 three made-up slips saved with no discount", s1 and s2 and o1 and not adj(s1), (s1, s2, o1))
x1, p1, x2 = item(s1, "xray"), item(s1, "proc"), item(s2, "xray")
n0 = len(PUSH)
s, j = dis("/add", slip_id=s1, line=str(x1), amount="50")
a = adj(s1)
ok("W01 Shavez's 50 on the saved X-ray: within his own limit, approved at once", j.get("ok") and [(r["state"], r["amount_p"], r["made_by"], r["checked_by"]) for r in a] == [("approved", 5000, "shavez", "shavez")] and "manzoor" in j["msg"] and "Docterz" in j["msg"], (j, a))
ok("W02 the owner alone is told of it, once", len(PUSH) == n0 + 1 and PUSH[-1][0] == ("manoj",) and "own limit" in PUSH[-1][1] and PUSH[-1][3] == "/finance/slips/discounts", PUSH[n0:])
if not SD:
    for i in range(3, 40): ok("W%02d needs slip_discount.py" % i, False)
    print("%d of %d green" % (sum(R), len(R))); sys.exit(0)
i1 = it_(D1, s1, x1)
ok("W03 the row: the discount, the total lowered; he may still change it today", i1["d"] == 5000 and i1["ds"] == "approved" and i1["dm"] == 1 and row(D1, s1)["total"] == X["price_p"] + P["price_p"] - 5000, i1)
ok("W04 exactly his limit (100) is his own; nothing waits", dis("/add", slip_id=s1, line=str(x1), amount="100")[1].get("ok") and adj(s1)[-1]["state"] == "approved" and state(D1)["dsc"]["n"] == 0, adj(s1))
n0 = len(PUSH); s, j = dis("/add", slip_id=s1, line=str(x1), amount="101"); a = adj(s1)
ok("W05 one rupee above: it waits, his phone opens the desk; one live row a line", j.get("ok") and [r["state"] for r in a] == ["replaced", "replaced", "pending"] and PUSH[-1][0] == ("manoj",) and PUSH[-1][3].endswith("?disc=1") and "needs your OK" in PUSH[-1][1] and "manzoori" in j["msg"], (j, PUSH[n0:]))
st = state(D1)
ok("W06 Shavez sees his own waiting, may take it off; no OK for him", st["dsc"]["n"] == 1 and st["dsc"]["rows"][0]["off"] is True and not dis("/ok", id=a[-1]["id"])[1].get("ok") and adj(s1)[-1]["state"] == "pending" and it_(D1, s1, x1)["ds"] == "pending", st["dsc"])
as_("reception")
ok("W07 reception: every door refuses (403), no box, the row still says it waits", {dis("/" + k, slip_id=s1, line=str(x1), amount=10, id=a[-1]["id"])[0] for k in ("add", "remove", "off", "ok", "refuse")} == {403}
   and state(D1).get("dsc") is None and it_(D1, s1, x1)["ds"] == "pending" and it_(D1, s1, x1)["dm"] == 0 and 'id="dscnote"' not in cl.get("/finance/slips/desk").get_data(as_text=True), "")
as_("bhawna")
ok("W08 Dr Bhawna: refused too", dis("/ok", id=a[-1]["id"])[0] == 403)
as_("manoj")
h = cl.get("/finance/slips/desk").get_data(as_text=True); st = state(D1)
ok("W09 his desk carries the box and one that needs him, with rate, discount and what is left", 'id="dscnote"' in h and '"disc": "owner"' in h and st["dsc"]["n"] == 1 and (st["dsc"]["rows"][0]["rate"], st["dsc"]["rows"][0]["amt"], st["dsc"]["rows"][0]["left"]) == (X["price_p"] // 100, 101, X["price_p"] // 100 - 101), st["dsc"])
c = db(); ok("W10 the console's own count sees the same row", [r["id"] for r in SA.pending(c)] == [a[-1]["id"]]); c.close()
n0 = len(PUSH); s, j = dis("/ok", id=a[-1]["id"])
ok("W11 his OK: approved by him, Shavez's phone rings", j.get("ok") and (adj(s1)[-1]["state"], adj(s1)[-1]["checked_by"]) == ("approved", "manoj") and [p[0] for p in PUSH[n0:]] == [("shavez",)] and state(D1)["dsc"]["n"] == 0, (j, PUSH[n0:]))
ok("W12 a second OK says it is settled", "settled" in dis("/ok", id=a[-1]["id"])[1].get("err", ""))
as_("shavez")
ok("W13 one the owner approved is not Shavez's to change or take off", it_(D1, s1, x1)["dm"] == 0 and not dis("/add", slip_id=s1, line=str(x1), amount=50)[1].get("ok") and not dis("/remove", slip_id=s1, line=str(x1))[1].get("ok") and adj(s1)[-1]["state"] == "approved")
# ---- refused
ok("W14 a procedure: 500 is his own, 700 waits", dis("/add", slip_id=s1, line=str(p1), amount="500")[1].get("ok") and adj(s1)[-1]["state"] == "approved" and dis("/add", slip_id=s1, line=str(p1), amount="700")[1].get("ok") and adj(s1)[-1]["state"] == "pending", adj(s1))
aid = adj(s1)[-1]["id"]
as_("manoj"); n0 = len(PUSH); s, j = dis("/refuse", id=aid, text="full rate please")
ip = it_(D1, s1, p1)
ok("W15 refused: the row says so, the full rate stands, Shavez is told with his word", j.get("ok") and ip["ds"] == "rejected" and ip["d"] == 0 and ip["da"] == 70000 and row(D1, s1)["total"] == X["price_p"] + P["price_p"] - 10100 and PUSH[-1][0] == ("shavez",) and "full rate please" in PUSH[-1][2], (j, ip))
c = db(); ln = {x["key"]: x for x in DM.slip_lines(c, dict(c.execute("SELECT * FROM slip WHERE id=?", (s1,)).fetchone()))}; c.close()
ok("W16 the refund box reads the full rate on that line", ln[str(p1)]["paid_p"] == P["price_p"] and not ln[str(p1)]["held"], ln)
n0 = len(PUSH); s, j = dis("/add", slip_id=s1, line=str(p1), amount="800")
ok("W17 his own, any amount: stands at once, no ring; the refused row is history", j.get("ok") and adj(s1)[-1]["state"] == "approved" and len(PUSH) == n0 and not [r for r in adj(s1) if r["state"] == "rejected"] and "Docterz too" in j["msg"], (j, adj(s1)))
pc = [l for sl in DC._parchi(db(), D1) if sl["id"] == s1 for l in sl["items"]]
ok("W18 the day check expects rate minus discount on both lines", sorted(l["expect_p"] for l in pc) == sorted([X["price_p"] - 10100, P["price_p"] - 80000]), [l["expect_p"] for l in pc])
s, j = dis("/add", slip_id=s1, line=str(p1), amount="600")
ok("W19 he changes his own; one live row a line", j.get("ok") and one("SELECT COUNT(*) FROM slip_adjust WHERE item_id=? AND state='approved'", p1)[0] == 1 and one("SELECT discount_p FROM slip_item WHERE id=?", p1)[0] == 60000)
s, j = dis("/remove", slip_id=s1, line=str(p1))
ok("W20 he takes it off: the full rate", j.get("ok") and one("SELECT discount_p FROM slip_item WHERE id=?", p1)[0] == 0 and not one("SELECT 1 FROM slip_adjust WHERE item_id=? AND state IN ('pending','approved')", p1))
# ---- OPD
as_("shavez"); s, j = dis("/add", slip_id=o1, line="opd", amount="300"); e = row(D1, o1, "opd")
ok("W21 an OPD slip: 300 on the consultation is his own, the row says it", j.get("ok") and adj(o1)[-1]["state"] == "approved" and adj(o1)[-1]["item_id"] is None and e["ds"] == "approved" and e["da"] == 30000 and e["dm"] == 1, (j, e))
s, j = dis("/remove", slip_id=o1, line="opd")
ok("W22 a mistake of today: he takes his own back", j.get("ok") and adj(o1)[-1]["state"] == "replaced" and not row(D1, o1, "opd").get("ds"), j)
s, j = dis("/add", slip_id=o1, line="opd", amount="400"); w4 = adj(o1)[-1]["state"]; s, j2 = dis("/off", id=adj(o1)[-1]["id"])
ok("W23 400 waits; taken off from the waiting list", j.get("ok") and w4 == "pending" and j2.get("ok") and adj(o1)[-1]["state"] == "replaced", (j, w4, j2))
as_("manoj"); s, j = dis("/add", slip_id=o1, line="opd", amount="400")
ok("W24 his own 400 on the consultation stands at once", j.get("ok") and adj(o1)[-1]["state"] == "approved")
# ---- the refusals
bad = [dis("/add", slip_id=s2, line=str(x2), amount=v)[1] for v in ("", "0", "-5", "abc", str(X["price_p"] // 100 + 1), "99999999")]
ok("W25 no amount, zero, letters, more than the rate: refused, nothing written", not any(b.get("ok") for b in bad) and not adj(s2), bad)
ok("W26 a line of another slip, an OPD line on an X-ray slip, no such slip: refused", not any(dis("/add", slip_id=a_, line=b_, amount=10)[1].get("ok") for a_, b_ in ((s2, str(x1)), (s2, "opd"), (o1, str(x1)), (99999999, "opd"), (s2, "1 OR 1"))) and not adj(s2))
s, j = dis("/add", slip_id=s2, line=str(x2), amount=str(X["price_p"] // 100))
ok("W27 the whole rate is 'free', as at the saving", j.get("ok") and adj(s2)[-1]["kind"] == "free" and row(D1, s2)["total"] == 0, adj(s2))
dis("/remove", slip_id=s2, line=str(x2))
s, j = post("/balance/mark", slip_id=s2, items=[x2])
ok("W28 a line marked pay later: refused, and said", j.get("ok") and "pay later" in dis("/add", slip_id=s2, line=str(x2), amount=50)[1].get("err", ""), j)
s3 = save("9900003", [xit]).get("id"); x3 = item(s3, "xray")
s, j = post("/money/write", slip_id=s3, line=str(x3), act="refund", amount="100")
ok("W29 a line with cash given back: refused; its row says cash back", j.get("ok") and not dis("/add", slip_id=s3, line=str(x3), amount=50)[1].get("ok") and not dis("/remove", slip_id=s3, line=str(x3))[1].get("ok") and row(D1, s3)["items"][0]["ds"] == "cash", j)
s4 = save("9900004", [xit]).get("id"); x4 = item(s4, "xray")
post("/money/write", slip_id=s4, line="all", act="refund", amount="")
ok("W30 a refunded slip: refused", not dis("/add", slip_id=s4, line=str(x4), amount=50)[1].get("ok"))
# ---- beside the box at the top, and a discount typed while saving
as_("shavez"); s5 = save("9900005", [xit]).get("id"); x5 = item(s5, "xray")
s, j = post("/money/write", slip_id=s5, line=str(x5), act="discount", amount="50"); s, j2 = post("/money/write", slip_id=s2, line=str(x2), act="discount", amount="50")
ok("W31 Refund / Discount at the top is as it was: 50 is his own; a pay-later line refused", j.get("state") == "approved" and not j2.get("ok"), (j, j2))
as_("reception"); s7 = save("9900007", [dict(xit, disc="40", why="poor")]).get("id"); a7 = adj(s7)[-1] if s7 else {}
as_("shavez"); s, j = dis("/ok", id=a7.get("id"))
ok("W32 a discount reception typed while saving waits; Shavez gives no OK through these doors", a7.get("state") == "pending" and not j.get("ok") and "Sir" in j.get("err", "") and adj(s7)[-1]["state"] == "pending", (a7, j))
as_("manoj"); ok("W33 it is in his box and his OK settles it", any(r["id"] == a7.get("id") for r in state(D1)["dsc"]["rows"]) and dis("/ok", id=a7.get("id"))[1].get("ok") and adj(s7)[-1]["state"] == "approved")
# ---- an earlier day
as_("shavez"); s8 = save("9900008", [xit]).get("id"); x8 = item(s8, "xray"); dis("/add", slip_id=s8, line=str(x8), amount="60")
at(D2)
ok("W34 the next day Shavez's own of yesterday is the owner's to change", not dis("/add", slip_id=s8, line=str(x8), amount="70")[1].get("ok") and not dis("/remove", slip_id=s8, line=str(x8))[1].get("ok") and adj(s8)[-1]["amount_p"] == 6000)
as_("manoj"); s, j = dis("/add", slip_id=s1, line=str(p1), amount="100")
ok("W35 the next day, money not in Docterz: written, and nothing said of Docterz", j.get("ok") and "Docterz" not in j["msg"], j)
c = db(); src = dict(c.execute("SELECT * FROM clinic_day_line WHERE business_date=? AND section='xray' LIMIT 1", (D1,)).fetchone())
src.update(clinic_id="9900005", amount_p=X["price_p"], sn=990005, patient="Walk"); src.pop("id", None)
c.execute("UPDATE slip_adjust SET state='replaced' WHERE slip_id=?", (s5,)); c.execute("UPDATE slip_item SET discount_p=0 WHERE slip_id=?", (s5,))
c.execute("INSERT INTO clinic_day_line (%s) VALUES (%s)" % (",".join(src), ",".join("?" * len(src))), list(src.values())); c.commit(); c.close()
s, j = dis("/add", slip_id=s5, line=str(x5), amount="100")
ok("W36 the next day, Docterz has the full money: refused, sent to Refund", not j.get("ok") and "Refund" in j.get("err", "") and not [r for r in adj(s5) if r["state"] in ("pending", "approved")], j)
at((dt.date.fromisoformat(D1) + dt.timedelta(days=SL.LATE_DAYS + 1)).isoformat())
ok("W37 older than the desk's days: refused", "older" in dis("/add", slip_id=s1, line=str(p1), amount="100")[1].get("err", ""))
ok("W38 every write is in the audit", {"slip_discount", "slip_discount_opd", "slip_discount_off", "slip_adjust_own_ok", "slip_adjust_approved", "slip_adjust_rejected"} <= {x[1] for x in AUD}, {x[1] for x in AUD})
at(D1); h = cl.get("/finance/slips/desk").get_data(as_text=True)
ok("W39 the desk's other boxes stand: Refund / Discount, Balances", 'id="s998b"' in h and 'id="balb"' in h)
print("%d of %d green" % (sum(R), len(R)))
