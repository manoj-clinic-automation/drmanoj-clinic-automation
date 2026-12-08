#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_masters.py -- kit S1201_LAB_MASTERS (NK Pathology, session 662, 08-Dec-2026). NK PATHOLOGY'S FILE.

THE OWNER, 21:17 + 21:36 08-Dec-2026, on mock-up v2 YZL5vc8bP1K15BTm2Gbmut: "consolidate it, correct it one place" --
"Ok build please". K5 of S658_NK_BUILD_PLAN_FINAL.

Reads Labmate's MASTER tables -- the test master TEST, PanelRates and any other table whose name says test / rate /
panel / package / profile / group / department -- whole, from the newest Labmate copy the lab PC sent
(/root/labdata/incoming/labpc_YYYYMMDD_HHMM.zip, lab.mdb inside), and keeps them in /root/labdata/lab.db:

  lm_master       (tbl, i, row)   every row of every master table read, as JSON -- replaced whole on each load
  lm_master_meta  (k, v)          which copy, its as-of time, each table's row count and column names, what was refused

A table with a column that looks like a patient field (patient, mobile, phone, address, refno, UHID, IPD, date of
birth ...) is REFUSED -- only its heading is kept. No patient table is ever parsed: bills and results are lab_reader's.
The page /finance/lab/masters (lab_masters_page.py) reads these rows; nothing else does.

  /root/labdata/rvenv/bin/python3 lab_masters.py load      read the newest copy now (cron # S1201_LAB_MASTERS, every 6 h)
  /root/labdata/rvenv/bin/python3 lab_masters.py report    print what is held: tables, counts, column names (no values)

Switch: /root/labdata/_off/MASTERS_OFF. Prints counts and headings only.
"""
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import zipfile

KIT = "S1201_LAB_MASTERS"
LAB_HOME = os.environ.get("LAB_HOME", "/root/labdata")
INCOMING = os.path.join(LAB_HOME, "incoming")
DB = os.environ.get("LAB_DB", os.path.join(LAB_HOME, "lab.db"))
WORK = os.path.join(LAB_HOME, "_work")
OFF = os.path.join(LAB_HOME, "_off", "MASTERS_OFF")
LOCKF = os.path.join(LAB_HOME, ".masters.lock")
NAME_RE = re.compile(r"^labpc_(\d{8})_(\d{4})\.zip$")
WANT_RE = re.compile(r"test|rate|panel|pack|profile|group|dept|depart|outsour|sample|unit", re.I)
NEVER_RE = re.compile(r"^(patient|resultvalue|receipt|bill|msys|captdata|temp|cash|ledger|doctor|company|collect)", re.I)
# a test master may carry Sex / Age for its normal ranges -- those are not a person; these are
PATIENT_COL = re.compile(r"(patient|pname|p_name|mobile|phone|address|refno|ref_no|dob|aadha|email|uhid|ipd|oth_?ref)",
                         re.I)
MAX_ROWS = 20000
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SCHEMA = """
CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));
CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);
"""


def now():
    return dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def newest_copy(folder=None):
    """The newest lab PC copy by the time in its name (labpc_YYYYMMDD_HHMM.zip), or None."""
    folder = folder or INCOMING
    best = None
    try:
        names = os.listdir(folder)
    except OSError:
        return None
    for n in names:
        m = NAME_RE.match(n)
        if m and (best is None or m.group(1) + m.group(2) > best[0]):
            best = (m.group(1) + m.group(2), n)
    return os.path.join(folder, best[1]) if best else None


def _read_mdb(path, want):
    """lab_reader's own reader (access_parser, memo-safe) -- the same bytes lab_reader trusts."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import lab_reader                                                    # noqa: E402
    return lab_reader.read_mdb(path, want)


def pick_tables(names):
    return [t for t in names if WANT_RE.search(t) and not NEVER_RE.search(t)]


def connect(path=None):
    c = sqlite3.connect(path or DB, timeout=60)
    c.execute("PRAGMA busy_timeout=60000")
    c.executescript(SCHEMA)
    return c


