#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1166.py -- kit S1166_STOCK_ARRIVALS_BOOK, proven on a COPY of finance.db (never the live one) and the live spine (read only).
usage: python3 walk_s1166.py NEW_DIR OLD_DIR COPY.db [--control]     (SPINE_DB in the environment; PYTHONHASHSEED=0)
  NEW_DIR holds the kit's stock_watch.py + stock_figure.py beside the live files; OLD_DIR the live files. --control runs the same checks on
  OLD_DIR and writes the reference reading (S1166_REF) the walk compares 'stock off' with. The oracle reads order_book_line by its own SQL.
  Every counted item's shelf figure, today and each of the last 7 days. Prints 'S1166 walk n/m' or 'CONTROL: k/m went red as they must'."""
import datetime as dt, json, os, shutil, sqlite3, sys, tempfile

args = [x for x in sys.argv[1:] if not x.startswith("--")]
CONTROL = "--control" in sys.argv
NEW, OLD, DB = args[0], args[1], args[2]
sys.path.insert(0, OLD if CONTROL else NEW)
NOW = dt.datetime.now().replace(second=0, microsecond=0)
TMP = tempfile.mkdtemp(prefix="w1166_")
REF = os.environ.get("S1166_REF") or ""
DAYS = [None] + [(NOW.date() - dt.timedelta(days=i)).isoformat() for i in range(1, 8)]
res = []


def ok(name, cond, info=""):
    res.append((name, bool(cond)))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, str(info)[:300]))


def copy(pages, book_at=None, drop_book=False):
    p = os.path.join(TMP, "c%d.db" % len(os.listdir(TMP)))
    shutil.copy(DB, p)
    c = sqlite3.connect(p)
    c.execute("UPDATE setting SET value=? WHERE key='book.pages'", (pages,))
    if drop_book:
        c.execute("DROP TABLE IF EXISTS order_book_line")
    else:
        c.execute("UPDATE order_book_run SET at=? WHERE id=(SELECT MAX(id) FROM order_book_run)", (book_at or (NOW - dt.timedelta(minutes=10)).isoformat(),))
    c.commit()
    return c


import stock_watch as SW                                          # noqa: E402
import stock_figure as SF                                         # noqa: E402
SP = SW.Spine()
c0 = sqlite3.connect(DB)
PAGES0 = ",".join(p.strip() for p in str((c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone() or [""])[0] or "").split(",")
                  if p.strip() and p.strip().lower() != "stock")
ITEMS = [r[0] for r in c0.execute("SELECT DISTINCT item FROM stock_point WHERE status NOT IN ('superseded','recount','recounted') ORDER BY item")]
ARR_ITEMS = sorted({r[0] for r in c0.execute("SELECT DISTINCT item FROM purchase_order_line WHERE arrived_at IS NOT NULL AND supplied>0")})
DAY07 = bool(c0.execute("SELECT 1 FROM order_book_run WHERE at='2026-12-07T00:12:02'").fetchone()) and \
    not c0.execute("SELECT 1 FROM order_book_run WHERE at>'2026-12-07T00:12:02'").fetchone()
WAIT = {}                                                         # the oracle: the book's own table
for lid, st, cp, bill in c0.execute("SELECT line_id, state, came_packs, COALESCE(bill_no,'') FROM order_book_line"):
    WAIT[int(lid)] = (str(st) == "came" or float(cp or 0) > 0) and not str(bill).strip()
c0.close()
ON = PAGES0 + ",stock"
ok("W0 the spine is read", SP.ok)


def reading(pages, **kw):
    c = copy(pages, **kw)
    ctx = SF.Ctx(c, SP)
    shelves = {}
    for d in DAYS:
        for it in ITEMS:
            r = SF.shelf(c, SP, it, at=d, ctx=ctx)
            shelves["%s|%s" % (d or "now", it)] = [r["shelf"], round(float(r["arrived"] or 0), 2), r["named"]]
    arr = {it: sorted(int(a["line_id"]) for a in SW._arrivals(c, it, "", SP, ctx=ctx)) for it in ARR_ITEMS}
    scan = [(int(a["line_id"]), a.get("kind")) for a in SF.scan_lines(c, SP, None, "", ctx)]
    ao = sorted(int(a["line_id"]) for a in SF.arrivals_open(c, SP, ctx))
    c.close()
    return dict(shelves=shelves, arr=arr, scan=scan, ao=ao)


OFF = reading(PAGES0)
OFFSIG = json.dumps(OFF, sort_keys=True)
REFSIG = None
if REF and CONTROL:
    open(REF, "w").write(OFFSIG)
