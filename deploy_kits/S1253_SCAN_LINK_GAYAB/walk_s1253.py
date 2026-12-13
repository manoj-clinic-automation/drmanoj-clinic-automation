#!/usr/bin/env python3
# walk_s1253.py <layout dir> <finance.db COPY> -- S1253's walk. Runs on a COPY only (the copy is changed); its own small made-up assets.db
# (one scan per linked bill, read from the copy) so the pass runs anywhere and never reads the live asset app.
# Prints one line per case "OK name" / "FAIL name: why", then "WALK n/m" and "FAILS k".
import datetime as dt
import os
import sqlite3
import sys
import tempfile

LAY, DB = sys.argv[1], sys.argv[2]
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]   # never this kit's own folder
sys.path.insert(0, LAY)
for extra in ("/root/shared", "/root/marg_ingest"):
    if os.path.isdir(extra):
        sys.path.insert(1, extra)
for extra in os.environ.get("WALK_EXTRA_PATH", "").split(":"):
    if extra:
        sys.path.insert(1, extra)
os.environ.setdefault("TZ", "Asia/Kolkata")
RES = []


def case(name, ok, why=""):
    RES.append(ok)
    print(("OK %s" % name) if ok else ("FAIL %s: %s" % (name, why)))


con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
# the made-up asset app: one pharmacy scan per linked bill, exactly as the bill reads (so the links hold)
tmpd = tempfile.mkdtemp(prefix="w1253_")
adb = os.path.join(tmpd, "assets.db")
a = sqlite3.connect(adb)
a.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, vendor TEXT, bill_no TEXT, bill_date TEXT, total_amount REAL, status TEXT, "
          "ocr_status TEXT, created_at TEXT, kind TEXT, stamp_no TEXT)")
links = con.execute("SELECT l.bill_id, l.asset_bill_id, b.supplier, b.bill_no, b.bill_date, b.amount_p FROM purchase_scan_link l "
                    "JOIN purchase_bill b ON b.id=l.bill_id").fetchall()
for r in links:
    a.execute("INSERT OR IGNORE INTO bills VALUES (?,?,?,?,?,'','done',?,'Pharmacy',?)",
              (r[1], r[2], r[3], r[4], (r[5] or 0) / 100.0, (r[4] or "2026-01-01") + " 12:00:00", "B-%04d" % r[1]))
a.commit()
a.close()

import purchase_app as pa                                       # noqa: E402
pa._assets_db = adb
try:
    import scan_gayab as SG                                     # noqa: E402
except Exception as e:                                          # noqa: BLE001
    SG = None
    print("note: scan_gayab not importable here (%s)" % str(e)[:80])
import scan_ask                                                 # noqa: E402

EFF = pa.EFF_BILL
eff = [dict(r) for r in con.execute("SELECT b.id, l.asset_bill_id AS scan, b.bw_md5, b.sw_md5 FROM purchase_bill b JOIN purchase_scan_link l "
                                    "ON l.bill_id=b.id WHERE " + EFF + " ORDER BY b.id")]
if len(eff) < 2:
    print("FAIL setup: fewer than two linked live bills on the copy")
    print("WALK 0/1")
    print("FAILS 1")
    sys.exit(0)
B, B2 = eff[0], eff[1]


def gone(bid):
    con.execute("UPDATE purchase_bill SET bw_md5='0000000000000000000000000000000w', sw_md5=NULL WHERE id=?", (bid,))
    con.commit()


def back(b):
    con.execute("UPDATE purchase_bill SET bw_md5=?, sw_md5=? WHERE id=?", (b["bw_md5"], b["sw_md5"], b["id"]))
    con.commit()


def linked(bid, sid):
    return con.execute("SELECT 1 FROM purchase_scan_link WHERE bill_id=? AND asset_bill_id=?", (bid, sid)).fetchone() is not None


def gayab_open(bid):
    try:
        return con.execute("SELECT id, cleared_how FROM s1253_gayab WHERE bill_id=? ORDER BY id DESC LIMIT 1", (bid,)).fetchone()
    except sqlite3.Error:
        return None


def rematch():
    try:
        return pa._rematch(con, "walk") or {}
    except Exception as e:                                      # noqa: BLE001
        print("   rematch raised: %s" % str(e)[:160])
        return {}


# C1 -- a bill that leaves Marg's report keeps its scan, and ONE open gayab row says so
gone(B["id"])
r = rematch()
g = gayab_open(B["id"])
case("C1_keep_link", linked(B["id"], B["scan"]) and g is not None and g[1] is None,
     "link %s, gayab %r" % (linked(B["id"], B["scan"]), (tuple(g) if g else None)))
# C2 -- its scan is not put back on the 'not in Marg' list
um = [s["id"] for s in (r.get("unmatched_scans") or [])]
case("C2_not_on_enter_list", bool(r) and B["scan"] not in um, "scan %s in unmatched %s" % (B["scan"], B["scan"] in um))
# C2b -- a second pass makes no second gayab row
rematch()
n = con.execute("SELECT COUNT(*) FROM s1253_gayab WHERE bill_id=? AND cleared_at IS NULL", (B["id"],)).fetchone()[0] if g else 0
case("C2b_one_row", n == 1, "open rows %d" % n)
# C3 -- the bill back in the report: the gayab row closes by itself, the link stands
back(B)
rematch()
g = gayab_open(B["id"])
case("C3_back_closes", linked(B["id"], B["scan"]) and g is not None and g[1] == "back", "gayab %r" % ((tuple(g) if g else None),))
# C4 -- Amir's 'hata di': the link goes, and no new gayab row for that bill
gone(B["id"])
rematch()
g = gayab_open(B["id"])
ok4 = False
if SG is not None and g is not None and g[1] is None:
    SG.answer(con, g[0], "removed", "walk")
    rematch()
    g2 = con.execute("SELECT COUNT(*) FROM s1253_gayab WHERE bill_id=? AND cleared_at IS NULL", (B["id"],)).fetchone()[0]
    ok4 = (not linked(B["id"], B["scan"])) and g2 == 0
