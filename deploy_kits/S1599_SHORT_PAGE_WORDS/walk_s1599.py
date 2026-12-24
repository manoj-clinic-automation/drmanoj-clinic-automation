#!/usr/bin/env python3
# walk_s1599.py -- S1599_SHORT_PAGE_WORDS (F-2398 a). usage: walk_s1599.py NEWDIR CTLDIR DB
#   His 'Short and missed supplies' page (order_short.settled) old beside new on one copy and one day: a line his own 'never came' closed
#   reads Closed with his word and its day, never 'Waiting'; every other row unchanged. DB is never written (a copy in a temporary folder).
import datetime as dt, importlib.util, os, shutil, sqlite3, sys, tempfile
NEW, CTL, DB = sys.argv[1], sys.argv[2], sys.argv[3]
TMP = tempfile.mkdtemp(prefix="w1599_")
os.environ["SPINE_DB"] = os.path.join(TMP, "no_spine.db")
R = []


def load(d, tag):
    sys.path.insert(0, d)
    try:
        spec = importlib.util.spec_from_file_location("order_short_%s" % tag, os.path.join(d, "order_short.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        sys.path.remove(d)


def check(code, ok, why=""):
    R.append(bool(ok))
    print("%s %s %s" % ("ok " if ok else "RED", code, why))


def fresh(tag):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    c = sqlite3.connect(p)
    s.backup(c)
    s.close()
    c.row_factory = sqlite3.Row
    return c


O, N = load(CTL, "ctl"), load(NEW, "new")
T = dt.date(2026, 12, 24)
try:
    c = fresh("a")
    mine = {r[0] for r in c.execute("SELECT item FROM order_book_line WHERE reason LIKE 'never came -- your word %' AND came_packs < packs "
                                    "AND drop_day >= '2026-12-01' AND drop_day < ?", (T.isoformat(),))}
    a, b = O.settled(c, today=T), N.settled(c, today=T)
    nb = [y for y in b if y["item"] in mine]
    check("W1", mine and nb and all(y["tag"] == "Closed" and y["words"].startswith("Never came: your word (") for y in nb),
          "his 'never came' lines: %s" % [(y["item"], y["tag"], y["words"]) for y in nb])
    rest = [(x, y) for x, y in zip(a, b) if x["item"] not in mine]
    check("W2", len(a) == len(b) and all(x == y for x, y in rest), "every other row unchanged (%d rows)" % len(rest))
    check("W2b", not any(y["tag"] == "Waiting" and y["item"] in mine for y in b), "none of them Waiting")
    c2 = fresh("b")
    lid = c2.execute("SELECT line_id FROM order_book_line WHERE reason LIKE 'never came -- your word %' AND came_packs < packs AND drop_day >= '2026-12-01' "
                     "AND drop_day < ? ORDER BY line_id LIMIT 1", (T.isoformat(),)).fetchone()[0]
    c2.execute("UPDATE order_book_line SET day='2026-12-30', drop_day='2026-12-20', reason='never came -- your word 02-01' WHERE line_id=?", (lid,))
    c2.execute("UPDATE order_book_line SET reason='never came -- your word' WHERE reason LIKE 'never came -- your word %' AND line_id<>? AND drop_day >= '2026-12-01'", (lid,))
    c2.commit()
    nb = {y["item"]: y["words"] for y in N.settled(c2, today=T)}
    it = c2.execute("SELECT item FROM order_book_line WHERE line_id=?", (lid,)).fetchone()[0]
    others = [w for k, w in nb.items() if k in mine and k != it]
    check("W3", nb.get(it) == "Never came: your word (%s)" % N.day_name("2027-01-02") and all(w == "Never came: your word" for w in others),
          "the year turns (%s); a word with no day (%s)" % (nb.get(it), others[:1]))
finally:
    print("WALK %d/%d" % (sum(R), len(R)))
    shutil.rmtree(TMP, ignore_errors=True)
