#!/usr/bin/env python3
"""new_names.py -- S1548_DAY_NAMES (the parent, S755, 22-Dec-2026; the owner 15:55 and his 'Proceed' 15:58): THE NAMES OF TODAY'S NEW PATIENTS, EACH TIME THE
CONSULTATION REPORT IS EXPORTED. docterz_pickup.take() starts this file, in its own process, for every consultation report it takes, any number of times a day.
It reads that stored report (never through the tracker, whose road takes a quarter of an hour) and writes only what is not there yet:
  patient_ref   a clinic ID the list does not hold: its ID, name, mobile, Docterz UID, the day. A row that is there with no name, or no mobile, gets it; what an old row holds
                is never changed -- the tracker's own sync (finance_patient_sync.py) stays the one that fills and corrects the rest, minutes later.
  slip          a new patient's slip of that day with no name yet: the name (as slip_log.fill_new_names, which waits for the revenue sheet).
Then the Call Console: its own builder (/root/wa/portal_console.py, S1548) tops its patient list up from patient_ref. When a new number came in, the builder is started at
once under its own lock, except in the minutes left to its ten-minute run (:X7 to :X0), which then brings the names itself. OFF: /root/finance/_off/S1548 or ALL_OFF.
A walk or a copy never starts the builder (NEW_NAMES_LIVE_DB). Counts only in its log; no patient name or number in this file (F-185).

    /root/wa/venv/bin/python3 -B /root/finance/new_names.py --export ID [--db PATH] [--no-build]
"""
import argparse
import csv
import datetime as dt
import fcntl
import io
import os
import re
import sqlite3
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "S1548 1.0"
DB_DEFAULT = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
LIVE_DB = os.environ.get("NEW_NAMES_LIVE_DB", "/root/finance/finance.db")
OFF = [os.environ.get("S1548_OFF", "/root/finance/_off/S1548"), "/root/finance/_off/ALL_OFF"]
BUILD = ["/root/wa/venv/bin/python3", "/root/wa/portal_console.py", "--build", "--with-myop-reconcile", "--days", "60"]      # console_kick.py's own command
BUILD_LOCK = os.environ.get("NEW_NAMES_BUILD_LOCK", "/root/wa/console_cron.lock")
BUILD_LOG = os.environ.get("NEW_NAMES_BUILD_LOG", "/root/wa/logs/console_cron.log")
CONSOLE_OFF = os.environ.get("NEW_NAMES_CONSOLE_OFF", "/root/wa/console_kick.OFF")
UID_OK = re.compile(r"[A-Z0-9]{8,14}")                                # evening_check.py / revenue.py: only a UID-shaped row is a patient
NO_MOBILE = "1111111111"


def now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None)


def mobile(v):
    """The tracker's clean_mobile: ten digits from 6-9, or ''."""
    s = re.sub(r"\D", "", re.sub(r"\.0+$", "", str(v or "").strip()))
    if len(s) == 12 and s.startswith("91"):
        s = s[2:]
    if len(s) == 11 and s.startswith("0"):
        s = s[1:]
    return s if len(s) == 10 and s[0] in "6789" and s != NO_MOBILE else ""


def cid(v):
    s = re.sub(r"\.0+$", "", str(v or "").strip())
    return str(int(s)) if re.fullmatch(r"\d{1,12}", s) and int(s) else ""


