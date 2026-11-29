#!/usr/bin/env python3
"""walk_s998.py -- S998_DESK_REFUND's walk on MADE-UP data. Nothing real is read or written.
    python3 walk_s998.py <finance_code_dir>
The code dir is copied to a temp folder and imported from there (never from the kit folder). The control: the same walk on
the live FROM files must go RED (no desk box, no doors, the UPI refund radio still there)."""
import json
import os
import shutil
import sqlite3
import sys
import tempfile

SRC = os.path.abspath(sys.argv[1])
T = tempfile.mkdtemp(prefix="w998.")
CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*"))
DB = os.path.join(T, "finance.db")
os.environ["SLIP_NOW"] = "2026-11-28T12:30:00"
os.environ["FINANCE_DB"] = DB
os.environ.setdefault("EVCHK_LIVE_DB", "/nonexistent/live.db")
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
    print("WALK S998: %d PASS, %d FAIL" % (P, F))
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
except Exception as ex:                                     # noqa: BLE001
    chk("W0 the modules import", False, ex)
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


app = Flask("w998")
app.secret_key = os.urandom(16)
SL.init(app, db, require, audit)
cl = app.test_client()

PUSHES = []
try:
    import desk_money as DM
    DM.PUSHER = lambda who, title, body, url, tag: (PUSHES.append((list(who), title, body, url)) or (1, ""))
except Exception as ex:                                     # noqa: BLE001
    DM = None
    chk("W0 desk_money imports", False, ex)

# ---- made-up slips (names and IDs invented)
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row
SL.ensure(c)
SA.ensure(c)
TODAY, OLD = "2026-11-28", "2026-11-18"
BASE = 7 * 10 ** 5                                         # made-up clinic IDs, made at run time (no ID-shaped literal here)


def cid(i):
    return str(BASE + 1111 * i)


def slip(series, no, cid, day=TODAY, items=(), name=""):
    cur = c.execute("INSERT INTO slip (series, slip_no, day, clinic_id, name_seen, state, logged_by, logged_at) VALUES (?,?,?,?,?,?,?,?)",
                    (series, no, day, cid, name, "ok", "shavez", day + " 10:00:00"))
    sid = cur.lastrowid
    for i, (k, nm, side, p) in enumerate(items):
        c.execute("INSERT INTO slip_item (slip_id, kind, name, side, price_p, sort) VALUES (?,?,?,?,?,?)", (sid, k, nm, side, p, i))
    return sid


def dline(cid, section, amt, mode, name, sn, day=TODAY):
    c.execute("INSERT INTO clinic_day_line (business_date, section, sn, patient, clinic_id, amount_p, mode) VALUES (?,?,?,?,?,?,?)",
              (day, section, sn, name, cid, amt, mode))


s_opd1 = slip("opd", 30117, cid(1), name="")
dline(cid(1), "consult", 60000, "UPI", "Testname A", 1)
s_opd2 = slip("opd", 30118, cid(2))
dline(cid(2), "consult", 60000, "Cash", "Testname B", 2)
s_opd3 = slip("opd", 30119, cid(3))
dline(cid(3), "consult", 60000, "Cash", "Testname C", 3)
s_opd4 = slip("opd", 30120, cid(4))
dline(cid(4), "consult", 60000, "UPI", "Testname D", 4)
s_xp1 = slip("xp", 50201, cid(1), items=[("xray", "KNEE AP/LAT", "R", 50000), ("proc", "POP SLAB", "", 100000)])
s_xp2 = slip("xp", 50202, cid(2), items=[("xray", "WRIST AP/LAT", "L", 50000)])
s_xp3 = slip("xp", 50203, cid(3), items=[("proc", "DRESSING", "", 60000)])
s_old = slip("opd", 30001, cid(5), day=OLD)
dline(cid(5), "consult", 60000, "Cash", "Testname E", 5, day=OLD)
for i in range(30):                                        # the usual fee
    dline("8%05d" % i, "consult", 60000, "Cash", "x", 100 + i, day="2026-11-%02d" % (1 + i % 25))
c.commit()


