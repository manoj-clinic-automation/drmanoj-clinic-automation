#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1637.py -- the walk of kit S1637_DOCTOR_MESSAGES (the parent, S779, 25-Dec-2026). A temporary database with a made-up
supplier_msg: nothing of the box is read or written, nothing is sent.

  python3 walk_s1637.py <folder holding doctor_core.py>

Proves check 'messages': taken by the phone and never reported over 60 min = S2 with the Orders page in its need (an order never:
it settles itself); failed five times = S2; waiting for the phone over two hours inside 08:30-21:00 = S2, never at night; his tests,
the phone check and his visit report never; a row with no number never; older than 30 days never; no number or text in the evidence;
kinds to their projects; run_all opens and closes; Blind with no table; the card's name. On the LIVE doctor_core.py it goes red."""
import datetime as dt
import importlib.util
import os
import sqlite3
import sys
import tempfile

SRC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
TMP = tempfile.mkdtemp(prefix="walk_s1637_")
DBP = os.path.join(TMP, "finance.db")
os.environ.update(DOCTOR_DB=DBP)
PASS, TOTAL = [0], [0]


def ck(label, ok, more=""):
    TOTAL[0] += 1
    PASS[0] += 1 if ok else 0
    print("  %s %s %s" % ("ok  " if ok else "FAIL", label, "" if ok else more))


spec = importlib.util.spec_from_file_location("doctor_core_w", os.path.join(SRC, "doctor_core.py"))
DC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(DC)
N = 15
if not hasattr(DC, "check_messages"):
    ck("M00 doctor_core has the check 'messages'", False)
    TOTAL[0] += N
    print("RESULT walk_s1637 %d/%d" % (PASS[0], TOTAL[0]))
    sys.exit(1)
ck("M00 doctor_core has the check 'messages', run with the database", ("messages", DC.check_messages) in DC.CHECKS and "messages" in DC.WITH_CON)
con = sqlite3.connect(DBP)
con.execute("CREATE TABLE supplier_msg (id INTEGER PRIMARY KEY, month TEXT, vendor_norm TEXT, vendor TEXT, kind TEXT, ref TEXT, channel TEXT, "
            "to_number TEXT, body TEXT, status TEXT, queued_at TEXT, sent_at TEXT, sent_by TEXT, attempts INTEGER DEFAULT 0, last_error TEXT, "
            "last_try_at TEXT, handed_at TEXT)")
FAKE_NO = "9" + "8" * 9                                                   # a made-up ten-digit number, built here (the gate's rule)


def put(kind, status, queued, handed=None, attempts=0, to=FAKE_NO):
    cur = con.execute("INSERT INTO supplier_msg (kind, vendor, to_number, body, status, queued_at, handed_at, attempts) VALUES (?,?,?,?,?,?,?,?)",
                      (kind, "MADE UP TRADERS", to, "Payment of Rs 4,500 sent; call " + FAKE_NO, status, queued, handed, attempts))
    return cur.lastrowid


def T(s):
    return dt.datetime.fromisoformat(s)


def keys(items):
    return {i["key"]: i["severity"] for i in items}


def run(at):
    return DC.check_messages(con, T(at))[0]


ck("M01 an empty queue: nothing", run("2026-12-26 12:00:00") == [])
a = put("neft", "queued", "2026-12-26T10:00:00+05:30", "2026-12-26T10:50:00")
it = run("2026-12-26 11:30:00")
ck("M02 taken 40 min ago, not reported: nothing yet", keys(it) == {}, it)
it = run("2026-12-26 11:55:00")
ck("M03 taken 65 min ago, not reported: S2 'stuck neft', its need names the Orders page", keys(it) == {"stuck neft": "S2"} and "/finance/porders" in it[0]["need"]
   and "#%d" % a in it[0]["evidence"], it)
ck("M04 no number, no message text, no vendor in the evidence or the words", all(FAKE_NO not in x["evidence"] + x["what"] + x["need"] and "MADE UP" not in x["evidence"]
                                                                                 and "4,500" not in x["evidence"] for x in it))
con.execute("DELETE FROM supplier_msg")
put("order", "queued", "2026-12-26T08:00:00", "2026-12-26T08:10:00")
ck("M05 an order taken and not reported: never (it settles itself)", run("2026-12-26 12:00:00") == [])
con.execute("DELETE FROM supplier_msg")
put("cheque", "failed", "2026-12-26T08:00:00", "2026-12-26T08:10:00", attempts=5)
it = run("2026-12-26 12:00:00")
ck("M06 failed five times: S2 'dead cheque'", keys(it) == {"dead cheque": "S2"}, it)
con.execute("DELETE FROM supplier_msg")
put("neft", "failed", "2026-12-26T11:30:00", None, attempts=2)
ck("M07 failed twice, being retried by the queue: nothing", run("2026-12-26 12:00:00") == [])
con.execute("DELETE FROM supplier_msg")
put("stationery", "queued", "2026-12-26T07:00:00")
ck("M08 queued 07:00, at 09:30 (60 min of the phone's hours): nothing", run("2026-12-26 09:30:00") == [])
it = run("2026-12-26 10:45:00")
ck("M09 at 10:45 (135 min): S2 'waiting stationery', the Scan App's", keys(it) == {"waiting stationery": "S2"} and it[0]["project"] == "scan", it)
ck("M10 at 22:00 (the phone's hours over): nothing", run("2026-12-26 22:00:00") == [])
con.execute("DELETE FROM supplier_msg")
for k in ("test", "check", "amir_visit"):
    put(k, "queued", "2026-12-26T08:00:00", "2026-12-26T08:10:00", attempts=5)
put("neft", "queued", "2026-12-26T08:00:00", "2026-12-26T08:10:00", to=None)
put("neft", "failed", "2026-11-10T08:00:00", "2026-11-10T08:10:00", attempts=5)
ck("M11 his tests, the phone check, his visit report, a row with no number, a row older than 30 days: never", run("2026-12-26 12:00:00") == [])
con.execute("DELETE FROM supplier_msg")
DC.ensure(con)
b = put("summary", "queued", "2026-12-26T10:00:00", "2026-12-26T10:05:00")
os.environ["DOCTOR_NOW"] = "2026-12-26 12:00:00"
DC.run_all(con, DC.now(), only=("messages",))
o = con.execute("SELECT key, severity, state, project FROM clinic_finding WHERE \"check\"='messages'").fetchall()
ck("M12 through run_all: one open S2, Sanjeevni's", o == [("stuck summary", "S2", "open", "sanj")], o)
con.execute("UPDATE supplier_msg SET status='sent', sent_at='2026-12-26T12:05:00' WHERE id=?", (b,))
os.environ["DOCTOR_NOW"] = "2026-12-26 12:15:00"
DC.run_all(con, DC.now(), only=("messages",))
o = con.execute("SELECT key, state FROM clinic_finding WHERE \"check\"='messages'").fetchall()
ck("M13 the phone reports it sent: the finding closes by itself", o == [("stuck summary", "fixed")], o)
try:
    DC.check_messages(sqlite3.connect(os.path.join(TMP, "empty.db")), T("2026-12-26 12:00:00"))
    ok = False
except DC.Blind:
    ok = True
ck("M14 no supplier_msg table: blind, never 'all clear'", ok)
ck("M15 the card names it", "messages:'The reception phone\\u2019s messages'" in DC.JS)
con.close()
print("RESULT walk_s1637 %d/%d" % (PASS[0], TOTAL[0]))
sys.exit(0 if PASS[0] == TOTAL[0] else 1)
