"""walk_s989.py <lib dir> <a COPY of finance.db> -- S989_PURCHASE_LINE_CUR's walk. Writes only to the copy given.
The real rows: the mark on every row, the old fold against the new, per month, against the live bills; a NULL mark reads as before;
then three made-up pushes through the real push door (January 2027, a made-up supplier) -- the item-wise, the bill-item-wise
over it, a newer item-wise without one bill. Last line: WALK passed/total."""
import os, sys, sqlite3, json
LIB, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, LIB)
os.environ.setdefault("ASSETS_DB", "/nonexistent/s989_assets.db")
OLD_EFF = "EXISTS (SELECT 1 FROM purchase_export e WHERE e.superseded_by IS NULL AND e.md5=l.source_md5)"
R = []


def ok(name, cond, info=""):
    R.append(bool(cond))
    print("%s  %s %s" % ("PASS" if cond else "FAIL", name, info))


import purchase_app as PA                                      # noqa: E402
if not hasattr(PA, "s989_mark"):
    ok("C1", False, "the file has no S989 mark (the FROM file)")
    print("WALK %d/%d" % (sum(R), len(R)))
    sys.exit(0)
con = sqlite3.connect(DB, timeout=30)
con.row_factory = sqlite3.Row
q1 = lambda s, *a: con.execute(s, a).fetchone()[0]
before = {r[0]: (r[1], r[2]) for r in con.execute(
    "SELECT l.month, COUNT(*), COALESCE(SUM(l.net_amount_p),0) FROM purchase_line l WHERE " + OLD_EFF + " GROUP BY 1")}
PA._ensure(con)
ok("C1", "cur" in {r[1] for r in con.execute("PRAGMA table_info(purchase_line)")} and q1("SELECT COUNT(*) FROM purchase_line WHERE cur IS NULL") == 0,
   "every row marked (%d rows, %d current)" % (q1("SELECT COUNT(*) FROM purchase_line"), q1("SELECT COUNT(*) FROM purchase_line WHERE cur=1")))
ok("C2", q1("SELECT COUNT(*) FROM purchase_line l WHERE cur=1 AND NOT " + OLD_EFF) == 0, "no current row of a superseded export")
ok("C3", q1("SELECT COUNT(*) FROM purchase_line l JOIN purchase_export e ON e.md5=l.source_md5 WHERE e.superseded_by IS NOT NULL AND l.cur<>0") == 0,
   "every row of a superseded export marked 0")
chk = PA.s989_check(con)
ok("C4", chk["_double"] == 0, "bills with current rows from two exports: %d (kept beside the record: %d; rows with no supplier beside another copy: %d)" % (
       chk["_double"], chk["_kept"], chk["_unowned"]))
# months whose live line exports are ONE report family read exactly as before; the others never worse against the bills
fam = {}
for r in con.execute("SELECT DISTINCT l.month, e.type FROM purchase_line l JOIN purchase_export e ON e.md5=l.source_md5 WHERE e.superseded_by IS NULL"):
    fam.setdefault(r[0], set()).add(r[1])
same_ok, better_ok, moved = True, True, []
for m in sorted(k for k in chk if k and not str(k).startswith("_")):
    v = chk[m]
    if m is None or "rows" not in v:
        continue
    b0 = before.get(m, (0, 0))
    if len(fam.get(m, ())) <= 1:
        same_ok &= (v["rows"], v["net_p"]) == b0
    else:
        bills = v.get("bills_net_p", 0)
        better_ok &= abs(v["net_p"] - bills) <= abs(b0[1] - bills) + 100 and v["rows"] <= b0[0]
        moved.append("%s %d/Rs %.0f (was %d/Rs %.0f, bills Rs %.0f)" % (m, v["rows"], v["net_p"] / 100.0, b0[0], b0[1] / 100.0, bills / 100.0))
