#!/usr/bin/env python3
"""step_s1357.py <assets.db> apply|undo|check -- kit S1357's data step (the owner's word 08:53 IST 15-Dec: the physio slips are entered
in Bhati's physiotherapy register; 400 slips a book; "please add the running one").
  apply  the item 'Physio slip': its reader set to Bhati's register (stk_meta.src 'physio', only if it had none) and the running book
         3801-4200 entered (stk_print, only if no entered book overlaps it). Recorded in settings 'stationery.s1357' -- once.
  undo   takes back exactly what apply recorded (the book row deleted if it is still ours and not voided; the reader back to none).
  check  one line: STATE physio=<yes|no> src=<...> running=<yes|no> marker=<yes|no>
"""
import datetime, json, sqlite3, sys

KEY = "stationery.s1357"
A, B = 3801, 4200
db = sqlite3.connect(sys.argv[1], timeout=30)
db.row_factory = sqlite3.Row
do = sys.argv[2] if len(sys.argv) > 2 else "check"


def item():
    return db.execute("SELECT id FROM stationery_item WHERE name='Physio slip' AND active=1 ORDER BY id LIMIT 1").fetchone()


def marker():
    r = db.execute("SELECT value FROM settings WHERE key=?", (KEY,)).fetchone()
    return json.loads(r[0]) if r else None


def state():
    it = item()
    src = run = "-"
    if it:
        m = db.execute("SELECT src FROM stk_meta WHERE item_id=?", (it["id"],)).fetchone()
        src = (m["src"] if m else "") or "none"
        run = "yes" if db.execute("SELECT 1 FROM stk_print WHERE item_id=? AND voided_at='' AND from_no<=? AND to_no>=?", (it["id"], B, A)).fetchone() else "no"
    return "STATE physio=%s src=%s running=%s marker=%s" % ("yes" if it else "no", src, run, "yes" if marker() else "no")


try:
    if do == "check":
        print(state())
    elif do == "apply":
        if marker():
            print("ALREADY " + state())
            sys.exit(0)
        it = item()
        if not it:
            print("NOITEM no active 'Physio slip' -- nothing written")
            sys.exit(1)
        iid = it["id"]
        rec = {"item": iid, "src_set": False, "print_id": None}
        m = db.execute("SELECT src FROM stk_meta WHERE item_id=?", (iid,)).fetchone()
        if m is not None and not (m["src"] or ""):
            db.execute("UPDATE stk_meta SET src='physio' WHERE item_id=?", (iid,))
            rec["src_set"] = True
        if not db.execute("SELECT 1 FROM stk_print WHERE item_id=? AND voided_at='' AND from_no<=? AND to_no>=?", (iid, B, A)).fetchone():
            now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
            rec["print_id"] = db.execute("INSERT INTO stk_print(item_id, from_no, to_no, day, note, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                                         (iid, A, B, now.date().isoformat(), "the running book (S1357, his word 15-Dec)", "S1357",
                                          now.strftime("%Y-%m-%d %H:%M:%S"))).lastrowid
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (KEY, json.dumps(rec)))
        db.commit()
        print("APPLIED src_set=%s running_book=%s %s" % (rec["src_set"], "new" if rec["print_id"] else "already there", state()))
    elif do == "undo":
        rec = marker()
        if not rec:
            print("NOTHING to undo " + state())
            sys.exit(0)
        if rec.get("print_id"):
            db.execute("DELETE FROM stk_print WHERE id=? AND by_whom='S1357' AND voided_at=''", (rec["print_id"],))
        if rec.get("src_set"):
            db.execute("UPDATE stk_meta SET src='' WHERE item_id=? AND src='physio'", (rec["item"],))
        db.execute("DELETE FROM settings WHERE key=?", (KEY,))
        db.commit()
        print("UNDONE " + state())
    else:
        print(__doc__)
except sqlite3.Error as e:
    db.rollback()
    print("ERROR %s" % e)
    sys.exit(1)
