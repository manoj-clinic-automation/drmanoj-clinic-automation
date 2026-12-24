#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s1589_names.py -- S1589_OT_STORE_NAMES2 (the Scan App chat, session 763, 24-Dec-2026). One-time data fix, no code changed.

HIS ANSWERS 06:37 IST on the names S1588 left open: Neurof is propofol; Primacort is 100 mg (1000 was wrong); Zole and Patopan are
pantoprazole; Medzole and Mikarol are midazolam 5 ml injection; Raninz is ranitidine; Trama Rod is tramadol; Qmol is IV paracetamol;
Betadine lotion is the 100 ml bottle, the scrub the small pack (50 ml -- Betadine 7.5% surgical scrub comes as 50 ml and 500 ml);
distilled water is the 5 ml ampoule; ortho gloves No.7 mostly, No.7.5 too, brands change; Nipro cath is an IV cannula; Fixo is
Canofix; the two Chromic 4259 lines are the same.
ops_s1589.tsv:  rename (id, name now, new name, master id) · fold (id, name now, into id: the double line is switched off and a kit
line pointing at it points at the kept line) · add (new name, master id, like id: its category).
    python3 s1589_names.py dry   <assets.db> <finance.db> <ops.tsv>
    python3 s1589_names.py apply <assets.db> <finance.db> <ops.tsv> <backup.json>
    python3 s1589_names.py undo  <assets.db> <backup.json>
