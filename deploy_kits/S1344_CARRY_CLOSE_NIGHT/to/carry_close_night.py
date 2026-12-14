#!/usr/bin/env python3
"""carry_close_night.py -- kit S1344_CARRY_CLOSE_NIGHT (Sanjeevni S703, 15-Dec-2026; his 'yes' 04:44).

Night 7 of the plan v2 night checks went red (FALSE_CARRY 2, Yuvika's carries 80/81): the order book's 00:12 build reads a line 'dropped'
(its window passed at midnight), but S1182's carry close (order_track.s1182_close) runs only inside the daytime order pass (07:00 on), so
the 00:20 data doctor found the carry still open. This script runs that SAME close once at 00:16, right after the 00:12 build (it waits for
the build's lock) -- nothing new is decided here: the carries the book reads 'came' or 'dropped' are closed exactly as the daytime pass
closes them (dropped_by 'book_came' / 'book_dropped', audited s1182_carry_closed, one way). A carry whose line is on the way, still to come
or out of stock stays open.

Off: /root/finance/_off/ALL_OFF or /root/finance/_off/S1344_OFF (nothing read, nothing written); S1182's own switch (book.pages without
'carry') and a stale or missing book also close nothing. Any fault: rolled back, one line in the log, exit 0.

    python3 carry_close_night.py run [--db PATH] [--now YYYY-MM-DDTHH:MM:SS]      (--now only for a walk)
"""
import datetime as dt
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB_DEFAULT = os.path.join(HERE, "finance.db")
OFFS = (os.path.join(HERE, "_off", "ALL_OFF"), os.path.join(HERE, "_off", "S1344_OFF"))
KIT = "S1344_CARRY_CLOSE_NIGHT"


def main(argv):
    a = argv[1:]
    if not a or a[0] != "run":
        print("usage: carry_close_night.py run [--db PATH] [--now ISO]")
        return 2
    stamp = dt.datetime.now().replace(microsecond=0)
    now = dt.datetime.fromisoformat(a[a.index("--now") + 1]) if "--now" in a else stamp
    for off in OFFS:
        if os.path.exists(off):
            print("%s %s: %s -- nothing done" % (stamp.isoformat(" ")[:16], KIT, os.path.basename(off)))
            return 0
    db = a[a.index("--db") + 1] if "--db" in a else DB_DEFAULT
    sys.path.insert(0, HERE)
    con = sqlite3.connect(db, timeout=60)
    try:
        import order_track as OT                                 # noqa: PLC0415 -- beside this file
        n = OT.s1182_close(con, now, who="night")
        print("%s %s: %d carr%s closed (the book reads came / dropped)" % (stamp.isoformat(" ")[:16], KIT, n, "y" if n == 1 else "ies"))
    except Exception as e:                                       # noqa: BLE001 -- the carries as before; the daytime pass still runs
        try:
            con.rollback()
        except sqlite3.Error:
            pass
        print("%s %s: nothing closed -- %s: %s" % (stamp.isoformat(" ")[:16], KIT, type(e).__name__, str(e)[:160]))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
