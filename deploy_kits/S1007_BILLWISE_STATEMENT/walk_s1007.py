#!/usr/bin/env python3
"""walk_s1007.py -- the walk of kit S1007_BILLWISE_STATEMENT on a COPY of finance.db (never the live file).
usage: walk_s1007.py <dir with the TO .py files> <bundle finance dir (the rest)> <finance.db copy>
Exit 0 only when every check passes. Writes only into the copy it is given."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, datetime as dt

_HERE = os.path.dirname(os.path.abspath(__file__))              # never import from the kit folder (it holds the TO files): only from the layout
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]

TOD, REST, DBSRC = sys.argv[1], sys.argv[2], sys.argv[3]
RES = []


def ck(name, cond, info=""):
    RES.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(info)[:160]) if info and not cond else ""))


tmp = tempfile.mkdtemp(prefix="s1007walk_")
CODE = os.path.join(tmp, "finance")                             # ONE folder, as on the box: the rest, then the TO files over it
shutil.copytree(REST, CODE, ignore=shutil.ignore_patterns("*.db", "*.db-*", "__pycache__", "spine"))
for f in os.listdir(TOD):
    if f.endswith(".py"):
        shutil.copy(os.path.join(TOD, f), os.path.join(CODE, f))
sys.path[:0] = [CODE]
DB = os.path.join(tmp, "f.db")
shutil.copy(DBSRC, DB)
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
os.environ.setdefault("ASSETS_DB", os.path.join(tmp, "no_assets.db"))
try:
    import purchase_statement as P
except Exception as e:                                          # noqa: BLE001
    ck("W0 purchase_statement imports", False, repr(e))
    print("S1007 walk %d/%d" % (sum(1 for _n, ok in RES if ok), len(RES)))
    sys.exit(1)
import purchase_app as PA                                       # noqa: E402

ck("W1 selftest", P.selftest())
P.TODAY = dt.date(2026, 12, 1)
P.ensure(con)
M = "2026-11"
ck("W2a November is the month checked on 01-Dec", P.checked_months(con) == [M], P.checked_months(con))
exp = P.month_export(con, M)
s = P.summary(con, M)
if exp is None:
    ck("W2b not ready without a whole-month bill-wise export", s["stage"] == "not_ready" and s["ver"] is None, s["stage"])
    ck("W2c the lock waits and says why", "month-end bill-wise report" in P.gate_reason(con, M), P.gate_reason(con, M))
else:
    print("NOTE W2b/W2c not run: this copy already holds November's month-end bill-wise export")
ck("W2d an earlier month (October) is never asked", P.gate_reason(con, "2026-10") == "")
ck("W2e the running month is not checked yet", "once the month has ended" in P.gate_reason(con, "2026-12"))

old = con.execute("SELECT md5 FROM purchase_export WHERE type='BILLWISE' AND superseded_by IS NULL AND period_from='2026-11-01' "
                  "ORDER BY export_stamp DESC LIMIT 1").fetchone()[0]
con.execute("UPDATE purchase_export SET period_to='2026-11-30', export_stamp='20261130-180000' WHERE md5=?", (old,))
con.commit()
ck("W2f an export taken ON the last day is not the month-end report", P.month_export(con, M) is None and P.summary(con, M)["stage"] == "not_ready")
con.execute("UPDATE purchase_export SET export_stamp='20261201-090500' WHERE md5=?", (old,))
con.commit()
s = P.summary(con, M)
n_eff = con.execute("SELECT COUNT(*) FROM purchase_bill b WHERE b.month=? AND " + PA.EFF_BILL, (M,)).fetchone()[0]
ck("W3a ready: version 1 of every live bill of the month", s["stage"] == "reception" and s["ver"] == 1 and len(s["rows"]) == n_eff and n_eff > 0,
   (s["stage"], s["ver"], len(s["rows"]), n_eff))
ds = [r["date"] for r in s["rows"]]
ck("W3b date-wise, Marg's order", ds == sorted(ds))
P.summary(con, M)
ck("W3c a second read makes no new version", len(P.versions(con, M)) == 1)
pl = P.payload(con, M, "reception", "walk")
ck("W4 reception may mark; every row carried", pl["can_mark"] and len(pl["rows"]) == n_eff and pl["stage"] == "reception")

r0, r1, r2 = s["rows"][0], s["rows"][1], s["rows"][2]
pairs = [(a, b) for a in s["rows"] for b in s["rows"] if a["sn"] == b["sn"] and a["id"] != b["id"] and a["id"] not in (r0["id"], r1["id"], r2["id"])
         and b["id"] not in (r0["id"], r1["id"], r2["id"]) and a["amount_p"] > 0]
r5, r5other = pairs[0]
r6 = next(x for x in s["rows"] if x["id"] not in (r0["id"], r1["id"], r2["id"], r5["id"], r5other["id"]) and x["amount_p"] > 0)
r4 = next(x for x in s["rows"] if x["id"] not in (r0["id"], r1["id"], r2["id"], r5["id"], r5other["id"], r6["id"]) and x["amount_p"] > 0)
paper = r0["amount_p"] - 63000
ok, msg, code = P.act(con, "reception", "Walk (Reception)", dict(month=M, action="mark", bill_id=r0["id"], kind="amount", value="%.2f" % (paper / 100)))
ck("W5a an amount mark saves", ok and code == 200, msg)
ok2, _m, code2 = P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r0["id"], kind="date", value="01-11-2026"))
ck("W5b a second mark on the same bill is refused", (not ok2) and code2 == 409)
ok3, m3, _c = P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r1["id"], kind="no_paper"))
ck("W5c paper not in the file saves", ok3, m3)
okx, mx, _c = P.act(con, "reception", "Walk", dict(month=M, action="extra", supplier="WALK PHARMA", bill_no="W-777", date="20-11-2026", amount="1,234"))
ck("W5d a paper not on the list saves", okx, mx)
okb, _mb, cb = P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r2["id"], kind="amount", value="abc"))
okq, _mq, cq = P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r2["id"], kind="amount", value="%.2f" % (r2["amount_p"] / 100)))
ck("W5h a paper figure the same as the list is refused (a slip)", (not okq) and cq == 400)
oke, _me, ce = P.act(con, "reception", "Walk", dict(month=M, action="extra", supplier="WALK TWO", bill_no="W-8"))
ck("W5g a paper not on the list needs its date or amount", (not oke) and ce == 400)
P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r5["id"], kind="bill_no", value=r5other["bill_no"]))
P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r4["id"], kind="dealer", value=r4["supplier"] + " MEDICOS"))
P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r6["id"], kind="bill_no", value="98765"))
r7 = next(x for x in s["rows"] if x["id"] not in (r0["id"], r1["id"], r2["id"], r4["id"], r5["id"], r5other["id"], r6["id"]) and x["amount_p"] > 0)
d7 = (dt.date.fromisoformat(r7["date"]) + dt.timedelta(days=1)).isoformat()
P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r7["id"], kind="date", value=P.dmy(d7)))
ck("W5e a bad amount is refused in Hindi", (not okb) and cb == 400 and "अंकों" in _mb)
P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r2["id"], kind="bill_no", value="9999"))
mk2 = con.execute("SELECT id FROM bws_mark WHERE bill_id=?", (r2["id"],)).fetchone()[0]
okc, _mc, _c = P.act(con, "reception", "Walk", dict(month=M, action="cancel", mark_id=mk2))
ck("W5f a mark can be taken back", okc and con.execute("SELECT state FROM bws_mark WHERE id=?", (mk2,)).fetchone()[0] == "cancelled")
ck("W6 the lock: reception not finished", "reception has not finished" in P.gate_reason(con, M), P.gate_reason(con, M))
okd, _md, cd = P.act(con, "darpan", "darpan", dict(month=M, action="ok"))
ck("W7a Darpan cannot see it done before reception", (not okd) and cd == 409)
okst, _mst, cst = P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=99))
ck("W22 finishing on a list that changed meanwhile is refused", (not okst) and cst == 409)
okf, _mf, _c = P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=P.summary(con, M)["ver"]))
ck("W7b reception finalises", okf and P.summary(con, M)["stage"] == "darpan")
oka, _ma, ca = P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=r2["id"], kind="amount", value="10"))
ck("W7c no new mark after finalising", (not oka) and ca == 409)
ck("W7d the lock: Darpan to see", "Darpan has not seen" in P.gate_reason(con, M))
okd, _md, _c = P.act(con, "darpan", "darpan", dict(month=M, action="ok"))
g = P.gate_reason(con, M)
ck("W7e after Darpan: the open marks named by whose", okd and "7 marks open" in g and "6 with Amir" in g and "1 with reception" in g, g)

al = P.amir_lines(con)
ck("W8a Amir's card: the Marg entries, never the missing paper", sorted(x["kind"] for x in al) == ["amount", "bill_no", "bill_no", "date", "dealer", "extra"],
   [x["kind"] for x in al])
extra_id = [x["id"] for x in al if x["kind"] == "extra"][0]
amt_id = [x["id"] for x in al if x["kind"] == "amount"][0]
P.act(con, "amir", "amir", dict(month=M, action="marg_right", mark_id=extra_id))
ck("W8b 'Marg is right' goes to the owner", "with you" in P.gate_reason(con, M), P.gate_reason(con, M))
card = P.amir_card(P.amir_lines(con))
ck("W8c his card draws every line and the door", card.count("data-bws=") == 6 and "/finance/amir/bws/act" in card)

ck("W9a nothing closes without a later export", con.execute("SELECT state FROM bws_mark WHERE id=?", (amt_id,)).fetchone()[0] == "open")
con.execute("UPDATE purchase_bill SET amount_p=? WHERE id=?", (paper, r0["id"]))
con.commit()
P.summary(con, M)
ck("W9b a changed figure with no new export does not close it", con.execute("SELECT state FROM bws_mark WHERE id=?", (amt_id,)).fetchone()[0] == "open")
new = "walk%028d" % 1
later = (dt.datetime.now(P.IST).replace(tzinfo=None) + dt.timedelta(minutes=5)).replace(microsecond=0).isoformat()
cols = [r[1] for r in con.execute("PRAGMA table_info(purchase_export)")]
row = dict(con.execute("SELECT * FROM purchase_export WHERE md5=?", (old,)).fetchone())
row.update(md5=new, received_at=later, export_stamp="29991231-000000", superseded_by=None)
con.execute("INSERT INTO purchase_export (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [row[c] for c in cols])
con.execute("UPDATE purchase_export SET superseded_by=? WHERE md5=?", (new, old))
con.execute("UPDATE purchase_bill SET bw_md5=? WHERE bw_md5=? AND id<>?", (new, old, r6["id"]))
con.execute("UPDATE purchase_bill SET bill_date=? WHERE id=?", (d7, r7["id"]))          # Amir moved r7's date in Marg (in place)
rb = dict(con.execute("SELECT * FROM purchase_bill WHERE id=?", (r6["id"],)).fetchone())       # Amir re-keyed r6's bill number in Marg
bcols = [c for c in rb if c != "id"]
rb.update(bill_no="98765", bw_md5=new)
con.execute("INSERT INTO purchase_bill (%s) VALUES (%s)" % (",".join(bcols), ",".join("?" * len(bcols))), [rb[c] for c in bcols])
con.commit()
s = P.summary(con, M)
st = con.execute("SELECT state, closed_how FROM bws_mark WHERE id=?", (amt_id,)).fetchone()
ck("W9c Marg's next export with the paper's figure closes it", tuple(st) == ("closed", "export"), tuple(st))
ck("W9d each change in the bills makes a new version (amount, then a re-keyed bill)", s["ver"] == 3 and len(P.versions(con, M)) == 3, s["ver"])
ck("W9e the extra stays (not in Marg)", con.execute("SELECT state FROM bws_mark WHERE id=?", (extra_id,)).fetchone()[0] == "open")
stt = lambda bid: con.execute("SELECT state FROM bws_mark WHERE bill_id=? AND state<>'cancelled'", (bid,)).fetchone()[0]
ck("W9f another bill of the dealer with the paper's number proves nothing", stt(r5["id"]) == "open")
ck("W9g a dealer unchanged in Marg proves nothing", stt(r4["id"]) == "open")
ck("W9h Amir's re-keyed bill number closes its mark", stt(r6["id"]) == "closed")
ck("W9j a date moved in place in Marg closes its mark", stt(r7["id"]) == "closed")
sw = dict(con.execute("SELECT * FROM purchase_export WHERE md5=?", (new,)).fetchone())
sw.update(md5="walksw%026d" % 2, type="SUPPLIERWISE", received_at=later, export_stamp="29991231-000001", superseded_by=None)
con.execute("INSERT INTO purchase_export (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [sw[c] for c in cols])
con.commit()
ck("W9i a newer supplier-wise statement still counts as the month's report", (P.month_export(con, M) or {}).get("type") == "SUPPLIERWISE"
   and P.summary(con, M)["stage"] != "not_ready")
con.execute("DELETE FROM purchase_export WHERE md5=?", (sw["md5"],))
con.commit()
for bid in (r5["id"], r4["id"]):
    mid = con.execute("SELECT id FROM bws_mark WHERE bill_id=? AND state='open'", (bid,)).fetchone()[0]
    P.act(con, "owner", "manoj", dict(month=M, action="accept", mark_id=mid))
miss_id = con.execute("SELECT id FROM bws_mark WHERE kind='no_paper'").fetchone()[0]
okm, _mm, _c = P.act(con, "reception", "Walk", dict(month=M, action="found", mark_id=miss_id))
ck("W10a reception: the paper found, after finalising", okm)
oko, _mo, _c = P.act(con, "owner", "manoj", dict(month=M, action="accept", mark_id=extra_id))
s = P.summary(con, M)
ck("W10b the owner's Accept closes the last: step 1 done, the lock asks nothing more", oko and s["stage"] == "done" and P.gate_reason(con, M) == ""
   and s["mrow"]["step1_done_at"], (s["stage"], P.gate_reason(con, M)))
html = P.print_html(con, M)
ck("W10c the final list prints as FINAL", "FINAL LIST" in html and "Version 3" in html)
oku, _mu, _c = P.act(con, "owner", "manoj", dict(month=M, action="reopen", mark_id=extra_id))
ck("W10d his Undo opens it again and step 1 with it", oku and P.summary(con, M)["stage"] == "marks" and not P.summary(con, M)["mrow"]["step1_done_at"])
P.act(con, "owner", "manoj", dict(month=M, action="carry", mark_id=extra_id))
okk, _mk, _c = P.act(con, "darpan", "darpan", dict(month=M, action="back", note="SHIVAAZ dobara dekhiye"))
s = P.summary(con, M)
ck("W11 Darpan sends it back: reception again, step 1 not done", okk and s["stage"] == "reception" and s["mrow"]["back_note"] and "reception" in P.gate_reason(con, M))
okn, _mn, cn = P.act(con, "darpan", "darpan", dict(month=M, action="back", note=""))
ck("W11b a send-back needs a note", (not okn))

# the one lock gate
try:
    ms = PA._month_summary(con, M)
    can, why = PA._lock_gate(con, M, ms)
    ck("W12a the lock gate names step 1 first", (not can) and why and why[0].startswith("the staff paper check of November 2026"), why[:2])
    ms10 = PA._month_summary(con, "2026-10")
    _c10, why10 = PA._lock_gate(con, "2026-10", ms10)
    ck("W12b October's gate has no step-1 reason", not any("staff paper check" in w for w in why10), why10[:2])
except Exception as e:                                          # noqa: BLE001
    ck("W12 the lock gate", False, repr(e))

# a caller's open transaction is never committed by the check (the lock gate inside a finalise)
con.execute("CREATE TABLE IF NOT EXISTS walk_t (x INTEGER)")
con.commit()
con.execute("INSERT INTO walk_t VALUES (1)")
g_in = P.gate_reason(con, M)
still = con.in_transaction
con.rollback()
ck("W19 a caller's open transaction: read only, never committed for it", still and g_in.startswith("the staff paper check") and
   con.execute("SELECT COUNT(*) FROM walk_t").fetchone()[0] == 0, (still, g_in))

# printed statement
P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=P.summary(con, M)["ver"]))
# a new bill after reception finished goes back to reception, named
nb = dict(con.execute("SELECT * FROM purchase_bill WHERE id=?", (r1["id"],)).fetchone())
nbc = [c for c in nb if c != "id"]
nb.update(bill_no="W-NEW-1", supplier_norm="WALK NEW DEALER", supplier="WALK NEW DEALER", amount_p=777700, bw_md5=new)
cur = con.execute("INSERT INTO purchase_bill (%s) VALUES (%s)" % (",".join(nbc), ",".join("?" * len(nbc))), [nb[c] for c in nbc])
con.commit()
new_id = cur.lastrowid
s = P.summary(con, M)
pl = P.payload(con, M, "reception", "walk")
ck("W21 a bill added after reception finished: back to reception, that bill named", s["stage"] == "reception" and
   [r["id"] for r in pl["rows"] if r["again"]] == [new_id] and "नए या बदले" in (s["mrow"].get("back_note") or ""), (s["stage"], [r["id"] for r in pl["rows"] if r["again"]]))
P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=P.summary(con, M)["ver"]))
ck("W21b finishing again clears it", P.summary(con, M)["stage"] == "darpan" and not any(r["again"] for r in P.payload(con, M, "reception", "w")["rows"]))
gone_id = next(x["id"] for x in P.version_rows(con, M)[2] if x["id"] not in (new_id,) and not con.execute("SELECT 1 FROM bws_mark WHERE bill_id=?", (x["id"],)).fetchone())
con.execute("UPDATE purchase_bill SET bw_md5=?, sw_md5=? WHERE id=?", (old, old, gone_id))     # Marg deleted a bill after reception finished
con.commit()
s = P.summary(con, M)
ck("W21c a bill gone from Marg after reception finished: back to reception, named", s["stage"] == "reception" and "Marg से हटे" in (s["mrow"].get("back_note") or "")
   and "changed after reception finished" in P.gate_reason(con, M), (s["stage"], P.gate_reason(con, M)))
P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=P.summary(con, M)["ver"]))
P.act(con, "darpan", "darpan", dict(month=M, action="back", note="ek bill dobara"))
chg = next(x["id"] for x in P.version_rows(con, M)[2] if not con.execute("SELECT 1 FROM bws_mark WHERE bill_id=?", (x["id"],)).fetchone() and x["amount_p"] > 0)
con.execute("UPDATE purchase_bill SET amount_p=amount_p+5000 WHERE id=?", (chg,))
con.commit()
s = P.summary(con, M)
again = [r["id"] for r in P.payload(con, M, "reception", "w")["rows"] if r["again"]]
ck("W21d a change while Darpan had sent it back is still named, his note kept", chg in again and "ek bill dobara" in (s["mrow"].get("back_note") or ""), (again, s["mrow"].get("back_note")))
con.execute("UPDATE purchase_bill SET amount_p=amount_p-5000 WHERE id=?", (chg,))
con.commit()
P.summary(con, M)
P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=P.summary(con, M)["ver"]))
html = P.print_html(con, M, 1)
first = P.version_rows(con, M, 1)[2][0]
ck("W14a the print: Marg's title, version, a bill, the Hindi line", "BILL WISE PURCHASE STATEMENT" in html and "Version 1" in html and first["bill_no"] in html
   and "क्या अलग है" in html)
ck("W14b no grand total", "TOTAL" not in html.replace("BILL WISE", ""))
oc = P.owner_card(con, M)
ck("W15a his card: step 1, a mark, the print link", "Step 1" in oc and "bws1" in oc and "/finance/porders/bws/print?month=2026-11" in oc)

import scan_register as SR                                      # noqa: E402
try:
    real = SR._check_body_before_s1007
    SR._check_body_before_s1007 = lambda *a, **k: '<h1>x</h1><div class="strip"></div><details class="row" id=r1>row1</details>'
    h = SR.check_body(con, M, "/finance/purchase", [M])
    SR._check_body_before_s1007 = real
    ck("W15b the card sits above row 1", h.find('id="bws1"') > 0 and h.find('id="bws1"') < h.find('<details class="row" id=r1>'))
except Exception as e:                                          # noqa: BLE001
    ck("W15b the card sits above row 1", False, repr(e))

import amir_day as AD                                            # noqa: E402
class _S: pass
S_ = _S(); S_.s1007 = P.amir_lines(con) or [dict(id=1, kind="amount", supplier="X", bill_no="1", date="", amount="1", paper="2", amir_said="")]
try:
    real_cr = AD._card_rows_before_s1007
    AD._card_rows_before_s1007 = lambda S: [("stage", "a", "", False), ("s738", "b", "", True), ("other", "c", "", False)]
    rows = AD._card_rows(S_)
    AD._card_rows_before_s1007 = real_cr
    ck("W16 Amir's card: the marks right after his purchase corrections", [r[0] for r in rows] == ["stage", "s738", "s1007", "other"], [r[0] for r in rows])
except Exception as e:                                          # noqa: BLE001
    ck("W16 Amir's card: the marks right after his purchase corrections", False, repr(e))
ck("W16b Amir's door is defined in his module", hasattr(AD, "s1007_bws_act") and "/finance/amir/bws/act" in open(AD.__file__).read())

# the staff doors through Flask
from flask import Flask, jsonify                                 # noqa: E402
app = Flask("walk")
WHO = {"u": {"user": "reception", "roles": ["maker"]}, "kind": "sender"}


def auth():                                                       # as porders._auth: its ensure_schema leaves a transaction open
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('porders.walk', '1', 'walk')")
    return WHO["u"], c, WHO["kind"], None


app.add_url_rule("/finance/porders", "porders.page", lambda: ("<html><body><h1>orders</h1></body></html>", 200, {"Content-Type": "text/html; charset=utf-8"}))
P.init(app, auth)
cl = app.test_client()
c2 = sqlite3.connect(DB)
c2.execute("UPDATE bws_month SET rec_done_at=NULL, darpan_ok_at=NULL WHERE month=?", (M,))
c2.commit()
r = cl.get("/finance/porders/bws")
ck("W13a the staff page serves", r.status_code == 200 and "बिल मिलान" in r.get_data(as_text=True))
j = cl.get("/finance/porders/bws/api/state?month=2026-11").get_json()
n_now = con.execute("SELECT COUNT(*) FROM purchase_bill b WHERE b.month=? AND " + PA.EFF_BILL, (M,)).fetchone()[0]
ck("W13b its state for reception", j and j["ok"] and j["role"] == "reception" and j["can_mark"] and len(j["rows"]) == n_now, (j or {}).get("message"))
r = cl.post("/finance/porders/bws/api/act", json=dict(month=M, action="mark", bill_id=s["rows"][3]["id"], kind="date", value="03-11-2026"))
ck("W13c a tap through the door", r.status_code == 200 and r.get_json()["ok"])
b = cl.get("/finance/porders").get_data(as_text=True)
ck("W13d the banner on the orders page for reception", "/finance/porders/bws?month=2026-11" in b and b.index("<h1>orders") > b.index("bws?month"))
WHO.update(u={"user": "manoj", "roles": ["checker"]}, kind="owner")
b = cl.get("/finance/porders").get_data(as_text=True)
ck("W13e no banner for the owner", "bws?month" not in b)
r = cl.post("/finance/porders/bws/api/act", json=dict(month=M, action="finalise", ver=P.summary(con, M)["ver"]))
ck("W13f the owner cannot tap the staff doors", r.status_code == 403)
WHO.update(u={"user": "bhati", "roles": ["viewer"]}, kind="viewer")
r = cl.post("/finance/porders/bws/api/act", json=dict(month=M, action="finalise", ver=P.summary(con, M)["ver"]))
ck("W13g a viewer cannot tap", r.status_code == 403)
pr = cl.get("/finance/porders/bws/print?month=2026-11")
ck("W13h the print serves", pr.status_code == 200 and "BILL WISE PURCHASE STATEMENT" in pr.get_data(as_text=True))

c2.execute("UPDATE setting SET value='0' WHERE key='bws.on'")
c2.commit()
ck("W17 switched off: no gate, no card", P.gate_reason(con, M) == "" and P.owner_card(con, M) == "")
c2.execute("UPDATE setting SET value='1' WHERE key='bws.on'")
c2.commit()

# a FINAL month: nothing changes in it
c2.execute("INSERT OR REPLACE INTO purchase_month (month, status) VALUES (?, 'final')", (M,))
c2.commit()
n_aud = con.execute("SELECT COUNT(*) FROM bws_audit").fetchone()[0]
okf2, _mf2, cf2 = P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=P.summary(con, M)["ver"]))
nv = len(P.versions(con, M))
c2.execute("UPDATE purchase_bill SET amount_p=amount_p+100 WHERE id=?", (r0["id"],))
c2.commit()
P.summary(con, M)
ck("W20b a FINAL month makes no new version", len(P.versions(con, M)) == nv)
c2.execute("UPDATE purchase_bill SET amount_p=amount_p-100 WHERE id=?", (r0["id"],))
c2.commit()
oc2 = P.owner_card(con, M)
ck("W20 a FINAL month: taps refused, nothing written, no buttons, off Amir's card", (not okf2) and cf2 == 409 and
   con.execute("SELECT COUNT(*) FROM bws_audit").fetchone()[0] == n_aud and "data-a=" not in oc2 and P.amir_lines(con) == [])
c2.execute("DELETE FROM purchase_month WHERE month=?", (M,))
c2.commit()

js = P.STAFF_HTML.split("<script>")[1].split("</script>")[0]
node = shutil.which("node")
if node:
    jf = os.path.join(tmp, "s.js")
    open(jf, "w").write(js)
    rr = subprocess.run([node, "--check", jf], capture_output=True, text=True)
    ck("W18 the staff page's script parses (node)", rr.returncode == 0, rr.stderr)
    jo = os.path.join(tmp, "o.js")
    open(jo, "w").write(P.OWNER_JS.replace("<script>", "").replace("</script>", ""))
    rr = subprocess.run([node, "--check", jo], capture_output=True, text=True)
    ck("W18b his card's script parses (node)", rr.returncode == 0, rr.stderr)
else:
    print("NOTE W18 not run: no node here")

n_ok = sum(1 for _n, ok in RES if ok)
print("S1007 walk %d/%d" % (n_ok, len(RES)))
shutil.rmtree(tmp, ignore_errors=True)
sys.exit(0 if n_ok == len(RES) else 1)
