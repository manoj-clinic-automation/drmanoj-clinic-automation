#!/usr/bin/env python3
"""walk_s1261.py <layout dir holding reception_phone_queue.py> <a COPY of finance.db> -- 13 cases; prints WALK n / FAILS k.
Never the live file: the installer hands a copy. The control (the old layout, no module) fails every case."""
import datetime as dt, importlib.util, json, os, sqlite3, sys
LAY, DB = sys.argv[1], sys.argv[2]
N = 13
res = []
def ok(name, cond, why=""):
    res.append((name, bool(cond))); print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  " + why))
def done():
    print("WALK %d" % sum(1 for _, c in res if c)); print("FAILS %d" % (N - sum(1 for _, c in res if c))); sys.exit(0)
try:
    sp = importlib.util.spec_from_file_location("reception_phone_queue", os.path.join(LAY, "reception_phone_queue.py"))
    Q = importlib.util.module_from_spec(sp); sp.loader.exec_module(Q)
except Exception as e:                                          # noqa: BLE001
    print("FAIL import: %s" % str(e)[:120]); print("WALK 0"); print("FAILS %d" % N); sys.exit(0)
c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
def q(*a, **k):
    n0 = rows(); r = Q.queue(*a, db_path=DB, **k); return r, rows() - n0
def rows(): return c.execute("SELECT COUNT(*) FROM supplier_msg").fetchone()[0]
def staff(): return c.execute("SELECT COUNT(*) FROM supplier_msg WHERE kind IN ('neft','cheque') AND status IN ('queued','failed')").fetchone()[0]
def setk(k, v):
    c.execute("INSERT INTO setting (key, value, note) VALUES (?,?,'walk') ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v)); c.commit()
def delk(k): c.execute("DELETE FROM setting WHERE key=?", (k,)); c.commit()
for k in ("supplier_msg.local_kinds", "supplier_msg.local_callers"): delk(k)
setk("supplier_msg.ext_on", "1")
NUM = str(7 * 10 ** 9 + 123457); DIG = "91" + NUM; TAIL = NUM[-5:]   # made at run time: no number in the file (F-185)
T10 = dt.datetime(2026, 12, 13, 10, 0, 0)
TXT = "Namit ji, scooty insurance 13-01-2027 ko khatam -- renew karayein. (walk)"
r0, s0 = rows(), staff()
a = Q.queue("renewal", "Variety Stationers", NUM, TXT, "renewals_one", db_path=DB, now=T10)
row = c.execute("SELECT * FROM supplier_msg WHERE id=?", (a.get("id") or 0,)).fetchone()
ok("W1 queued: one renewal row, number stored, never answered back",
   a.get("ok") and a.get("status") == "queued" and row is not None and row["kind"] == "renewal" and row["to_number"] == DIG
   and row["status"] == "queued" and row["vendor_norm"] == "VARIETY STATIONERS" and rows() == r0 + 1 and TAIL not in json.dumps(a), str(a))
b, nb = q("renewal", "Variety Stationers", NUM, TXT, "renewals_one", now=T10 + dt.timedelta(hours=3))
ok("W2 the same text the same day answers the first row", b.get("ok") and b.get("already") and b.get("id") == a.get("id") and nb == 0, str(b))
x, nx = q("stationery", "Variety Stationers", NUM, TXT + " k", "renewals_one", now=T10)
ok("W3 a kind not listed is refused", (not x.get("ok")) and x.get("error") == "kind" and nx == 0, str(x))
x, nx = q("renewal", "Variety Stationers", NUM, TXT + " c", "somebody", now=T10)
ok("W4 a caller not listed is refused", (not x.get("ok")) and x.get("error") == "caller" and nx == 0, str(x))
setk("supplier_msg.ext_on", "0")
x, nx = q("renewal", "Variety Stationers", NUM, TXT + " o", "renewals_one", now=T10)
setk("supplier_msg.ext_on", "1")
ok("W5 the switch off refuses", (not x.get("ok")) and x.get("error") == "off" and nx == 0, str(x))
x, nx = q("renewal", "Variety Stationers", "abc", TXT + " n", "renewals_one", now=T10)
ok("W6 no usable number is refused", (not x.get("ok")) and x.get("error") == "no_number" and nx == 0, str(x))
x, nx = q("renewal", "Variety Stationers", NUM, "x" * 1501, "renewals_one", now=T10)
ok("W7 a text over 1500 letters is refused", (not x.get("ok")) and x.get("error") == "text" and nx == 0, str(x))
x1, n1 = q("renewal", "Variety Stationers", NUM, TXT + " h1", "renewals_one", now=dt.datetime(2026, 12, 13, 21, 0, 0))
x2, n2 = q("renewal", "Variety Stationers", NUM, TXT + " h2", "renewals_one", now=dt.datetime(2026, 12, 13, 7, 59, 0))
ok("W8 outside 08:00-21:00 nothing is queued", x1.get("error") == "hours" and x2.get("error") == "hours" and n1 == 0 and n2 == 0, str(x1) + str(x2))
st = Q.status(a.get("id"), "renewals_one", db_path=DB)
nid = c.execute("SELECT id FROM supplier_msg WHERE kind='neft' ORDER BY id DESC LIMIT 1").fetchone()
sn = Q.status(nid[0] if nid else 0, "renewals_one", db_path=DB)
ok("W9 status answers its own row, never another kind's", st.get("ok") and st.get("kind") == "renewal" and st.get("status") == "queued"
   and "to_number" not in st and sn.get("error") == "no_such_message", str(st) + str(sn))
gap = cut = (T10 + dt.timedelta(minutes=5)).isoformat()
pick = c.execute("SELECT id FROM supplier_msg WHERE id=? AND to_number IS NOT NULL AND attempts<? AND "
                 "((status='queued' AND (handed_at IS NULL OR (kind='test' AND handed_at<=?))) OR "
                 "(status='failed' AND kind NOT IN ('order','test','check') AND (handed_at IS NULL OR handed_at<=?) AND (last_try_at IS NULL OR last_try_at<=?)))",
                 (a.get("id") or 0, 5, gap, gap, cut)).fetchone()
ok("W10 the phone's /next would take the row", pick is not None)
ok("W11 no staff count moves (payment kinds only)", staff() == s0, "%s -> %s" % (s0, staff()))
au = c.execute("SELECT who, detail FROM purchase_audit WHERE action='supplier_msg_local_queued' AND ref=?", (str(a.get("id")),)).fetchall()
ok("W12 one audit row, caller named, no number in it", len(au) == 1 and au[0]["who"] == "local:renewals_one" and TAIL not in (au[0]["detail"] or "")
   and "S1261" in (au[0]["detail"] or ""), str([tuple(r) for r in au]))
r1 = c.execute("SELECT COALESCE(MAX(ref),0) FROM supplier_msg WHERE kind='renewal'").fetchone()[0]
d, nd = q("renewal", "Variety Stationers", NUM, TXT.replace("scooty", "bike"), "renewals_one", now=T10)
r2 = c.execute("SELECT ref FROM supplier_msg WHERE id=?", (d.get("id") or 0,)).fetchone()
ok("W13 another text is its own row, the next ref", d.get("ok") and d.get("status") == "queued" and d.get("id") != a.get("id")
   and r2 is not None and r2[0] == r1 + 1 and nd == 1, str(d))
done()
