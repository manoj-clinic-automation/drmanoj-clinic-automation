#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
marg_take.py  --  S240 (D467 Phase 2a).  THE ONE DOOR: "take these bytes."

WHY THIS FILE EXISTS
    A Marg export can reach this box four ways -- pushed by the medical PC, collected from Google
    Drive, sent on by Dr Manoj's PC, or handed over by a person through a browser when every
    automatic path is down.  If each way had its own code, they would drift, and the same export
    arriving twice would be counted twice.  So every way calls THIS function and nothing else.

WHAT IT GUARANTEES
    1. DE-DUPLICATED BY THE BYTES THEMSELVES.  The md5 of the content is the key.  The same export
       may arrive by all four routes, any number of times: it is taken once and answers ALREADY
       after that.  This is the property that makes it safe to run every route at the same time.
    2. THE SAME VERDICTS AS THE PC.  It calls the same vendored router (marg_router.py) with the
       same signatures, through marg_ingest, which is already live on this box.  One copy of the
       judgement, not two.
    3. NO RAW EXPORT WITH A PATIENT NUMBER AT REST (S186).  A sale report is read into PHI-free
       item lines and the file is deleted in the same call.  Stock, purchase and item files
       carry none and are kept.
       S336 (D567 item 3, Book s11.4 3d): a REFUSED or UNKNOWN file is no longer deleted on sight.
       It stays in the router's own quarantine (archive/_REFUSED, archive/_UNKNOWN, beside the .txt
       the router writes) ONLY when phi_scan.clean() finds no person's detail in it -- no mobile-shaped
       number in any cell, no sale-family word in its preamble, not a PDF, readable and non-empty.
       Otherwise it is deleted exactly as before, and the sidecar says so.  A kept file is re-judged
       by marg_rescan_vps.py whenever signatures.json changes, and rescued through THIS door.
    4. THE CAPTURE MOMENT IS KEPT.  Our stock rules turn on WHEN a report was taken, not when it
       arrived.  If the name carries the stamp (the archive's `__YYYYmmdd-HHMMSS__`, or the
       medical PC's `MEDICAL__<stamp>__...`) that is used; only otherwise is it "now".
    5. IT REFUSES BEFORE IT TRUSTS.  Empty, oversized, wrong extension, or bytes that are not
       really a spreadsheet or a PDF: refused, with a reason a person can read.
    6. IT NEVER RUNS BESIDE ITSELF.  It holds the same lock the five-minute collector uses, so a
       browser upload and a scheduled run can never write the archive index at the same moment.

    It creates no schedule, sends nothing and changes no screen.
"""
import datetime as dt
import errno
import hashlib
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import marg_ingest as MI                                        # noqa: E402  (stdlib-only at import)

MAX_BYTES = 25 * 1024 * 1024          # a Marg export is tens of KB; 25 MB is already absurd
LOCK_PATH = "/tmp/marg_ingest.lock"   # the SAME lock the cron uses -- see guarantee 6
LOCK_WAIT_S = 25
BAD_CHARS = re.compile(r"[^A-Za-z0-9._-]+")
EXT_MAGIC = {".xls":  (b"\xd0\xcf\x11\xe0", b"PK\x03\x04"),     # Marg emits both under .xls
             ".xlsx": (b"PK\x03\x04",),
             ".pdf":  (b"%PDF",)}
SOURCES = ("manual", "push", "drive", "pc", "test", "rescan")   # S336: rescan = a rescued quarantine file re-taken


# ------------------------------------------------------------------ helpers
def safe_name(name):
    """A file name that cannot escape a folder or carry a surprise. Never empty."""
    base = str(name or "").replace("\\", "/").split("/")[-1].strip()
    stem, ext = os.path.splitext(base)
    ext = ext.lower()
    stem = BAD_CHARS.sub("_", stem)[:120].strip("._-") or "upload"
    return stem + ext


def _connect(db):
    con = MI._connect(db)                      # creates mi_file / mi_sale_line / mi_run if absent
    try:
        con.execute("ALTER TABLE mi_file ADD COLUMN source TEXT NOT NULL DEFAULT ''")
        con.commit()
    except sqlite3.OperationalError:
        pass                                   # already there
    return con


class _Lock(object):
    """flock, with a bounded wait. A door that blocks for ever is a door that is down."""

    def __init__(self, path=LOCK_PATH, wait=None):
        # read LOCK_WAIT_S at call time, not at class-definition time: a default bound once
        # cannot be changed by a test, and a knob that cannot be exercised is not a knob.
        self.path = path
        self.wait = LOCK_WAIT_S if wait is None else wait
        self.fh = None

    def __enter__(self):
        import fcntl
        self.fh = open(self.path, "a+")
        deadline = time.time() + self.wait
        while True:
            try:
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except (IOError, OSError) as e:
                if e.errno not in (errno.EAGAIN, errno.EACCES):
                    raise
                if time.time() >= deadline:
                    self.fh.close()
                    self.fh = None
                    raise RuntimeError("busy")
                time.sleep(0.5)

    def __exit__(self, *a):
        if self.fh is not None:
            import fcntl
            try:
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
            finally:
                self.fh.close()
                self.fh = None
        return False


def _blank(name, source):
    return dict(status="REFUSED", md5="", name=name, source=source, type="", variant="",
                verdict="", reason="", lines=0, kept=0, stamp="", server_name="",
                date_from="", date_to="", when="")


def _quarantine_clean(dest):
    """S336: may a refused / unknown file rest in the router's quarantine?  phi_scan decides; any
    failure to decide is a no.  The sidecar the router wrote beside it records the answer."""
    try:
        import phi_scan                                          # noqa: PLC0415
        ok, why = phi_scan.clean(dest)
    except Exception as e:                                       # noqa: BLE001
        ok, why = False, "phi_scan could not run: %s" % str(e)[:80]
    _sidecar_note(dest, "kept: %s -- %s" % ("yes" if ok else "no",
                                            "no person's detail found (S336); re-judged by marg_rescan_vps.py when signatures.json changes"
                                            if ok else why))
    return ok


def _sidecar_note(dest, line):
    """Append one line to the router's .txt beside a quarantined file; never raises."""
    try:
        p = os.path.splitext(dest)[0] + ".txt"
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(line.rstrip("\n") + "\n")
    except OSError:
        pass


def _rename_verify(con, path, md5, stamp=""):
    """S404 (D620, F-529 -- never assume a rename happened): a VERIFIED closing-stock export has just been
    taken. Read its item names with the spine's certified reader and let the rename memory (item_alias,
    beside finance_app) mark every ticked rename the export now carries -- or count one more export that
    does not (an export captured before the tick counts for nothing). Fail-soft: the door never refuses
    a file because of this."""
    fin = os.path.join(os.path.dirname(HERE), "finance")
    try:
        for p in (fin, os.path.join(fin, "spine")):
            if p not in sys.path:
                sys.path.insert(0, p)
        import item_alias                                        # noqa: PLC0415
        import marg_read                                         # noqa: PLC0415
        fam, R, _m = marg_read.read_file(path)
        if fam != "STOCK_CLOSING" or R is None:
            return
        names = [i["name"] for i in (R.data.get("items") or []) if i.get("name")]
        as_on = R.data.get("as_on") or ""
        import reports_watch                                     # noqa: PLC0415 -- beside item_alias (S524, F-847)
        _short = reports_watch.closing_short(con, as_on, len(names))   # None when full, or when no reference closing exists (a fresh box)
        if _short:                                               # S524 (F-847): a SHORT closing is never a verdict on a rename
            print("marg_take: rename verification skipped: short closing %s (%d items)" % (as_on, len(names)), file=sys.stderr)
            return
        cap = None
        if re.match(r"^\d{8}-\d{6}$", stamp or ""):
            cap = "%s-%s-%sT%s:%s:%s" % (stamp[0:4], stamp[4:6], stamp[6:8], stamp[9:11], stamp[11:13], stamp[13:15])
        if names and as_on:
            item_alias.verify_closing(con, names, as_on, md5, "marg_take", captured=cap)
            con.commit()
    except Exception as e:                                       # noqa: BLE001
        print("marg_take: rename verification skipped (%s)" % str(e)[:120], file=sys.stderr)


def _order_sheet(db, path, md5, name, source, stamp):
    """S454 (D666): a VERIFIED pending-orders sheet has just been taken -- the order screen's loader (finance/order_sheet.py) reads it
    at once, on its own connection (every page read is the fallback). Fail-soft: the door never refuses a file because of this."""
    fin = os.path.join(os.path.dirname(HERE), "finance")
    try:
        if fin not in sys.path:
            sys.path.insert(0, fin)
        import order_sheet                                       # noqa: PLC0415
        c2 = sqlite3.connect(db, timeout=30)
        c2.row_factory = sqlite3.Row
        try:
            order_sheet.load_file(c2, path, md5, name, source, stamp)
        finally:
            c2.close()
    except Exception as e:                                       # noqa: BLE001
        print("marg_take: the order sheet was not loaded now (%s) -- the page loads it" % str(e)[:120], file=sys.stderr)


def _s480_empty_day(path):
    """S480 (D675 a, F-729): the ISO day of a VERIFIED sale report that carries no bill -- a no-sale day -- else ''. The day is the
    title's (an empty day prints no date row); the reader (marg_report.read_report) says so with empty=True."""
    try:
        import marg_report as MR                                 # noqa: PLC0415
        rep = MR.read_report(path)
        if rep.get("ok") and rep.get("empty") and rep.get("days"):
            return rep["days"][0].get("date") or ""
    except Exception:                                            # noqa: BLE001
        pass
    return ""


# ---- S482_BILL_CHAIN begin (05-Oct-2026, D675 b): the chain of Marg's bill numbers says what is missing ---------------------------------
# The owner, 05-Oct: the continuity of Marg's bill numbers decides what export is missing -- never the calendar. ANY gap, even one or
# two numbers, is shown with its dates and the exact numbers and must be re-exported by someone; it is NEVER presumed a cancelled bill.
# Sale bills carry A + digits, credit notes CN + digits (mi_sale_line.bill_no, as Marg prints them); each series runs in one unbroken
# sequence across every day, open or closed. An EMPTY day (mi_file: SALE_BILLWISE, VERIFIED, lines 0, reason 'EMPTY ...') carries no
# number and is transparent: the chain runs from the numbered day before it to the numbered day after it, and a gap across it names all
# three dates (the empty day may have been a false empty). This block SHOWS: nothing is computed over a gap and nothing is blocked here.
CHAIN_FROM_DAY = "2026-08-17"       # the chain starts the day the daily feed began: mi_sale_line holds one test day in June and then
                                    # nothing until 17-Aug -- a whole-table chain would show a June -> August gap for ever
CHAIN_WIDTH = {"A": 6, "CN": 5}     # the digits Marg prints in each series, used only where no bill of the series is at hand
CHAIN_RUN = 3                       # this many missing numbers in a row, or more, are written as one run: FIRST..LAST
_CHAIN_NO = re.compile(r"^([A-Z]{1,3})(\d+)$")
_CHAIN_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CHAIN_DDL = ("CREATE TABLE IF NOT EXISTS mi_bill_chain ("
             " series TEXT NOT NULL,"                   # A (sale bills) | CN (credit notes) -- the letters of the bill number
             " day TEXT NOT NULL,"                      # ISO
             " first_no INTEGER, last_no INTEGER,"      # NULL on an EMPTY day
             " n_bills INTEGER NOT NULL DEFAULT 0,"
             " gap_before TEXT NOT NULL DEFAULT '',"    # the numbers missing between the numbered day before and this day's first, as
                                                        # Marg prints them, comma-separated (a run of CHAIN_RUN or more: FIRST..LAST)
             " gap_inside TEXT NOT NULL DEFAULT '',"    # the same format: numbers skipped within this day
             " empty INTEGER NOT NULL DEFAULT 0,"       # 1 = an EMPTY day's row: no numbers
             " source_md5 TEXT NOT NULL DEFAULT '',"
             " computed_at TEXT NOT NULL,"
             " PRIMARY KEY (series, day))")


def _chain_print(series, n, width):
    return "%s%0*d" % (series, int(width or 0), int(n))


def _chain_words(series, nos, width):
    """Missing numbers as the column holds them: 'A003478,A003480' ; a run of CHAIN_RUN or more as 'A003481..A003499'."""
    out, i, nos = [], 0, sorted(nos)
    while i < len(nos):
        j = i
        while j + 1 < len(nos) and nos[j + 1] == nos[j] + 1:
            j += 1
        if j - i + 1 >= CHAIN_RUN:
            out.append("%s..%s" % (_chain_print(series, nos[i], width), _chain_print(series, nos[j], width)))
        else:
            out.extend(_chain_print(series, n, width) for n in nos[i:j + 1])
        i = j + 1
    return ",".join(out)


def _chain_count(words):
    """How many numbers a gap column names (a run FIRST..LAST counts every number in it)."""
    n = 0
    for w in [x for x in (words or "").split(",") if x]:
        if ".." in w:
            a, b = w.split("..", 1)
            ma, mb = _CHAIN_NO.match(a), _CHAIN_NO.match(b)
            n += (int(mb.group(2)) - int(ma.group(2)) + 1) if (ma and mb) else 1
        else:
            n += 1
    return n


def rebuild_chain(con, from_day=None):
    """Rewrite mi_bill_chain from `from_day` (default CHAIN_FROM_DAY) on: one row per series per day, from every distinct
    (bill_date, bill_no) of mi_sale_line -- a re-exported day counts once; a credit note is the CN series by its letters, not by the
    is_return flag -- and one row per series, empty = 1, for every EMPTY day of mi_file. A number is MISSING only when no day of the
    series carries it; it is written on the first day that carries a higher number: before that day's first number -> gap_before
    (between the numbered day before and this one), after it -> gap_inside. The first numbered day has no gap_before: the chain
    starts there. Returns the number of rows written. Commits."""
    from_day = from_day or CHAIN_FROM_DAY
    con.execute(CHAIN_DDL)
    days, width = {}, {}
    for day, bill in con.execute("SELECT DISTINCT bill_date, bill_no FROM mi_sale_line WHERE bill_date >= ?", (from_day,)):
        m = _CHAIN_NO.match(str(bill or "").strip().upper())
        if not m or not _CHAIN_DAY.match(str(day or "")):
            continue
        s = m.group(1)
        days.setdefault(s, {}).setdefault(day, set()).add(int(m.group(2)))
        width[s] = max(width.get(s, 0), len(m.group(2)))
    src = {}
    for day, md5 in con.execute("SELECT l.bill_date, l.md5 FROM (SELECT DISTINCT bill_date, md5 FROM mi_sale_line WHERE bill_date >= ?) l "
                                "LEFT JOIN mi_file f ON f.md5 = l.md5 ORDER BY l.bill_date, COALESCE(f.received_at, ''), l.md5", (from_day,)):
        src[day] = md5 or ""                                    # the newest export that carries the day
    empties = {}
    for day, md5 in con.execute("SELECT substr(date_from, 1, 10), md5 FROM mi_file WHERE type = 'SALE_BILLWISE' AND verdict = 'VERIFIED' "
                                "AND lines = 0 AND reason LIKE 'EMPTY%' AND substr(date_from, 1, 10) >= ? ORDER BY received_at", (from_day,)):
        if _CHAIN_DAY.match(str(day or "")):
            empties[day] = md5 or ""
    now = MI.now_ist().isoformat()
    rows = []
    for s in sorted(set(days) | (set(CHAIN_WIDTH) if empties else set())):
        per = days.get(s, {})
        allnos = set().union(*per.values()) if per else set()
        w = width.get(s) or CHAIN_WIDTH.get(s, 0)
        hi = None                                               # the highest number any earlier day of the series carried
        for day in sorted(set(per) | set(empties)):
            nos = per.get(day)
            if not nos:
                rows.append((s, day, None, None, 0, "", "", 1, empties[day], now))
                continue
            first, last = min(nos), max(nos)
            fresh = [n for n in nos if hi is None or n > hi]    # this day's numbers beyond everything seen before it
            before, inside = [], []
            if fresh:
                f0 = min(fresh)
                if hi is not None:
                    before = [n for n in range(hi + 1, f0) if n not in allnos]
                inside = [n for n in range(f0 + 1, last) if n not in allnos]
            rows.append((s, day, first, last, len(nos), _chain_words(s, before, w), _chain_words(s, inside, w), 0, src.get(day, ""), now))
            hi = last if hi is None else max(hi, last)
    con.execute("DELETE FROM mi_bill_chain WHERE day >= ?", (from_day,))
    con.executemany("INSERT OR REPLACE INTO mi_bill_chain (series, day, first_no, last_no, n_bills, gap_before, gap_inside, empty, "
                    "source_md5, computed_at) VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
    con.commit()
    return len(rows)


def chain_state(con):
    """A PURE READ of mi_bill_chain -> {built, complete, gaps: [{series, between: [day_before, day_after], via_empty: [days],
    missing: ['A003478', ...], n}], last: {series: [day, number as Marg prints it]}}. A gap inside one day has between = [day, day].
    `missing` holds the column's own words (a long run is one word, FIRST..LAST); `n` counts every number. A chain never built
    (no table) is not known complete: built False, complete False, no gaps."""
    out = dict(built=False, complete=False, gaps=[], last={})
    try:
        rows = con.execute("SELECT series, day, first_no, last_no, gap_before, gap_inside, empty FROM mi_bill_chain "
                           "ORDER BY series, day").fetchall()
    except sqlite3.OperationalError:
        return out
    out["built"] = True
    prev, via, top = {}, {}, {}
    for r in rows:
        s, day, first, last, gb, gi, empty = r[0], r[1], r[2], r[3], r[4] or "", r[5] or "", r[6]
        if empty or first is None:
            via.setdefault(s, []).append(day)
            continue
        if gb:
            out["gaps"].append(dict(series=s, between=[prev.get(s) or day, day], via_empty=list(via.get(s) or []),
                                    missing=[x for x in gb.split(",") if x], n=_chain_count(gb)))
        if gi:
            out["gaps"].append(dict(series=s, between=[day, day], via_empty=[], missing=[x for x in gi.split(",") if x], n=_chain_count(gi)))
        prev[s], via[s] = day, []
        if s not in top or int(last) >= top[s][1]:
            top[s] = (day, int(last))
    for s, (day, last) in top.items():
        w = 0
        try:
            w = con.execute("SELECT MAX(length(bill_no)) FROM mi_sale_line WHERE bill_date = ? AND bill_no GLOB ?",
                            (day, s + "[0-9]*")).fetchone()[0] or 0
        except sqlite3.OperationalError:
            w = 0
        out["last"][s] = [day, _chain_print(s, last, (w - len(s)) if w else CHAIN_WIDTH.get(s, 0))]
    out["gaps"].sort(key=lambda g: (g["between"][1], g["between"][0], g["series"]))
    out["complete"] = not out["gaps"]
    return out


def _s482_chain(con):
    """After a sale report or an EMPTY day lands. Fail-soft: the door never refuses a file because the chain could not be rewritten;
    the next sale report rewrites it whole."""
    try:
        return rebuild_chain(con)
    except Exception as e:                                       # noqa: BLE001
        print("marg_take: the bill chain was not rebuilt now (%s) -- the next sale report rebuilds it" % str(e)[:120], file=sys.stderr)
        try:
            con.rollback()
        except Exception:                                        # noqa: BLE001
            pass
        return None
# ---- S482_BILL_CHAIN end ---------------------------------------------------------------------------------------------------------------


# ------------------------------------------------------------------ the door
def _s837_register(con, md5, path):
    """S837: Marg's Stock Register for one item -> mi_register / mi_register_line, name-free (marg_register.py). Never raises -> entries read."""
    try:
        import marg_register                                  # noqa: PLC0415
        n, _note = marg_register.store_path(con, md5, path, MI.now_ist().isoformat(), MI._readers().open_sheet)
        return n
    except Exception:                                         # noqa: BLE001
        return 0


def _s963_vouchers(con, md5, path, stamp=""):
    """S963 (D1084): Marg's stock vouchers -> mi_voucher_file / mi_voucher / mi_voucher_line, name-free (marg_vouchers.py).
    Never raises -> (lines read, note); a note starting "not read: " means no file of it is kept either."""
    try:
        import marg_vouchers                                  # noqa: PLC0415
        return marg_vouchers.store_path(con, md5, path, MI.now_ist().isoformat(), MI._readers().open_sheet, stamp)
    except Exception as e:                                    # noqa: BLE001
        return 0, "failed: %s" % str(e)[:100]


def _s1756_book(con, md5, path, stamp=""):
    """S1756 (D1775): Darpan's evening report, Marg's CONSOLIDATED SALES BOOK -> mi_sale_book / mi_sale_book_line, name-free
    (marg_sale_book.py). Never raises -> (lines read, note)."""
    try:
        import marg_sale_book                                 # noqa: PLC0415
        return marg_sale_book.store_path(con, md5, path, MI.now_ist().isoformat(), MI._readers().open_sheet, stamp)
    except Exception as e:                                    # noqa: BLE001
        return 0, "not read: %s" % str(e)[:100]


def take(raw, name="", source="manual", db=None, archive=None):
    """Take one Marg export. Returns a dict; never raises for bad input.

    status:  TAKEN      -- new bytes, classified, recorded
             ALREADY    -- these exact bytes are already held (what was decided then is returned)
             REFUSED    -- not taken, with a reason
             BUSY       -- the archive was locked by the collector; send it again shortly
    """
    source = source if source in SOURCES else "manual"
    sname = safe_name(name)
    res = _blank(sname, source)
    if not isinstance(raw, (bytes, bytearray)) or len(raw) == 0:
        res["reason"] = "the file is empty"
        return res
    raw = bytes(raw)
    if len(raw) > MAX_BYTES:
        res["reason"] = "too big (%.1f MB); a Marg export is a few hundred KB" % (len(raw) / 1048576.0)
        return res
    ext = os.path.splitext(sname)[1].lower()
    if ext not in EXT_MAGIC:
        res["reason"] = "%s is not a Marg export (.xls, .xlsx or .pdf)" % (ext or "a file with no extension")
        return res
    if not raw.startswith(EXT_MAGIC[ext]):
        res["reason"] = "the bytes are not really a %s file" % ext
        return res

    md5 = MI.md5_bytes(raw)
    res["md5"] = md5
    db = db or MI.DB_DEFAULT
    archive = archive or MI.ARCHIVE
    con = _connect(db)
    try:
        row = con.execute("SELECT type, variant, verdict, reason, stamp, server_name, lines, kept, "
                          "date_from, date_to, received_at, source FROM mi_file WHERE md5=?",
                          (md5,)).fetchone()
        if row:
            res.update(status="ALREADY", type=row[0], variant=row[1], verdict=row[2], reason=row[3],
                       stamp=row[4], server_name=row[5], lines=row[6], kept=row[7],
                       date_from=row[8], date_to=row[9], when=row[10], source=row[11] or "")
            return res

        stamp = MI.stamp_of(sname, "") or MI.now_ist().strftime("%Y%m%d-%H%M%S")
        res["stamp"] = stamp
        try:
            lock = _Lock().__enter__()
        except RuntimeError:
            res.update(status="BUSY", reason="the archive is busy with the five-minute collection; "
                                             "send it again in a minute")
            return res
        tmpdir = tempfile.mkdtemp(prefix="take_", dir=MI.WORK if os.path.isdir(MI.WORK) else None)
        try:
            R = MI._readers()
            sigs = R.load_signatures(os.path.join(MI.HERE, "signatures.json"))
            os.makedirs(archive, exist_ok=True)
            cfg = {"archive": archive, "outbox": os.path.join(MI.WORK, "outbox"), "dry": False,
                   "index": os.path.join(archive, "index.csv")}
            seen = R.load_index(cfg["index"])
            local = os.path.join(tmpdir, sname)
            with open(local, "wb") as fh:
                fh.write(raw)
            MI.set_mtime(local, stamp)
            quiet = []
            r = R.process(local, sigs, cfg, seen, quiet.append)
            if r is None:                                  # the router already had this md5
                r = dict(seen.get(md5, {}))
            typ = r.get("type", "") or ""
            verdict = r.get("verdict", "") or ""
            dest = r.get("archived_path", "") or ""
            phi = typ in MI.PHI_TYPES or verdict != "VERIFIED" or any(
                ("%s%s" % (os.sep, x)) in dest for x in MI.PHI_FOLDERS)
            nlines = 0
            empty_day = ""
            # S480 (A.2): the short statement (SUMMARY1 -- BILL VALUE, no item lines) lands as the signature says: no line is read from
            # it, the file is deleted as every sale file is (S186), and it is never the day's sale report.
            if typ == "SALE_BILLWISE" and verdict == "VERIFIED" and (r.get("variant", "") or "") != "SUMMARY1":
                empty_day = _s480_empty_day(local)               # S480 (D675 a, F-729): a no-sale day
                rows = MI.sale_lines(local)
                nlines = len(rows)
                if empty_day and not rows:
                    r["date_from"] = r["date_to"] = empty_day    # the title's day; mi_sale_line is not touched for this md5
                else:
                    con.execute("DELETE FROM mi_sale_line WHERE md5=?", (md5,))
                    con.executemany(
                        "INSERT INTO mi_sale_line (md5, bill_date, bill_no, is_return, seq, item_name, "
                        "pack, qty_raw, qty_strips, qty_loose, amount_p, expiry_ym, batch) VALUES "
                        "(?,?,?,?,?,?,?,?,?,?,?,?,?)", [(md5,) + t for t in rows])
            if typ == "STOCK_CLOSING" and verdict == "VERIFIED":                    # S404 (D620, F-529)
                _rename_verify(con, dest if (dest and os.path.exists(dest)) else local, md5, stamp)
            if typ == "STOCK_ITEM_LEDGER" and verdict == "VERIFIED":                # S837: Marg's Stock Register for one item, read name-free
                nlines = _s837_register(con, md5, local)                            #   before the file is deleted below (S186)
            if typ == "STOCK_VOUCHERS" and verdict == "VERIFIED":                   # S963 (D1084): Marg's stock vouchers, name-free
                nlines, _n963 = _s963_vouchers(con, md5, local, MI.stamp_of(sname, ""))   # its own export time, or none
                if _n963.startswith("not read: "):
                    phi = True                                                      #   a sheet not read: no file of it kept
            if typ == "SALE_BOOK" and verdict == "VERIFIED":                        # S1756 (D1775): Darpan's evening report, name-free
                nlines, _n1756 = _s1756_book(con, md5, local, stamp)
                if _n1756.startswith("not read: "):
                    phi = True                                                      #   a sheet not read: no file of it kept
            if typ == "ORDER_PENDING" and verdict == "VERIFIED":                    # S454 (D666): Darpan's order sheet, loaded at once
                _order_sheet(db, dest if (dest and os.path.exists(dest)) else local, md5, sname, source, stamp)
            kept = 0
            if dest and os.path.exists(dest):
                if not phi:
                    kept = 1
                elif verdict != "VERIFIED" and typ not in MI.PHI_TYPES and _quarantine_clean(dest):
                    kept = 1                               # S336: no person's detail found -- kept for the rescan
                else:
                    os.remove(dest)                        # S186: no raw export with a number at rest
                    if verdict != "VERIFIED":
                        _sidecar_note(dest, "kept: no -- deleted at the door (S186: a person's detail, or a PDF, "
                                            "or nothing could be established)")
            when = MI.now_ist().isoformat()
            reason = (r.get("reason", "") or "")[:300]
            if empty_day and not nlines:
                reason = "EMPTY \u2014 no sale on %s" % empty_day    # S480 (B.4): the chain (S481) reads this row
            con.execute(
                "INSERT OR REPLACE INTO mi_file (md5, drive_id, drive_name, drive_folder, drive_mtime, "
                "size, stamp, type, variant, date_from, date_to, verdict, reason, server_name, kept, "
                "lines, pc_type, pc_verdict, agree, received_at, source) VALUES "
                "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (md5, "", sname, source, "", len(raw), stamp, typ, r.get("variant", "") or "",
                 r.get("date_from", "") or "", r.get("date_to", "") or "", verdict,
                 reason, os.path.basename(dest), kept, nlines,
                 "", "", "", when, source))
            con.commit()
            if typ == "SALE_BILLWISE" and verdict == "VERIFIED":     # S482 (D675 b): a sale report or an EMPTY day landed -- the chain is rewritten
                _s482_chain(con)
            res.update(status="TAKEN", type=typ, variant=r.get("variant", "") or "", verdict=verdict,
                       reason=reason, lines=nlines, kept=kept,
                       server_name=os.path.basename(dest), date_from=r.get("date_from", "") or "",
                       date_to=r.get("date_to", "") or "", when=when)
            return res
        except Exception as e:                             # noqa: BLE001
            res.update(status="REFUSED", reason="could not be read here: %s" % str(e)[:160])
            return res
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
            ob = os.path.join(MI.WORK, "outbox")
            if os.path.isdir(ob):
                shutil.rmtree(ob, ignore_errors=True)      # the router's upload queue: not ours
            lock.__exit__()
    finally:
        con.close()


def recent(n=20, db=None):
    """The last files taken, newest first -- for the screen."""
    con = _connect(db or MI.DB_DEFAULT)
    try:
        return [dict(md5=r[0], name=r[1], stamp=r[2], type=r[3], variant=r[4], verdict=r[5],
                     lines=r[6], kept=r[7], date_from=r[8], date_to=r[9], when=r[10],
                     source=r[11] or "", server_name=r[12])
                for r in con.execute(
                    "SELECT md5, drive_name, stamp, type, variant, verdict, lines, kept, date_from, "
                    "date_to, received_at, source, server_name FROM mi_file "
                    "ORDER BY received_at DESC, rowid DESC LIMIT ?", (int(n),))]
    finally:
        con.close()


def counts(db=None):
    con = _connect(db or MI.DB_DEFAULT)
    try:
        tot = con.execute("SELECT COUNT(*) FROM mi_file").fetchone()[0]
        ver = con.execute("SELECT COUNT(*) FROM mi_file WHERE verdict='VERIFIED'").fetchone()[0]
        today = con.execute("SELECT COUNT(*) FROM mi_file WHERE received_at >= ?",
                            (MI.now_ist().strftime("%Y-%m-%d"),)).fetchone()[0]
        return dict(total=tot, verified=ver, today=today)
    finally:
        con.close()
