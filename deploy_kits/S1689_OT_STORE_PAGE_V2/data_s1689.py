#!/usr/bin/env python3
"""data_s1689.py -- S1689_OT_STORE_PAGE_V2's data step (the Scan App, S805, 27-Dec-2026; his words 07:10 and 09:35).
    python3 data_s1689.py --db /root/assetapp/assets.db --undo-file <file> --dry | --apply | --undo   [--now 'YYYY-MM-DD HH:MM:SS']
(1) The expired stock he took off the shelves (07:10: physically gone) -- the 13 lines below, matched on the live names, case-folded,
    active lines only: qty 0, no expiry, counted now; one ots_move each (kind 'out', the change = minus the old count, ref
    'expired stock removed — his word 27-Dec'); the line's expiry split (ots_lot) cleared. The lines stay active (the fresh count has them).
(2) Two new lines (09:35, the real names): 'Rubber sheet', 'Surgical sheet' -- drapes, no supplier, no shelf, not counted -- only where
    no active line of that name exists.
Guarded: a second --apply says ALREADY DONE and changes nothing (settings 's1689.data'). The undo file is written before the commit;
--undo puts every touched line back as it was, takes its moves away, and removes the two new lines (or folds them away if they
have moves of their own since). Prints what matched, line by line. No patient data is read or written.
"""
import argparse
import datetime
import json
import os
import sqlite3
import sys

KIT = "S1689_OT_STORE_PAGE_V2"
MARK = "s1689.data"
WHO = "S1689 (his word 27-Dec)"
REF = "expired stock removed — his word 27-Dec"
EXPIRED = ["Themicaine ADR 30 ml", "Vinbactum DS 1.5 g", "Zole IV (pantoprazole) 40 mg", "Medzole (midazolam) 5 ml",
           "Nickcin (amikacin) 500 mg", "Mikarol (midazolam) 5 ml", "Vomikind injection", "Dynapar injection", "Tramazac injection",
           "Butrum 2 mg injection", "Tropin", "Atropine (box)", "Ondem (box)"]
NEW_LINES = ["Rubber sheet", "Surgical sheet"]
NEW_CAT = "ड्रेप, स्टेपलर, OT सामान"
_IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def _has(db, table):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


def _mark(db):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (MARK,)).fetchone()
        return r[0] if r else None
    except sqlite3.Error:
        return None


def plan(db):
    rows = db.execute("SELECT id, name, qty, expiry, counted_at, updated_at, updated_by FROM ots_item WHERE active=1 ORDER BY id").fetchall()
    by = {}
    for r in rows:
        by.setdefault(r[1].strip().casefold(), []).append(r)
    hit, miss = [], []
    for n in EXPIRED:
        got = by.get(n.casefold(), [])
        (hit.extend(got) if got else miss.append(n))
    new = [n for n in NEW_LINES if n.casefold() not in by]
    return hit, miss, new


def apply(db, undo_file, now):
    if _mark(db):
        print("ALREADY DONE (%s) -- nothing changed" % _mark(db))
        return 0
    db.execute("BEGIN IMMEDIATE")
    hit, miss, new = plan(db)
    lots = _has(db, "ots_lot")
    undo = {"kit": KIT, "at": now, "items": [], "moves": [], "new": []}
    for (iid, name, qty, exp, cat, uat, uby) in hit:
        ls = db.execute("SELECT item_id, qty, expiry, at, by_whom FROM ots_lot WHERE item_id=?", (iid,)).fetchall() if lots else []
        undo["items"].append({"id": iid, "name": name, "qty": qty, "expiry": exp, "counted_at": cat, "updated_at": uat, "updated_by": uby,
                              "lots": [list(x) for x in ls]})
        db.execute("UPDATE ots_item SET qty=0, expiry=NULL, counted_at=?, updated_at=?, updated_by=? WHERE id=?", (now, now, WHO, iid))
        mid = db.execute("INSERT INTO ots_move(item_id, at, who, kind, delta, qty_after, ref) VALUES(?,?,?,?,?,?,?)",
                         (iid, now, WHO, "out", -(qty or 0), 0, REF)).lastrowid
        undo["moves"].append(mid)
        if lots:
            db.execute("DELETE FROM ots_lot WHERE item_id=?", (iid,))
        print("  out  #%d %s: %s -> 0, expiry %s -> none" % (iid, name, "?" if qty is None else qty, exp or "none"))
    for n in miss:
        print("  NOT FOUND (left alone): %s" % n)
    for n in new:
        mx = db.execute("SELECT COALESCE(MAX(sort),0) FROM ots_item").fetchone()[0]
        nid = db.execute("INSERT INTO ots_item(name, cat, sort, updated_at, updated_by) VALUES(?,?,?,?,?)", (n, NEW_CAT, mx + 1, now, WHO)).lastrowid
        undo["new"].append(nid)
        print("  new  #%d %s (drapes, no shelf, not counted)" % (nid, n))
    for n in NEW_LINES:
        if n not in new:
            print("  already there (not added): %s" % n)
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
    print("DATA DONE: %d of %d expired lines matched and set to 0 (%d moves), %d new line(s); undo file %s"
          % (len(hit), len(EXPIRED), len(undo["moves"]), len(undo["new"]), undo_file))
    return 0


def do_undo(db, undo_file):
    if not os.path.exists(undo_file):
        print("!! no undo file %s -- nothing done" % undo_file)
        return 1
    u = json.load(open(undo_file, encoding="utf-8"))
    db.execute("BEGIN IMMEDIATE")
    lots = _has(db, "ots_lot")
    for it in u["items"]:
        db.execute("UPDATE ots_item SET qty=?, expiry=?, counted_at=?, updated_at=?, updated_by=? WHERE id=?",
                   (it["qty"], it["expiry"], it["counted_at"], it["updated_at"], it["updated_by"], it["id"]))
        if lots:
            db.execute("DELETE FROM ots_lot WHERE item_id=?", (it["id"],))
            for x in it["lots"]:
                db.execute("INSERT INTO ots_lot(item_id, qty, expiry, at, by_whom) VALUES(?,?,?,?,?)", x)
    for mid in u["moves"]:
        db.execute("DELETE FROM ots_move WHERE id=?", (mid,))
    gone = kept = 0
    for nid in u["new"]:
        if db.execute("SELECT 1 FROM ots_move WHERE item_id=?", (nid,)).fetchone():
            db.execute("UPDATE ots_item SET active=0 WHERE id=?", (nid,))
            kept += 1
        else:
            db.execute("DELETE FROM ots_item WHERE id=?", (nid,))
            gone += 1
    db.execute("DELETE FROM settings WHERE key=?", (MARK,))
    db.commit()
    os.replace(undo_file, undo_file + ".undone")
    print("DATA UNDONE: %d lines back as they were, %d moves taken away, %d new line(s) removed%s"
          % (len(u["items"]), len(u["moves"]), gone, (", %d folded away (they had moves)" % kept) if kept else ""))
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
            if _mark(db):
                print("ALREADY DONE (%s)" % _mark(db))
                return 0
            hit, miss, new = plan(db)
            for r in hit:
                print("  would set to 0: #%d %s (now %s, expiry %s)" % (r[0], r[1], "?" if r[2] is None else r[2], r[3] or "none"))
            for n in miss:
                print("  NOT FOUND: %s" % n)
            print("DRY: %d of %d matched; would add %s" % (len(hit), len(EXPIRED), ", ".join(new) or "nothing"))
            return 0
        now = a.now or datetime.datetime.now(_IST).strftime("%Y-%m-%d %H:%M")      # the app's own clock form
        return apply(db, a.undo_file, now)
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
