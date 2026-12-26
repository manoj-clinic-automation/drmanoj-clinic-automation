#!/usr/bin/env python3
"""
lab_reader.py -- kit S1190_LAB_DISCHARGE_REGISTER part 1 (K1 of S658_NK_BUILD_PLAN_FINAL v1.2), NK Pathology, S659.

Reads the Labmate copies the lab PC sends (/root/labdata/incoming/labpc_YYYYMMDD_HHMM.zip, kept by lab_door.py)
into ONE database, /root/labdata/lab.db (A-D257, A-D258). Labmate is the record of bills and money; this file only
copies what Labmate says. Runs from cron every 15 minutes (# S1190_LAB_READER) with
/root/labdata/rvenv/bin/python3 (access_parser). Nothing is sent anywhere; nothing in incoming/ is changed.

Which copies are read
  * a copy is read only when lab_door's own index lists it with the same sha256 and size (the door keeps a copy
    only after the joined parts equal what the PC signed) -- a half-arrived file is never read;
  * the newest live copy is read; a live copy older than one already read is recorded as 'skipped' (its bills are
    in the newer one);
  * an ARCHIVE copy -- a zip whose name date is more than ARCHIVE_DAYS before it was first seen (the one-time send
    of the old 2024/2025 files, S659) -- is always read, and also kept in /root/labdata/keep/ because lab_door
    prunes incoming/ after 30 days by file age.
Precedence
  every bill is keyed source + refno. A bill's values come from the file with the LATEST as-of (the .mdb's own
  modified time inside the zip). An older file fills only bills not yet known; where it differs from what is held,
  the difference is logged in bill_changes with applied = 0 and nothing changes. A newer file that changes a bill
  logs the change with applied = 1.
  A live copy newer than the last read one with FEWER bills than it is refused ('shrunk') and read by nobody.
S1207 (session 666 -- the owner's 10:56 + 11:29 09-Dec: the booking-slip number is typed in Labmate's "Req. No"):
  bills.req_no = Labmate patient.Req_no (PROVEN column, j_reqno_S667 10:59), a tracked bill field -- a slip number typed
  AFTER the bill first reached the server is now caught (logged in bill_changes, field req_no) and bills.raw refreshed;
  filled once from bills.raw when the column is added. Counts only in the report.
S1210 (session 666 -- the owner 12:22 09-Dec: the number staff write in brackets after a Labmate name is the patient's
  CLINIC ID; Docterz files blood reports to patient history by it): bills.clinic_id = the last bracketed number in the
  name ("NAME ( 1234)" -> '1234'), a tracked bill field, filled once from bills.name when the column is added; the
  name itself is kept exactly as Labmate has it. reader_health.json gains a 'today' block (copies read today, the
  newest live copy and its age in minutes, bills / slip numbers / clinic IDs today) -- counts only.
S1211 (session 666 -- the owner 14:15 09-Dec: "clinic id is along with name, brackets might not be there sometimes";
  j_cidshape_S666 measured 7,546 names): the clinic ID is the last number of a name that follows ANY opening bracket
  -- ( [ { < -- closed by any bracket or left open at the end, or a bare number of 3-7 digits at the very end; never
  digits glued to letters or followed by words (an age such as "(2 YRS)"). The rule is versioned (setting cid_rule);
  a new rule re-fills bills.clinic_id once from the names held, logging no change.
Tables made here: copies, files_read, lm_schema, bills, bill_changes, bill_tests, test_master, receipts, doctors,
  companies, admissions_labmate, oth_shapes, settings.
Part 3 (S1204, session 665 -- the owner's 'complete the lab database', 08:15 + 08:55 09-Dec; every column PROVEN on the
  live copy by j_prove_S665 08:43): RESULT AND PRINT DATA, patient data -- lab.db stays mode 600, server only.
  lm_results      every result line (resultvalue1): bill, Labmate's line ID, test code, value, unit (TEST.meas of
                  group+subgroup+Tgrpcod), normal range, reported time (or Labmate's note), login, printed Y/N, the
                  billed package. A bill's lines are replaced together when a newer file differs (lm_results_ref
                  holds each bill's digest and as-of); an older file never overwrites a newer one.
  lm_report       per bill (patient): printed, first print, last reprint, reporting, promised (DeliveryDateTime),
                  the bill's login and PC. Newer as-of wins.
  lm_activity     every Lab_moniter row (Labmate's activity log) -- APPEND ONLY, keyed by Labmate's own ID: a row is
                  never deleted here; a row a newer copy no longer has is marked gone_at; a row whose values change
                  keeps its first values and is marked altered_at. From LIVE copies only (an old archive file's log
                  has its own IDs). This table is the server's own record and is in the nightly (lab_state_export).
  lm_letter       each typed letter (Resultcomment, a full copy only; S1487): its plain words, for lab_typed.py.
  lm_receipt_user each receipt (receipt): number, bill, date, amount, mode, login, cancelled -- rebuilt from receipts.
  A one-time fill (setting part3_rule = S1204) reads the copies already held (the newest live copy of each source,
  every archive copy) for these tables only; no bill is touched.
  admissions_labmate: one row per IPD number + financial year (1 April) found in Oth_refno of a bill that is not
  cancelled; window = first -> last bill; class = the bills' company. Shapes of Oth_refno (digits -> 9) are counted
  in oth_shapes so a shape this reader does not take is seen.

python3 lab_reader.py run [--now] [--live-only]   one pass (cron); --now: no 10-minute settle for a copy first seen
  this pass; --live-only: archive copies left for the next pass (the install's first pass); --wait: wait for a
  running pass instead of leaving (S1191's install)
python3 lab_reader.py report         counts only (years, totals, IPDs per FY, shapes, copies) -- never a name
Switch off: touch /root/labdata/_off/READER_OFF
"""
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time
import zipfile

KIT = "S1190_LAB_DISCHARGE_REGISTER"          # S1191_LAB_IPD_SHAPES, S1192_LAB_IPD_SEPARATORS, S1193_LAB_ADMISSIONS, S1202_LAB_TEST_NAMES_MASTERS, S1204_LAB_READER_RESULTS, S1207_LAB_REQ_NO, S1210_LAB_CLINIC_ID, S1211_LAB_CLINIC_ID_FORMS on top
BOOKED_RULE = "S1202"                         # S1202: bill_tests.booked = resultvalue1.BookingTestCode -- the billed PACKAGE
                                              # (a Labmate G00 profile); "" = a single test; NULL = not read (F-2081)
PART3_RULE = "S1204"                          # S1204: lm_results . lm_report . lm_activity . lm_receipt_user
WANT = ("patient", "resultvalue1", "test", "receipt", "lab_moniter", "resultcomment")     # S1487: the typed letters
LAB_HOME = os.environ.get("LAB_HOME", "/root/labdata")
INCOMING = os.path.join(LAB_HOME, "incoming")
INDEX = os.path.join(INCOMING, "snapshots.json")
DB = os.environ.get("LAB_DB", os.path.join(LAB_HOME, "lab.db"))
KEEP = os.path.join(LAB_HOME, "keep")
WORK = os.environ.get("LAB_WORK", os.path.join(LAB_HOME, "_work"))
OFF = os.path.join(LAB_HOME, "_off", "READER_OFF")
LOCKF = os.path.join(LAB_HOME, ".reader.lock")
HEALTH = os.path.join(LAB_HOME, "reader_health.json")
NAME_RE = re.compile(r"^(labpc|dthpc)_(\d{8})_(\d{4})\.zip$")
ARCHIVE_DAYS = 60
SETTLE_SECONDS = 600
SOURCE_OF = {"labpc": "labpc", "dthpc": "dthpc"}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS copies (name TEXT PRIMARY KEY, source TEXT, bytes INTEGER, sha256 TEXT, first_seen TEXT,
  kind TEXT, status TEXT, read_at TEXT, seconds REAL, note TEXT);
CREATE TABLE IF NOT EXISTS files_read (copy TEXT, file TEXT, asof TEXT, bills INTEGER, new_bills INTEGER,
  changed_bills INTEGER, PRIMARY KEY (copy, file));
CREATE TABLE IF NOT EXISTS lm_schema (copy TEXT, file TEXT, tbl TEXT, nrows INTEGER, columns TEXT,
  PRIMARY KEY (copy, file, tbl));
CREATE TABLE IF NOT EXISTS bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT,
  sex TEXT, company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT,
  ipd_no TEXT, cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT,
  PRIMARY KEY (source, refno));
CREATE INDEX IF NOT EXISTS bills_date ON bills (bill_date);
CREATE INDEX IF NOT EXISTS bills_ipd ON bills (ipd_no, fy);
CREATE TABLE IF NOT EXISTS bill_changes (id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, refno TEXT, copy TEXT,
  file_asof TEXT, held_asof TEXT, field TEXT, old TEXT, new TEXT, applied INTEGER, at TEXT);
CREATE TABLE IF NOT EXISTS bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT,
  PRIMARY KEY (source, refno, code));
CREATE TABLE IF NOT EXISTS test_master (source TEXT, key TEXT, row TEXT, asof TEXT, PRIMARY KEY (source, key));
CREATE TABLE IF NOT EXISTS receipts (source TEXT, key TEXT, refno TEXT, row TEXT, asof TEXT, PRIMARY KEY (source, key));
CREATE TABLE IF NOT EXISTS doctors (name TEXT PRIMARY KEY, bills INTEGER, first_bill TEXT, last_bill TEXT);
CREATE TABLE IF NOT EXISTS companies (name TEXT PRIMARY KEY, bills INTEGER, first_bill TEXT, last_bill TEXT);
CREATE TABLE IF NOT EXISTS admissions_labmate (ipd_no TEXT, fy TEXT, class TEXT, companies TEXT, first_bill TEXT,
  last_bill TEXT, bills INTEGER, net_total REAL, PRIMARY KEY (ipd_no, fy));
CREATE TABLE IF NOT EXISTS oth_shapes (shape TEXT PRIMARY KEY, n INTEGER, taken INTEGER);
CREATE TABLE IF NOT EXISTS lm_results (source TEXT, refno TEXT, rid TEXT, code TEXT, value TEXT, unit TEXT, nfrom TEXT,
  nto TEXT, reported TEXT, rep_note TEXT, login TEXT, printed TEXT, booked TEXT, asof TEXT, PRIMARY KEY (source, refno, rid));
