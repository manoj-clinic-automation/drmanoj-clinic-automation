#!/usr/bin/env python3
"""walk_s1358.py -- S1358_OWN_ENTRY_MONEY_PAIR's walk, on a made-up database (names, IDs and amounts invented at run time).
    python3 walk_s1358.py <dir holding the finance modules> <a database with the live schema, no rows needed>   -> 'RESULT S1358 n/24'.
CONTROL: the same walk on today's files goes red."""
import os, re, sqlite3, shutil, sys, tempfile
D, SCHEMA = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1358_"); DB = os.path.join(TMP, "finance.db")
os.environ.update(FINANCE_DB=DB, SLIP_NOW="2027-03-10T12:00:00", TZ="Asia/Kolkata")
for k in ("S1321_OFF", "S1332_OFF", "S1353_OFF"):
    os.environ[k] = os.path.join(TMP, k.lower())
os.environ["CONSOLE_ATT_DIR"] = TMP
sys.path = [D] + [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]
sys.dont_write_bytecode = True
RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + re.sub(r"\s+", " ", str(why))[:260]))
def t(n, f):
    try:
        r = f(); ok(n, r[0] if isinstance(r, tuple) else r, r[1] if isinstance(r, tuple) else "")
    except Exception as ex:                              # noqa: BLE001
        ok(n, False, "%s: %s" % (type(ex).__name__, ex))
s = sqlite3.connect("file:%s?mode=ro" % SCHEMA, uri=True); c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
for (q,) in s.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY type='table' DESC"):
    try:
        c.execute(q)
    except sqlite3.Error:
        pass
c.commit(); s.close()
import datetime as dt
from flask import Flask, g, jsonify
import clinic_money as CM, slip_log as SL, slip_adjust as SA
USER = {"u": "manoj"}; ROLES = {"shavez": ["maker", "checker"], "manoj": ["checker", "maker"]}; AUD = []
def db():
    if getattr(g, "_c", None) is None:
        g._c = sqlite3.connect(DB, timeout=20); g._c.row_factory = sqlite3.Row
    return g._c
def require(*roles, unit="slips"):
    u = USER["u"]
    if not set(ROLES.get(u, [])).intersection(roles):
        return None, (jsonify(ok=False), 403)
    return {"user": u, "role": "doctor" if u == "manoj" else "staff", "roles": ROLES[u]}, None
def audit(con, table, row_id, action, before=None, after=None, who=""):
    AUD.append((table, action, who))
app = Flask("w1358"); app.secret_key = os.urandom(8)
SL.init(app, db, require, audit)
CM.init(app, db, require, audit)
cl = app.test_client()
NOW = dt.datetime(2027, 3, 10, 12, 0); CM._now = lambda: NOW
CM._ensure(c)
BASE = 700000; cid = lambda i: str(BASE + 1111 * i)
BANK = {}
CM._bank = lambda con, d, now=None: (({"state": "applied"}, [dict(txn_time="1%d:05:00" % i, amount_p=a, rrn="W13580%d" % i, mode="UPI") for i, a in enumerate(BANK[d])])
                                     if d in BANK else ({"state": "waiting"}, []))
REG = [r[1] for r in c.execute("PRAGMA table_info(clinic_register_day)")]
def ins(table, **kw):
    info = list(c.execute("PRAGMA table_info(%s)" % table))
    for r in info:
        if r[3] and r[4] is None and not r[5] and r[1] not in kw:
            kw[r[1]] = 0 if "INT" in (r[2] or "").upper() else ""
    c.execute("INSERT INTO %s (%s) VALUES (%s)" % (table, ",".join(kw), ",".join("?" * len(kw))), list(kw.values()))
def day(d, bank, lines, cash, upi):
    """lines: (who, section, rupees, mode); cash / upi: the counter sheet's own totals."""
    BANK[d] = [a * 100 for a in bank]
    for n, (who, sec, rs, mode) in enumerate(lines, 1):
        ins("clinic_day_line", business_date=d, section=sec, sn=n, patient="Walk %s" % who, clinic_id=cid(who), amount_p=rs * 100, mode=mode)
    ins("clinic_register_day", business_date=d, cons_cash_p=cash * 100, cons_upi_p=upi * 100)
    c.commit()
