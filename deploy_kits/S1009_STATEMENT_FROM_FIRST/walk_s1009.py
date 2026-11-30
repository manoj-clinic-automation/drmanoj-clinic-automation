#!/usr/bin/env python3
"""walk_s1009.py -- the walk of kit S1009_STATEMENT_FROM_FIRST on a COPY of finance.db (never the live file).
usage: walk_s1009.py <dir with the TO .py files> <bundle finance dir (the rest)> <finance.db copy>
Exit 0 only when every check passes. Writes only into its own copies. Made-up scans only (no assets.db is read)."""
import json, os, shutil, sqlite3, sys, tempfile, datetime as dt

_HERE = os.path.dirname(os.path.abspath(__file__))              # never import from the kit folder: only from the layout
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]
TOD, REST, DBSRC = sys.argv[1], sys.argv[2], sys.argv[3]
RES = []


def ck(name, cond, info=""):
    RES.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(info)[:180]) if info and not cond else ""))


tmp = tempfile.mkdtemp(prefix="s1009walk_")
CODE = os.path.join(tmp, "finance")
shutil.copytree(REST, CODE, ignore=shutil.ignore_patterns("*.db", "*.db-*", "__pycache__", "spine"))
for f in os.listdir(TOD):
    if f.endswith(".py"):
        shutil.copy(os.path.join(TOD, f), os.path.join(CODE, f))
sys.path[:0] = [CODE]
os.environ.setdefault("ASSETS_DB", os.path.join(tmp, "no_assets.db"))


def fresh(name):
    p = os.path.join(tmp, name)
    shutil.copy(DBSRC, p)
    c = sqlite3.connect(p)
    c.row_factory = sqlite3.Row
    for tb in ("bws_month", "bws_version", "bws_mark", "bws_audit"):  # the copy as it was before the 1st, whatever the live file holds
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tb,)).fetchone():
            c.execute("DELETE FROM %s" % tb)
    c.execute("UPDATE purchase_export SET export_stamp='20261130-235900' WHERE type IN ('BILLWISE','SUPPLIERWISE') AND period_from<='2026-11-01' "
              "AND period_to>='2026-11-30' AND export_stamp>'20261130-235900'")   # a month-end report already in: taken 'on the last day' here
    c.commit()
    return c


def fin():
    print("S1009 walk %d/%d" % (sum(1 for _n, ok in RES if ok), len(RES)))
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if RES and all(ok for _n, ok in RES) else 1)


def _hook(et, ev, tb):                                          # a crash is a FAIL with the count line, never a silent stop
    import traceback
    traceback.print_exception(et, ev, tb)
    ck("Z the walk ran to its end", False, repr(ev))
    fin()


sys.excepthook = _hook
try:
    import purchase_statement as P
    import purchase_app as PA
except Exception as e:                                          # noqa: BLE001
    ck("A0 the modules import", False, repr(e))
    fin()

M = "2026-11"
SCANS = []
P.unentered_scans = lambda con, month: [dict(x) for x in SCANS]  # made-up scans (the walk never reads assets.db)


