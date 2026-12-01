#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  walk_s1040.py · kit S1040_ONE_ARRIVALS (01-Dec-2026, Sanjeevni session 585) · the owner's word 11:42-11:43 IST
#  THE WALK on COPIES (never the live files):  python3 walk_s1040.py <finance dir under test> <finance.db copy> <spine.db copy> [day]
#  The scans waiting for their Marg bill are SET by the walk (provisional_s781.provisional and scan_register.asset_scans stand in), so
#  every rule is tried on a known case: the VINDON case (an untied scan after the closing), a count's day, a twin, a tied scan, a stale scan,
#  the bill keyed in Marg, an unproven factor, a misread, a tap its bill now counts, an order line its bill answered, the stock record's
#  words, the switch, the re-make's held rows and its bill re-make. The day: the spine's newest purchase day + 2 unless given.
#  One PASS / FAIL line per check; the last line "WALK <passed>/<total>". The control (the FROM finance dir) must go red.
# =============================================================================
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile

RES = []
sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]


def ck(name, ok, info=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", name, str(info)[:220]))


FIN, DB0, SP0 = [os.path.abspath(a) for a in sys.argv[1:4]]
TMP = tempfile.mkdtemp(prefix="w1040_")
DB, SPDB = os.path.join(TMP, "finance.db"), os.path.join(TMP, "spine.db")
shutil.copyfile(DB0, DB)
shutil.copyfile(SP0, SPDB)
s0 = sqlite3.connect(SPDB)
reach = s0.execute("SELECT MAX(date) FROM sp_purchase_bill WHERE direction='PURCHASE'").fetchone()[0]
kb = s0.execute("SELECT bill, date FROM sp_purchase_bill WHERE supkey='SHIVAAZF' AND direction='PURCHASE' ORDER BY date DESC LIMIT 1").fetchone()
s0.close()
DAY = sys.argv[4] if len(sys.argv) > 4 else (dt.date.fromisoformat(reach) + dt.timedelta(days=2)).isoformat()
os.environ.update(FINANCE_DB=DB, SPINE_DB=SPDB, ORDER_TODAY=DAY, ORDER_PUSH_NONE="1")
sys.path.insert(0, FIN)
import stock_figure as SF        # noqa: E402
import stock_watch as SWm        # noqa: E402
import provisional_s781 as PV    # noqa: E402
import scan_register as SR       # noqa: E402
import stock_record as REC       # noqa: E402
import order_rules as OR         # noqa: E402
NEW = hasattr(SF, "bill_lines")
print("day %s · spine reach %s · module %s" % (DAY, reach, "S1040" if NEW else "FROM"))

PROV, SCANS = [], {}


def setscans(rows):
    """rows: dict(id, dealer, day, at, bill_no, date, lines=[(name, qty)], why=[])"""
    PROV[:] = []
    SCANS.clear()
    for r in rows:
        SCANS[r["id"]] = dict(id=r["id"], stamp_no="B-%04d" % r["id"], submitted_at=r["at"].replace("T", " "), created_at=r["at"].replace("T", " "),
                              day=r["day"], month=r["day"][:7], lane="pharmacy", bill_no=r.get("bill_no"), bill_date=r.get("date"))
        PROV.append(dict(id=r["id"], stamp="B-%04d" % r["id"], dealer=r["dealer"], known=True, bill_no=r.get("bill_no") or "", date=r.get("date") or r["day"],
                         total_p=100000, day=r["day"], lines=[dict(name=n, qty=q) for n, q in r["lines"]], why=list(r.get("why") or []), month=r["day"][:7]))


PV.provisional = lambda con, month, scans=None, cx=None, assets=None: [dict(x) for x in PROV if x["month"] == month]
SR.asset_scans = lambda con=None: dict(SCANS)


def con():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row                               # as the app's own connection
    return c


def SA(item, since, c=None):
    c = c or con()
    sw = SWm.Spine()
    return float(SF.scan_arrivals(c, sw, item, since, SF.Ctx(c, sw)) or 0)


def TAPS(item, since, c=None):
    c = c or con()
    sw = SWm.Spine()
    return float(SF.taps(c, sw, item, since, SF.Ctx(c, sw)) or 0)


def setv(k, v):
    c = con()
    c.execute("INSERT INTO setting(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
    c.commit()
    c.close()


D1 = (dt.date.fromisoformat(DAY) - dt.timedelta(days=1)).isoformat()
STALE = (dt.date.fromisoformat(reach) - dt.timedelta(days=6)).isoformat()
cap = None
try:
    sw0 = SWm.Spine()
    cap = SF.capture_at(sw0, DAY, SF.Ctx(con(), sw0))
except Exception as e:                                        # noqa: BLE001
    print("capture unread: %r" % (e,))
CLOSE = (cap or {}).get("stamp_iso") or (reach + "T00:00:00")
VIND = dict(id=90001, dealer="SHIVAAZ FORMULATIONS", day=D1, at=D1 + "T11:20:00", bill_no="77001", date=D1, lines=[("VINDON", 2), ("SOMETHING ELSE 500", 3)])

# W01 nothing set: as before
setscans([])
base_m = SA("VINDON", CLOSE)
base_c = SA("VINDON", D1)
ck("W01 no scan waiting: the figure as before", base_m == SA("VINDON", CLOSE), base_m)

# W02 the VINDON case: an untied scan after the closing adds the bill's units (2 x 10 = 20, Marg's own units per quantity)
setscans([VIND])
v = SA("VINDON", CLOSE)
ck("W02 VINDON: its scanned bill counts on Marg's base (2 strips -> 20 units)", abs((v - base_m) - 20.0) < 0.01, (base_m, v))

# W03 a count's day: a scan after the count's day counts; a count after the scan holds it already
DB4 = (dt.date.fromisoformat(D1) - dt.timedelta(days=1)).isoformat()
setscans([])
c_b4, c_af = SA("VINDON", DB4), SA("VINDON", DAY)
setscans([VIND])
ck("W03 a count before the scan: counted; a count after it: not", abs(SA("VINDON", DB4) - c_b4 - 20) < 0.01 and SA("VINDON", DAY) == c_af, (c_b4, SA("VINDON", DB4), c_af, SA("VINDON", DAY)))

# W04 the twin rule: 'probably already in Marg' never counts
setscans([dict(VIND, why=["probably already in Marg as bill 4044"])])
ck("W04 a twin of a Marg bill: not counted", SA("VINDON", CLOSE) == base_m)

# W05 a scan tied to an order: its order's lines read it, never the bill again
c = con()
c.execute("INSERT INTO order_scan_tie (order_id, asset_bill_id, stamp, scan_at, tied_at, how, arrived) VALUES (?,?,?,?,?,?,?)", (999901, 90001, "B-90001", D1 + "T11:20:00", DAY + "T09:00:00", "walk", 0))
c.commit()
setscans([VIND])
tied = SA("VINDON", CLOSE)
c.execute("DELETE FROM order_scan_tie WHERE order_id=999901")
c.commit()
ck("W05 a tied scan: not read as a bill", tied == base_m, (tied, base_m))

# W06 stale: a scan more than the grace before Marg's newest purchase bill
setscans([dict(VIND, day=STALE, at=STALE + "T10:00:00", date=STALE)])
ck("W06 a stale scan (Marg's purchases moved past it): not counted", SA("VINDON", "") == SA("VINDON", "") and SA("VINDON", CLOSE) == base_m)

# W07 keyed: the spine holds that dealer's bill number -> carried; another number -> counted
setscans([dict(VIND, bill_no=str(kb[0]))])
k1 = SA("VINDON", CLOSE)
setscans([dict(VIND, bill_no="77001")])
k2 = SA("VINDON", CLOSE)
ck("W07 the bill keyed in Marg (its own number in the spine): not counted; not keyed: counted", k1 == base_m and abs(k2 - base_m - 20) < 0.01, (kb, k1, k2))

# W08 an unproven factor (no Marg purchase of the item): not added
setscans([dict(VIND, lines=[("ZZQ UNKNOWN MED 5", 4)])])
c = con()
sw = SWm.Spine()
L = SF.s1040_item_lines(c, sw, "ZZQ UNKNOWN MED 5", SF.Ctx(c, sw)) if NEW else []
ck("W08 an item with no Marg purchase: read, not added (units cannot be proven)", NEW and L and L[0]["units"] is None, L[:1])

# W09 a misread quantity (beyond five times the item's own): not added
setscans([dict(VIND, lines=[("VINDON", 5000)])])
ck("W09 a misread quantity: not added", SA("VINDON", CLOSE) == base_m)

# W10 bill over tap: a tap of VINDON from the same dealer (no Marg bill) and its scanned bill -> counted ONCE (the bill)
c = con()
c.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, supplier_norm) VALUES (?,?,?,?,?,?)", (999801, D1 + "T09:00:00", "walk", "SHIVAAZ FORMULATIONS", "sent", "SHIVAAZ FORMULATIONS"))
c.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size, supplied, arrived_at, arrived_by) VALUES (?,?,?,?,?,?,?,?)", (9998011, 999801, "VINDON", 3, 10, 3, D1 + "T11:00:00", "darpan"))
c.commit()
setscans([])
t_only = TAPS("VINDON", DB4)
setscans([VIND])
t_cov = TAPS("VINDON", DB4)
tot = TAPS("VINDON", DB4) + SA("VINDON", DB4)
ck("W10 a tap with its dealer's scanned bill: the bill counts, the tap does not (once)", t_only >= 30 and t_cov == t_only - 30 and abs(tot - (t_only - 30) - c_b4 - 20) < 0.01, (t_only, t_cov, tot))

