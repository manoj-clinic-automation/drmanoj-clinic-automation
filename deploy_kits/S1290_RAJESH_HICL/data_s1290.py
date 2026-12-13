#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_s1290.py -- kit S1290_RAJESH_HICL (Scan App S689, 13-Dec-2026, his 22:27: 'his name is Rajesh, not Rakesh'). DATA ONLY.
The vendor 'Rakesh (HICL)' (made by S1279 for Dr Manoj's Professional Indemnity) is renamed 'Rajesh (HICL)'; the licence that names it
as its issuer and the WhatsApp greeting on that licence ('Namaste Rakesh ji') follow; one history line on the licence. The phone he
added stays as it is (never read out here). One transaction; a second run changes nothing.
    python3 -B data_s1290.py --db <assets.db> [--dry] [--check]
"""
import datetime
import sqlite3
import sys

OLD, NEW = "Rakesh (HICL)", "Rajesh (HICL)"
WHO = "S1290 (his word 22:27 13-Dec)"


def now_s():
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")


def state(db):
    old = db.execute("SELECT * FROM vendors WHERE name=?", (OLD,)).fetchall()
    new = db.execute("SELECT * FROM vendors WHERE name=?", (NEW,)).fetchall()
    return old, new


def run(db, dry=False):
    old, new = state(db)
    if not old:
        if len(new) == 1:
            return []
        raise SystemExit("STOP: no vendor '%s' and no single '%s' -- nothing done" % (OLD, NEW))
    if len(old) != 1 or new:
        raise SystemExit("STOP: %d '%s' and %d '%s' -- nothing done" % (len(old), OLD, len(new), NEW))
    vid = old[0]["id"]
    items = [r[0] for r in db.execute("SELECT item_id FROM lic_meta WHERE vendor_id=? OR issuer=?", (vid, OLD))]
    out = ["vendor '%s' renamed '%s' (its phone kept as you added it)" % (OLD, NEW)]
    for iid in items:
        what = (db.execute("SELECT what FROM renewal_item WHERE id=?", (iid,)).fetchone() or ["licence %d" % iid])[0]
        out.append("%s: issued by '%s'; WhatsApp greeting 'Namaste Rajesh ji'" % (what, NEW))
    if dry:
        return out
    db.execute("UPDATE vendors SET name=? WHERE id=? AND name=?", (NEW, vid, OLD))
    db.execute("UPDATE lic_meta SET issuer=? WHERE issuer=?", (NEW, OLD))
    try:
        db.execute("UPDATE lic_plan SET wa_name='Rajesh' WHERE wa_name='Rakesh' AND item_id IN (%s)" % ",".join("?" * len(items)), items) if items else None
    except sqlite3.OperationalError:
        pass
    for iid in items:
        db.execute("INSERT INTO lic_event(item_id, at, what, channel, by_whom, text) VALUES(?,?,?,?,?,?)",
                   (iid, now_s(), "settings", "", WHO, "the HICL contact's name corrected: Rajesh, not Rakesh"))
    db.commit()
    return out


def check(db):
    old, new = state(db)
    if old or len(new) != 1:
        return False
    bad = db.execute("SELECT COUNT(*) FROM lic_meta WHERE issuer=?", (OLD,)).fetchone()[0]
    try:
        bad += db.execute("SELECT COUNT(*) FROM lic_plan p JOIN lic_meta m ON m.item_id=p.item_id WHERE m.vendor_id=? AND p.wa_name='Rakesh'",
                          (new[0]["id"],)).fetchone()[0]
    except sqlite3.OperationalError:
        pass
    return bad == 0


if __name__ == "__main__":
    a = sys.argv[1:]
    dbp = a[a.index("--db") + 1]
    db = sqlite3.connect(("file:%s?mode=ro" % dbp) if "--check" in a or "--dry" in a else dbp, uri=True, timeout=30)
    db.row_factory = sqlite3.Row
    if "--check" in a:
        print("CHECK OK" if check(db) else "CHECK NOT YET")
        sys.exit(0)
    lines = run(db, dry="--dry" in a)
    for ln in lines:
        print("      " + ln)
    print("DONE %d" % len(lines))
