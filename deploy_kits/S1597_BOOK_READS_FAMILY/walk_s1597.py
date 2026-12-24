#!/usr/bin/env python3
# walk_s1597.py -- S1597_BOOK_READS_FAMILY. usage: walk_s1597.py NEWDIR CTLDIR DB
#   NEWDIR / CTLDIR: copies of /root/finance with the files under test / the live files (both with S1594's med_names); DB: a copy of
#   finance.db, never written (each check on its own copy in a temporary folder). The book is built twice on the same data and the same
#   clock -- the old order_book beside the new -- without the scans and the spine (the same on both sides). Prints ok / RED, 'WALK p/t'.
import datetime as dt, importlib.util, json, os, shutil, sqlite3, sys, tempfile

NEW, CTL, DB = sys.argv[1], sys.argv[2], sys.argv[3]
TMP = tempfile.mkdtemp(prefix="w1597_")
os.environ["SPINE_DB"] = os.path.join(TMP, "no_spine.db")
NOW = dt.datetime(2026, 12, 24, 0, 12, 2)
R = []
for d in (CTL, NEW):
    if d in sys.path:
        sys.path.remove(d)
sys.path.insert(0, NEW)
import med_names as MN                                             # noqa: E402 -- S1594's, the same file in both folders


def load(d, tag):
    spec = importlib.util.spec_from_file_location("order_book_%s" % tag, os.path.join(d, "order_book.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


OO, ON = load(CTL, "ctl"), load(NEW, "new")


def fresh(tag, seed=True):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    c = sqlite3.connect(p)
    s.backup(c)
    s.close()
    if seed:
        MN.learn_families(c, seed=True)
    return c


def check(code, ok, why=""):
    R.append(bool(ok))
    print("%s %s %s" % ("ok " if ok else "RED", code, why))


def guard(code, fn):
    try:
        fn()
    except Exception as e:                                         # noqa: BLE001
        check(code, False, "raised %r" % (e,))


def book(M, c):
    return M.build(c, now=NOW, assets=False, scans=([], []))


def by_line(B):
    return {l["line_id"]: l for l in B["lines"]}


def sig(l):
    return (l["state"], round(float(l["came_packs"] or 0), 2), l["reason"], l["bill_no"])


def fam_items(c):
    return {x for f in MN.families(c).values() for x in f["members"]}


def onket_old(c):
    """The ONKET DT (pack of 10) line ordered from Ess Kay on 12-12 and the 15T bill of 11-12, read from the data (never typed)."""
    lid = c.execute("SELECT l.id FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE l.item='ONKET DT' "
                    "AND substr(o.created_at,1,10)='2026-12-12'").fetchone()
    bill = c.execute("SELECT bill_no, qty+COALESCE(free,0) FROM purchase_line WHERE item='ONKET DT 15T' AND bill_date='2026-12-11' AND cur=1").fetchone()
    return (lid[0] if lid else None), bill


def w1():
    c = fresh("w1")
    lid, bill = onket_old(c)
    BO, BN = by_line(book(OO, c)), by_line(book(ON, c))
    o, n = BO.get(lid), BN.get(lid)
    check("W1", lid and bill and o and o["state"] == "dropped" and n and n["state"] == "came" and n["bill_no"] == bill[0]
          and n["reason"] == "came as ONKET DT 15T (new pack) on bill %s 11-12" % bill[0],
          "line %s: old '%s' -> new '%s'" % (lid, o and o["reason"], n and n["reason"]))
    want = min(float(n["packs"]), float(bill[1]) * 15 / 10)
    check("W1b", abs(float(n["came_packs"]) - want) < 1e-6, "counted in tablets: %s strips of 15 = %s of 10; the line ordered %s -> came %s"
          % (bill[1], float(bill[1]) * 1.5, n["packs"], n["came_packs"]))
    B = book(ON, c)
    left = [e for e in B["events"] if e["kind"] == "came_unordered" and e["item"] == "ONKET DT 15T" and str(e["ref"]) == str(bill[0])]
    exp = float(bill[1]) - float(n["came_packs"]) * 10 / 15
    check("W1c", (left and abs(float(left[0]["qty"]) - exp) < 1e-6) or (not left and exp <= 1e-6),
          "the rest of the bill goes back in its own strips: %s" % [(e["qty"]) for e in left])


def w1d():
    c = fresh("w1d")
    r = c.execute("SELECT l.id, l.packs FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE l.item='LINVIZ 600' "
                  "AND substr(o.created_at,1,10)='2026-11-02'").fetchone()
    q = c.execute("SELECT bill_no, qty+COALESCE(free,0) FROM purchase_line WHERE item='LINVIZ 600 6T' AND bill_date='2026-11-02' AND cur=1").fetchone()
    n = by_line(book(ON, c)).get(r[0])
    want = min(float(r[1]), float(q[1]) * 6 / 10)
    check("W1d", n and abs(float(n["came_packs"]) - want) < 1e-6 and "(as LINVIZ 600 6T (older pack) on bill %s" % q[0] in n["reason"],
          "LINVIZ 600 ordered %s strips of 10, bill %s brought %s of 6 = %s of 10 -> came %s (%s)" % (r[1], q[0], q[1], want, n and n["came_packs"], n and n["reason"]))


def w2():
    c = fresh("w2")
    BO, BN = by_line(book(OO, c)), by_line(book(ON, c))
    fi = {MN.nm(x) for x in fam_items(c)}
    diff = [k for k in BO if sig(BO[k]) != sig(BN[k])]
    other = [k for k in diff if MN.nm(BO[k]["item"]) not in fi]
    check("W2", set(BO) == set(BN) and not other and diff, "%d lines; %d differ, all of a pack family (%s); outside the families: %s"
          % (len(BO), len(diff), sorted({BO[k]["item"] for k in diff}), other))
    words = [BN[k]["reason"] for k in diff if BN[k]["state"] == "came" or "came (as " in str(BN[k]["reason"])]
    check("W2b", all(" (new pack) on bill " in w or " (older pack) on bill " in w for w in words) and all(str(BN[k]["reason"]).strip() for k in BN),
          "every changed line says which pack came: %s" % words[:3])


def w3():
    c = fresh("w3")
    lid429 = c.execute("SELECT l.id FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE l.item='ONKET DT 15T' "
                       "AND substr(o.created_at,1,10)='2026-12-16'").fetchone()[0]
    BO, BN = by_line(book(OO, c)), by_line(book(ON, c))
    check("W3", sig(BO[lid429]) == sig(BN[lid429]) and BN[lid429]["state"] == "came",
          "its own pack first: the 15T order of 16-12 keeps its own bill (%s)" % BN[lid429]["reason"])


def w4():
    c = fresh("w4")
    c.execute("INSERT INTO setting (key, value) VALUES ('book.families','0') ON CONFLICT(key) DO UPDATE SET value='0'")
    c.commit()
    BO, BN = book(OO, c), book(ON, c)
    check("W4", [sig(l) for l in BO["lines"]] == [sig(l) for l in BN["lines"]] and BO["counts"] == BN["counts"],
          "book.families 0: the book exactly as before")


def w5():
    c = fresh("w5", seed=False)
    c.execute("DELETE FROM med_name WHERE kind='marg'")
    c.execute("DELETE FROM pack_link")
    c.commit()
    BO, BN = book(OO, c), book(ON, c)
    check("W5", [sig(l) for l in BO["lines"]] == [sig(l) for l in BN["lines"]], "no family known: the book exactly as before")


def w6():
    c = fresh("w6")
    real = MN.families
    MN.families = lambda con: (_ for _ in ()).throw(RuntimeError("made-up fault"))
    try:
        BN = book(ON, c)
    finally:
        MN.families = real
    BO = book(OO, c)
    check("W6", [sig(l) for l in BO["lines"]] == [sig(l) for l in BN["lines"]], "a fault in the family read: nothing given, the book as before")


def w7():
    c = fresh("w7")
    B = book(ON, c)
    ON.write(c, B, 0.5)
    r = c.execute("SELECT state, reason FROM order_book_line WHERE line_id=?", (onket_old(c)[0],)).fetchone()
    nr = c.execute("SELECT COUNT(*) FROM order_book_line WHERE TRIM(COALESCE(reason,''))=''").fetchone()[0]
    check("W7", r and r[0] == "came" and nr == 0 and B["counts"].get("no_reason") == 0, "written to its own table: %s; lines with no reason %d" % (r, nr))


def w8():
    c = fresh("w8")
    lid, bill = onket_old(c)
    c.execute("UPDATE purchase_order_line SET missing=1 WHERE id=?", (lid,))
    c.commit()
    n = by_line(book(ON, c)).get(lid)
    check("W8", n and n["state"] != "came", "a line reception marked missing never takes the other pack's bill (%s)" % (n and n["reason"]))


def w9():
    c = fresh("w9")
    lid, bill = onket_old(c)
    c.execute("UPDATE purchase_line SET bill_date='2026-12-08' WHERE item='ONKET DT 15T' AND bill_no=? AND cur=1", (bill[0],))
    c.commit()
    n = by_line(book(ON, c)).get(lid)
    check("W9", n and n["state"] != "came", "a bill dated more than arrival.back_days before the order is not its arrival (%s)" % (n and n["reason"]))


def w10():
    c = fresh("w10")
    import data_doctor as DD                                       # noqa: PLC0415 -- beside the files under test
    reds = {}
    for tag, M in (("old", OO), ("new", ON)):
        M.write(c, book(M, c), 0.5)
        reds[tag] = [f for f in DD.s1500_match_agree(c) if f[1] == "red"]
    check("W10", reds["new"] == [] and len(reds["old"]) == 0, "the nightly MATCH_AGREE on the new book: red %d (old book %d)" % (len(reds["new"]), len(reds["old"])))


for code, fn in (("W10", w10), ("W1", w1), ("W1d", w1d), ("W2", w2), ("W3", w3), ("W4", w4), ("W5", w5), ("W6", w6), ("W7", w7), ("W8", w8), ("W9", w9)):
    guard(code, fn)
try:
    print("WALK %d/%d" % (sum(R), len(R)))
finally:
    shutil.rmtree(TMP, ignore_errors=True)
