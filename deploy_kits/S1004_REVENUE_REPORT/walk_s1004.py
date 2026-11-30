#!/usr/bin/env python3
"""walk_s1004.py -- S1004_REVENUE_REPORT's walk on MADE-UP data. Nothing real is read or written.
    python3 walk_s1004.py <finance_code_dir>
The code dir is copied to a temp folder and imported from there (never from the kit folder). The control: the same walk on
the live FROM files must go RED (no revenue_report, the month page counting cash refunds as discounts, F-1814 / F-1816 open)."""
import os
import shutil
import sqlite3
import sys
import tempfile

SRC = os.path.abspath(sys.argv[1])
T = tempfile.mkdtemp(prefix="w1004.")
CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*"))
DB = os.path.join(T, "finance.db")
os.environ["SLIP_NOW"] = "2026-11-28T12:30:00"
os.environ["FINANCE_DB"] = DB
os.environ.pop("REVREP_EVENING", None)
sys.path.insert(0, CODE)
P = F = 0
OUT = []


def chk(name, ok, why=""):
    global P, F
    if ok:
        P += 1
        OUT.append("PASS  " + name)
    else:
        F += 1
        OUT.append("FAIL  " + name + (("  -- " + str(why)[:300]) if why else ""))


def done():
    print("\n".join(OUT))
    print("WALK S1004: %d PASS, %d FAIL" % (P, F))
    shutil.rmtree(T, ignore_errors=True)
    sys.exit(0)


def _hook(_t, v, _tb):                                     # a crash is a FAIL line, never a silent stop
    chk("W99 the walk ran to its end", False, repr(v))
    done()


sys.excepthook = _hook

try:
    from flask import Flask, g
    import slip_log as SL
    import slip_adjust as SA
    import desk_money as DM
    import day_check as DC
except Exception as ex:                                     # noqa: BLE001
    chk("W0 the modules import", False, ex)
    done()
try:
    import revenue_report as RV
    chk("W0 revenue_report imports", True)
except Exception as ex:                                     # noqa: BLE001
    RV = None
    chk("W0 revenue_report imports", False, ex)
    done()

con0 = sqlite3.connect(DB)
con0.executescript("""
CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT);
CREATE TABLE clinic_day_line (business_date TEXT NOT NULL, section TEXT NOT NULL, sn INTEGER NOT NULL, patient TEXT NOT NULL DEFAULT '',
  clinic_id TEXT NOT NULL DEFAULT '', amount_p INTEGER NOT NULL DEFAULT 0, mode TEXT NOT NULL DEFAULT '', gateway_ref TEXT NOT NULL DEFAULT '',
  shift TEXT NOT NULL DEFAULT '', PRIMARY KEY (business_date, section, sn));
CREATE TABLE audit (id INTEGER PRIMARY KEY, tbl TEXT, row_id INTEGER, action TEXT, before TEXT, after TEXT, who TEXT);
""")
con0.commit()
con0.close()


def db():
    c = getattr(g, "_c", None)
    if c is None:
        c = sqlite3.connect(DB)
        c.row_factory = sqlite3.Row
        g._c = c
    return c


USER = {"u": None}
ROLES = {"shavez": ["maker", "checker"], "bhati": ["maker"], "manoj": ["checker"]}


def require(*roles, unit="slips"):
    from flask import jsonify
    u = USER["u"]
    if not u or not set(ROLES.get(u, [])).intersection(roles):
        return None, (jsonify(ok=False, error="not_permitted"), 403)
    return {"user": u, "role": "staff", "roles": ROLES[u]}, None


def audit(con, table, row_id, action, before=None, after=None, who=""):
    con.execute("INSERT INTO audit (tbl, row_id, action, before, after, who) VALUES (?,?,?,?,?,?)",
                (table, row_id, action, before, after, who))


app = Flask("w1004")
app.secret_key = os.urandom(16)
SL.init(app, db, require, audit)
cl = app.test_client()
chk("W1 the revenue page is mounted by slip_adjust", any(r.rule == "/finance/slips/revenue" for r in app.url_map.iter_rules()))