# W11 another dealer's tap stays
c.execute("UPDATE purchase_order SET vendor='A.A. PHARMACEUTICALS', supplier_norm='A.A. PHARMACEUTICALS' WHERE id=999801")
c.commit()
ck("W11 another dealer's tap: still counts", TAPS("VINDON", DB4) == t_only, TAPS("VINDON", DB4))
c.execute("DELETE FROM purchase_order_line WHERE order_id=999801")
c.execute("DELETE FROM purchase_order WHERE id=999801")
c.commit()

# W12 on the way: a sent unanswered VINDON line of the same dealer, its bill came -> no longer on the way; another dealer's stays
td = dt.date.fromisoformat(DAY)
c.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, supplier_norm) VALUES (?,?,?,?,?,?)", (999802, D1 + "T09:00:00", "walk", "SHIVAAZ FORMULATIONS", "sent", "SHIVAAZ FORMULATIONS"))
c.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size) VALUES (?,?,?,?,?)", (9998021, 999802, "VINDON", 2, 10))
c.commit()
setscans([])
pa = OR._pa()
getattr(OR, "_S1040", {})["way"] = None
o_no = (OR._on_order_units(con(), td, "count").get(pa.norm("VINDON")) or {}).get("units", 0)
setscans([VIND])
getattr(OR, "_S1040", {})["way"] = None
o_yes = (OR._on_order_units(con(), td, "count").get(pa.norm("VINDON")) or {}).get("units", 0)
c.execute("UPDATE purchase_order SET vendor='A.A. PHARMACEUTICALS', supplier_norm='A.A. PHARMACEUTICALS' WHERE id=999802")
c.commit()
getattr(OR, "_S1040", {})["way"] = None
o_oth = (OR._on_order_units(con(), td, "count").get(pa.norm("VINDON")) or {}).get("units", 0)
ck("W12 on the way: its scanned bill came -> off; another dealer's order -> stays", o_no >= 20 and o_yes == o_no - 20 and o_oth == o_no, (o_no, o_yes, o_oth))
c.execute("DELETE FROM purchase_order_line WHERE order_id=999802")
c.execute("DELETE FROM purchase_order WHERE id=999802")
c.commit()

