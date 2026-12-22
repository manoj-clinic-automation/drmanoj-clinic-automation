#!/usr/bin/python3
"""walk_s1549.py <new dir> <finance dir> <database copy> -- S1549. Works only on the copy it is given; made-up slips in place of the copy's own today. Prints counts only."""
import os, sqlite3, sys, types
NEW, FD, DB = sys.argv[1:4]
sys.dont_write_bytecode = True
sys.path.insert(0, FD); sys.path.insert(0, NEW)
import flask
import slip_log as SL, parchi_desk as PD
import desk_place as DP
assert os.path.dirname(os.path.abspath(DP.__file__)) == os.path.abspath(NEW)
R = []
def t(n, ok): R.append(bool(ok)); print("  %s %s" % ("ok " if ok else "RED", n))
def con():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c
app = flask.Flask("w"); me = {"u": "manoj"}
def req(*roles, **k):
    return ({"user": me["u"], "role": "checker"}, None) if me["u"] != "stranger" else (None, (flask.jsonify(ok=False), 403))
PD.init(app, con, req)
if "desk_place" not in app.blueprints: DP.init(app, PD)
SL._db = SL._db or con; SL._require = SL._require or req
c = con(); SL.ensure(c)
import slip_adjust as SA
SA.ensure(c); SA._s962_col(c)
D = SL._today()
c.execute("DELETE FROM clinic_day_line WHERE business_date=?", (D,))
for tb in ("slip_adjust", "slip_item"): c.execute("DELETE FROM %s WHERE slip_id IN (SELECT id FROM slip WHERE day=?)" % tb, (D,))
c.execute("DELETE FROM slip WHERE day=?", (D,)); c.commit()
fee = SL.usual_fee(c, D); t("the usual fee is known", fee > 0)
n = [900000]
def slip(ser, cid, state="ok", items=()):
    n[0] += 1
    i = c.execute("INSERT INTO slip(series,slip_no,day,clinic_id,state) VALUES(?,?,?,?,?)", (ser, n[0], D, cid, state)).lastrowid
    for k, p, d in items: c.execute("INSERT INTO slip_item(slip_id,kind,name,price_p,discount_p) VALUES(?,?,?,?,?)", (i, k, "t", p, d))
    return i
def adj(sid, kind, amt=0, st="approved", cash=""):
    c.execute("INSERT INTO slip_adjust(slip_id,item_id,kind,amount_p,day,made_by,made_at,state,refund_t) VALUES(?,NULL,?,?,?,'w','w',?,?)", (sid, kind, amt, D, st, cash))
def line(cid, amt, sec="consult"):
    n[0] += 1; c.execute("INSERT INTO clinic_day_line(business_date,section,sn,clinic_id,amount_p) VALUES(?,?,?,?,?)", (D, sec, n[0], cid, amt))
def m(): c.commit(); return DP.day_money(con(), D)
z = m() if hasattr(DP, "day_money") else None
if z is None:
    print("WALK 0/1 (no money strip in this file)"); sys.exit(1)
t("an empty day is nothing", z["total"] == 0 and z["n_consult"] == 0)
a = slip("opd", "A1"); slip("opd", "A2"); t("two consultations at the usual fee", m()["consult"] == 2 * fee)
line("A1", 50000); t("Docterz's own amount once it is there", m()["consult"] == 50000 + fee)
x = slip("xp", "A1", items=[("xray", 70000, 10000), ("proc", 150000, 0)])
z = m(); t("X-ray less its discount, procedure, the total", (z["xray"], z["proc"], z["total"]) == (60000, 150000, 50000 + fee + 210000))
t("counts", (z["n_consult"], z["n_xray"], z["n_proc"]) == (2, 1, 1))
slip("opd", "A3", "cancelled"); slip("opd", "A4", "void"); slip("xp", "A5", "cancelled", [("xray", 99900, 0)]); t("cancelled and void slips count nothing", m() == z)
b = slip("opd", "A6"); adj(b, "cancel", st="pending"); y = slip("xp", "A6", items=[("xray", 88800, 0)]); adj(y, "cancel", st="pending"); t("a refund waiting for approval counts nothing", m()["total"] == z["total"])
e = slip("opd", "A7"); adj(e, "discount", 10000); t("a consultation discount before Docterz has it", m()["consult"] == z["consult"] + fee - 10000)
line("A7", fee - 10000); t("the same discount once Docterz shows it: taken once", m()["consult"] == z["consult"] + fee - 10000)
f = slip("opd", "A8"); line("A8", 30000); adj(f, "discount", 5000, cash="cash"); t("part given back in cash: taken off always", m()["consult"] == z["consult"] + fee - 10000 + 25000)
g = slip("opd", "A9"); adj(g, "discount", 7000, st="rejected"); adj(g, "discount", 7000, st="replaced"); t("a rejected or replaced discount is not taken", m()["consult"] == z["consult"] + 2 * fee - 10000 + 25000)
slip("opd", "B1"); slip("opd", "B1"); line("B1", 40000); t("two slips of one patient: one Docterz line used once", m()["consult"] == z["consult"] + 3 * fee - 10000 + 25000 + 40000)
line("A2", 77700, "revisit"); t("a free line is not a charge", m()["consult"] == z["consult"] + 3 * fee - 10000 + 25000 + 40000)
slip("xp", "B2", items=[("proc", 0, 0)]); t("a line with no charge is named", m()["unpriced"] == 1)
cl = app.test_client(); U = "/finance/slips/deskplace"
before = con().execute("SELECT count(*), max(id) FROM slip").fetchone()[:]
j = cl.get(U + "/api/money").get_json(); t("his door answers today", j["ok"] and j["day"] == D and j["day_word"] == "today" and j["money"]["total"] == m()["total"])
h = cl.get(U).get_data(as_text=True); t("his Slips tab carries the strip once", h.count('id="mny"') == 1)
t("the strip stands before the desk's own script", 0 < h.find("window.fetch=function") < h.find("function refresh("))
h = cl.get("/finance/slips/desk").get_data(as_text=True); t("the staff's desk page never carries it, even on his login", "mny" not in h and "deskplace/api/money" not in h)
bad = 0
for u in ("shavez", "shivani", "alisha", "bhati", "bhawna", "darpan", "amir", "ranjit", "Manoj", "", "stranger"):
    me["u"] = u
    r = cl.get(U + "/api/money"); q = cl.get(U); s = cl.get("/finance/slips/desk")
    if r.status_code != 403 or "total" in r.get_data(as_text=True) or q.status_code != 403 or "mny" in q.get_data(as_text=True) or "mny" in s.get_data(as_text=True) or (u != "stranger" and s.status_code != 200): bad += 1
t("eleven other logins: refused on both doors, nothing on their desk", bad == 0)
me["u"] = "manoj"; t("nothing written by any of it", tuple(con().execute("SELECT count(*), max(id) FROM slip").fetchone()) == tuple(before))
print("WALK %d/%d" % (sum(R), len(R)))