CREATE INDEX IF NOT EXISTS lm_results_code ON lm_results (code);
CREATE TABLE IF NOT EXISTS lm_results_ref (source TEXT, refno TEXT, digest TEXT, n INTEGER, asof TEXT, copy TEXT,
  PRIMARY KEY (source, refno));
CREATE TABLE IF NOT EXISTS lm_report (source TEXT, refno TEXT, printed TEXT, first_print TEXT, last_reprint TEXT,
  reporting TEXT, promised TEXT, login TEXT, pc TEXT, asof TEXT, copy TEXT, PRIMARY KEY (source, refno));
CREATE TABLE IF NOT EXISTS lm_activity (source TEXT, id INTEGER, at TEXT, m_date TEXT, m_time TEXT, login TEXT, pc TEXT,
  act TEXT, refno TEXT, bill_date TEXT, srlno TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL,
  printed TEXT, reported TEXT, booked_test TEXT, digest TEXT, first_copy TEXT, last_copy TEXT, gone_at TEXT,
  altered_at TEXT, PRIMARY KEY (source, id));
CREATE INDEX IF NOT EXISTS lm_activity_at ON lm_activity (at);
CREATE INDEX IF NOT EXISTS lm_activity_ref ON lm_activity (refno);
CREATE TABLE IF NOT EXISTS lm_receipt_user (source TEXT, receiptno TEXT, refno TEXT, rdate TEXT, amount REAL, mode TEXT,
  login TEXT, cancelled INTEGER, asof TEXT, PRIMARY KEY (source, receiptno));
