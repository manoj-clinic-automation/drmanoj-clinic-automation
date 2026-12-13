#!/usr/bin/env python3
"""S1266_AMIR_FAST_PAGES (S687, 13-Dec-2026) -- the warmer. Every 2 minutes in shop hours (cron # S1266_AMIR_FAST_PAGES) it makes sure the
stock-check report Amir's pages need is already built and kept in /root/finance/_cache/report_cache_s1266.db, so his pages never build it
themselves. Opens finance.db READ-ONLY. Prints one line only when it built something or failed. Off with /root/finance/_off/S1266_OFF or
ALL_OFF. Safe to run by hand at any time; it changes nothing in finance.db.
S1274 (same day): it also keeps the spine proofs Amir's stage needs (stock_app.s1274_warm, a read-only amir_stage)."""
import os
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    if os.path.exists(os.path.join(HERE, "_off", "S1266_OFF")) or os.path.exists(os.path.join(HERE, "_off", "ALL_OFF")):
        return 0
    sys.path.insert(0, HERE)
    os.chdir(HERE)
    db = os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db")
    t0 = time.time()
    try:
        import stock_app as SA                                 # noqa: PLC0415
        con = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=30)
        con.row_factory = sqlite3.Row
        r = con.execute("SELECT MAX(count_id) FROM stock_voucher_line").fetchone()   # _s446_root's own read, without its ensure
        root = int(r[0]) if r and r[0] else None
        if not root:
            return 0
        got = SA.s1266_warm(con, root)
        pk, why = SA.s1274_warm(con, root) if hasattr(SA, "s1274_warm") else (0, "")   # S1274: the spine proofs too
        con.close()
    except Exception as e:                                     # noqa: BLE001
        print("%s S1266 warm FAILED: %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), str(e)[:300]))
        return 1
    if got != "fresh" or pk or (why and why != "off"):
        print("%s S1266 warm count %d: %s; S1274 proofs kept %d%s in %.1f s" % (time.strftime("%Y-%m-%d %H:%M:%S"), root, got, pk,
                                                                               (" (stopped: %s)" % why) if why and why != "off" else "", time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
