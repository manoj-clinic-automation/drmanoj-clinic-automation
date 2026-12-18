#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
docterz_ingest.py -- S223: read the clinic's Day Revenue sheets from Google Drive into finance.db.

WHY DRIVE AND NOT THE PC. The tracker already writes `Staff_Action_Today_<date>.xlsx` and Drive
already syncs it, continuously, since 04-Jul-2026. So Phase 1 needs no new export, no new push,
and NOTHING that breaks when the tracker PC is switched off. Proved at the S223 open: the box's own
service account lists 147 files in that folder.

THE DATE CONVENTION. The file dated D carries the sheet for the LAST BUSINESS DAY BEFORE D --
usually D-1, but D-2 across a Sunday with no file. This module never guesses: it reads the date off
the sheet's own A1 banner. The filename is used for nothing but logging.

TWO EXPORTS OF ONE DAY. If two files carry the same business date, the one Drive modified LATER
wins -- the S221 rule, applied here.

WHAT IT STORES. Two tables. `clinic_day_revenue` -- one row per business day, counts and money.
`clinic_day_line` -- the itemised lines, added at S223 when the owner asked for the per-patient
table: section, serial, patient, clinic ID, amount, mode, shift. That is his own recorded ruling
for this screen, **clinic ID + NAME on the view, no mobile**.

NO MOBILE NUMBER EXISTS IN THE SOURCE SHEET and none is derived. Nothing identifying is ever
printed to the log, and F-185 still governs the repository absolutely: no identity of any kind in
a kit file, a test fixture, or an evidence file. It lives in finance.db, behind the same SSO gate
as every other screen that already names a patient.

    /root/wa/venv/bin/python3 -B /root/finance/docterz_ingest.py [--db PATH] [--all] [--dry-run]

  --all      re-read every file, not just the ones whose Drive mtime has moved
  --dry-run  parse and report, write nothing

S1477_DOCTERZ_SHORT_LOCK (the parent, S736, 18-Dec-2026; found by Sanjeevni S718: the finance pages hung for half a minute every ten minutes).
  1. NOTHING IS DOWNLOADED WHILE THE DATABASE IS HELD. The job used to write each day as it read it and commit once at the end, so the write lock of
     finance.db was kept through every later download. Now every file is read and parsed first; then all days go in together, in one short transaction.
  2. ONE DAY, ONE FILE. Where two files carry the same business date, only the file taken last was known by its id, so the other always looked new and the two
     took turns, run after run: 07-Oct-2026 stood at Rs 14,000 and Rs 11,000 by turns. choose() now decides once, by the rule written above: the box's own file
     before Drive's, then the one modified later. The file that loses is remembered (SEEN_FILE, id and mtime) and read again only when it changes.
  3. The split legs are written only when they differ from what is there.
