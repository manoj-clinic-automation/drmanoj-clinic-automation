#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""correct_s1428.py <finance.db> [--apply] -- S1428: two reception day totals put right, on the owner's word (16-Dec-2026 20:38 IST:
"Remove the older entries of October and December. So that the record is corrected").
  25-Oct-2026 (a Sunday, no visit, no slip): Saturday the 24th's whole sheet had been typed under it. The day is taken away from
     clinic_register_day and clinic_physio_day, exactly as the counter sheet's own "Clear this day" does.
  07-Dec-2026: physiotherapy cash 2,450 -> 1,450 (the day's eight slips); UPI 250 stands.
Each is done only when every figure is still the one read on 16-Dec; anything else is left alone and said. Old figures go to audit_log.
Prints one line each -- READY / DONE / ALREADY / CHANGED -- and never a patient. Exit 0 unless the database could not be written."""
import datetime as dt
import json
import sqlite3
import sys

OCT, SAT, DEC, WHO = "2026-10-25", "2026-10-24", "2026-12-07", "manoj"
REG = dict(cons_cash_p=1010000, cons_upi_p=270000, xray_cash_p=720000, xray_upi_p=50000, proc_cash_p=100000, dress_cash_p=5000)
PHY = dict(cash_p=140000, upi_p=25000)


def run(path, apply):
    con = sqlite3.connect(path if apply else "file:%s?mode=ro" % path, uri=not apply, timeout=30, isolation_level=None)
    con.row_factory = sqlite3.Row
    if apply:
        con.execute("BEGIN IMMEDIATE")
    now = dt.datetime.now().isoformat(timespec="seconds")

    def row(t, d):
        r = con.execute("SELECT * FROM %s WHERE business_date=?" % t, (d,)).fetchone()
        return dict(r) if r else None

    def audit(t, d, action, before, after):
        con.execute("INSERT INTO audit_log (table_name,row_id,action,before_json,after_json,by_whom,at) VALUES (?,?,?,?,?,?,?)",
                    (t, d, action, json.dumps(before, ensure_ascii=False), None if after is None else json.dumps(after, ensure_ascii=False), WHO, now))
    out = []
    reg, phy, sat = row("clinic_register_day", OCT), row("clinic_physio_day", OCT), row("clinic_register_day", SAT)
    if reg is None and phy is None:
        out.append("25-Oct: ALREADY taken away")
    elif (reg and phy and sat and all(reg[k] == v for k, v in REG.items()) and all(phy[k] == v for k, v in PHY.items())
          and all(reg[k] == sat[k] for k in REG if k != "dress_cash_p")
          and all(not v for k, v in reg.items() if k.endswith("_p") and k not in REG)):
        if apply:
            con.execute("DELETE FROM clinic_register_day WHERE business_date=?", (OCT,))
            con.execute("DELETE FROM clinic_physio_day WHERE business_date=?", (OCT,))
            audit("clinic_register_day", OCT, "delete", reg, None)
            audit("clinic_physio_day", OCT, "delete", phy, None)
        out.append("25-Oct: %s - Saturday's sheet under Sunday's date, physio 1,650 with it" % ("DONE" if apply else "READY"))
    else:
        out.append("25-Oct: CHANGED since 16-Dec - left alone")
    phy = row("clinic_physio_day", DEC)
    if phy and phy["cash_p"] == 145000 and phy["upi_p"] == 25000:
        out.append("07-Dec: ALREADY 1,450")
    elif phy and phy["cash_p"] == 245000 and phy["upi_p"] == 25000:
        if apply:
            con.execute("UPDATE clinic_physio_day SET cash_p=145000, updated_by=?, updated_at=? WHERE business_date=?", (WHO, now.replace("T", " "), DEC))
            audit("clinic_physio_day", DEC, "update", phy, row("clinic_physio_day", DEC))
        out.append("07-Dec: %s - physio cash 2,450 -> 1,450" % ("DONE" if apply else "READY"))
    else:
        out.append("07-Dec: CHANGED since 16-Dec - left alone")
    if apply:
        con.execute("COMMIT")
    con.close()
    return out


if __name__ == "__main__":
    for line in run(sys.argv[1], "--apply" in sys.argv[2:]):
        print(line)