ON, CA = "Online Payment", "Cash"
codes = lambda m, k: [x["code"] for x in m[k]]
bankflags = lambda m: [f for f in m["flags"] if f["code"] in ("not_in_bank", "bank_extra")]
day("2027-03-01", [1000], [(1, "consult", 500, ON), (2, "consult", 500, ON), (3, "consult", 600, CA)], 700, 900)
t("M1 two online entries of Rs 500 = one Rs 1,000 UPI: paired, nothing flagged", lambda: (lambda m: (not bankflags(m) and "sum_pair" in codes(m, "explained"), m["flags"]))(CM.match_day(c, "2027-03-01")))
day("2027-03-02", [500, 100], [(1, "consult", 600, ON)], 10, 590)
t("M2 one online entry = two bank payments", lambda: (lambda m: (not bankflags(m) and codes(m, "explained").count("sum_pair") == 1, m["flags"]))(CM.match_day(c, "2027-03-02")))
day("2027-03-03", [1100, 1300], [(1, "consult", 600, ON), (2, "consult", 600, ON), (3, "xray", 700, ON), (2, "xray", 500, ON)], 10, 2390)
t("M3 the same patient's entries are put together first", lambda: (lambda m: (not bankflags(m) and any(e["text"].count("ID " + cid(2)) == 2 for e in m["explained"] if e["code"] == "sum_pair"), [e["code"] for e in m["explained"]]))(CM.match_day(c, "2027-03-03")))
day("2027-03-04", [1100], [(1, "consult", 600, ON), (1, "xray", 500, CA), (2, "consult", 600, CA)], 700, 1000)
t("M4 his second entry written as cash, paid in the same UPI: the wrong mode is named", lambda: (lambda m: (not bankflags(m) and any("that mode is wrong" in e["text"] for e in m["explained"]), m["flags"]))(CM.match_day(c, "2027-03-04")))
day("2027-03-05", [600], [(1, "consult", 600, ON), (2, "consult", 500, ON)], 500, 600)
t("M5 the counter's UPI is exactly the bank's: the left-over online entry is a wrong mode, not missing money", lambda: (lambda m: (not bankflags(m) and "mode_differs" in codes(m, "explained"), m["flags"]))(CM.match_day(c, "2027-03-05")))
day("2027-03-06", [], [(1, "consult", 500, ON), (2, "consult", 500, ON), (3, "consult", 600, CA)], 1100, 500)
t("M6 only as far as the counter sheet's difference goes: one is a mode, the other stays flagged to him",
  lambda: (lambda m, f: (len(f) == 1 and f[0]["code"] == "not_in_bank" and f[0]["owner"] and codes(m, "explained").count("mode_differs") == 1, f))(*(lambda m: (m, bankflags(m)))(CM.match_day(c, "2027-03-06"))))
day("2027-02-26", [400], [(1, "consult", 600, ON), (2, "consult", 400, ON)], 0, 1000)
t("M7 money that never landed is still flagged to him", lambda: (lambda f: ([(x["code"], x["owner"]) for x in f] == [("not_in_bank", True)], f))(bankflags(CM.match_day(c, "2027-02-26"))))
day("2027-02-25", [600, 3210], [(1, "consult", 600, ON)], 0, 600)
ins("sale_bill", unit="medical", business_date="2027-02-25", bill_no="W0001", net_p=321000, cash_p=321000, is_credit_note=0); c.commit()
t("M8 money no clinic bill explains reaches him, with the pharmacy bill of exactly that amount named",
  lambda: (lambda f: (len(f) == 1 and f[0]["owner"] and "W0001" in f[0]["text"], f))(bankflags(CM.match_day(c, "2027-02-25"))))
