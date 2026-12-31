#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_bankupi.py -- S1759_NK_BANK_UPI (NK Pathology, session 829, 31-Dec-2026). His word 31-Dec 09:23: "Update all our systems and records with this bank UPI".

What the bank received by UPI for the lab, day by day, by the day the patient paid:
  1. the bank's own daily report (upi_txn / upi_statement, unit 'lab': written by finance_upi.py, only read here) -- it wins on every day it has;
  2. on a day without one, the day's total from the lab's account statement, kept in NK's own table lab_bank_day (finance.db). The bank credits the account one day after the
     patient pays, so a credit stands on the day before it. Totals only: no name, no reference, no account number.
A day neither has is a day the bank has not reported yet: the month then takes what reception entered for it, and the page says so. What reception entered is never changed.

  python3 lab_bankupi.py load <file of "YYYY-MM-DD rupees" lines> <finance.db>      the installer's step; the same file twice changes nothing."""
import datetime as dt
import re
import sqlite3
import sys

TABLE = "CREATE TABLE IF NOT EXISTS lab_bank_day (day TEXT PRIMARY KEY, amount_p INTEGER NOT NULL, source TEXT NOT NULL, who TEXT, at TEXT NOT NULL)"


def read(con, a, b):
    """{day: (rupees, 'report' or 'statement')} from day a to day b."""
    out = {}
    if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lab_bank_day'").fetchone():
        out.update((d, (round(p / 100.0, 2), "statement")) for d, p in con.execute("SELECT day, amount_p FROM lab_bank_day WHERE day>=? AND day<=?", (a, b)))
    out.update((d, (round((p or 0) / 100.0, 2), "report")) for d, p in con.execute("SELECT statement_date, SUM(parsed_total_p) FROM upi_statement WHERE unit='lab' AND statement_date>=? AND statement_date<=? GROUP BY 1", (a, b)))
    out.update((d, (round((p or 0) / 100.0, 2), "report")) for d, p in con.execute("SELECT txn_date, SUM(amount_p) FROM upi_txn WHERE unit='lab' AND txn_date>=? AND txn_date<=? GROUP BY 1", (a, b)))
    return out


def reach(con):
    """(the first day, the last day the bank's figures have); ('9999', '') while there are none."""
    xs = [r for r in (con.execute("SELECT MIN(txn_date), MAX(txn_date) FROM upi_txn WHERE unit='lab'").fetchone(),
                      con.execute("SELECT MIN(day), MAX(day) FROM lab_bank_day").fetchone() if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lab_bank_day'").fetchone() else (None, None)) if r[0]]
    return (min(r[0] for r in xs), max(r[1] for r in xs)) if xs else ("9999", "")


def blend(entered, bank):
    """The month's UPI from {day: entered} and {day: the bank's}: {"upi", "upi_in" as entered, "upi_bk" days by the bank, "upi_wait" the days it has not reported, "upi_open" what was entered on them}."""
    wait = [d for d in sorted(entered) if d not in bank]
    late = round(sum(entered[d] for d in wait), 2)
    return {"upi": round(sum(bank[d] for d in entered if d in bank) + late, 2), "upi_in": round(sum(entered.values()), 2), "upi_bk": len(entered) - len(wait), "upi_wait": wait, "upi_open": late}


def load(path, db, who="S1759"):
    """The statement's day totals into lab_bank_day: (days in the file, days written)."""
    rows = []
    for ln in open(path, encoding="utf-8"):
        m = re.match(r"^(20\d\d-\d\d-\d\d) (\d+\.\d\d)$", ln.strip())
        if ln.strip() and not m:
            raise SystemExit("not a day and an amount: line %d" % (len(rows) + 1))
        if m:
            dt.date.fromisoformat(m.group(1))
            rows.append((m.group(1), int(round(float(m.group(2)) * 100))))
    if len(set(d for d, _p in rows)) != len(rows):
        raise SystemExit("a day stands twice in the file")
    con = sqlite3.connect(db, timeout=60)
    try:
        con.execute("BEGIN IMMEDIATE")
        con.execute(TABLE)
        have = dict(con.execute("SELECT day, amount_p FROM lab_bank_day"))
        new = [(d, p) for d, p in rows if have.get(d) != p]
        at = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
        con.executemany("INSERT INTO lab_bank_day (day, amount_p, source, who, at) VALUES (?,?,'account statement',?,?) ON CONFLICT(day) DO UPDATE SET amount_p=excluded.amount_p, source=excluded.source, who=excluded.who, at=excluded.at",
                        [(d, p, who, at) for d, p in new])
        con.commit()
    finally:
        con.close()
    return len(rows), len(new)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "load":
        sys.exit("lab_bankupi.py load <file> <finance.db>")
    print("lab_bank_day: %d days in the file, %d written" % load(sys.argv[2], sys.argv[3]))