"""
import argparse
import datetime as dt
import glob
import io
import json
import os
import sqlite3
import sys
import time

FOLDER_ID = "1Tls3EsrsJRqjWUY2ZtMcSlObOLP1BgQE"
PREFIX = "Staff_Action_Today_"
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
DB_DEFAULT = "/root/finance/finance.db"
TABLE = "clinic_day_revenue"

SCHEMA = """
CREATE TABLE IF NOT EXISTS clinic_day_revenue (
  business_date   TEXT PRIMARY KEY,
  source_file     TEXT NOT NULL,
  source_id       TEXT NOT NULL,
  source_mtime    TEXT NOT NULL,
  taken_at        TEXT NOT NULL,
  cons_count      INTEGER NOT NULL,
  cons_amount_p   INTEGER NOT NULL,
  xray_count      INTEGER NOT NULL,
  xray_amount_p   INTEGER NOT NULL,
  proc_count      INTEGER NOT NULL,
  proc_amount_p   INTEGER NOT NULL,
  total_count     INTEGER NOT NULL,
  total_amount_p  INTEGER NOT NULL,
  morning         INTEGER,
  evening         INTEGER,
  free_revisits   INTEGER NOT NULL,
  free_concession INTEGER NOT NULL,
  f93_phantom_rows INTEGER NOT NULL,
  tender_json     TEXT NOT NULL,
  sheet_total_p   INTEGER,
  sheet_cash_p    INTEGER,
  sheet_online_p  INTEGER,
  variance_note   TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS clinic_day_line (
  business_date TEXT    NOT NULL,
  section       TEXT    NOT NULL,
  sn            INTEGER NOT NULL,
  patient       TEXT    NOT NULL DEFAULT '',
  clinic_id     TEXT    NOT NULL DEFAULT '',
  amount_p      INTEGER NOT NULL DEFAULT 0,
  mode          TEXT    NOT NULL DEFAULT '',
  gateway_ref   TEXT    NOT NULL DEFAULT '',
  shift         TEXT    NOT NULL DEFAULT '',
  PRIMARY KEY (business_date, section, sn)
);
CREATE INDEX IF NOT EXISTS ix_clinic_day_line_date ON clinic_day_line(business_date);

CREATE TABLE IF NOT EXISTS clinic_day_tender (
  business_date TEXT    NOT NULL,
  clinic_id     TEXT    NOT NULL DEFAULT '',
  invoice_no    TEXT    NOT NULL DEFAULT '',
  tender        TEXT    NOT NULL,
  amount_p      INTEGER NOT NULL,
  source_file   TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_clinic_day_tender ON clinic_day_tender(business_date, clinic_id);
"""

TENDER_FILE = "Day_Tenders.csv"
# S895: the tracker runs on this box from the switch evening; its outputs folder is read FIRST. A business date
# the box made is never overwritten from Drive (the PC spare's copy there is modified later and would win otherwise).
LOCAL_DIR = os.environ.get("DOCTERZ_LOCAL_OUTPUTS", "/root/followup_tracker/outputs")
LOCAL_TAG = "local:"
# S295: Drive files that carry NO 'Day Revenue' sheet (the two June workbooks made before the tracker
# wrote one) are remembered by id and Drive mtime, so the all-day schedule (S291) does not download and
# fail them every ten minutes. A file that changes on Drive is read again.
NOSHEET_FILE = os.environ.get("DOCTERZ_NOSHEET_FILE", "/root/finance/docterz_nosheet.json")

# S1477: the files that lost their date to another file, {id: [mtime, business date]} -- not read again until they change.
SEEN_FILE = os.environ.get("DOCTERZ_SEEN_FILE", "/root/finance/docterz_seen.json")


def _load(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(path, d, what):
    try:
        tmp = path + ".part"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except OSError as e:
        print("%s memory not saved (%s) -- those files will be tried again next run" % (what, e))


def rank(fid, mtime):
    """Which of two files of one business date stands: the box's own before Drive's, then the one modified later."""
    return (1 if str(fid).startswith(LOCAL_TAG) else 0, str(mtime)[:19])


def choose(holders, parsed):
    """(the files to write, the files that lost). holders {date: (id, mtime)} = what the table holds now; parsed [(day, title, id, mtime)] = what this
    run read. The holder stays unless a file of a higher rank came; the same file, changed, always takes its own day again."""
    win, lost = {}, {}
    for p in parsed:
        d, _t, fid, mtime = p
        day = d["business_date"]
        cur = win.get(day)
        cid, cm = (cur[2], cur[3]) if cur else holders.get(day, (None, None))
        if cid is None or cid == fid or rank(fid, mtime) > rank(cid, cm):
            if cid is not None and cid != fid:
                lost[cid] = [cm, day]
            win[day] = p
        else:
            lost[fid] = [mtime, day]
    return [win[k] for k in sorted(win)], lost


def write_days(con, rows):
    """All days in one transaction, nothing else inside it. Seconds held."""
    con.execute("BEGIN IMMEDIATE")
    t = time.time()
    try:
        for d, title, fid, mtime in rows:
            upsert(con, d, title, fid, mtime)
            upsert_lines(con, d)
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise
    return time.time() - t


def _find_sa_key():
    for d in ("/root/wa", "/root/wa/keys", "/root"):
        for path in sorted(glob.glob(os.path.join(d, "*.json"))):
            try:
                if b"service_account" in open(path, "rb").read():
                    return path
            except OSError:
                continue
    return ""


def _drive():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    import requests
    sa = _find_sa_key()
    if not sa:
        sys.exit("REFUSING: no service-account key found under /root/wa, /root/wa/keys or /root")
    cred = service_account.Credentials.from_service_account_file(sa, scopes=SCOPES)
    cred.refresh(Request())
    return cred, requests


def find_tender_file():
    """The split-payment legs, written by push_day_tenders.py on the clinic PC into the very
    folder Drive already syncs. Absent is NORMAL -- it simply means that pass has not been run,
    and every split line then reads 'Split Payment' with no breakup, exactly as before."""
    cred, requests = _drive()
    q = "'%s' in parents and trashed=false and name='%s'" % (FOLDER_ID, TENDER_FILE)
    r = requests.get("https://www.googleapis.com/drive/v3/files", params={
        "q": q, "fields": "files(id,name,modifiedTime)", "pageSize": 10},
        headers={"Authorization": "Bearer " + cred.token}, timeout=60)
    if r.status_code != 200:
        return None
    fs = r.json().get("files", [])
    if not fs:
        return None
    return sorted(fs, key=lambda f: f["modifiedTime"])[-1]


def ingest_tenders(con, dry_run=False):
    """Replace the legs table wholesale from the CSV. That file is the whole truth about splits,
    so a partial merge could only ever leave a stale leg behind."""
    import csv
    import io as _io
    local_tf = os.path.join(LOCAL_DIR, TENDER_FILE)
    if os.path.exists(local_tf):                      # S895: the box's own legs first
        with open(local_tf, "rb") as fh:
            raw = fh.read().decode("utf-8-sig", "replace")
        f = {"id": LOCAL_TAG + TENDER_FILE, "modifiedTime": dt.datetime.utcfromtimestamp(os.path.getmtime(local_tf)).strftime("%Y-%m-%dT%H:%M:%S")}
    else:
        f = find_tender_file()
        if not f:
            print("split legs: no %s in the folder -- skipped (this is normal until the PC-side pass "
                  "has run)" % TENDER_FILE)
            return 0
        raw = fetch_bytes(f["id"]).decode("utf-8-sig", "replace")
    rd = csv.DictReader(_io.StringIO(raw))
    rows, bad = [], 0
    for r in rd:
        try:
            rows.append((r["business_date"].strip(), (r.get("clinic_id") or "").strip(),
                         (r.get("invoice_no") or "").strip(), r["tender"].strip(),
                         int(r["amount_p"]), (r.get("source_file") or "").strip()))
        except (KeyError, ValueError, TypeError):
            bad += 1
    if bad:
        print("split legs: %d unreadable row(s) in %s -- NOT guessed at" % (bad, TENDER_FILE))
    if dry_run:
        print("split legs: %d rows in %s (DRY RUN -- nothing written)" % (len(rows), TENDER_FILE))
        return len(rows)
    there = [tuple(r) for r in con.execute("SELECT business_date, clinic_id, invoice_no, tender, amount_p, source_file FROM clinic_day_tender")]
    if sorted(there) == sorted(rows):                 # S1477: the same legs are not written again every ten minutes
        print("split legs: %d legs, unchanged" % len(rows))
        return len(rows)
    con.execute("BEGIN IMMEDIATE")
    try:
        con.execute("DELETE FROM clinic_day_tender")
        con.executemany("INSERT INTO clinic_day_tender (business_date, clinic_id, invoice_no, tender, "
                        "amount_p, source_file) VALUES (?,?,?,?,?,?)", rows)
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise
    days = len({r[0] for r in rows})
    print("split legs: %d legs across %d days, from %s (modified %s)"
          % (len(rows), days, TENDER_FILE, f["modifiedTime"][:16].replace("T", " ")))
    return len(rows)


def list_local_files():
    """[(title, 'local:'+title, mtime iso)] for every Staff_Action_Today_*.xlsx the box's own tracker wrote."""
    out = []
    for p in sorted(glob.glob(os.path.join(LOCAL_DIR, PREFIX + "*.xlsx"))):
        try:
            mt = dt.datetime.utcfromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        except OSError:
            continue
        out.append((os.path.basename(p), LOCAL_TAG + os.path.basename(p), mt))
    return out


def local_days(con):
    """the business dates the box's own tracker owns in the table"""
    return {r["business_date"] for r in con.execute("SELECT business_date FROM %s WHERE source_id LIKE ?" % TABLE, (LOCAL_TAG + "%",))}


def read_bytes(fid):
    """the file's bytes: the box's own outputs for a local: id, Drive otherwise"""
    if fid.startswith(LOCAL_TAG):
        with open(os.path.join(LOCAL_DIR, fid[len(LOCAL_TAG):]), "rb") as fh:
            return fh.read()
    return fetch_bytes(fid)


def list_day_files():
    """[(title, id, modifiedTime)] for every Staff_Action_Today_*.xlsx in the folder."""
    cred, requests = _drive()
    q = "'%s' in parents and trashed=false" % FOLDER_ID
    out, token = [], None
    while True:
        p = {"q": q, "fields": "nextPageToken,files(id,name,modifiedTime)", "pageSize": 1000}
        if token:
            p["pageToken"] = token
        r = requests.get("https://www.googleapis.com/drive/v3/files", params=p,
                         headers={"Authorization": "Bearer " + cred.token}, timeout=60)
        if r.status_code != 200:
            sys.exit("REFUSING: Drive list returned HTTP %s -- %s"
                     % (r.status_code, r.json().get("error", {}).get("message", "")))
        d = r.json()
        for f in d.get("files", []):
            if f["name"].startswith(PREFIX) and f["name"].endswith(".xlsx"):
                out.append((f["name"], f["id"], f["modifiedTime"]))
        token = d.get("nextPageToken")
        if not token:
            return out


def fetch_bytes(file_id):
    cred, requests = _drive()
    r = requests.get("https://www.googleapis.com/drive/v3/files/" + file_id,
                     params={"alt": "media"},
                     headers={"Authorization": "Bearer " + cred.token}, timeout=120)
    if r.status_code != 200:
        raise RuntimeError("download HTTP %s for %s" % (r.status_code, file_id))
    return r.content


def parse_bytes(raw):
    import openpyxl
    from docterz_day import parse_day_revenue
    wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True, read_only=True)
    names = [s for s in wb.sheetnames if s.strip() == "Day Revenue"]
    if not names:
        raise RuntimeError("no 'Day Revenue' sheet (sheets: %s)" % ", ".join(wb.sheetnames))
    return parse_day_revenue(wb[names[0]])


def _ensure_gateway_ref(con):
    """S256: add clinic_day_line.gateway_ref to a database created before this kit. Idempotent,
    additive, and silent when the column is already there."""
    try:
        cols = [r[1] for r in con.execute("PRAGMA table_info(clinic_day_line)")]
        if "gateway_ref" not in cols:
            con.execute("ALTER TABLE clinic_day_line ADD COLUMN gateway_ref TEXT NOT NULL DEFAULT ''")
    except Exception:                                      # noqa: BLE001
        pass


def upsert_lines(con, d):
    """Replace the day's lines wholesale. A re-read of the same date must not leave a stale line
    behind, and of two exports of one date the later one has already won by the time we get here."""
    _ensure_gateway_ref(con)
    con.execute("DELETE FROM clinic_day_line WHERE business_date=?", (d["business_date"],))
    con.executemany(
        "INSERT INTO clinic_day_line (business_date, section, sn, patient, clinic_id, amount_p, "
        "mode, gateway_ref, shift) VALUES (?,?,?,?,?,?,?,?,?)",
        [(d["business_date"], l["section"], l["sn"], l["patient"], l["clinic_id"],
          l["amount_p"], l["mode"], l.get("gateway_ref", ""), l["shift"])
         for l in d.get("lines", [])])


def upsert(con, d, title, fid, mtime):
    cols = ("business_date source_file source_id source_mtime taken_at cons_count cons_amount_p "
            "xray_count xray_amount_p proc_count proc_amount_p total_count total_amount_p "
            "morning evening free_revisits free_concession f93_phantom_rows tender_json "
            "sheet_total_p sheet_cash_p sheet_online_p variance_note").split()
    vals = (d["business_date"], title, fid, mtime,
            dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            d["cons_count"], d["cons_amount_p"], d["xray_count"], d["xray_amount_p"],
            d["proc_count"], d["proc_amount_p"], d["total_count"], d["total_amount_p"],
            d["morning"], d["evening"], d["free_revisits"], d["free_concession"],
            d["f93_phantom_rows"], json.dumps(d["tender"], sort_keys=True),
            d["sheet_total_p"], d["sheet_cash_p"], d["sheet_online_p"], d["variance_note"])
    con.execute("INSERT INTO %s (%s) VALUES (%s) ON CONFLICT(business_date) DO UPDATE SET %s"
                % (TABLE, ",".join(cols), ",".join("?" * len(cols)),
                   ",".join("%s=excluded.%s" % (c, c) for c in cols if c != "business_date")), vals)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DB_DEFAULT)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    try:
        import openpyxl                                    # noqa: F401
    except ImportError:
        sys.exit("REFUSING: openpyxl is not installed in this interpreter. "
                 "Install it before running:  /root/wa/venv/bin/pip install openpyxl")
    t0 = time.time()
    print("-- %s" % dt.datetime.now().strftime("%d-%m-%Y %H:%M:%S"))
    con = sqlite3.connect(a.db, timeout=30, isolation_level=None)      # S1477: a transaction only where BEGIN says so
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    holders = {r["business_date"]: (r["source_id"], r["source_mtime"])
               for r in con.execute("SELECT business_date, source_id, source_mtime FROM %s" % TABLE)}
    known = set(holders.values())
    local_files = list_local_files()
    drive_files = list_day_files()
    print("box: %d day files in %s; Drive: %d day files in the folder" % (len(local_files), LOCAL_DIR, len(drive_files)))
    drive_files.sort(key=lambda t: t[2])
    files = local_files + drive_files
    skipped = failed = nosheet = 0
    nosheet_known, seen = _load(NOSHEET_FILE), _load(SEEN_FILE)
    nosheet_was, seen_was = dict(nosheet_known), dict(seen)
    parsed = []
    # ---- 1: read. The database is not held here.
    for title, fid, mtime in files:
        was = seen.get(fid)
        if not a.all and ((fid, mtime) in known or (isinstance(was, list) and len(was) == 2 and was[0] == mtime and was[1] in holders)):
            skipped += 1
            continue
        if not a.all and nosheet_known.get(fid) == mtime:
            nosheet += 1
            continue
        try:
            d = parse_bytes(read_bytes(fid))
        except Exception as e:                              # noqa: BLE001
            if str(e).startswith("no 'Day Revenue' sheet"):
                nosheet += 1
                print("  NO SHEET %-37s remembered, not retried (%s)" % (title, e))
                nosheet_known[fid] = mtime
                continue
            failed += 1
            print("  FAILED  %-38s %s" % (title, e))
            continue
        line = ("  %-38s -> %s  Rs %-7s  %2d lines" %
                (title, d["business_date"], d["total_amount_p"] // 100, d["total_count"]))
        if d["variance_note"]:
            line += "   [%s]" % d["variance_note"]
        print(line)
        parsed.append((d, title, fid, mtime))
    # ---- 2: decide, then write everything at once.
    rows, lost = choose(holders, parsed)
    for d, title, fid, mtime in parsed:
        if fid in lost:
            print("  NOT TAKEN %-36s another file of %s stands -- not read again until it changes" % (title, d["business_date"]))
    done, held = len(rows), 0.0
    if not a.dry_run:
        if rows:
            held = write_days(con, rows)
        for r_ in rows:
            seen.pop(r_[2], None)
        seen.update(lost)
        ids = {f[1] for f in files}
        seen = {k: v for k, v in seen.items() if k in ids}
        if seen != seen_was:
            _save(SEEN_FILE, seen, "two-files-one-day")
        if nosheet_known != nosheet_was:
            _save(NOSHEET_FILE, nosheet_known, "no-sheet")
    try:
        ingest_tenders(con, a.dry_run)
    except Exception as e:                                      # noqa: BLE001
        print("split legs: skipped (%s) -- the day figures above are unaffected" % e)
    n = con.execute("SELECT COUNT(*) c FROM %s" % TABLE).fetchone()["c"]
    ln = con.execute("SELECT COUNT(*) c FROM clinic_day_line").fetchone()["c"]
    print("taken %d, not taken %d, skipped %d unchanged, %d with no Day Revenue sheet, failed %d; %s now holds %d days and %d lines; %.1f s in all, the database held %.2f s%s"
          % (done, len(parsed) - done, skipped, nosheet, failed, TABLE, n, ln, time.time() - t0, held,
             "  (DRY RUN - nothing written)" if a.dry_run else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