case("C4_removed_unlinks", ok4, "after 'removed': linked %s" % linked(B["id"], B["scan"]))
back(B)
# C5 -- switched off: the old unlink
offd = os.path.join(LAY, "_off")
os.makedirs(offd, exist_ok=True)
offf = os.path.join(offd, "S1253_OFF")
open(offf, "w").write("walk")
gone(B2["id"])
rematch()
ok5 = not linked(B2["id"], B2["scan"])
os.remove(offf)
back(B2)
case("C5_off_is_old", ok5 and SG is not None, "linked while off: %s" % (not ok5))
# C6 -- 'Marg mein pehle se hai': waits, then comes back flagged when a newer current report lacks it
ok6, why6 = False, "scan_gayab missing"
if SG is not None:
    fake = 990001
    SG.said(con, fake, "walk")
    w, nf = SG.said_state(con)
    before = fake in w and fake not in nf
    later = (dt.datetime.now() + dt.timedelta(minutes=5)).replace(microsecond=0).isoformat()
    today = dt.date.today().isoformat()
    con.execute("INSERT INTO purchase_export (md5, type, file, period_from, period_to, export_stamp, received_at, n_rows, grand_amount_p, superseded_by) "
                "VALUES ('walk1253walk1253walk1253walk1253','BILLWISE','walk.XLS',?,?,'',?,0,0,'0000000000000000000000000000000x')",
                (today[:8] + "01", today, later))
    con.commit()
    SG.sweep(con, "walk")
    w2, nf2 = SG.said_state(con)
    ok6 = before and fake not in w2 and fake in nf2
    why6 = "before waiting %s; after: waiting %s, not_found %s" % (before, fake in w2, fake in nf2)
case("C6_said_waits_then_flags", ok6, why6)
# C7 -- 'is it this bill?': a Marg bill with its own scan is never suggested and comes after the free ones
link_of = {int(x[0]): int(x[1]) for x in con.execute("SELECT bill_id, asset_bill_id FROM purchase_scan_link")}
pick = None
for hb in eff[:400]:
    row = con.execute("SELECT supplier, bill_date, amount_p FROM purchase_bill WHERE id=?", (hb["id"],)).fetchone()
    sup = pa.supplier_key(row[0])
    d = dt.date.fromisoformat(row[1][:10])
    lo, hi = (d - dt.timedelta(days=10)).isoformat(), (d + dt.timedelta(days=10)).isoformat()
    free = [x for x in con.execute("SELECT b.id, b.supplier, b.amount_p FROM purchase_bill b WHERE b.bill_date BETWEEN ? AND ? AND b.amount_p>0 AND " + EFF,
                                   (lo, hi)).fetchall() if pa.supplier_key(x[1]) == sup and x[0] not in link_of and x[2] != row[2]]
    if free:
        pick = (sup, d, row[2], hb["id"])
        break
if pick is None:
    case("C7_cands_free_first", False, "no supplier on the copy with a scanned and an unscanned bill near each other")
else:
    cands = scan_ask._candidates(con, pick[0], pick[1], pick[2], [], "", link_of)
    first = cands[0] if cands else None
    held_best = any(c.get("best") and c.get("scan") for c in cands)
    case("C7_cands_free_first", bool(first) and not first.get("scan") and not held_best,
         "first %s (scan %s), a held bill suggested: %s" % (first and first["bill"]["id"], first and first.get("scan"), held_best))
# C8 -- keep() itself: a row Amir answered 'hata di' (removed) is never kept again
ok8, why8 = False, "scan_gayab missing"
if SG is not None:
    con.execute("INSERT INTO s1253_gayab (bill_id, scan, since, answer, answered_at, answered_by) VALUES (?,?,?,?,?,?)",
                (B2["id"], 990002, "2026-01-01T00:00:00", "removed", "2026-01-01T00:00:00", "walk"))
    k = SG.keep(con, B2["id"], 990002, "walk")
    ok8, why8 = (k is False), "keep() said %r after 'removed'" % (k,)
case("C8_removed_not_kept", ok8, why8)
# C9 -- sweep() itself: an open gayab row of a bill that is in the live report closes as 'back'
ok9, why9 = False, "scan_gayab missing"
if SG is not None:
    con.execute("INSERT INTO s1253_gayab (bill_id, scan, since) VALUES (?,?,?)", (B2["id"], 990003, "2026-01-01T00:00:00"))
    gid = con.execute("SELECT MAX(id) FROM s1253_gayab").fetchone()[0]
    SG.sweep(con, "walk")
    h = con.execute("SELECT cleared_how FROM s1253_gayab WHERE id=?", (gid,)).fetchone()[0]
    ok9, why9 = (h == "back"), "cleared_how %r" % (h,)
case("C9_sweep_back", ok9, why9)
con.close()
print("WALK %d/%d" % (sum(RES), len(RES)))
print("FAILS %d" % (len(RES) - sum(RES)))