def as_(u):
    USER["u"] = u


def get(path):
    r = cl.get(path)
    try:
        return r.status_code, r.get_json()
    except Exception:                                       # noqa: BLE001
        return r.status_code, None


def post(path, body):
    r = cl.post(path, data=json.dumps(body), content_type="application/json")
    try:
        return r.status_code, r.get_json()
    except Exception:                                       # noqa: BLE001
        return r.status_code, None


def adj(slip_id):
    return [dict(r) for r in c.execute("SELECT * FROM slip_adjust WHERE slip_id=? ORDER BY id", (slip_id,))]


A = "/finance/slips/desk/api/money"
as_("shavez")
r = cl.get("/finance/slips/desk")
page = r.get_data(as_text=True)
chk("W1 the desk page carries the Refund / Discount button once, at the top", r.status_code == 200 and page.count('id="s998b"') == 1
    and page.find('id="s998w"') < page.find('class="cols"'), r.status_code)
chk("W1b its script is there and closed", page.count("s998p") >= 2 and "</script>" in page[page.find('id="s998w"'):])
st, j = get(A + "/find?q=" + cid(1))
chk("W2 find by clinic ID: the OPD and the X-ray slip, Docterz fee 600, paid UPI", st == 200 and j and j.get("ok") and
    sorted(x["slip_no"] for x in j["rows"]) == [30117, 50201] and
    next(x for x in j["rows"] if x["slip_no"] == 30117)["lines"][0]["paidr"] == 600 and
    next(x for x in j["rows"] if x["slip_no"] == 30117)["paid"] == "upi", j)
st, j = get(A + "/find?q=testname%20b")
chk("W3 find by part of a name (the Docterz name)", st == 200 and j and [x["slip_no"] for x in j.get("rows", [])] == [30118, 50202], j)
st, j = get(A + "/find?q=50201")
chk("W4 find by parchi number: two lines, whole-slip refund offered", st == 200 and j and len(j["rows"]) == 1 and
    len(j["rows"][0]["lines"]) == 2 and j["rows"][0]["whole"] is True and j["rows"][0]["total"] == 1500, j)
st, j = get(A + "/find?q=" + cid(5))
chk("W5 a slip older than 7 days is not offered", st == 200 and j and j["rows"] == [], j)

PUSHES.clear()
st, j = post(A + "/write", {"slip_id": s_opd1, "line": "opd", "act": "refund", "amount": "600"})
a = adj(s_opd1)
sst = c.execute("SELECT state FROM slip WHERE id=?", (s_opd1,)).fetchone()[0]
chk("W6 Shavez refunds the whole OPD (600): a radd, cash, approved by himself, the slip cancelled",
    j and j.get("ok") and len(a) == 1 and a[0]["kind"] == "cancel" and a[0]["cancel_how"] == "returned" and a[0]["refund_t"] == "cash"
    and a[0]["state"] == "approved" and a[0]["checked_by"] == "shavez" and sst == "cancelled", (j, a, sst))
chk("W7 ... and the owner is told once: refund, his own limit, the ID masked", len(PUSHES) == 1 and PUSHES[0][0] == ["manoj"] and
    "Refund (cash)" in PUSHES[0][1] and "own limit" in PUSHES[0][1] and (".." + cid(1)[-4:]) in PUSHES[0][2] and cid(1) not in PUSHES[0][2], PUSHES)
chk("W7b the words say cash, his own limit, the patient paid UPI", j and "cash" in j.get("words", "").lower() and "UPI" in j.get("words", ""), j)
st, j = post(A + "/write", {"slip_id": s_opd1, "line": "opd", "act": "refund", "amount": "600"})
chk("W8 a second tap on the same slip is refused (the slip is no longer live)", j and not j.get("ok") and len(adj(s_opd1)) == 1, j)