elif REF and os.path.exists(REF):
    REFSIG = open(REF).read()
ok("W1 'stock' not named -> every counted item's shelf (today + 7 days), the arrivals and the open list = the live files' reading",
   CONTROL or (REFSIG is not None and OFFSIG == REFSIG), "this run is the reference" if CONTROL else ("no reference" if REFSIG is None else ""))
NEWR = reading(ON)
bad = [(it, l) for it, ls in NEWR["arr"].items() for l in ls if l in WAIT and not WAIT[l]]
bad += [("scan", l) for l, k in NEWR["scan"] if k != "bill" and l in WAIT and not WAIT[l]]
ok("W2 every booked arrival line left is one the book reads came and not on a Marg bill", not bad, bad[:6])
lost = [(it, l) for it, ls in OFF["arr"].items() for l in ls if l not in NEWR["arr"].get(it, []) and (l not in WAIT or WAIT[l])]
lost += [("scan", l) for l, k in OFF["scan"] if (l, k) not in NEWR["scan"] and (k == "bill" or l not in WAIT or WAIT[l])]
ok("W3 no line the book reads waiting (or does not hold) is lost", not lost, lost[:6])
ok("W4 the untied scanned-bill lines (S1040) unchanged", [x for x in OFF["scan"] if x[1] == "bill"] == [x for x in NEWR["scan"] if x[1] == "bill"])
removed_items = {it for it in ARR_ITEMS if set(OFF["arr"][it]) - set(NEWR["arr"][it])}
removed_lines = {l for l, k in OFF["scan"] if (l, k) not in NEWR["scan"]} | {l for it in ARR_ITEMS for l in set(OFF["arr"][it]) - set(NEWR["arr"][it])}
c1 = copy(PAGES0)
names_of = {}
for l in removed_lines:
    r = c1.execute("SELECT item FROM purchase_order_line WHERE id=?", (l,)).fetchone()
    if r:
        names_of[l] = SW.pad_norm(str(r[0])[:27])
c1.close()
moved = sorted({k.split("|", 1)[1] for k in OFF["shelves"] if OFF["shelves"][k] != NEWR["shelves"][k]})
unexplained = [it for it in moved if SW.pad_norm(str(it)[:27]) not in set(names_of.values())]
ok("W5 an item's shelf moves only where a line of that item left the waiting list", not unexplained, unexplained[:6])
down = [k for k in OFF["shelves"] if OFF["shelves"][k] != NEWR["shelves"][k] and (OFF["shelves"][k][0] is None or NEWR["shelves"][k][0] is None
        or NEWR["shelves"][k][1] > OFF["shelves"][k][1])]
ok("W6 a moved shelf only loses arrivals (never gains, never loses its figure)", not down, down[:4])
ok("W7 the open-arrivals list only loses lines the book reads not waiting",
   set(NEWR["ao"]) <= set(OFF["ao"]) and all(l in WAIT and not WAIT[l] for l in set(OFF["ao"]) - set(NEWR["ao"])), (OFF["ao"], NEWR["ao"]))
ST = reading(ON, book_at=(NOW - dt.timedelta(hours=9, minutes=5)).isoformat())
ok("W8 a book older than 9 h -> the old reading exactly", json.dumps(ST, sort_keys=True) == OFFSIG)
NB = reading(ON, drop_book=True)
ok("W9 no book -> the old reading exactly", json.dumps(NB, sort_keys=True) == OFFSIG)
if DAY07:
    want = {"DFO MR": 0, "OLMETIME H 20": 45, "DFO 4X GEL": 1, "MAGMAG": 1, "RIB BELT UNIVERSAL UNISON": 3, "ANKLE BINDER BAMBOO M": 0}
    got = {it: NEWR["shelves"]["now|" + it][0] for it in moved}
    ok("W10 (07-Dec copy) six shelves move, as measured: %s" % want, got == want and sorted(NEWR["ao"]) == [77, 174, 245, 269], (got, NEWR["ao"]))
    ok("W11 (07-Dec copy) DYNAPAR's 14 on bill 19995 no longer wait (line 368)", 368 in OFF["arr"].get("DYNAPAR QPS PLUS", []) and
       368 not in NEWR["arr"].get("DYNAPAR QPS PLUS", []))
print("MOVED %d item(s): %s" % (len(moved), "; ".join("%s %s->%s" % (it, OFF["shelves"]["now|" + it][0], NEWR["shelves"]["now|" + it][0]) for it in moved)))
shutil.rmtree(TMP, ignore_errors=True)
n = sum(1 for _, x in res if x)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res)))
else:
    print("S1166 walk %d/%d" % (n, len(res)))
sys.exit(0)
