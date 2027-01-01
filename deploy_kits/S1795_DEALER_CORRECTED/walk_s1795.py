#!/usr/bin/env python3
"""walk_s1795.py <finance folder> <a COPY of finance.db> -- S1795 through the real matching pass, on made-up bills. RESULT n/n; the file before is the control (red)."""
import os, shutil, sqlite3, sys, tempfile
R = os.path.abspath(sys.argv[1]); T = tempfile.mkdtemp(); D, A = T + "/f.db", T + "/assets.db"; shutil.copy(sys.argv[2], D); os.environ["ASSETS_DB"] = A
sys.path.insert(0, R); os.chdir(R); sys.dont_write_bytecode = True
import purchase_app as pa; pa._assets_db = A
import scan_gayab as G, scan_register as S
con = sqlite3.connect(D); con.row_factory = sqlite3.Row; bad = tot = 0
def ck(w, ok, x=""):
    global bad, tot
    tot += 1; bad += not ok; print("%s  %s%s" % ("ok  " if ok else "FAIL", w, "" if ok else " -- %s" % (x,)))
ac = sqlite3.connect(A); ac.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, stamp_no,vendor,bill_no,bill_date,total_amount,submitted_at,created_at,ocr_status,dup_of,bill_month,lane,status,kind)")
def paper(i, ven, no, rs): ac.execute("INSERT INTO bills VALUES (?,?,?,?,?,?,?,?,'read',NULL,NULL,'pharmacy','captured','Pharmacy')", (i, "B-%d" % i, ven, no, "2026-12-28", rs, "2026-12-28 18:37", "2026-12-28 13:07:00")); ac.commit()
G.ensure(con); con.execute("DELETE FROM s1253_gayab")
pat = dict(con.execute("SELECT b.* FROM purchase_bill b WHERE " + pa.EFF_BILL + " ORDER BY b.bill_date DESC LIMIT 1").fetchone()); lp = dict(con.execute("SELECT * FROM purchase_scan_link LIMIT 1").fetchone())
con.execute("DELETE FROM purchase_scan_link")
def bill(i, sup, no, rs, live=True):
    b = dict(pat, id=i, supplier=sup, supplier_norm=S.sup_norm(sup), bill_no=no, bill_date="2026-12-28", month="2026-12", amount_p=rs * 100, verdict=None, scan_bill_id=None)
    if not live: b.update(bw_md5="gone", sw_md5="gone")
    con.execute("INSERT INTO purchase_bill (%s) VALUES (%s)" % (",".join(b), ",".join("?" * len(b))), list(b.values())); con.commit()
def link(bid, sid): x = dict(lp, bill_id=bid, asset_bill_id=sid, grade="EXACT"); con.execute("INSERT INTO purchase_scan_link (%s) VALUES (%s)" % (",".join(x), ",".join("?" * len(x))), list(x.values())); con.commit()
# 1: keyed under Shraddha, now under Deepam.  2: truly gone from the report.  3: gone, and another dealer happens to have that number, another amount.  4: gone, and the twin has its own scan
bill(9000001, "SHRADDHA MEDICOSE", "99920", 10641, False); bill(9000002, "DEEPAM PHARMA", "99920", 10641); paper(700001, "DEEPAM PHARMA", "A99920", 10641); link(9000001, 700001)
bill(9000003, "KEDAR PHARMACEUTICAL", "88301", 2411, False); paper(700003, "KEDAR PHARMACEUTICAL", "88301", 2411); link(9000003, 700003)
bill(9000005, "KEDAR PHARMACEUTICAL", "77302", 3411, False); bill(9000006, "DEEPAM PHARMA", "77302", 3999); paper(700005, "KEDAR PHARMACEUTICAL", "77302", 3411); link(9000005, 700005)
bill(9000007, "KEDAR PHARMACEUTICAL", "66303", 4411, False); bill(9000008, "DEEPAM PHARMA", "66303", 4411); paper(700007, "KEDAR PHARMACEUTICAL", "66303", 4411); paper(700008, "DEEPAM PHARMA", "66303", 4411); link(9000007, 700007); link(9000008, 700008)
con.execute("INSERT INTO s1253_gayab (bill_id, scan, supplier_norm, bill_no, bill_date, amount_p, since) VALUES (9000001,700001,'SHRADDHA MEDICOSE','99920','2026-12-28',1064100,'2027-01-01T21:00:00')"); con.commit()      # an older pass has already called it gone
pa._rematch(con, "walk"); con.commit()
L = {r[0]: r[1] for r in con.execute("SELECT bill_id, asset_bill_id FROM purchase_scan_link")}; Q = {r["bill_id"] for r in G.gayab_rows(con)}
ck("the dealer corrected in Marg: the paper moves to the corrected bill", L.get(9000002) == 700001 and 9000001 not in L, L)
ck("and Amir is not asked where the old entry went", 9000001 not in Q, Q)
ck("a bill truly gone keeps its paper, and is asked about, as before", L.get(9000003) == 700003 and 9000003 in Q, (L, Q))
ck("the same number with another amount is no correction", L.get(9000005) == 700005 and 9000005 in Q, (L, Q))
ck("a bill that has its own paper is never given a second", L.get(9000008) == 700008 and L.get(9000007) == 700007, L)
pa._rematch(con, "walk"); con.commit(); ck("a second pass changes nothing", {r[0]: r[1] for r in con.execute("SELECT bill_id, asset_bill_id FROM purchase_scan_link")} == L)
print("RESULT %d/%d" % (tot - bad, tot)); sys.stdout.flush(); os._exit(1 if bad else 0)
