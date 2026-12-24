#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s1588_names.py -- S1588_OT_STORE_NAMES (the Scan App chat, session 763, 24-Dec-2026). One-time data fix, no code changed.

HIS WORDS 04:39 IST: the OT store's lines carry the staff's raw spellings ('BITADINE SCARVE', 'CLING DROPE', 'EPIDURAL CATHETAR' ...);
they would never match the OT master list; remove such errors completely before the count is offered to the staff.
names_s1588.tsv lists each line by its id with its old name exactly as it stands, the name written properly (as on the pack; the
master list's spelling where it has the item), and the master-list item it is (only where that is certain).
    python3 s1588_names.py dry   <assets.db> <finance.db> <names.tsv>     -- says what would change, writes nothing
    python3 s1588_names.py apply <assets.db> <finance.db> <names.tsv> <backup.json>
    python3 s1588_names.py undo  <assets.db> <backup.json>
A line whose name is no longer the old name is SKIPPED (someone changed it since) and said so. A link is set only where the line has
no link of his own (lib_how empty or 'auto'), and only to an active item of the master list (opened read-only). Every row touched is
kept in the backup first; undo puts back exactly those fields.
"""
import datetime
import json
import os
import sqlite3
import sys

FIELDS = ("name", "lib_item_id", "lib_how", "lib_at", "lib_by", "updated_at", "updated_by")
WHO = "S1588 (names written properly)"


def now():
    return (datetime.datetime.utcnow() + datetime.timedelta(minutes=330)).strftime("%Y-%m-%d %H:%M:%S")


def read_map(path):
    out = []
    for ln in open(path, encoding="utf-8"):
        if not ln.strip() or ln.startswith("#"):
            continue
        p = ln.rstrip("\n").split("\t")
        if len(p) != 4:
            raise SystemExit("bad line in the map: %r" % ln)
        out.append((int(p[0]), p[1], p[2].strip(), p[3].strip()))
    return out


def lib_ids(fin):
    try:
        con = sqlite3.connect("file:%s?mode=ro" % fin, uri=True, timeout=10)
        try:
            return {r[0] for r in con.execute("SELECT id FROM otl_item WHERE active=1")}
        finally:
            con.close()
    except sqlite3.Error:
        return set()


def plan(db, rows, ids):
    cols = {r[1] for r in db.execute("PRAGMA table_info(ots_item)")}
    if "lib_item_id" not in cols:
        raise SystemExit("ots_item has no lib_item_id column (S1577 not installed) -- nothing done")
    todo, skip = [], []
    for iid, old, new, lib in rows:
        r = db.execute("SELECT name, lib_item_id, lib_how FROM ots_item WHERE id=? AND active=1", (iid,)).fetchone()
        if not r:
            skip.append((iid, old, "not in the store any more"))
            continue
        if r[0] == new and (not lib or r[1] == lib):
            continue                                                 # already as it should be
        if r[0] != old and r[0] != new:
            skip.append((iid, old, "its name is now %r" % r[0]))
            continue
        link = None
        if lib:
            if lib not in ids:
                skip.append((iid, old, "master item %s is not in the master list" % lib))
                link = None
            elif (r[2] or "") in ("", "auto") and r[1] != lib:
                link = lib
        if r[0] != new or link:
            todo.append((iid, r[0], new, link))
    return todo, skip


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("dry", "apply", "undo"):
        raise SystemExit(__doc__)
    if a[0] == "undo":
        db = sqlite3.connect(a[1])
        back = json.load(open(a[2], encoding="utf-8"))
        for row in back["rows"]:
            db.execute("UPDATE ots_item SET %s WHERE id=?" % ", ".join("%s=?" % f for f in FIELDS), [row[f] for f in FIELDS] + [row["id"]])
        db.commit()
        print("UNDONE %d" % len(back["rows"]))
        return
    db = sqlite3.connect(a[1])
    ids = lib_ids(a[2])
    if not ids:
        raise SystemExit("the master list cannot be read -- nothing done")
    todo, skip = plan(db, read_map(a[3]), ids)
    for iid, old, why in skip:
        print("SKIP %d %s -- %s" % (iid, old, why))
    ren = sum(1 for t in todo if t[1] != t[2])
    lnk = sum(1 for t in todo if t[3])
    if a[0] == "dry":
        for iid, old, new, link in todo:
            print("WOULD %d %r -> %r%s" % (iid, old, new, (" (link %s)" % link) if link else ""))
        print("PLAN %d rows: %d renamed, %d linked, %d skipped" % (len(todo), ren, lnk, len(skip)))
        return
    bpath = a[4]
    if os.path.exists(bpath):
        raise SystemExit("a backup %s is already there -- applied before? nothing done" % bpath)
    rows = []
    for iid, _old, _new, _link in todo:
        r = db.execute("SELECT %s FROM ots_item WHERE id=?" % ", ".join(FIELDS), (iid,)).fetchone()
        d = dict(zip(FIELDS, r))
        d["id"] = iid
        rows.append(d)
    with open(bpath, "w", encoding="utf-8") as fh:
        json.dump({"kit": "S1588_OT_STORE_NAMES", "at": now(), "rows": rows}, fh, ensure_ascii=False, indent=1)
    t = now()
    for iid, _old, new, link in todo:
        db.execute("UPDATE ots_item SET name=?, updated_at=?, updated_by=? WHERE id=?", (new, t, WHO, iid))
        if link:
            db.execute("UPDATE ots_item SET lib_item_id=?, lib_how='auto', lib_at=?, lib_by=? WHERE id=?", (link, t, WHO, iid))
    db.commit()
    print("APPLIED %d rows: %d renamed, %d linked, %d skipped" % (len(todo), ren, lnk, len(skip)))


if __name__ == "__main__":
    main()
