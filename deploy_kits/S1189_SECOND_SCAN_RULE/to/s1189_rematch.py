#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s1189_rematch.py -- S1189_SECOND_SCAN_RULE (08-Dec-2026, Sanjeevni session 656). The 23:59 cron's scan pass, with purchase_app.py
imported WHOLE: `purchase_app.py rematch` runs the file's first __main__ (at the S740 end), so every block after it -- S749 ... S1058,
S1189 -- was never loaded by the nightly pass. Same arguments and the same one line of counts as before; --review lists every paper set
aside as a second scan with the owner's rule's reading (S1189)."""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import purchase_app as pa                                              # noqa: E402

if __name__ == "__main__":
    if "--review" in sys.argv:
        pa._assets_db = os.environ.get("ASSETS_DB", pa._assets_db)
        con = sqlite3.connect(os.environ.get("FINANCE_DB", os.path.join(pa.HERE, "finance.db")), timeout=60)
        con.row_factory = sqlite3.Row
        for line in pa.s1189_review(con):
            print(line)
        sys.exit(0)
    sys.exit(pa._cli_s439(sys.argv))
