#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_state_export.py -- kit S1199_LAB_STATE_NIGHTLY (NK Pathology, session 661, 08-Dec-2026). NK PATHOLOGY'S FILE.

WHY. lab.db (/root/labdata) holds two kinds of table. Labmate's (bills, bill_tests, test_master, receipts, ...) are
rebuilt by lab_reader.py from Labmate's own copies, so they need no backup of their own. The rest is the SERVER'S RECORD
and lives nowhere else (A-D257, A-D258): the staff's answers and corrections (lab_answer, S1198), the discharge stamp
numbers (lab_discharge, S1198), the admissions loaded once from the discharge workbook and their payments (admissions,
dth_payments, lab_k2.py S1193), the DTH statement lines of the 2025 gap (stmt_lines) and the join (admission_bill).
Plan s5 / K3: lab.db must be in the nightly encrypted bundle before the staff app goes live.

WHAT. Once a night (cron 01:40 IST, ten minutes before clinic_state_backup.py at 01:50) this makes
/root/labdata/state/lab_state.db: an online-backup copy of lab.db (consistent while the reader writes) with every table
NOT in KEEP dropped, VACUUMed, integrity-checked, and a table _export (taken_at, the row count of every kept table)
written into it -- then swapped in atomically. The encrypted nightly carries that one small file. A copy that fails its
integrity check is never swapped in (the last good one stays, and the run exits 1 so the log says so).

  python3 lab_state_export.py run         make it now
  python3 lab_state_export.py check FILE  print the counts inside a restored copy (the drill)

Never prints a name or a number of a patient: counts only. Mode 600 on the file, 700 on the folder.
"""
import datetime as dt
import os
import sqlite3
import sys

KIT = "S1199_LAB_STATE_NIGHTLY"                      # + S1204 (lm_activity kept) + S1521 (every table of NK's own)
LAB_HOME = os.environ.get("LAB_HOME", "/root/labdata")
SRC = os.environ.get("LAB_DB", os.path.join(LAB_HOME, "lab.db"))
OUT_DIR = os.path.join(LAB_HOME, "state")
OUT = os.path.join(OUT_DIR, "lab_state.db")
KEEP = ("lab_answer", "lab_discharge", "admissions", "dth_payments", "stmt_lines", "admission_bill", "k2_state",
        "k2_loads", "settings", "copies",
        "lm_activity")                                  # S1204: Labmate's activity log, kept append-only -- a row later
                                                        # removed inside Labmate exists nowhere else (session 665)
OWN = ("lab_", "staff_", "dthpay_")                      # S1521: NK's own tables by their names, so that one added later is never left out: reception's
                                                        # entries, the payments taken, the discounts, the taps of the month's accounts, DTH's statements and their scans
MARKS = ("lab_push_sent", "lab_act_sent", "lab_staff_sent")     # what was pushed to a phone: of no use in a restore
BLANK = {"lab_send": "mobile=NULL, text=''"}            # a number kept 7 days here is not kept longer there
MUST = ("admissions",)                                  # lab_k2's working copy: its absence is a fault, not a choice
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def now():
    return dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def counts(c):
    out = {}
    for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND"
                          " name<>'_export' ORDER BY name"):
        out[t] = c.execute('SELECT COUNT(*) FROM "%s"' % t.replace('"', '""')).fetchone()[0]
    return out


def run():
    if not os.path.isfile(SRC):
        print("%s lab_state_export: %s not there" % (now(), SRC))
        return 1
    os.makedirs(OUT_DIR, mode=0o700, exist_ok=True)
    os.chmod(OUT_DIR, 0o700)
    tmp = OUT + ".tmp"
    for p in (tmp, tmp + "-journal"):
        if os.path.exists(p):
            os.remove(p)
    src = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True, timeout=60)
    dst = sqlite3.connect(tmp)
    os.chmod(tmp, 0o600)
    try:
        src.backup(dst)
    finally:
        src.close()
    have = [r[0] for r in dst.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    missing = [t for t in MUST if t not in have]
    for t in have:
        if t not in KEEP and (not t.startswith(OWN) or t in MARKS):
            dst.execute('DROP TABLE "%s"' % t.replace('"', '""'))
    for t, x in BLANK.items():
        if t in have:
            dst.execute("UPDATE %s SET %s" % (t, x))
    dst.commit()
    dst.execute("VACUUM")
    ic = dst.execute("PRAGMA integrity_check").fetchone()[0]
    n = counts(dst)
    dst.execute("CREATE TABLE _export (k TEXT PRIMARY KEY, v TEXT)")
    dst.execute("INSERT INTO _export VALUES ('taken_at', ?)", (now(),))
    dst.execute("INSERT INTO _export VALUES ('kit', ?)", (KIT,))
    for t, v in n.items():
        dst.execute("INSERT INTO _export VALUES (?, ?)", ("rows." + t, str(v)))
    dst.commit()
    dst.close()
    if ic != "ok" or missing:
        print("%s lab_state_export: NOT swapped in -- integrity %s; missing %s" % (now(), ic, ",".join(missing) or "-"))
        os.remove(tmp)
        return 1
    os.replace(tmp, OUT)
    print("%s lab_state_export: %s %d KB; %s" % (now(), os.path.basename(OUT), os.path.getsize(OUT) // 1024,
                                                 " . ".join("%s %d" % kv for kv in n.items())))
    return 0


def check(path):
    c = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    ic = c.execute("PRAGMA integrity_check").fetchone()[0]
    ex = dict(c.execute("SELECT k, v FROM _export"))
    n = counts(c)
    same = all(str(n.get(k[5:], "")) == v for k, v in ex.items() if k.startswith("rows."))
    print("CHECK integrity %s; taken %s; tables %d; counts %s; %s" % (
        ic, ex.get("taken_at", "?"), len(n), "equal to its own record" if same else "DIFFER from its own record",
        " . ".join("%s %d" % kv for kv in n.items())))
    return 0 if ic == "ok" and same else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        sys.exit(run())
    if len(sys.argv) > 2 and sys.argv[1] == "check":
        sys.exit(check(sys.argv[2]))
    print(__doc__)
    sys.exit(2)