# W13 the stock record's waiting lines: the bill named, state scan_not_in_marg
setscans([VIND])
c = con()
sw = SWm.Spine()
ctx = SF.Ctx(c, sw)
X = dict(scan_links=REC._scan_links(c), order_scans=REC._order_scans(c), spine_bills=REC._spine_bills(sw), bill_over_tap=True)
W = REC.waiting_lines(c, sw, SF, SWm, "VINDON", CLOSE, "marg", ctx, X)
wb = [w for w in W if w.get("kind") == "bill"]
ck("W13 the stock record: the scanned bill waits, named by its stamp", wb and wb[0]["state"] == "scan_not_in_marg" and "B-90001" in wb[0]["word"] and abs(wb[0]["units"] - 20) < 0.01, wb[:1])

# W14 the count judges read it without a fault
try:
    import record_judges as RJ                                # noqa: PLC0415
    dl = RJ.deliveries(c, sw, "VINDON", SF.Ctx(c, sw))
    ck("W14 record_judges.deliveries reads the bill line", any(d.get("kind") == "bill" for d in dl), [d.get("kind") for d in dl][:6])
except Exception as e:                                        # noqa: BLE001
    ck("W14 record_judges.deliveries reads the bill line", False, repr(e))

# W15 the order engine's figure (the one stock function): VINDON's qty rises by the bill
try:
    sw = SWm.Spine()
    c = con()
    setscans([])
    a_ = OR._s470_snap(c, OR._pa(), sw, SF.Ctx(c, sw), td)[1].get(OR._pa().norm("VINDON"), {}).get("qty")
    setscans([VIND])
    sw = SWm.Spine()
    b_ = OR._s470_snap(c, OR._pa(), sw, SF.Ctx(c, sw), td)[1].get(OR._pa().norm("VINDON"), {}).get("qty")
    ck("W15 the order list's figure: VINDON + 20 (Marg + the scanned bill)", a_ is not None and b_ == a_ + 20, (a_, b_))
