#!/usr/bin/env python3
"""S1344_CARRY_CLOSE_NIGHT walk. python walk_s1344.py <finance dir under test> <finance.db copy>
Each case runs carry_close_night.py as cron would (a fresh process, cwd the finance dir) on its own copy of the database. 'now' is the
copy's last book build + 4 minutes (00:16 after the 00:12 build). When the copy has no carry the book has settled, the walk reopens one
carry the daytime pass already closed as 'book_dropped'/'book_came' (on the copy only) so the case is never empty."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile
import datetime as dt

FIN, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
SCRIPT = os.path.join(FIN, "carry_close_night.py")
R = []


def check(name, ok, detail=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))


def fresh():
    d = tempfile.mkdtemp(prefix="w1344_")
    db = os.path.join(d, "finance.db"); shutil.copy(DB, db)
    return d, db


def prep(db):
    """-> (now, E) where E = the carries the book has settled at now (made non-empty on the copy)."""
    sys.path.insert(0, FIN)
    import order_track as OT
    con = sqlite3.connect(db)
    at = dt.datetime.fromisoformat(con.execute("SELECT at FROM order_book_run ORDER BY id DESC LIMIT 1").fetchone()[0][:19])
    now = at + dt.timedelta(minutes=4)
    E = [c[0] for c in OT.s1182_settled(con, now)]
    if not E:
        r = con.execute("SELECT c.id FROM order_carry c JOIN order_book_line b ON b.line_id=c.from_line_id "
                        "WHERE c.dropped_by IN ('book_dropped','book_came') AND b.state IN ('dropped','came') ORDER BY c.id DESC LIMIT 1").fetchone()
        if r:
            con.execute("UPDATE order_carry SET dropped_at=NULL, dropped_by=NULL WHERE id=?", (r[0],)); con.commit()
        E = [c[0] for c in OT.s1182_settled(con, now)]
    others = con.execute("SELECT COUNT(*) FROM order_carry WHERE done_at IS NULL AND dropped_at IS NULL").fetchone()[0] - len(E)
    if others <= 0:                                          # a carry whose line the book reads on the way / still to come (copy only)
        r = con.execute("SELECT b.line_id, b.item FROM order_book_line b WHERE b.state IN ('on_the_way','still_to_come','out_of_stock') "
                        "AND b.line_id NOT IN (SELECT from_line_id FROM order_carry WHERE from_line_id IS NOT NULL) ORDER BY b.line_id DESC LIMIT 1").fetchone()
        if r:
            con.execute("INSERT INTO order_carry (vendor, supplier_norm, item, from_order_id, from_line_id, qty, pack_size, reason, at) "
                        "VALUES ('WALK','WALK',?,0,?,1,1,'marg_short',?)", (r[1], r[0], now.isoformat())); con.commit()
    con.close()
    return now, E


def run(db, now, d, extra_env=None):
    env = dict(os.environ, ORDER_PUSH_STUB=os.path.join(d, "stub.jsonl"))
    env.update(extra_env or {})
    if not os.path.exists(SCRIPT):
        return 99, "no script"
    p = subprocess.run([sys.executable, "-B", SCRIPT, "run", "--db", db, "--now", now.isoformat()], cwd=FIN, capture_output=True, text=True, timeout=300, env=env)
    return p.returncode, (p.stdout + p.stderr).strip()


def carries(db, ids):
    con = sqlite3.connect(db)
    out = {r[0]: (r[1], r[2]) for r in con.execute("SELECT id, dropped_at, dropped_by FROM order_carry WHERE id IN (%s)" % ",".join(str(i) for i in ids or [0]))}
    con.close(); return out


def open_ids(db):
    con = sqlite3.connect(db)
    s = {r[0] for r in con.execute("SELECT id FROM order_carry WHERE done_at IS NULL AND dropped_at IS NULL")}
    con.close(); return s


def counts(db):
    con = sqlite3.connect(db)
    t = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    out = {x: con.execute('SELECT COUNT(*) FROM "%s"' % x).fetchone()[0] for x in t}
    con.close(); return out


def false_carry(db):
    sys.path.insert(0, FIN)
    import data_doctor as DD
    con = sqlite3.connect(db)
    out = DD.o_false_carry(con); con.close()
    return out


# W1-W4, W8: one copy, the night's run then a second run
d, db = fresh(); now, E = prep(db)
before_open = open_ids(db); c0 = counts(db); fc0 = false_carry(db)
rc, out = run(db, now, d)
st = carries(db, E)
check("W1 the night run closes every carry the book has settled, as the daytime pass would ('book_came'/'book_dropped')",
      rc == 0 and E and ("%d carr" % len(E)) in out and all(v[0] and str(v[1]).startswith("book_") for v in st.values()), "E=%s out=%s" % (E, out[-120:]))
fc1 = false_carry(db)
check("W2 the doctor's FALSE_CARRY no longer names those carries", not [f for f in fc1 if any(("carry %d:" % i) in f[3] for i in E)],
      "before %d after %d" % (len(fc0), len(fc1)))
after_open = open_ids(db)
check("W4 every other open carry stays open (on the way / still to come / out of stock)", (before_open - set(E)) <= after_open and len(before_open - set(E)) >= 1,
      "open %d -> %d" % (len(before_open), len(after_open)))
c1 = counts(db); ch = {k: (c0.get(k), c1.get(k)) for k in set(c0) | set(c1) if c0.get(k) != c1.get(k)}
check("W8 nothing else is written: only the audit gains one row per closed carry", len(ch) <= 1 and all((b or 0) - (a or 0) == len(E) for a, b in ch.values()), str(ch)[:160])
rc2, out2 = run(db, now, d)
check("W3 a second run closes nothing more (one way, no double)", rc2 == 0 and " 0 carries closed" in out2 and open_ids(db) == after_open, out2[-80:])
shutil.rmtree(d, ignore_errors=True)

# W5 the kit's own switch
d, db = fresh(); now, E = prep(db)
offd = os.path.join(FIN, "_off"); os.makedirs(offd, exist_ok=True); sw = os.path.join(offd, "S1344_OFF"); open(sw, "w").close()
try:
    rc, out = run(db, now, d)
finally:
    os.remove(sw)
check("W5 /root/finance/_off/S1344_OFF: nothing read, nothing closed", rc == 0 and "S1344_OFF" in out and set(E) <= open_ids(db), out[-80:])
shutil.rmtree(d, ignore_errors=True)

# W6 S1182's own switch (book.pages without 'carry')
d, db = fresh(); now, E = prep(db)
con = sqlite3.connect(db); v = con.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()[0]
con.execute("UPDATE setting SET value=? WHERE key='book.pages'", (",".join(p for p in v.split(",") if p.strip() != "carry"),)); con.commit(); con.close()
rc, out = run(db, now, d)
check("W6 book.pages without 'carry' (S1182 off): nothing closed", rc == 0 and " 0 carries closed" in out and set(E) <= open_ids(db), out[-80:])
shutil.rmtree(d, ignore_errors=True)

# W7 a stale book: nothing closed, a line in the log, exit 0
d, db = fresh(); now, E = prep(db)
rc, out = run(db, now + dt.timedelta(hours=12), d)
check("W7 a stale book: nothing closed, said in one line, exit 0", rc == 0 and "nothing closed" in out and set(E) <= open_ids(db), out[-100:])
shutil.rmtree(d, ignore_errors=True)

print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED"))
sys.exit(0 if all(R) else 1)