day("2027-02-24", [600, 1580], [(1, "consult", 600, ON)], 0, 600)
ins("owner_day_entry", unit="medical", business_date="2027-02-24", kind="other_account", amount_p=158000, entered_by="manoj", entered_at="2027-02-25"); c.commit()
t("M9 what he already wrote on the pharmacy's day is not asked again", lambda: (lambda m: (not bankflags(m) and "pharmacy_upi" in codes(m, "explained"), m["flags"]))(CM.match_day(c, "2027-02-24")))
day("2027-03-09", [], [(1, "consult", 600, ON)], 0, 600)
t("M10 yesterday's payment still on its way is a note, not a flag", lambda: (lambda m: (not bankflags(m) and any("not in the bank yet" in n for n in m["notes"]), m["flags"]))(CM.match_day(c, "2027-03-09")))
# ---- the flags that are kept
for d, key, st, rb in (("2027-03-01", "not_in_bank:%s:50000" % cid(1), "open", ""), ("2027-03-01", "not_in_bank:%s:50000" % cid(2), "reconciled", "manoj")):
    ins("clinic_money_flag", business_date=d, key=key, code="not_in_bank", amount_p=50000, text="x", owner=1, status=st, reconciled_by=rb)
c.commit()
def sync():
    r = CM.money_sync(c, 14, today="2027-03-10", now=NOW)
    st = {(x["business_date"], x["status"], x["reconciled_by"]) for x in c.execute("SELECT * FROM clinic_money_flag WHERE business_date='2027-03-01'")}
    nf = c.execute("SELECT COUNT(*) FROM clinic_money_flag WHERE code='not_filled'").fetchone()[0]
    q = {(x["business_date"], x["code"]) for x in CM.owner_queue(c)}
    return (("2027-03-01", "cleared", "the data") in st and ("2027-03-01", "reconciled", "manoj") in st and nf == 0
            and q == {("2027-03-06", "not_in_bank"), ("2027-02-26", "not_in_bank"), ("2027-02-25", "bank_extra")}), (r, st, nf, q)
t("M11 the daily read: an answered flag clears by itself, his own word stays, the true ones reach him, no sheet flag is made", sync)
USER["u"] = "manoj"
def page():
    h = cl.get("/finance/clinic/money").get_data(as_text=True)
    return ("value='settled — mode was cash'" in h and "Settled — pharmacy bill W0001" in h and h.count("name='quick'") >= 9), h[-600:]
t("M12 his page: one tap settles -- the mode, or the pharmacy bill", page)
def tap():
    fid = c.execute("SELECT id FROM clinic_money_flag WHERE business_date='2027-02-26' AND status='open'").fetchone()[0]
    h = cl.post("/finance/clinic/money", data=dict(act="reconcile", flag=fid, quick="settled — mode was cash")).get_data(as_text=True)
    r = c.execute("SELECT status, reconciled_by, owner_note FROM clinic_money_flag WHERE id=?", (fid,)).fetchone()
    h2 = cl.get("/finance/clinic/money").get_data(as_text=True)
    return (tuple(r) == ("reconciled", "manoj", "settled — mode was cash") and "Reconciled — settled" in h and "26-Feb" not in h2.split("channels that")[0]), tuple(r)
t("M13 the tap is kept with his words and stays settled when the day is read again", tap)
# ---------------------------------------------------------------- his own entries
SL.ensure(c); SA.ensure(c); T = "2027-03-10"
def slip(no, series="xp", price=50000):
    sid = c.execute("INSERT INTO slip (series, slip_no, day, clinic_id, name_seen, state, logged_by, logged_at) VALUES (?,?,?,?,?,'ok','shavez',?)",
                    (series, no, T, cid(no % 50), "", T + " 10:00:00")).lastrowid
    iid = c.execute("INSERT INTO slip_item (slip_id, kind, name, side, price_p, sort) VALUES (?,'xray','Knee','',?,0)", (sid, price)).lastrowid if series == "xp" else None
    c.commit(); return sid, iid
st = lambda i: tuple(c.execute("SELECT state, made_by, checked_by FROM slip_adjust WHERE id=?", (i,)).fetchone())
def a1():
    sid, iid = slip(9001); AUD.clear(); i = SA.add_discount(c, "manoj", sid, iid, 10000, False, "doctor")
    i2 = SA.add_discount(c, "manoj", *slip(9002), None, True, "staff")
    return st(i) == ("approved", "manoj", "manoj") and st(i2) == ("approved", "manoj", "manoj"), (st(i), st(i2))
t("A1 his discount and his Free are approved as he writes them", a1)
def a1b():
    AUD.clear(); SA.ensure(c); sid, iid = slip(9010); SA._audit = audit; SA.add_discount(c, "manoj", sid, iid, 10000, False, "doctor")
    return any(a[1] == "slip_adjust_own_entry" and a[2] == "manoj" for a in AUD), AUD
