#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""step_s1259.py -- kit S1259 (Scan App S684, 13-Dec-2026): the owner's two data changes on the Stationery pages. DATA ONLY.

  1  The Lab's own shelf starts afresh at 0: every earlier shelf count is SET ASIDE (place 'lab' -> 'lab_pre_s1259', kept, not deleted)
     and one count of 0 is written for each item on the Lab shelf, now. 'Used last month' starts again from the next count.
  2  December's monthly sets were issued by hand before his opening stock of 13-12: each set that has items and no issue this month is
     RECORDED as issued, with NO stock moved (moves '[]') -- the opening stock already counts what left the shelf.

  python3 step_s1259.py <assets.db> check | apply [--ym YYYY-MM] [--day YYYY-MM-DD] | undo
  'check' prints one STATE line; 'apply' refuses (ALREADY) when the marker is there; 'undo' reverses exactly what 'apply' wrote.
"""
import datetime, json, sqlite3, sys, time

KEY = "stationery.s1259"
ASIDE = "lab_pre_s1259"
BY0 = "opening 0 (S1259, the owner's word 13-Dec: the Lab shelf afresh)"
BYS = "S1259: issued by hand before the 13-12 opening stock (the owner's word) -- no stock moved"
SETS = ("reception", "sanjeevni", "xray", "dth")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def now_ist():
    return datetime.datetime.now(IST)


def opt(a, n, d=None):
    return a[a.index(n) + 1] if n in a else d


def marker(c):
    r = c.execute("SELECT value FROM settings WHERE key=?", (KEY,)).fetchone()
    return json.loads(r[0]) if r and r[0] else None


def state(c, ym):
    lab = c.execute("SELECT COUNT(*) FROM stk_shelf_count WHERE place='lab'").fetchone()[0]
    aside = c.execute("SELECT COUNT(*) FROM stk_shelf_count WHERE place=?", (ASIDE,)).fetchone()[0]
    shelf = c.execute("SELECT COUNT(*) FROM stk_shelf WHERE place='lab'").fetchone()[0]
    sets = c.execute("SELECT COUNT(*) FROM stk_set_issue WHERE ym=? AND voided_at=''", (ym,)).fetchone()[0]
    return "STATE marker=%s lab_counts=%d set_aside=%d shelf_items=%d sets_issued_%s=%d" % (
        "yes" if marker(c) else "no", lab, aside, shelf, ym, sets)


def places_with_items(c):
    return [r[0] for r in c.execute("SELECT DISTINCT s.place FROM stk_set s JOIN stationery_item i ON i.id=s.item_id "
                                    "WHERE s.removed_at='' AND i.active=1").fetchall() if r[0] in SETS]


def audit(c, action, detail):
    try:
        c.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                  (now_ist().strftime("%Y-%m-%d %H:%M:%S"), "S1259", action, json.dumps(detail)[:500]))
    except sqlite3.Error:
        pass


def apply(c, ym, day):
    c.execute("BEGIN IMMEDIATE")
    if marker(c):
        c.rollback()
        return "ALREADY"
    at = now_ist().strftime("%Y-%m-%d %H:%M:%S")
    aside = [r[0] for r in c.execute("SELECT id FROM stk_shelf_count WHERE place='lab' ORDER BY id").fetchall()]
    c.execute("UPDATE stk_shelf_count SET place=? WHERE place='lab'", (ASIDE,))
    zeros, ts = [], time.time()
    for (iid,) in c.execute("SELECT item_id FROM stk_shelf WHERE place='lab' ORDER BY rowid").fetchall():
        cur = c.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                        (iid, "lab", 0, day, ts, BY0, at))
        zeros.append(cur.lastrowid)
    sets = []
    for p in places_with_items(c):
        if c.execute("SELECT 1 FROM stk_set_issue WHERE place=? AND ym=? AND voided_at=''", (p, ym)).fetchone():
            continue
        cur = c.execute("INSERT INTO stk_set_issue(place, ym, day, moves, by_whom, at) VALUES(?,?,?,?,?,?)", (p, ym, day, "[]", BYS, at))
        sets.append([p, cur.lastrowid])
    m = {"aside": aside, "zeros": zeros, "sets": sets, "ym": ym, "day": day, "at": at}
    c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (KEY, json.dumps(m)))
    audit(c, "stationery_s1259", m)
    c.commit()
    return "APPLIED set_aside=%d zeros=%d sets=%s" % (len(aside), len(zeros), ",".join(p for p, _ in sets) or "none")


def undo(c):
    c.execute("BEGIN IMMEDIATE")
    m = marker(c)
    if not m:
        c.rollback()
        return "NOTHING"
    for i in m["zeros"]:
        c.execute("DELETE FROM stk_shelf_count WHERE id=? AND by_whom=?", (i, BY0))
    for i in m["aside"]:
        c.execute("UPDATE stk_shelf_count SET place='lab' WHERE id=? AND place=?", (i, ASIDE))
    for _p, i in m["sets"]:
        c.execute("DELETE FROM stk_set_issue WHERE id=? AND by_whom=? AND moves='[]'", (i, BYS))
    c.execute("DELETE FROM settings WHERE key=?", (KEY,))
    audit(c, "stationery_s1259_undone", m)
    c.commit()
    return "UNDONE"


def main(a):
    if len(a) < 2 or a[1] not in ("check", "apply", "undo"):
        print(__doc__)
        return 2
    c = sqlite3.connect(a[0], timeout=30, isolation_level=None)
    ym = opt(a, "--ym", now_ist().strftime("%Y-%m"))
    day = opt(a, "--day", now_ist().date().isoformat())
    if a[1] == "apply":
        print(apply(c, ym, day))
    elif a[1] == "undo":
        print(undo(c))
    print(state(c, ym))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
