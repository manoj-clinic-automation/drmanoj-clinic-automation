#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1242.py -- kit S1242_SINGHAL_LINK (12-Dec-2026, Sanjeevni session 680).
#   usage: python walk_s1242.py <finance_dir> <db_copy> <mode>      mode: kit | none | m1 | m2
#   On a COPY of finance.db: takes every phone-book answer before, applies the mode's data step to the copy, takes them again, judges.
#   kit  = the kit's one link row (Marg's SINGHAL AGENCIES -> his record SHINGHAL AGENCIES)   none = nothing (the control: must go red)
#   m1   = the link written the wrong way round                                               m2   = the link to another record
#   Prints no phone number, no digit of one (F-185): only 'a number' / 'none' and whether two answers are the same.
import os
import sqlite3
import sys

FIN, DB, MODE = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, FIN)
os.environ["FINANCE_DB"] = DB
MARG, MINE = "SINGHAL AGENCIES", "SHINGHAL AGENCIES"
WHO = "owner (S1242, 12-Dec-2026: his phone-book record SHINGHAL is Marg's SINGHAL)"

import purchase_app as pa                                         # noqa: E402
import order_sheet as OS                                          # noqa: E402

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
pa._alias_ensure_s263(con)

def names():
    out = {r[0] for r in con.execute("SELECT vendor_norm FROM purchase_vendor_contact")}
    out |= {r[0] for r in con.execute("SELECT bill_norm FROM purchase_vendor_alias")}
    out |= {MARG, MARG + " BAREILLY"}
    return sorted(out)

def answers(n):
    try:
        c = OS.book_card(con, n)
    except Exception as e:                                        # noqa: BLE001
        c = ("ERR %r" % e,) * 4
    return (pa.book_number(con, n, "call"), pa.book_number(con, n, "order"), pa.book_number(con, n, "pay"),
            tuple(pa.book_shown(con, n)), c[0], c[1], pa._phone_for(con, n))

NAMES = names()
before = {n: answers(n) for n in NAMES}
n_alias0 = con.execute("SELECT COUNT(*) FROM purchase_vendor_alias").fetchone()[0]
other = next((r[0] for r in con.execute("SELECT vendor_norm FROM purchase_vendor_contact WHERE vendor_norm NOT IN (?,?) AND "
                                         "COALESCE(merged_into,'')='' AND COALESCE(phone,'')<>'' ORDER BY vendor_norm", (MARG, MINE))), None)
if MODE == "kit":
    con.execute("INSERT INTO purchase_vendor_alias (bill_norm, register_norm, who, at) VALUES (?,?,?,datetime('now'))", (MARG, MINE, WHO))
elif MODE == "m1":
    con.execute("INSERT INTO purchase_vendor_alias (bill_norm, register_norm, who, at) VALUES (?,?,?,datetime('now'))", (MINE, MARG, WHO))
elif MODE == "m2":
    con.execute("INSERT INTO purchase_vendor_alias (bill_norm, register_norm, who, at) VALUES (?,?,?,datetime('now'))", (MARG, other or "NONE", WHO))
con.commit()
after = {n: answers(n) for n in NAMES}

R = []
def case(name, ok, why=""):
    R.append((name, bool(ok)))
    print("%s %-46s %s" % ("ok  " if ok else "FAIL", name, why))

rec = con.execute("SELECT * FROM purchase_vendor_contact WHERE vendor_norm=?", (MINE,)).fetchone()
d = lambda x: pa._wa_digits(x)
mine_order = d(pa.book_number(con, MINE, "order"))
case("1 his record SHINGHAL is there, not merged away", rec is not None and not (rec["merged_into"] or ""))
case("2 his record holds an order number", bool(mine_order), "a number" if mine_order else "none")
case("3 Marg has no record of its own for SINGHAL", con.execute("SELECT 1 FROM purchase_vendor_contact WHERE vendor_norm=?", (MARG,)).fetchone() is None)
for i, (use, k) in enumerate((("call", 0), ("order", 1), ("pay", 2)), 4):
    a = d(after[MARG][k])
    case("%d SINGHAL's %s number = his record's" % (i, use), bool(a) and a == d(after[MINE][k]), "same" if a and a == d(after[MINE][k]) else ("none" if not a else "differs"))
a = after[MARG]
case("7 the order card's Call number (book_card) for SINGHAL", bool(d(a[4])) and d(a[4]) == d(after[MINE][4]))
case("8 the order card's WhatsApp number (book_card)", bool(d(a[5])) and d(a[5]) == d(after[MINE][5]))
case("9 the 'no number' test (_phone_for) now has one", bool(d(a[6])))
case("10 Marg's bill spelling with BAREILLY finds it too", bool(d(after[MARG + " BAREILLY"][1])) and d(after[MARG + " BAREILLY"][1]) == mine_order)
changed = [n for n in NAMES if n not in (MARG, MARG + " BAREILLY") and before[n] != after[n]]
case("11 no other dealer's numbers changed (%d names)" % (len(NAMES) - 2), not changed, ", ".join(changed[:5]))
case("12 his record itself untouched", before[MINE] == after[MINE])
n_alias1 = con.execute("SELECT COUNT(*) FROM purchase_vendor_alias").fetchone()[0]
case("13 exactly one link row added", n_alias1 == n_alias0 + 1, "%d -> %d" % (n_alias0, n_alias1))
print("on the copy: SINGHAL before -- order number %s; after -- %s" % ("a number" if d(before[MARG][1]) else "none", "a number" if d(after[MARG][1]) else "none"))
fails = sum(1 for _n, ok in R if not ok)
print("WALK %d/%d" % (len(R) - fails, len(R)))
print("FAILS %d" % fails)