ok("C5", same_ok, "every one-family month exactly as the old fold")
ok("C6", better_ok, "the two-family months nearer the bills: %s" % ("; ".join(moved) or "none"))
IW = " AND l.line_type='ITEMWISE'"
a = {r[0] for r in con.execute("SELECT l.id FROM purchase_line l WHERE " + OLD_EFF + IW)}
b = {r[0] for r in con.execute("SELECT l.id FROM purchase_line l WHERE " + PA.EFF_LINE + IW)}
ok("C11", a == b, "a reader of item-wise lines sees exactly the same rows (%d)" % len(b))
gone = [r[0] for r in con.execute("SELECT l.line_type FROM purchase_line l WHERE " + OLD_EFF + " AND l.cur=0")]
ok("C12", all(t == "BILLITEMWISE" for t in gone), "every copy dropped from the old fold is a bill-item-wise second copy (%d)" % len(gone))
import item_check as IC                                       # noqa: E402


def old_marg_lines(bill):                                      # item_check.marg_lines as it was, on the old fold
    ls = [dict(r) for r in con.execute("SELECT l.* FROM purchase_line l WHERE l.supplier_norm=? AND l.bill_no=? AND l.bill_date=? AND " + OLD_EFF +
                                       " ORDER BY l.id", (bill["supplier_norm"], bill["bill_no"], bill["bill_date"]))]
    if not ls:
        return []
    typ = "BILLITEMWISE" if any(l.get("line_type") == "BILLITEMWISE" for l in ls) else ls[0].get("line_type")
    ls = [l for l in ls if l.get("line_type") == typ]
    return [l["id"] for l in ls if l["source_md5"] == ls[-1]["source_md5"]]


bills = [dict(r) for r in con.execute("SELECT b.* FROM purchase_bill b WHERE " + PA.EFF_BILL)]
same = sum(1 for b_ in bills if [l["id"] for l in IC.marg_lines(con, b_)] == old_marg_lines(b_))
ok("C13", same == len(bills), "the items check reads every live bill's lines exactly as before (%d of %d)" % (same, len(bills)))
ch, n = PA.s989_mark(con, "walk")
ok("C7", ch == 0, "a second mark changes %d rows" % ch)
ok("C8", q1("SELECT COUNT(*) FROM purchase_line_now") == q1("SELECT COUNT(*) FROM purchase_line l WHERE " + PA.EFF_LINE) == n,
   "the view = EFF_LINE = the marked rows (%d)" % n)
live5 = [r[0] for r in con.execute("SELECT l.id FROM purchase_line l WHERE l.cur=1 ORDER BY l.id LIMIT 5")]
dead1 = [r[0] for r in con.execute("SELECT l.id FROM purchase_line l JOIN purchase_export e ON e.md5=l.source_md5 WHERE e.superseded_by IS NOT NULL LIMIT 1")]
n0 = q1("SELECT COUNT(*) FROM purchase_line l WHERE " + PA.EFF_LINE)
con.executemany("UPDATE purchase_line SET cur=NULL WHERE id=?", [(i,) for i in live5 + dead1])
ok("C9", q1("SELECT COUNT(*) FROM purchase_line l WHERE " + PA.EFF_LINE) == n0, "an unmarked row reads as before (a live one counts, a superseded one does not)")
ch, _n = PA.s989_mark(con, "walk")
ok("C10", ch == len(live5 + dead1), "the mark puts back the %d cleared rows (%d)" % (len(live5 + dead1), ch))
con.commit()
# ---- three made-up pushes through the real door, January 2027 ----
from flask import Flask                                         # noqa: E402
_C = {}


def dbg():
    if "c" not in _C:
        _C["c"] = sqlite3.connect(DB, timeout=30, check_same_thread=False)
        _C["c"].row_factory = sqlite3.Row
    return _C["c"]


def req(*roles):
    return {"user": "walk", "roles": ["checker"], "role": "checker"}, None


app = Flask("walk_s989")
app.config["PROPAGATE_EXCEPTIONS"] = True
PA.init(app, dbg, req, unit="medical", url_prefix="/finance/purchase", marg_token="walk-s989-token")
cl = app.test_client()
SUP = "WALK S989 TRADERS BAREILLY"