def month_end_export(con, stamp="20261203-100000", period_to="2026-11-30"):
    """A month-end bill-wise report: a copy of November's live one, taken after the month, every live November bill carried by it."""
    old = con.execute("SELECT md5 FROM purchase_export WHERE type='BILLWISE' AND superseded_by IS NULL AND period_from='2026-11-01' "
                      "ORDER BY export_stamp DESC LIMIT 1").fetchone()[0]
    cols = [r[1] for r in con.execute("PRAGMA table_info(purchase_export)")]
    row = dict(con.execute("SELECT * FROM purchase_export WHERE md5=?", (old,)).fetchone())
    new = "walk1009" + __import__("hashlib").md5(stamp.encode()).hexdigest()[:24]
    later = (dt.datetime.now(P.IST).replace(tzinfo=None) + dt.timedelta(minutes=5)).replace(microsecond=0).isoformat()
    row.update(md5=new, received_at=later, export_stamp=stamp, period_to=period_to, superseded_by=None)
    con.execute("INSERT INTO purchase_export (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [row[c] for c in cols])
    con.execute("UPDATE purchase_export SET superseded_by=? WHERE md5=?", (new, old))
    con.execute("UPDATE purchase_bill SET bw_md5=? WHERE bw_md5=?", (new, old))
    con.commit()
    return new


def add_bill(con, like_id, md5, bill_no, supplier, amount_p, date="2026-11-27"):
    b = dict(con.execute("SELECT * FROM purchase_bill WHERE id=?", (like_id,)).fetchone())
    bc = [c for c in b if c != "id"]
    b.update(bill_no=bill_no, supplier=supplier, supplier_norm=supplier, amount_p=amount_p, bw_md5=md5, sw_md5=None, bill_date=date, month=M)
    cur = con.execute("INSERT INTO purchase_bill (%s) VALUES (%s)" % (",".join(bc), ",".join("?" * len(bc))), [b[c] for c in bc])
    con.commit()
    return cur.lastrowid


# ---------------------------------------------------------------- A: November from 01-Dec, with scans, then Marg's month-end report
con = fresh("a.db")
ck("A1 selftest", P.selftest())
P.TODAY = dt.date(2026, 12, 1)
P.ensure(con)
cols = {r[1] for r in con.execute("PRAGMA table_info(bws_month)")}
ck("A2 the new columns are added", {"proved_at", "proved_md5", "rec_scans_json"} <= cols, cols)
ck("A3 no whole-month report on this copy (made so)", P.month_export(con, M) is None)
s = P.summary(con, M)
n_eff = con.execute("SELECT COUNT(*) FROM purchase_bill b WHERE b.month=? AND " + PA.EFF_BILL, (M,)).fetchone()[0]
ck("A4 version 1 on 01-Dec WITHOUT Amir's month-end report", s["stage"] == "reception" and s["ver"] == 1 and len(s["rows"]) == n_eff and n_eff > 0,
   (s["stage"], s["ver"], len(s["rows"]), n_eff))
ck("A5 not proved yet; ready stamped", (not s["proved"]) and s["mrow"].get("ready_at"))
pl = P.payload(con, M, "reception", "walk")
ck("A6 reception may mark on the 1st", pl["can_mark"] and pl["proved"] is False)
ck("A7 the lock: reception first", "reception has not finished" in P.gate_reason(con, M), P.gate_reason(con, M))
ck("A8 no export ask on the 1st or 2nd", P.export_asks(con) == [])
P.TODAY = dt.date(2026, 12, 2)
ck("A8b ... nor on the 2nd", P.export_asks(con) == [])
P.TODAY = dt.date(2026, 12, 3)
ea = P.export_asks(con)
ck("A9 from the 3rd Amir is asked for the month-end report", len(ea) == 1 and ea[0]["kind"] == "export_ask" and ea[0]["month"] == M, ea)
al = P.amir_lines(con)
card = P.amir_card(al)
ck("A10b the ask never holds his day's tick", all(x.get("amir_said") == "marg_right" for x in ea))
ck("A10 his card: the ask alone, no mark door", "Bill-wise report: Marg se export karein" in card and "01-11-2026" in card and "30-11-2026" in card
   and "data-bws=" not in card, card[:200])
P.TODAY = dt.date(2026, 12, 1)
ck("A11 the running month is not made", P.summary(con, M)["ver"] == 1 and "from the 1st of next month" in P.owner_card(con, "2026-12"))

rows = s["rows"]
live_ids = [r["id"] for r in rows if r["amount_p"] > 0]
link_asset = 990004
SCANS[:] = [dict(id=990001, stamp="27-11 10:01", vendor="ALPHA ONE PHARMA", bill_no="WS-1", amount_p=500000, amount="5,000", day="2026-11-27"),
            dict(id=990002, stamp="27-11 10:02", vendor="BRAVO TWO PHARMA", bill_no="WS-2", amount_p=300000, amount="3,000", day="2026-11-27"),
            dict(id=990003, stamp="28-11 11:00", vendor="CHARLIE THREE", bill_no="WS-3", amount_p=None, amount="", day="2026-11-28"),
            dict(id=link_asset, stamp="29-11 12:00", vendor="", bill_no="", amount_p=200000, amount="2,000", day="2026-11-29")]
pl = P.payload(con, M, "reception", "walk")
ck("A12 the scans show as their own group", len(pl["scans"]) == 4)
ok, msg, _c = P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=1))
mr = P.summary(con, M)["mrow"]
ck("A13 reception finishes; the scans in front of it are kept", ok and len(json.loads(mr.get("rec_scans_json") or "[]")) == 4, msg)
ok, msg, _c = P.act(con, "darpan", "darpan", dict(month=M, action="ok"))
s = P.summary(con, M)
g = P.gate_reason(con, M)
ck("A14 Darpan's ok: stage 'proof', step 1 NOT done, the lock waits for Marg's report", ok and s["stage"] == "proof" and not s["mrow"]["step1_done_at"]
   and "Marg's month-end bill-wise report" in g and "(Amir)" in g, (s["stage"], g))