PUSHES.clear()
st, j = post(A + "/write", {"slip_id": s_opd2, "line": "opd", "act": "discount", "amount": "300"})
a = adj(s_opd2)
chk("W9 a consultation discount of 300 by Shavez: one row (no slip line), approved by himself",
    j and j.get("ok") and len(a) == 1 and a[0]["item_id"] is None and a[0]["kind"] == "discount" and a[0]["amount_p"] == 30000
    and a[0]["state"] == "approved" and (a[0]["refund_t"] or "") == "", (j, a))
st, j = post(A + "/write", {"slip_id": s_opd3, "line": "opd", "act": "discount", "amount": "301"})
a = adj(s_opd3)
chk("W10 a consultation discount of 301: above his limit -> waits for the owner (pending)", j and j.get("ok") and len(a) == 1
    and a[0]["state"] == "pending" and "manzoori" in j["words"], (j, a))
chk("W11 the owner told twice -- once as his own limit, once as waiting for him", len(PUSHES) == 2 and "own limit" in PUSHES[0][1]
    and "waits for you" in PUSHES[1][1] and PUSHES[1][3] == "/finance/slips?s=approve", PUSHES)
st, j = post(A + "/write", {"slip_id": s_opd2, "line": "opd", "act": "refund", "amount": "100"})
chk("W12 a line that already carries a discount is refused at the desk", j and not j.get("ok") and "pehle se" in j.get("err", ""), j)

items = {r["name"]: r["id"] for r in c.execute("SELECT id, name FROM slip_item")}
st, j = post(A + "/write", {"slip_id": s_xp1, "line": str(items["KNEE AP/LAT"]), "act": "discount", "amount": "100"})
st2, j2 = post(A + "/write", {"slip_id": s_xp1, "line": str(items["POP SLAB"]), "act": "discount", "amount": "500"})
a = adj(s_xp1)
chk("W13 X-ray discount 100 and procedure discount 500: both his own (approved), on their lines", j and j.get("ok") and j2 and j2.get("ok")
    and sorted((x["item_id"], x["amount_p"], x["state"]) for x in a) == sorted([(items["KNEE AP/LAT"], 10000, "approved"),
                                                                              (items["POP SLAB"], 50000, "approved")]), (j, j2, a))
st, j = post(A + "/write", {"slip_id": s_xp2, "line": str(items["WRIST AP/LAT"]), "act": "discount", "amount": "150"})
chk("W14 X-ray discount 150: above 100 -> pending", j and j.get("ok") and adj(s_xp2)[-1]["state"] == "pending", (j, adj(s_xp2)))
st, j = post(A + "/write", {"slip_id": s_xp3, "line": str(items["DRESSING"]), "act": "refund", "amount": "200"})
a = adj(s_xp3)
dp = c.execute("SELECT discount_p FROM slip_item WHERE id=?", (items["DRESSING"],)).fetchone()[0]
sst = c.execute("SELECT state FROM slip WHERE id=?", (s_xp3,)).fetchone()[0]
chk("W15 part refund 200 of a 600 dressing: a discount row marked cash, approved (<= 600), the line's chhoot 200, slip stays",
    j and j.get("ok") and len(a) == 1 and a[0]["kind"] == "discount" and a[0]["refund_t"] == "cash" and a[0]["state"] == "approved"
    and dp == 20000 and sst == "ok", (j, a, dp, sst))
s_xp5 = slip("xp", 50205, cid(9), items=[("proc", "BANDAGE", "", 40000)])
c.commit()
st, j = post(A + "/write", {"slip_id": s_xp5, "line": str(c.execute("SELECT id FROM slip_item WHERE slip_id=?", (s_xp5,)).fetchone()[0]),
                            "act": "refund", "amount": "450"})
chk("W16 a refund larger than an untouched line is refused, nothing written", j and not j.get("ok") and "zyada" in j.get("err", "")
    and adj(s_xp5) == [], j)

s_xp4 = slip("xp", 50204, cid(4), items=[("xray", "SPINE AP/LAT", "", 50000), ("proc", "PLASTER", "", 30000)])
c.commit()
st, j = post(A + "/write", {"slip_id": s_xp4, "line": "all", "act": "refund"})
a = adj(s_xp4)
sst = c.execute("SELECT state FROM slip WHERE id=?", (s_xp4,)).fetchone()[0]
chk("W17 whole-slip refund 800 (two lines): a radd, cash, above 600 -> pending, the slip stays until he approves",
    j and j.get("ok") and len(a) == 1 and a[0]["kind"] == "cancel" and a[0]["refund_t"] == "cash" and a[0]["state"] == "pending"
    and sst == "ok", (j, a, sst))
