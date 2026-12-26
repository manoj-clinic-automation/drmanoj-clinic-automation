#!/usr/bin/env python3
"""walk_s1644.py -- S1644_SLIP_BOOK_KEY's live-shape walk, on a COPY of finance.db (the box's, or the device VM's: D656), never the live file.
    walk_s1644.py <dir with the NEW slip_log.py + slip_lookup.py> <dir with the LIVE ones> <a finance.db to COPY>
The plan's walk (S774_D3B_SLIP_BOOK_KEY_PLAN s5): the migration on the real copy (no row without a book, the keyed index, every day's
statement as before), idempotent, the recycled number saved in its new book, refusals keep their reasons, the old book's number on its
own day, a renumber, the CONTROL (the live file refuses 19378 with the old run's day, and without that check the database's index
refuses it), and mutants. Last line: RESULT S1644 n/m."""
import importlib, importlib.util, json, os, shutil, sqlite3, sys, tempfile
NEW, LIVE, SRC = (os.path.abspath(x) for x in sys.argv[1:4])
W = tempfile.mkdtemp(prefix="w1644_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def load(d, tag):
    for m in ("slip_log", "slip_lookup", "slip_adjust", "parchi_desk"):
        sys.modules.pop(m, None)
    sys.path.insert(0, d)
    try:
        sl = importlib.import_module("slip_log"); lk = importlib.import_module("slip_lookup")
    finally:
        sys.path.remove(d)
    sl._schema_done = False
    return sl, lk
def copy(name):
    p = os.path.join(W, name); s = sqlite3.connect(SRC); d = sqlite3.connect(p); s.backup(d); d.close(); s.close()
    c = sqlite3.connect(p); c.row_factory = sqlite3.Row; return c
def statements(lk, c):
    days = [r[0] for r in c.execute("SELECT DISTINCT day FROM slip ORDER BY day")]
    return {d: json.dumps(lk.book_check(c, d)) for d in days}, days
def set_book(sl, c, series, a, b, st, who="walk"):
    old = sl.book(c, series)                              # what the route /finance/slips/book does, its SQL as written
    c.execute("UPDATE slip_book SET first_no=?, last_no=?, start_no=?, set_by=?, set_at=? WHERE series=?", (a, b, st, who, sl._stamp(), series))
    if old is not None and (old["first_no"], old["last_no"]) != (a, b):
        c.execute("UPDATE slip_book SET prev_first_no=?, prev_last_no=? WHERE series=?", (old["first_no"], old["last_no"], series))
    if hasattr(sl, "new_book"):
        sl.new_book(c, series, old, a, b, st, who)
    c.commit()

# ---- the control first: the LIVE file
SLo, LKo = load(LIVE, "live")
c0 = copy("before.db"); before, days = statements(LKo, c0)
SLo.ensure(c0); set_book(SLo, c0, "opd", 19201, 19600, 19201)
try:
    SLo.log_slip(c0, "walk", "opd", 19378, "WALK1", "", [], day=SLo._today()); got = "saved"
except SLo.SlipError as ex:
    got = str(ex)
print("   control:", got[:150])
ok("C01 CONTROL: the live file refuses 19378 in the new book with the old run's day", "pehle se likhi" in got and "-09" not in got)
try:
    c0.execute("INSERT INTO slip(series, slip_no, day, state) VALUES ('opd', 19378, ?, 'ok')", (SLo._today(),)); c0.commit(); got2 = "inserted"
except sqlite3.IntegrityError as ex:
    got2 = "IntegrityError: %s" % ex
print("   control (no app check):", got2)
ok("C02 CONTROL: without the app's check the live index refuses it (the 500 of F-2365)", got2.startswith("IntegrityError") and "slip_no" in got2)
nx0 = SLo.next_no(c0, "opd")
ok("C03 CONTROL: the live next_no answers the old run's numbers (19601 > last -> None)", nx0 is None, nx0)
c0.close()

# ---- the NEW files
def _end(ex):
    ok("the walk ran to its end", False, "%s: %s" % (type(ex).__name__, ex))
    print("RESULT S1644 %d/%d" % (sum(res), len(res))); sys.exit(1)
try:
    SL, LK = load(NEW, "new")
    _c = copy("probe.db"); SL.ensure(_c); _c.execute("SELECT book_id FROM slip LIMIT 1"); _c.close(); SL._schema_done = False
except Exception as ex:                                   # noqa: BLE001 -- the files tested are not keyed: red, said
    _end(ex)
c = copy("after.db")
SL.ensure(c)
ok("W01 no slip row is left without a book", c.execute("SELECT COUNT(*) FROM slip WHERE book_id=0").fetchone()[0] == 0)
logs = [dict(r) for r in c.execute("SELECT series, first_no, last_no, began_day, ended_day, note FROM slip_book_log ORDER BY id")]
for l in logs: print("   book:", l)
ok("W02 four books: OPD old run ended 15-Dec + 18401-18800 from 15-Dec; X-ray old run + 1801-2200",
   len(logs) == 4 and any(l["series"] == "opd" and l["first_no"] == 18401 and l["began_day"] == "2026-12-15" and not l["ended_day"] for l in logs)
   and any(l["series"] == "opd" and l["ended_day"] == "2026-12-15" and l["last_no"] == 20400 for l in logs)
   and any(l["series"] == "xp" and l["first_no"] == 1801 and not l["ended_day"] for l in logs), logs)
idx = sorted(r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='slip'"))
ok("W03 the index list is slip_book_id, slip_day, slip_live_no_book (the old slip_live_no gone)", idx == ["slip_book_id", "slip_day", "slip_live_no_book"], idx)
after, _ = statements(LK, c)
diff = [d for d in days if after.get(d) != before.get(d)]
ok("W04 every day's statement (%d days) reads byte for byte as the live files read it before" % len(days), not diff, diff[:5])
ok("W05 15-Dec still has its two OPD books, old first", [b["label"] for b in json.loads(after["2026-12-15"]) if b["series"] == "opd"] == ["OPD", "OPD new"])
n_log = c.execute("SELECT COUNT(*) FROM slip_book_log").fetchone()[0]
SL._schema_done = False; SL.ensure(c)
ok("W06 ensure() again changes nothing", c.execute("SELECT COUNT(*) FROM slip_book_log").fetchone()[0] == n_log and
   c.execute("SELECT COUNT(*) FROM slip WHERE book_id=0").fetchone()[0] == 0)
nx = SL.next_no(c, "opd")
ok("W07 next_no today is 18527 (the book in use)", nx == 18527, nx)
# the recycled number
set_book(SL, c, "opd", 19201, 19600, 19201)
b = SL.book(c, "opd"); nb = c.execute("SELECT * FROM slip_book_log WHERE id=?", (b["book_id"],)).fetchone()
ok("W08 set_book opened a new log row (began today) and ended the 18401 book", nb["first_no"] == 19201 and nb["began_day"] == SL._today() and
   c.execute("SELECT ended_day FROM slip_book_log WHERE series='opd' AND first_no=18401").fetchone()[0] != "")
T = SL._today()
sid, note = SL.log_slip(c, "walk", "opd", 19201, "WALK1", "", [], day=T)
sid2, note2 = SL.log_slip(c, "walk", "opd", 19378, "WALK2", "", [], day=T, confirm_gap=True)
row = c.execute("SELECT book_id, state FROM slip WHERE id=?", (sid2,)).fetchone()
ok("W09 19378 SAVED in the new book (the point)", row["book_id"] == b["book_id"] and row["state"] == "ok", dict(row))
ok("W10 the gap 19202-19377 is written as 'missing' inside the new book only",
   c.execute("SELECT COUNT(*) FROM slip WHERE book_id=? AND state='missing'", (b["book_id"],)).fetchone()[0] == 176)
ok("W11 next_no is 19379", SL.next_no(c, "opd") == 19379, SL.next_no(c, "opd"))
old_rows = c.execute("SELECT COUNT(*) FROM slip WHERE series='opd' AND slip_no=19378 AND state<>'void'").fetchone()[0]
ok("W12 the old run's 19378 still stands, under its own book", old_rows == 2, old_rows)
bc = [x for x in LK.book_check(c, T) if x["series"] == "opd"]
ok("W13 today's statement: one book 19201-19378, the 176 named missing 'no reason given yet', none of the old run read as written",
   len(bc) == 1 and bc[0]["first"] == 19201 and bc[0]["last"] == 19378 and len(bc[0]["skipped"]) == 176 and
   all(s[1] == "no reason given yet" for s in bc[0]["skipped"]), [(x["first"], x["last"], len(x["skipped"])) for x in bc])
sep = [r[0] for r in c.execute("SELECT day FROM slip WHERE series='opd' AND slip_no=19378 AND book_id<>?", (b["book_id"],))][0]
_w14 = LK.book_check(c, sep)
ok("W14 the old 19378 still reads in its own day's statement (%s)" % sep, after[sep] == json.dumps(_w14), (after[sep][:200], json.dumps(_w14)[:200]))
try:
    SL.log_slip(c, "walk", "opd", 19378, "WALK3", "", [], day=T); g = "saved"
except SL.SlipError as ex:
    g = str(ex)
ok("W15 the same number twice in the new book is refused with TODAY's day", "pehle se likhi" in g and SL._dmy(T)[:6] in g, g)
# the old book's number on its own (old) day -- S654
r = c.execute("SELECT id, slip_no, day FROM slip WHERE series='opd' AND slip_no BETWEEN 20001 AND 20400 AND day='2026-12-14' AND state='ok' "
              "ORDER BY slip_no DESC LIMIT 1").fetchone()
c.execute("UPDATE slip SET state='void' WHERE id=?", (r["id"],)); c.commit()
set_book(SL, c, "opd", 19201, 19600, 19201)               # the same range again: only its start
ok("W16 the same range again opens no new book", c.execute("SELECT COUNT(*) FROM slip_book_log WHERE series='opd'").fetchone()[0] == 3)
c.execute("UPDATE slip_book SET prev_first_no=20001, prev_last_no=20400 WHERE series='opd'"); c.commit()   # the old pad as the 'previous'
sid3, _n = SL.log_slip(c, "walk", "opd", r["slip_no"], "WALK4", "", [], day="2026-12-14", confirm_gap=True)
ob = c.execute("SELECT book_id FROM slip WHERE id=?", (sid3,)).fetchone()[0]
oldbook = c.execute("SELECT id FROM slip_book_log WHERE series='opd' AND ended_day='2026-12-15'").fetchone()[0]
ok("W17 an old-run number rewritten for its own old day (S654) goes into the OLD book", ob == oldbook, (ob, oldbook))
ok("W18 ... and opened no gap in the book in use", c.execute("SELECT COUNT(*) FROM slip WHERE book_id=? AND state='missing'",
                                                                (b["book_id"],)).fetchone()[0] == 176)
# a renumber inside the new book
old_no, new_no = SL.renumber_slip(c, "walk", sid2, 19379, "walk test")
ok("W19 a renumber 19378 -> 19379 stays in the new book", c.execute("SELECT slip_no, book_id FROM slip WHERE id=?", (sid2,)).fetchone()[:] == (19379, b["book_id"]))
try:
    SL.renumber_slip(c, "walk", sid, 19379, "walk test"); g = "renumbered"
except SL.SlipError as ex:
    g = str(ex)
ok("W20 a renumber onto a number already written in the same book is refused", "pehle se likhi" in g, g)
# the X-ray book is untouched by all of this
ok("W21 the X-ray book's next number unchanged (1808)", SL.next_no(c, "xp") == 1808, SL.next_no(c, "xp"))
c.close()

# ---- mutants
src = open(os.path.join(NEW, "slip_log.py"), encoding="utf-8").read()
def mutant(tag, old, new):
    d = os.path.join(W, "m_" + tag); os.makedirs(d)
    assert src.count(old) == 1, tag
    open(os.path.join(d, "slip_log.py"), "w").write(src.replace(old, new)); shutil.copy(os.path.join(NEW, "slip_lookup.py"), d)
    m, _lk = load(d, tag); cc = copy("m_%s.db" % tag); m.ensure(cc); set_book(m, cc, "opd", 19201, 19600, 19201)
    try:
        m.log_slip(cc, "walk", "opd", 19378, "M", "", [], day=m._today(), confirm_gap=True); out = "saved"
    except Exception as ex:                               # noqa: BLE001
        out = "%s: %s" % (type(ex).__name__, str(ex)[:80])
    cc.close(); return out
o1 = mutant("live", '''    if book_id is not None:                               # S1644: one number, one live row -- within its book''',
            '''    if False:                                             # MUTANT: _live by number only''')
ok("M01 mutant: _live by number only -> 19378 refused again (red)", o1 != "saved", o1)
o2 = mutant("key", '''        con.execute("DROP INDEX IF EXISTS slip_live_no")''', '''        pass''')
ok("M02 mutant: the old index left in place -> the database refuses 19378 (red)", o2 != "saved", o2)
shutil.rmtree(W, ignore_errors=True)
print("RESULT S1644 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