PUSHES = []
DM.PUSHER = lambda who, title, body, url, tag: (1, "")
RV.PUSHER = lambda who, title, body, url, tag: (PUSHES.append((list(who), title, body, url, tag)) or (1, ""))

c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row
SL.ensure(c)
SA.ensure(c)
TODAY, EARLY, MONTH = "2026-11-28", "2026-11-26", "2026-11-05"
BASE = 7 * 10 ** 5                                         # made-up clinic IDs, made at run time (no ID-shaped literal here)
NO = {"opd": 19300, "xp": 1300}


def cid(i):
    return str(BASE + 1111 * i)


def slip(series, i, day=TODAY, items=(), paid=""):
    NO[series] += 1
    cur = c.execute("INSERT INTO slip (series, slip_no, day, clinic_id, state, paid_mode, logged_by, logged_at) VALUES (?,?,?,?,?,?,?,?)",
                    (series, NO[series], day, cid(i), "ok", paid, "shavez", day + " 10:00:00"))
    sid = cur.lastrowid
    for k, (kind, nm, p) in enumerate(items):
        c.execute("INSERT INTO slip_item (slip_id, kind, name, side, price_p, sort) VALUES (?,?,?,?,?,?)", (sid, kind, nm, "", p, k))
    if series == "opd":
        n = c.execute("SELECT COUNT(*) FROM clinic_day_line WHERE business_date=? AND section='consult'", (day,)).fetchone()[0]
        c.execute("INSERT INTO clinic_day_line (business_date, section, sn, clinic_id, amount_p, mode) VALUES (?,?,?,?,?,?)",
                  (day, "consult", n + 1, cid(i), 50000, "UPI" if paid == "upi" else "Cash"))
    c.commit()
    return sid


def item(sid):
    return c.execute("SELECT id FROM slip_item WHERE slip_id=? ORDER BY sort LIMIT 1", (sid,)).fetchone()[0]


def adj(sid):
    return c.execute("SELECT id FROM slip_adjust WHERE slip_id=? AND state<>'replaced' ORDER BY id DESC LIMIT 1", (sid,)).fetchone()[0]


A = slip("opd", 1)
B = slip("opd", 2, paid="upi")
C = slip("xp", 3, items=[("xray", "Knee AP", 40000)])
D = slip("xp", 4, items=[("proc", "Plaster", 200000)])
E = slip("xp", 5, items=[("proc", "Slab", 150000)])
Fs = slip("opd", 6)
G = slip("xp", 7, items=[("xray", "Wrist AP", 30000)])
H = slip("opd", 8)
J = slip("xp", 9, items=[("proc", "Dressing big", 100000)])
I = slip("opd", 10, day=EARLY)
L = slip("opd", 11, day=EARLY)
M = slip("xp", 12, day=MONTH, items=[("xray", "Ankle AP", 40000)])
K = slip("opd", 13, day=EARLY)
N = slip("opd", 14)                                         # a free concession in Docterz: billed at nothing
c.execute("DELETE FROM clinic_day_line WHERE business_date=? AND clinic_id=?", (TODAY, cid(14)))
c.execute("INSERT INTO clinic_day_line (business_date, section, sn, clinic_id, amount_p, mode) VALUES (?,?,?,?,?,?)",
          (TODAY, "concession", 1, cid(14), 0, ""))
c.commit()
Q = slip("xp", 15, items=[("xray", "Hip AP", 40000)])        # a chhoot, then radd money never taken: no money, no discount
R = slip("opd", 16)                                         # Docterz lowered by the chhoot: the gross fee is still billed
c.execute("UPDATE clinic_day_line SET amount_p=40000 WHERE business_date=? AND clinic_id=?", (TODAY, cid(16)))
S = slip("opd", 17)                                         # Docterz only a concession, but cash given back: billed at the fee
c.execute("DELETE FROM clinic_day_line WHERE business_date=? AND clinic_id=?", (TODAY, cid(17)))
c.execute("INSERT INTO clinic_day_line (business_date, section, sn, clinic_id, amount_p, mode) VALUES (?,?,?,?,?,?)",
          (TODAY, "concession", 2, cid(17), 0, ""))