CREATE TABLE IF NOT EXISTS lm_letter (source TEXT, id TEXT, refno TEXT, code TEXT, text TEXT, digest TEXT, asof TEXT, PRIMARY KEY (source, id));
CREATE INDEX IF NOT EXISTS lm_letter_ref ON lm_letter (refno, code);
"""
BILL_FIELDS = ("bill_date", "srlno", "name", "age", "sex", "company", "refby", "p_charge", "disc", "net",
               "receipt", "bal", "oth_refno", "cancelled", "type", "req_no", "clinic_id")   # S1207 . S1210
SLIP_RANGES = ((6601, 6700), (7500, 7599), (7700, 7799), (7800, 7899), (7900, 7999), (8000, 8099), (8200, 8299),
               (8300, 8399))                       # the slip books (mock-up v5, A-D265) -- counted, never used to change a bill


def now_ist():
    return dt.datetime.now(IST)


def stamp():
    return now_ist().strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------------ reading an .mdb (replaced by the walk)
def read_mdb(path, want):
    """{table: {column: [values]}} for the tables in `want` that exist (case-insensitive), plus
    {'__schema__': {table: (rows, [columns])}} for EVERY table. Labmate's memo fields break access_parser's
    _parse_memo: wrapped to give '' on failure (S657)."""
    from access_parser import AccessParser
    from access_parser import access_parser as AP
    if not getattr(AP.AccessTable, "_s1190_wrapped", False):
        orig = AP.AccessTable._parse_memo

        def safe(self, *a, **k):
            try:
                return orig(self, *a, **k)
            except Exception:                                          # noqa: BLE001
                return ""
        AP.AccessTable._parse_memo = safe
        AP.AccessTable._s1190_wrapped = True
    db = AccessParser(path)
    out, schema = {}, {}
    wl = {w.lower() for w in want}
    for t in list(db.catalog):
        if t.lower().startswith("msys"):
            continue
        if t.lower() not in wl:
            schema[t] = (-2, [])                     # named only: a table this reader does not need is not parsed
            continue
        try:
            data = db.parse_table(t)
        except Exception as ex:                                        # noqa: BLE001
            schema[t] = (-1, ["(not read: %s)" % str(ex)[:80]])
            continue
        cols = list(data.keys())
        n = max((len(v) for v in data.values()), default=0)
        schema[t] = (n, cols)
        out[t.lower()] = {c.lower(): list(v) for c, v in data.items()}
    out["__schema__"] = schema
    return out


# ------------------------------------------------------------------ small parsers
def norm_ref(v):
    s = ("%s" % (v,)).strip() if v is not None else ""
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    return s


def num(v):
    if v is None:
        return None
    s = ("%s" % (v,)).replace(",", "").strip()
    if s == "":
        return None
    try:
        return float(s)
    except ValueError:
        return None


def iso_date(v):
    if v is None:
        return None
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime("%Y-%m-%d")
    s = ("%s" % (v,)).strip()
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.match(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})", s)        # India: day first
        if not m:
            return None
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        y = y + 2000 if y < 100 else y
    try:
        return dt.date(y, mo, d).strftime("%Y-%m-%d")
    except ValueError:
        return None


def fy_of(iso):
    if not iso:
        return None
    y, m = int(iso[:4]), int(iso[5:7])
    a = y if m >= 4 else y - 1
    return "%d-%02d" % (a, (a + 1) % 100)


def truthy(v):
    s = ("%s" % (v,)).strip().lower() if v is not None else ""
    return 1 if s in ("1", "-1", "true", "yes", "y", "t") else 0


IPD_RE = re.compile(r"\bI\.?\s*P\.?\s*D\.?\s*(?:N[O0]\.?\s*)?[-:/#.=\s]{0,4}0*(\d{1,7})\b", re.I)
IPD_RULE = "S1192"          # S1192: up to four separator characters -- 'IPD :- 9'          # S1191: 'IPD NO=9', 'IPD N0=9' (a zero for the O), 'IPDNO=9' taken too


def ipd_of(oth):
    s = ("%s" % (oth,)).strip() if oth is not None else ""
    m = IPD_RE.search(s)
    return m.group(1) if m else None


def shape_of(oth):
    s = ("%s" % (oth,)).strip().upper() if oth is not None else ""
    if not s:
        return "(blank)"
    s = re.sub(r"\d+", "9", s)
    s = re.sub(r"[A-Z]{2,}", lambda m: m.group(0) if len(m.group(0)) <= 4 else "AAAA", s)
    return s[:24]


def col(tbl, *names):
    for n in names:
        if n.lower() in tbl:
            return tbl[n.lower()]
    return None


# ------------------------------------------------------------------ the database
def connect(path=None):
    c = sqlite3.connect(path or DB, timeout=60, isolation_level=None)
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(SCHEMA)
    if "booked" not in [r[1] for r in c.execute("PRAGMA table_info(bill_tests)")]:       # S1202 (S1197's column)
        c.execute("ALTER TABLE bill_tests ADD COLUMN booked TEXT")
    if "req_no" not in [r[1] for r in c.execute("PRAGMA table_info(bills)")]:           # S1207: the slip number
        c.execute("BEGIN IMMEDIATE")
        try:
            if "req_no" not in [r[1] for r in c.execute("PRAGMA table_info(bills)")]:
                c.execute("ALTER TABLE bills ADD COLUMN req_no TEXT")
                fill = []
                for src, ref, raw in c.execute("SELECT source, refno, raw FROM bills WHERE raw IS NOT NULL").fetchall():
                    try:
                        v = norm_req((json.loads(raw) or {}).get("req_no"))
                    except (ValueError, AttributeError):
                        v = None
                    if v is not None:
                        fill.append((v, src, ref))
                c.executemany("UPDATE bills SET req_no=? WHERE source=? AND refno=?", fill)
            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK")
            raise
    c.execute("CREATE INDEX IF NOT EXISTS bills_req ON bills (req_no)")
    if "clinic_id" not in [r[1] for r in c.execute("PRAGMA table_info(bills)")] or \
            (c.execute("SELECT v FROM settings WHERE k='cid_rule'").fetchone() or [None])[0] != CID_RULE:
        c.execute("BEGIN IMMEDIATE")                                                   # S1210 / S1211: the clinic ID
        try:
            if "clinic_id" not in [r[1] for r in c.execute("PRAGMA table_info(bills)")]:
                c.execute("ALTER TABLE bills ADD COLUMN clinic_id TEXT")
            if (c.execute("SELECT v FROM settings WHERE k='cid_rule'").fetchone() or [None])[0] != CID_RULE:
                fill = [(clinic_id_of(nm), src, ref) for src, ref, nm, old in
                        c.execute("SELECT source, refno, name, clinic_id FROM bills").fetchall() if clinic_id_of(nm) != old]
                c.executemany("UPDATE bills SET clinic_id=? WHERE source=? AND refno=?", fill)
                c.execute("INSERT OR REPLACE INTO settings (k, v) VALUES ('cid_rule', ?)", (CID_RULE,))
            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK")
            raise
    c.execute("CREATE INDEX IF NOT EXISTS bills_cid ON bills (clinic_id)")
    return c


CID_RULE = "S1211"
CID_BRACKET = re.compile(r"[\(\[\{<]\s*(\d{1,7})\s*(?=[\)\]\}>]|$)")
CID_BARE_END = re.compile(r"(?:^|[\s,./-])(\d{3,7})\s*$")


def clinic_id_of(name):
    """S1211: the patient's clinic ID in a Labmate name (his words 12:22 + 14:15 09-Dec) -- the last number after any
    opening bracket ( [ { <, closed by any bracket or left open at the end; else a bare 3-7 digit number at the very
    end. Never digits glued to letters or followed by words ("(2 YRS)")."""
    s = ("%s" % (name,)).strip() if name is not None else ""
    got = [(m.start(1), m.group(1)) for m in CID_BRACKET.finditer(s)]
    m = CID_BARE_END.search(s)
    if m:
        got.append((m.start(1), m.group(1)))
    return max(got)[1] if got else None


def norm_req(v):
    """Labmate's Req. No as text: blank -> None; a number Labmate gives as 8250.0 -> '8250' (S1207)."""
    s = ("%s" % (v,)).strip() if v is not None else ""
    if s.lower() in ("", "none", "null", "nan"):
        return None
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    return s


def index_read():
    try:
        with open(INDEX, "r", encoding="utf-8") as fh:
            got = json.load(fh)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def name_date(name):
    m = NAME_RE.match(name)
    return dt.datetime.strptime(m.group(2) + m.group(3), "%Y%m%d%H%M").replace(tzinfo=IST) if m else None


def asof_of(zf, member, fallback):
    """The .mdb's own modified time from SNAPSHOT.txt (what the PC said), else the zip entry's time, else the name."""
    try:
        snap = json.loads(zf.read("SNAPSHOT.txt").decode("utf-8", "replace"))
        for f in snap.get("files") or []:
            if str(f.get("name", "")).lower() == member.lower() and f.get("modified"):
                return str(f["modified"])[:19].replace("T", " ")
    except (KeyError, ValueError):
        pass
    try:
        t = zf.getinfo(member).date_time
        return "%04d-%02d-%02d %02d:%02d:%02d" % t
    except KeyError:
        return fallback.strftime("%Y-%m-%d %H:%M:%S")


def load_file(c, copy, source, fname, asof, data, live=True):
    """One .mdb's tables into the database. Returns (bills, new, changed) -- or raises. live: Lab_moniter is read
    from a live copy only (S1204)."""
    for t, (n, cols) in data["__schema__"].items():
        c.execute("INSERT OR REPLACE INTO lm_schema VALUES (?,?,?,?,?)", (copy, fname, t, n, json.dumps(cols)))
    pt = data.get("patient")
    if pt is None:
        return 0, 0, 0
    refs = col(pt, "refno") or []
    n = len(refs)
    get = {k: (col(pt, *v) or [None] * n) for k, v in {
        "date": ("date",), "srlno": ("srlno",), "name": ("name",), "age": ("age",), "sex": ("sex",),
        "company": ("company",), "refby": ("refby",), "p_charge": ("p_charge",), "disc": ("disc",),
        "net": ("net",), "receipt": ("receipt",), "bal": ("bal",), "oth": ("oth_refno",),
        "cancel": ("cancel_patient",), "type": ("type",), "req": ("req_no",)}.items()}
    allc = list(pt.keys())
    new = changed = 0
    at = stamp()
    for i in range(n):
        ref = norm_ref(refs[i])
        if not ref:
            continue
        d = iso_date(get["date"][i])
        row = {"bill_date": d, "srlno": norm_ref(get["srlno"][i]), "name": get["name"][i], "age": get["age"][i],
               "sex": get["sex"][i], "company": (("%s" % get["company"][i]).strip() if get["company"][i] is not None else None),
               "refby": (("%s" % get["refby"][i]).strip() if get["refby"][i] is not None else None),
               "p_charge": num(get["p_charge"][i]), "disc": num(get["disc"][i]), "net": num(get["net"][i]),
               "receipt": num(get["receipt"][i]), "bal": num(get["bal"][i]),
               "oth_refno": (("%s" % get["oth"][i]).strip() if get["oth"][i] is not None else None),
               "cancelled": truthy(get["cancel"][i]), "type": get["type"][i], "req_no": norm_req(get["req"][i]),
               "clinic_id": clinic_id_of(get["name"][i])}
        for k in ("name", "age", "sex", "type"):
            row[k] = None if row[k] is None else ("%s" % row[k]).strip()
        raw = json.dumps({k: ("%s" % pt[k][i]) if pt[k][i] is not None else None for k in allc}, sort_keys=True)
        held = c.execute("SELECT %s, asof FROM bills WHERE source=? AND refno=?" % ", ".join(BILL_FIELDS),
                         (source, ref)).fetchone()
        if held is None:
            c.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, company, refby, p_charge,"
                      " disc, net, receipt, bal, oth_refno, ipd_no, cancelled, type, raw, asof, copy, first_copy, req_no, clinic_id)"
                      " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (source, ref, d, fy_of(d), row["srlno"], row["name"], row["age"], row["sex"], row["company"],
                       row["refby"], row["p_charge"], row["disc"], row["net"], row["receipt"], row["bal"],
                       row["oth_refno"], ipd_of(row["oth_refno"]), row["cancelled"], row["type"], raw, asof, copy, copy,
                       row["req_no"], row["clinic_id"]))
            new += 1
            continue
        held_asof = held[-1]
        diffs = [(f, held[j], row[f]) for j, f in enumerate(BILL_FIELDS)
                 if ("%s" % (held[j],) if held[j] is not None else None) != ("%s" % (row[f],) if row[f] is not None else None)]
        if not diffs:
            if asof > held_asof:
                c.execute("UPDATE bills SET asof=?, copy=? WHERE source=? AND refno=?", (asof, copy, source, ref))
            continue
        apply = asof > held_asof
        for f, o, nv in diffs:
            c.execute("INSERT INTO bill_changes (source, refno, copy, file_asof, held_asof, field, old, new, applied, at)"
                      " VALUES (?,?,?,?,?,?,?,?,?,?)", (source, ref, copy, asof, held_asof, f,
                                                       None if o is None else "%s" % o, None if nv is None else "%s" % nv,
                                                       1 if apply else 0, at))
        if apply:
            c.execute("UPDATE bills SET bill_date=?, fy=?, srlno=?, name=?, age=?, sex=?, company=?, refby=?, p_charge=?,"
                      " disc=?, net=?, receipt=?, bal=?, oth_refno=?, ipd_no=?, cancelled=?, type=?, raw=?, asof=?, copy=?,"
                      " req_no=?, clinic_id=? WHERE source=? AND refno=?",
                      (d, fy_of(d), row["srlno"], row["name"], row["age"], row["sex"], row["company"], row["refby"],
                       row["p_charge"], row["disc"], row["net"], row["receipt"], row["bal"], row["oth_refno"],
                       ipd_of(row["oth_refno"]), row["cancelled"], row["type"], raw, asof, copy, row["req_no"],
                       row["clinic_id"], source, ref))
            changed += 1
    # the tests on each bill (no result value is kept) and the two masters, raw
    rv = data.get("resultvalue1")
    if rv is not None:
        rr, cc = col(rv, "refno") or [], col(rv, "code") or []
        rt = col(rv, "rep_date_time") or [None] * len(rr)
        bk = col(rv, "bookingtestcode")                               # S1202: the billed package; "" = a single test
        for i in range(min(len(rr), len(cc))):
            ref, code = norm_ref(rr[i]), ("%s" % (cc[i],)).strip() if cc[i] is not None else ""
            if not ref or not code:
                continue
            rep = None if rt[i] is None else ("%s" % rt[i])[:19]
            c.execute("INSERT INTO bill_tests (source, refno, code, reported, asof) VALUES (?,?,?,?,?) ON CONFLICT(source, refno, code) DO UPDATE SET"
                      " reported=excluded.reported, asof=excluded.asof WHERE excluded.asof >= bill_tests.asof",
                      (source, ref, code, rep, asof))
            if bk is not None:                                        # a copy with no such column leaves NULL
                b = ("%s" % bk[i]).strip() if i < len(bk) and bk[i] is not None else ""
                c.execute("UPDATE bill_tests SET booked=? WHERE source=? AND refno=? AND code=? AND booked IS NULL",
                          (b, source, ref, code))
    for tname, table, keycols in (("test", "test_master", ("code", "testcode", "tcode", "test_code")),
                                  ("receipt", "receipts", None)):
        t = data.get(tname)
        if t is None:
            continue
        cols = list(t.keys())
        m = max((len(v) for v in t.values()), default=0)
        kc = next((k for k in (keycols or ()) if k in t), None)
        for i in range(m):
            r = {k: (None if i >= len(t[k]) or t[k][i] is None else "%s" % t[k][i]) for k in cols}
            js = json.dumps(r, sort_keys=True)
            key = (r.get(kc) or "").strip() if kc else hashlib.sha1(js.encode()).hexdigest()
            if not key:
                continue
            if table == "receipts":
                c.execute("INSERT OR IGNORE INTO receipts VALUES (?,?,?,?,?)",
                          (source, key, norm_ref(r.get("refno")), js, asof))
            else:
                c.execute("INSERT INTO test_master VALUES (?,?,?,?) ON CONFLICT(source, key) DO UPDATE SET"
                          " row=excluded.row, asof=excluded.asof WHERE excluded.asof >= test_master.asof",
                          (source, key, js, asof))
    load_part3(c, copy, source, asof, data, live)
    if live and data.get("resultcomment"):
        c.execute("SAVEPOINT letters")
        try:
            load_letters(c, source, asof, data)
        except Exception as ex:                                            # noqa: BLE001 -- a letter never holds up the bills
            c.execute("ROLLBACK TO letters")
            print("%s %s: the typed letters were not read (%s)" % (stamp(), KIT, str(ex)[:120]))
        c.execute("RELEASE letters")
    return n, new, changed


# ------------------------------------------------------------------ the typed letters (S1487, NK Pathology, 19-Dec-2026)
LETTER_RULE = "S1487"
RTF_SKIP = re.compile(r"\\(?:fonttbl|colortbl|stylesheet|info|pict|object|listtable|listoverridetable|rsidtbl|generator|themedata|datastore|latentstyles|header|footer|xmlnstbl|mmathPr)\b|\\\*")
RTF_WORD = re.compile(r"\\([a-zA-Z]+)(-?\d+)? ?")


def plain(v):
    """The words of one RTF letter, a line a paragraph; a text that is no RTF comes back as it is."""
    s = "%s" % (v or "")
    if "{\\rtf" not in s:
        return re.sub(r"[ \t\xa0]+", " ", s).strip()
    out, stack, skip, i, n = [], [], False, s.index("{\\rtf"), len(s)
    while i < n:
        ch = s[i]
        if ch == "{":
            stack.append(skip)
            i += 1
            skip = skip or bool(RTF_SKIP.match(s, i))
        elif ch == "}":
            if not stack:
                break
            skip = stack.pop()
            i += 1
            if not stack:
                break
        elif ch == "\\":
            nx = s[i + 1:i + 2]
            m = RTF_WORD.match(s, i)
            if nx == "'":
                if not skip:
                    try:
                        out.append(bytes([int(s[i + 2:i + 4], 16)]).decode("cp1252", "replace"))
                    except ValueError:
                        pass
                i += 4
            elif m:
                w, a = m.group(1), m.group(2)
                i = m.end()
                if skip:
                    continue
                if w == "u" and a:
                    out.append(chr(int(a) % 65536))
                    i += 1 if s[i:i + 1] == "?" else 0
                else:
                    out.append({"par": "\n", "line": "\n", "row": "\n", "sect": "\n", "page": "\n", "tab": " ", "cell": " ", "ldblquote": '"', "rdblquote": '"', "lquote": "'", "rquote": "'", "endash": "-", "emdash": "-"}.get(w, ""))
            else:
                if not skip:
                    out.append({"~": " ", "_": "-", "{": "{", "}": "}", "\\": "\\"}.get(nx, ""))
                i += 2
        else:
            if not skip and ch not in "\r\n":
                out.append(ch)
            i += 1
    t = re.sub(r"(?:Width\d+)+", "", "".join(out))
    return "\n".join(x for x in (re.sub(r"[ \t\xa0]+", " ", y).strip() for y in t.split("\n")) if x)


def load_letters(c, source, asof, data):
    """lm_letter from Labmate's table Resultcomment (a full copy's only): the plain words of each letter. Only what changed is written; a letter Labmate no longer has goes."""
    rc = data.get("resultcomment")
    ids, refs, codes, txt = (col(rc, k) or [] for k in ("id", "refno", "code", "comment")) if rc else ([], [], [], [])
    n = min(len(ids), len(refs), len(codes), len(txt))
    held = dict((r[0], (r[1], r[2])) for r in c.execute("SELECT id, digest, asof FROM lm_letter WHERE source=?", (source,)))
    if not n or any(v[1] > asof for v in held.values()):
        return 0
    seen, done = set(), 0
    for i in range(n):
        rid, ref, code, t = norm_ref(ids[i]), norm_ref(refs[i]), s_(codes[i]), "%s" % (txt[i] or "")
        if not rid or not ref or not code:
            continue
        seen.add(rid)
        dg = hashlib.sha1(("%s|%s|%s" % (ref, code, t)).encode("utf-8", "replace")).hexdigest()
        if not t or (rid in held and held[rid][0] == dg):                  # a memo that could not be read this time: the last one stays
            continue
        c.execute("INSERT OR REPLACE INTO lm_letter (source, id, refno, code, text, digest, asof) VALUES (?,?,?,?,?,?,?)", (source, rid, ref, code, plain(t), dg, asof))
        done += 1
    gone = [r for r in held if r not in seen]
    if gone and len(gone) <= len(held) // 2:
        c.executemany("DELETE FROM lm_letter WHERE source=? AND id=?", [(source, r) for r in gone])
    return done


def fill_letters(c, again=False):
    """Once: the letters of the newest copy already read, so that nobody waits for the next one. None when done before."""
    if (c.execute("SELECT v FROM settings WHERE k='letter_rule'").fetchone() or [None])[0] == LETTER_RULE and not again:
        return None
    done = 0
    for src in SOURCES:
        r = c.execute("SELECT name FROM copies WHERE source=? AND kind='live' AND status='read' ORDER BY name DESC LIMIT 1", (src,)).fetchone()
        p = os.path.join(INCOMING, r[0]) if r else ""
        if not os.path.isfile(p):
            continue
        os.makedirs(WORK, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix="l_", dir=WORK)
        try:
            with zipfile.ZipFile(p) as zf:
                for m in [m for m in zf.namelist() if m.lower() == "lab.mdb"]:
                    dest = os.path.join(tmp, "f.mdb")
                    with zf.open(m) as a, open(dest, "wb") as b:
                        shutil.copyfileobj(a, b, 1 << 20)
                    data = read_mdb(dest, ("resultcomment",))
                    c.execute("BEGIN IMMEDIATE")
                    try:
                        done += load_letters(c, src, asof_of(zf, m, name_date(r[0]) or now_ist()), data)
                    except Exception:
                        c.execute("ROLLBACK")
                        raise
                    c.execute("COMMIT")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    c.execute("INSERT OR REPLACE INTO settings VALUES ('letter_rule', ?)", (LETTER_RULE,))
    return done


# ------------------------------------------------------------------ part 3 (S1204): results, print times, activity
def s_(v):
    return None if v is None else (("%s" % (v,)).strip() or None)


def dt19(v):
    """'YYYY-MM-DD HH:MM:SS' from a Labmate date-time (access_parser gives that text); None when it is not one."""
    s = s_(v)
    if not s:
        return None
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)", s)
    if m:
        return (m.group(1) + " " + m.group(2) + (":00" if len(m.group(2)) == 5 else ""))
    d = iso_date(s)
    return (d + " 00:00:00") if d else None


