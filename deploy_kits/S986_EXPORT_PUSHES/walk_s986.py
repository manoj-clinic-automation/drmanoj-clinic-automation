"""walk_s986.py -- kit S986_EXPORT_PUSHES (D1114). On a COPY of the database (the file given is copied again; never written).
   python3 -B walk_s986.py <finance dir under test> <db copy> <archive dir> <spine db>
The real exports of the copy (live shape): the first tick marks every filed export seen with NO push; then real rows are 'received
again' in made-up months (their mi_file rows moved) and refusals in the door's REAL shapes are added -- each told once, the month's
set told once (after month-end too), nothing told twice; a filtered Batch Stock named filtered; a Batch Stock not checkable at
once looked at again and its result told; the nightly watch's own verdict taken; a push no device took tried 3 times then left;
switched off = silent; the Expiry watch page carries the box.  Prints counts only.  The control: on the FROM files A1 red."""
import datetime as dt
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != HERE]   # F-1756: never import from the kit folder
TGT, DB0, ARCH, SPINE = sys.argv[1:5]
sys.path.insert(0, TGT)
P = F = 0


def ok(tag, cond, note=""):
    global P, F
    if cond:
        P += 1; print("PASS  %s" % tag)
    else:
        F += 1; print("FAIL  %s %s" % (tag, note))


ok("A1 monthly_exports.py present", os.path.exists(os.path.join(TGT, "monthly_exports.py")))
try:
    import monthly_exports as X                                    # noqa: E402
    import expiry_watch as EW                                      # noqa: E402
    import order_rules as OR                                       # noqa: E402
except Exception as ex:                                            # noqa: BLE001
    print("FAIL  A2 the modules load (%s)" % ex); print("WALK %d/%d" % (P, P + 1)); sys.exit(0)
ok("A2 the modules load, kit S986", getattr(X, "KIT", "") == "S986_EXPORT_PUSHES" and getattr(EW, "KIT_S986", "") == "S986_EXPORT_PUSHES")

SRC_MD5 = hashlib.md5(open(DB0, "rb").read()).hexdigest()
tmp = tempfile.mkdtemp(prefix="walk_s986_")
db = os.path.join(tmp, "w.db"); shutil.copyfile(DB0, db)
stub = os.path.join(tmp, "push.jsonl"); os.environ["ORDER_PUSH_STUB"] = stub
NOARCH = os.path.join(tmp, "no_archive")
IST = X.IST
logs = []


def pushes():
    try:
        return [json.loads(l) for l in open(stub, encoding="utf-8")]
    except OSError:
        return []


def T(y, m, d, h=9, mi=0):
    return dt.datetime(y, m, d, h, mi, tzinfo=IST)


def tick(now, archive=ARCH):
    return X.tick(db=db, spine_path=SPINE, archive=archive, now=now, log=logs.append)


def con():
    c = sqlite3.connect(db); c.row_factory = sqlite3.Row; return c


def move(md5, when):
    c = con()
    with c:
        c.execute("UPDATE mi_file SET received_at=? WHERE md5=?", (when, md5))
        c.execute("DELETE FROM monthly_export_seen WHERE md5=?", (md5,))
    c.close()