A row whose name is no longer the one written is SKIPPED and said so; his own links are never moved; a master id must be active.
"""
import datetime
import json
import os
import sqlite3
import sys

F = ("name", "active", "lib_item_id", "lib_how", "lib_at", "lib_by", "updated_at", "updated_by")
WHO = "S1589 (his answers 06:37)"


def now():
    return (datetime.datetime.utcnow() + datetime.timedelta(minutes=330)).strftime("%Y-%m-%d %H:%M:%S")


def read_ops(path):
    out = []
    for ln in open(path, encoding="utf-8"):
        if not ln.strip() or ln.startswith("#"):
            continue
        p = ln.rstrip("\n").split("\t")
        if len(p) != 6 or p[0] not in ("rename", "fold", "add"):
            raise SystemExit("bad line in the ops: %r" % ln)
        if p[0] in ("rename", "add") and not p[3].strip():
            raise SystemExit("a line with no new name in the ops: %r" % ln)
        out.append(p)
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


def row(db, iid):
    r = db.execute("SELECT %s FROM ots_item WHERE id=?" % ", ".join(F), (iid,)).fetchone()
    return dict(zip(F, r)) if r else None


def plan(db, ops, ids):
    cols = {r[1] for r in db.execute("PRAGMA table_info(ots_item)")}
    if "lib_item_id" not in cols:
        raise SystemExit("ots_item has no lib_item_id column (S1577 not installed) -- nothing done")
    todo, skip = [], []
    for op, sid, old, new, lib, other in ops:
        if lib and lib not in ids:
            skip.append((op, sid or new, "master item %s is not in the master list" % lib))
            continue
        if op == "add":
            like = row(db, int(other))
            if db.execute("SELECT 1 FROM ots_item WHERE active=1 AND lower(name)=lower(?)", (new,)).fetchone():
                continue                                             # already there
            if not like:
                skip.append((op, new, "the line %s to copy the category from is not there" % other))
                continue
            todo.append((op, None, new, lib, int(other)))
            continue
        iid = int(sid)
        r = row(db, iid)
        if not r:
            skip.append((op, sid, "not in the store"))
            continue
        if op == "rename":
            if r["name"] == new and (not lib or r["lib_item_id"] == lib or (r["lib_how"] or "") not in ("", "auto")):
                continue
            if r["name"] not in (old, new) or not r["active"]:
                skip.append((op, sid, "its name is now %r" % r["name"]))
                continue
            todo.append((op, iid, new, lib if (lib and (r["lib_how"] or "") in ("", "auto") and r["lib_item_id"] != lib) else None, None))
        else:
            if not r["active"]:
                continue
            if r["name"] != old:
                skip.append((op, sid, "its name is now %r" % r["name"]))
                continue
            keep = row(db, int(other))
            if not keep or not keep["active"]:
                skip.append((op, sid, "the line %s to keep is not there" % other))
                continue
            todo.append((op, iid, None, None, int(other)))
    return todo, skip


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("dry", "apply", "undo"):
        raise SystemExit(__doc__)
    if a[0] == "undo":
        db = sqlite3.connect(a[1])
        b = json.load(open(a[2], encoding="utf-8"))
        for d in b["rows"]:
            db.execute("UPDATE ots_item SET %s WHERE id=?" % ", ".join("%s=?" % f for f in F), [d[f] for f in F] + [d["id"]])
        for k in b["kit_lines"]:
            db.execute("UPDATE ots_kit_item SET item_id=? WHERE id=?", (k["item_id"], k["id"]))
        for iid in b["added"]:
            db.execute("UPDATE ots_item SET active=0, updated_at=?, updated_by=? WHERE id=?", (now(), "S1589 undo", iid))
        db.commit()
        print("UNDONE %d rows, %d kit lines, %d added switched off" % (len(b["rows"]), len(b["kit_lines"]), len(b["added"])))
        return
    db = sqlite3.connect(a[1])
    ids = lib_ids(a[2])
    if not ids:
        raise SystemExit("the master list cannot be read -- nothing done")
    todo, skip = plan(db, read_ops(a[3]), ids)
    for op, what, why in skip:
        print("SKIP %s %s -- %s" % (op, what, why))
    cnt = {k: sum(1 for t in todo if t[0] == k) for k in ("rename", "fold", "add")}
    if a[0] == "dry":
        for t in todo:
            print("WOULD %s %s" % (t[0], t[1:]))
        print("PLAN %d: %d renamed, %d folded, %d added, %d skipped" % (len(todo), cnt["rename"], cnt["fold"], cnt["add"], len(skip)))
        return
    bpath = a[4]
    if os.path.exists(bpath):
        raise SystemExit("a backup %s is already there -- applied before? nothing done" % bpath)
    rows, kits, added = [], [], []
    for op, iid, _n, _l, other in todo:
        if iid:
            d = row(db, iid)
            d["id"] = iid
            rows.append(d)
        if op == "fold":
            kits += [{"id": k[0], "item_id": k[1]} for k in db.execute("SELECT id, item_id FROM ots_kit_item WHERE item_id=?", (iid,))]
    t = now()
    for op, iid, new, lib, other in todo:
        if op == "rename":
            db.execute("UPDATE ots_item SET name=?, updated_at=?, updated_by=? WHERE id=?", (new, t, WHO, iid))
            if lib:
                db.execute("UPDATE ots_item SET lib_item_id=?, lib_how='auto', lib_at=?, lib_by=? WHERE id=?", (lib, t, WHO, iid))
        elif op == "fold":
            db.execute("UPDATE ots_item SET active=0, updated_at=?, updated_by=? WHERE id=?", (t, WHO + " -- the same as line %d" % other, iid))
            db.execute("UPDATE ots_kit_item SET item_id=? WHERE item_id=?", (other, iid))
        else:
            like = db.execute("SELECT cat, sort FROM ots_item WHERE id=?", (other,)).fetchone()
            nid = db.execute("INSERT INTO ots_item(name, cat, sort, active, updated_at, updated_by, lib_item_id, lib_how, lib_at, lib_by) "
                             "VALUES(?,?,?,1,?,?,?,?,?,?)", (new, like[0], like[1], t, WHO, lib or None, "auto" if lib else None,
                                                            t if lib else None, WHO if lib else None)).lastrowid
            added.append(nid)
    with open(bpath, "w", encoding="utf-8") as fh:
        json.dump({"kit": "S1589_OT_STORE_NAMES2", "at": t, "rows": rows, "kit_lines": kits, "added": added}, fh, ensure_ascii=False, indent=1)
    db.commit()
    print("APPLIED %d: %d renamed, %d folded, %d added, %d skipped" % (len(todo), cnt["rename"], cnt["fold"], cnt["add"], len(skip)))


if __name__ == "__main__":
    main()
