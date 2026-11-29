"""walk_s990.py <lib dir> <a COPY of finance.db> -- S990_PURCHASE_LINE_READERS' walk. Writes only to the copy (S989's mark, as the service does).
The Hub's order-line panel lists each Marg line once (the copy of record) and loses no bill; the returns tracker's line quantities per
return bill are read once. Last line: WALK passed/total."""
import os, re, sys, sqlite3
LIB, DB = sys.argv[1], sys.argv[2]
sys.path.insert(0, LIB)
os.environ.setdefault("ASSETS_DB", "/nonexistent/s990_assets.db")
R = []


def ok(name, cond, info=""):
    R.append(bool(cond))
    print("%s  %s %s" % ("PASS" if cond else "FAIL", name, info))


import purchase_app as PA                                      # noqa: E402
import hub_panels as HP                                        # noqa: E402
con = sqlite3.connect(DB, timeout=30)
con.row_factory = sqlite3.Row
PA._ensure(con)                                                # S989's column and marks, as at the service's start
LIVE = "EXISTS (SELECT 1 FROM purchase_export e WHERE e.superseded_by IS NULL AND e.md5=l.source_md5)"
lids = [r[0] for r in con.execute("SELECT l.id FROM purchase_order_line l WHERE COALESCE(l.billed_bill_no,'')='' ORDER BY l.id")]
shown, want, lost, extra, n_old = 0, 0, [], [], 0
for lid in lids:
    h = HP._panel_arrived(con, lid)
    m = re.search(r"since [^<]*</b> \((\d+) lines\)", h)
    if not m:
        continue
    l = dict(con.execute("SELECT l.arrived_at, l.vendor_x, o.created_at, o.supplier_norm, o.vendor FROM (SELECT *, NULL AS vendor_x FROM purchase_order_line) l "
                         "JOIN purchase_order o ON o.id=l.order_id WHERE l.id=?", (lid,)).fetchone())
    import datetime as dt
    since = str(l.get("arrived_at") or l.get("created_at") or "")[:10]
    low = (dt.date.fromisoformat(since) - dt.timedelta(days=3)).isoformat() if since else "2000-01-01"
    sn = l.get("supplier_norm") or HP._norm(l.get("vendor"))
    base = "FROM purchase_line l WHERE l.supplier_norm=? AND l.bill_date>=? AND UPPER(COALESCE(l.direction,'PURCHASE'))='PURCHASE'"
    rec = con.execute("SELECT COUNT(*) " + base + " AND l.cur=1 AND " + LIVE, (sn, low)).fetchone()[0]
    n_old += con.execute("SELECT COUNT(*) " + base, (sn, low)).fetchone()[0]
    shown += int(m.group(1))
    want += min(rec, 400)
    live_bills = {(r[0], r[1]) for r in con.execute("SELECT l.bill_no, l.bill_date " + base + " AND " + LIVE, (sn, low))}
    ids = [int(x) for x in re.findall(r'name="pl%d" value="(\d+)"' % lid, h)]
    if ids:
        got = {(r[0], r[1]) for r in con.execute("SELECT bill_no, bill_date FROM purchase_line WHERE id IN (%s)" % ",".join("?" * len(ids)), ids)}
        notcur = con.execute("SELECT COUNT(*) FROM purchase_line l WHERE id IN (%s) AND NOT (l.cur=1 AND %s)" % (",".join("?" * len(ids)), LIVE), ids).fetchone()[0]
        if notcur:
            extra.append(lid)
        if len(ids) < 60 and not live_bills <= got:
            lost.append(lid)
ok("H1", shown == want, "the order-line panels list %d Marg lines = the lines of record (was %d rows with every copy), %d panels" % (shown, n_old, len(lids)))
ok("H2", not extra, "no copy that is not the line of record on any pick list (%d panels with one)" % len(extra))
ok("H3", not lost, "no live bill missing from a pick list under 60 lines (%d panels short)" % len(lost))
kd = con.execute("SELECT COUNT(*) FROM purchase_line l WHERE l.supplier_norm='KEDAR PHARMACEUTICAL' AND l.bill_date>='2026-11-01' AND l.cur=1 AND " + LIVE).fetchone()[0]
kd0 = con.execute("SELECT COUNT(*) FROM purchase_line l WHERE l.supplier_norm='KEDAR PHARMACEUTICAL' AND l.bill_date>='2026-11-01'").fetchone()[0]
ok("H4", kd < kd0 or kd0 == 0, "KEDAR since 01-Nov: %d lines of record (rows with every copy: %d)" % (kd, kd0))
# the returns tracker: every return bill's line quantities read once
import scan_register as SR                                     # noqa: E402
minus = [dict(r) for r in con.execute("SELECT supplier_norm, bill_no, bill_date FROM purchase_bill WHERE amount_p<0")]
if not hasattr(SR, "s990_return_lines"):
    ok("S1", False, "the returns tracker has no S990 reader (the FROM file)")