def units_of(data):
    """{G..S..T.. code: unit} from the file's own TEST (group + subgroup + Tgrpcod -> meas; PROVEN S662/S665)."""
    t = data.get("test")
    out = {}
    if t is None:
        return out
    g, sg, tc, ms = (col(t, "group") or []), (col(t, "subgroup") or []), (col(t, "tgrpcod") or []), (col(t, "meas") or [])
    for i in range(min(len(g), len(sg), len(tc), len(ms))):
        code = "%s%s%s" % (s_(g[i]) or "", s_(sg[i]) or "", s_(tc[i]) or "")
        u = s_(ms[i])
        if code and u:
            out[code] = u
    return out


# S1416 (NK Pathology, session 721, 16-Dec-2026): the small updates (S1312) carry the results but not TEST, so every bill
# they touched lost its units until the next full copy. Each file that HAS the list keeps it in lm_units; one that has not
# is read with the kept list. reunit() once: the list from the results already held, and the blanked units put back.
UNITS_RULE = "S1416"
UNITS_SCHEMA = ("CREATE TABLE IF NOT EXISTS lm_units (source TEXT, code TEXT, unit TEXT, asof TEXT, PRIMARY KEY (source, code))")


def units_for(c, source, asof, data):
    c.execute(UNITS_SCHEMA)
    own = units_of(data)
    if own:
        c.executemany("INSERT INTO lm_units VALUES (?,?,?,?) ON CONFLICT(source, code) DO UPDATE SET unit=excluded.unit,"
                      " asof=excluded.asof WHERE excluded.asof >= COALESCE(lm_units.asof, '')",
                      [(source, k, v, asof) for k, v in sorted(own.items())])
        return own
    return dict(c.execute("SELECT code, unit FROM lm_units WHERE source=?", (source,)).fetchall())


def reunit(c):
    """(tests in the list, result lines given their unit back), or None when already done."""
    if (c.execute("SELECT v FROM settings WHERE k='units_rule'").fetchone() or [None])[0] == UNITS_RULE:
        return None
    c.execute("BEGIN IMMEDIATE")
    try:
        c.execute(UNITS_SCHEMA)
        rows = c.execute("SELECT source, code, unit, MAX(asof) FROM lm_results WHERE unit IS NOT NULL GROUP BY source, code").fetchall()
        c.executemany("INSERT OR IGNORE INTO lm_units VALUES (?,?,?,?)", rows)
        c.execute("UPDATE lm_results SET unit=(SELECT u.unit FROM lm_units u WHERE u.source=lm_results.source AND"
                  " u.code=lm_results.code) WHERE unit IS NULL AND EXISTS (SELECT 1 FROM lm_units u WHERE"
                  " u.source=lm_results.source AND u.code=lm_results.code)")
        n = c.execute("SELECT changes()").fetchone()[0]
        c.execute("INSERT OR REPLACE INTO settings VALUES ('units_rule', ?)", (UNITS_RULE,))
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK")
        raise
    return len(rows), n


