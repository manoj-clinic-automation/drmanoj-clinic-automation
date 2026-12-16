#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1430.py <old slip_lookup.py> <new slip_lookup.py> [finance.db, read only] -- made-up slips; with a database, every day of it is also
read by both files: all equal, except a day that used two slip books. Prints counts and days only, never a patient."""
import importlib.util
import sqlite3
import sys

N = [0, 0]


def check(name, ok, why=""):
    N[1] += 1
    N[0] += 1 if ok else 0
    print("%s %s%s" % ("PASS" if ok else "FAIL", name, "" if ok else " -- " + str(why)[:260]))


def load(p, tag):
    s = importlib.util.spec_from_file_location("sl_" + tag, p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


old, new = load(sys.argv[1], "old"), load(sys.argv[2], "new")
con = sqlite3.connect(":memory:")
con.row_factory = sqlite3.Row
con.execute("CREATE TABLE slip(id INTEGER PRIMARY KEY, series TEXT, slip_no INTEGER, day TEXT, clinic_id TEXT, state TEXT)")


def add(day, nos, series="opd", state="ok"):
    for n in nos:
        con.execute("INSERT INTO slip(series,slip_no,day,clinic_id,state) VALUES(?,?,?,?,?)", (series, n, day, "C%s%d" % (series, n), state))


add("2026-01-01", range(2090, 2097))
add("2026-01-02", range(2097, 2101))          # the book ends
add("2026-01-02", [1001, 1002, 1004])         # the new one begins; 1003 left out
add("2026-01-02", range(301, 304), "xp")
add("2026-01-03", range(1005, 1009))
add("2026-01-04", [1012, 1013])               # 1009-1011 left out since the day before
add("2026-01-04", [1014], state="cancelled")
a, b = old.book_check(con, "2026-01-02"), new.book_check(con, "2026-01-02")
opd = [(x["label"], x["first"], x["last"], x["written"], x["skipped"]) for x in b if x["series"] == "opd"]
check("1 two books on one day: a line each, the old book first, nothing skipped between them",
      opd == [("OPD", 2097, 2100, 4, []), ("OPD new", 1001, 1004, 3, [(1003, "not written")])], opd)
check("2 control: the old file names about a thousand numbers as skipped", len(a[0]["skipped"]) > 900, len(a[0]["skipped"]))
rows = [{"clinic_id": "Copd%d" % n} for n in (1001, 2098, 1004, 2097)] + [{"clinic_id": "none"}]
order = lambda m: [r["clinic_id"] for r in m.slip_order(rows, m.slips_for_day(con, "2026-01-02"), "consult")]
check("3 the sections run in the order the books were written", order(new) == ["Copd2097", "Copd2098", "Copd1001", "Copd1004", "none"], order(new))
check("4 control: the old file puts the new book above the morning's", order(old)[0] == "Copd1001", order(old))
check("5 the other book and the next day read as before", [x for x in a if x["series"] == "xp"] == [x for x in b if x["series"] == "xp"]
      and old.book_check(con, "2026-01-03") == new.book_check(con, "2026-01-03"), "")
d4 = new.book_check(con, "2026-01-04")
check("6 numbers really left out are still named, since the day before too", d4 == old.book_check(con, "2026-01-04")
      and [n for n, _w in d4[0]["skipped"]] == [1009, 1010, 1011, 1014], d4)
check("7 no slip table: blanks, no error", new.book_check(sqlite3.connect(":memory:"), "2026-01-02") == [] and new.slips_for_day(sqlite3.connect(":memory:"), "x") == {}, "")
print("RESULT S1430 %d/%d" % tuple(N))
if len(sys.argv) > 3:
    r = sqlite3.connect("file:%s?mode=ro" % sys.argv[3], uri=True, timeout=30)
    r.row_factory = sqlite3.Row
    days = [x[0] for x in r.execute("SELECT DISTINCT day FROM slip ORDER BY day")]
    diff = []
    for d in days:
        if old.book_check(r, d) != new.book_check(r, d) or dict(old.slips_for_day(r, d)) != dict(new.slips_for_day(r, d)):
            diff.append(d)
    print("DAYS %d . different: %s" % (len(days), ", ".join(diff) or "none"))
    for d in diff:
        print("   " + d + " " + " . ".join("%s %d-%d %d written %d skipped" % (x["label"], x["first"], x["last"], x["written"], len(x["skipped"])) for x in new.book_check(r, d)))