st, j = post(A + "/write", {"slip_id": s_xp4, "line": "all", "act": "discount", "amount": "100"})
chk("W18 discount on the whole slip is refused", j and not j.get("ok"), j)

as_("manoj")
own_rows = c.execute("SELECT id FROM slip_adjust WHERE slip_id=? AND state='pending'", (s_xp4,)).fetchall()
if own_rows:
    r = cl.post("/finance/slips/decide/%d" % own_rows[0][0], data={"act": "approve"})
    sst = c.execute("SELECT state FROM slip WHERE id=?", (s_xp4,)).fetchone()[0]
    chk("W19 the owner approves the waiting refund on his approvals page (decide() unchanged): the slip cancelled",
        r.status_code in (302, 303) and adj(s_xp4)[0]["state"] == "approved" and adj(s_xp4)[0]["checked_by"] == "manoj" and sst == "cancelled",
        (r.status_code, adj(s_xp4), sst))
else:
    chk("W19 the owner approves the waiting refund on his approvals page", False, "no pending row")
s_opd5 = slip("opd", 30121, cid(6))
dline(cid(6), "consult", 60000, "Cash", "Testname F", 6)
c.commit()
PUSHES.clear()
st, j = post(A + "/write", {"slip_id": s_opd5, "line": "opd", "act": "discount", "amount": "200"})
chk("W20 the owner's own discount: his own approval, nobody told (his own entry)", j and j.get("ok") and adj(s_opd5)[0]["state"] == "approved"
    and PUSHES == [], (j, adj(s_opd5), PUSHES))

as_("bhati")
s_opd6 = slip("opd", 30122, cid(7))
dline(cid(7), "consult", 60000, "Cash", "Testname G", 7)
c.commit()
PUSHES.clear()
st, j = post(A + "/write", {"slip_id": s_opd6, "line": "opd", "act": "discount", "amount": "100"})
chk("W21 Bhati (not on the own-limit list) writes 100: pending for an approver, the owner told", j and j.get("ok")
    and adj(s_opd6)[0]["state"] == "pending" and len(PUSHES) == 1 and "waits for you" in PUSHES[0][1], (j, adj(s_opd6), PUSHES))
try:
    SA.own_ok(c, "bhati", adj(s_opd6)[0]["id"])
    chk("W22 own_ok refuses a login not on the own list", False, "no refusal")
except SA.AdjustError:
    chk("W22 own_ok refuses a login not on the own list", adj(s_opd6)[0]["state"] == "pending")

for bad, why in (({"slip_id": s_opd6, "line": "opd", "act": "refund", "amount": "0"}, "zero"),
                 ({"slip_id": s_opd6, "line": "opd", "act": "give", "amount": "10"}, "act"),
                 ({"slip_id": s_opd6, "line": "zz", "act": "refund", "amount": "10"}, "line"),
                 ({"slip_id": s_old, "line": "opd", "act": "refund", "amount": "10"}, "old")):
    st, j = post(A + "/write", bad)
    chk("W23 refused: %s" % why, j is not None and not j.get("ok"), j)

USER["u"] = None
chk("W24 no login: the doors answer 403", get(A + "/find?q=" + cid(1))[0] == 403 and post(A + "/write", {})[0] == 403 and get(A + "/today")[0] == 403)
as_("shavez")
st, j = get(A + "/today")
chk("W25 today's desk rows listed (only desk entries of today)", st == 200 and j and j.get("ok") and len(j["rows"]) >= 8
    and any(x["what"] == "Cash wapas" for x in j["rows"]), j)

