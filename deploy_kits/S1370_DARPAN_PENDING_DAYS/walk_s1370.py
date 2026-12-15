#!/usr/bin/env python3
"""S1370_DARPAN_PENDING_DAYS walk. python walk_s1370.py <finance dir under test> <finance.db copy>
Works on a COPY of the database (copied again into a temp folder); never the live file. Imports darpan_kal from the dir."""
import datetime as dt, os, shutil, sqlite3, sys, tempfile
FIN, DB = sys.argv[1], sys.argv[2]
R = []
def check(name, ok, detail=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))
tmp = tempfile.mkdtemp(prefix="w1370_"); db = os.path.join(tmp, "f.db"); shutil.copyfile(DB, db)
sys.path.insert(0, FIN)
import flask
import darpan_kal as K
import order_rules, order_sheet
USER = {"u": None}
def req(*roles, **kw):
    return USER["u"], None
def dbget():
    c = sqlite3.connect(db); c.row_factory = sqlite3.Row; return c
app = flask.Flask("w1370"); K.init(app, dbget, req, "medical"); cl = app.test_client()
BH = {"user": "bhawna", "roles": ["viewer"]}; OW = {"user": "manoj", "roles": ["checker"]}; ST = {"user": "darpan", "roles": ["maker"]}
P = "/finance/darpan/kal/api/"
today = dt.date.today().isoformat()
con = dbget()
con.execute("INSERT INTO setting (key, value) VALUES ('darpan_kal.recipients','manoj:dr_manoj,bhawna:dr_bhawna') ON CONFLICT(key) DO UPDATE SET value=excluded.value")
con.execute("INSERT INTO setting (key, value) VALUES ('order.source','marg_sheet') ON CONFLICT(key) DO UPDATE SET value=excluded.value")
# the four newest counter days before today, made fresh ON THE COPY: DV is entered and given to Dr Bhawna; D1 D2 D3 nobody has entered
days = [r[0] for r in con.execute("SELECT business_date FROM day_entry WHERE unit='medical' AND status<>'closed_holiday' AND business_date < ? "
                                  "ORDER BY business_date DESC LIMIT 4", (today,))]
DV, D1, D2, D3 = days
for d in days:
    con.execute("UPDATE day_entry SET status='submitted' WHERE unit='medical' AND business_date=?", (d,))
    con.execute("DELETE FROM darpan_kal_day WHERE unit='medical' AND business_date=?", (d,))
    for t, c in (("cash_handover_cover", "covers_date"), ("darpan_kal_s1328_ask", "business_date")):
        try:
            con.execute("DELETE FROM %s WHERE unit='medical' AND %s=?" % (t, c), (d,))
        except sqlite3.Error:
            pass
con.commit(); con.close()
def day(u, d):
    USER["u"] = u; return cl.get(P + "day?date=" + d).get_json() or {}
def mine(u=ST, d=None):
    return {x["date"]: x for x in (day(u, d or DV).get("my_pending") or [])}
def kal_rows():
    c = dbget(); x = [tuple(r) for r in c.execute("SELECT business_date, handed_p, handed_to, received_at, state FROM darpan_kal_day ORDER BY 1")]; c.close(); return x