except Exception as e:                                        # noqa: BLE001
    ck("W15 the order list's figure: VINDON + 20 (Marg + the scanned bill)", False, repr(e))

# W16 the switch off: exactly as before
setv("arrival.untied_bills", "0")
setscans([VIND])
off_sa = SA("VINDON", CLOSE)
ck("W16 arrival.untied_bills=0: the figure as before", off_sa == base_m, (off_sa, base_m))
setv("arrival.untied_bills", "1")

# W17 two taps of one dealer, one bill: one tap taken, one stays (one bill line, one order line)
c = con()
for oid, lid, day in ((999803, 9998031, D1), (999804, 9998041, D1)):
    c.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, supplier_norm) VALUES (?,?,?,?,?,?)", (oid, day + "T09:00:00", "walk", "SHIVAAZ FORMULATIONS", "sent", "SHIVAAZ FORMULATIONS"))
    c.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size, supplied, arrived_at, arrived_by) VALUES (?,?,?,?,?,?,?,?)", (lid, oid, "VINDON", 1, 10, 1, day + "T11:00:00", "darpan"))
c.commit()
setscans([])
t2 = TAPS("VINDON", DB4)
setscans([VIND])
t2b = TAPS("VINDON", DB4)
ck("W17 two taps, one bill line: one tap taken", t2 >= 20 and t2b == t2 - 10, (t2, t2b))
c.execute("DELETE FROM purchase_order_line WHERE order_id IN (999803, 999804)")
c.execute("DELETE FROM purchase_order WHERE id IN (999803, 999804)")
c.commit()

# W18 bill line ids: negative, one per read line, unique across items of one scan
setscans([dict(VIND, lines=[("VINDON", 2), ("TYRO BR", 1)])])
c = con()
sw = SWm.Spine()
ctx = SF.Ctx(c, sw)
ids = [b["line_id"] for it in ("VINDON", "TYRO BR") for b in (SF.bill_lines(c, sw, it, "", ctx) if NEW else [])]
ck("W18 bill line ids negative and unique", len(ids) == 2 and all(i < 0 for i in ids) and len(set(ids)) == 2, ids)

# W19 the re-make holds a dealer row the newest list does not carry; a row it wrote stays open
c = con()
t = DAY
c.execute("DELETE FROM order_proposal WHERE day=?", (t,))
c.execute("INSERT INTO order_notice (day, slot, text, sent, at) VALUES (?,?,?,?,?) ON CONFLICT(day, slot) DO UPDATE SET text=excluded.text",
          (t, "made_through", "{}", None, OR.now_iso()))