def add_row(like_md5, **kw):
    c = con()
    with c:
        cols = [r[1] for r in c.execute("PRAGMA table_info(mi_file)")]
        vals = dict(c.execute("SELECT * FROM mi_file WHERE md5=?", (like_md5,)).fetchone()); vals.update(kw)
        c.execute("INSERT INTO mi_file (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [vals[k] for k in cols])
    c.close()


def body(i):
    return pushes()[i]["payload"]["body"]


c = con()
n_types = c.execute("SELECT COUNT(*) FROM mi_file WHERE type IN ('BATCH_STOCK','CATEGORY_WISE_ITEM_LIST','SALT_WISE_ITEM_LIST')").fetchone()[0]
c.close()
ok("B0 the copy holds monthly exports", n_types >= 3, "(%d)" % n_types)
# B -- the first tick: everything already filed is seen, NO push; November complete -> its month marked, no push
tick(T(2026, 11, 29, 8, 0))
c = con()
seen = c.execute("SELECT COUNT(*) FROM monthly_export_seen WHERE type<>'OTHER'").fetchone()[0]
ok("B1 first tick: every filed export seen, no push", seen == n_types and not pushes(), "(%d of %d, %d pushes)" % (seen, n_types, len(pushes())))
nov = {r["type"]: r["judged"] for r in c.execute("SELECT type, judged FROM monthly_export_seen WHERE month='2026-11' ORDER BY received_at")}
ok("B2 November's Batch Stock judged whole", nov.get("BATCH_STOCK") == "whole", "(%s)" % nov.get("BATCH_STOCK"))
m = c.execute("SELECT * FROM monthly_export_month WHERE month='2026-11'").fetchone()
ok("B3 November complete at the first tick: marked, never pushed", m is not None and m["seeded"] == 1 and m["told_at"] == "seeded")
ok("B4 the box: November all 3 in", "all 3 in" in X.box_html(c, dt.date(2026, 11, 29)))
ok("B5 the first-run marker written", c.execute("SELECT 1 FROM monthly_export_meta WHERE key='seeded_at'").fetchone() is not None)
moved = {}
for t in ("BATCH_STOCK", "CATEGORY_WISE_ITEM_LIST", "SALT_WISE_ITEM_LIST"):
    r = c.execute("SELECT md5 FROM mi_file WHERE type=? AND verdict='VERIFIED' AND md5 IN (SELECT md5 FROM monthly_export_seen WHERE "
                  "month='2026-11') ORDER BY received_at DESC LIMIT 1", (t,)).fetchone()
    moved[t] = r["md5"]
BS = moved["BATCH_STOCK"]
with c:                                                            # the file path is walked, not the nightly's verdict (W below)
    c.execute("UPDATE stock_expiry_run SET export_md5='walk-hidden' WHERE export_md5=?", (BS,))
c.close()
tick(T(2026, 11, 29, 8, 1))
ok("B6 a second tick: still no push, nothing logged", not pushes() and not [l for l in logs if "tick " in l])

# C -- December: the Batch Stock + the category list again; refusals in the door's real shapes; the salt list in
move(BS, "2026-12-02T09:10:00+05:30"); move(moved["CATEGORY_WISE_ITEM_LIST"], "2026-12-02T09:10:30+05:30")
tick(T(2026, 12, 2, 9, 11))
p = pushes()
ok("C1 a whole Batch Stock (its archived file read) + a list: two pushes, the words right",
   len(p) == 2 and "whole shop" in body(0) and body(1) == "Category-wise item list received", "(%d)" % len(p))
ok("C2 pushes to his login only, his page", all(x["user"] == "manoj" and x["payload"]["url"] == "/finance/sanjeevni/expiry" for x in p))
c = con()
ok("C3 the box: December 2 of 3", "2 of 3" in X.box_html(c, dt.date(2026, 12, 2)))
c.close()
add_row(moved["SALT_WISE_ITEM_LIST"], md5="f" * 32, type="", verdict="REFUSED", kept=0, received_at="2026-12-02T09:20:00+05:30",
        reason="title matches SALT_WISE_ITEM_LIST but the column layout does not (got ['A', 'B']). A file is not identified by its name, "
               "and a partial match is never parsed.")
add_row(moved["SALT_WISE_ITEM_LIST"], md5="e" * 32, type="", verdict="REFUSED", kept=0, received_at="2026-12-02T09:20:10+05:30",
        reason="title matches BATCH_STOCK/STOCK_CLOSING but the column layout does not (got ['S.No.', 'Description', 'Total Stock']).")
add_row(moved["SALT_WISE_ITEM_LIST"], md5="b" * 32, type="", verdict="REFUSED", kept=0, received_at="2026-12-02T09:20:15+05:30",
        reason="title matches STOCK_CLOSING but the column layout does not (got ['A']).")
add_row(moved["SALT_WISE_ITEM_LIST"], md5="d" * 32, type="_UNKNOWN", verdict="REFUSED", kept=1, received_at="2026-12-02T09:20:20+05:30",
        reason="no signature matches this title: 'X'")
add_row(moved["SALT_WISE_ITEM_LIST"], md5="c" * 32, type="SALT_WISE_ITEM_LIST", verdict="REFUSED", kept=0,
        received_at="2026-12-02T09:20:30+05:30", reason="the medical PC refused it: walk")
tick(T(2026, 12, 2, 9, 21))
p = pushes()
ok("C4 a list refused by its columns (type unset, title matched): told REFUSED, 'columns are not the usual ones'",
   len(p) >= 3 and "Salt-wise item list REFUSED at the door" in body(2) and "columns are not the usual" in body(2), "(%d)" % len(p))
ok("C5 a refusal typed as the list: told with the door's reason", len(p) == 4 and "walk" in body(3) and "REFUSED" in body(3), "(%d)" % len(p))
ok("C6 a daily closing stock's refusal (its title shared with the Batch Stock), another report's, an unknown title: no push", len(p) == 4)
c = con()
ok("C7 refused is not 'in': the box still 2 of 3, no month push", "2 of 3" in X.box_html(c, dt.date(2026, 12, 2))
   and c.execute("SELECT COUNT(*) FROM monthly_export_month WHERE month='2026-12'").fetchone()[0] == 0)
c.close()
move(moved["SALT_WISE_ITEM_LIST"], "2026-12-02T09:30:00+05:30")
tick(T(2026, 12, 2, 9, 31))
p = pushes()
ok("C8 the salt list in: its push + ONE month push", len(p) == 6 and body(4) == "Salt-wise item list received"
   and body(5) == "All 3 monthly exports for December 2026 are in", "(%d)" % len(p))
tick(T(2026, 12, 2, 9, 32)); tick(T(2026, 12, 3, 9, 0))
ok("C9 nothing told twice", len(pushes()) == 6, "(%d)" % len(pushes()))
c = con()
ok("C10 the box: December all 3 in, the Batch Stock 'whole shop'", "all 3 in" in X.box_html(c, dt.date(2026, 12, 3))
   and "whole shop" in X.box_html(c, dt.date(2026, 12, 3)))
c.close()

# D -- a filtered Batch Stock (the spine says the shop holds far more) is named filtered and never counts as 'in'
real_close = EW.closing_items_on
EW.closing_items_on = lambda sp, as_on: (100000, as_on)
move(BS, "2027-01-04T09:00:00+05:30")
tick(T(2027, 1, 4, 9, 1))
EW.closing_items_on = real_close
ok("D1 a filtered Batch Stock: 'FILTERED ... export the whole list again'", len(pushes()) == 7 and "FILTERED" in body(6)
   and "whole list again" in body(6))
c = con()
ok("D2 filtered never counts as in", "0 of 3" in X.box_html(c, dt.date(2027, 1, 4)))
c.close()

# U -- a Batch Stock whose file is not there yet: 'checked again within the hour', looked at again, its result told
move(BS, "2027-01-10T09:00:00+05:30")
tick(T(2027, 1, 10, 9, 1), archive=NOARCH)
ok("U1 not checkable at once: told 'checked again within the hour'", len(pushes()) == 8 and "checked again" in body(7))
c = con()
ok("U2 the box: 'received, being checked'", "being checked" in X.box_html(c, dt.date(2027, 1, 10)))
c.close()
tick(T(2027, 1, 10, 9, 15))                                        # too soon: no second look
c = con()
ok("U3 no look before 30 minutes", c.execute("SELECT looks FROM monthly_export_seen WHERE md5=?", (BS,)).fetchone()[0] == 0)
c.close()
tick(T(2027, 1, 10, 9, 40))
ok("U4 looked again: whole, told", len(pushes()) == 9 and "whole shop" in body(8), "(%d)" % len(pushes()))
# U5 -- still not checkable after a day of looks: ONE closing push, the box says so
move(BS, "2027-01-12T09:00:00+05:30")
tick(T(2027, 1, 12, 9, 1), archive=NOARCH)
n0 = len(pushes())
for k in range(1, 60):
    tick(T(2027, 1, 12, 9, 1) + dt.timedelta(minutes=31 * k), archive=NOARCH)
p = pushes()
ok("U5 a day of looks and still no file: ONE closing push 'could not be checked -- export it again'",
   len(p) == n0 + 1 and "could not be checked" in p[-1]["payload"]["body"], "(%d new)" % (len(p) - n0))
c = con()
ok("U6 the box shows it red, not 'being checked'", "could not be checked" in X.box_html(c, dt.date(2027, 1, 13)))
c.close()
# W -- the nightly watch's own verdict on this very file stands even with no archive
c = con()
with c:
    c.execute("UPDATE stock_expiry_run SET export_md5=? WHERE export_md5='walk-hidden'", (BS,))
c.close()
move(BS, "2027-01-20T09:00:00+05:30")
tick(T(2027, 1, 20, 9, 1), archive=NOARCH)
ok("W1 the nightly watch judged this file whole: taken at once", len(pushes()) == 12 and "whole shop" in body(11))

# M -- a set completed on the month's last night: the month push at the next tick of the new month
move(moved["CATEGORY_WISE_ITEM_LIST"], "2027-01-31T21:00:00+05:30")
tick(T(2027, 1, 31, 21, 1))
move(moved["SALT_WISE_ITEM_LIST"], "2027-01-31T23:30:00+05:30")    # after the last tick of the day
tick(T(2027, 2, 1, 7, 0))
p = pushes()
ok("M1 the month's last night: the list told and January's set told on 1st February",
   len(p) == 15 and "All 3 monthly exports for January 2027 are in" in [x["payload"]["body"] for x in p[13:]], "(%d)" % len(p))

# E -- a push no device takes: tried 3 times, then left; switched off: silent
real_push = OR._push
OR._push = lambda u, payload: (0, 1)
move(moved["CATEGORY_WISE_ITEM_LIST"], "2027-02-05T09:00:00+05:30")
for k in range(5):
    tick(T(2027, 2, 5, 9, 1 + k))
OR._push = real_push
c = con()
r = c.execute("SELECT tries, told_at FROM monthly_export_seen WHERE md5=?", (moved["CATEGORY_WISE_ITEM_LIST"],)).fetchone()
ok("E1 a push no device took: tried 3 times, then left", r["tries"] == 3 and r["told_at"] is None, "(%s)" % dict(r))
with c:
    c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('exports.on','0')")
c.close()
move(moved["SALT_WISE_ITEM_LIST"], "2027-02-06T09:00:00+05:30")
n0 = len(pushes()); tick(T(2027, 2, 6, 9, 1))
c = con()
ok("E2 switched off: silent, nothing marked", len(pushes()) == n0 and
   c.execute("SELECT COUNT(*) FROM monthly_export_seen WHERE md5=?", (moved["SALT_WISE_ITEM_LIST"],)).fetchone()[0] == 0)
c.close()
ok("E3 no tick ever raised", not any("tick failed" in l for l in logs), "(%s)" % [l for l in logs if "failed" in l][:1])

# F -- the page
c = con()
pg = EW.owner_page(c, dt.date(2026, 12, 3))
ok("F1 the Expiry watch page carries the box", "This month's exports" in pg)
ok("F2 the page still draws its sections", "Expired medicines" in pg or "No list yet" in pg)
c.close()
shutil.rmtree(tmp, ignore_errors=True)
ok("G1 the given copy never written", SRC_MD5 == hashlib.md5(open(DB0, "rb").read()).hexdigest())
print("WALK %d/%d" % (P, P + F))