c.commit()

r_a = DM.write(c, "shavez", A, "opd", "discount", 300)
r_b = DM.write(c, "shavez", B, "opd", "refund", 200)
r_c = DM.write(c, "shavez", C, str(item(C)), "discount", 100)
r_d = DM.write(c, "shavez", D, str(item(D)), "discount", 800)
r_e = DM.write(c, "shavez", E, str(item(E)), "discount", 500)
r_f = DM.write(c, "shavez", Fs, "all", "refund", 500)
SA.add_cancel(c, "shavez", G, cid(7), "never_taken")
SA.own_ok(c, "shavez", adj(G))
r_h = DM.write(c, "bhati", H, "opd", "discount", 100)
r_j = DM.write(c, "shavez", J, str(item(J)), "discount", 600)
r_i = DM.write(c, "shavez", I, "opd", "refund", 150)
r_l = DM.write(c, "shavez", L, "all", "refund", 500)
DM.write(c, "shavez", Q, str(item(Q)), "discount", 100)
SA.add_cancel(c, "shavez", Q, cid(15), "never_taken")
SA.own_ok(c, "shavez", adj(Q))
r_r = DM.write(c, "shavez", R, "opd", "discount", 100)
r_s = DM.write(c, "shavez", S, "opd", "refund", 200)
SA.add_discount(c, "shavez", M, item(M), 20000, False, "other", "walk")
SA.own_ok(c, "shavez", adj(M))
c.commit()
SA.decide(c, "manoj", adj(D), True, "ok")
SA.decide(c, "shavez", adj(H), False, "na")
c.commit()
chk("W2 the made-up desk entries took their states", (r_a["state"], r_d["state"], r_j["state"], r_h["state"], r_f["kind"], r_b["kind"])
    == ("approved", "pending", "pending", "pending", "refund_whole", "refund_part"),
    (r_a["state"], r_d["state"], r_j["state"], r_h["state"], r_f["kind"], r_b["kind"]))

# ---- F-1816: the desk's words after a refund
chk("W3 F-1816 a part refund: 'Docterz mein kuch badalna nahi'", "Docterz mein kuch badalna nahi" in r_b["words"] and "theek kare" not in r_b["words"], r_b["words"])
chk("W4 F-1816 a whole refund of today's slip: reception radd in Docterz", "Docterz mein radd kare" in r_f["words"], r_f["words"])
chk("W5 F-1816 a whole refund of an earlier day's slip asks nothing of Docterz", "kuch badalna nahi" in r_l["words"] and "radd kare" not in r_l["words"], r_l["words"])
chk("W6 F-1816 a discount still asks the chhoot in Docterz", "Docterz mein bhi chhoot lagaiye" in r_a["words"], r_a["words"])

# ---- F-1814
DM.write(c, "shavez", K, "opd", "refund", 100)
try:
    SA.add_opd_discount(c, "manoj", K, 20000, 50000)
    chk("W7 F-1814 add_opd_discount refuses over a live cash refund", False, "it wrote")
except SA.AdjustError as ex:
    chk("W7 F-1814 add_opd_discount refuses over a live cash refund", "cash wapas" in str(ex), ex)
live_k = c.execute("SELECT COUNT(*) FROM slip_adjust WHERE slip_id=? AND refund_t='cash' AND state='approved'", (K,)).fetchone()[0]
chk("W8 F-1814 the cash refund on that slip is untouched", live_k == 1, live_k)
try:
    x = SA.add_opd_discount(c, "manoj", A, 25000, 50000)
    chk("W9 add_opd_discount still replaces a plain OPD discount", c.execute("SELECT state FROM slip_adjust WHERE id=?", (adj(A),)).fetchone()[0] == "pending"
        and c.execute("SELECT COUNT(*) FROM slip_adjust WHERE slip_id=? AND state='replaced'", (A,)).fetchone()[0] == 1)
    c.execute("DELETE FROM slip_adjust WHERE id=?", (x,))   # the walk puts A back as the desk wrote it
    c.execute("UPDATE slip_adjust SET state='approved' WHERE slip_id=? AND state='replaced'", (A,))
    c.commit()