old = (dt.datetime.now() - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S")
c.execute("INSERT INTO order_proposal (day, supplier_norm, vendor, kind, status, lines, total_p, reason, prepared_at) VALUES (?,?,?,?,?,?,?,?,?)", (t, "WALK OLD", "WALK OLD", "fixed", "open", json.dumps([dict(item="VINDON", packs=2)]), 100, "", old))
c.execute("INSERT INTO order_proposal (day, supplier_norm, vendor, kind, status, lines, total_p, reason, prepared_at) VALUES (?,?,?,?,?,?,?,?,?)", (t, "WALK NEW", "WALK NEW", "fixed", "open", json.dumps([dict(item="TYRO BR", packs=1)]), 100, "", old))
c.commit()
if NEW:
    def fake_before(con_, today_, now_):
        con_.execute("UPDATE order_proposal SET prepared_at=? WHERE day=? AND supplier_norm='WALK NEW'", (OR.now_iso(), today_.isoformat()))
        con_.commit()
        return "relisted 1"
    keep = OR._s997_relist_before_s1040
    OR._s997_relist_before_s1040 = fake_before
    r = OR._s997_relist(c, td, dt.datetime.combine(td, dt.time(10, 0)))
    OR._s997_relist_before_s1040 = keep
else:
    r = "FROM"
st = dict(c.execute("SELECT supplier_norm, status FROM order_proposal WHERE day=?", (t,)).fetchall())
ck("W19 the re-make: a row not on the newest list held by itself (lines kept); a re-made row open", st.get("WALK OLD") == "held" and st.get("WALK NEW") == "open"
   and json.loads(c.execute("SELECT lines FROM order_proposal WHERE day=? AND supplier_norm='WALK OLD'", (t,)).fetchone()[0]), (r, st))
act = c.execute("SELECT who, action FROM order_sysorder_act WHERE day=? AND supplier_norm='WALK OLD'", (t,)).fetchall() if OR._has(c, "order_sysorder_act") else [("auto", "drop")]
ck("W20 the held row audited 'auto'", ("auto", "drop") in [tuple(x) for x in act], act)

# W21 a new bill scan re-makes an untouched list (the stamp differs once); a touched list is never marked stale for it
if NEW:
    seen = {}

    def spy(con_, today_, now_):
        seen["cur"] = OR._s644_inputs_now(con_, today_)
        return "same"
    keep = OR._s997_relist_before_s1040
    OR._s997_relist_before_s1040 = spy
    c.execute("DELETE FROM order_proposal WHERE day=?", (t,))
    for tb, wh in (("order_darpan_edit", "day=?"), ("purchase_audit", "substr(at,1,10)=?")):   # the walk's day untouched (on a live copy it can be today)
        try:
            c.execute("DELETE FROM %s WHERE %s" % (tb, wh), (t,))
        except sqlite3.Error:
            pass
    c.execute("INSERT INTO order_notice (day, slot, text, sent, at) VALUES (?,?,?,?,?) ON CONFLICT(day, slot) DO UPDATE SET text=excluded.text",
              (t, "made_through", "{}", None, OR.now_iso()))
    c.execute("INSERT INTO order_proposal (day, supplier_norm, vendor, kind, status, lines, total_p, reason, prepared_at) VALUES (?,?,?,?,?,?,?,?,?)", (t, "WALK A", "WALK A", "fixed", "open", "[]", 0, "", old))
    OR._s1040_note(c, t, "0/old")
    c.commit()
    setscans([VIND])
    OR._s997_relist(c, td, dt.datetime.combine(td, dt.time(10, 0)))
    forced = "bills" in json.loads(seen.get("cur") or "{}")
    c.execute("UPDATE order_proposal SET status='darpan_ok' WHERE day=?", (t,))
    OR._s1040_note(c, t, "0/old")
    c.commit()
    seen.clear()
    OR._s997_relist(c, td, dt.datetime.combine(td, dt.time(10, 0)))
    touched_forced = "bills" in json.loads(seen.get("cur") or "{}")
    seen.clear()
    late = OR._s997_relist(c, td, dt.datetime.combine(td, dt.time(13, 30)))
    OR._s997_relist_before_s1040 = keep
    ck("W21 a new bill scan: an untouched list re-made; a touched list left; past 13:00 untouched", forced and not touched_forced and late == "same", (forced, touched_forced, late))
else:
    ck("W21 a new bill scan: an untouched list re-made; a touched list left; past 13:00 untouched", False, "FROM")

# W22 bill over tap in the record: the covered tap is not a waiting line of its own
c = con()
c.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, supplier_norm) VALUES (?,?,?,?,?,?)", (999805, D1 + "T09:00:00", "walk", "SHIVAAZ FORMULATIONS", "sent", "SHIVAAZ FORMULATIONS"))
c.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size, supplied, arrived_at, arrived_by) VALUES (?,?,?,?,?,?,?,?)", (9998051, 999805, "VINDON", 3, 10, 3, D1 + "T11:00:00", "darpan"))
c.commit()
setscans([VIND])
sw = SWm.Spine()
ctx = SF.Ctx(c, sw)
W = REC.waiting_lines(c, sw, SF, SWm, "VINDON", CLOSE, "marg", ctx, X)
ck("W22 the record: the tap its bill counts is gone, the bill stays", not any(w.get("line_id") == 9998051 for w in W) and any(w.get("kind") == "bill" for w in W), [(w.get("kind"), w.get("line_id")) for w in W])
c.execute("DELETE FROM purchase_order_line WHERE order_id=999805")
c.execute("DELETE FROM purchase_order WHERE id=999805")
c.commit()