USER["u"] = ST
cl.post(P + "handover", json={"date": DV, "handed_p": 500000, "handed_to": "dr_bhawna", "reason": "other", "reason_note": "walk"})
before = kal_rows()
m = mine()
check("P1 his page lists the three days nobody entered, not the one he did", {D1, D2, D3} <= set(m) and DV not in m, str(sorted(m)))
exp = {d: (day(ST, d).get("calc") or {}).get("expected_p") for d in (D1, D2, D3)}
check("P2 each day's amount is the day's own expected cash", bool(m) and all((m.get(d) or {}).get("expected_p") == exp[d] for d in exp), str(exp))
check("P3 reading the list writes no day", bool(m) and kal_rows() == before)
USER["u"] = OW; docs = {x["date"] for x in (cl.get(P + "pending").get_json() or {}).get("days", []) if x["kind"] == "unlogged"}
check("P4 the same days the doctors' card calls not entered", bool(m) and set(m) == docs, "%d / %d" % (len(m), len(docs)))
USER["u"] = ST
check("P5 the doctors' own list stays closed to him", cl.get(P + "pending").status_code == 403)
jb = day(BH, DV)
check("P6 Dr Bhawna's answer carries no such list", jb.get("ok") and "my_pending" not in jb)
USER["u"] = OW; rj = cl.post(P + "s1328/remind", json={"date": D2}).get_json() or {}
m = mine()
check("P7 a doctor's reminder is a mark on that day alone", rj.get("ok") and (m.get(D2) or {}).get("reminded") is True and (m.get(D1) or {}).get("reminded") is False)
USER["u"] = ST; hj = cl.post(P + "handover", json={"date": D2, "handed_p": int(exp[D2] or 0), "handed_to": "dr_manoj"}).get_json() or {}
m = mine()
check("P8 he enters the older day and it leaves the list, the others stay", hj.get("ok") and D2 not in m and {D1, D3} <= set(m), str(hj.get("state")))
# --- 'Aaj ke order': the sheet's own day
real_sum, real_new = order_rules.day_summary, order_sheet.newest_sheet
SUM, SHEET = {}, {}
order_rules.day_summary = lambda con: dict(SUM["v"])
def _ns(con):
    if SHEET["v"] == "fault": raise RuntimeError("walk")
    return dict(id=1, taken_at=SHEET["v"], newest_date=SHEET["v"])
order_sheet.newest_sheet = _ns
old = (dt.date.today() - dt.timedelta(days=3)).isoformat()
c = dbget(); c.execute("UPDATE purchase_order SET created_at=? WHERE substr(created_at,1,10)=?", (old + "T10:00:00", today)); c.commit(); c.close()
def orders(n, un, sheet):
    SUM["v"] = dict(ok=True, n=n, sent=n - un, unsent=un, text="", url="/finance/porders"); SHEET["v"] = sheet
    x = dbget()
    try:
        return K._orders_today_safe(x)
    finally:
        x.close()
o = orders(5, 0, old + "T11:31:00"); check("O1 an older sheet, all of it sent: not counted as today's orders", o.get("n") == 0, str(o))
o = orders(5, 2, old + "T11:31:00"); check("O2 an older sheet with orders still to send: kept, named by its own day", o.get("n") == 5 and o.get("unsent") == 2 and o.get("sheet_day") == old, str(o))
o = orders(5, 0, today + "T09:40:00"); check("O3 today's sheet: the line as before", o.get("n") == 5 and "sheet_day" not in o)
o = orders(5, 1, "fault"); check("O4 the sheet cannot be read: the line as before", o.get("n") == 5 and "sheet_day" not in o)
c = dbget(); k = c.execute("UPDATE purchase_order SET created_at=? WHERE id=(SELECT MAX(id) FROM purchase_order WHERE status<>'cancelled' AND COALESCE(order_via,'')<>'scan')", (today + "T12:47:00",)).rowcount; c.commit(); c.close()
o = orders(5, 0, old + "T11:31:00"); check("O5 an order was made today from an older sheet: the line as before", k == 1 and o.get("n") == 5 and "sheet_day" not in o, str(o))
order_rules.day_summary, order_sheet.newest_sheet = real_sum, real_new
# --- the switch
off = os.path.join(FIN, "_off"); made = not os.path.isdir(off); os.makedirs(off, exist_ok=True); f = os.path.join(off, "S1370_OFF"); had = os.path.exists(f); open(f, "a").close()
try:
    j = day(ST, DV); check("X1 switched off: the answer as before this kit", j.get("ok") and "my_pending" not in j and hasattr(K, "s1370_mine"))
finally:
    if not had: os.remove(f)
    if made: os.rmdir(off)
# --- the page
h = open(os.path.join(FIN, "darpan_kal.html"), encoding="utf-8").read()
check("H1 the old card's link is off the page", 'href="/finance/darpan"' not in h and 'el("oldLink")' not in h)
check("H2 the order sheet's tile speaks only of a refused file", "ki sheet mil gayi" not in h and "Order sheet adhoori thi" in h)
check("H3 every page mark the duty list looks for is still there", all(x in h for x in ("किसको दिया?", "Amir ke claim", "Order sheet adhoori thi", "आज का ऑर्डर", "In batches ko pehle bechein", "Doctor sahab ka sawaal")))
shutil.rmtree(tmp, ignore_errors=True)
print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED"))
sys.exit(0 if all(R) else 1)