s_opd7 = slip("opd", 30123, cid(8))
dline(cid(8), "consult", 60000, "UPI", "Testname H", 8)
c.commit()
r = cl.post("/finance/slips/radd", data={"slip_id": s_opd7, "clinic_id": cid(8), "how": "returned_upi"})
a = adj(s_opd7)
chk("W26 the old row form's UPI refund (a stale page) is written as cash", r.status_code in (302, 303) and a and a[0]["refund_t"] == "cash", a)
s8 = dict(c.execute("SELECT * FROM slip WHERE id=?", (s_opd6,)).fetchone())
form = SL._radd_form(c, s8, "list")
chk("W27 the slip list's refund form no longer offers UPI", "returned_upi" not in form and "returned_cash" in form, form[:200])

ah = SA.approve_html(c, {"user": "manoj"}, english=True)
chk("W28 his approvals list names the consultation (no slip line) and a cash refund", "Consultation" in ah, ah[:300])
mh = SA.month_html(c, "2026-11")
chk("W29 his month page shows the part refund as (refund, cash) and the consultation lines", "(refund, cash)" in mh and "Consultation" in mh)

try:
    import day_check as DC
    rows = DC._parchi(c, TODAY)
    dres = next((it for r_ in rows for it in r_.get("items", []) if it["id"] == items["DRESSING"]), None)
    chk("W30 the day check reads the part refund as the line's chhoot (expected 400)", dres is not None and dres["expect_p"] == 40000, dres)
    canc = DC._cancels(c, TODAY)
    chk("W31 the day check sees the desk radds as refunds paid in cash", any(x["tender"] == "cash" and x["how"] == "returned" for x in canc), canc)
except Exception as ex:                                     # noqa: BLE001
    chk("W30 the day check reads the desk rows", False, ex)
try:
    DM.PUSHER = None
    sent, why = DM._push(c, ["manoj"], "t", "b", "/u", "x")
    chk("W32 with no stub, a made-up database pushes nothing (only the live one does)", sent == 0 and "live" in why, (sent, why))
except Exception as ex:                                     # noqa: BLE001
    chk("W32 the real push road refuses a made-up database", False, ex)
n_audit = c.execute("SELECT COUNT(*) FROM audit WHERE action IN ('slip_adjust_own_ok','slip_discount_opd')").fetchone()[0]
chk("W33 every own approval and OPD discount is audited", n_audit >= 6, n_audit)
# ---- the review's cases (S998 cold review)
s_o8 = slip("opd", 30124, cid(10))
dline(cid(10), "consult", 60000, "Cash", "Testname J", 9)
s_p9 = slip("xp", 50206, cid(11), items=[("proc", "CAST BIG", "", 100000)])
s_p10 = slip("xp", 50207, cid(12), items=[("proc", "CAST SMALL", "", 100000)])
s_c11 = slip("xp", 50208, cid(13), items=[("xray", "HIP AP", "", 50000), ("proc", "SLAB", "", 60000)])
s_u12 = slip("xp", 50209, cid(14), items=[("xray", "ANKLE AP", "", 50000), ("proc", "UNPRICED", "", 0)])
c.commit()
it_ = {r["name"]: r["id"] for r in c.execute("SELECT id, name FROM slip_item")}
as_("shavez")
DM.PUSHER = lambda who, title, body, url, tag: (PUSHES.append((list(who), title, body, url)) or (1, ""))
st, j = post(A + "/write", {"slip_id": s_o8, "line": "opd", "act": "refund", "amount": "200"})
a = adj(s_o8)
st2, j2 = get(A + "/find?q=" + cid(10))
chk("W35 OPD part refund 200 of 600: a row with no slip line, cash, his own; the slip stays and now shows 400 paid",
    j and j.get("ok") and len(a) == 1 and a[0]["item_id"] is None and a[0]["refund_t"] == "cash" and a[0]["state"] == "approved"
    and j2["rows"][0]["lines"][0]["paidr"] == 400 and bool(j2["rows"][0]["lines"][0]["held"]), (j, a, j2))