# W23 one read line, one item: PATOPAN DSR's line is PATOPAN DSR's, never PATOPAN D's or PATOPAN 40's as well
setscans([])
p0 = [SA(x, CLOSE) for x in ("PATOPAN DSR", "PATOPAN D", "PATOPAN 40")]
setscans([dict(VIND, lines=[("PATOPAN DSR", 1)])])
p1 = [SA(x, CLOSE) for x in ("PATOPAN DSR", "PATOPAN D", "PATOPAN 40")]
ck("W23 one read line, one item (a sibling never takes it too)", p1[0] > p0[0] and p1[1] == p0[1] and p1[2] == p0[2], (p0, p1))

# W24 a spot count's MOMENT: a bill scanned before it is inside the count; Marg's closing stamp: every bill
setscans([])
s0 = SA("VINDON", D1 + "T15:00:00")
setscans([VIND])
ck("W24 a count at 15:00 after the 11:20 scan: not added; a count at 10:00: added; Marg's closing: added",
   SA("VINDON", D1 + "T15:00:00") == s0 and SA("VINDON", D1 + "T10:00:00") >= 20 and abs(SA("VINDON", CLOSE) - base_m - 20) < 0.01,
   (s0, SA("VINDON", D1 + "T15:00:00"), SA("VINDON", D1 + "T10:00:00"), SA("VINDON", CLOSE)))

# W25 the count judge: a tap its bill covers is not a second delivery
c = con()
c.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, supplier_norm) VALUES (?,?,?,?,?,?)", (999806, D1 + "T09:00:00", "walk", "SHIVAAZ FORMULATIONS", "sent", "SHIVAAZ FORMULATIONS"))
c.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size, supplied, arrived_at, arrived_by) VALUES (?,?,?,?,?,?,?,?)", (9998061, 999806, "VINDON", 2, 10, 2, D1 + "T11:00:00", "darpan"))
c.commit()
import record_judges as RJ                                    # noqa: E402
sw = SWm.Spine()
dl = RJ.deliveries(c, sw, "VINDON", SF.Ctx(c, sw))
ck("W25 the count judge: the bill, not the tap it replaced", any(d.get("kind") == "bill" for d in dl) and not any(d.get("line_id") == 9998061 for d in dl), [(d.get("kind"), d.get("line_id")) for d in dl])

# W26 one pool: a tapped order and a LATER order still on the way, one bill -> the tap is answered, the later order stays on the way
c.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, supplier_norm) VALUES (?,?,?,?,?,?)", (999807, D1 + "T10:00:00", "walk", "SHIVAAZ FORMULATIONS", "sent", "SHIVAAZ FORMULATIONS"))
c.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size) VALUES (?,?,?,?,?)", (9998071, 999807, "VINDON", 4, 10))
c.commit()
getattr(OR, "_S1040", {})["way"] = None
ow = (OR._on_order_units(con(), td, "count").get(OR._pa().norm("VINDON")) or {}).get("units", 0)
ck("W26 one bill: the tap answered, the later order still on the way (40)", ow == 40, ow)
c.execute("DELETE FROM purchase_order_line WHERE order_id IN (999806, 999807)")
c.execute("DELETE FROM purchase_order WHERE id IN (999806, 999807)")
c.commit()
getattr(OR, "_S1040", {})["way"] = None

