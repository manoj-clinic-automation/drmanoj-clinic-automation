#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""step_s1260.py -- kit S1260 (Scan App S684, 13-Dec-2026): the owner's number ranges for the numbered stationery (his list, 12:35 IST),
and a 'Physio slip' numbered item (Clinic, no reader yet). DATA ONLY; stk_print.state is added if missing.

  python3 step_s1260.py <assets.db> check | apply | undo
  The book in use for OPD (20001-20400) and X-ray (1401-1800) is entered from the slip book's number in use and 400 slips a book.
  'apply' refuses (ALREADY) when its marker is there, and refuses whole (CLASH) if a range overlaps a print already entered.
"""
import datetime, json, sqlite3, sys

KEY = "stationery.s1260"
BY = "S1260 (the owner's list, 13-Dec-2026)"
D = "2026-12-13"
ROWS = (
    ("OPD slip", 20001, 20400, D, "", "the book in use on 13-12-2026 (400 a book; 20383 in use per the slip book)"),
    ("OPD slip", 18402, 18800, D, "spare", "in stock 13-12-2026: 1 book numbered below the one in use"),
    ("OPD slip", 20401, 24384, D, "", "in stock 13-12-2026: 10 books of 400; the last stops at 24384 (16 short)"),
    ("X-ray / procedure slip", 1401, 1800, D, "", "the book in use on 13-12-2026 (400 a book)"),
    ("X-ray / procedure slip", 1801, 3800, D, "", "in stock 13-12-2026: 5 books"),
    ("Physio slip", 4201, 4600, D, "", "in stock 13-12-2026"),
    ("Physio slip", 4601, 4972, D, "", "in stock 13-12-2026: this book stops at 4972"),
    ("Booking slip", 8401, 8600, D, "", "in stock 13-12-2026: 2 books"),
    ("Receipt book — NK", 9201, 10100, "2026-04-03", "used", "used from 03-04-2026 to 20-10-2026"),
    ("Receipt book — NK", 10101, 10200, "2026-10-21", "used", "used 21-10-2026 to 17-11-2026"),
    ("Receipt book — NK", 10201, 10300, "2026-11-18", "", "the book in use since 18-11-2026"),
    ("Receipt book — NK", 10301, 10500, D, "", "in stock 13-12-2026: 2 books"),
)
NEW_ITEM = ("Physio slip", "book", "numbered", "clinic")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def now_s():
    return datetime.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def has_state(c):
    return "state" in [r[1] for r in c.execute("PRAGMA table_info(stk_print)").fetchall()]


def marker(c):
    r = c.execute("SELECT value FROM settings WHERE key=?", (KEY,)).fetchone()
    return json.loads(r[0]) if r and r[0] else None


def item_id(c, name):
    r = c.execute("SELECT id FROM stationery_item WHERE name=? AND active=1 ORDER BY id LIMIT 1", (name,)).fetchone()
    return r[0] if r else None


def state(c):
    n = c.execute("SELECT COUNT(*) FROM stk_print WHERE voided_at=''").fetchone()[0]
    return "STATE marker=%s prints=%d physio=%s state_col=%s" % ("yes" if marker(c) else "no", n, "yes" if item_id(c, NEW_ITEM[0]) else "no",
                                                                 "yes" if has_state(c) else "no")


def audit(c, action, detail):
    try:
        c.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)", (now_s(), "S1260", action, json.dumps(detail)[:500]))
    except sqlite3.Error:
        pass


def apply(c):
    if not has_state(c):
        c.execute("ALTER TABLE stk_print ADD COLUMN state TEXT NOT NULL DEFAULT ''")
    c.execute("BEGIN IMMEDIATE")
    if marker(c):
        c.rollback()
        return "ALREADY"
    at, made = now_s(), {"prints": [], "item": None, "meta": False}
    pid = item_id(c, NEW_ITEM[0])
    if pid is None:
        cur = c.execute("INSERT INTO stationery_item(name, unit, rate, low_level, active, made_by, made_at, from_bill_id, from_bill_created_at) "
                        "VALUES(?,?,NULL,NULL,1,?,?,NULL,'')", (NEW_ITEM[0], NEW_ITEM[1], BY, at))
        pid = made["item"] = cur.lastrowid
    if not c.execute("SELECT 1 FROM stk_meta WHERE item_id=?", (pid,)).fetchone():
        c.execute("INSERT INTO stk_meta(item_id, kind, place, src, seq, set_by, set_at) VALUES(?,?,?,'',0,?,?)", (pid, NEW_ITEM[2], NEW_ITEM[3], BY, at))
        made["meta"] = True
    for name, a, b, day, st, note in ROWS:
        iid = item_id(c, name)
        if iid is None:
            c.rollback()
            return "MISSING item '%s' -- nothing written" % name
        k = c.execute("SELECT kind FROM stk_meta WHERE item_id=?", (iid,)).fetchone()
        if not k or k[0] != "numbered":
            c.rollback()
            return "NOT NUMBERED '%s' -- nothing written" % name
        x = c.execute("SELECT from_no, to_no FROM stk_print WHERE item_id=? AND voided_at='' AND NOT (to_no<? OR from_no>?) LIMIT 1", (iid, a, b)).fetchone()
        if x:
            c.rollback()
            return "CLASH %s %d-%d overlaps %d-%d already entered -- nothing written" % (name, a, b, x[0], x[1])
        cur = c.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at, state) VALUES(?,?,?,?,?,?,?,?)",
                        (iid, a, b, day, note, BY, at, st))
        made["prints"].append(cur.lastrowid)
    c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (KEY, json.dumps(made)))
    audit(c, "stationery_s1260", made)
    c.commit()
    return "APPLIED prints=%d physio_item=%s" % (len(made["prints"]), "new" if made["item"] else "there")


def undo(c):
    c.execute("BEGIN IMMEDIATE")
    m = marker(c)
    if not m:
        c.rollback()
        return "NOTHING"
    for i in m["prints"]:
        c.execute("DELETE FROM stk_print WHERE id=? AND by_whom=?", (i, BY))
    if m.get("item"):
        busy = any(c.execute(q, (m["item"],)).fetchone() for q in ("SELECT 1 FROM stk_print WHERE item_id=?", "SELECT 1 FROM stationery_move WHERE item_id=?",
                                                                   "SELECT 1 FROM stationery_count WHERE item_id=?", "SELECT 1 FROM stk_set WHERE item_id=?"))
        if not busy:
            c.execute("DELETE FROM stk_meta WHERE item_id=?", (m["item"],))
            c.execute("DELETE FROM stationery_item WHERE id=? AND made_by=?", (m["item"], BY))
    elif m.get("meta"):
        pass
    c.execute("DELETE FROM settings WHERE key=?", (KEY,))
    audit(c, "stationery_s1260_undone", m)
    c.commit()
    return "UNDONE"


def main(a):
    if len(a) < 2 or a[1] not in ("check", "apply", "undo"):
        print(__doc__)
        return 2
    c = sqlite3.connect(a[0], timeout=30, isolation_level=None)
    if a[1] == "apply":
        print(apply(c))
    elif a[1] == "undo":
        print(undo(c))
    print(state(c))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