oc = P.owner_card(con, M)
ck("A15 his card says it waits for Marg's report", "bill-wise report to prove the list (Amir)" in oc and "made from the 1st" in oc, oc[:300])
ck("A16 reception's page tells the same (Hindi)", "अब Marg की महीने की पूरी रिपोर्ट" in P.staff_page())
try:
    _can, _why = PA._lock_gate(con, M, PA._month_summary(con, M))
    ck("A16b the ONE lock gate refuses and names Marg's report first", (not _can) and _why and "Marg's month-end bill-wise report" in _why[0], _why[:2])
except Exception as e:                                          # noqa: BLE001
    ck("A16b the ONE lock gate refuses and names Marg's report first", False, repr(e))

# an export taken ON the last day proves nothing
new0 = month_end_export(con, stamp="20261130-190000")
s = P.summary(con, M)
ck("A17 a report taken ON the last day is not the proof", s["stage"] == "proof" and not s["proved"])

# Marg's month-end report: the scans' bills arrive, one bill new to everyone
new = month_end_export(con, stamp="20261203-100000")
b1 = add_bill(con, live_ids[0], new, "WS-1", "ALPHA ONE PHARMA PVT LTD", 500050)      # Rs 0.50 off: the same
b1d = add_bill(con, live_ids[0], new, "WS-1", "ALPHA ONE PHARMA PVT LTD", 500000, date="2026-11-28")     # the same bill keyed twice: the scan is spent -> reception
b2 = add_bill(con, live_ids[0], new, "WS-2", "BRAVO TWO PHARMA", 310000)              # Rs 100 off: back to reception
b3 = add_bill(con, live_ids[0], new, "WS-3", "CHARLIE THREE", 120000)                # the scan had no amount: back to reception
b4 = add_bill(con, live_ids[0], new, "M-4400", "DELTA FOUR AGENCIES", 200000)         # the scan's own link, another bill no.: the same
b5 = add_bill(con, live_ids[0], new, "WN-9", "WALK NINE", 90000)                     # no scan: back to reception
b6 = add_bill(con, live_ids[0], new, "WS-2", "ECHO SIX", 300000)                      # another dealer's bill with a scanned bill no. + amount -> reception
b7 = add_bill(con, live_ids[0], new, "WS-3", "CHARLIE THREE", -120000, date="2026-11-29")               # a return with a scanned bill no. -> reception
con.execute("CREATE TABLE IF NOT EXISTS purchase_scan_link (bill_id INTEGER, asset_bill_id INTEGER, grade TEXT, matched_on TEXT, linked_at TEXT)")
con.execute("INSERT INTO purchase_scan_link (bill_id, asset_bill_id, grade, matched_on, linked_at) VALUES (?,?,?,?,?)", (b4, link_asset, "A", "walk", "x"))
con.commit()
SCANS[:] = []                                                   # in Marg now: no longer 'scanned, not yet entered'
s = P.summary(con, M)
again = sorted(json.loads(s["mrow"].get("recheck_json") or "[]"))
ck("A18 a new version, proved by the report", s["ver"] == 2 and s["proved"] and s["mrow"].get("proved_md5") == new, (s["ver"], s["proved"]))
ck("A19 back to reception: ONLY the differing / unseen bills (twice keyed, other dealer, return included)", s["stage"] == "reception"
   and again == sorted([b1d, b2, b3, b5, b6, b7]), (s["stage"], again, [b1, b4]))