def read(raw, parse_date):
    """[(day, clinic ID, name, mobile, uid)] of a consultation report, one per clinic ID; an ID that names two different people is left out."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    rows = list(csv.reader(io.StringIO(text)))
    idx = {h.strip(): i for i, h in enumerate(rows[0])} if rows else {}
    need = ("Consultation Date", "Clinic Specific Id", "Patient Name", "Mobile", "Patient UID")
    if any(k not in idx for k in need):
        raise ValueError("columns missing: %s" % ", ".join(k for k in need if k not in idx))
    out, two = {}, set()
    for r in rows[1:]:
        d, c, n, m, u = ((r[idx[k]] if len(r) > idx[k] else "").strip() for k in need)
        d, c, n, u = parse_date(d), cid(c), " ".join(n.split())[:80], u.strip()
        if not d or not c or not n or not UID_OK.fullmatch(u):
            continue
        if c in out and out[c][4] != u:
            two.add(c)
        out[c] = (d.isoformat(), c, n, mobile(m), u)
    return [v for k, v in out.items() if k not in two]


def fill(con, rows):
    """dict(new, named, slips, phones): what was written."""
    got = dict(new=0, named=0, slips=0, phones=0)
    for d, c, n, m, u in rows:
        cur = con.execute("SELECT id, COALESCE(name,''), COALESCE(mobile,'') FROM patient_ref WHERE clinic_id=? ORDER BY id LIMIT 1", (c,)).fetchone()
        if cur is None:
            con.execute("INSERT INTO patient_ref (clinic_id, name, phone_last4, mobile, first_seen, patient_uid, last_seen, note) VALUES (?,?,?,?,?,?,?,?)",
                        (c, n, m[-4:], m, d, u, d, ""))
            got["new"] += 1
            got["phones"] += 1 if m else 0
        else:
            if not cur[1].strip():
                con.execute("UPDATE patient_ref SET name=? WHERE id=?", (n, cur[0]))
                got["named"] += 1
            if m and not cur[2].strip():                             # put on the list earlier today by its ID alone (a pharmacy bill)
                con.execute("UPDATE patient_ref SET mobile=?, phone_last4=?, last_seen=? WHERE id=?", (m, m[-4:], d, cur[0]))
                got["phones"] += 1
        got["slips"] += con.execute("UPDATE slip SET name_seen=? WHERE clinic_id=? AND day=? AND is_new=1 AND COALESCE(name_seen,'')='' AND state='ok'", (n, c, d)).rowcount
    con.commit()
    return got


def build(at=None, wait=100):
    """Start the console's builder under its own lock. Returns what happened."""
    at = at or now()
    if os.path.exists(CONSOLE_OFF):
        return "console: switched off"
    if not (7, 0) <= (at.hour, at.minute) <= (22, 50) or at.minute % 10 in (7, 8, 9, 0):
        return "console: its own ten-minute run brings them"
    fh = open(BUILD_LOCK, "a")
    end = time.time() + wait
    try:
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() >= end or now().minute % 10 in (7, 8, 9, 0):
                    return "console: a reading was running; the next one brings them"
                time.sleep(3)
        with open(BUILD_LOG, "a") as log:
            rc = subprocess.run(BUILD, stdout=log, stderr=log, stdin=subprocess.DEVNULL, timeout=540).returncode
        return "console: read again, exit %d" % rc
    except (OSError, subprocess.SubprocessError) as ex:
        return "console: not started (%s)" % type(ex).__name__
    finally:
        fh.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description="S1548 the day's new names")
    ap.add_argument("--export", type=int, required=True)
    ap.add_argument("--db", default=DB_DEFAULT)
    ap.add_argument("--no-build", action="store_true")
    a = ap.parse_args(argv)
    if any(os.path.exists(p) for p in OFF):
        return 0
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import docterz_pickup as DP                                      # noqa: PLC0415 -- its date reader
    con = sqlite3.connect(a.db, timeout=60)
    try:
        r = con.execute("SELECT kind, stored FROM docterz_export WHERE id=?", (a.export,)).fetchone()
        if not r or r[0] != "consultation" or not r[1] or not os.path.isfile(r[1]):
            print("%s export %d: nothing to read" % (now().strftime("%F %T"), a.export))
            return 0
        with open(r[1], "rb") as fh:
            rows = read(fh.read(), DP.parse_date)
        g = fill(con, rows)
    finally:
        con.close()
    say = "" if a.no_build or not g["phones"] or os.path.realpath(a.db) != os.path.realpath(LIVE_DB) else " . " + build()
    print("%s export %d: %d patients, %d new on the list, %d named, %d slips named%s" % (now().strftime("%F %T"), a.export, len(rows), g["new"], g["named"], g["slips"], say))
    return 0


if __name__ == "__main__":
    sys.exit(main())
