#!/usr/bin/env python3
"""
lab_k2.py -- kit S1193_LAB_ADMISSIONS (K2 data, S658_NK_BUILD_PLAN_FINAL v1.2), NK Pathology, S659, 08-Dec-2026.

Loads, ONCE each, two kinds of file the lab PC sends through lab_door (archive-dated zips in /root/labdata/incoming):
  * WORKBOOK.txt inside: the owner's AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx -> admissions (one row per admission, every
    register sheet 'Ayushman 20xx-yy' / 'TPA 20xx-yy', rows whose S.No is a number) and dth_payments (the month a
    payment was received). After this load the workbook is a frozen snapshot; the server is the working copy
    (A-D259). A second workbook is NOT loaded over it (admissions are worked on the server from now) -- it is recorded
    as 'not loaded: admissions already held'.
  * STATEMENTS.txt inside: the DTH monthly statements -> stmt_lines (CREDIT: date, patient, Ayushman/TPA, amount;
    OTHERS: date, patient, amount, IPD, UHID, description; PAID: date, amount, receipt no.). By the owner's word
    (17:07 08-Dec) they are the source of lab visits ONLY for 25-04-2025 .. 25-03-2026, where Labmate has no copy.
Then the JOIN (admission_bill, rebuilt each pass that changed something): an admission's visits are
  1. Labmate bills with its IPD in the same financial year                       -> match 'ipd'
  2. else Labmate DTH bills with the same name inside admission-2 .. discharge+3 days -> match 'name' (to CHECK, A-D258)
  3. for the gap months, statement CREDIT/OTHERS lines with the same name in that window -> match 'statement'
  A bill or line goes to one admission only. Labmate IPDs (admissions_labmate, Ayushman/TPA) that no workbook
  admission carries are counted in the report ('Labmate only').
python3 lab_k2.py pass | report        (cron every 15 minutes: # S1193_LAB_K2; switch: /root/labdata/_off/K2_OFF)
Reads only incoming/ and lab.db's Labmate tables; writes only its own tables in lab.db. Prints counts, never a name.
"""
import datetime as dt
import fcntl
import json
import os
import re
import sqlite3
import sys
import zipfile

KIT = "S1193_LAB_ADMISSIONS"   # report per FY: COUNT(DISTINCT a.id) since S1194; S1673 (the parent, D9 fix 5): load_statements parses before the lock
LAB_HOME = os.environ.get("LAB_HOME", "/root/labdata")
INCOMING = os.path.join(LAB_HOME, "incoming")
KEEP = os.path.join(LAB_HOME, "keep")
DB = os.environ.get("LAB_DB", os.path.join(LAB_HOME, "lab.db"))
OFF = os.path.join(LAB_HOME, "_off", "K2_OFF")
GAP = ("2025-04-25", "2026-03-25")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SCHEMA = """
CREATE TABLE IF NOT EXISTS k2_loads (zip TEXT PRIMARY KEY, kind TEXT, rows INTEGER, at TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS admissions (id INTEGER PRIMARY KEY AUTOINCREMENT, fy TEXT, scheme TEXT, sheet TEXT, sno INTEGER,
  month TEXT, name TEXT, name_key TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT,
  bill_dates TEXT, remarks TEXT, source TEXT, loaded_from TEXT, loaded_at TEXT);
CREATE INDEX IF NOT EXISTS adm_ipd ON admissions (ipd, fy);
CREATE TABLE IF NOT EXISTS dth_payments (admission_id INTEGER, month TEXT, amount REAL, source TEXT, PRIMARY KEY (admission_id, source));
CREATE TABLE IF NOT EXISTS stmt_lines (id INTEGER PRIMARY KEY AUTOINCREMENT, zip TEXT, file TEXT, sheet TEXT, rown INTEGER,
  date TEXT, name TEXT, name_key TEXT, scheme TEXT, amount REAL, receipt TEXT, ipd TEXT, uhid TEXT, description TEXT,
  UNIQUE (file, sheet, rown));
CREATE TABLE IF NOT EXISTS admission_bill (admission_id INTEGER, kind TEXT, ref TEXT, date TEXT, amount REAL, tests TEXT,
  match TEXT, PRIMARY KEY (kind, ref));
CREATE TABLE IF NOT EXISTS k2_state (k TEXT PRIMARY KEY, v TEXT);
"""
TITLES = {"MR", "MRS", "MS", "MISS", "SMT", "SHRI", "SRI", "MASTER", "BABY", "KUMARI", "KU", "DR", "BO", "MST", "MOHD", "MD"}