car = con.execute("SELECT detail FROM bws_audit WHERE action='bws_carried'").fetchall()
ck("A20 the scan bills that agree are carried (link and bill no.), audited", car and sorted(json.loads(car[-1][0])["ids"]) == sorted([b1, b4]), car)
ck("A21 the lock names reception again", "6 bills" in P.gate_reason(con, M), P.gate_reason(con, M))
P.TODAY = dt.date(2026, 12, 4)
ck("A22 the export ask is gone once the report is in", P.export_asks(con) == [] and all(x["kind"] != "export_ask" for x in P.amir_lines(con)))
P.TODAY = dt.date(2026, 12, 1)
P.act(con, "reception", "Walk", dict(month=M, action="mark", bill_id=b2, kind="amount", value="3,000"))
ok, _m, _c = P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=2))
ok2, _m2, _c2 = P.act(con, "darpan", "darpan", dict(month=M, action="ok"))
s = P.summary(con, M)
ck("A23 one Marg mark open: stage marks, with Amir", ok and ok2 and s["stage"] == "marks" and "1 with Amir" in P.gate_reason(con, M), (s["stage"], P.gate_reason(con, M)))
mid = con.execute("SELECT id FROM bws_mark WHERE bill_id=?", (b2,)).fetchone()[0]
P.act(con, "owner", "manoj", dict(month=M, action="accept", mark_id=mid))
s = P.summary(con, M)
ck("A24 proved + every mark closed: step 1 DONE, the lock asks nothing", s["stage"] == "done" and s["mrow"]["step1_done_at"] and P.gate_reason(con, M) == "",
   (s["stage"], P.gate_reason(con, M)))
ck("A25 his card: proved by Marg's month-end report", "proved by Marg" in P.owner_card(con, M))
ck("A26 the print: FINAL LIST", "FINAL LIST" in P.print_html(con, M))
con.close()

# ---------------------------------------------------------------- B: October's shape -- the report brings nothing new
con = fresh("b.db")
P.TODAY = dt.date(2026, 12, 1)
P.ensure(con)
SCANS[:] = []
s = P.summary(con, M)
P.act(con, "reception", "Walk", dict(month=M, action="finalise", ver=s["ver"]))
P.act(con, "darpan", "darpan", dict(month=M, action="ok"))
ck("B1 checked before the report: waits for the proof", P.summary(con, M)["stage"] == "proof")
month_end_export(con)
s = P.summary(con, M)
ck("B2 the same bills in Marg's report: no new version, proved, DONE", s["ver"] == 1 and s["proved"] and s["stage"] == "done" and P.gate_reason(con, M) == "",
   (s["ver"], s["stage"]))
ck("B3 no bill sent back", not json.loads(s["mrow"].get("recheck_json") or "[]"))
month_end_export(con, stamp="20261205-090000")
s = P.summary(con, M)
ck("B4 a newer month-end report proves again (its own md5), still done", s["stage"] == "done" and s["mrow"]["proved_md5"] == P.month_export(con, M)["md5"])
con.close()

# ---------------------------------------------------------------- C: a caller's open transaction never gets a version or a column
con = fresh("c.db")
P.TODAY = dt.date(2026, 12, 1)
con.execute("CREATE TABLE IF NOT EXISTS walk_t (x INTEGER)")
con.commit()
cols0 = {r[1] for r in con.execute("PRAGMA table_info(bws_month)")}
nv0 = con.execute("SELECT COUNT(*) FROM bws_version").fetchone()[0] if cols0 else 0
con.execute("INSERT INTO walk_t VALUES (1)")
g = P.gate_reason(con, M)
still = con.in_transaction
cols_in = {r[1] for r in con.execute("PRAGMA table_info(bws_month)")}
con.rollback()
ck("C1 read only inside a caller's transaction: nothing committed, no column added, no version", still and g.startswith("the staff paper check")
   and con.execute("SELECT COUNT(*) FROM walk_t").fetchone()[0] == 0 and (("proved_md5" in cols_in) == ("proved_md5" in cols0))
   and {r[1] for r in con.execute("PRAGMA table_info(bws_month)")} == cols0
   and (con.execute("SELECT COUNT(*) FROM bws_version").fetchone()[0] if cols0 else 0) == nv0, (still, g, sorted(cols_in ^ cols0)))
P.ensure(con)
P.ensure(con)
ck("C2 ensure twice: the columns once, no error", {"proved_at", "proved_md5", "rec_scans_json"} <= {r[1] for r in con.execute("PRAGMA table_info(bws_month)")})
con.close()
fin()