def load_part3(c, copy, source, asof, data, live):
    rv = data.get("resultvalue1")
    if rv is not None:
        units = units_for(c, source, asof, data)
        rr, cc = col(rv, "refno") or [], col(rv, "code") or []
        n = min(len(rr), len(cc))
        ids = col(rv, "id")
        f = {k: (col(rv, k) or [None] * n) for k in ("value1", "normalvalfrom", "normalvalto", "rep_date_time", "user_id",
                                                     "print_rep", "bookingtestcode")}
        by = {}
        for i in range(n):
            ref, code = norm_ref(rr[i]), s_(cc[i])
            if not ref or not code:
                continue
            rid = norm_ref(ids[i]) if ids is not None and i < len(ids) and ids[i] is not None else "n%d" % i
            rep = s_(f["rep_date_time"][i])
            rd = dt19(rep)
            by.setdefault(ref, []).append((rid, code, s_(f["value1"][i]), units.get(code), s_(f["normalvalfrom"][i]),
                                           s_(f["normalvalto"][i]), rd, None if rd else rep, s_(f["user_id"][i]),
                                           s_(f["print_rep"][i]), s_(f["bookingtestcode"][i])))
        for ref, rows in by.items():
            rows.sort()
            dg = hashlib.sha1(json.dumps(rows).encode()).hexdigest()
            held = c.execute("SELECT digest, asof FROM lm_results_ref WHERE source=? AND refno=?", (source, ref)).fetchone()
            if held is not None and asof < held[1]:
                continue                                             # an older file never overwrites a newer one
            if held is not None and held[0] == dg:
                c.execute("UPDATE lm_results_ref SET asof=?, copy=? WHERE source=? AND refno=?", (asof, copy, source, ref))
                continue
            c.execute("DELETE FROM lm_results WHERE source=? AND refno=?", (source, ref))
            c.executemany("INSERT OR REPLACE INTO lm_results VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          [(source, ref) + r + (asof,) for r in rows])
            c.execute("INSERT OR REPLACE INTO lm_results_ref VALUES (?,?,?,?,?,?)", (source, ref, dg, len(rows), asof, copy))
    pt = data.get("patient")
    if pt is not None:
        refs = col(pt, "refno") or []
        n = len(refs)
        g = {k: (col(pt, k) or [None] * n) for k in ("printed", "reportprintdatetime", "reportreprintdatetime",
                                                    "reportingdatetime", "deliverydatetime", "user_id", "machine_name")}
        rows = []
        for i in range(n):
            ref = norm_ref(refs[i])
            if ref:
                rows.append((source, ref, s_(g["printed"][i]), dt19(g["reportprintdatetime"][i]),
                             dt19(g["reportreprintdatetime"][i]), dt19(g["reportingdatetime"][i]),
                             dt19(g["deliverydatetime"][i]), s_(g["user_id"][i]), s_(g["machine_name"][i]), asof, copy))
        c.executemany("INSERT INTO lm_report VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(source, refno) DO UPDATE SET"
                      " printed=excluded.printed, first_print=excluded.first_print, last_reprint=excluded.last_reprint,"
                      " reporting=excluded.reporting, promised=excluded.promised, login=excluded.login, pc=excluded.pc,"
                      " asof=excluded.asof, copy=excluded.copy WHERE excluded.asof >= lm_report.asof", rows)
    lm = data.get("lab_moniter")
    if lm is not None and live:
        ids = col(lm, "id") or []
        n = len(ids)
        g = {k: (col(lm, k) or [None] * n) for k in ("m_date", "m_time", "use_id", "machine_name", "act_flag", "refno",
                                                    "date", "srlno", "p_charge", "disc", "net", "receipt", "bal",
                                                    "printed", "re_ported", "booked_test")}
        at = stamp()
        seen = set()
        for i in range(n):
            try:
                aid = int(float(ids[i]))
            except (TypeError, ValueError):
                continue
            seen.add(aid)
            md, mt = dt19(g["m_date"][i]), dt19(g["m_time"][i])
            when = (md[:10] + " " + mt[11:]) if md and mt else (md or mt)
            row = (when, s_(g["m_date"][i]), s_(g["m_time"][i]), s_(g["use_id"][i]), s_(g["machine_name"][i]),
                   s_(g["act_flag"][i]), norm_ref(g["refno"][i]) or None, iso_date(g["date"][i]), norm_ref(g["srlno"][i]) or None,
                   num(g["p_charge"][i]), num(g["disc"][i]), num(g["net"][i]), num(g["receipt"][i]), num(g["bal"][i]),
                   s_(g["printed"][i]), s_(g["re_ported"][i]), s_(g["booked_test"][i]))
            dg = hashlib.sha1(json.dumps(row).encode()).hexdigest()
            held = c.execute("SELECT digest, altered_at, gone_at FROM lm_activity WHERE source=? AND id=?", (source, aid)).fetchone()
            if held is None:
                c.execute("INSERT INTO lm_activity VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (source, aid) + row + (dg, copy, copy, None, None))
            else:
                c.execute("UPDATE lm_activity SET last_copy=?, gone_at=NULL, altered_at=CASE WHEN ?<>digest AND altered_at"
                          " IS NULL THEN ? ELSE altered_at END WHERE source=? AND id=?", (copy, dg, at, source, aid))
        if seen:
            top = max(seen)
            for (aid,) in c.execute("SELECT id FROM lm_activity WHERE source=? AND id<=? AND gone_at IS NULL",
                                    (source, top)).fetchall():
                if aid not in seen:
                    c.execute("UPDATE lm_activity SET gone_at=? WHERE source=? AND id=?", (at, source, aid))


def receipt_users(c):
    """lm_receipt_user rebuilt from receipts (each receipt's newest row by as-of)."""
    best = {}
    for src, row, asof in c.execute("SELECT source, row, asof FROM receipts"):
        try:
            r = {k.lower(): v for k, v in json.loads(row or "{}").items()}
        except ValueError:
            continue
        no = norm_ref(r.get("receiptno"))
        if not no:
            continue
        k = (src, no)
        if k not in best or (asof or "") >= best[k][-1]:
            best[k] = (src, no, norm_ref(r.get("refno")) or None, dt19(r.get("receiptdate")), num(r.get("receipt1")),
                       s_(r.get("mode")), s_(r.get("user_id")), 1 if (s_(r.get("cancelflag")) or "").upper() == "Y" else 0,
                       asof or "")
    c.execute("DELETE FROM lm_receipt_user")
    c.executemany("INSERT INTO lm_receipt_user VALUES (?,?,?,?,?,?,?,?,?)", list(best.values()))


def derive(c):
    """doctors, companies, admissions_labmate and oth_shapes rebuilt from bills (cheap; every pass that read)."""
    c.execute("DELETE FROM doctors")
    c.execute("INSERT INTO doctors SELECT refby, COUNT(*), MIN(bill_date), MAX(bill_date) FROM bills"
              " WHERE COALESCE(refby,'')<>'' AND cancelled=0 GROUP BY refby")
    c.execute("DELETE FROM companies")
    c.execute("INSERT INTO companies SELECT company, COUNT(*), MIN(bill_date), MAX(bill_date) FROM bills"
              " WHERE COALESCE(company,'')<>'' AND cancelled=0 GROUP BY company")
    c.execute("DELETE FROM admissions_labmate")
    rows = c.execute("SELECT ipd_no, fy, company, bill_date, net FROM bills WHERE ipd_no IS NOT NULL AND fy IS NOT NULL"
                     " AND cancelled=0 ORDER BY ipd_no, fy").fetchall()
    adm = {}
    for ipd, fy, comp, d, net in rows:
        a = adm.setdefault((ipd, fy), {"comp": {}, "first": d, "last": d, "n": 0, "net": 0.0})
        a["comp"][comp or "(none)"] = a["comp"].get(comp or "(none)", 0) + 1
        a["first"], a["last"] = min(a["first"], d), max(a["last"], d)
        a["n"] += 1
        a["net"] += net or 0.0
    for (ipd, fy), a in adm.items():
        comps = sorted(a["comp"].items(), key=lambda x: (-x[1], x[0]))
        top = comps[0][0].upper()
        klass = ("ayushman" if "AYUSH" in top else "tpa" if ("CASHLESS" in top or "TPA" in top)
                 else "dth_ipd" if "IPD" in top else "dth_opd" if "OPD" in top else "other")
        c.execute("INSERT INTO admissions_labmate VALUES (?,?,?,?,?,?,?,?)",
                  (ipd, fy, klass, json.dumps(dict(comps)), a["first"], a["last"], a["n"], round(a["net"], 2)))
    c.execute("DELETE FROM oth_shapes")
    shapes = {}
    for oth, ipd in c.execute("SELECT oth_refno, ipd_no FROM bills WHERE cancelled=0 AND UPPER(COALESCE(company,'')) LIKE 'DTH%'"):
        s = shape_of(oth)
        v = shapes.setdefault(s, [0, 0])
        v[0] += 1
        v[1] += 1 if ipd else 0
    for s, (n, t) in shapes.items():
        c.execute("INSERT INTO oth_shapes VALUES (?,?,?)", (s, n, t))
    receipt_users(c)


def read_copy(c, name, path, source, live=True):
    t0 = time.time()
    os.makedirs(WORK, exist_ok=True)
    os.chmod(WORK, 0o700)
    tmp = tempfile.mkdtemp(prefix="r_", dir=WORK)
    tot = [0, 0, 0]
    try:
        with zipfile.ZipFile(path) as zf:
            fb = name_date(name) or now_ist()
            members = [m for m in zf.namelist() if m.lower().endswith(".mdb") and "/" not in m.strip("/")]
            if not members:
                raise ValueError("no .mdb in the zip")
            for m in members:
                asof = asof_of(zf, m, fb)
                dest = os.path.join(tmp, "f.mdb")
                with zf.open(m) as a, open(dest, "wb") as b:
                    shutil.copyfileobj(a, b, 1 << 20)
                data = read_mdb(dest, WANT if live else WANT[:4])
                os.remove(dest)
                c.execute("SAVEPOINT f")
                try:
                    n, new, ch = load_file(c, name, source, m, asof, data, live)
                except Exception:
                    c.execute("ROLLBACK TO f")
                    c.execute("RELEASE f")
                    raise
                c.execute("RELEASE f")
                c.execute("INSERT OR REPLACE INTO files_read VALUES (?,?,?,?,?,?)", (name, m, asof, n, new, ch))
                tot = [tot[0] + n, tot[1] + new, tot[2] + ch]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return tot, time.time() - t0


# S1653_LAB_READER_LOCK_SHORT (the parent, S787, 26-Dec-2026; D9_NK_REVIEW kit 1, F-2432; NK's word: messages/nk_S783_to_parent_d9_answer).
# read_copy() unzipped and parsed the whole Labmate copy INSIDE 'BEGIN IMMEDIATE': lab.db's write lock was held 43 s on average (95 s at
# worst, about 27 times a day -- measured by S1650), and every staff tap, the lab mobile and the ticks waited behind it. Now the copy is
# parsed first, outside any lock (parse_copy), and the transaction holds only the upserts, files_read, the shrink check and derive
# (load_parsed). copies.seconds is now the lock's own time; the note says how long the parse took. read_copy() is kept as it was.
LOCK_RULE = "S1653"


def parse_copy(name, path, live=True):
    """[(member, asof, data)] for every .mdb in the zip, parsed into memory -- no database touched. Raises as read_copy did."""
    t0 = time.time()
    os.makedirs(WORK, exist_ok=True)
    os.chmod(WORK, 0o700)
    tmp = tempfile.mkdtemp(prefix="p_", dir=WORK)
    out = []
    try:
        with zipfile.ZipFile(path) as zf:
            fb = name_date(name) or now_ist()
            members = [m for m in zf.namelist() if m.lower().endswith(".mdb") and "/" not in m.strip("/")]
            if not members:
                raise ValueError("no .mdb in the zip")
            for m in members:
                asof = asof_of(zf, m, fb)
                dest = os.path.join(tmp, "f.mdb")
                with zf.open(m) as a, open(dest, "wb") as b_:
                    shutil.copyfileobj(a, b_, 1 << 20)
                out.append((m, asof, read_mdb(dest, WANT if live else WANT[:4])))
                os.remove(dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out, time.time() - t0


def load_parsed(c, name, source, parsed, live=True):
    """read_copy's database half, on what parse_copy read: each member in its own savepoint, files_read written. Inside the caller's
    transaction."""
    tot = [0, 0, 0]
    for m, asof, data in parsed:
        c.execute("SAVEPOINT f")
        try:
            n, new, ch = load_file(c, name, source, m, asof, data, live)
        except Exception:
            c.execute("ROLLBACK TO f")
            c.execute("RELEASE f")
            raise
        c.execute("RELEASE f")
        c.execute("INSERT OR REPLACE INTO files_read VALUES (?,?,?,?,?,?)", (name, m, asof, n, new, ch))
        tot = [tot[0] + n, tot[1] + new, tot[2] + ch]
    return tot


# S1312_LAB_DELTA_SERVER (NK Pathology, session 701, 14-Dec-2026): a SMALL UPDATE from the lab PC's agent S655.5 -- a
# zip holding DELTA.json {"format": 1, "source", "asof", "tables": {table: {column: [values]}}}: the day's bills, their
# tests and receipts, the log lines since the last update -- read by its own PC from its copy of Lab.mdb. Applied by
# load_file exactly as a copy's tables are (upsert; an older 'asof' never overwrites a newer one); the log (lab_moniter)
# is added line by line and NOTHING is marked gone (a partial log says nothing about the lines it leaves out). A delta
# is never a 'live' copy: the newest-copy rule and the shrink check stay with the full copies.
DELTA_RULE = "S1312"


def delta_activity(c, name, source, lm):
    ids = col(lm, "id") or []
    n = len(ids)
    g = {k: (col(lm, k) or [None] * n) for k in ("m_date", "m_time", "use_id", "machine_name", "act_flag", "refno",
                                                "date", "srlno", "p_charge", "disc", "net", "receipt", "bal",
                                                "printed", "re_ported", "booked_test")}
    added = 0
    for i in range(n):
        try:
            aid = int(float(ids[i]))
        except (TypeError, ValueError):
            continue
        if c.execute("SELECT 1 FROM lm_activity WHERE source=? AND id=?", (source, aid)).fetchone():
            continue
        md, mt = dt19(g["m_date"][i]), dt19(g["m_time"][i])
        when = (md[:10] + " " + mt[11:]) if md and mt else (md or mt)
        row = (when, s_(g["m_date"][i]), s_(g["m_time"][i]), s_(g["use_id"][i]), s_(g["machine_name"][i]),
               s_(g["act_flag"][i]), norm_ref(g["refno"][i]) or None, iso_date(g["date"][i]), norm_ref(g["srlno"][i]) or None,
               num(g["p_charge"][i]), num(g["disc"][i]), num(g["net"][i]), num(g["receipt"][i]), num(g["bal"][i]),
               s_(g["printed"][i]), s_(g["re_ported"][i]), s_(g["booked_test"][i]))
        dg = hashlib.sha1(json.dumps(row).encode()).hexdigest()
        c.execute("INSERT INTO lm_activity VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (source, aid) + row + (dg, name, name, None, None))
        added += 1
    return added


def read_delta(c, name, path, source):
    """(bills, new, changed, log lines added) -- or raises."""
    with zipfile.ZipFile(path) as zf:
        j = json.loads(zf.read("DELTA.json").decode("utf-8"))
    if not isinstance(j, dict) or j.get("format") != 1 or not isinstance(j.get("tables"), dict):
        raise ValueError("not a delta of format 1")
    if str(j.get("source") or source) != source:
        raise ValueError("the delta says source %s, its name %s" % (j.get("source"), source))
    asof = str(j.get("asof") or "")[:19].replace("T", " ")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", asof):
        raise ValueError("the delta has no asof")
    data = {}
    for t, cols in j["tables"].items():
        if str(t).lower() in WANT and isinstance(cols, dict):
            data[str(t).lower()] = dict((str(k).lower(), list(v) if isinstance(v, list) else []) for k, v in cols.items())
    data["__schema__"] = {}
    lm = data.pop("lab_moniter", None)
    n, new, ch = load_file(c, name, source, "DELTA.json", asof, data, live=False)
    added = delta_activity(c, name, source, lm) if lm else 0
    return n, new, ch, added


def limit_memory():
    """A pass may not take more than 70 % of the memory free when it starts (at most 3 GB): a copy too big to read
    fails as an 'error' on its own row instead of starving the clinic's other services."""
    try:
        import resource
        avail = 0
        with open("/proc/meminfo") as fh:
            for ln in fh:
                if ln.startswith("MemAvailable:"):
                    avail = int(ln.split()[1]) * 1024
        if avail:
            cap = min(3 * 1024 ** 3, int(avail * 0.7))
            resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
        os.nice(10)
    except (OSError, ValueError, ImportError):
        pass


def reipd(c):
    """Every bill's ipd_no read again from its Oth_refno by today's rule, then the derived tables; once per rule."""
    held = (c.execute("SELECT v FROM settings WHERE k='ipd_rule'").fetchone() or [None])[0]
    if held == IPD_RULE:
        return None
    c.execute("BEGIN IMMEDIATE")
    n = 0
    for ref, src, oth, ipd in c.execute("SELECT refno, source, oth_refno, ipd_no FROM bills").fetchall():
        new = ipd_of(oth)
        if new != ipd:
            c.execute("UPDATE bills SET ipd_no=? WHERE source=? AND refno=?", (new, src, ref))
            n += 1
    derive(c)
    c.execute("INSERT OR REPLACE INTO settings VALUES ('ipd_rule', ?)", (IPD_RULE,))
    c.execute("COMMIT")
    return n


def rebook(c):
    """S1202, once: bill_tests.booked filled from the copies already read (the newest live copy of each source, every
    archive copy) -- resultvalue1 only, nothing else of a copy is read again, no bill is touched. Returns the counts,
    or None when already done."""
    held = (c.execute("SELECT v FROM settings WHERE k='booked_rule'").fetchone() or [None])[0]
    if held == BOOKED_RULE:
        return None
    todo = []
    for src in [r[0] for r in c.execute("SELECT DISTINCT source FROM copies")]:
        r = c.execute("SELECT name FROM copies WHERE source=? AND kind='live' AND status='read' ORDER BY name DESC LIMIT 1",
                      (src,)).fetchone()
        if r:
            todo.append((r[0], src, os.path.join(INCOMING, r[0])))
    for n, src in c.execute("SELECT name, source FROM copies WHERE kind='archive' AND status='read' ORDER BY name DESC").fetchall():
        todo.append((n, src, os.path.join(KEEP, n)))
    filled, read, missing = 0, 0, []
    os.makedirs(WORK, exist_ok=True)
    for n, src, p in todo:
        if not os.path.isfile(p):
            missing.append(n)
            continue
        tmp = tempfile.mkdtemp(prefix="b_", dir=WORK)
        try:
            with zipfile.ZipFile(p) as zf:
                for m in [m for m in zf.namelist() if m.lower().endswith(".mdb") and "/" not in m.strip("/")]:
                    dest = os.path.join(tmp, "f.mdb")
                    with zf.open(m) as a, open(dest, "wb") as b:
                        shutil.copyfileobj(a, b, 1 << 20)
                    rv = read_mdb(dest, ("resultvalue1",)).get("resultvalue1")
                    os.remove(dest)
                    if rv is None:
                        continue
                    rr, cc, bk = col(rv, "refno") or [], col(rv, "code") or [], col(rv, "bookingtestcode")
                    if bk is None:                                    # an old copy with no BookingTestCode: NULL stays
                        continue
                    c.execute("BEGIN IMMEDIATE")
                    for i in range(min(len(rr), len(cc), len(bk))):
                        ref, code = norm_ref(rr[i]), ("%s" % (cc[i],)).strip() if cc[i] is not None else ""
                        b = ("%s" % bk[i]).strip() if bk[i] is not None else ""
                        if ref and code:
                            c.execute("UPDATE bill_tests SET booked=? WHERE source=? AND refno=? AND code=? AND booked IS NULL",
                                      (b, src, ref, code))
                            filled += c.execute("SELECT changes()").fetchone()[0]
                    c.execute("COMMIT")
            read += 1
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    c.execute("INSERT OR REPLACE INTO settings VALUES ('booked_rule', ?)", (BOOKED_RULE,))
    return filled, read, missing


def fill3(c):
    """S1204, once: lm_results / lm_report / lm_activity / lm_receipt_user filled from the copies already read (the
    newest live copy of each source -- with its activity log -- and every archive copy in keep/). Only those tables
    are written; no bill is touched. Returns (copies read, missing names) or None when already done."""
    held = (c.execute("SELECT v FROM settings WHERE k='part3_rule'").fetchone() or [None])[0]
    if held == PART3_RULE:
        return None
    todo = []
    for src in [r[0] for r in c.execute("SELECT DISTINCT source FROM copies")]:
        r = c.execute("SELECT name FROM copies WHERE source=? AND kind='live' AND status='read' ORDER BY name DESC LIMIT 1",
                      (src,)).fetchone()
        if r:
            todo.append((r[0], src, os.path.join(INCOMING, r[0]), True))
    for n, src in c.execute("SELECT name, source FROM copies WHERE kind='archive' AND status='read' ORDER BY name").fetchall():
        todo.append((n, src, os.path.join(KEEP, n), False))
    read, missing = 0, []
    os.makedirs(WORK, exist_ok=True)
    for n, src, p, live in todo:
        if not os.path.isfile(p):
            missing.append(n)
            continue
        tmp = tempfile.mkdtemp(prefix="p3_", dir=WORK)
        try:
            with zipfile.ZipFile(p) as zf:
                for m in [m for m in zf.namelist() if m.lower().endswith(".mdb") and "/" not in m.strip("/")]:
                    asof = (c.execute("SELECT asof FROM files_read WHERE copy=? AND file=?", (n, m)).fetchone() or [None])[0] \
                        or asof_of(zf, m, name_date(n) or now_ist())
                    dest = os.path.join(tmp, "f.mdb")
                    with zf.open(m) as a, open(dest, "wb") as b:
                        shutil.copyfileobj(a, b, 1 << 20)
                    data = read_mdb(dest, WANT if live else WANT[:4])
                    os.remove(dest)
                    c.execute("BEGIN IMMEDIATE")
                    try:
                        load_part3(c, n, src, asof, data, live)
                    except Exception:
                        c.execute("ROLLBACK")
                        raise
                    c.execute("COMMIT")
            read += 1
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    c.execute("BEGIN IMMEDIATE")
    receipt_users(c)
    c.execute("INSERT OR REPLACE INTO settings VALUES ('part3_rule', ?)", (PART3_RULE,))
    c.execute("COMMIT")
    return read, missing


def run(now_flag=False, live_only=False, wait=False):
    if os.path.exists(OFF):
        print("%s %s: switched off (%s)" % (stamp(), KIT, OFF))
        return 0
    os.makedirs(LAB_HOME, exist_ok=True)
    limit_memory()
    lk = open(LOCKF, "a")
    try:
        fcntl.flock(lk, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
    except OSError:
        print("%s %s: another pass is running" % (stamp(), KIT))
        return 0
    c = connect()
    os.chmod(DB, 0o600)
    r = reipd(c)
    if r is not None:
        print("%s %s: IPD rule %s -- %d bill(s) took a new IPD reading; admissions rebuilt" % (stamp(), KIT, IPD_RULE, r))
    u = reunit(c)
    if u is not None:
        print("%s %s: units %s -- %d test(s) in the list, %d result line(s) given their unit back" % (
            stamp(), KIT, UNITS_RULE, u[0], u[1]))
    b = rebook(c)
    if b is not None:
        print("%s %s: billed packages %s -- %d result line(s) read for their package from %d copy(ies)%s" % (
            stamp(), KIT, BOOKED_RULE, b[0], b[1], (" (not found: %s)" % ", ".join(b[2])) if b[2] else ""))
    p3 = fill3(c)
    if p3 is not None:
        print("%s %s: results, print times and activity %s -- filled from %d copy(ies)%s" % (
            stamp(), KIT, PART3_RULE, p3[0], (" (not found: %s)" % ", ".join(p3[1])) if p3[1] else ""))
    try:
        lt = fill_letters(c)
        if lt is not None:
            print("%s %s: the typed letters %s -- %d read from the newest copy" % (stamp(), KIT, LETTER_RULE, lt))
    except Exception as ex:                                                # noqa: BLE001
        print("%s %s: the typed letters were not filled (%s)" % (stamp(), KIT, str(ex)[:120]))
    if os.path.isdir(WORK):                              # a pass killed half-way leaves its temp folder
        for d in os.listdir(WORK):
            p = os.path.join(WORK, d)
            if time.time() - os.path.getmtime(p) > 3600:
                shutil.rmtree(p, ignore_errors=True)
    idx = index_read()
    did, notes = 0, []
    names = sorted((n for n in idx if NAME_RE.match(n) and os.path.isfile(os.path.join(INCOMING, n))),
                   key=lambda n: name_date(n), reverse=True)
    for n in names:
        if c.execute("SELECT 1 FROM copies WHERE name=? AND status IN ('read','skipped','shrunk','other','delta','delta_error')", (n,)).fetchone():
            continue
        p = os.path.join(INCOMING, n)
        meta = idx[n]
        size = os.path.getsize(p)
        source = SOURCE_OF[NAME_RE.match(n).group(1)]
        nd = name_date(n)
        prev = c.execute("SELECT first_seen, kind FROM copies WHERE name=?", (n,)).fetchone()
        if prev is None:
            kind = "archive" if (now_ist() - nd).days > ARCHIVE_DAYS else "live"
            c.execute("INSERT INTO copies (name, source, bytes, sha256, first_seen, kind, status) VALUES (?,?,?,?,?,?,?)",
                      (n, source, size, None, stamp(), kind, "seen"))
            c.commit()
            first_seen = stamp()
        else:
            first_seen, kind = prev
        if live_only and kind == "archive":
            continue
        if size != int(meta.get("bytes") or -1):
            c.execute("UPDATE copies SET note=? WHERE name=?", ("size differs from the door's index", n))
            c.commit()
            continue
        if not now_flag and (now_ist() - dt.datetime.strptime(first_seen, "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)).total_seconds() < SETTLE_SECONDS:
            continue
        sha = sha256(p)
        if sha != str(meta.get("sha256") or "").lower():
            c.execute("UPDATE copies SET sha256=?, note=? WHERE name=?", (sha, "sha256 differs from the door's index", n))
            c.commit()
            continue
        c.execute("UPDATE copies SET sha256=? WHERE name=?", (sha, n))
        try:                                             # S1193: the workbook / statements zips are lab_k2.py's, not Labmate's
            with zipfile.ZipFile(p) as zf:
                nl = zf.namelist()
        except (OSError, zipfile.BadZipFile):
            nl = []
        if "DELTA.json" in nl:                           # S1312: a small update between full copies
            try:
                c.execute("BEGIN IMMEDIATE")
                t0 = time.time()
                nb, nnew, nch, nlog = read_delta(c, n, p, source)
                derive(c)
                c.execute("UPDATE copies SET status='delta', kind='delta', read_at=?, seconds=?, note=? WHERE name=?",
                          (stamp(), round(time.time() - t0, 1), "delta: bills %d . new %d . changed %d . log %d"
                           % (nb, nnew, nch, nlog), n))
                c.execute("INSERT OR REPLACE INTO settings VALUES ('last_read', ?)", ("%s %s" % (stamp(), n),))
                c.commit()
                did += 1
                notes.append("%s DELTA: bills %d, new %d, changed %d, log %d" % (n, nb, nnew, nch, nlog))
            except Exception as ex:                                    # noqa: BLE001
                try:
                    c.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                c.execute("UPDATE copies SET status='delta_error', note=? WHERE name=?", (("delta %s: %s" % (
                    ex.__class__.__name__, ex))[:200], n))
                c.commit()
                notes.append("%s DELTA ERROR %s" % (n, str(ex)[:150]))
            continue
        if "WORKBOOK.txt" in nl or "STATEMENTS.txt" in nl:
            os.makedirs(KEEP, exist_ok=True)
            kp = os.path.join(KEEP, n)
            if not os.path.exists(kp):
                shutil.copy2(p, kp + ".tmp")
                os.chmod(kp + ".tmp", 0o600)
                os.replace(kp + ".tmp", kp)
            c.execute("UPDATE copies SET status='other', note=? WHERE name=?",
                      ("%s -- read by lab_k2.py" % ("workbook" if "WORKBOOK.txt" in nl else "statements"), n))
            continue
        if kind == "live":
            newest = c.execute("SELECT MAX(name) FROM copies WHERE source=? AND kind='live' AND status='read'", (source,)).fetchone()[0]
            if newest and name_date(newest) >= nd:
                c.execute("UPDATE copies SET status='skipped', note=? WHERE name=?", ("older than %s, already read" % newest, n))
                c.commit()
                continue
        if kind == "archive":
            os.makedirs(KEEP, exist_ok=True)
            os.chmod(KEEP, 0o700)
            kp = os.path.join(KEEP, n)
            if not os.path.exists(kp):
                shutil.copy2(p, kp + ".tmp")
                os.chmod(kp + ".tmp", 0o600)
                os.replace(kp + ".tmp", kp)
        before = c.execute("SELECT COUNT(*) FROM bills WHERE source=?", (source,)).fetchone()[0]
        try:
            parsed, psecs = parse_copy(n, p, kind == "live")              # S1653: outside the lock
            c.execute("BEGIN IMMEDIATE")
            t_lock = time.time()
            nb, nnew, nch = load_parsed(c, n, source, parsed, kind == "live")
            parsed = None
            if kind == "live":
                last = c.execute("SELECT f.bills FROM files_read f JOIN copies k ON k.name=f.copy WHERE k.source=? AND"
                                 " k.kind='live' AND k.status='read' AND lower(f.file)='lab.mdb' ORDER BY k.name DESC LIMIT 1",
                                 (source,)).fetchone()
                mine = c.execute("SELECT bills FROM files_read WHERE copy=? AND lower(file)='lab.mdb'", (n,)).fetchone()
                if last and mine and mine[0] < last[0]:
                    c.execute("ROLLBACK")
                    c.execute("UPDATE copies SET status='shrunk', note=? WHERE name=?",
                              ("%d bills, fewer than the %d of the last copy read -- not read" % (mine[0], last[0]), n))
                    c.commit()
                    notes.append("%s SHRUNK" % n)
                    continue
            derive(c)
            secs = time.time() - t_lock                                    # S1653: the write lock's own time
            c.execute("UPDATE copies SET status='read', read_at=?, seconds=?, note=? WHERE name=?",
                      (stamp(), round(secs, 1), "bills %d . new %d . changed %d . parsed %.0f s outside the lock (S1653)"
                       % (nb, nnew, nch, psecs), n))
            c.execute("INSERT OR REPLACE INTO settings VALUES ('last_read', ?)", ("%s %s" % (stamp(), n),))
            c.commit()
            did += 1
            after = c.execute("SELECT COUNT(*) FROM bills WHERE source=?", (source,)).fetchone()[0]
            notes.append("%s read: parsed %.0f s, lab.db held %.1f s: bills in file(s) %d, new %d, changed %d (held %d -> %d)"
                         % (n, psecs, secs, nb, nnew, nch, before, after))
        except Exception as ex:                                        # noqa: BLE001
            try:
                c.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            c.execute("UPDATE copies SET status='error', note=? WHERE name=?", (("%s: %s" % (ex.__class__.__name__, ex))[:200], n))
            c.execute("INSERT OR REPLACE INTO settings VALUES ('last_error', ?)", ("%s %s %s" % (stamp(), n, str(ex)[:150]),))
            c.commit()
            notes.append("%s ERROR %s" % (n, str(ex)[:150]))
    health(c)
    for x in notes:
        print("%s %s: %s" % (stamp(), KIT, x))
    c.close()
    return 0


def today_counts(c, day=None):
    """S1210: the day in counts -- never a name or a number of a patient."""
    d = day or now_ist().strftime("%Y-%m-%d")
    newest = c.execute("SELECT name FROM copies WHERE kind='live' AND status='read' ORDER BY name DESC LIMIT 1").fetchone()
    nd = name_date(newest[0]) if newest else None
    b = c.execute("SELECT COUNT(*), SUM(req_no IS NOT NULL), SUM(clinic_id IS NOT NULL) FROM bills WHERE cancelled=0 AND"
                  " bill_date LIKE ?", (d + "%",)).fetchone()
    return {"day": d,
            "copies_read": c.execute("SELECT COUNT(*) FROM copies WHERE kind='live' AND status='read' AND read_at LIKE ?",
                                     (d + "%",)).fetchone()[0],
            "newest_copy": newest[0] if newest else None,
            "newest_copy_minutes": int((now_ist() - nd).total_seconds() // 60) if nd else None,
            "patients": b[0] or 0, "slip_no": b[1] or 0, "clinic_id": b[2] or 0}


def health(c):
    h = {"at": stamp(), "kit": KIT,
         "bills": c.execute("SELECT COUNT(*) FROM bills").fetchone()[0],
         "last_read": (c.execute("SELECT v FROM settings WHERE k='last_read'").fetchone() or [None])[0],
         "last_error": (c.execute("SELECT v FROM settings WHERE k='last_error'").fetchone() or [None])[0],
         "errors_open": c.execute("SELECT COUNT(*) FROM copies WHERE status='error'").fetchone()[0],
         "shrunk": c.execute("SELECT COUNT(*) FROM copies WHERE status='shrunk'").fetchone()[0],
         "today": today_counts(c)}
    tmp = HEALTH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(h, fh, indent=1)
    os.chmod(tmp, 0o600)
    os.replace(tmp, HEALTH)


def report(path=None):
    """Counts only -- never a name, a number of a patient or an IPD."""
    c = connect(path)
    out = ["%s report %s" % (KIT, stamp())]
    out.append("copies: " + " . ".join("%s %s %d" % (k, s, n) for k, s, n in c.execute(
        "SELECT kind, status, COUNT(*) FROM copies GROUP BY kind, status ORDER BY kind, status")))
    out.append("bills by year (not cancelled): " + " . ".join("%s %d" % (y or "no date", n) for y, n in c.execute(
        "SELECT substr(bill_date,1,4), COUNT(*) FROM bills WHERE cancelled=0 GROUP BY 1 ORDER BY 1")))
    out.append("net by year: " + " . ".join("%s Rs %s" % (y or "no date", "{:,.0f}".format(t or 0)) for y, t in c.execute(
        "SELECT substr(bill_date,1,4), SUM(net) FROM bills WHERE cancelled=0 GROUP BY 1 ORDER BY 1")))
    for y in ("2024", "2025"):
        r = c.execute("SELECT COUNT(*), SUM(net), MIN(bill_date), MAX(bill_date) FROM bills WHERE cancelled=0 AND"
                      " substr(bill_date,1,4)=?", (y,)).fetchone()
        out.append("%s: bills %d . net Rs %s . %s -> %s" % (y, r[0], "{:,.0f}".format(r[1] or 0), r[2], r[3]))
    out.append("cancelled bills: %d . bill changes logged %d (applied %d)" % (
        c.execute("SELECT COUNT(*) FROM bills WHERE cancelled=1").fetchone()[0],
        c.execute("SELECT COUNT(*) FROM bill_changes").fetchone()[0],
        c.execute("SELECT COUNT(*) FROM bill_changes WHERE applied=1").fetchone()[0]))
    out.append("IPDs in Labmate per FY: " + " . ".join("%s %d (%s)" % (fy, n, cls) for fy, n, cls in c.execute(
        "SELECT fy, COUNT(*), GROUP_CONCAT(DISTINCT class) FROM admissions_labmate GROUP BY fy ORDER BY fy")))
    out.append("Oth_refno shapes on DTH bills (n / IPD taken): " + " . ".join("%s %d/%d" % r for r in c.execute(
        "SELECT shape, n, taken FROM oth_shapes ORDER BY n DESC LIMIT 14")))
    out.append("companies: " + " . ".join("%s %d" % r for r in c.execute("SELECT name, bills FROM companies ORDER BY bills DESC LIMIT 8")))
    out.append("doctors %d . bill tests %d . test master %d . receipts %d" % tuple(
        c.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("doctors", "bill_tests", "test_master", "receipts")))
    out.append("result lines read for their package (S1202): %d of %d; inside a package: %d" % (
        c.execute("SELECT COUNT(*) FROM bill_tests WHERE booked IS NOT NULL").fetchone()[0],
        c.execute("SELECT COUNT(*) FROM bill_tests").fetchone()[0],
        c.execute("SELECT COUNT(*) FROM bill_tests WHERE COALESCE(booked,'')<>''").fetchone()[0]))
    out.append("bills with no readable date: %d" % c.execute("SELECT COUNT(*) FROM bills WHERE bill_date IS NULL").fetchone()[0])
    out.append("results (S1204): lines %d . bills %d . with a value %d . with a unit %d . reported with a time %d" % tuple(
        (x or 0) for x in c.execute("SELECT COUNT(*), COUNT(DISTINCT refno), SUM(value IS NOT NULL), SUM(unit IS NOT NULL),"
                                    " SUM(reported IS NOT NULL) FROM lm_results").fetchone()))
    out.append("reports (S1204): bills %d . printed %d . first print %d . reprinted %d . reporting %d . promised %d" % tuple(
        (x or 0) for x in c.execute("SELECT COUNT(*), SUM(printed='Yes'), SUM(first_print IS NOT NULL), SUM(last_reprint IS"
                                    " NOT NULL), SUM(reporting IS NOT NULL), SUM(promised IS NOT NULL) FROM lm_report").fetchone()))
    out.append("activity (S1204): rows %d . gone from Labmate %d . altered %d . %s -> %s . by action %s" % (
        (lambda r: (r[0], r[1] or 0, r[2] or 0, r[3], r[4]))(c.execute(
            "SELECT COUNT(*), SUM(gone_at IS NOT NULL), SUM(altered_at IS NOT NULL), MIN(at), MAX(at) FROM lm_activity").fetchone())
        + (" ".join("%s %d" % r for r in c.execute("SELECT act, COUNT(*) FROM lm_activity GROUP BY act ORDER BY 2 DESC, 1")),)))
    rq = c.execute("SELECT COUNT(*), SUM(req_no IS NOT NULL), SUM(bill_date >= date('now','+5 hours','+30 minutes','-7 days')),"
                   " SUM(req_no IS NOT NULL AND bill_date >= date('now','+5 hours','+30 minutes','-7 days')) FROM bills"
                   " WHERE cancelled=0").fetchone()
    inr = sum(1 for (v,) in c.execute("SELECT req_no FROM bills WHERE req_no IS NOT NULL AND cancelled=0")
              if re.fullmatch(r"\d+", v) and any(a <= int(v) <= b for a, b in SLIP_RANGES))
    out.append("slip numbers in Req. No (S1207): filled %d of %d bills . last 7 days %d of %d . in a slip-book range %d . "
               "typed after the bill reached the server %d" % (rq[1] or 0, rq[0] or 0, rq[3] or 0, rq[2] or 0, inr,
                                                               c.execute("SELECT COUNT(*) FROM bill_changes WHERE field="
                                                                         "'req_no' AND applied=1").fetchone()[0]))
    ci = c.execute("SELECT COUNT(*), SUM(clinic_id IS NOT NULL), SUM(bill_date >= date('now','+5 hours','+30 minutes','-7 days')),"
                   " SUM(clinic_id IS NOT NULL AND bill_date >= date('now','+5 hours','+30 minutes','-7 days')) FROM bills"
                   " WHERE cancelled=0").fetchone()
    out.append("clinic IDs in names (S1210): %d of %d bills . last 7 days %d of %d" % (ci[1] or 0, ci[0] or 0, ci[3] or 0, ci[2] or 0))
    t = today_counts(c)
    out.append("today (S1210): %s . copies read %d . newest %s (%s min old) . patients %d . slip no. %d . clinic ID %d" % (
        t["day"], t["copies_read"], t["newest_copy"], t["newest_copy_minutes"], t["patients"], t["slip_no"], t["clinic_id"]))
    out.append("receipts by login (S1204): " + " . ".join("%s %d" % r for r in c.execute(
        "SELECT COALESCE(login,'-'), COUNT(*) FROM lm_receipt_user GROUP BY 1 ORDER BY 2 DESC, 1")))
    c.close()
    print("\n".join(out))
    return 0


# S1317_LAB_DTH_APART (NK Pathology, session 701, 14-Dec-2026) -- his 07:45: the DTH laptop's data kept apart. Which
# computers' copies a pass reads: LAB_SOURCES ("labpc" when unset -- the NK pass, into lab.db, as always). With
# LAB_SOURCES=dthpc (lab_door starts it when the DTH laptop's copy is kept) the pass reads dthpc_ copies only, into its
# OWN database /root/labdata/dth/lab.db, with its own lock, work folder, keep folder and health file -- so no NK page
# (they all read lab.db) can ever show or count a DTH bill. Both at once is never allowed (labpc only).
SOURCES_RULE = "S1317"
SOURCES = tuple(sorted(set(x.strip() for x in os.environ.get("LAB_SOURCES", "labpc").split(",")
                           if x.strip() in SOURCE_OF))) or ("labpc",)
if SOURCES == ("dthpc",):
    DTH_HOME = os.path.join(LAB_HOME, "dth")
    DB = os.environ.get("LAB_DTH_DB", os.path.join(DTH_HOME, "lab.db"))
    KEEP = os.path.join(DTH_HOME, "keep")
    WORK = os.path.join(DTH_HOME, "_work")
    LOCKF = os.path.join(DTH_HOME, ".reader.lock")
    HEALTH = os.path.join(DTH_HOME, "reader_health.json")
    os.makedirs(DTH_HOME, mode=0o700, exist_ok=True)
else:
    SOURCES = ("labpc",)
NAME_RE = re.compile(r"^(%s)_(\d{8})_(\d{4})\.zip$" % "|".join(SOURCES))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["run"]:
        sys.exit(run(now_flag="--now" in a, live_only="--live-only" in a, wait="--wait" in a))
    if a[:1] == ["reunit"]:
        u_ = reunit(connect())
        print("UNITS %s" % ("already done" if u_ is None else "%d tests in the list, %d result lines given their unit back" % u_))
        sys.exit(0)
    if a[:1] == ["letters"]:                             # S1487: the same fill on a copy (the install's look)
        print("LETTERS %s" % fill_letters(connect(), True))
        sys.exit(0)
    if a[:1] == ["report"]:
        sys.exit(report(a[1] if len(a) > 1 else None))
    print(__doc__)
    sys.exit(2)