except Exception as ex:                                     # noqa: BLE001
    chk("W9 add_opd_discount still replaces a plain OPD discount", False, ex)
K_REF = 10000                                               # K's refund lands today too

# ---- the day's report (the numbers)
r = RV.day_report(c, TODAY)
chk("W10 billed: every slip at its rate; radd never-taken out; radd returned in; a free concession at nothing", r["billed_p"] == 790000 and r["n_slips"] == 10,
    (r["billed_p"], r["n_slips"]))
chk("W11 discounts: 6, Rs 2,400 (the cash parts, the rejected one and the never-taken slip's not counted)", (r["n_disc"], r["disc_p"]) == (6, 240000),
    (r["n_disc"], r["disc_p"]))
chk("W12 refunds: 6 on the day the cash went back, Rs 1,650 (whole, part, earlier slips)", (r["n_ref"], r["ref_p"]) == (6, 165000),
    (r["n_ref"], r["ref_p"]))
chk("W13 revenue = billed - discounts - refunds", r["revenue_p"] == 790000 - 240000 - 165000, r["revenue_p"])
chk("W13b the slip Docterz lowered is billed at the gross fee, its chhoot counted once", any(x["slip_no"] == c.execute("SELECT slip_no FROM slip WHERE id=?", (R,)).fetchone()[0] and x["amount_p"] == 10000 for x in r["lines"]))
chk("W13c the never-taken slip with a chhoot: no line", all(x["slip_no"] != c.execute("SELECT slip_no FROM slip WHERE id=?", (Q,)).fetchone()[0] for x in r["lines"]))
chk("W14 by person: Shavez Rs 4,050 (12) and you Rs 0; Bhati's rejected one not counted",
    r["by"].get("Shavez") == (405000, 12) and r["by"].get("you") == (0, 0) and "Bhati" not in r["by"], r["by"])
chk("W15 month so far: discounts Rs 2,600 (7), refunds Rs 1,650 (6)",
    (r["m_disc_p"], r["m_n_disc"], r["m_ref_p"], r["m_n_ref"]) == (260000, 7, 165000, 6), (r["m_disc_p"], r["m_n_disc"], r["m_ref_p"], r["m_n_ref"]))
chk("W16 one waiting, one rejected", (r["waiting"], r["rejected"]) == (1, 1), (r["waiting"], r["rejected"]))
by_no = {x["slip_no"]: x for x in r["lines"]}
sn = lambda sid: c.execute("SELECT slip_no FROM slip WHERE id=?", (sid,)).fetchone()[0]
chk("W17 Shavez within his limit: 'himself'", by_no[sn(A)]["approved"] == "himself" and by_no[sn(E)]["approved"] == "himself", by_no[sn(A)])
chk("W18 above it, approved by the owner: 'by you 12:30', marked", by_no[sn(D)]["approved"] == "by you 12:30" and by_no[sn(D)]["cls"] == "byyou",
    by_no[sn(D)])
chk("W19 above it, not yet decided: 'waiting for you'", by_no[sn(J)]["approved"] == "waiting for you", by_no[sn(J)])
chk("W20 rejected: dimmed, named, not counted", by_no[sn(H)]["cls"] == "dim" and not by_no[sn(H)]["counted"] and "Shavez" in by_no[sn(H)]["approved"],
    by_no[sn(H)])
chk("W21 the part refund of a UPI payment: 'Refund (part) · cash (paid UPI)'", by_no[sn(B)]["kind"] == "Refund (part) · cash (paid UPI)",
    by_no[sn(B)]["kind"])