st, j = post(A + "/write", {"slip_id": s_p9, "line": str(it_["CAST BIG"]), "act": "refund", "amount": "650"})
chk("W36 a part refund of 650 (over 600): pending", j and j.get("ok") and adj(s_p9)[0]["state"] == "pending", (j, adj(s_p9)))
st, j = post(A + "/write", {"slip_id": s_p10, "line": str(it_["CAST SMALL"]), "act": "discount", "amount": "501"})
chk("W37 a procedure discount of 501: pending", j and j.get("ok") and adj(s_p10)[0]["state"] == "pending", (j, adj(s_p10)))
st, j = post(A + "/write", {"slip_id": s_c11, "line": str(it_["HIP AP"]), "act": "refund", "amount": "500"})
st2, j2 = post(A + "/write", {"slip_id": s_c11, "line": str(it_["SLAB"]), "act": "refund", "amount": "600"})
a = adj(s_c11)
chk("W38 the 600 is per slip: 500 then 600 on two lines -> the first his own, the second waits (1,100 > 600)",
    j and j.get("ok") and j2 and j2.get("ok") and [x["state"] for x in a] == ["approved", "pending"], (j, j2, a))
st, j = post(A + "/write", {"slip_id": s_u12, "line": "all", "act": "refund"})
chk("W39 a whole refund of a slip with an unpriced line is refused at the desk (the owner writes it)", j and not j.get("ok")
    and "rate nahi" in j.get("err", "") and adj(s_u12) == [], j)
try:
    SA.add_discount(c, "bhati", s_xp3, items["DRESSING"], 5000, False, "other")
    chk("W40 the old chhoot form cannot overwrite a cash refund on a line", False, "no refusal")
except SA.AdjustError:
    a = [x for x in adj(s_xp3) if x["state"] != "replaced"]
    dp = c.execute("SELECT discount_p FROM slip_item WHERE id=?", (items["DRESSING"],)).fetchone()[0]
    chk("W40 the old chhoot form cannot overwrite a cash refund on a line", len(a) == 1 and a[0]["refund_t"] == "cash" and dp == 20000, (a, dp))
sx3 = next(x for x in SL.day_slips(c, TODAY) if x["id"] == s_xp3)
for _it in sx3["items"]:
    _it["service_id"] = _it.get("service_id") or 1
fm = SL._adjust_forms(c, sx3)
chk("W41 the slip list shows 'cash wapas' on that line and offers no chhoot form for it",
    "cash wapas" in fm and ('name="item_id" value="%d"' % items["DRESSING"]) not in fm, fm[:300])
ah = SA.approve_html(c, {"user": "manoj"}, english=True)
chk("W42 his approvals list names a waiting cash refund as 'refund (cash)'", "refund (cash)" in ah, ah[:300])
DM.PUSHER = lambda who, title, body, url, tag: (0, "no device")
s_o13 = slip("opd", 30125, cid(15))
dline(cid(15), "consult", 60000, "Cash", "Testname K", 10)
c.commit()
st, j = post(A + "/write", {"slip_id": s_o13, "line": "opd", "act": "discount", "amount": "50"})
chk("W43 when the notice cannot go, the words say so (never 'told')", j and j.get("ok") and "nahi ja saki" in j.get("words", "")
    and "suchna gayi" not in j.get("words", ""), j)
try:
    SA.add_cancel(c, "bhati", s_o8, cid(10), "returned", tender="cash")
    chk("W44 a whole radd cannot be written over an earlier cash part refund (old forms, day check)", False, "no refusal")
except SA.AdjustError:
    chk("W44 a whole radd cannot be written over an earlier cash part refund (old forms, day check)",
        [x["kind"] for x in adj(s_o8) if x["state"] != "replaced"] == ["discount"])
lim = SA.own_limits(c)
c.execute("INSERT INTO setting (key, value) VALUES ('slips.own_limit', '{\"refund\": 50000}')")
c.commit()
chk("W34 the limits are the owner's (600 / 300 / 100 / 500) and a setting can lower one", lim == {"refund": 60000, "consult": 30000,
    "xray": 10000, "proc": 50000} and SA.own_limits(c)["refund"] == 50000 and SA.own_limits(c)["xray"] == 10000, lim)
done()