def line(bill, day, item, qty, net, sup=True):
    d = dict(bill_no=bill, bill_date=day, item=item, packing="10'S", batch="WB1", expiry="12/28", tax=5, qty=qty, free=0,
             rate_p=net // max(qty, 1), discount_pct=0, amount_p=net, net_rate_p=net // max(qty, 1), net_amount_p=net,
             loose_qty=0, purchase_rate_p=net // max(qty, 1), direction="PURCHASE")
    if sup:
        d["supplier"] = SUP
    return d


def push(typ, md5, stamp, rows, pf="2027-01-01", pt="2027-01-31"):
    r = cl.post("/finance/purchase/api/push", headers={"X-Finance-Marg": "walk-s989-token"},
                data=json.dumps(dict(type=typ, md5=md5, period_from=pf, period_to=pt, export_stamp=stamp,
                                     file="walk_s989_%s.xls" % typ, rows=rows)), content_type="application/json")
    return r.status_code, r.get_json()


def jan():
    c = dbg()
    return [dict(r) for r in c.execute("SELECT l.bill_no, l.item, l.net_amount_p, e.type, e.export_stamp FROM purchase_line l JOIN purchase_export e "
                                       "ON e.md5=l.source_md5 WHERE l.month='2027-01' AND " + PA.EFF_LINE + " ORDER BY l.bill_no, l.item, l.id")]


con.close()
SUP2 = "WALK S989 MEDICOS BAREILLY"


def bill(sup, bno, day, amt):
    return dict(supplier=sup, bill_no=bno, bill_date=day, cash_p=0, credit_p=amt)


r0 = cl.post("/finance/purchase/api/push", headers={"X-Finance-Marg": "walk-s989-token"},
             data=json.dumps(dict(type="BILLWISE", md5="d" * 32, period_from="2027-01-01", period_to="2027-01-31", export_stamp="20270201-090000",
                                  file="walk_s989_BILLWISE.xls", rows=[bill(SUP, "W1", "2027-01-05", 15000), bill(SUP, "W2", "2027-01-09", 4000),
                                                                       bill(SUP, "W3", "2027-01-12", 900), bill(SUP, "W5", "2027-01-15", 700),
                                                                       bill(SUP2, "W5", "2027-01-15", 1200)])), content_type="application/json")
ok("P0", r0.status_code == 200 and (r0.get_json() or {}).get("stored"), "the bill statement of January 2027 (W5 a number both suppliers used that day)")
s, b = push("ITEMWISE", "a" * 32, "20270201-100000", [
    line("W1", "2027-01-05", "WALKCAP A", 10, 10000), line("W1", "2027-01-05", "WALKCAP B", 5, 5000),
    line("W2", "2027-01-09", "WALKTAB C", 2, 2000), line("W2", "2027-01-09", "WALKTAB C", 2, 2000),
    line("W3", "2027-01-12", "WALKGEL D", 1, 900), line("W5", "2027-01-15", "WALKSYP E", 1, 700)])
J = [x for x in jan() if x["bill_no"] != "W5"]
ok("P1", s == 200 and b.get("stored") and len(J) == 5 and sum(1 for x in J if x["bill_no"] == "W2") == 2,
   "item-wise 01-31 Jan: %d current rows (Marg's own repeat on W2 kept twice)" % len(J))
s, b = push("BILLITEMWISE", "b" * 32, "20270202-100000", [
    line("W1", "2027-01-05", "WALKCAP A 10S", 10, 10500, sup=False), line("W1", "2027-01-05", "WALKCAP B 10S", 5, 5000, sup=False),
    line("W2", "2027-01-09", "WALKTAB C 10S", 2, 2000, sup=False), line("W2", "2027-01-09", "WALKTAB C 10S", 2, 2000, sup=False),
    line("W5", "2027-01-15", "WALKSYP E", 1, 700, sup=False), line("W5", "2027-01-15", "WALKDROPS F 10ML", 1, 1200, sup=False)])
w5 = [x for x in jan() if x["bill_no"] == "W5"]
J = [x for x in jan() if x["bill_no"] != "W5"]
w1 = [x for x in J if x["bill_no"] == "W1"]
ok("P2", s == 200 and b.get("stored") and len(J) == 5 and all(x["type"] == "ITEMWISE" for x in J) and sum(x["net_amount_p"] for x in w1) == 15000,
   "bill-item-wise over it: every bill keeps its item-wise copy (W1 Rs 150) -- %d current; the old fold: %d" % (
       len(J), len([1 for _ in dbg().execute("SELECT 1 FROM purchase_line l WHERE l.month='2027-01' AND " + OLD_EFF)])))
s, b = push("ITEMWISE", "c" * 32, "20270203-100000", [
    line("W1", "2027-01-05", "WALKCAP A", 10, 10600), line("W1", "2027-01-05", "WALKCAP B", 5, 5000), line("W3", "2027-01-12", "WALKGEL D", 1, 950)])
J = [x for x in jan() if x["bill_no"] != "W5"]
w1 = [x for x in J if x["bill_no"] == "W1"]
ok("P3", s == 200 and b.get("stored") and len(J) == 5 and all(x["export_stamp"] == "20270203-100000" for x in w1 + [x for x in J if x["bill_no"] == "W3"])
   and [x["type"] for x in J if x["bill_no"] == "W2"] == ["BILLITEMWISE", "BILLITEMWISE"] and sum(x["net_amount_p"] for x in w1) == 15600,
   "a newer item-wise without W2 (the first superseded): W1 + W3 from it, W2 now only in the bill-item-wise -- kept from it; %d current" % len(J))
ok("P6", sorted((x["item"], x["type"]) for x in w5) == [("WALKDROPS F 10ML", "BILLITEMWISE"), ("WALKSYP E", "ITEMWISE")],
   "W5 shared by two suppliers: the first's item-wise line, and the second's line only the bill-item-wise report carries is NOT lost (%s)" % (
       ", ".join("%s/%s" % (x["item"], x["type"][:4]) for x in w5)))
# P7 (second look MUST): February -- the statement carries only A's F5; item-wise A's F5; bill-item-wise A's and B's F5 (no supplier, pack in
# the names); then a statement with both. B's line, filed under A at the store, is never lost.
F = ("2027-02-01", "2027-02-28")
push("BILLWISE", "e" * 32, "20270301-090000", [bill(SUP, "F5", "2027-02-10", 1200)], *F)
push("ITEMWISE", "f" * 32, "20270301-100000", [line("F5", "2027-02-10", "WALKSYP E", 1, 700), line("F5", "2027-02-10", "WALKGEL K", 3, 500)], *F)
push("BILLITEMWISE", "1" * 32, "20270301-110000", [line("F5", "2027-02-10", "WALKSYP E 100ML", 1, 700, sup=False),
                                                   line("F5", "2027-02-10", "WALKDROPS F 10ML", 3, 1200, sup=False)], *F)
s7, _b7 = push("BILLWISE", "2" * 32, "20270302-090000", [bill(SUP, "F5", "2027-02-10", 1200), bill(SUP2, "F5", "2027-02-10", 1200)], *F)
f5 = [dict(r) for r in dbg().execute("SELECT l.item, l.net_amount_p FROM purchase_line l WHERE l.month='2027-02' AND " + PA.EFF_LINE + " ORDER BY l.item")]
ok("P7", s7 == 200 and sorted(x["item"] for x in f5) == ["WALKDROPS F 10ML", "WALKGEL K", "WALKSYP E"] and sum(x["net_amount_p"] for x in f5) == 2400,
   "B's line the store filed under A's bill of the same number is kept, though A's bill has a line of the same quantity (Rs %.0f for the bills' Rs 24)" % (
       sum(x["net_amount_p"] for x in f5) / 100.0))
# P8 (second look SHOULD): one supplier uses the same number in March and again in April (a new year's numbering): both bills keep their lines
for (pf, pt, day, it, amt, tag) in (("2027-03-01", "2027-03-31", "2027-03-02", "WALKCAP G", 500, "6"), ("2027-04-01", "2027-04-30", "2027-04-20", "WALKCAP H", 800, "7")):
    push("BILLWISE", tag * 32, pt.replace("-", "")[:6] + "30-090000", [bill(SUP, "M1", day, amt)], pf, pt)
    push("ITEMWISE", tag.upper() * 31 + "a", pt.replace("-", "")[:6] + "30-100000", [line("M1", day, it, 1, amt)], pf, pt)
    push("BILLITEMWISE", tag * 31 + "b", pt.replace("-", "")[:6] + "30-110000", [line("M1", day, it + " 10S", 1, amt, sup=False)], pf, pt)
m1 = [dict(r) for r in dbg().execute("SELECT l.item, l.line_type FROM purchase_line l WHERE l.bill_no='M1' AND l.bill_date>='2027-03-01' AND "
                                     + PA.EFF_LINE + " ORDER BY l.item")]
ok("P8", [(x["item"], x["line_type"]) for x in m1] == [("WALKCAP G", "ITEMWISE"), ("WALKCAP H", "ITEMWISE")],
   "the same number in two months: both item-wise lines kept, both bill-item-wise copies dropped (%d current; the store itself files both "
   "under the newer date -- not this kit's)" % len(m1))
# P9: the same item and quantity under a number reused in May and June: both item-wise lines are purchases, never one dropped as the other's copy
for (pf, pt, day, tag) in (("2027-05-01", "2027-05-31", "2027-05-04", "8"), ("2027-06-01", "2027-06-30", "2027-06-08", "9")):
    push("BILLWISE", tag * 32, pt.replace("-", "")[:6] + "30-090000", [bill(SUP, "R1", day, 600)], pf, pt)
    push("ITEMWISE", tag * 31 + "c", pt.replace("-", "")[:6] + "30-100000", [line("R1", day, "WALKCAP J", 2, 600)], pf, pt)
    push("BILLITEMWISE", tag * 31 + "d", pt.replace("-", "")[:6] + "30-110000", [line("R1", day, "WALKCAP J 10S", 2, 600, sup=False)], pf, pt)
r1 = [dict(r) for r in dbg().execute("SELECT l.line_type FROM purchase_line l WHERE l.bill_no='R1' AND " + PA.EFF_LINE)]
ok("P9", sorted(x["line_type"] for x in r1) == ["ITEMWISE", "ITEMWISE"],
   "the same item and quantity under a reused number in two months: both purchases kept, the bill-item-wise copies dropped (%d current)" % len(r1))
# P10 (re-look MUST): a July bill R2 that only July's bill-item-wise export carries (dated after the item-wise period, like August's 27/30/31),
# then an August bill R2 with the same item and quantity in both August reports -- the store files both under the newer date: 2 purchases
push("BILLWISE", "ab" * 16, "20270801-090000", [bill(SUP, "R2", "2027-07-29", 450)], "2027-07-01", "2027-07-31")
push("ITEMWISE", "ac" * 16, "20270726-100000", [line("X9", "2027-07-03", "WALKCAP Z", 1, 100)], "2027-07-01", "2027-07-25")
push("BILLITEMWISE", "ad" * 16, "20270801-110000", [line("R2", "2027-07-29", "WALKCAP K 10S", 3, 450, sup=False)], "2027-07-01", "2027-07-31")
push("BILLWISE", "ae" * 16, "20270901-090000", [bill(SUP, "R2", "2027-08-10", 450)], "2027-08-01", "2027-08-31")
push("ITEMWISE", "af" * 16, "20270901-100000", [line("R2", "2027-08-10", "WALKCAP K", 3, 450)], "2027-08-01", "2027-08-31")
push("BILLITEMWISE", "a0" * 16, "20270901-110000", [line("R2", "2027-08-10", "WALKCAP K 10S", 3, 450, sup=False)], "2027-08-01", "2027-08-31")
r2 = [dict(r) for r in dbg().execute("SELECT l.line_type FROM purchase_line l WHERE l.bill_no='R2' AND " + PA.EFF_LINE)]
ok("P10", sorted(x["line_type"] for x in r2) == ["BILLITEMWISE", "ITEMWISE"],
   "a bill only one month's bill-item-wise report carries, beside the next month's same item under the reused number: both purchases kept (%d current)" % len(r2))
c = dbg()
ok("P4", c.execute("SELECT superseded_by FROM purchase_export WHERE md5=?", ("a" * 32,)).fetchone()[0] == "c" * 32
   and c.execute("SELECT COUNT(*) FROM purchase_line WHERE source_md5=? AND cur<>0", ("a" * 32,)).fetchone()[0] == 0,
   "the first item-wise is superseded by the third and none of its rows is current")
ok("P5", PA.s989_check(c)["_double"] == 0 and PA.s989_mark(c, "walk")[0] == 0, "after the pushes: no bill with two current exports; the mark holds")
c.rollback()
print("WALK %d/%d" % (sum(R), len(R)))