chk("W22 the whole refund: 'Refund · cash', head Consultation", (by_no[sn(Fs)]["kind"], by_no[sn(Fs)]["head"]) == ("Refund · cash", "Consultation"),
    (by_no[sn(Fs)]["kind"], by_no[sn(Fs)]["head"]))
chk("W23 a refund of an earlier day's slip names that day", by_no[sn(I)]["kind"].endswith("slip of 26-Nov"), by_no[sn(I)]["kind"])
chk("W24 heads: X-ray, Procedure, Consultation", (by_no[sn(C)]["head"], by_no[sn(D)]["head"], by_no[sn(A)]["head"]) == ("X-ray", "Procedure", "Consultation"))
chk("W25 the never-taken radd is no line and no money", sn(G) not in by_no)
# a patient on a fee that is not the usual one, the chhoot also put in Docterz: the gross is Docterz + the chhoot
V = slip("opd", 18)
c.execute("UPDATE clinic_day_line SET amount_p=20000 WHERE business_date=? AND clinic_id=?", (TODAY, cid(18)))
c.commit()
DM.write(c, "shavez", V, "opd", "discount", 100)
_s = dict(c.execute("SELECT * FROM slip WHERE id=?", (V,)).fetchone())
_lv = DM._live_rows(c, V)
chk("W25b a non-usual fee lowered in Docterz: billed at Docterz + the chhoot", RV._opd_gross(c, _s, _lv, DM.slip_lines(c, _s, _lv)) == 30000)
c.execute("UPDATE clinic_day_line SET amount_p=50000 WHERE business_date=? AND clinic_id=?", (TODAY, cid(18)))
_lv = DM._live_rows(c, V)
chk("W25c the usual fee not lowered in Docterz: billed at the fee", RV._opd_gross(c, _s, _lv, DM.slip_lines(c, _s, _lv)) == 50000)
c.execute("UPDATE slip_adjust SET state='replaced' WHERE slip_id=?", (V,))
c.execute("UPDATE slip SET state='void' WHERE id=?", (V,))
c.commit()
q = RV.day_report(c, "2026-11-20")
chk("W26 a day with nothing: all zero, no line", (q["billed_p"], q["disc_p"], q["ref_p"], len(q["lines"])) == (0, 0, 0, 0))

# ---- the page
USER["u"] = "manoj"
h = cl.get("/finance/slips/revenue?d=" + TODAY)
t = h.get_data(as_text=True)
chk("W27 the page answers him", h.status_code == 200 and "Billed (slips)" in t, h.status_code)
for k, want in (("W28 billed", "₹7,900"), ("W29 discounts", "Discounts (6)</td><td class=\"n\">− ₹2,400"),
                ("W30 refunds", "Refunds (6)</td><td class=\"n\">− ₹1,650"), ("W31 revenue", "Revenue</td><td class=\"n\">₹3,850"),
                ("W32 the table's columns", "<th>Slip</th><th>Head</th><th>Kind</th><th class=\"n\">Amount</th><th>By</th><th>Approved</th>"),
                ("W33 by person", "<b>By person:</b> Shavez ₹4,050 (12) · you ₹0"),
                ("W34 month so far", "<b>Month so far:</b> discounts ₹2,600 (7) · refunds ₹1,650 (6)"),
                ("W35 the limits", "Shavez's own limits (per slip line)"), ("W36 the limit tiles", "<b>Consultation</b>discount ₹300 · refund ₹600"),
                ("W37 the owner's approval marked", 'class="byyou"'), ("W38 the waiting note links his approvals", "/finance/slips?s=approve"),
                ("W39 the day's nav", "Saturday 28-11"), ("W40 no clinic ID on the page", cid(1))):
    chk("%s on the page" % k, (want in t) if not k.startswith("W40") else (want not in t), want)