else:
    same = sum(1 for mb in minus if sorted((r["item"], r["qty"]) for r in SR.s990_return_lines(con, mb)) == sorted(
        (r[0], r[1]) for r in con.execute("SELECT l.item, l.qty FROM purchase_line l WHERE l.supplier_norm=? AND lower(trim(l.bill_no))=lower(trim(?)) "
                                          "AND l.bill_date=? AND l.cur=1 AND " + LIVE, (mb["supplier_norm"], mb["bill_no"], mb["bill_date"]))))
    ok("S1", same == len(minus) and len(minus) > 0, "the returns tracker reads each return bill's lines of record (%d of %d return bills)" % (same, len(minus)))
    # a made-up second live copy (the other report) of one return bill's lines: still read once
    mb = next((m_ for m_ in minus if con.execute("SELECT COUNT(*) FROM purchase_line l WHERE l.supplier_norm=? AND l.bill_no=? AND l.bill_date=? AND l.cur=1",
                                                 (m_["supplier_norm"], m_["bill_no"], m_["bill_date"])).fetchone()[0]), None)
    if mb:
        n1 = len(SR.s990_return_lines(con, mb))
        typ = con.execute("SELECT e.type FROM purchase_line l JOIN purchase_export e ON e.md5=l.source_md5 WHERE l.supplier_norm=? AND l.bill_no=? AND l.bill_date=? AND l.cur=1",
                          (mb["supplier_norm"], mb["bill_no"], mb["bill_date"])).fetchone()[0]
        other = "BILLITEMWISE" if typ == "ITEMWISE" else "ITEMWISE"
        con.execute("INSERT INTO purchase_export (md5,type,file,period_from,period_to,export_stamp,received_at,n_rows) VALUES (?,?,?,?,?,?,?,1)",
                    ("9" * 32, other, "walk_s990", mb["bill_date"], mb["bill_date"], "20991231-000000", "2099-12-31T00:00:00"))
        cols = [r[1] for r in con.execute("PRAGMA table_info(purchase_line)") if r[1] not in ("id", "cur", "source_md5", "line_type")]
        con.execute("INSERT INTO purchase_line (%s, source_md5, line_type) SELECT %s, ?, ? FROM purchase_line l WHERE l.supplier_norm=? AND l.bill_no=? AND "
                    "l.bill_date=? AND l.cur=1" % (",".join(cols), ",".join("l." + c for c in cols)), ("9" * 32, other, mb["supplier_norm"], mb["bill_no"], mb["bill_date"]))
        PA.s989_mark(con, "walk")
        n2 = len(SR.s990_return_lines(con, mb))
        ok("S3", n1 > 0 and n2 == n1, "a return bill with a second live copy from the other report: its lines read once (%d, then %d)" % (n1, n2))
        # a database without S989's column: the old fold, never a silent empty list
        nc = sqlite3.connect(":memory:")
        nc.row_factory = sqlite3.Row
        nc.executescript("CREATE TABLE purchase_export (md5 TEXT, superseded_by TEXT); CREATE TABLE purchase_line (id INTEGER PRIMARY KEY, supplier_norm TEXT, "
                         "bill_no TEXT, bill_date TEXT, item TEXT, qty REAL, source_md5 TEXT); INSERT INTO purchase_export VALUES ('m', NULL);"
                         "INSERT INTO purchase_line VALUES (1, 'S', 'R9', '2026-11-01', 'WALKTAB R', -2, 'm');")
        ok("S4", [(r["item"], r["qty"]) for r in SR.s990_return_lines(nc, dict(supplier_norm="S", bill_no="R9", bill_date="2026-11-01"))] == [("WALKTAB R", -2.0)],
           "a database without the column: the return bill's line read on the old fold")
try:
    m1 = SR.s740_model(con)
    ok("S2", isinstance(m1, dict) and "returns" in m1, "the returns model builds (%d returns, %d flags)" % (len(m1.get("returns") or []), len(m1.get("flags") or [])))
except Exception as ex:                                        # noqa: BLE001
    ok("S2", False, "the returns model raised %s" % type(ex).__name__)
con.rollback()
print("WALK %d/%d" % (sum(R), len(R)))