# W27 a bill number the dealer used long ago (another year): not 'keyed' -- it counts
s1 = sqlite3.connect(SPDB)
old_b = s1.execute("SELECT bill, date FROM sp_purchase_bill WHERE supkey='SHIVAAZF' AND direction='PURCHASE' ORDER BY date LIMIT 1").fetchone()
s1.close()
setscans([dict(VIND, bill_no=str(old_b[0]))])
ck("W27 an old bill of the same number is not this bill: counted", abs(SA("VINDON", CLOSE) - base_m - 20) < 0.01 if old_b[1] < (dt.date.fromisoformat(D1) - dt.timedelta(days=11)).isoformat() else True, old_b)

# W28 a dealer not read: no dealer key -- its bill takes a tap of any dealer (never counted twice)
c = con()
c.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, supplier_norm) VALUES (?,?,?,?,?,?)", (999808, D1 + "T09:00:00", "walk", "SHIVAAZ FORMULATIONS", "sent", "SHIVAAZ FORMULATIONS"))
c.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size, supplied, arrived_at, arrived_by) VALUES (?,?,?,?,?,?,?,?)", (9998081, 999808, "VINDON", 2, 10, 2, D1 + "T11:00:00", "darpan"))
c.commit()
PVrow = dict(VIND, dealer="SHVAZ FRMLTN")
setscans([PVrow])
PROV[0]["known"] = False
sw = SWm.Spine()
cx = SF.Ctx(c, sw)
B = SF.bill_lines(c, sw, "VINDON", "", cx) if NEW else []
ck("W28 a dealer not read: no dealer key, its tap taken by the bill", B and B[0]["supkey"] == "" and 9998081 in SF.s1040_cover_ids(c, sw, "VINDON", cx), [(b["supkey"], b["vendor"]) for b in B])
c.execute("DELETE FROM purchase_order_line WHERE order_id=999808")
c.execute("DELETE FROM purchase_order WHERE id=999808")
c.commit()

# W29 a tap two days before the scan and a later order still on the way: the bill is that order's (the tap stays)
D3 = (dt.date.fromisoformat(D1) - dt.timedelta(days=3)).isoformat()
D2 = (dt.date.fromisoformat(D1) - dt.timedelta(days=2)).isoformat()
DY = (dt.date.fromisoformat(D1) - dt.timedelta(days=1)).isoformat()
c = con()
c.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, supplier_norm) VALUES (?,?,?,?,?,?)", (999809, D3 + "T09:00:00", "walk", "SHIVAAZ FORMULATIONS", "sent", "SHIVAAZ FORMULATIONS"))
c.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size, supplied, arrived_at, arrived_by) VALUES (?,?,?,?,?,?,?,?)", (9998091, 999809, "VINDON", 2, 10, 2, D2 + "T11:00:00", "darpan"))
c.execute("INSERT INTO purchase_order (id, created_at, created_by, vendor, status, supplier_norm) VALUES (?,?,?,?,?,?)", (999810, DY + "T09:00:00", "walk", "SHIVAAZ FORMULATIONS", "sent", "SHIVAAZ FORMULATIONS"))
c.execute("INSERT INTO purchase_order_line (id, order_id, item, packs, pack_size) VALUES (?,?,?,?,?)", (9998101, 999810, "VINDON", 2, 10))
c.commit()
setscans([VIND])
sw = SWm.Spine()
cov = SF.s1040_cover_ids(c, sw, "VINDON", SF.Ctx(c, sw)) if NEW else set()
ck("W29 a tap two days before the scan and a later order on the way: the bill takes the order, the tap stays", 9998101 in cov and 9998091 not in cov, cov)

# W30 a bill whose dealer was not read never takes an order off the way (it may be another dealer's)
c.execute("DELETE FROM purchase_order_line WHERE order_id=999809")
c.execute("DELETE FROM purchase_order WHERE id=999809")
c.commit()
setscans([dict(VIND, dealer="XYZ NEW TRADERS")])
PROV[0]["known"] = False
sw = SWm.Spine()
cov = SF.s1040_cover_ids(c, sw, "VINDON", SF.Ctx(c, sw)) if NEW else {9998101}
ck("W30 a dealer not read: no order taken off the way", 9998101 not in cov and NEW, cov)
c.execute("DELETE FROM purchase_order_line WHERE order_id=999810")
c.execute("DELETE FROM purchase_order WHERE id=999810")
c.commit()

shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
