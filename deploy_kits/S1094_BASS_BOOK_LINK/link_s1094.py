#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""link_s1094.py -- kit S1094_BASS_BOOK_LINK (Sanjeevni S612, 04-Dec-2026). Marg's two names of Bass Pharma reach the phone book's row.
  python link_s1094.py FINANCE_DIR DB check|apply|undo
check: prints 'BEFORE <n>' (n = Marg names that find a number) and whether each link is there. apply/undo write only purchase_vendor_alias.
Never prints a number."""
import sqlite3
import sys

FIN, DB, ACT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, FIN)
import purchase_app as P                                    # noqa: E402

REG = "BASS PHARMA DISTRIBUTORS"
BILLS = ("BASS PHARMA DISTRIBUTORS PVT LTD", "BASS PHARMA DISTRIBUTORS PVT")
WHO = "owner (S612 kit S1094, 04-Dec-2026)"
con = sqlite3.connect(DB, timeout=30)
con.row_factory = sqlite3.Row


def found():
    return sum(1 for b in BILLS if P._wa_digits(P.book_number(con, b, "pay")))


def links():
    return [b for b in BILLS if con.execute("SELECT 1 FROM purchase_vendor_alias WHERE bill_norm=? AND register_norm=?", (b, REG)).fetchone()]


if ACT == "check":
    print("CHECK found %d of %d . links %d . register row %s" % (found(), len(BILLS), len(links()),
          "there" if con.execute("SELECT 1 FROM purchase_vendor_contact WHERE vendor_norm=?", (REG,)).fetchone() else "MISSING"))
elif ACT == "apply":
    P._alias_ensure_s263(con)
    for b in BILLS:
        if con.execute("SELECT 1 FROM purchase_vendor_contact WHERE vendor_norm=?", (b,)).fetchone():
            print("REFUSED: %s has its own phone-book row" % b)
            sys.exit(1)
        r = con.execute("SELECT register_norm FROM purchase_vendor_alias WHERE bill_norm=?", (b,)).fetchone()
        if r and r[0] != REG:
            print("REFUSED: %s is linked to another row" % b)
            sys.exit(1)
    con.executemany("INSERT OR IGNORE INTO purchase_vendor_alias (bill_norm, register_norm, who, at) VALUES (?,?,?,?)",
                    [(b, REG, WHO, P.now_iso()) for b in BILLS])
    con.commit()
    print("APPLIED found %d of %d . links %d" % (found(), len(BILLS), len(links())))
elif ACT == "undo":
    con.executemany("DELETE FROM purchase_vendor_alias WHERE bill_norm=? AND register_norm=? AND who=?", [(b, REG, WHO) for b in BILLS])
    con.commit()
    print("UNDONE found %d of %d . links %d" % (found(), len(BILLS), len(links())))