def stamp():
    return dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def name_key(s):
    w = re.sub(r"[^A-Z ]", " ", ("%s" % (s or "")).upper().replace("B/O", "BO")).split()
    w = [x for x in w if x not in TITLES]
    return " ".join(w)


def fy_of(iso):
    if not iso:
        return None
    y, m = int(iso[:4]), int(iso[5:7])
    a = y if m >= 4 else y - 1
    return "%d-%02d" % (a, (a + 1) % 100)


def iso_any(v):
    """An xlsx cell -> YYYY-MM-DD: a serial number (Excel's day count) or a typed date, day first."""
    if v is None or v == "":
        return None
    s = ("%s" % v).strip()
    if re.fullmatch(r"\d{5}(\.\d+)?", s):
        n = int(float(s))
        if 30000 < n < 60000:
            return (dt.date(1899, 12, 30) + dt.timedelta(days=n)).isoformat()
        return None
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = map(int, m.groups())
    else:
        m = re.match(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})", s)
        if not m:
            return None
        d, mo, y = map(int, m.groups())
        y = y + 2000 if y < 100 else y
    try:
        return dt.date(y, mo, d).isoformat()
    except ValueError:
        return None


def num(v):
    try:
        return float(("%s" % v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def idnum(v):
    s = ("%s" % (v if v is not None else "")).strip()
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    return s.lstrip("0") or None if re.fullmatch(r"\d+", s) else (s or None)


# ---------------------------------------------------------------- a small xlsx reader (stdlib)
def xlsx_sheets(blob_or_path):
    """{sheet name: [[cell text, ...] per row]} -- shared, inline and plain values; rows in order, gaps kept."""
    z = zipfile.ZipFile(blob_or_path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        sx = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
        ss = [_unx("".join(re.findall(r"<t[^>]*>(.*?)</t>", m, re.S))) for m in re.findall(r"<si>(.*?)</si>", sx, re.S)]
    wb = z.read("xl/workbook.xml").decode("utf-8", "replace")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8", "replace")
    target = {}
    for tag in re.findall(r"<Relationship [^>]*>", rels):
        i, t = re.search(r'Id="([^"]+)"', tag), re.search(r'Target="([^"]+)"', tag)
        if i and t:
            target[i.group(1)] = t.group(1)
    out = {}
    for tag in re.findall(r"<sheet [^>]*>", wb):
        nm, rid = re.search(r'name="([^"]+)"', tag), re.search(r'r:id="([^"]+)"', tag)
        if not (nm and rid and rid.group(1) in target):
            continue
        t = target[rid.group(1)].lstrip("/")
        path = t if t.startswith("xl/") else "xl/" + t
        try:
            x = z.read(path).decode("utf-8", "replace")
        except KeyError:
            continue
        rows = []
        for rnum, body in re.findall(r'<row [^>]*?r="(\d+)"[^>]*>(.*?)</row>', x, re.S):
            cells = {}
            for attrs, inner in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", body, re.S):
                ref = re.search(r'r="([A-Z]+)\d+"', attrs)
                if not ref:
                    continue
                col = 0
                for ch in ref.group(1):
                    col = col * 26 + ord(ch) - 64
                typ = re.search(r'\bt="(\w+)"', attrs)
                v = re.search(r"<v>(.*?)</v>", inner or "", re.S)
                if typ and typ.group(1) == "s" and v:
                    k = int(v.group(1))
                    val = ss[k] if k < len(ss) else ""
                elif typ and typ.group(1) == "inlineStr":
                    val = _unx("".join(re.findall(r"<t[^>]*>(.*?)</t>", inner or "", re.S)))
                else:
                    val = _unx(v.group(1)) if v else ""
                cells[col] = val
            r = int(rnum)
            while len(rows) < r - 1:
                rows.append([])
            rows.append([cells.get(c, "") for c in range(1, (max(cells) if cells else 0) + 1)])
        out[_unx(nm.group(1))] = rows
    return out


def _unx(s):
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&")


def cell(row, i):
    return row[i].strip() if i < len(row) and isinstance(row[i], str) else ""


# ---------------------------------------------------------------- loads
def connect():
    c = sqlite3.connect(DB, timeout=60, isolation_level=None)
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(SCHEMA)
    return c


def markers():
    """[(zip name, path, kind, member xlsx names)] for the archive zips carrying WORKBOOK.txt or STATEMENTS.txt."""
    out = []
    for folder in (INCOMING, KEEP):
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            continue
        for n in names:
            if not re.fullmatch(r"(labpc|dthpc)_\d{8}_\d{4}\.zip", n) or any(o[0] == n for o in out):
                continue
            p = os.path.join(folder, n)
            try:
                with zipfile.ZipFile(p) as z:
                    nl = z.namelist()
            except (OSError, zipfile.BadZipFile):
                continue
            kind = "workbook" if "WORKBOOK.txt" in nl else "statements" if "STATEMENTS.txt" in nl else None
            if kind:
                out.append((n, p, kind, [m for m in nl if m.lower().endswith(".xlsx")]))
    return out


REG = re.compile(r"^(Ayushman|TPA)\s+(\d{4}-\d{2})$", re.I)


def load_workbook(c, zname, path, members):
    if c.execute("SELECT COUNT(*) FROM admissions WHERE source='excel'").fetchone()[0]:
        return 0, "not loaded: admissions already held (the server is the working copy)"
    n = 0
    at = stamp()
    with zipfile.ZipFile(path) as z:
        if len(members) != 1:
            return 0, "not loaded: %d workbooks in the zip, one expected" % len(members)
        import io
        sheets = xlsx_sheets(io.BytesIO(z.read(members[0])))
    c.execute("BEGIN IMMEDIATE")
    for sn, rows in sheets.items():
        m = REG.match(sn.strip())
        if not m:
            continue
        scheme, fy = m.group(1).lower(), m.group(2)
        for row in rows[1:]:
            sno = cell(row, 0)
            if not re.fullmatch(r"\d+(\.0+)?", sno):
                continue                                  # a patient-group heading row, or blank
            nm = cell(row, 2)
            c.execute("INSERT INTO admissions (fy, scheme, sheet, sno, month, name, name_key, doctor, doa, dod, ipd, uhid, amount,"
                      " paid_month, bill_dates, remarks, source, loaded_from, loaded_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (fy, scheme, sn, int(float(sno)), cell(row, 1), nm, name_key(nm), cell(row, 4), iso_any(cell(row, 5)),
                       iso_any(cell(row, 6)), idnum(cell(row, 7)), idnum(cell(row, 8)), num(cell(row, 9)), cell(row, 10) or None,
                       cell(row, 11) or None, cell(row, 12) or None, "excel", zname, at))
            aid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
            if cell(row, 10):
                c.execute("INSERT OR REPLACE INTO dth_payments VALUES (?,?,?,?)", (aid, cell(row, 10), num(cell(row, 9)), "excel"))
            n += 1
    c.execute("COMMIT")
    return n, "admissions %d" % n


def parse_statements(zname, path, members):
    """S1673 (D9 fix 5): every statement workbook read and parsed BEFORE lab.db's write lock is taken -> the rows to insert, in order."""
    out = []
    import io
    with zipfile.ZipFile(path) as z:
        for mem in members:
            fname = os.path.basename(mem)
            sheets = xlsx_sheets(io.BytesIO(z.read(mem)))
            for sn, rows in sheets.items():
                key = sn.strip().upper()
                if key not in ("CREDIT", "OTHERS", "PAID"):
                    continue
                for i, row in enumerate(rows[1:], 2):
                    d = iso_any(cell(row, 0))
                    if not d:
                        continue
                    if key == "CREDIT":
                        nm, sch, amt, rec, ipd, uhid, desc = cell(row, 1), cell(row, 2), num(cell(row, 3)), None, None, None, None
                    elif key == "OTHERS":
                        nm, sch, amt, rec, ipd, uhid, desc = cell(row, 1), None, num(cell(row, 2)), None, idnum(cell(row, 3)), idnum(cell(row, 4)), cell(row, 5) or None
                    else:
                        nm, sch, amt, rec, ipd, uhid, desc = None, None, num(cell(row, 1)), cell(row, 2) or None, None, None, None
                    if amt is None:
                        continue
                    sl = (sch or "").lower()
                    sch = "ayushman" if "ayush" in sl else "tpa" if "tpa" in sl else (sch or None)
                    out.append((zname, fname, key, i, d, nm, name_key(nm) if nm else None, sch, amt, rec, ipd, uhid, desc))
    return out


def load_statements(c, zname, path, members):
    rows = parse_statements(zname, path, members)              # S1673: parsed first; the lock holds only the inserts
    n = 0
    c.execute("BEGIN IMMEDIATE")
    for t in rows:
        c.execute("INSERT OR IGNORE INTO stmt_lines (zip, file, sheet, rown, date, name, name_key, scheme, amount, receipt,"
                  " ipd, uhid, description) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", t)
        n += c.execute("SELECT changes()").fetchone()[0]
    c.execute("COMMIT")
    return n, "statement lines %d" % n


def _has(c, t):
    return bool(c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone())


def join(c):
    """admission_bill rebuilt: IPD first, then name inside the dates (check), then statement lines in the gap."""
    c.execute("BEGIN IMMEDIATE")
    c.execute("DELETE FROM admission_bill")
    adm = c.execute("SELECT id, fy, ipd, name_key, doa, dod FROM admissions WHERE source='excel'").fetchall()
    taken = set()
    tests = {}
    if _has(c, "bill_tests"):
        for ref, codes in c.execute("SELECT refno, GROUP_CONCAT(code, ', ') FROM bill_tests GROUP BY source, refno"):
            tests[ref] = codes
    have_bills = _has(c, "bills")
    if have_bills:
        for aid, fy, ipd, nk, doa, dod in adm:
            if not ipd:
                continue
            for src, ref, d, net in c.execute("SELECT source, refno, bill_date, net FROM bills WHERE ipd_no=? AND fy=? AND cancelled=0",
                                              (ipd, fy)).fetchall():
                k = "%s:%s" % (src, ref)
                if k not in taken:
                    taken.add(k)
                    c.execute("INSERT INTO admission_bill VALUES (?,?,?,?,?,?,?)", (aid, "labmate", k, d, net, tests.get(ref), "ipd"))
    for aid, fy, ipd, nk, doa, dod in adm:
        if not (nk and doa):
            continue
        lo = (dt.date.fromisoformat(doa) - dt.timedelta(days=2)).isoformat()
        hi = (dt.date.fromisoformat(dod or doa) + dt.timedelta(days=3)).isoformat()
        if have_bills and not c.execute("SELECT 1 FROM admission_bill WHERE admission_id=? AND match='ipd'", (aid,)).fetchone():
            for src, ref, d, net, bname in c.execute("SELECT source, refno, bill_date, net, name FROM bills WHERE bill_date BETWEEN ? AND ?"
                                                     " AND cancelled=0 AND UPPER(COALESCE(company,'')) LIKE 'DTH%'", (lo, hi)).fetchall():
                k = "%s:%s" % (src, ref)
                if k not in taken and name_key(bname) == nk:
                    taken.add(k)
                    c.execute("INSERT INTO admission_bill VALUES (?,?,?,?,?,?,?)", (aid, "labmate", k, d, net, tests.get(ref), "name"))
        for sid, d, amt, sheet in c.execute("SELECT id, date, amount, sheet FROM stmt_lines WHERE name_key=? AND date BETWEEN ? AND ?"
                                            " AND date BETWEEN ? AND ?", (nk, lo, hi, GAP[0], GAP[1])).fetchall():
            k = "stmt:%d" % sid
            if k not in taken:
                taken.add(k)
                c.execute("INSERT INTO admission_bill VALUES (?,?,?,?,?,?,?)", (aid, "statement", k, d, amt, sheet, "statement"))
    c.execute("INSERT OR REPLACE INTO k2_state VALUES ('joined', ?)", (stamp(),))
    c.execute("COMMIT")


def fingerprint(c):
    parts = [c.execute("SELECT COUNT(*), COALESCE(MAX(rowid),0) FROM admissions").fetchone(),
             c.execute("SELECT COUNT(*) FROM stmt_lines").fetchone()]
    if _has(c, "bills"):
        parts.append(c.execute("SELECT COUNT(*), COALESCE(SUM(LENGTH(COALESCE(ipd_no,''))),0), MAX(asof) FROM bills").fetchone())
    return json.dumps(parts)


def run_pass():
    if os.path.exists(OFF):
        print("%s %s: switched off" % (stamp(), KIT))
        return 0
    lk = open(os.path.join(LAB_HOME, ".reader.lock"), "a")
    try:
        fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)    # one pass at a time with the reader; busy -> the next pass
    except OSError:
        print("%s %s: the reader is running -- next pass" % (stamp(), KIT))
        return 0
    c = connect()
    for zname, path, kind, members in markers():
        if c.execute("SELECT 1 FROM k2_loads WHERE zip=?", (zname,)).fetchone():
            continue
        try:
            n, note = (load_workbook if kind == "workbook" else load_statements)(c, zname, path, members)
        except Exception as ex:                                        # noqa: BLE001
            try:
                c.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            n, note = 0, "ERROR %s: %s" % (ex.__class__.__name__, str(ex)[:150])
        c.execute("INSERT OR REPLACE INTO k2_loads VALUES (?,?,?,?,?)", (zname, kind, n, stamp(), note))
        print("%s %s: %s %s -- %s" % (stamp(), KIT, kind, zname, note))
    fp = fingerprint(c)
    if (c.execute("SELECT v FROM k2_state WHERE k='fp'").fetchone() or [None])[0] != fp:
        join(c)
        c.execute("INSERT OR REPLACE INTO k2_state VALUES ('fp', ?)", (fp,))
        print("%s %s: joined -- %s" % (stamp(), KIT, summary(c)))
    c.close()
    return 0


def summary(c):
    a = c.execute("SELECT COUNT(*) FROM admissions WHERE source='excel'").fetchone()[0]
    m = dict(c.execute("SELECT match, COUNT(*) FROM admission_bill GROUP BY match").fetchall())
    withv = c.execute("SELECT COUNT(DISTINCT admission_id) FROM admission_bill").fetchone()[0]
    return "admissions %d . with visits %d . visits by IPD %d . by name (check) %d . from statements %d" % (
        a, withv, m.get("ipd", 0), m.get("name", 0), m.get("statement", 0))


def report():
    c = connect()
    out = ["%s report %s" % (KIT, stamp())]
    out.append("loads: " + " . ".join("%s %s %s" % r for r in c.execute("SELECT kind, zip, note FROM k2_loads ORDER BY zip")))
    out.append(summary(c))
    out.append("admissions per FY/scheme (with visits): " + " . ".join("%s %s %d (%d)" % r for r in c.execute(
        "SELECT a.fy, a.scheme, COUNT(DISTINCT a.id), COUNT(DISTINCT b.admission_id) FROM admissions a LEFT JOIN admission_bill b ON b.admission_id=a.id"
        " WHERE a.source='excel' GROUP BY a.fy, a.scheme ORDER BY a.fy, a.scheme")))
    out.append("statement lines per sheet: " + " . ".join("%s %d" % r for r in c.execute("SELECT sheet, COUNT(*) FROM stmt_lines GROUP BY sheet")))
    if _has(c, "admissions_labmate"):
        lm = c.execute("SELECT COUNT(*) FROM admissions_labmate l WHERE l.class IN ('ayushman','tpa') AND NOT EXISTS (SELECT 1 FROM admissions a"
                       " WHERE a.source='excel' AND a.ipd=l.ipd_no AND a.fy=l.fy)").fetchone()[0]
        out.append("Labmate IPDs (Ayushman/TPA) with no workbook admission: %d" % lm)
    out.append("workbook admissions with no visit found: %d" % c.execute(
        "SELECT COUNT(*) FROM admissions a WHERE a.source='excel' AND NOT EXISTS (SELECT 1 FROM admission_bill b WHERE b.admission_id=a.id)").fetchone()[0])
    c.close()
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["pass"]:
        sys.exit(run_pass())
    if a[:1] == ["report"]:
        sys.exit(report())
    print(__doc__)
    sys.exit(2)