def load(copy=None, db=None, reader=None):
    """Read the masters of one copy into lab.db. Returns a summary dict. reader(path, want) is replaced by the walk."""
    reader = reader or _read_mdb
    copy = copy or newest_copy()
    if not copy:
        return {"ok": False, "why": "no lab PC copy in %s" % INCOMING}
    os.makedirs(WORK, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="m_", dir=WORK)
    try:
        with zipfile.ZipFile(copy) as zf:
            mem = [m for m in zf.namelist() if os.path.basename(m).lower() == "lab.mdb"]
            if not mem:
                return {"ok": False, "why": "no lab.mdb in %s" % os.path.basename(copy)}
            dest = os.path.join(tmp, "lab.mdb")
            with zf.open(mem[0]) as a, open(dest, "wb") as b:
                shutil.copyfileobj(a, b, 1 << 20)
            info = zf.getinfo(mem[0]).date_time
        asof = "%04d-%02d-%02d %02d:%02d:%02d" % info
        names = list((reader(dest, ()).get("__schema__") or {}).keys())
        want = pick_tables(names)
        data = reader(dest, tuple(want)) if want else {}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    lower = {k.lower(): k for k in data if k != "__schema__"}
    tables, refused, rows = {}, {}, []
    for t in want:
        k = lower.get(t.lower())
        if k is None:
            refused[t] = "not read"
            continue
        cols = list(data[k].keys())
        bad = [x for x in cols if PATIENT_COL.search(str(x))]
        n = max((len(v) for v in data[k].values()), default=0)
        if bad:
            refused[t] = "patient-like column(s): %s" % ", ".join(bad[:4])
            continue
        if n > MAX_ROWS:
            refused[t] = "%d rows (more than %d)" % (n, MAX_ROWS)
            continue
        tables[t] = {"rows": n, "columns": cols}
        for i in range(n):
            r = {str(x): (None if i >= len(data[k][x]) or data[k][x][i] is None else "%s" % data[k][x][i]) for x in cols}
            rows.append((t, i, json.dumps(r, sort_keys=True, ensure_ascii=False)))
    c = connect(db)
    try:
        c.execute("BEGIN IMMEDIATE")
        c.execute("DELETE FROM lm_master")
        c.executemany("INSERT INTO lm_master VALUES (?,?,?)", rows)
        meta = {"copy": os.path.basename(copy), "asof": asof, "loaded_at": now(), "kit": KIT,
                "tables": json.dumps(tables, sort_keys=True), "refused": json.dumps(refused, sort_keys=True),
                "all_tables": json.dumps(sorted(names))}
        c.execute("DELETE FROM lm_master_meta")
        c.executemany("INSERT INTO lm_master_meta VALUES (?,?)", sorted(meta.items()))
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK")
        raise
    finally:
        c.close()
    return {"ok": True, "copy": os.path.basename(copy), "asof": asof, "tables": tables, "refused": refused}


def report(db=None):
    c = connect(db)
    try:
        meta = dict(c.execute("SELECT k, v FROM lm_master_meta"))
        if not meta:
            print("lab_masters: nothing loaded yet")
            return 1
        print("lab_masters: copy %s (as of %s), loaded %s" % (meta.get("copy"), meta.get("asof"), meta.get("loaded_at")))
        for t, v in sorted(json.loads(meta.get("tables") or "{}").items()):
            print("  TABLE %-28s rows %6d | %s" % (t, v["rows"], ", ".join(v["columns"])))
        for t, why in sorted(json.loads(meta.get("refused") or "{}").items()):
            print("  REFUSED %-26s %s" % (t, why))
        return 0
    finally:
        c.close()


def main(argv):
    if len(argv) > 1 and argv[1] == "report":
        return report()
    if len(argv) > 1 and argv[1] == "load":
        if os.path.exists(OFF):
            print("%s lab_masters: OFF (%s)" % (now(), OFF))
            return 0
        lk = open(LOCKF, "a")
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("%s lab_masters: another load is running" % now())
            return 0
        try:
            r = load()
        finally:
            lk.close()
        if not r["ok"]:
            print("%s lab_masters: NOT loaded -- %s" % (now(), r["why"]))
            return 1
        print("%s lab_masters: %s (as of %s): %s%s" % (
            now(), r["copy"], r["asof"], " . ".join("%s %d" % (t, v["rows"]) for t, v in sorted(r["tables"].items())),
            ("; refused " + ", ".join(sorted(r["refused"]))) if r["refused"] else ""))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
