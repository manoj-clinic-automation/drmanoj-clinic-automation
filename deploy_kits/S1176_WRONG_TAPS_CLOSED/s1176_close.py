#!/usr/bin/env python3
# s1176_close.py DB (--check | --apply | --undo) [--who WHO] -- kit S1176_WRONG_TAPS_CLOSED, the data step of his ruling (16:11 IST 07-Dec-2026:
# "November all bills rechecked, these must be wrong taps by receptionist, so must be 2nd December Yuvika ... 2 from October must also be junk").
# Seven order lines, each named with its item, closed through hub_panels' own 'never came' write (supplied 0, short 1, arrived_by
# owner:never_came, its audit row) -- run from the finance folder. Every line is checked first (the item as named, no Marg bill on it,
# not already closed); ANY line not as expected -> nothing is written, the line named. Before-values kept in s1176_close for --undo.
# Prints no phone number.
import json, sqlite3, sys
LINES = [(31, "PRETOL 8", "SHIVAAZ FORMULATIONS", "2026-10-02"), (174, "FLACORT 6", "KEDAR PHARMACEUTICAL", "2026-11-02"),
         (245, "FENARIC T4 TAB", "SHRADDHA MEDICOSE", "2026-11-10"), (269, "VINDON", "SHIVAAZ FORMULATIONS", "2026-11-13"),
         (364, "KNEE SUPPORT M HINGED", "YUVIKA SURGICALS", "2026-12-02"), (365, "L S BELT XXL CONT GRAY UNI", "YUVIKA SURGICALS", "2026-12-02"),
         (366, "L S BELT XXXL CONT GRAY UNISO", "YUVIKA SURGICALS", "2026-12-02")]
FIELDS = ("supplied", "short", "missing", "arrived_by", "arrived_at")
DDL = "CREATE TABLE IF NOT EXISTS s1176_close (line_id INTEGER PRIMARY KEY, before TEXT NOT NULL, at TEXT NOT NULL, undone_at TEXT)"


def main(argv):
    db, mode = argv[1], argv[2]
    who = argv[argv.index("--who") + 1] if "--who" in argv else "manoj (his ruling 16:11 07-Dec, S1176)"
    con = sqlite3.connect(db, timeout=30)
    if mode == "--undo":
        con.execute(DDL)
        n = 0
        for lid, before in con.execute("SELECT line_id, before FROM s1176_close WHERE undone_at IS NULL").fetchall():
            b = json.loads(before)
            con.execute("UPDATE purchase_order_line SET %s WHERE id=?" % ", ".join("%s=?" % k for k in FIELDS), tuple(b[k] for k in FIELDS) + (lid,))
            con.execute("UPDATE s1176_close SET undone_at=datetime('now','localtime') WHERE line_id=?", (lid,))
            n += 1
        con.commit()
        print("S1176 undo: %d line(s) put back" % n)
        return 0
    bad, rows = [], []
    for lid, item, vendor, day in LINES:
        r = con.execute("SELECT l.item, o.vendor, substr(o.created_at,1,10), l.billed_bill_no, l.supplied, l.short, l.missing, l.arrived_by, l.arrived_at "
                        "FROM purchase_order_line l JOIN purchase_order o ON o.id=l.order_id WHERE l.id=?", (lid,)).fetchone()
        if r is None:
            bad.append("%d not there" % lid); continue
        if r[0] != item or not str(r[1] or "").startswith(vendor) or r[2] != day:
            bad.append("%d is %s / %s / %s, not %s" % (lid, r[0], str(r[1])[:22], r[2], item)); continue
        if str(r[3] or "").strip():
            bad.append("%d %s: Marg bill %s now carries it" % (lid, item, r[3])); continue
        if r[7] == "owner:never_came":
            bad.append("%d %s: already marked never came" % (lid, item)); continue
        rows.append((lid, item, vendor, dict(zip(FIELDS, r[4:9]))))
    if bad:
        print("S1176 data step REFUSED, nothing written: " + " | ".join(bad))
        return 2
    print("S1176 lines: " + " | ".join("%d %s (%s) was %s by %s" % (lid, item, v[:14], "came %s" % b["supplied"] if b["supplied"] else "not tapped",
                                                                      b["arrived_by"] or "-") for lid, item, v, b in rows))
    if mode == "--check":
        return 0
    sys.path.insert(0, ".")
    import hub_panels as H
    con.execute(DDL)
    for lid, item, vendor, b in rows:
        con.execute("INSERT OR REPLACE INTO s1176_close (line_id, before, at, undone_at) VALUES (?,?,datetime('now','localtime'),NULL)", (lid, json.dumps(b)))
    con.commit()
    done = []
    for lid, item, vendor, b in rows:
        res, code = H._act(con, who, dict(do="never_came", lid=lid))
        done.append("%d %s" % (lid, "closed" if code == 200 and res.get("ok") else "NOT closed (%s)" % res.get("error")))
    print("S1176 closed: " + " | ".join(done))
    return 0 if all(d.endswith("closed") and "NOT" not in d for d in done) else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv))
