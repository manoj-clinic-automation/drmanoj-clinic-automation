#!/usr/bin/env python3
"""data_s1693.py -- S1693_OT_OPENING_STOCK's data step (the Scan App, S805, 27-Dec-2026; his words 12:40-12:41).
    python3 data_s1693.py --db /root/assetapp/assets.db --undo-file <file> --dry | --apply | --undo   [--now 'YYYY-MM-DD HH:MM']
His word: 'the uncounted lines, mark their stock as 0 and also keep them uncounted, so staff can reach the uncounted ones quickly ...
so the one-time count is properly done'. Every active OT store line NOT counted in the one-time count (no count since the setting
ots.count1_since; the implants and K-wires left out -- they are not on the count page, by design) gets no stock number (blank = the
system's 'not counted'; a typed 0 would call it 'out' and put it on the order list), no expiry, its expiry split cleared, and one
move each ('out', the change = minus the old number, ref 'set to blank for the one-time count -- his word 27-Dec'). counted_at is
NOT touched: the line stays 'not counted' and the count page offers it first. A line already blank with no expiry is left alone.
Guarded: a second --apply says ALREADY DONE (settings 's1693.data'). The undo file is written before the commit; --undo puts every
line back, takes the moves away. Prints the count by category. No patient data is read or written.
"""
import argparse
import datetime
import json
import os
import sqlite3
import sys

KIT = "S1693_OT_OPENING_STOCK"
MARK = "s1693.data"
WHO = "S1693 (his word 27-Dec)"
REF = "set to blank for the one-time count — his word 27-Dec"
IMPLANT = "इम्प्लांट और K-wire"


def _has(db, table):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


def _setting(db, key):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if r else None
    except sqlite3.Error:
        return None


def plan(db):
    since = _setting(db, "ots.count1_since")
    if not since:
        raise SystemExit("!! ots.count1_since is not set -- the one-time count has not begun; nothing done")
    rows = db.execute("SELECT id, name, cat, qty, expiry, updated_at, updated_by FROM ots_item WHERE active=1 AND COALESCE(cat,'')<>? "
                      "AND (counted_at IS NULL OR counted_at<?) ORDER BY sort, id", (IMPLANT, since)).fetchall()
    todo = [r for r in rows if r[3] is not None or r[4] is not None]
    return since, rows, todo


def apply(db, undo_file, now):
    if _setting(db, MARK):
        print("ALREADY DONE (%s) -- nothing changed" % _setting(db, MARK))
        return 0
    db.execute("BEGIN IMMEDIATE")
    since, rows, todo = plan(db)
    lots = _has(db, "ots_lot")
    undo = {"kit": KIT, "at": now, "items": [], "moves": []}
    cats = {}
    for (iid, name, cat, qty, exp, uat, uby) in todo:
        ls = db.execute("SELECT item_id, qty, expiry, at, by_whom FROM ots_lot WHERE item_id=?", (iid,)).fetchall() if lots else []
        undo["items"].append({"id": iid, "qty": qty, "expiry": exp, "updated_at": uat, "updated_by": uby, "lots": [list(x) for x in ls]})
        db.execute("UPDATE ots_item SET qty=NULL, expiry=NULL, updated_at=?, updated_by=? WHERE id=?", (now, WHO, iid))
        undo["moves"].append(db.execute("INSERT INTO ots_move(item_id, at, who, kind, delta, qty_after, ref) VALUES(?,?,?,?,?,?,?)",
                                        (iid, now, WHO, "out", -(qty or 0), None, REF)).lastrowid)
        if lots:
            db.execute("DELETE FROM ots_lot WHERE item_id=?", (iid,))
        cats[cat or "-"] = cats.get(cat or "-", 0) + 1
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (MARK, now))
    tmp = undo_file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(undo, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, undo_file)
    try:
        db.commit()
    except sqlite3.Error:
        os.remove(undo_file)
        raise
    for c, n in sorted(cats.items(), key=lambda kv: -kv[1]):
        print("  %3d  %s" % (n, c))
    print("DATA DONE: %d of %d not-counted lines set to blank (%d moves; %d were blank already); every one still 'not counted'; undo file %s"
          % (len(todo), len(rows), len(undo["moves"]), len(rows) - len(todo), undo_file))
    return 0


def do_undo(db, undo_file):
    if not os.path.exists(undo_file):
        print("!! no undo file %s -- nothing done" % undo_file)
        return 1
    u = json.load(open(undo_file, encoding="utf-8"))
    db.execute("BEGIN IMMEDIATE")
    lots = _has(db, "ots_lot")
    for it in u["items"]:
        db.execute("UPDATE ots_item SET qty=?, expiry=?, updated_at=?, updated_by=? WHERE id=?",
                   (it["qty"], it["expiry"], it["updated_at"], it["updated_by"], it["id"]))
        if lots:
            db.execute("DELETE FROM ots_lot WHERE item_id=?", (it["id"],))
            for x in it["lots"]:
                db.execute("INSERT INTO ots_lot(item_id, qty, expiry, at, by_whom) VALUES(?,?,?,?,?)", x)
    for mid in u["moves"]:
        db.execute("DELETE FROM ots_move WHERE id=?", (mid,))
    db.execute("DELETE FROM settings WHERE key=?", (MARK,))
    db.commit()
    os.replace(undo_file, undo_file + ".undone")
    print("DATA UNDONE: %d lines back as they were, %d moves taken away" % (len(u["items"]), len(u["moves"])))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--undo-file", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry", action="store_true")
    g.add_argument("--apply", action="store_true")
    g.add_argument("--undo", action="store_true")
    ap.add_argument("--now")
    a = ap.parse_args()
    db = sqlite3.connect(a.db, timeout=30, isolation_level=None)
    try:
        if a.undo:
            return do_undo(db, a.undo_file)
        if a.dry:
            if _setting(db, MARK):
                print("ALREADY DONE (%s)" % _setting(db, MARK))
                return 0
            since, rows, todo = plan(db)
            cats = {}
            for r in todo:
                cats[r[2] or "-"] = cats.get(r[2] or "-", 0) + 1
            for c, n in sorted(cats.items(), key=lambda kv: -kv[1]):
                print("  %3d  %s" % (n, c))
            print("DRY: %d lines not counted since %s; %d would be set to blank (%d blank already)" % (len(rows), since[:16], len(todo), len(rows) - len(todo)))
            return 0
        now = a.now or datetime.datetime.now().strftime("%Y-%m-%d %H:%M")      # the app's own clock (AR._now_ist: the box's time)
        return apply(db, a.undo_file, now)
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