USER["u"] = "bhati"
t2 = cl.get("/finance/slips/revenue?d=" + TODAY).get_data(as_text=True)
chk("W41 a maker who is not an approver is refused", "Billed (slips)" not in t2)
USER["u"] = "shavez"
chk("W42 his page: Shavez (a checker and an approver) is refused", "Billed (slips)" not in cl.get("/finance/slips/revenue?d=" + TODAY).get_data(as_text=True))
c.execute("INSERT INTO setting (key, value) VALUES ('slips.revenue_viewers', 'shavez')")
c.commit()
chk("W42b a login named in slips.revenue_viewers sees it", "Billed (slips)" in cl.get("/finance/slips/revenue?d=" + TODAY).get_data(as_text=True))
c.execute("DELETE FROM setting WHERE key='slips.revenue_viewers'")
c.commit()
USER["u"] = None
chk("W43 nobody signed in: refused", "Billed (slips)" not in cl.get("/finance/slips/revenue").get_data(as_text=True))
USER["u"] = "manoj"
chk("W44 a bad day reads today", "Saturday 28-11" in cl.get("/finance/slips/revenue?d=xyz").get_data(as_text=True))

# ---- the month page and month_summary split
sm = SA.month_summary(c, "2026-11")
chk("W45 month_summary: discounts approved Rs 2,100 without the cash parts", sm["approved_p"] == 210000, sm["approved_p"])
chk("W46 month_summary: the cash parts on their own (4, Rs 650)", (sm.get("refund_parts"), sm.get("refund_part_p")) == (4, 65000),
    (sm.get("refund_parts"), sm.get("refund_part_p")))
mt = cl.get("/finance/slips/discounts?m=2026-11").get_data(as_text=True)
chk("W47 the month page: discounts and cash refunds apart", "<b>₹2,100</b> discounts approved on 7 lines" in mt
    and "<b>₹650</b> given back in cash on 4 lines" in mt and "4 radd after billing" in mt, mt[mt.find('class="card"'):][:400])
chk("W48 the month page links the day's report", '/finance/slips/revenue?d=2026-11-28">' in mt)
chk("W49 a refund's day links the day the cash went back", mt.count('/finance/slips/revenue?d=2026-11-28">28-Nov') >= 10)

# ---- his evening line
PUSHES.clear()
w = RV.evening(c, TODAY)
chk("W50 the evening line goes once to his own login", w.startswith(TODAY + " sent") and len(PUSHES) == 1 and PUSHES[0][0] == ["manoj"], (w, PUSHES))
if PUSHES:
    _who, title, body, url, tag = PUSHES[0]
    chk("W51 its title: the day's revenue", title == "Revenue 28-11: ₹3,850", title)
    chk("W52 its first line: the sums", body.split("\n")[0] == "Discounts 6 ₹2,400 · refunds 6 ₹1,650 · billed ₹7,900", body)
    chk("W53 up to three lines, then '+ N more', then the waiting", body.count("\n") == 5 and "+ 9 more" in body and "1 waiting for you" in body, body)
    chk("W54 the tap opens the day's page", url == "/finance/slips/revenue?d=" + TODAY and tag == "s1004-" + TODAY, (url, tag))
    chk("W55 no clinic ID in the push", cid(1) not in body and cid(2) not in body)
chk("W56 asked again: already sent, nothing pushed", RV.evening(c, TODAY).endswith("already sent") and len(PUSHES) == 1)
chk("W57 a day with no slip: quiet, nothing pushed", RV.evening(c, "2026-11-20") == "2026-11-20 quiet (no slip, no entry)" and len(PUSHES) == 1)
q2, q3 = RV.evening(c, "2026-11-20"), RV.evening(c, "2026-11-20")
chk("W57b a quiet day is looked at once more (21:45), then left", q2.startswith("2026-11-20 quiet") and q3.endswith("already quiet"), (q2, q3))
_cr = sys.modules.get("clinic_register")
_save = _cr.desk_refunds
_cr.desk_refunds = lambda con, d: (_ for _ in ()).throw(RuntimeError("x"))
ru = RV.day_report(c, TODAY)
t_ru = RV.evening_text(ru)
_cr.desk_refunds = _save
chk("W57c refunds that cannot be read: said on the page's numbers and in the push", ru["unread"] and "refunds not read" in t_ru[1], t_ru[1][:120])
RV.PUSHER = lambda who, title, body, url, tag: (0, "no device took it")
a1, a2, a3 = RV.evening(c, "2026-11-05"), RV.evening(c, "2026-11-05"), RV.evening(c, "2026-11-05")
chk("W58 a push no device took: tried once more, then left", a1.startswith("2026-11-05 unsent") and a2.startswith("2026-11-05 unsent")
    and a3.endswith("already unsent"), (a1, a2, a3))