t("A2 the approval is in the audit", a1b)
def a3():
    sid, _ = slip(9003); i = SA.add_cancel(c, "manoj", sid, "", "returned", tender="cash")
    return st(i)[0] == "approved" and c.execute("SELECT state FROM slip WHERE id=?", (sid,)).fetchone()[0] == "cancelled", st(i)
t("A3 his radd is approved and takes the slip out at once", a3)
def a4():
    sid, iid = slip(9004); i = SA.add_from_log(c, "manoj", sid, iid, 5000, "doctor"); c.commit()
    s2, _ = slip(9005, "opd"); j = SA.add_opd_discount(c, "manoj", s2, 10000, 60000)
    return st(i)[0] == "approved" and st(j)[0] == "approved", (st(i), st(j))
t("A4 typed at logging, or on a consultation: the same", a4)
def a5():
    sid, iid = slip(9006); i = SA.add_discount(c, "shavez", sid, iid, 10000, False, "doctor"); bad = ""
    try:
        SA.decide(c, "shavez", i, True)
    except SA.AdjustError as ex:
        bad = str(ex)
    return st(i) == ("pending", "shavez", "") and "Apni likhi" in bad and SA.decide(c, "manoj", i, True) == "approved", (st(i), bad)
t("A5 staff's entries wait as before, nobody else approves his own", a5)
def a6():
    import desk_money as DM
    DM.PUSHER = lambda *a: (1, "")
    s1, i1 = slip(9007); r = DM.write(c, "manoj", s1, str(i1), "discount", 400)
    s2, i2 = slip(9008); r2 = DM.write(c, "shavez", s2, str(i2), "discount", 400)
    return r["state"] == "approved" and r2["state"] == "pending", (r["state"], r2["state"])
t("A6 the parchi desk still works for him at any amount, and Shavez's limit stands", a6)
def a7():
    for who in ("manoj", "shavez"):
        sid, iid = slip(9020 if who == "manoj" else 9021)
        c.execute("INSERT INTO slip_adjust (slip_id, item_id, kind, amount_p, reason, day, made_by, made_at) VALUES (?,?,'discount',10000,'doctor',?,?,?)", (sid, iid, T, who, T + " 09:00:00"))
    c.commit(); n = SA.settle_owner_waiting(c); p = SA.pending(c)
    return len(n) == 1 and st(n[0]) == ("approved", "manoj", "manoj") and p and all(x["made_by"] != "manoj" for x in p) and SA.settle_owner_waiting(c) == [], (n, len(p))
t("A7 his entries waiting from before are settled once; the list never shows his own", a7)
def a8():
    sid, iid = slip(9030); USER["u"] = "manoj"
    a = cl.post("/finance/slips/adjust", data=dict(slip_id=sid, item_id=iid, amount=100, reason="doctor")).headers["Location"]
    sid, iid = slip(9031); USER["u"] = "shavez"
    b = cl.post("/finance/slips/adjust", data=dict(slip_id=sid, item_id=iid, amount=100, reason="doctor")).headers["Location"]; USER["u"] = "manoj"
    return "approved" in a and "manzoori" in b, (a, b)
t("A8 the words: approved for him, 'manzoori ke liye' for staff", a8)
# ---------------------------------------------------------------- Dr Bhawna's alert times
def b1():
    import bhawna_home as BH
    a2 = Flask("w1358b"); BH.init(a2, lambda: None, lambda *a, **k: ({"user": "bhawna"}, None), lambda: {"user": "bhawna", "role": ""})
    h = a2.test_client().get("/finance/mine").get_data(as_text=True)
    return "dm(x.at)" in h and "function dm(v)" in h and r"/^(\d{4})-(\d\d)-(\d\d)" in h and "String(x.at)" not in h, len(h)
t("B1 her alerts' time goes through dm(): 14-Dec 20:20", b1)
t("B2 the three files name S1358", lambda: all("S1358" in open(os.path.join(D, f), encoding="utf-8").read() for f in ("clinic_money.py", "slip_adjust.py", "bhawna_home.py")))
print("RESULT S1358 %d/%d" % (sum(RES), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
