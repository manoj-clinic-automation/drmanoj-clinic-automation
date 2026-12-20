#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1501.py <new code dir> <old code dir> <copy of finance.db> <copy of spine.db> -- S1501_BOOK_WRITES, on its own copies; sends nothing.
'Since' = 14 days back: the derived values of the order lines since then are taken away on each copy (what the old writers wrote), then
the old pass and the new one write them again -- off (the old writers) and on (the book writes). Each part in its own process."""
import datetime as dt, json, os, shutil, sqlite3, subprocess, sys
NEW, OLD, DB, SP = [os.path.abspath(x) for x in sys.argv[1:5]]
W = os.path.join(os.path.dirname(DB), "s1501_walk"); shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
CUT = (dt.date.today() - dt.timedelta(days=14)).isoformat()      # = book.write_from (today) less the book's WRITE_BACK_DAYS
TODAY = dt.date.today().isoformat()
RES = []
COLS = ("billed_qty", "billed_bill_no", "billed_date", "billed_units", "supplied", "short", "missing", "arrived_by", "other_supplier", "other_bill_no", "other_qty")


def ok(code, name, good, why=""):
    RES.append(bool(good)); print("%s %s %s%s" % ("ok " if good else "RED", code, name, "" if good else "  -- " + str(why)[:300]))


def copy(tag, settings=None, strip=True):
    p = os.path.join(W, tag + ".db"); s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for k, v in (settings or {}).items():
        d.execute("DELETE FROM setting WHERE key=?", (k,))
        if v is not None:
            d.execute("INSERT INTO setting (key, value, note) VALUES (?,?,'walk_s1501')", (k, v))
    if strip:                                                     # the old writers' own values since CUT taken away (people's words kept)
        ids = "SELECT l.id FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE substr(o.created_at,1,10)>='%s'" % CUT
        keep = "SELECT line_id FROM s1075_close WHERE undone_at IS NULL UNION SELECT CAST(ref AS INTEGER) FROM purchase_audit WHERE action='s927_marg_line'"
        d.execute("UPDATE purchase_order_line SET supplied=NULL, short=0, arrived_by=NULL, arrived_at=NULL WHERE arrived_by='marg' AND id IN (%s) AND id NOT IN (%s)" % (ids, keep))
        d.execute("UPDATE purchase_order_line SET billed_qty=NULL, billed_bill_no=NULL, billed_date=NULL, billed_units=NULL, detected_at=NULL, other_supplier=NULL,"
                  " other_bill_no=NULL, other_date=NULL, other_qty=NULL WHERE id IN (%s) AND id NOT IN (%s)" % (ids, keep))
        d.execute("UPDATE purchase_order SET status='sent', received_at=NULL, received_by=NULL WHERE status='received' AND received_by='marg' AND substr(created_at,1,10)>=?", (CUT,))
        d.execute("UPDATE setting SET value='x' WHERE key='arrival.s952_repair_fp'")
        d.execute("UPDATE order_book_run SET at='2000-01-01T00:00:00'")   # the book is old: the new pass builds it first
    d.commit(); d.close(); return p


def py(code, db, src):
    env = dict(os.environ, FINANCE_DB=db, SPINE_DB=SP, PYTHONPATH=":".join([code, os.environ.get("PYTHONPATH", "")]), PYTHONDONTWRITEBYTECODE="1",
               ORDER_BOOK_LOCK=os.path.join(W, os.path.basename(db) + ".lock"))
    r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", "import sqlite3, json, sys\ncon = sqlite3.connect(%r, timeout=60)\ncon.row_factory = sqlite3.Row\n%s" % (db, src)],
                       cwd=code, env=env, capture_output=True, text=True, timeout=900)
    out = [l for l in r.stdout.splitlines() if l.startswith("OUT ")]
    return (json.loads(out[-1][4:]) if out else None), (r.stdout + r.stderr)[-500:]


def lines(db, since=CUT):
    c = sqlite3.connect(db)
    r = {x[0]: x[1:] for x in c.execute("SELECT l.id, %s, o.status FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE substr(o.created_at,1,10)>=?"
                                        % ", ".join("l." + k for k in COLS), (since,))}
    c.close(); return r


DETECT = "import porders\nn = porders.detect_supplies(con)\nprint('OUT ' + json.dumps(n))"
# ---- W1 off (the install's state): the new files write exactly what the old ones do
d_old, d_off = copy("old"), copy("off")
n0, t0 = py(OLD, d_old, DETECT); n1, t1 = py(NEW, d_off, DETECT)
ok("W1", "switch off: the new files run the old pass (%s lines; old files %s)" % (n1, n0), n0 is not None and n1 == n0, (t0, t1))
LO, LF = lines(d_old), lines(d_off)
ok("W1", "switch off: every order line since %s exactly as the old pass wrote it (%d lines)" % (CUT, len(LO)), LO == LF, [k for k in LO if LO[k] != LF.get(k)][:5])
def nwrites(db):
    c = sqlite3.connect(db); t = c.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='order_book_write'").fetchone()[0]
    n = c.execute("SELECT COUNT(*) FROM order_book_write").fetchone()[0] if t else 0; c.close(); return n
ok("W1", "switch off: the book writes nothing (order_book_write rows %d -> %d)" % (nwrites(DB), nwrites(d_off)), nwrites(d_off) == nwrites(DB))

# ---- W2 on: the book writes; every line as the old pass wrote it, except where the book and Marg's match disagree (MATCH_AGREE)
d_on = copy("on", {"book.writers_off": "1", "book.write_from": TODAY})
n2, t2 = py(NEW, d_on, DETECT)
ok("W2", "switch on: the book wrote %s lines" % n2, isinstance(n2, int) and n2 > 0, t2)
LN = lines(d_on)
c = sqlite3.connect(d_on)
book = {r[0]: r[1:] for r in c.execute("SELECT line_id, state, came_packs, bill_no, other_dealer, reason FROM order_book_line")}
runs = c.execute("SELECT COUNT(*) FROM order_book_run WHERE at>'2001'").fetchone()[0]
c.close()
odd, known = [], []
for k, o in LO.items():
    n = LN.get(k)
    if n == o:
        continue
    b = book.get(k)
    ob, nb = str(o[1] or o[9] or "").lstrip("0"), str((b[2] if b else "") or "").lstrip("0")
    if b is not None and ob != nb:
        known.append((k, ob, nb))                                 # the book and Marg's own match disagree on the bill: MATCH_AGREE names it
        continue
    if o[:-1] == n[:-1] and o[-1] != n[-1]:
        odd.append((k, "order status", o[-1], n[-1]))
    else:
        odd.append((k, o, n))
ok("W2", "switch on: every line as the old pass wrote it (%d agree; %d where the book reads another bill: %s)" % (len(LO) - len(odd) - len(known), len(known), known[:4]),
   not odd, odd[:3])
ok("W2", "switch on: the book was built first (its build was old)", runs >= 1)
c = sqlite3.connect(d_on)
det = c.execute("SELECT COUNT(*) FROM purchase_audit WHERE action IN ('line_detected','line_redetected','line_other_dealer','line_repaired_s952') AND at>=?", (dt.date.today().isoformat(),)).fetchone()[0]
c0 = sqlite3.connect(d_old)
det0 = c0.execute("SELECT COUNT(*) FROM purchase_audit WHERE action IN ('line_detected','line_redetected','line_other_dealer','line_repaired_s952') AND at>=?", (dt.date.today().isoformat(),)).fetchone()[0]
c0.close()
bw = nwrites(d_on) - nwrites(DB)
c1 = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
ba = c.execute("SELECT COUNT(*) FROM purchase_audit WHERE action='line_book_written'").fetchone()[0] - c1.execute("SELECT COUNT(*) FROM purchase_audit WHERE action='line_book_written'").fetchone()[0]
c1.close()
c.close()
ok("W2", "switch on: the old pass wrote nothing (%d of its audit rows; %d with the switch off)" % (det, det0), det == 0 and det0 > 0, det)
ok("W2", "switch on: every write kept with its before and after (%s rows, %d audit rows)" % (bw, ba), bw == n2 and ba == n2, (bw, ba, n2))

# ---- W3 idempotent; W4 the book reads its own writing unchanged
n3, _ = py(NEW, d_on, DETECT)
ok("W3", "a second pass writes nothing", n3 == 0, n3)
B1, _t = py(NEW, d_on, "import order_book as OB\nb = OB.build(con)\nprint('OUT ' + json.dumps(sorted((l['line_id'], l['state'], l['reason'], l['came_packs']) for l in b['lines'])))")
c = sqlite3.connect(d_on); B0 = sorted([list(r) for r in c.execute("SELECT line_id, state, reason, came_packs FROM order_book_line")]); c.close()
ok("W4", "the book built again over its own writing reads the same", B1 is not None and [list(x) for x in B1] == B0, _t)

# ---- W5 never over a value; never a missing line, never his never-came; a person's tap stays; nothing before write_from
d_g = copy("guard", {"book.writers_off": "1", "book.write_from": TODAY})
c = sqlite3.connect(d_g); c.row_factory = sqlite3.Row
tgt = [k for k, o in LO.items() if o[1] and book.get(k) and str(book[k][2] or "")]
x = tgt[0] if tgt else None
if x:
    c.execute("UPDATE purchase_order_line SET billed_bill_no='HANDS-OFF', billed_qty=1 WHERE id=?", (x,))
y = tgt[1] if len(tgt) > 1 else None
if y:
    c.execute("UPDATE purchase_order_line SET missing=1, supplied=0, short=1, arrived_by='walk person' WHERE id=?", (y,))
c.commit()
before_cut = {r[0]: tuple(r[1:]) for r in c.execute("SELECT l.id, %s FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE substr(o.created_at,1,10)<?"
                                                    % ", ".join("l." + k for k in COLS), (CUT,))}
c.close()
py(NEW, d_g, DETECT)
c = sqlite3.connect(d_g)
gx = c.execute("SELECT billed_bill_no, billed_qty FROM purchase_order_line WHERE id=?", (x,)).fetchone() if x else None
gy = c.execute("SELECT billed_bill_no, supplied, missing, arrived_by FROM purchase_order_line WHERE id=?", (y,)).fetchone() if y else None
after_cut = {r[0]: tuple(r[1:]) for r in c.execute("SELECT l.id, %s FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE substr(o.created_at,1,10)<?"
                                                   % ", ".join("l." + k for k in COLS), (CUT,))}
c.close()
ok("W5", "a value already on a line is never written over (line %s)" % x, x and tuple(gx) == ("HANDS-OFF", 1), gx)
ok("W5", "a line reception marked missing is never written (line %s)" % y, y and gy[0] is None and gy[2] == 1 and gy[3] == "walk person", gy)
ok("W5", "nothing ordered before book.write_from less 14 days is written (%d older lines)" % len(before_cut), before_cut == after_cut, [k for k in before_cut if before_cut[k] != after_cut.get(k)][:5])

# ---- W6 the undo puts every written line back; W7 on without a write_from day writes nothing
nu, tu = py(NEW, d_on, "import order_book as OB\nprint('OUT ' + json.dumps(OB.undo_writes_s1501(con)))")
d_strip = copy("stripped")
py(NEW, d_strip, "import order_book as OB\nOB.undo_writes_s1501(con)\nprint('OUT 0')")      # what an earlier switch-on wrote, put back on the reference too
LU = lines(d_on); LS = lines(d_strip)
ok("W6", "the undo puts back %s lines exactly as they were before the book wrote" % (nu[0] if nu else "?"), nu and LU == {k: v[:-1] + (LU[k][-1],) for k, v in LS.items()} and
   all(LU[k][:-1] == LS[k][:-1] for k in LS), tu)
d_nf = copy("nofrom", {"book.writers_off": "1", "book.write_from": None})
n7, t7 = py(NEW, d_nf, DETECT)
LNF = lines(d_nf)
ok("W7", "on without a write_from day: the old pass, as before (%s lines)" % n7, LNF == LO and n7 == n0, t7)
shutil.rmtree(W, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