RV.PUSHER = lambda who, title, body, url, tag: (PUSHES.append((list(who), title, body, url, tag)) or (1, ""))
X1 = slip("xp", 19, day="2026-11-29", items=[("xray", "Elbow AP", 40000)])
os.environ["SLIP_NOW"] = "2026-11-29T21:30:00"
n0 = len(PUSHES)
w1 = RV.evening(c, "2026-11-29")
os.environ["SLIP_NOW"] = "2026-11-29T21:45:00"
w2 = RV.evening(c, "2026-11-29")
chk("W58b no Docterz export at 21:30: it waits; at 21:45 it goes, saying so", "waiting for Docterz" in w1 and w2.startswith("2026-11-29 sent")
    and len(PUSHES) == n0 + 1 and "Docterz not in yet" in PUSHES[-1][2], (w1, w2))
os.environ["SLIP_NOW"] = "2026-11-28T12:30:00"
_orig_commit = None
class _Lock(Exception):
    pass
RV.PUSHER = lambda who, title, body, url, tag: (PUSHES.append((list(who), title, body, url, tag)) or (1, ""))
X2 = slip("xp", 20, day="2026-11-24", items=[("xray", "Leg AP", 40000)])
class _C:
    def __init__(s, real): s.real, s.n = real, 0
    def __getattr__(s, k): return getattr(s.real, k)
    def commit(s):
        s.n += 1
        if s.n == 2:
            raise _Lock("locked")
        return s.real.commit()
    def executescript(s, q):
        return s.real.executescript(q)
cw = _C(c)
n0 = len(PUSHES)
try:
    RV.evening(cw, "2026-11-24")
except _Lock:
    pass
c.rollback()
w3 = RV.evening(c, "2026-11-24")
chk("W58c a lock after the push: the next run does not push again", len(PUSHES) == n0 + 1 and w3.endswith("already pushing"), (w3, len(PUSHES) - n0))
RV.PUSHER = None
DC.PUSHER = None
w = RV.evening(c, EARLY)
chk("W59 the real push road refuses a made-up database", "not the live database" in w, w)
os.environ["REVREP_EVENING"] = "0"
chk("W60 REVREP_EVENING=0: recorded off, nothing sent", RV.evening(c, "2026-11-27") == "2026-11-27 off (REVREP_EVENING=0)")
os.environ.pop("REVREP_EVENING", None)
body_rows = [x[0] for x in c.execute("SELECT body FROM revenue_evening")]
chk("W61 the table keeps sums only (no ID, no name)", all(cid(1) not in b and "Shavez" not in b for b in body_rows), body_rows)
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = RV.main(["--db", DB, "--status"])
chk("W62 --status counts the evenings", rc == 0 and "REVREP S1004 1:" in buf.getvalue() and "sent 2" in buf.getvalue() and "pushing 1" in buf.getvalue(), buf.getvalue())
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = RV.main(["--db", DB, "--evening", "--day", "2026-11-19", "--no-push"])
chk("W63 --evening from the command line", rc == 0 and "evening 2026-11-19 quiet" in buf.getvalue(), buf.getvalue())
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = RV.main(["--db", os.path.join(T, "nothing.db"), "--evening"])
chk("W64 a wrong database path: refused, no empty file made", rc == 2 and not os.path.exists(os.path.join(T, "nothing.db")), buf.getvalue())
done()
