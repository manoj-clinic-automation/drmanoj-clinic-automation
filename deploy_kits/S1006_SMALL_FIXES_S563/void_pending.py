#!/usr/bin/env python3
"""void_pending.py -- S1006: the pending chhoot / radd entries on VOID slips (made void the old way, before S912 took them back)
are marked 'replaced', as every void path now does -- so Shavez's count, his list and the month page agree. Run by the installer
only; the ids it touched are written to a file so --undo puts exactly those back. Counts only on screen.
    python3 void_pending.py --apply <db> <ids file>      python3 void_pending.py --undo <db> <ids file>      --count <db>"""
import datetime as dt
import os
import sqlite3
import sys

NOTE = "slip void (S1006)"


def _con(db):
    c = sqlite3.connect("file:%s?mode=rw" % db, uri=True, timeout=30)
    c.execute("PRAGMA busy_timeout=30000")
    return c


def count(db):
    c = _con(db)
    try:
        return c.execute("SELECT COUNT(*) FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE a.state='pending' AND s.state='void' AND a.kind IN ('discount','free') AND COALESCE(a.refund_t,'')<>'cash'").fetchone()[0]
    finally:
        c.close()


def apply(db, ids_file):
    if os.path.exists(ids_file) or marked(db):
        sys.exit("already applied (an ids file, or rows marked %r) -- not applying twice" % NOTE)
    c = _con(db)
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        c.execute("BEGIN IMMEDIATE")
        ids = [r[0] for r in c.execute("SELECT a.id FROM slip_adjust a JOIN slip s ON s.id=a.slip_id "
                                       "WHERE a.state='pending' AND s.state='void' AND a.kind IN ('discount','free') AND COALESCE(a.refund_t,'')<>'cash' ORDER BY a.id")]
        with open(ids_file, "w") as fh:                       # written BEFORE the change: the undo also finds rows by NOTE
            fh.write("".join("%d\n" % i for i in ids))
        os.chmod(ids_file, 0o600)
        for i in ids:
            c.execute("UPDATE slip_adjust SET state='replaced', checked_by='auto', checked_at=?, check_note=? WHERE id=? AND state='pending'",
                      (now, NOTE, i))
        c.commit()
    except BaseException:
        c.rollback()
        if os.path.exists(ids_file):
            os.remove(ids_file)
        raise
    finally:
        c.close()
    return len(ids)


def marked(db):
    c = _con(db)
    try:
        return c.execute("SELECT COUNT(*) FROM slip_adjust WHERE state='replaced' AND check_note=?", (NOTE,)).fetchone()[0]
    finally:
        c.close()


def undo(db, ids_file):
    """Every row this repair marked goes back to pending -- found by its own note (the ids file is the record, not the key)."""
    c = _con(db)
    try:
        c.execute("BEGIN IMMEDIATE")
        n = c.execute("UPDATE slip_adjust SET state='pending', checked_by='', checked_at='', check_note='' "
                      "WHERE state='replaced' AND check_note=?", (NOTE,)).rowcount
        c.commit()
    finally:
        c.close()
    if os.path.exists(ids_file):
        os.replace(ids_file, ids_file + ".undone")
    return n


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--count":
        print("VOIDPEND %d" % count(sys.argv[2]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "--marked":
        print(marked(sys.argv[2]))
    elif len(sys.argv) == 4 and sys.argv[1] == "--apply":
        print("VOIDPEND applied %d" % apply(sys.argv[2], sys.argv[3]))
    elif len(sys.argv) == 4 and sys.argv[1] == "--undo":
        print("VOIDPEND undone %d" % undo(sys.argv[2], sys.argv[3]))
    else:
        sys.exit(__doc__)
