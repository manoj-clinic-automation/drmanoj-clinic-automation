#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_journey.py -- kit S1281_LAB_JOURNEY_SERVER (install 1 of the NK lab journey; NK Pathology, session 692,
13-Dec-2026). NK PATHOLOGY'S FILE. The specification is the owner's mock-up v6 (46e4jNkwzZgwp2d2vVcKPW, "all seems
sorted out now" 20:41 13-Dec) and S691_NK_JOURNEY_BUILD_PLAN_v1 section 1.

One sample, one journey: reception's minimal entry FIRST (lab_sample), the lab enters Labmate with the same Lab No.,
this file matches the two by machine + date + series + Lab No. (D1395) with the slip / IPD / receipt as the second
check (lab_match), keeps every human tap of the journey (lab_event), the collection staff's running balances
(staff_balance), the pre-signed sheets (lab_ps), the slip books (lab_book) and the alerts (lab_alert).

Labmate's tables (bills, bill_tests, lm_report, lm_activity, test_master -- lab_reader.py's) are READ, never written;
Labmate is never written (A-D264). Writes only the tables named in SCHEMA below, all in /root/labdata/lab.db.
No flask here: the pages are lab_journey_web.py; the cron (# S1281_LAB_JOURNEY, every 2 minutes) runs
    python3 -I -B /root/finance/lab_journey.py tick
which matches today's and yesterday's samples and raises the alerts -- only while the finance setting lab.journey.on
is 1 (read from finance.db, read-only). Off switch: /root/labdata/_off/JOURNEY_OFF (the tick does nothing).
"""
# + S1504 (NK Pathology, session 744, 20-Dec-2026): the clean-up, tidy-up 2 of 5 -- con, tat_rules, day_bills, _origin, _item,
#   day_check, _given and _bal_row written once (each later layer's part under its '# was S####' mark, in the order they ran); the
#   first bal_take, never called since S1342 replaced it, out; S1336's backlog named _backlog_s1336 once (walk_s1351 checks the
#   cached one against it). hand_over keeps its S1334 layer: lab_centre calls _hand_over_s1281 by that name. Behaviour unchanged.
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import zlib

KIT = "S1281_LAB_JOURNEY_SERVER"   # + S1334_LAB_BALANCE_LEDGER + S1336_LAB_BALANCE_BACKLOG (at the end)   # + S1286_LAB_JOURNEY_TEST_NAMES (billed items, names from lm_master) + S1288 (subgroups, comment lines)
HERE = os.path.dirname(os.path.abspath(__file__))
LAB_HOME = os.environ.get("LAB_HOME", "/root/labdata")
LAB_DB = os.environ.get("LAB_DB", os.path.join(LAB_HOME, "lab.db"))
FIN_DB = os.environ.get("FIN_DB", os.path.join(HERE, "finance.db"))
MASTERS_SRC = os.environ.get("LAB_MASTERS_SRC", os.path.join(LAB_HOME, "masters", "masters_sources.json"))
OFF_FILE = os.path.join(LAB_HOME, "_off", "JOURNEY_OFF")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
MACHINE = "labpc"                       # reception's entries are for the lab PC's Labmate (the DTH laptop: kit 8)
BULK_FROM = 7000                        # the 7000 / 8000 series = the Ayushman sugar bulk, never asked (S668 3.3)
KINDS = ("lab", "dth_opd", "dth_ipd", "dth_ayushman", "dth_tpa")
DTH_INDOOR = ("dth_ipd", "dth_ayushman", "dth_tpa")
KIND_EN = {"lab": "Lab", "dth_opd": "DTH OPD", "dth_ipd": "IPD paid", "dth_ayushman": "Ayushman", "dth_tpa": "TPA"}
KIND_HI = {"lab": "लैब", "dth_opd": "DTH OPD", "dth_ipd": "IPD paid", "dth_ayushman": "Ayushman", "dth_tpa": "TPA"}
# the slip families -- the number says the origin (mock-up v6, the keys card). (from, to, english, hindi, who takes
# the report by name -- Reports tab, his 19:00 + 19:50)
FAMILIES = ((6601, 6700, "TPA admission", "TPA भर्ती", ()),
            (7500, 7599, "Dr Bhatia", "Dr Bhatia", ("Vikki", "Ranjit")),
            (7700, 7799, "DTH OPD", "DTH OPD", ("Sandeep", "Surendra")),
            (7800, 7899, "Ayushman admission", "Ayushman भर्ती", ()),
            (7900, 7999, "Dr Mehta", "Dr Mehta", ("Vikki", "Ranjit")),
            (8000, 8199, "Dr Anju", "Dr Anju", ("Alisha", "Shivani")),
            (8200, 8299, "Lab counter", "Lab counter", ("मरीज़",)),
            (8300, 8399, "Dr Renuka", "Dr Renuka", ()))
ADMISSION_BOOKS = ("TPA admission", "Ayushman admission")
OTHER_STAFF = ("Vikki", "Ranjit", "Shavez", "Avdesh", "Sandeep", "Surendra", "Alisha", "Shivani")
DTH_TAKERS = ("Sandeep", "Surendra")
# report times -- the keys card's defaults (his 19:00, 19:50), the masters page's agreed time first (kit 5 changes)
DEFAULT_HOURS = 3.0
KEY_HOURS = ((r"CULTURE|C/S|C\s*&\s*S", 48.0), (r"\bTSH\b|\bT3\b|\bT4\b|THYRO|\bFT3\b|\bFT4\b", 4.0),
             (r"\bLFT\b|\bKFT\b|\bRFT\b|LIPID|LIVER|KIDNEY|RENAL", 3.0),
             (r"\bCBC\b|HAEMOGRAM|HEMOGRAM|\bHB\b|HAEMOGLOBIN|HEMOGLOBIN|\bTLC\b|\bDLC\b|\bESR\b|PLATELET", 2.0))
LATE_FROM = 18                          # received at/after 18:00 (not urgent) -> next morning 10:00
NEXT_MORNING = 10
ALERT_LAB_AMBER = 30                    # minutes before due: the lab's list goes amber
ALERT_TELL = 30                         # minutes after due: Dr Bhawna + reception
ALERT_OWNER = 60                        # minutes after due: the owner's list
PS_ISSUE_AT = 20                        # his 18:39: the Issue button + his alert when 20 sheets remain
PS_PLACES = ("lab", "dth")

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_sample (id INTEGER PRIMARY KEY AUTOINCREMENT, machine TEXT NOT NULL,"
    " day TEXT NOT NULL, series TEXT NOT NULL DEFAULT 'd', lab_no TEXT NOT NULL, kind TEXT NOT NULL, slip_no TEXT,"
    " book TEXT, ipd_no TEXT, receipt_no TEXT, cash REAL, upi REAL, balance REAL, urgent INTEGER NOT NULL DEFAULT 0,"
    " tests_hint TEXT, who TEXT, at TEXT, offline_at TEXT, cancelled_at TEXT, cancelled_by TEXT)",
    "CREATE INDEX IF NOT EXISTS lab_sample_k ON lab_sample (machine, day, series, lab_no)",
    "CREATE INDEX IF NOT EXISTS lab_sample_s ON lab_sample (slip_no)",
    "CREATE INDEX IF NOT EXISTS lab_sample_i ON lab_sample (ipd_no)",
    "CREATE TABLE IF NOT EXISTS lab_event (id INTEGER PRIMARY KEY AUTOINCREMENT, sample_id INTEGER, bkey TEXT,"
    " kind TEXT NOT NULL, who TEXT, at TEXT NOT NULL, value TEXT, detail TEXT)",
    "CREATE INDEX IF NOT EXISTS lab_event_s ON lab_event (sample_id)",
    "CREATE INDEX IF NOT EXISTS lab_event_b ON lab_event (bkey)",
    "CREATE TABLE IF NOT EXISTS lab_match (sample_id INTEGER PRIMARY KEY, bkey TEXT, state TEXT NOT NULL,"
    " color TEXT, finding TEXT, at TEXT)",
    "CREATE TABLE IF NOT EXISTS staff_balance (id INTEGER PRIMARY KEY AUTOINCREMENT, staff TEXT NOT NULL,"
    " sample_id INTEGER, amount REAL NOT NULL, kind TEXT NOT NULL, who TEXT, at TEXT, note TEXT)",
    "CREATE INDEX IF NOT EXISTS staff_balance_s ON staff_balance (staff)",
    "CREATE TABLE IF NOT EXISTS lab_ps (id INTEGER PRIMARY KEY AUTOINCREMENT, place TEXT NOT NULL, kind TEXT NOT NULL,"
    " qty INTEGER NOT NULL DEFAULT 1, sample_id INTEGER, bkey TEXT, who TEXT, at TEXT, note TEXT, ref_id INTEGER)",
    "CREATE TABLE IF NOT EXISTS lab_book (id INTEGER PRIMARY KEY AUTOINCREMENT, first_no INTEGER NOT NULL,"
    " last_no INTEGER NOT NULL, family TEXT, since TEXT, who TEXT, at TEXT)",
    "CREATE TABLE IF NOT EXISTS lab_slip_cancel (slip_no TEXT PRIMARY KEY, who TEXT, at TEXT, note TEXT)",
    "CREATE TABLE IF NOT EXISTS lab_alert (id INTEGER PRIMARY KEY AUTOINCREMENT, akey TEXT UNIQUE NOT NULL,"
    " sample_id INTEGER, bkey TEXT, level TEXT, to_whom TEXT, text TEXT, at TEXT, seen_at TEXT, seen_by TEXT)",
)
OWN_TABLES = ("lab_sample", "lab_event", "lab_match", "staff_balance", "lab_ps", "lab_book", "lab_slip_cancel",
              "lab_alert")


# --------------------------------------------------------------------------------------------------- time
def now():
    return dt.datetime.now(IST)


def today():
    return now().date().isoformat()


def stamp(t=None):
    return (t or now()).strftime("%Y-%m-%d %H:%M:%S")


def parse_t(v):
    """A Labmate / our time -> aware datetime (IST), or None. 'YYYY-MM-DD HH:MM[:SS]', 'YYYY-MM-DDTHH:MM',
    'DD-MM-YYYY HH:MM', 'DD/MM/YYYY HH:MM'."""
    s = ("%s" % (v,)).strip() if v is not None else ""
    if not s:
        return None
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})[ T](\d{1,2}):(\d{2})(?::(\d{2}))?", s)
    if m:
        y, mo, d, h, mi, se = m.groups()
    else:
        m = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{4})[ T](\d{1,2}):(\d{2})(?::(\d{2}))?", s)
        if not m:
            return None
        d, mo, y, h, mi, se = m.groups()
    try:
        return dt.datetime(int(y), int(mo), int(d), int(h), int(mi), int(se or 0), tzinfo=IST)
    except ValueError:
        return None


def hm(t):
    return t.strftime("%H:%M") if t else "—"


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def dm(iso):
    """'14 Dec' (S1408, his word of 16-Dec: the date as '14 Dec', never 14/12)."""
    if not iso or not re.match(r"^\d{4}-(0[1-9]|1[0-2])-\d{2}", iso):
        return "—"
    return "%d %s" % (int(iso[8:10]), MONTHS[int(iso[5:7]) - 1])


def mins(a, b):
    return int((a - b).total_seconds() // 60)


def dur_hi(m):
    m = abs(int(m))
    return ("%d घं %d मि" % (m // 60, m % 60)) if m >= 60 else ("%d मि" % m)


def dur_en(m):
    m = abs(int(m))
    return ("%d h %d m" % (m // 60, m % 60)) if m >= 60 else ("%d m" % m)


# ------------------------------------------------------------------------------------------------- numbers
def norm_num(v):
    s = ("%s" % (v,)).strip() if v is not None else ""
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".")[0]
    s = s.lstrip("0")
    return s if s.isdigit() else ("" if not s else s)


def as_int(v):
    try:
        return int(norm_num(v))
    except (TypeError, ValueError):
        return None


def money(v):
    try:
        x = float(str(v if v not in (None, "") else 0).replace(",", "").replace("₹", "").strip())
    except (TypeError, ValueError):
        raise ValueError("रकम सही नहीं")
    if x < 0 or x > 500000:
        raise ValueError("रकम सही नहीं")
    return round(x, 2)


def inr(x):
    try:
        v = int(round(float(x or 0)))
    except (TypeError, ValueError):
        return "—"
    s = str(abs(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("₹-" if v < 0 else "₹") + s


IPD_RE = re.compile(r"\bI\.?\s*P\.?\s*D\.?\s*(?:N[O0]\.?\s*)?[-:/#.=\s]{0,4}0*(\d{1,7})\b", re.I)    # = lab_reader
RCPT_RE = re.compile(r"(?:^|[^A-Z])R\s*\.?\s*(?:N[O0]\.?\s*)?[-:/#.=\s]{0,4}0*(\d{1,7})\b", re.I)   # = lab_staff


def receipt_of(oth):
    s = ("%s" % (oth,)).strip() if oth is not None else ""
    if not s:
        return None
    m = RCPT_RE.search(s)
    if m:
        return m.group(1)
    if not IPD_RE.search(s):
        m = re.match(r"^\s*0*(\d{2,7})\s*$", s)
        if m:
            return m.group(1)
    return None


def ipd_of(oth):
    m = IPD_RE.search(("%s" % (oth,)) if oth is not None else "")
    return m.group(1) if m else None


def family_of(slip, books=None):
    """(english, hindi, takers) for a slip number: a registered book first (lab_book), else the number's family."""
    n = as_int(slip)
    if n is None:
        return None
    for b in books or ():
        if b["first_no"] <= n <= b["last_no"]:
            for f in FAMILIES:
                if f[2] == b["family"]:
                    return (f[2], f[3], f[4])
    for a, z, en, hi, tk in FAMILIES:
        if a <= n <= z:
            return (en, hi, tk)
    return None


def is_bulk(srl):
    n = as_int(srl)
    return n is not None and n >= BULK_FROM


# ------------------------------------------------------------------------------------------------ database
def con(path=None):
    p = path or LAB_DB
    if not os.path.isfile(p):
        raise FileNotFoundError(p)
    c = sqlite3.connect(p, timeout=20)
    c.execute("PRAGMA busy_timeout=20000")
    for s in SCHEMA:
        c.execute(s)
    c.commit()
    for s in SCHEMA_S1334:                                                 # was S1334: the balance ledger's table
        c.execute(s)
    c.commit()
    if has(c, "test_master"):                                              # was S1342 (and S1399, S1418)
        c.execute("CREATE INDEX IF NOT EXISTS test_master_asof ON test_master (asof)")       # S1399: its change check, small
    have = cols(c, "lab_bal")
    for col, typ in (("paid_on", "TEXT"), ("ref", "INTEGER"), ("from_who", "TEXT")):
        if col not in have:
            try:
                c.execute("ALTER TABLE lab_bal ADD COLUMN %s %s" % (col, typ))
            except Exception:                                              # noqa: BLE001 (another worker added it)
                pass
    have = cols(c, "staff_balance")
    for col, typ in (("upi", "REAL"), ("paid_on", "TEXT")):                # S1418: a deposit's UPI part and its day
        if have and col not in have:
            try:
                c.execute("ALTER TABLE staff_balance ADD COLUMN %s %s" % (col, typ))
            except Exception:                                              # noqa: BLE001 (another worker added it)
                pass
    c.commit()
    return c


def has(c, t):
    return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def cols(c, t):
    return [r[1] for r in c.execute("PRAGMA table_info(%s)" % t)] if has(c, t) else []


def bkey(source, refno):
    return "%s|%s" % (source, refno)


def books(c):
    return [dict(zip(("id", "first_no", "last_no", "family", "since"), r)) for r in c.execute(
        "SELECT id, first_no, last_no, family, since FROM lab_book ORDER BY id DESC")]


def setting_fin(key, default="", fin_path=None):
    """A finance setting read-only (the cron's door to the switch); any fault -> default."""
    p = fin_path or FIN_DB
    try:
        f = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
        try:
            r = f.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
            return r[0] if r and r[0] is not None else default
        finally:
            f.close()
    except Exception:                                                      # noqa: BLE001
        return default


# ------------------------------------------------------------------------------------------------ Labmate read
def day_span(day):
    """S1399: (from, below) -- every text that starts with this day; read by the date index, where LIKE 'day%' read all."""
    return day, day + "~"


def day_bills(c, day, source=MACHINE):
    """Labmate's bills of one day on one machine, the daily series only (not the bulk, not cancelled):
    {lab_no: [bill dict, ...]} (a number twice = a list of two)."""
    want = [x for x in ("req_no", "clinic_id") if x in cols(c, "bills")]
    sel = "source, refno, bill_date, srlno, name, company, net, receipt, bal, oth_refno, ipd_no, type" + \
          "".join(", " + x for x in want)
    out = {}
    for r in c.execute("SELECT %s FROM bills WHERE +source=? AND bill_date>=? AND bill_date<? AND cancelled=0 ORDER BY refno"
                       % sel, (source,) + day_span(day)):
        b = dict(zip(sel.replace(" ", "").split(","), r))
        if is_bulk(b["srlno"]):
            continue
        b["req"] = norm_num(b.get("req_no")) or None
        b["key"] = bkey(b["source"], b["refno"])
        k = norm_num(b["srlno"])
        if k:
            out.setdefault(k, []).append(b)
    if out and "refby" in cols(c, "bills"):                                # was S1309: the referring doctor (a centre's bill)
        refs = dict(((s, r), rb) for s, r, rb in c.execute(
            "SELECT source, refno, refby FROM bills WHERE +source=? AND bill_date>=? AND bill_date<?",
            (source,) + day_span(day)))
        for bl in out.values():
            for b in bl:
                b["refby"] = refs.get((b["source"], b["refno"]))
    return out


def bulk_count(c, day):
    out = {}
    for (src, srl) in c.execute("SELECT source, srlno FROM bills WHERE bill_date>=? AND bill_date<? AND cancelled=0",
                                day_span(day)):
        if is_bulk(srl):
            out[src] = out.get(src, 0) + 1
    return out


def entry_info(c, source, refno):
    """(Labmate entry time, login) from Labmate's own log (act A), else None."""
    if not has(c, "lm_activity"):
        return None, None
    r = c.execute("SELECT at, login FROM lm_activity WHERE source=? AND refno=? AND act='A' ORDER BY at LIMIT 1",
                  (source, refno)).fetchone()
    return (parse_t(r[0]), r[1]) if r else (None, None)


def print_info(c, source, refno):
    """(first print, printed?, edits after the first print)."""
    fp, pr = None, False
    if has(c, "lm_report"):
        r = c.execute("SELECT printed, first_print FROM lm_report WHERE source=? AND refno=?", (source, refno)).fetchone()
        if r:
            fp = parse_t(r[1])
            pr = bool(fp) or str(r[0] or "").strip().upper() in ("Y", "YES", "1", "TRUE")
    edits = 0
    if fp and has(c, "lm_activity"):
        for (at,) in c.execute("SELECT at FROM lm_activity WHERE source=? AND refno=? AND act='M'", (source, refno)):
            t = parse_t(at)
            if t and t > fp:
                edits += 1
    return fp, pr, edits


_TM = {"sig": None, "names": {}, "days": {}, "members": {}}


def _lc(d):
    return {str(k).lower(): (str(v).strip() if v is not None else "") for k, v in d.items()}


def _master_sig(c):
    """S1399: which load of Labmate's masters is here -- lab_masters.py writes copy, asof and loaded_at with the rows, in one
    transaction. (It was the length of every master row, about 10,700 of them, read again at every name looked up.)"""
    if not has(c, "lm_master"):
        return None
    if has(c, "lm_master_meta"):
        m = dict(c.execute("SELECT k, v FROM lm_master_meta WHERE k IN ('copy', 'asof', 'loaded_at')"))
        if m.get("loaded_at"):
            return tuple(sorted(m.items()))
    return c.execute("SELECT COUNT(*), SUM(LENGTH(row)) FROM lm_master").fetchone()


def test_master(c):
    """Labmate code -> (name, report days) and package -> its member codes, cached while the masters do not change.
    S1286: read from lm_master (lab_masters.py's copy of Labmate's TEST, subgroup, group and profile tables -- the
    masters page's own reading, lab_masters_page.labmate); test_master's names (lab_discharge) fill a gap."""
    sig = (_master_sig(c),
           c.execute("SELECT COUNT(*), MAX(asof) FROM test_master").fetchone() if has(c, "test_master") else None)
    if _TM["sig"] == sig:
        return _TM["names"], _TM["days"]
    names, days, members = {}, {}, {}
    if has(c, "lm_master"):
        for tbl, row in c.execute("SELECT tbl, row FROM lm_master ORDER BY tbl, i"):
            try:
                r = _lc(json.loads(row or "{}"))
            except (ValueError, AttributeError):
                continue
            t = str(tbl).lower()
            if t == "test":
                code = r.get("group", "") + r.get("subgroup", "") + r.get("tgrpcod", "")
                if re.match(r"^G\d\dS\d\dT\d\d$", code):
                    names.setdefault(code, r.get("desc", ""))
                    days.setdefault(code, r.get("reptday", ""))
            elif t == "subgroup":
                code = r.get("group", "") + r.get("tgrpcod", "")
                names.setdefault(code, r.get("desc", ""))
                days.setdefault(code, r.get("reptday", ""))
            elif t == "group":
                names.setdefault(r.get("gcode", ""), r.get("desc", ""))
                days.setdefault(r.get("gcode", ""), r.get("reportday", ""))
            elif t == "profile":
                members[r.get("sub_code", "")] = [r.get("test%d" % i) for i in range(1, 31) if r.get("test%d" % i)]
    if has(c, "test_master"):
        try:
            if HERE not in sys.path:
                sys.path.insert(0, HERE)
            import lab_discharge as _ld                                     # S1196's reader of Labmate's names
            for k, v in _ld.test_names(c).items():
                if not names.get(k):
                    names[k] = v
        except Exception:                                                  # noqa: BLE001
            pass
        for (row,) in c.execute("SELECT row FROM test_master"):
            try:
                r = _lc(json.loads(row or "{}"))
            except (ValueError, AttributeError):
                continue
            k = r.get("tcode") or r.get("code")
            if k and r.get("reptday") and not days.get(k):
                days[k] = r.get("reptday")
    fd = {}
    for k, v in days.items():
        try:
            fd[k] = float(v)
        except (TypeError, ValueError):
            pass
    names = {k: v for k, v in names.items() if k and v}
    _TM.update(sig=sig, names=names, days=fd, members={k: v for k, v in members.items() if k})
    return names, fd


def norm_name(s):
    s = (s or "").lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9+]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def parse_hours(v):
    """The masters page's typed time ('4 h', '2 days', '48', '30 min') -> hours, else None."""
    s = ("%s" % (v,)).strip().lower() if v is not None else ""
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(h|hr|hrs|hour|hours|घं|d|day|days|दिन|m|min|mins|minutes)?\b", s)
    if not m:
        return None
    x, u = float(m.group(1)), (m.group(2) or "h")
    if u in ("d", "day", "days", "दिन"):
        return x * 24
    if u in ("m", "min", "mins", "minutes"):
        return x / 60.0
    return x


_TAT = {"sig": None, "agreed": {}, "srl": set()}


def tat_rules(c):
    """The masters page's agreed report times (lab_answer kind m_tat, newest first) and the tests sent out (Agilus)."""
    sig = None
    try:
        sig = (c.execute("SELECT MAX(id) FROM lab_answer WHERE kind='m_tat'").fetchone()[0] if has(c, "lab_answer")
               else None, os.path.getmtime(MASTERS_SRC) if os.path.isfile(MASTERS_SRC) else None)
    except Exception:                                                      # noqa: BLE001
        sig = None
    if sig is not None and _TAT["sig"] == sig:
        agreed, srl = _TAT["agreed"], _TAT["srl"]
    else:
        agreed, srl = {}, set()
        try:
            if has(c, "lab_answer"):
                for (key, value, status) in c.execute("SELECT key, value, status FROM lab_answer WHERE kind='m_tat'"
                                                      " AND field='time' ORDER BY id"):
                    if status == "undone":
                        agreed.pop(key, None)
                        continue
                    h = parse_hours(value)
                    if h:
                        agreed[key] = h
            if os.path.isfile(MASTERS_SRC):
                with open(MASTERS_SRC, encoding="utf-8") as fh:
                    src = json.load(fh)
                for x in (src.get("tat") or {}).get("rows") or []:
                    if "SRL" in ("%s" % (x.get("by") or "")).upper():
                        srl.add(norm_name(x.get("name")))
        except Exception:                                                  # noqa: BLE001
            pass
        _TAT.update(sig=sig, agreed=agreed, srl=srl)
    extra = srl_from_sources()                                             # was S1303: the list's SRL rows, read from "sources"
    if extra and not extra <= set(srl):
        srl = set(srl) | extra
    rows = tat_codes(c)                                                    # was S1295: the Labmate codes of each list row
    if rows:
        names, _days = test_master(c)
        agreed, srl = dict(agreed), set(srl)
        for key, codes, is_srl in rows:
            for code in codes:
                nm = norm_name(names.get(code))
                if not nm:
                    continue
                if is_srl:
                    srl.add(nm)
                if key in agreed:
                    agreed[nm] = agreed[key]
    try:                                                                   # was S1427: lab_finder's list (a fault: as before)
        rows = _finder_rows(c)
    except Exception:                                                      # noqa: BLE001
        return agreed, srl
    agreed, srl = dict(agreed), set(srl)
    for nm, away, h in rows:
        if away:
            srl.add(nm)
        else:
            srl.discard(nm)
        if h is not None:
            agreed.setdefault(nm, h)
    return agreed, srl


def hours_of(name, rept_days, agreed):
    """One test's report time in hours: the masters page's agreed time, else the keys card, else Labmate's report
    days, else 3 h."""
    k = norm_name(name)
    if k in agreed:
        return agreed[k]
    u = (name or "").upper().replace(".", "")                       # S1286: Labmate writes T.S.H., S.G.O.T
    for rx, h in KEY_HOURS:
        if re.search(rx, u):
            return h
    if rept_days and rept_days >= 1:
        return rept_days * 24.0
    return DEFAULT_HOURS


# S1433_LAB_LOG_TEST_NAMES (NK Pathology, session 730, 17-Dec-2026, his 'yes' 09:24): Labmate writes a test's line only with its
# result; an FNAC, a PAP smear or a biopsy reported outside Labmate never gets one, and the bill stood here as 'Test not entered in
# Labmate'. Labmate's own log holds what was booked: such a bill is named from its latest line. 'we write these as fnac, not
# ultrasound guided': every needle test is called FNAC on our pages.
FNAC_RX = re.compile(r"\bF\.?\s*N\.?\s*A\.?\s*C\b|\bFINE\s+NEED|\b(?:ULTRASOUND|USG)\s+GUIDED\s+FN", re.I)
LOG_CUT = 20                                                               # Labmate cuts a name in its log at 20 letters
_LOGN = {"names": None, "map": {}}


def every_day(name):
    import lab_one_exam as X                                               # S1469: HbA1c
    return "FNAC" if FNAC_RX.search("%s" % (name or "")) else X.say(name)


def _log_map(c):
    """A test as Labmate's log writes it (its name, its short name, either cut at 20 letters), normalised -> its code."""
    names, _days = test_master(c)
    if _LOGN["names"] is names:
        return _LOGN["map"]
    best = {}

    def put(word, rank, code):
        k = norm_name(word)
        if k and (k not in best or (rank, code) < best[k]):
            best[k] = (rank, code)
    if has(c, "lm_master"):
        for tbl, row in c.execute("SELECT tbl, row FROM lm_master WHERE lower(tbl) IN ('test', 'subgroup')"):
            try:
                r = _lc(json.loads(row or "{}"))
            except (ValueError, AttributeError):
                continue
            code = r.get("group", "") + (r.get("subgroup", "") if str(tbl).lower() == "test" else "") + r.get("tgrpcod", "")
            if code not in names:
                continue
            off = 4 if str(r.get("testnotinuse") or "").strip().lower() in ("true", "1", "-1", "yes") else 0
            for i, w in enumerate((r.get("desc"), r.get("shortname"))):
                put(w, off + i, code)
                put(("%s" % (w or ""))[:LOG_CUT], off + 2 + i, code)
    _LOGN.update(names=names, map=dict((k, v[1]) for k, v in best.items()))
    return _LOGN["map"]


def same_charge(a, b):
    try:
        return abs(float(a or 0) - float(b or 0)) < 0.5
    except (TypeError, ValueError):
        return False


# S1454_LAB_HOME_CHARGE (session 734, 18-Dec-2026): Labmate's own line COLLECTION CHARGES is money, not a test: it stands in the bill and is never waited for.
FEE = ("G01S01T37",)


def log_tests(c, source, refno):
    """[(code, name)] of a bill with no test line, from the last time it was saved in Labmate (its log, lm_activity).
    S1440: a bill saved again without touching its tests leaves a blank list there: with the same charge it is the same tests."""
    if not has(c, "lm_activity"):
        return []
    words, now = "", None
    for w, ch in c.execute("SELECT booked_test, p_charge FROM lm_activity WHERE source=? AND refno=? AND act IN ('A','M') ORDER BY id DESC",
                           (source, refno)):
        now = ch if now is None else now
        w = ("%s" % (w or "")).strip()
        if w:
            words = w if same_charge(ch, now) else ""
            break
    if not words:
        return []
    names, _days = test_master(c)
    out, have, known = [], set(), _log_map(c)
    for w in (x.strip() for x in words.split("|")):
        code = w if w in names else known.get(norm_name(w))
        if not code and len(w) < 3:                                        # 'C', 'M': parts of the urine test beside them
            continue
        nm = names.get(code) if code else w
        code = code or "LOG%08X" % zlib.crc32(norm_name(w).encode())          # the pages send 12 letters of a code
        if code not in have and not code.startswith("G99") and code not in FEE and not w.upper().startswith("COLLECTION CHARGE"):
            have.add(code)
            out.append((code, nm))
    return out


def tests_of(c, source, refno):
    """[(code, name, hours, sent_out)] of one bill, as BILLED: Labmate writes the package, its members and their group
    / subgroup codes on the bill (bill_tests); a package's members and a code that only heads a longer one are left
    off the line (S1286). A package's time: its own, else its longest member's."""
    if not has(c, "bill_tests"):
        return []
    names, days = test_master(c)
    members = _TM["members"]
    agreed, srl = tat_rules(c)
    codes = [r[0] for r in c.execute("SELECT code FROM bill_tests WHERE source=? AND refno=? ORDER BY code",
                                     (source, refno)) if r[0]]
    cs = set(codes)
    inside = set()                                  # S1288: a member may be a subgroup (G01S05 = DLC): its children too
    for x in codes:
        if x.startswith("G00"):
            inside |= set(members.get(x) or [])

    def off(x):
        if x.startswith("G99") or x in FEE:                                # Labmate's comment lines; the collection charge
            return True
        if x in inside or any(x.startswith(p) for p in inside if p and re.match(r"^G\d\dS\d\d$", p)):
            return True
        if re.match(r"^G\d\d$", x) and any(y != x and y.startswith(x) for y in cs):   # a group header
            return True
        if re.match(r"^G\d\dS\d\dT\d\d$", x) and x[:6] in cs:                   # a part of a subgroup billed whole
            return True
        return False
    shown = [x for x in codes if not off(x)]
    codes = [x for x in codes if not x.startswith("G99") and x not in FEE]
    import lab_one_exam as X                                               # S1466: urine's three parts are one test, Urine R/M
    out = []
    for code, nm in [(x, names.get(x) or x) for x in shown or codes] or log_tests(c, source, refno):
        h = hours_of(nm, days.get(code), agreed)
        if code.startswith("G00") and h == DEFAULT_HOURS and members.get(code):
            h = max([hours_of(names.get(m) or m, days.get(m), agreed) for m in members[code]] + [h])
        out.append((code, every_day(nm), h, norm_name(nm) in srl))
    plain = dict((r[0], r[1]) for r in out)
    out, fx = X.one(out, codes or [x[0] for x in out], names), X.fixes(c, "%s|%s" % (source, refno))
    out = X.right(out, fx) if fx else out                                  # S1469: booked under another test's name
    return [(r[0], X.said(r[1], r[0] if plain.get(r[0]) == r[1] else None)) + tuple(r[2:]) for r in out]      # S1472: the card's name, Labmate's beside it


def due_at(received, hours, urgent):
    """Received + the longest test's time; Urgent = half; received at/after 18:00 (not urgent) -> next morning 10:00
    when that is later (the keys card)."""
    if received is None:
        return None
    h = (hours or DEFAULT_HOURS) / (2.0 if urgent else 1.0)
    d = received + dt.timedelta(hours=h)
    if not urgent and received.hour >= LATE_FROM and h < 24:
        nm = (received + dt.timedelta(days=1)).replace(hour=NEXT_MORNING, minute=0, second=0, microsecond=0)
        d = max(d, nm)
    return d


# ------------------------------------------------------------------------------------------------ samples
SAMPLE_COLS = ("id", "machine", "day", "series", "lab_no", "kind", "slip_no", "book", "ipd_no", "receipt_no", "cash",
               "upi", "balance", "urgent", "tests_hint", "who", "at", "offline_at")


def samples(c, day=None, since=None, live=True):
    q = "SELECT %s FROM lab_sample WHERE 1=1" % ", ".join(SAMPLE_COLS)
    a = []
    if live:
        q += " AND cancelled_at IS NULL"
    if day:
        q += " AND day=?"
        a.append(day)
    if since:
        q += " AND day>=?"
        a.append(since)
    q += " ORDER BY day, CAST(lab_no AS INTEGER), id"
    return [dict(zip(SAMPLE_COLS, r)) for r in c.execute(q, a)]


def sample(c, sid):
    r = c.execute("SELECT %s FROM lab_sample WHERE id=?" % ", ".join(SAMPLE_COLS), (sid,)).fetchone()
    return dict(zip(SAMPLE_COLS, r)) if r else None


def last_lab_no(c, day, machine=MACHINE):
    """The highest Lab No. of the day, reception's or Labmate's (the suggestion is this + 1)."""
    hi = 0
    for (x,) in c.execute("SELECT lab_no FROM lab_sample WHERE machine=? AND day=? AND cancelled_at IS NULL",
                          (machine, day)):
        hi = max(hi, as_int(x) or 0)
    for k in day_bills(c, day, machine):
        hi = max(hi, as_int(k) or 0)
    return hi


def ipd_seen(c, ipd):
    """Where an IPD number was seen before: [(day, kind)] from reception and Labmate."""
    out = []
    for (d, k) in c.execute("SELECT day, kind FROM lab_sample WHERE ipd_no=? AND cancelled_at IS NULL ORDER BY day",
                            (ipd,)):
        out.append((d, k))
    if "ipd_no" in cols(c, "bills"):
        for (d,) in c.execute("SELECT DISTINCT substr(bill_date,1,10) FROM bills WHERE ipd_no=? AND cancelled=0"
                              " ORDER BY 1", (ipd,)):
            out.append((d, "labmate"))
    return out


def ipd_last(c, before_day=None):
    """The highest DTH IPD number known (reception + Labmate's last 30 days)."""
    hi = 0
    d0 = (dt.date.fromisoformat(before_day or today()) - dt.timedelta(days=30)).isoformat()
    for (x,) in c.execute("SELECT ipd_no FROM lab_sample WHERE ipd_no IS NOT NULL AND cancelled_at IS NULL AND day>=?",
                          (d0,)):
        hi = max(hi, as_int(x) or 0)
    if "ipd_no" in cols(c, "bills"):
        for (x,) in c.execute("SELECT ipd_no FROM bills WHERE ipd_no IS NOT NULL AND cancelled=0 AND bill_date>=?",
                              (d0,)):
            n = as_int(x) or 0
            if n < 100000:
                hi = max(hi, n)
    return hi


def ipd_warning(c, ipd):
    """One amber line for reception (Save again allowed): an IPD number never seen and far from the last one."""
    n = as_int(ipd)
    if n is None or ipd_seen(c, str(n)):
        return None
    last = ipd_last(c)
    if last and (n > last + 5 or n < last - 50):
        return "IPD %d लिखा, पिछला %d — नंबर चेक करें · Save दोबारा हो सकता है" % (n, last)
    return None


def add_event(c, kind, who, sample_id=None, bk=None, value=None, detail=None, at=None):
    c.execute("INSERT INTO lab_event (sample_id, bkey, kind, who, at, value, detail) VALUES (?,?,?,?,?,?,?)",
              (sample_id, bk, kind, who, at or stamp(), value, detail))


def save_sample(c, who, day, kind, lab_no, slip=None, ipd=None, receipt=None, cash=None, upi=None, balance=None,
                urgent=False, tests_hint=None, confirm=False, machine=MACHINE, offline_at=None):
    """Reception's minimal entry. Returns (id, warning) -- a warning without confirm saves nothing."""
    if kind not in KINDS:
        raise ValueError("कौन सा सैंपल?")
    lab = norm_num(lab_no)
    if not re.fullmatch(r"\d{1,4}", lab or "") or lab == "0" or int(lab) >= BULK_FROM:
        raise ValueError("Lab No. सही नहीं")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day or ""):
        raise ValueError("तारीख सही नहीं")
    t = today()
    y = (dt.date.fromisoformat(t) - dt.timedelta(days=1)).isoformat()
    if day not in (t, y):
        raise ValueError("सिर्फ़ आज या कल की एंट्री")
    slip = norm_num(slip) or None
    ipd = norm_num(ipd) or None
    receipt = norm_num(receipt) or None
    if kind == "lab":
        if not slip or not re.fullmatch(r"\d{3,6}", slip):
            raise ValueError("स्लिप नं. लिखें")
        ipd = receipt = None
    elif kind == "dth_opd":
        if not slip or not re.fullmatch(r"\d{3,6}", slip):
            raise ValueError("स्लिप नं. लिखें")
        if receipt and not re.fullmatch(r"\d{1,7}", receipt):
            raise ValueError("रसीद नं. सही नहीं")
        ipd = None
    else:
        if not ipd or not re.fullmatch(r"\d{1,7}", ipd):
            raise ValueError("IPD नं. लिखें")
        slip = receipt = None
    if kind == "lab":
        cash, upi, balance = money(cash), money(upi), money(balance)
    else:
        cash = upi = balance = None                     # DTH has no money fields anywhere (his ruling)
    if c.execute("SELECT 1 FROM lab_sample WHERE machine=? AND day=? AND series='d' AND lab_no=? AND cancelled_at IS NULL",
                 (machine, day, lab)).fetchone():
        raise ValueError("Lab No. %s पहले से है" % lab)
    if slip:
        d60 = (dt.date.fromisoformat(day) - dt.timedelta(days=60)).isoformat()
        r = c.execute("SELECT day, lab_no FROM lab_sample WHERE slip_no=? AND cancelled_at IS NULL AND day>=?",
                      (slip, d60)).fetchone()
        if r:
            raise ValueError("स्लिप %s पहले से Lab No. %s (%s) पर है" % (slip, r[1], dm(r[0])))
    if slip and kind == "dth_opd" and (family_of(slip, books(c)) or ("",))[0] != "DTH OPD":
        raise ValueError("DTH OPD की स्लिप 7700–7799 होती है")
    warn = ipd_warning(c, ipd) if ipd else None
    if warn and not confirm:
        return None, warn
    fam = family_of(slip, books(c)) if slip else None
    c.execute("INSERT INTO lab_sample (machine, day, series, lab_no, kind, slip_no, book, ipd_no, receipt_no, cash,"
              " upi, balance, urgent, tests_hint, who, at, offline_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (machine, day, "d", lab, kind, slip, fam[0] if fam else None, ipd, receipt, cash, upi, balance,
               1 if urgent else 0, (tests_hint or None), who, stamp(), offline_at))
    sid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    add_event(c, "received", who, sid, detail=json.dumps({"warn": warn} if warn else {}, ensure_ascii=False))
    c.commit()
    refresh(c, day)
    return sid, warn


def correct_sample(c, sid, who, slip=None, ipd=None, receipt=None, owner=False):
    """'सही करें' -- reception corrects its OWN entry's number (logged with the old value)."""
    s = sample(c, sid)
    if not s:
        raise ValueError("एंट्री नहीं मिली")
    if not owner and s["day"] < (dt.date.fromisoformat(today()) - dt.timedelta(days=1)).isoformat():
        raise ValueError("पुरानी एंट्री — डॉक्टर साहब से कहिए")
    ch = {}
    if slip is not None and s["kind"] in ("lab", "dth_opd"):
        v = norm_num(slip)
        if not re.fullmatch(r"\d{3,6}", v or ""):
            raise ValueError("स्लिप नं. सही नहीं")
        ch["slip_no"] = v
        fam = family_of(v, books(c))
        ch["book"] = fam[0] if fam else None
    if ipd is not None and s["kind"] in DTH_INDOOR:
        v = norm_num(ipd)
        if not re.fullmatch(r"\d{1,7}", v or ""):
            raise ValueError("IPD नं. सही नहीं")
        ch["ipd_no"] = v
    if receipt is not None and s["kind"] == "dth_opd":
        v = norm_num(receipt) or None
        ch["receipt_no"] = v
    if not ch:
        raise ValueError("क्या बदलना है?")
    old = {k: s.get(k) for k in ch}
    c.execute("UPDATE lab_sample SET %s WHERE id=?" % ", ".join("%s=?" % k for k in ch), list(ch.values()) + [sid])
    add_event(c, "corrected", who, sid, value=json.dumps(ch, ensure_ascii=False),
              detail=json.dumps(old, ensure_ascii=False))
    c.commit()
    refresh(c, s["day"])


def cancel_sample(c, sid, who, owner=False):
    s = sample(c, sid)
    if not s:
        raise ValueError("एंट्री नहीं मिली")
    if not owner:
        if s["who"] != who:
            raise ValueError("ये एंट्री किसी और की है")
        t = parse_t(s["at"])
        if t and now() - t > dt.timedelta(hours=24):
            raise ValueError("24 घंटे बीत गए — डॉक्टर साहब से कहिए")
    c.execute("UPDATE lab_sample SET cancelled_at=?, cancelled_by=? WHERE id=? AND cancelled_at IS NULL",
              (stamp(), who, sid))
    add_event(c, "cancelled", who, sid)
    c.execute("DELETE FROM lab_match WHERE sample_id=?", (sid,))
    c.commit()


# ------------------------------------------------------------------------------------------------ the matcher
def judge(c, s, bills):
    """One reception entry against Labmate -> (state, color, finding in English, words for staff, bill or None).
    state: waiting . matched . provisional . differs . wrong_entry; color: green / amber / red / grey."""
    bl = bills.get(norm_num(s["lab_no"])) or []
    if not bl:
        return ("waiting", "grey", "Labmate entry pending", "Labmate में अभी नहीं", None)
    b = bl[0]
    two = " · Lab No. %s twice in Labmate" % s["lab_no"] if len(bl) > 1 else ""
    req = b.get("req")
    if s["kind"] in DTH_INDOOR:
        lip = norm_num(b.get("ipd_no")) or ipd_of(b.get("oth_refno"))
        if req:
            return ("wrong_entry", "red", "Req. No %s on a DTH indoor bill — wrong entry%s" % (req, two),
                    "Labmate में Req. No लिखा है", b)
        if not lip:
            return ("provisional", "amber", "IPD no. missing in Labmate — IPD %s settles it provisionally%s"
                    % (s["ipd_no"], two), "Labmate में IPD नहीं — यहाँ से जुड़ गया", b)
        if lip != s["ipd_no"]:
            return ("differs", "amber", "IPD %s in Labmate, %s at reception%s" % (lip, s["ipd_no"], two),
                    "Labmate में IPD %s · यहाँ %s" % (lip, s["ipd_no"]), b)
        last = ipd_last(c, s["day"])
        seen = [d for d, _k in ipd_seen(c, s["ipd_no"]) if d < s["day"]]
        extra = (" · seen %s" % ", ".join(sorted(set(dm(d) for d in seen))[-3:])) if seen else ""
        return ("matched", "green", "IPD matches%s%s" % (extra, two), "Labmate में मिला ✓", b) if last else \
            ("matched", "green", "IPD matches%s" % two, "Labmate में मिला ✓", b)
    # lab counter / centres / DTH OPD: the slip in Req. No
    if not req:
        st = ("provisional", "amber", "Provisional — reception's slip %s accepted, to confirm%s" % (s["slip_no"], two),
              "Labmate में स्लिप नहीं — यहाँ से जुड़ गया", b)
    elif req != s["slip_no"]:
        return ("differs", "amber", "Slip in Labmate (%s) differs from reception's (%s)%s" % (req, s["slip_no"], two),
                "Labmate में स्लिप %s · यहाँ %s" % (req, s["slip_no"]), b)
    else:
        st = ("matched", "green", "Slip matches%s" % two, "Labmate में मिला ✓", b)
    if s["kind"] == "dth_opd":
        lr = receipt_of(b.get("oth_refno"))
        if not lr:
            if st[0] == "matched":
                st = ("provisional", "amber", "Receipt no. missing in Labmate — slip %s settles it provisionally%s"
                      % (s["slip_no"], two), st[3], b)
        elif s.get("receipt_no") and lr != s["receipt_no"]:
            return ("differs", "amber", "Receipt R-%s in Labmate, R-%s at reception%s" % (lr, s["receipt_no"], two),
                    "Labmate में रसीद %s · यहाँ %s" % (lr, s["receipt_no"]), b)
        elif st[0] == "matched" and not s.get("receipt_no"):
            st = ("matched", "green", "Slip matches · receipt R-%s in Labmate%s" % (lr, two), st[3], b)
    if s["kind"] == "lab" and st[0] == "matched":
        pay = [x for x in (("cash", s.get("cash")), ("UPI", s.get("upi"))) if x[1]]
        if pay:
            st = (st[0], st[1], st[2] + " · " + " + ".join("%s %s" % (n, inr(v)) for n, v in pay), st[3], b)
    return st


def refresh(c, day):
    """Match every live sample of one day; the state kept in lab_match, a change logged as an event."""
    bills = day_bills(c, day)
    out = {}
    for s in samples(c, day=day):
        st, col, fin, _hi, b = judge(c, s, bills)
        bk = b["key"] if b else None
        old = c.execute("SELECT state, bkey, finding FROM lab_match WHERE sample_id=?", (s["id"],)).fetchone()
        if not old or old[0] != st or old[1] != bk or old[2] != fin:
            c.execute("INSERT OR REPLACE INTO lab_match (sample_id, bkey, state, color, finding, at) VALUES"
                      " (?,?,?,?,?,?)", (s["id"], bk, st, col, fin, stamp()))
            if not old or old[0] != st or old[1] != bk:
                add_event(c, "match", "server", s["id"], bk, value=st, detail=fin)
        out[s["id"]] = (st, col, fin, b)
    c.commit()
    return out


# ------------------------------------------------------------------------------------------------ the journey of one item
def events_for(c, sid=None, bk=None):
    q, a = [], []
    if sid:
        q.append("sample_id=?")
        a.append(sid)
    if bk:
        q.append("bkey=?")
        a.append(bk)
    if not q:
        return []
    return [dict(zip(("id", "sample_id", "bkey", "kind", "who", "at", "value", "detail"), r)) for r in c.execute(
        "SELECT id, sample_id, bkey, kind, who, at, value, detail FROM lab_event WHERE %s ORDER BY at, id"
        % " OR ".join(q), a)]


def last_of(evs, *kinds):
    x = [e for e in evs if e["kind"] in kinds]
    return x[-1] if x else None


def with_us_again(evs):
    """S1421 (his list, 17:24 16-Dec): reception said 'still with us' and nobody was given the report after that -- it
    stands above an earlier 'given'."""
    k = last_of(evs, "kept", "kept_undo")
    o = last_of(evs, "handed_over")
    return bool(k and k["kind"] == "kept" and not (o and o["id"] > k["id"]))


def _val(e):
    try:
        v = json.loads(e["value"] or "{}")
    except ValueError:
        v = {}
    return v if isinstance(v, dict) else {}


def _pick(outs):
    """The one a short line speaks of: what is expected first."""
    return sorted(outs.values(), key=lambda x: (x["due"] or "9", x["lab"]))[0] if outs else None


def place_of(evs):
    """S1425 (F-2260): what is sent out or still being made is kept by TEST in "outs" ({test code: its place}; "" = the whole
    bill, as every tap before S1425), and "left" holds the tests still to come after the rest was given.
    S1421 (his 17:34, 16-Dec): where a report is, from the taps in their order -- {"over": given whole, "proc": still being made
    ({"lab": the outside lab's name or "" for ours, "due": the day it is expected, "new", "ev"}), "back": at the counter,
    "part": the rest was given, this is still to come}."""
    p = {"over": None, "proc": None, "back": None, "part": None, "made": None, "outs": {}, "left": [], "came": []}
    was = (None, {})

    def clear(codes):                                                      # these tests came back; what is left outside
        p["came"] = p["came"] + [str(x) for x in codes] if codes else []   # none named: the whole report
        p["outs"] = {k: v for k, v in p["outs"].items() if k and k not in codes} if codes else {}
        p["proc"] = _pick(p["outs"])
    for e in evs:
        k, v = e["kind"], None
        if k == "handed_over":
            was = (p["proc"], p["outs"])
            p.update(over=e, proc=None, back=None, part=None, made=None, outs={}, left=[], came=[])
        elif k == "part_left":                                             # the same tap: one test of it is still to come
            v = _val(e)
            p.update(over=None, proc=was[0], outs=was[1], part=p["over"] or e, left=[str(x) for x in v.get("codes") or []])
        elif k == "kept":
            was = (p["over"], {})
            p.update(over=None, proc=None, outs={}, back=e, made=None, came=[])
        elif k == "kept_undo":
            if p["back"] and p["back"]["kind"] == "kept":
                p.update(over=was[0] if was[0] and was[0].get("kind") == "handed_over" else None, back=None)
        elif k == "out_back":
            p.update(over=None, back=e, made=None)
            clear(_val(e).get("tests"))
        elif k == "made":                                                  # S1422 (his 18:11): written or printed in our lab, not yet handed
            p.update(over=None, back=None, made=e)
            clear(_val(e).get("tests"))
        elif k in ("lab_handed", "rec_received") and p["made"]:
            p.update(back=e, made=None)
        elif k == "in_lab" or (k == "srl_sent" and e["value"]):
            v = _val(e)
            codes = [str(x) for x in v.get("tests") or []]
            if p["over"]:
                p["part"] = p["over"]
            p["came"] = [x for x in p["came"] if codes and x not in codes]
            stay = bool(p["back"] and p["came"] and not p["part"])         # another test of it is at the counter
            one = {"lab": v.get("lab") or "", "due": v.get("due") or None, "new": True, "ev": e,
                   "sent": "" if v.get("said") else e["at"][:10], "what": v.get("what") or ""}
            outs = dict((x, y) for x, y in p["outs"].items() if x) if codes else {}
            outs.update(dict((x, one) for x in codes or [""]))
            p.update(over=None, back=p["back"] if stay else None, made=None, outs=outs, proc=_pick(outs))
        elif k == "srl_sent" and not p["over"]:                            # the old tap: Agilus, no day with it
            p["proc"] = {"lab": "Agilus", "due": None, "new": False, "ev": e, "sent": e["at"][:10], "what": ""}
    return p


OUT_LABS = "MDC,Agilus,Charak"                                            # S1427: his 20:00, 16-Dec: cultures to MDC, sometimes Charak


def out_labs():
    """The outside labs on the form (setting lab.out.labs)."""
    return [x.strip()[:20] for x in str(setting_fin("lab.out.labs", OUT_LABS) or OUT_LABS).split(",") if x.strip()]


DOCTOR_REPORTS = r"FNAC|F\.N\.A\.C|FINE NEED|\bPAP\b|BIOPSY|HISTOPATH|\bHPE\b"          # setting lab.doctor.reports
_DOC = {"t": 0.0, "rx": None}


def _own(name):
    """S1472: a test is judged by Labmate's name, never by the word he gave it for the cards."""
    import lab_one_exam as X
    return X.own(name)


def doc_tests(tests):
    """S1422 (his 18:11, 16-Dec): the tests Dr Bhawna reports herself, outside Labmate -- FNAC, PAP smear, biopsy."""
    if not tests:
        return []
    import time as _t
    if _DOC["rx"] is None or _t.time() - _DOC["t"] > 60:
        try:
            _DOC["rx"] = re.compile(str(setting_fin("lab.doctor.reports", "") or DOCTOR_REPORTS), re.I)
        except re.error:
            _DOC["rx"] = re.compile(DOCTOR_REPORTS, re.I)
        _DOC["t"] = _t.time()
    return [t[1] for t in tests if _DOC["rx"].search("%s" % _own(t[1]))]


def doc_waits(d):
    """Dr Bhawna's own report of this sample is still to be written: registered, not ready, not outside, not given."""
    return bool(d["doc"] and not d["over"] and not d["back"] and not d["made"] and not (d["proc"] and d["proc"]["lab"]) and
                (not d["printed"] or d["part"] or len(d["doc"]) < len(d["tests"])))


# S1425_LAB_TEST_STILL_TO_COME (NK Pathology, session 728, 16-Dec-2026) -- F-2260: when a report is given, a culture or an
# outside test Labmate holds no result for stays on the list BY ITSELF (until now a question asked, and a wrong OK lost it).
# Labmate leaves the result line of a test not done EMPTY; a long result stands there as the words 'Patient report'.
def held_codes(c, source, refno):
    """The codes of one bill whose result line in Labmate has something in it; None = Labmate's result lines of this bill are not here."""
    if not has(c, "lm_results"):
        return None
    rows = c.execute("SELECT code, value FROM lm_results WHERE source=? AND refno=?", (source, refno)).fetchall()
    return set(x[0] for x in rows if ("%s" % (x[1] or "")).strip()) if rows else None


def _held(code, held):
    """A result is held for this test: its own line, or (a subgroup billed whole) a line under it; a package: every slow member's."""
    if code.startswith("G00"):
        mem = [m for m in (_TM["members"].get(code) or []) if m]
        return bool(held & set(mem)) if mem else True
    return any(x == code or x.startswith(code) for x in held)


def is_slow(t):
    return bool(t[3] or (t[2] or 0) > 24 or is_variable([t]))


def still_to_come(c, d):
    """([(code, name)] of the tests whose report is not here yet -- they stay on the list when the rest is given; sure?).
    sure is False when Labmate's result lines of the bill are not here: then the page asks, as before S1425."""
    names = dict((t[0], t[1]) for t in d["tests"])
    left = [k for k in d["outs"] if k in names]
    at_hand = (d["back"] and d["back"]["kind"] != "kept") or d["made"]
    if d["part"] or (at_hand and not d["came"]):                           # what was left is given now, or the whole report came
        return [(k, names[k]) for k in left] if at_hand else [], True
    sure = True
    rest = [t for t in d["tests"] if t[0] not in left and t[0] not in d["came"]]
    slow = [t for t in rest if is_slow(t)]
    held = held_codes(c, d["bill"]["source"], d["bill"]["refno"]) if d["bill"] and slow else set()
    if held is None and not at_hand:
        sure = False
    else:
        left += [t[0] for t in slow if t[1] in d["doc"] or not _held(t[0], held or set())]   # Dr Bhawna's own are never in Labmate
    if at_hand and not d["printed"]:                                       # one test's paper is here, the others are not even printed
        left += [t[0] for t in rest if t[0] not in left]
    if len(left) >= len(d["tests"]):                                       # nothing else is on the bill: the paper given is this one
        return [], not (d["proc"] and d["proc"]["new"])
    return [(k, names[k]) for k in left], sure


def _came_in_lab(c, d):
    """The tests left back were made in OUR lab and are ready: each holds its result now and the report was printed after the rest was given."""
    b, e = d["bill"], d["part"]
    if not b or not d["left"] or (d["proc"] and d["proc"]["lab"]) or not has(c, "lm_activity"):
        return None
    held = held_codes(c, b["source"], b["refno"])
    if not held or not all(_held(x, held) for x in d["left"]):
        return None
    r = c.execute("SELECT MIN(at) FROM lm_activity WHERE source=? AND refno=? AND act IN ('P','DP') AND at>?",
                  (b["source"], b["refno"], e["at"])).fetchone()
    return dict(e, kind="made", at=r[0]) if r and r[0] else None


def _tests_of_tap(c, sid, bk, codes):
    """The tests ticked on the form, as this bill has them: ([codes], their names); every test ticked, or none named = the whole bill."""
    if not codes:
        return [], ""
    d = item_of(c, sid, bk)
    names = [(t[0], t[1]) for t in (d or {"tests": []})["tests"]]
    got = [x for x in names if x[0] in [str(z) for z in codes]]
    if not got:
        raise ValueError("कौन सा टेस्ट?")
    return ([], "") if len(got) == len(names) else ([x[0] for x in got], ", ".join(x[1] for x in got))


def _back_value(c, sid, bk, tests):
    codes, what = _tests_of_tap(c, sid, bk, tests)
    return json.dumps({"tests": codes, "what": what}, ensure_ascii=False) if codes else None


def out_groups(d):
    """What is outside or still being made, one line for each place: [{"lab", "due", "sent", "what", "codes"}], the first expected first."""
    by = {}
    for k, v in d["outs"].items():
        g = by.setdefault((v["lab"], v["due"]), dict(v, codes=[], names=[]))
        if k:
            g["codes"].append(k)
            g["names"] += [t[1] for t in d["tests"] if t[0] == k]
    return sorted(by.values(), key=lambda x: (x["due"] or "9", x["lab"]))


def set_made(c, who, sid, bk, tests=None):
    """The report is ready in our lab -- Dr Bhawna's own is written, or Agilus's is printed from its portal; next: to reception."""
    if not sid and not bk:
        raise ValueError("रिपोर्ट नहीं मिली")
    add_event(c, "made", who, sid, bk, value=_back_value(c, sid, bk, tests))
    c.commit()


def expected(d):
    """The day a report still being made is expected ('YYYY-MM-DD'), or None when no day is fixed."""
    if d["proc"] and d["proc"]["due"]:
        return d["proc"]["due"]
    return d["due"].date().isoformat() if d["due"] else None


def overdue(d):
    """A report outside, or with a day of its own, that has not come by that day."""
    x = expected(d)
    return bool((d["proc"] or d["part"]) and x and x < today())


def slow_tests(d):
    """(the tests that take more than a day, go outside or have no fixed time; how many others the bill has)."""
    slow = [t[1] for t in d["tests"] if t[3] or (t[2] or 0) > 24 or is_variable([t])]
    return slow, len(d["tests"]) - len(slow)


def set_place(c, who, sid, bk, lab, due, said=None, tests=None):
    """The report is still being made: in an outside lab, or ours ('') -- and the day it is expected; which tests of it (S1425)."""
    if not sid and not bk:
        raise ValueError("रिपोर्ट नहीं मिली")
    lab = re.sub(r"[^\w .&-]", "", (lab or "").strip())[:20]
    try:
        x = dt.date.fromisoformat(str(due or ""))
    except ValueError:
        raise ValueError("रिपोर्ट किस तारीख तक आएगी?")
    t = dt.date.fromisoformat(today())
    if not t <= x <= t + dt.timedelta(days=60):
        raise ValueError("आज या आगे की तारीख लिखें")
    v = {"due": x.isoformat()}
    if lab:
        v["lab"] = lab
    if said:
        v["said"] = said
    codes, what = _tests_of_tap(c, sid, bk, tests)
    if codes:
        v.update(tests=codes, what=what)
    add_event(c, "srl_sent" if lab else "in_lab", who, sid, bk, value=json.dumps(v, ensure_ascii=False))
    c.commit()


def part_left(c, who, sid, bk, what="", codes=None):
    """Said with the hand-over: one test of this report is still to come."""
    v = {"what": what}
    if codes:
        v["codes"] = list(codes)
    add_event(c, "part_left", who, sid, bk, value=json.dumps(v, ensure_ascii=False))
    c.commit()


def set_back(c, who, sid, bk, tests=None):
    """The report is at the counter, to be given."""
    if not sid and not bk:
        raise ValueError("रिपोर्ट नहीं मिली")
    add_event(c, "out_back", who, sid, bk, value=_back_value(c, sid, bk, tests))
    c.commit()


def paid_at_giving(evs):
    """How the patient's balance was taken when the report was given before ('cash' / 'upi'), or None: never asked twice."""
    for e in reversed([x for x in evs if x["kind"] == "handed_over"]):
        try:
            how = json.loads(e["value"] or "{}").get("bal")
        except ValueError:
            how = None
        if how in ("cash", "upi"):
            return how
    return None


def items(c, day, matched=None):
    """Every sample of the day on the journey: reception's entries (matched or not) + Labmate's daily-series bills of
    the lab PC that no entry claims. Each a dict with its whole state -- the one source for every page."""
    bills = day_bills(c, day)
    matched = matched if matched is not None else refresh(c, day)
    out, taken = [], set()
    for s in samples(c, day=day):
        st, col, fin, b = matched.get(s["id"]) or ("waiting", "grey", "Labmate entry pending", None)
        if b:
            taken.add(b["key"])
        out.append(_item(c, s, b, st, col, fin))
    for k, bl in bills.items():
        for b in bl:
            if b["key"] not in taken:
                out.append(_item(c, None, b, "no_entry", "amber", "Not entered at reception", ))
    out.sort(key=lambda x: (as_int(x["lab_no"]) or 0, x["sid"] or 0))
    return out


def _origin(c, s, b):
    if s:
        if s["kind"] != "lab":
            return KIND_EN[s["kind"]]
        f = family_of(s["slip_no"], books(c))
        return f[0] if f else "Lab"
    if b:
        f = family_of(b.get("req"), books(c)) if b.get("req") else None
        if f:
            return f[0]
        co = ("%s" % (b.get("company") or "")).upper()
        if "AYUSH" in co:
            return "Ayushman"
        if "TPA" in co or "CASHLESS" in co:
            return "TPA"
        if "DTH" in co:
            return "DTH"
        if s is None and not b.get("req"):                                 # was S1309: a self-paying bill with no slip --
            f = centre_of_ref(b.get("refby"), b.get("company"))            # the centre its referring doctor names
            if f:
                return f
        return "Lab"
    return "Lab"


def no_name(s):
    """S1418: what a sample is called until Labmate gives the patient's name: its slip or its IPD number, never a dash."""
    return ("Slip %s" % s["slip_no"]) if s and s.get("slip_no") else (("IPD %s" % s["ipd_no"]) if s and s.get("ipd_no") else "")


def _item(c, s, b, state, color, finding):
    bk = b["key"] if b else None
    evs = events_for(c, s["id"] if s else None, bk)
    ent_t, ent_login = entry_info(c, b["source"], b["refno"]) if b else (None, None)
    fp, printed, edits = print_info(c, b["source"], b["refno"]) if b else (None, False, 0)
    tests = tests_of(c, b["source"], b["refno"]) if b else []
    rt = [x for x in ((parse_t(s["at"]) if s else None), ent_t) if x is not None]
    received = min(rt) if rt else (parse_t((b or {}).get("bill_date")) if b else None)   # whichever came first
    urgent = bool(s["urgent"]) if s else False
    hours = max([t[2] for t in tests] or [DEFAULT_HOURS])
    # S1408: a bill with no test on it is an entry to finish, never a late report; FNAC / PAP / biopsy have no fixed time
    no_test = bool(b) and not tests and not printed and has(c, "bill_tests")
    variable = is_variable(tests)
    due = None if (no_test or variable) else due_at(received, hours, urgent)
    ok = last_of(evs, "lab_ok", "lab_notok")
    lab_ok = ok is not None and ok["kind"] == "lab_ok"
    handed = last_of(evs, "lab_handed")
    rec = last_of(evs, "rec_received")
    pl = place_of(evs)
    over, proc, back, part, made = pl["over"], pl["proc"], pl["back"], pl["part"], pl["made"]
    srl_sent = proc["ev"] if proc and proc["lab"] else None
    signed = last_of(evs, "signed", "sign_back")
    n = now()
    late = mins(n, due) if (due and not printed and not over and not back and not part and not made and not (proc and proc["new"])) else None
    d = {"sid": s["id"] if s else None, "bkey": bk, "day": (s or {}).get("day") or ((b or {}).get("bill_date") or "")[:10],
         "lab_no": (s or {}).get("lab_no") or norm_num((b or {}).get("srlno")), "sample": s, "bill": b,
         "name": (b or {}).get("name") or no_name(s), "kind": s["kind"] if s else None, "origin": _origin(c, s, b),
         "state": state, "color": color, "finding": finding, "events": evs, "entry_at": ent_t, "entry_login": ent_login,
         "first_print": fp, "printed": printed, "edits_after_print": edits, "tests": tests, "hours": hours,
         "received": received, "urgent": urgent, "due": due, "late_min": late if (late is not None and late > 0) else None,
         "soon": (late is not None and -ALERT_LAB_AMBER <= late <= 0), "ok_ev": ok, "lab_ok": lab_ok,
         "handed": handed, "rec": rec, "over": over, "srl_sent": srl_sent, "signed": signed,
         "proc": proc, "back": back, "part": part, "made": made, "doc": doc_tests(tests), "outs": pl["outs"], "left": pl["left"],
         "came": pl["came"],
         "sent_out": any(t[3] for t in tests),                  # S1291 (F-2150): the masters' SRL flag only
         "no_test": no_test, "variable": variable,
         "balance": (s or {}).get("balance") or 0}
    if proc and proc["lab"] and not proc["new"] and printed and not (over or back or made):
        slow, quick = slow_tests(d)
        if slow and quick:                                                 # S1423: the rest is printed, the test sent out is not back
            d["proc"] = dict(proc, new=True)
    if part and d["left"] and not (over or back or made):                  # S1425: the culture we made ourselves is printed
        m = _came_in_lab(c, d)
        if m:
            h = [e for e in evs if e["kind"] in ("lab_handed", "rec_received") and e["id"] > part["id"] and e["at"] >= m["at"]]
            d.update(part=None, proc=None, outs={}, left=[], came=[], late_min=None, **({"back": h[-1]} if h else {"made": m}))
    d["status"] = status_of(d)
    d["backlog_given"] = False                                             # was S1336: a printed report before the cut counts as
    d["kept"] = False                                                      # given, unless kept
    try:
        d["kept"] = with_us_again(d["events"])             # S1421: printed or not (an FNAC is never 'printed' in Labmate)
        if (d["day"] or "9") < backlog_cut() and (d["printed"] or d["handed"] or d["rec"]) and not (
                d["back"] or d["part"] or d["made"] or (d["proc"] and d["proc"]["new"])):
            if not d["over"] and not d["kept"]:
                o = _bk_over(d["day"])
                o["sample_id"], o["bkey"] = d["sid"], d["bkey"]
                d["over"] = o
                d["backlog_given"] = True
                d["late_min"] = None
                d["status"] = status_of(d)
    except Exception:                                                      # noqa: BLE001
        pass
    return d


def rng(a, b):
    """The normal range as Labmate prints it; its own fillers ('Words', 'Comment') are no range."""
    a, b = [("" if ("%s" % (x or "")).strip().lower() in ("words", "comment") else ("%s" % (x or "")).strip()) for x in (a, b)]
    return "%s–%s" % (a, b) if a and b else a or b


VARIABLE_TAT = r"FNAC|F\.N\.A\.C|FINE NEED|\bPAP\b|PAP SMEAR|BIOPSY|HISTOPATH|\bHPE\b|CYTOLOGY"   # setting lab.variable.tat
_VAR = {"t": 0.0, "rx": None}


def is_variable(tests):
    """A test with no fixed report time (FNAC, PAP smear, biopsy) is on the bill."""
    if not tests:
        return False
    import time as _t
    if _VAR["rx"] is None or _t.time() - _VAR["t"] > 60:
        try:
            _VAR["rx"] = re.compile(str(setting_fin("lab.variable.tat", "") or VARIABLE_TAT), re.I)
        except re.error:
            _VAR["rx"] = re.compile(VARIABLE_TAT, re.I)
        _VAR["t"] = _t.time()
    return any(_VAR["rx"].search("%s" % _own(t[1])) for t in tests)


def status_of(d):
    """The report's status on every reception row: (code, hindi words, extra)."""
    if d["over"]:
        v = json.loads(d["over"]["value"] or "{}")
        return ("given", "दी ✓", "%s %s" % (v.get("to") or "", (v.get("time") or d["over"]["at"][11:16])))
    if d["back"]:
        return ("at_rec", "रिसेप्शन पर", "")
    if d["made"]:
        return ("printed", "तैयार — लैब से लेनी है", "")
    if d["doc"] and not d["proc"] and not d["printed"]:
        return ("out", "Dr Bhawna के पास", "")
    if d["part"] or (d["proc"] and d["proc"]["new"] and not d["printed"]):
        labs = ", ".join(sorted(set(g["lab"] for g in out_groups(d) if g["lab"]))) or (d["proc"] or {}).get("lab")
        return ("out", ("%s में" % labs) if labs else "लैब में", ("रिपोर्ट %s तक" % dm(expected(d))) if expected(d) else "")
    if d["rec"] or d["handed"]:
        return ("at_rec", "रिपोर्ट आ गई", "")
    if d["printed"]:
        return ("printed", "छपी · चेक करें" if not d["lab_ok"] else "छपी · चेक ✓", "")
    if d["late_min"]:
        return ("late", "लैब में", "देर %s" % dur_hi(d["late_min"]))
    return ("lab", "लैब में", "")


def timeline(d):
    """The per-sample timeline (mock-up v6, 'One sample's timeline') -> [(time, what)] in English."""
    out = []
    s = d["sample"]
    if s:
        pay = ("no money (DTH)" if s["kind"] != "lab" else " · ".join(
            "%s %s" % (n, inr(v)) for n, v in (("cash", s["cash"]), ("UPI", s["upi"]), ("balance", s["balance"])) if v)
               or "no money entered")
        num = ("slip %s" % s["slip_no"]) if s["slip_no"] else ("IPD %s" % s["ipd_no"])
        out.append((parse_t(s["at"]), "Received · %s · %s%s · %s%s" % (
            s["who"] or "", num, (" · R-%s" % s["receipt_no"]) if s.get("receipt_no") else "",
            "Urgent · " if s["urgent"] else "", pay)))
    if d["bill"]:
        out.append((d["entry_at"], "Labmate entry · login %s · %s" % (d["entry_login"] or "?", d["finding"])))
    if d["first_print"]:
        out.append((d["first_print"], "Printed · %s" % ("%d edit(s) after print" % d["edits_after_print"]
                                                          if d["edits_after_print"] else "no edit after print")))
    for e in d["events"]:
        t = parse_t(e["at"])
        k = e["kind"]
        if k == "corrected":
            out.append((t, "Corrected at reception · %s · %s" % (e["who"], e["value"])))
        elif k in ("lab_ok", "lab_notok"):
            out.append((t, "Lab checked %s · %s" % ("OK" if k == "lab_ok" else "Not OK", e["who"])))
        elif k == "lab_handed":
            out.append((t, "Lab handed · %s%s" % (e["who"], " · PS used" if e["value"] == "ps" else "")))
        elif k == "rec_received":
            out.append((t, "Reception received · %s" % e["who"]))
        elif k == "srl_sent":
            v = _val(e)
            out.append((t, "%s%s %s%s · %s" % (("%s: " % v["what"]) if v.get("what") else "", "At" if v.get("said") else "Sent to",
                                             v.get("lab") or "Agilus",
                                             (" · expected %s" % dm(v["due"])) if v.get("due") else "", e["who"])))
        elif k == "in_lab":
            v = _val(e)
            out.append((t, "%sStill being made in the lab%s · %s" % (("%s: " % v["what"]) if v.get("what") else "", (" · expected %s" % dm(v["due"])) if v.get("due") else "", e["who"])))
        elif k == "made":
            w = _val(e).get("what")
            out.append((t, "%sReport ready in the lab · %s" % (("%s: " % w) if w else "", e["who"])))
        elif k in ("out_back", "kept"):
            w = _val(e).get("what")
            out.append((t, "%sReceived at reception · %s" % (("%s: " % w) if w else "", e["who"])))
        elif k == "handed_over":
            v = json.loads(e["value"] or "{}")
            out.append((t, "Handed over · to %s · %s%s" % (v.get("to") or "?", e["who"],
                                                          (" · balance %s" % v.get("bal")) if v.get("bal") else "")))
        elif k == "part_left":
            out.append((t, "Only a part given: %s still to come" % (_val(e).get("what") or "the rest")))
        elif k in ("signed", "sign_back"):
            out.append((t, "Dr Bhawna · %s" % ("signed" if k == "signed" else "sent back")))
        elif k == "test_is":                                               # S1469
            v = _val(e)
            out.append((t, ("%s is really %s" % (v.get("was") or "The test", v["name"]) if v.get("name") else "The test is as Labmate has it") + " · %s" % e["who"]))
        elif k == "cancelled":
            out.append((t, "Entry cancelled · %s" % e["who"]))
    out = [x for x in out if x[0] is not None] + [x for x in out if x[0] is None]
    out.sort(key=lambda x: x[0] or dt.datetime.max.replace(tzinfo=IST))
    if not d["over"]:
        out.append((None, "Handed over · waiting"))
    return out


# ------------------------------------------------------------------------------------------------ taps
def _handed_already(c, sid, bk, value):
    """S1443: this report was handed to reception and nothing has happened to it since -- a second tap would count a second PS. Not
    when PS is said only now, and not when the report was printed again, sent back, corrected or brought back after it."""
    evs = [e for e in events_for(c, sid, bk) if e["kind"] not in ("match", "rec_received", "signed", "bal_taken", "crit_called", "rep_ok", "test_is")]
    if not evs or evs[-1]["kind"] != "lab_handed" or (value == "ps" and evs[-1]["value"] != "ps"):
        return False
    bk = bk or _match_key(c, sid)
    src, _, ref = (bk or "").partition("|")
    return not (ref and has(c, "lm_activity") and c.execute("SELECT 1 FROM lm_activity WHERE source=? AND refno=? AND act IN ('P','DP') AND at>?"
                                                            " LIMIT 1", (src, ref, evs[-1]["at"])).fetchone())


def lab_tap(c, who, kind, sid=None, bk=None, value=None):
    """The lab's taps: lab_ok . lab_notok . lab_handed (value 'ps' when a pre-signed sheet was used) . srl_sent;
    reception's rec_received; Dr Bhawna's signed / sign_back."""
    if kind not in ("lab_ok", "lab_notok", "lab_handed", "srl_sent", "rec_received", "signed", "sign_back"):
        raise ValueError("unknown tap")
    if not sid and not bk:
        raise ValueError("सैंपल नहीं मिला")
    if sid and not sample(c, sid):
        raise ValueError("सैंपल नहीं मिला")
    if kind == "lab_handed" and _handed_already(c, sid, bk, value):
        return                                                             # S1443: the same tap again, from a page left open
    add_event(c, kind, who, sid, bk, value=value)
    if kind == "lab_handed" and value == "ps":
        c.execute("INSERT INTO lab_ps (place, kind, qty, sample_id, bkey, who, at) VALUES ('lab','used',1,?,?,?,?)",
                  (sid, bk, who, stamp()))
    c.commit()


def hand_over(c, who, sid, to, time_hm=None, bal_how=None, bk=None, staff_for_balance=None):
    """Reception hands the report over, to whom by name; a centre's balance goes onto that staff's account; a lab
    counter balance asks cash / UPI / not taken (not taken -> the owner's list)."""
    to = (to or "").strip()
    if not to:
        raise ValueError("किसे दी?")
    s = sample(c, sid) if sid else None
    bal = (s or {}).get("balance") or 0
    v = {"to": to}
    took = paid_at_giving(events_for(c, sid, bk))
    if time_hm:
        if not re.fullmatch(r"\d{1,2}:\d{2}", time_hm):
            raise ValueError("समय सही नहीं")
        v["time"] = time_hm
    if s and bal and s["kind"] == "lab":
        fam = (family_of(s["slip_no"], books(c)) or ("Lab counter",))[0]
        if took:
            v["bal"] = took
        elif fam == "Lab counter" or to == "मरीज़":
            if bal_how not in ("cash", "upi", "not_taken"):
                raise ValueError("Balance: cash / UPI / नहीं लिया?")
            v["bal"] = bal_how
        else:
            v["bal"] = "staff"
            held = c.execute("SELECT SUM(amount) FROM staff_balance WHERE kind='owed' AND sample_id=?", (sid,)).fetchone()[0] or 0
            if held < bal - BAL_MIN:
                c.execute("INSERT INTO staff_balance (staff, sample_id, amount, kind, who, at, note) VALUES"
                          " (?,?,?,'owed',?,?,?)", (to, sid, round(bal - held, 2), who, stamp(), fam))
    d = item_of(c, sid, bk)
    left = still_to_come(c, d)[0] if d else []                             # S1425: judged before the hand-over is written
    if not last_of(events_for(c, sid, bk), "rec_received", "lab_handed"):
        add_event(c, "rec_received", who, sid, bk)
    add_event(c, "handed_over", who, sid, bk, value=json.dumps(v, ensure_ascii=False))
    if left:
        part_left(c, who, sid, bk, ", ".join(x[1] for x in left), [x[0] for x in left])
        v = dict(v, left=", ".join(x[1] for x in left))
    c.commit()
    return v


# S1418 (his 16:51, 16-Dec): money a staff member brings is ALWAYS one patient's. Until now 'जमा' took one sum against the
# person: no patient on the statement, and that patient's own balance stayed open.
def owed_left(c):
    """{(staff, sample id or None): what he still holds for that patient}; an old deposit that names no patient is taken off
    the oldest first."""
    own, loose = {}, {}
    for st, sid, a, k in c.execute("SELECT staff, sample_id, amount, kind FROM staff_balance ORDER BY id"):
        if k == "owed":
            own[(st, sid)] = own.get((st, sid), 0) + (a or 0)
        elif sid and (st, sid) in own:
            own[(st, sid)] -= a or 0
        else:
            loose[st] = loose.get(st, 0) + (a or 0)
    for st, a in loose.items():
        for key in sorted((x for x in own if x[0] == st), key=lambda x: x[1] is not None):
            cut = min(a, max(0, own[key]))
            own[key] -= cut
            a -= cut
    return {k: round(v, 2) for k, v in own.items()}


def _match_key(c, sid):
    m = c.execute("SELECT bkey FROM lab_match WHERE sample_id=?", (sid,)).fetchone() if sid else None
    return m[0] if m and m[0] else None


def _patient_row(c, sid, was, due):
    """The line of a patient whose money reception's own entry holds (Labmate has no balance on the bill, or no bill)."""
    s = sample(c, sid) if sid else None
    it = item_of(c, sid) if s else None
    b = (it or {}).get("bill") or {}
    return {"bkey": (it or {}).get("bkey"), "day": s["day"] if s else "", "lab_no": s["lab_no"] if s else "",
            "name": (it or {}).get("name") or ("" if s else "Patient not recorded"), "net": b.get("net") or 0,
            "doctor": (b.get("refby") or (s or {}).get("book") or "").strip(), "lab_bal": was, "due": due}


def _held_by_staff(c):
    """The ledger's lines that sit on a staff member, without working out the whole ledger: only a bill whose report was
    handed to someone by name, or that the old-balances page gave to a staff member, can be one."""
    keys = set(k for (k,) in c.execute(
        "SELECT bkey FROM lab_event WHERE kind='handed_over' UNION SELECT m.bkey FROM lab_event e JOIN lab_match m ON"
        " m.sample_id=e.sample_id WHERE e.kind='handed_over' UNION SELECT bkey FROM lab_bal WHERE kind='bk_owed'") if k)
    since = (dt.date.fromisoformat(today()) - dt.timedelta(days=bal_days())).isoformat()
    bills = [b for b in _bal_bill_rows(c, since=since) if b["key"] in keys]
    marks = _bal_marks(c, [b["key"] for b in bills])
    rows = [_bal_row(c, b, marks, today()) for b in bills]
    return [r for r in rows if r["state"] == "open" and r["where"] == "staff"]


def staff_dues(c, L=None):
    """What each staff member still has to bring, patient by patient: the ledger's lines that sit on a staff member, and the
    balances of reception's own entries that Labmate does not show. {"key" (bill, or 's:<sample id>'), "staff", "row"}."""
    out = [{"key": r["bkey"], "staff": r["holder"], "row": r} for r in (_held_by_staff(c) if L is None else L["staff"])]
    for (st, sid), left in owed_left(c).items():
        if not sid or left <= BAL_MIN:
            continue
        if c.execute("SELECT 1 FROM lab_sample WHERE id=? AND cancelled_at IS NOT NULL", (sid,)).fetchone():
            continue
        bk = _match_key(c, sid)
        r = bal_of(c, bk) if bk else None
        if r and (r["state"] in ("open", "letgo") or r["taken"] > 0 or r.get("bk")):
            continue                                                       # the ledger carries it, or it was settled there
        out.append({"key": "s:%d" % sid, "staff": st, "row": _patient_row(c, sid, left, left)})
    out.sort(key=lambda x: (x["staff"], x["row"]["day"], as_int(x["row"]["lab_no"]) or 0))
    return out


def staff_paid(c, who, staff, sid, cash=None, upi=None, paid_on=None):
    """A staff member deposits ONE patient's balance; returns (paid, still left)."""
    s = sample(c, sid) if sid else None
    if not s:
        raise ValueError("किस मरीज़ का पैसा?")
    bk = _match_key(c, sid)
    r = bal_of(c, bk) if bk else None
    if r and r["state"] == "open":
        paid = bal_take(c, who, bk, cash=cash, upi=upi, staff=staff, paid_on=paid_on, from_who=staff)
        return paid, round(r["due"] - paid, 2)
    left = owed_left(c).get((staff, sid), 0)
    day = paid_on_ok({"day": s["day"]}, paid_on)
    cash, upi = money(cash), money(upi)
    tot = round(cash + upi, 2)
    if tot <= 0:
        raise ValueError("रकम लिखें")
    if tot > left + BAL_MIN:
        raise ValueError("इस मरीज़ का सिर्फ़ %s बाकी है" % inr(max(0, left)))
    c.execute("INSERT INTO staff_balance (staff, sample_id, amount, upi, paid_on, kind, who, at) VALUES (?,?,?,?,?,'paid',?,?)",
              (staff, sid, tot, upi or None, day, who, stamp()))
    add_event(c, "bal_taken", who, sid, bk, value=json.dumps({"cash": cash, "upi": upi, "staff": staff, "paid_on": day,
                                                             "left": round(left - tot, 2)}, ensure_ascii=False))
    c.commit()
    return tot, round(left - tot, 2)


def balances(c):
    out = {}
    for (st, k, a) in c.execute("SELECT staff, kind, SUM(amount) FROM staff_balance GROUP BY staff, kind"):
        out[st] = out.get(st, 0) + (a or 0) * (1 if k == "owed" else -1)
    return {k: round(v, 2) for k, v in out.items()}


# ------------------------------------------------------------------------------------------------ the PS sheets
def ps_state(c, place):
    d0 = today()
    m0 = d0[:7]
    q = c.execute
    issued = q("SELECT COALESCE(SUM(qty),0) FROM lab_ps WHERE place=? AND kind='issue'", (place,)).fetchone()[0]
    used = q("SELECT COALESCE(SUM(qty),0) FROM lab_ps WHERE place=? AND kind='used'", (place,)).fetchone()[0]
    spoilt = q("SELECT COALESCE(SUM(p.qty),0) FROM lab_ps p WHERE p.place=? AND p.kind='spoilt' AND NOT EXISTS (SELECT 1"
               " FROM lab_ps r WHERE r.ref_id=p.id AND r.kind='reject')", (place,)).fetchone()[0]
    last = q("SELECT at, qty FROM lab_ps WHERE place=? AND kind='issue' ORDER BY id DESC LIMIT 1", (place,)).fetchone()
    today_used = q("SELECT COALESCE(SUM(qty),0) FROM lab_ps WHERE place=? AND kind='used' AND at LIKE ?",
                   (place, d0 + "%")).fetchone()[0]
    month = {k: q("SELECT COALESCE(SUM(qty),0) FROM lab_ps WHERE place=? AND kind=? AND at LIKE ?",
                  (place, k, m0 + "%")).fetchone()[0] for k in ("used", "spoilt", "issue")}
    hand = issued - used - spoilt
    return {"place": place, "in_hand": hand, "used_today": today_used, "last_issue": last, "month": month,
            "issue_due": hand <= PS_ISSUE_AT}


def ps_spoilt_open(c):
    return [dict(zip(("id", "place", "who", "at", "note"), r)) for r in c.execute(
        "SELECT p.id, p.place, p.who, p.at, p.note FROM lab_ps p WHERE p.kind='spoilt' AND NOT EXISTS (SELECT 1 FROM"
        " lab_ps r WHERE r.ref_id=p.id AND r.kind IN ('approve','reject')) ORDER BY p.id")]


def ps_do(c, who, act, place=None, qty=None, note=None, ref_id=None):
    if act == "issue":
        if place not in PS_PLACES:
            raise ValueError("place")
        n = int(qty or 0)
        if not 1 <= n <= 500:
            raise ValueError("How many PS?")
        c.execute("INSERT INTO lab_ps (place, kind, qty, who, at, note) VALUES (?, 'issue', ?, ?, ?, ?)",
                  (place, n, who, stamp(), note))
    elif act == "spoilt":
        if place not in PS_PLACES:
            raise ValueError("place")
        c.execute("INSERT INTO lab_ps (place, kind, qty, who, at, note) VALUES (?, 'spoilt', 1, ?, ?, ?)",
                  (place, who, stamp(), (note or "")[:80]))
    elif act in ("approve", "reject"):
        r = c.execute("SELECT place FROM lab_ps WHERE id=? AND kind='spoilt'", (ref_id,)).fetchone()
        if not r:
            raise ValueError("not found")
        if c.execute("SELECT 1 FROM lab_ps WHERE ref_id=? AND kind IN ('approve','reject')", (ref_id,)).fetchone():
            raise ValueError("already decided")
        c.execute("INSERT INTO lab_ps (place, kind, qty, who, at, ref_id) VALUES (?,?,0,?,?,?)",
                  (r[0], act, who, stamp(), ref_id))
    else:
        raise ValueError("unknown")
    c.commit()


def ps_used_today(c, day=None):
    return [dict(zip(("at", "place", "sample_id", "bkey", "who"), r)) for r in c.execute(
        "SELECT at, place, sample_id, bkey, who FROM lab_ps WHERE kind='used' AND at LIKE ? ORDER BY at DESC",
        ((day or today()) + "%",))]


# ------------------------------------------------------------------------------------------------ alerts
def _clock(t):
    return t.strftime("%I:%M %p").lstrip("0").lower() if t else ""


def _doc(d):
    import lab_look as LK                                                  # noqa: PLC0415 -- it imports this module
    return LK.doc((d["bill"] or {}).get("refby"))


def alert_line(d, promised=True):
    """One patient on one line, for every alert: name · Lab No. · date, time · tests · promised time."""
    r = d["received"]
    tl = ", ".join(t[1] for t in d["tests"][:4])
    bits = [d["name"] or "—", "Lab No. %s" % d["lab_no"],
            ("%s, %s" % (dm(r.date().isoformat()), _clock(r))) if r else dm(d["day"]), tl, _doc(d),
            ("promised %s" % _clock(d["due"])) if promised and d["due"] else ""]
    return " · ".join(x for x in bits if x)


NOTEST_AFTER = 60               # minutes after the bill came in with no test on it


def raise_alerts(c, its):
    """Due + 30 min -> Dr Bhawna + reception; due + 1 h -> the owner; no test in Labmate an hour after the bill -> Dr
    Bhawna. S1485 (D1549): a slip or IPD that differs, a Req. No on a DTH indoor bill: the lab's own list (lab_correct), no alert. One row per key, never twice. S1408: a report sent to Agilus is never late here."""
    n = 0
    for d in its:
        key = "s%s" % d["sid"] if d["sid"] else "b%s" % d["bkey"]
        who = "Lab No. %s · %s · %s" % (d["lab_no"], d["name"] or "—", d["origin"])
        away = d["srl_sent"] or d["sent_out"]
        if d["late_min"] and not away and d["late_min"] >= ALERT_TELL:
            for to in ("bhawna", "reception"):
                n += _alert(c, "%s|late|%s" % (key, to), d, "amber", to, alert_line(d))
        if d["late_min"] and not away and d["late_min"] >= ALERT_OWNER:
            n += _alert(c, "%s|late1h|owner" % key, d, "red", "owner", alert_line(d))
        if d["no_test"] and not d["over"] and d["received"] and mins(now(), d["received"]) >= NOTEST_AFTER:
            n += _alert(c, "%s|notest|bhawna" % key, d, "amber", "bhawna", alert_line(d))
        if d["urgent"] and d["sid"] and not d["printed"]:
            n += _alert(c, "%s|urgent|bhawna" % key, d, "info", "bhawna", alert_line(d))
    c.commit()
    return n


def item_of(c, sid=None, bk=None):
    """One sample's whole state by its reception entry or its Labmate bill, or None (S1408: what an alert is about)."""
    m = c.execute("SELECT sample_id, bkey, state, color, finding FROM lab_match WHERE %s" % (
        "sample_id=?" if sid else "bkey=?"), (sid or bk,)).fetchone()
    s = sample(c, sid or m[0]) if (sid or (m and m[0])) else None
    if not bk and m:
        bk = m[1]
    b = None
    if bk and "|" in bk:
        src, ref = bk.split("|", 1)
        r = c.execute("SELECT bill_date FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
        for bl in (day_bills(c, (r[0] or "")[:10], src) if r and r[0] else {}).values():
            for x in bl:
                if x["key"] == bk:
                    b = x
    if not s and not b:
        return None
    st = (m[2], m[3], m[4]) if m else (("no_entry", "amber", "") if b else ("waiting", "grey", "Labmate entry pending"))
    return _item(c, s, b, *st)


def alert_done(c, a):
    """True when what this alert was about is over: printed, handed over, sent to Agilus, its test entered, its balance
    closed, its entry put right. (Seen stays the doctor's own tap.)"""
    k, bk = a["akey"] or "", a["bkey"]
    if k.startswith("bal|"):
        r = bal_of(c, bk) if bk else None
        if r is None:                                      # a cancelled bill owes nothing; one not in our copy stays open
            src, _, ref = (bk or "").partition("|")
            x = c.execute("SELECT cancelled FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
            return bool(x and x[0])
        return r["state"] != "open" or r["due"] <= BAL_MIN
    if k.startswith("miss|"):                              # S1605: a missed entry -- over once entered, or the bill cancelled
        src, _, ref = (bk or "").partition("|")
        if not c.execute("SELECT 1 FROM bills WHERE source=? AND refno=? AND COALESCE(cancelled,0)=0", (src, ref)).fetchone():
            return True
        return bool(has(c, "lab_match") and has(c, "lab_sample") and c.execute(
            "SELECT 1 FROM lab_match m JOIN lab_sample s ON s.id=m.sample_id WHERE m.bkey=? AND s.cancelled_at IS NULL", (bk,)).fetchone())
    if k.startswith("pre|"):
        if not has(c, "lab_collect"):
            return False
        r = c.execute("SELECT state FROM lab_collect WHERE id=?", (as_int(k.split("|")[1]) or 0,)).fetchone()
        return r is None or r[0] not in ("here", "sent", "taken")
    if k.startswith("home|"):
        if not has(c, "lab_collect"):
            return False
        p = k.split("|")
        r = c.execute("SELECT state FROM lab_collect WHERE kind='home' AND booking_id=? ORDER BY id DESC LIMIT 1",
                      (as_int(p[1]) or 0,)).fetchone()
        if has(c, "lab_booking"):
            x = c.execute("SELECT state FROM lab_booking WHERE id=?", (as_int(p[1]) or 0,)).fetchone()
            if x is None or x[0] == "cancelled":
                return True
        st = r[0] if r else "cancelled"
        return {"allot": st != "cancelled", "seen": st in ("seen", "taken", "arrived"),
                "late": st in ("taken", "arrived")}.get(p[2] if len(p) > 2 else "", False)
    sid = a["sample_id"]
    if sid:
        r = c.execute("SELECT cancelled_at FROM lab_sample WHERE id=?", (sid,)).fetchone()
        if r is None or r[0]:
            return True
    d = item_of(c, sid, bk)
    if d is None:
        return True                                        # the bill was cancelled or taken off the day
    if "|differs|" in k or "|wrong|" in k:
        return True                                        # S1485: the lab's own list has it (lab_correct)
    if d["printed"] or d["over"] or d["handed"] or d["back"] or d["made"]:
        return True
    if "|notest|" in k:
        return not d["no_test"]
    if "|urgent|" in k:
        return not d["urgent"]
    if "|late|" in k or "|late1h|" in k:
        return not d["late_min"] or bool(d["srl_sent"] or d["sent_out"])
    return False


def clear_alerts(c):
    """S1408: every open alert whose matter is over is closed by the server (seen_by 'auto'). Returns how many."""
    c.commit()                                             # every alert is judged first, with nothing held; then one short
    over = []                                              # write (the first install, 14:26 16-Dec: the database stood locked)
    for aid, akey, sid, bk in c.execute("SELECT id, akey, sample_id, bkey FROM lab_alert WHERE seen_at IS NULL").fetchall():
        try:
            if alert_done(c, {"akey": akey, "sample_id": sid, "bkey": bk}):
                over.append((stamp(), aid))
        except Exception:                                                  # noqa: BLE001 -- in doubt it stays open
            pass
    n = 0
    if over:
        n = c.executemany("UPDATE lab_alert SET seen_at=?, seen_by='auto' WHERE id=? AND seen_at IS NULL", over).rowcount or 0
        c.commit()
    return n


def cleared_today(c, to):
    """The alerts the server closed by itself today, newest first."""
    return [dict(zip(("id", "akey", "sample_id", "bkey", "text", "at", "seen_at"), r)) for r in c.execute(
        "SELECT id, akey, sample_id, bkey, text, at, seen_at FROM lab_alert WHERE to_whom=? AND seen_by='auto' AND seen_at>=?"
        " ORDER BY seen_at DESC, id DESC LIMIT 60", (to, today()))]


def _alert(c, akey, d, level, to, text):
    cur = c.execute("INSERT OR IGNORE INTO lab_alert (akey, sample_id, bkey, level, to_whom, text, at) VALUES"
                    " (?,?,?,?,?,?,?)", (akey, d["sid"], d["bkey"], level, to, text, stamp()))
    return cur.rowcount or 0


def alerts(c, to, open_only=True, day=None):
    q = "SELECT id, akey, sample_id, bkey, level, to_whom, text, at, seen_at, seen_by FROM lab_alert WHERE to_whom=?"
    a = [to]
    if open_only:
        q += " AND seen_at IS NULL"
    if day:
        q += " AND at LIKE ?"
        a.append(day + "%")
    return [dict(zip(("id", "akey", "sample_id", "bkey", "level", "to_whom", "text", "at", "seen_at", "seen_by"), r))
            for r in c.execute(q + " ORDER BY id DESC LIMIT 100", a)]


def alert_seen(c, aid, who):
    c.execute("UPDATE lab_alert SET seen_at=?, seen_by=? WHERE id=? AND seen_at IS NULL", (stamp(), who, aid))
    c.commit()


# ------------------------------------------------------------------------------------------------ the owner's check
def day_check(c, day):
    """His check page for one day: the tiles and the rows (red / amber / green), lab PC daily series only; the
    Ayushman sugar bulk never on it (counted in a tile)."""
    its = items(c, day)
    bills = day_bills(c, day)
    bulk = bulk_count(c, day)
    rows = []
    for d in its:
        b, s = d["bill"], d["sample"]
        color = d["color"]
        fin = d["finding"]
        if d["state"] == "no_entry":
            color, fin = "amber", "In Labmate, not entered at reception"
        if s and s["kind"] == "lab" and b and "NKP" in ("%s" % (b.get("company") or "")).upper() and \
                not ((s["cash"] or 0) + (s["upi"] or 0) + (s["balance"] or 0)):
            color, fin = "amber", fin + " · 1 NKP bill received without a payment"
        if d["over"]:
            v = json.loads(d["over"]["value"] or "{}")
            if v.get("bal") == "not_taken":
                color, fin = "red" if color == "red" else "amber", fin + " · balance report handed out, not taken"
        if d["late_min"] and d["late_min"] >= ALERT_OWNER:
            color, fin = "red", fin + " · not printed, %s over due" % dur_en(d["late_min"])
        if d["edits_after_print"]:
            fin += " · %d edit(s) after print" % d["edits_after_print"]
        rows.append({"lab_no": d["lab_no"], "machine": "lab PC", "name": d["name"], "kind": d["origin"],
                     "req": (b or {}).get("req") or "", "ref": (b or {}).get("oth_refno") or "",
                     "rec": _rec_words(s), "finding": fin, "color": color, "item": d})
    seq = []
    nums = sorted(as_int(k) for k in bills if as_int(k))
    for k, bl in bills.items():
        if len(bl) > 1:
            seq.append("Lab No. %s twice on the lab PC" % k)
    if nums:
        gaps = [x for x in range(1, nums[-1]) if x not in set(nums)]
        if gaps:
            seq.append("Gap in the Lab No. series: %s" % ", ".join(str(x) for x in gaps[:12]))
    rank = {"red": 0, "amber": 1, "grey": 2, "green": 3}
    rows.sort(key=lambda r: (rank.get(r["color"], 2), -(as_int(r["lab_no"]) or 0)))
    tiles = {"patients": len(bills), "bulk": bulk, "entered": len([d for d in its if d["sid"]]),
             "matched": len([d for d in its if d["state"] == "matched"]),
             "look": len([r for r in rows if r["color"] in ("red", "amber")])}
    if lead() != "labmate":                                                # was S1309: while Labmate leads, a bill with no
        return tiles, rows, seq                                            # reception entry is normal; not billed samples added
    head = "In Labmate, not entered at reception"
    for r in rows:
        if r["item"].get("state") == "no_entry" and r["finding"].startswith(head):
            w = missed_entry(c, r["item"].get("bill"), day)                  # S1604: flagged once it is late, a TEST patient never
            if w:
                r["finding"] = w + r["finding"][len(head):]
                continue
            r["finding"] = "Labmate" + r["finding"][len(head):]
            if r["color"] == "amber":
                r["color"] = "grey"
    nb = not_billed(c, day)
    rows.extend(nb)
    rank = {"red": 0, "amber": 1, "grey": 2, "green": 3}
    rows.sort(key=lambda r: (rank.get(r["color"], 2), -(as_int(r["lab_no"]) or 0)))
    tiles["look"] = len([r for r in rows if r["color"] in ("red", "amber")])
    tiles["not_billed"] = len(nb)
    return tiles, rows, seq


# S1604_LAB_MISSED_ENTRY (NK Pathology, session 770, 25-Dec-2026) -- his 06:18 / 06:27: a Labmate bill no reception entry claims
# is flagged, on his check (amber), on the patient card and on the day statement. Not a TEST patient (D1654); today's bill
# only once MISSED_AFTER_MIN have passed since Labmate's entry. A centre / DTH staff entry joined to the bill is named.
MISSED_AFTER_MIN = 30
TEST_NAME_RX = re.compile(r"^\s*TEST\b", re.I)
TEST_DOC_RX = re.compile(r"\bTEST\b", re.I)


def is_test_bill(b):
    return bool(TEST_NAME_RX.match("%s" % ((b or {}).get("name") or "")) or TEST_DOC_RX.search("%s" % ((b or {}).get("refby") or "")))


def missed_entry(c, b, day):
    """The words for a Labmate bill of `day` that no reception entry claims ('Not entered at reception', and who took the
    sample when a staff entry is joined to it), or None: a TEST patient, or a bill of today younger than MISSED_AFTER_MIN."""
    if not b or is_test_bill(b):
        return None
    if day == today():
        t = entry_info(c, b["source"], b["refno"])[0] or parse_t(b.get("bill_date"))
        if t is not None and (now() - t).total_seconds() < MISSED_AFTER_MIN * 60:
            return None
    w = "Not entered at reception"
    if has(c, "lab_collect"):
        r = c.execute("SELECT staff, kind, place, at FROM lab_collect WHERE bkey=? AND sample_id IS NULL ORDER BY id LIMIT 1",
                      (bkey(b["source"], b["refno"]),)).fetchone()
        if r:
            t = parse_t(r[3])
            w += " · taken by %s · %s (%s)" % (_staff_name(r[0]), hm(t), {"centre": r[2] or "Centre", "home": "Home collection"}.get(
                r[1], KIND_EN.get(r[1], r[1])))
    return w


def _rec_words(s):
    if not s:
        return "—"
    num = ("Slip %s" % s["slip_no"]) if s["slip_no"] else ("IPD %s" % s["ipd_no"])
    return "%s · %s" % (num, (s["at"] or "")[11:16])


# ------------------------------------------------------------------------------------------------ the cron
def tick(lab_path=None, fin_path=None):
    """Match today's and yesterday's samples, raise the alerts. Nothing while the journey is off."""
    if os.path.exists(OFF_FILE):
        return "OFF (JOURNEY_OFF)"
    if str(setting_fin("lab.journey.on", "0", fin_path)).strip() != "1":
        return "OFF (lab.journey.on is not 1)"
    c = con(lab_path)
    try:
        t = today()
        y = (dt.date.fromisoformat(t) - dt.timedelta(days=1)).isoformat()
        since = str(setting_fin("lab.journey.since", t, fin_path) or t)
        n = 0
        k = 0
        for d in (y, t):
            if d < since:
                continue
            its = items(c, d)
            k += len(its)
            n += raise_alerts(c, [x for x in its if x["sid"] or d >= since])
        done = clear_alerts(c)
        fix = ""
        try:                                                # S1485: where Labmate differs from reception, kept for the lab
            if HERE not in sys.path:
                sys.path.insert(0, HERE)
            import lab_correct
            fix = " to correct %d" % lab_correct.tick(c)
        except Exception as ex:                                                # noqa: BLE001 -- the matcher goes on
            c.rollback()
            fix = " to correct: not read (%s)" % repr(ex)[:80]
        try:                                                # S1605: yesterday's report from 06:00, the 8 pm word to reception
            import lab_day_report
            fix += " · " + lab_day_report.tick(c)
        except Exception as ex:                                                # noqa: BLE001 -- the matcher goes on
            c.rollback()
            fix += " · report: not made (%s)" % repr(ex)[:80]
        return "TICK %s items %d new alerts %d cleared %d%s" % (stamp(), k, n, done, fix)
    finally:
        c.close()


def main(argv):
    if len(argv) > 1 and argv[1] == "tick":
        print(tick())
        return 0
    if len(argv) > 1 and argv[1] == "schema":
        c = con()
        print("SCHEMA %s" % " ".join("%s:%d" % (t, int(has(c, t))) for t in OWN_TABLES))
        c.close()
        return 0
    print(__doc__)
    return 2


# =====================================================================================================================
# S1295_LAB_TAT_CODES (NK Pathology, session 694, 13-Dec-2026): the outsource list writes short names ("URINE C/S",
# "VIT D") that never meet Labmate's test names, so its SRL marks and the agreed report times reached almost no test.
# The masters page now keeps, per list row, the Labmate code(s) it means (lab_answer kind m_tat, field 'code', value
# {"codes": [...], "srl": true|false}); tat_rules (folded at S1504) gives those codes' Labmate names the row's SRL
# mark and its agreed time. Everything above is unchanged; with no 'code' row the answer is exactly the old one.
# =====================================================================================================================
_TATC = {"sig": None, "codes": []}


def tat_codes(c):
    """[(key, [codes], srl)] -- the masters page's newest 'code' answer per outsource-list row, undone ones skipped."""
    if not has(c, "lab_answer"):
        return []
    sig = c.execute("SELECT MAX(id), COUNT(*) FROM lab_answer WHERE kind='m_tat'").fetchone()
    if _TATC["sig"] == sig:
        return _TATC["codes"]
    cur = {}
    for key, value, status in c.execute("SELECT key, value, status FROM lab_answer WHERE kind='m_tat' AND field='code'"
                                        " ORDER BY id"):
        if status == "undone":
            continue
        try:
            v = json.loads(value or "{}")
        except ValueError:
            continue
        cur[key] = ([str(x) for x in (v.get("codes") or []) if x], bool(v.get("srl")))
    out = [(k, v[0], v[1]) for k, v in cur.items()]
    _TATC.update(sig=sig, codes=out)
    return out


# =====================================================================================================================
# S1303_LAB_TAT_SOURCES (NK Pathology, session 699, 14-Dec-2026) -- F-2158: the original tat_rules (kept above as
# _tat_rules_s1281) reads src.get("tat"), but masters_sources.json keeps every list under "sources", so the outsource
# list's SRL marks were never read. tat_rules (folded at S1504) adds the
# list's SRL rows -- read from "sources" (or the top level, the old shape), cached by the file's time.
# Everything above is unchanged; the agreed times are as before.
# =====================================================================================================================
_SRCSRL = {"sig": None, "srl": frozenset()}


def srl_from_sources(path=None):
    """The outsource list's SRL tests (their names, normalised) from masters_sources.json."""
    p = path or MASTERS_SRC
    try:
        sig = (p, os.path.getmtime(p)) if os.path.isfile(p) else None
    except OSError:
        sig = None
    if sig is None:
        return frozenset()
    if _SRCSRL["sig"] == sig:
        return _SRCSRL["srl"]
    out = set()
    try:
        with open(p, encoding="utf-8") as fh:
            src = json.load(fh)
        tat = (src.get("sources") or {}).get("tat") or src.get("tat") or {}
        for x in tat.get("rows") or []:
            if "SRL" in ("%s" % (x.get("by") or "")).upper():
                out.add(norm_name(x.get("name")))
    except Exception:                                                      # noqa: BLE001
        out = set()
    out.discard("")
    _SRCSRL.update(sig=sig, srl=frozenset(out))
    return _SRCSRL["srl"]


# =====================================================================================================================
# S1309_LAB_RECEPTION_SUPPLEMENTS . S1310_LAB_CENTRE_BY_REFERRER (NK Pathology, session 701, 14-Dec-2026) -- his word
# 06:25-06:28 14-Dec: "Reception does not lead, but it supplements"; Labmate's panel company and referring doctor
# identify the patient; his check page and Dr Bhawna's desk stay active. ONE BLOCK before the __main__ guard; everything
# above is unchanged.
#  * lead() -- the finance setting lab.journey.lead: 'labmate' (the default) or 'reception' (the rule before S1309).
#  * day_check (his check page): while Labmate leads, a Labmate bill with no reception entry is normal -- grey "Labmate",
#    not on his list; the list gains every sample TAKEN at a centre, at DTH or at a home (lab_collect, lab_collect.py's
#    table) that has no Labmate bill NOT_BILLED_HOURS after it was taken -- amber, red from an earlier day, once to his
#    alerts. Differences, wrong entries, an hour over due and edits after print stay as they were.
#  * the origin of a Labmate bill with no slip, under a self-paying company: the centre its referring doctor names
#    (Bhatia . Mehta . Anju . Renuka -- S668 study s1.2); day_bills carries refby for it.
# =====================================================================================================================
KIT_S1309 = "S1309_LAB_RECEPTION_SUPPLEMENTS"
NOT_BILLED_HOURS = 3
REF_CENTRES = ((r"\bBHATIA\b", "Dr Bhatia"), (r"\bMEHTA\b", "Dr Mehta"), (r"\bANJU\b", "Dr Anju"),
               (r"\bRENUKA\b", "Dr Renuka"))
SCHEME_RX = re.compile(r"AYUSH|TPA|CASHLESS|DTH")
NAME_FIX = {"vikky": "Vikki", "awdhesh": "Avdesh"}


def lead(fin_path=None):
    v = str(setting_fin("lab.journey.lead", "labmate", fin_path) or "labmate").strip().lower()
    return "reception" if v == "reception" else "labmate"


def centre_of_ref(refby, company=None):
    """The collection centre a referring doctor names, for a self-paying bill; None for a scheme / DTH company."""
    if SCHEME_RX.search(("%s" % (company or "")).upper()):
        return None
    r = ("%s" % (refby or "")).upper()
    for rx, fam in REF_CENTRES:
        if re.search(rx, r):
            return fam
    return None


def _staff_name(login, fin_path=None):
    v = setting_fin("lab.collect.names", "", fin_path) or ""
    for p in v.split(","):
        if ":" in p and p.split(":", 1)[0].strip().lower() == (login or "").lower():
            return p.split(":", 1)[1].strip()
    return NAME_FIX.get((login or "").lower(), (login or "").capitalize())


def not_billed(c, day):
    """Samples taken at a centre, at DTH or at a home (lab_collect) with no Labmate bill NOT_BILLED_HOURS later: rows for
    his check page of `day` (today's page also carries any older one still open, red)."""
    if not has(c, "lab_collect"):
        return []
    t = today()
    n = now()
    q = ("SELECT id, kind, booking_id, staff, place, day, slip_no, ipd_no, at, taken_at, state FROM lab_collect WHERE"
         " state IN ('here','sent','taken') AND ")
    rs = c.execute(q + ("day<=?" if day == t else "day=?"), (day,)).fetchall()
    out = []
    for rid, kind, bid, staff, place, d0, slip, ipd, at, taken, state in rs:
        when = parse_t(taken if kind == "home" else at)
        if kind == "home" and state != "taken":
            continue                                   # not yet collected: the home page's own alerts carry it
        if when is None or (n - when).total_seconds() < NOT_BILLED_HOURS * 3600:
            continue
        name = ""
        if bid and has(c, "lab_booking"):
            r = c.execute("SELECT name FROM lab_booking WHERE id=?", (bid,)).fetchone()
            name = (r[0] or "") if r else ""
        old = d0 < day or (day == t and d0 < t)
        who = "%s · %s" % (_staff_name(staff), hm(when) if d0 == t else "%s %s" % (dm(d0), hm(when)))
        where = {"centre": place or "Centre", "home": "Home collection"}.get(kind, KIND_EN.get(kind, kind))
        fin = "Taken by %s (%s), no Labmate bill after %d h" % (who, where, NOT_BILLED_HOURS)
        out.append({"lab_no": "—", "machine": "app", "name": name, "kind": where, "req": slip or "", "ref":
                    ("IPD %s" % ipd) if ipd else "", "rec": who, "finding": fin, "color": "red" if old else "amber",
                    "item": {"state": "not_billed", "rid": rid}})
        _alert(c, "pre|%d|notbilled|owner" % rid, {"sid": None, "bkey": None}, "red" if old else "amber", "owner", fin)
    c.commit()
    return out


# =====================================================================================================================
# S1334_LAB_BALANCE_LEDGER (NK Pathology, session 705, 14-Dec-2026) -- his FINAL 14:23 on the balance ledger (canvas
# M2RCeCApPEmLUaUe96GUxZ v3; his words 14:14-14:19). ONE list of the money patients still owe the lab:
#   * the source is Labmate's own bill balance (bills.bal) -- 1 NKP bills of the lab PC, the daily series, not cancelled,
#     the last lab.balance.days days (default 60). DTH work never (DTH 'balance' is billing to DTH, not money due).
#     A receipt the lab adds in Labmate lowers bills.bal at the next copy and the line goes by itself.
#   * reception's 'बैलेंस लें' (cash / UPI) is kept here per bill (lab_bal kind 'taken'); a bill whose balance is all
#     taken here but still open in Labmate shows 'taken, not in Labmate' (red after the day it was taken).
#   * staff money is settled patient by patient (his 14:14): the same 'taken' row with the staff's name; the staff
#     account (staff_balance) gets a 'paid' row for that patient's amount when the account holds it.
#   * a report whose bill still owes is BLOCKED at hand-over to the patient (lab.balance.block, default 1); handing it
#     to a centre's staff stays allowed (the balance then sits on that staff, as before). It goes out on balance only
#     on Dr Bhawna's or his word: reception taps the name -> lab_bal kind 'release' (who, when, on whose word) and that
#     doctor is told at once (lab_alert to 'bhawna' / 'owner').
#   * 'Let go' (lab_bal kind 'letgo', a reason required) -- Dr Bhawna or him only (the web layer checks the login).
# Everything above is unchanged; hand_over is re-bound with the guard in front. Labmate is never written.
# =====================================================================================================================
KIT_S1334 = "S1334_LAB_BALANCE_LEDGER"
BAL_DOCS = (("bhawna", "Dr Bhawna"), ("manoj", "Dr Manoj"))
BAL_ALERT_TO = {"bhawna": "bhawna", "manoj": "owner"}
BAL_CENTRES = ("Dr Bhatia", "Dr Mehta", "Dr Anju", "Dr Renuka")
BAL_MIN = 0.5
SCHEMA_S1334 = (
    "CREATE TABLE IF NOT EXISTS lab_bal (id INTEGER PRIMARY KEY AUTOINCREMENT, bkey TEXT NOT NULL, kind TEXT NOT NULL,"
    " cash REAL, upi REAL, staff TEXT, doc TEXT, reason TEXT, who TEXT, at TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS lab_bal_b ON lab_bal (bkey)",
)
def bal_days(fin_path=None):
    try:
        n = int(str(setting_fin("lab.balance.days", "60", fin_path) or "60").strip())
    except ValueError:
        n = 60
    return max(1, min(n, 400))


def bal_block(fin_path=None):
    return str(setting_fin("lab.balance.block", "1", fin_path) or "1").strip() != "0"


def _is_nkp(company):
    co = ("%s" % (company or "")).upper()
    return "NKP" in co and not re.search(r"AYUSH|TPA|CASHLESS|DTH", co)


def _bal_bill_rows(c, bk=None, since=None):
    if not has(c, "bills"):
        return []
    want = [x for x in ("refby", "req_no") if x in cols(c, "bills")]
    sel = ["source", "refno", "bill_date", "srlno", "name", "company", "net", "receipt", "bal"] + want
    q = "SELECT %s FROM bills WHERE cancelled=0 AND source=?" % ", ".join(sel)
    a = [MACHINE]
    if bk:
        src, _, ref = bk.partition("|")
        q, a = q.replace("source=?", "source=? AND refno=?"), [src, ref]
    else:
        q += " AND bal>? AND bill_date>=?"
        a += [BAL_MIN, since]
    out = []
    for r in c.execute(q + " ORDER BY bill_date, refno", a):
        b = dict(zip(sel, r))
        if is_bulk(b["srlno"]) or not _is_nkp(b["company"]):
            continue
        b["key"] = bkey(b["source"], b["refno"])
        b["req"] = norm_num(b.get("req_no")) or None
        out.append(b)
    return out


def _bal_marks(c, keys):
    m = {}
    if not keys:
        return m
    ks = list(keys)
    for i in range(0, len(ks), 400):
        part = ks[i:i + 400]
        for rid, k, kind, cash, upi, staff, doc, reason, who, at in c.execute(
                "SELECT id, bkey, kind, cash, upi, staff, doc, reason, who, at FROM lab_bal WHERE bkey IN (%s)"
                " ORDER BY id" % ",".join("?" * len(part)), part):
            m.setdefault(k, []).append({"id": rid, "kind": kind, "cash": cash or 0, "upi": upi or 0, "staff": staff,
                                        "doc": doc, "reason": reason, "who": who, "at": at})
    return m


def _given(c, bk):
    """The last hand-over of this bill's report: {'to', 'at', 'who'} or None. S1336: a report back with us is not given; a
    printed report of a day before the backlog's cut counts as given to the patient."""
    r = c.execute("SELECT value, at, who FROM lab_event WHERE kind='handed_over' AND (bkey=? OR sample_id IN"
                  " (SELECT sample_id FROM lab_match WHERE bkey=?)) ORDER BY id DESC LIMIT 1", (bk, bk)).fetchone()
    g = None
    if r:
        try:
            v = json.loads(r[0] or "{}")
        except ValueError:
            v = {}
        g = {"to": v.get("to") or "", "at": r[1], "who": r[2]}
    if not bk:                                                             # was S1336
        return g
    if g:
        m = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (bk,)).fetchone()
        return None if with_us_again(events_for(c, m[0] if m else None, bk)) else g
    src, _, ref = bk.partition("|")
    r = c.execute("SELECT bill_date FROM bills WHERE source=? AND refno=?", (src, ref)).fetchone()
    day = (r[0] or "")[:10] if r else ""
    if not day or day >= backlog_cut():
        return None
    fp, pr, _e = print_info(c, src, ref)
    if not (fp or pr):
        return None
    evs = events_for(c, None, bk)
    m = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (bk,)).fetchone()
    if m and m[0]:
        evs = evs + events_for(c, m[0], None)
        evs.sort(key=lambda e: (e["at"] or "", e["id"]))
    p = place_of(evs)
    if p["back"] or p["made"] or (p["proc"] and p["proc"]["new"] and not p["part"]):
        return None
    return {"to": "मरीज़", "at": "%s 23:59:00" % day, "who": "backlog", "backlog": True}


def bal_centre(c, b):
    """The collection centre a bill belongs to (the slip book, else the referring doctor), or None (lab counter)."""
    f = family_of(b.get("req"), books(c)) if b.get("req") else None
    if f and f[0] in BAL_CENTRES:
        return f[0]
    if f:
        return None
    return centre_of_ref(b.get("refby"), b.get("company"))


def _bal_row(c, b, marks, today_s):
    ms = marks.get(b["key"], [])
    taken = round(sum((x["cash"] + x["upi"]) for x in ms if x["kind"] == "taken"), 2)
    letgo = [x for x in ms if x["kind"] == "letgo"]
    rel = [x for x in ms if x["kind"] == "release"]
    lab_bal = round(float(b["bal"] or 0), 2)
    due = round(max(0.0, lab_bal - taken), 2)
    day = (b["bill_date"] or "")[:10]
    try:
        age = (dt.date.fromisoformat(today_s) - dt.date.fromisoformat(day)).days
    except ValueError:
        age = 0
    g = _given(c, b["key"])
    centre = bal_centre(c, b)
    holder = ""
    if g and g["to"] and g["to"] != "मरीज़" and centre:
        holder = g["to"]
    if letgo:
        state = "letgo"
    elif lab_bal <= BAL_MIN:
        state = "closed"
    elif due <= BAL_MIN:
        state = "taken"
    else:
        state = "open"
    tk = [x for x in ms if x["kind"] == "taken"]
    r = {"bkey": b["key"], "lab_no": norm_num(b["srlno"]), "day": day, "name": b["name"] or "",
            "net": b["net"] or 0, "lab_bal": lab_bal, "taken": taken, "due": due, "age": age, "state": state,
            "doctor": (b.get("refby") or "").strip(), "centre": centre, "where": "staff" if holder else "patient", "holder": holder, "given": g,
            "release": rel[-1] if rel else None, "letgo": letgo[-1] if letgo else None,
            "taken_rows": tk, "taken_late": bool(state == "taken" and tk and (tk[-1]["at"] or "")[:10] < today_s)}
    bk = [x for x in marks.get(b["key"], []) if x["kind"] in BK_KINDS]     # was S1336: the backlog's decision on an old bill
    r["bk"] = bk[-1] if bk else None
    r["backlog"] = r["day"] < backlog_cut()
    r["waive"] = None
    if r["state"] == "taken":
        r["state"] = "closed"                     # his 14:50: cleared outside Labmate -- taken here closes the line
    if r["state"] == "open" and r["bk"]:
        k = r["bk"]["kind"]
        if k == "bk_paid":
            r["state"] = "closed"
        elif k == "bk_owed" and r["bk"]["staff"]:
            r["holder"], r["where"] = r["bk"]["staff"], "staff"
        elif k == "bk_waive" and final_say(r["bk"]["who"]):
            r["state"] = "closed"                     # S1408: his or Dr Bhawna's own 'not to take' needs no one's confirming
        elif k == "bk_waive":
            r["waive"] = r["bk"]
    return r


def ledger(c, fin_path=None):
    """The one list: open rows (oldest first), 'taken, not in Labmate' rows, the week's closed rows here, totals."""
    t = today()
    since = (dt.date.fromisoformat(t) - dt.timedelta(days=bal_days(fin_path))).isoformat()
    bills = _bal_bill_rows(c, since=since)
    wk = (dt.date.fromisoformat(t) - dt.timedelta(days=7)).isoformat()
    recent = [r[0] for r in c.execute("SELECT DISTINCT bkey FROM lab_bal WHERE at>=?", (wk,))]
    have = set(b["key"] for b in bills)
    for k in recent:
        if k not in have:
            bills += _bal_bill_rows(c, bk=k)
            have.add(k)
    marks = _bal_marks(c, have)
    rows = [_bal_row(c, b, marks, t) for b in bills]
    open_ = sorted([r for r in rows if r["state"] == "open"], key=lambda r: (r["day"], as_int(r["lab_no"]) or 0))
    taken = [r for r in rows if r["state"] == "taken"]
    closed = [r for r in rows if r["state"] in ("closed", "letgo") and r["bkey"] in set(recent)]
    old = [r for r in open_ if r["age"] > 7]
    return {"asof": stamp(), "days": bal_days(fin_path), "open": open_, "taken": taken, "closed": closed,
            "total": round(sum(r["due"] for r in open_), 2), "n": len(open_), "old_n": len(old),
            "old_total": round(sum(r["due"] for r in old), 2),
            "patient": [r for r in open_ if r["where"] == "patient"], "staff": [r for r in open_ if r["where"] == "staff"],
            "taken_late": [r for r in taken if r["taken_late"]]}


def bal_of(c, bk, fin_path=None):
    """One bill's ledger row (any age), or None when it is not a 1 NKP bill of the lab PC."""
    bl = _bal_bill_rows(c, bk=bk)
    if not bl:
        return None
    return _bal_row(c, bl[0], _bal_marks(c, [bl[0]["key"]]), today())


def _need(c, bk):
    r = bal_of(c, bk)
    if not r or r["state"] != "open":
        raise ValueError("इस बिल पर बैलेंस नहीं है")
    return r


def bal_release(c, who, bk, doc):
    """'बैलेंस पर रिपोर्ट देनी है' -- on Dr Bhawna's or his word; that doctor is told at once."""
    if doc not in dict(BAL_DOCS):
        raise ValueError("किसके कहने पर?")
    r = _need(c, bk)
    c.execute("INSERT INTO lab_bal (bkey, kind, doc, who, at) VALUES (?,?,?,?,?)", (bk, "release", doc, who, stamp()))
    rid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    add_event(c, "bal_release", who, None, bk, value=doc)
    _alert(c, "bal|%s|release|%d" % (bk, rid), {"sid": None, "bkey": bk}, "amber", BAL_ALERT_TO[doc],
           "Report given on balance on your word — Lab No. %s (%s) · %s · %s due · %s %s" % (
               r["lab_no"], dm(r["day"]), r["name"] or "—", inr(r["due"]), (who or "").capitalize(), now().strftime("%H:%M")))
    c.commit()
    return rid


def bal_letgo(c, who, bk, reason):
    reason = (reason or "").strip()[:200]
    if len(reason) < 3:
        raise ValueError("Write the reason")
    r = _need(c, bk)
    c.execute("INSERT INTO lab_bal (bkey, kind, reason, who, at) VALUES (?,?,?,?,?)", (bk, "letgo", reason, who, stamp()))
    add_event(c, "bal_letgo", who, None, bk, value=reason)
    c.commit()
    return r["due"]


def bal_line(c, fin_path=None):
    """The short line for his console and Dr Bhawna's tile."""
    L = ledger(c, fin_path)
    return {"ok": True, "kit": KIT_S1334, "total_p": int(round(L["total"] * 100)), "n": L["n"], "old_n": L["old_n"],
            "old_total_p": int(round(L["old_total"] * 100)), "taken_late_n": len(L["taken_late"]),
            "patient_n": len(L["patient"]), "patient_p": int(round(sum(r["due"] for r in L["patient"]) * 100)),      # S1425 (F-2246)
            "oldest_days": max([r["age"] for r in L["open"]] or [0]), "url": "/finance/lab/balances"}


_hand_over_s1281 = hand_over


def hand_over(c, who, sid, to, time_hm=None, bal_how=None, bk=None, staff_for_balance=None):
    """S1334: a report whose 1 NKP bill still owes goes to the patient only when the balance is taken here (cash / UPI)
    or released on Dr Bhawna's / his word; to a centre's staff it goes as before (the balance sits on that staff)."""
    key = bk
    if not key and sid:
        m = c.execute("SELECT bkey FROM lab_match WHERE sample_id=?", (sid,)).fetchone()
        key = m[0] if m and m[0] else None
    r = bal_of(c, key) if key else None
    if r and r["state"] == "open" and r["due"] > BAL_MIN and bal_block() and not r["release"]:
        to_s = (to or "").strip()
        if bal_how in ("cash", "upi"):
            bal_take(c, who, key, cash=r["due"] if bal_how == "cash" else 0, upi=r["due"] if bal_how == "upi" else 0)
        elif r["centre"] and to_s and to_s != "मरीज़":
            pass
        else:
            raise ValueError("Balance %s — पहले 'बैलेंस लें', या 'बैलेंस पर रिपोर्ट देनी है'" % inr(r["due"]))
    return _hand_over_s1281(c, who, sid, to, time_hm=time_hm, bal_how=bal_how, bk=bk,
                            staff_for_balance=staff_for_balance)


# =====================================================================================================================
# S1336_LAB_BALANCE_BACKLOG (NK Pathology, session 705, 14-Dec-2026) -- his words 14:50 and 15:14 on the balance ledger:
#   * balances are cleared OUTSIDE Labmate: a balance taken here CLOSES the line (no 'taken, not in Labmate' wait).
#   * the BACKLOG (bills before lab.backlog.cut, default 2026-12-14): one senior staff login (lab.backlog.logins; the
#     owner and the desk too) gives each old balance ONE decision -- bk_paid (already paid: closed) . bk_owed (still owed;
#     a centre's: who holds it) . bk_waive (not to take: him and Dr Bhawna told, they confirm 'Let go'). A decision can
#     be changed the same day. Open until lab.backlog.until (default 2026-12-21); the owner always.
#   * every PRINTED report of a day before the cut counts as given to the patient (a handed_over the server shows, not
#     stored); the staff taps 'नहीं दी' on one still with us (lab_event 'kept'; 'kept_undo' takes it back) and it comes
#     back on reception's Reports list. A report never printed is never counted as given.
# (Its parts of _item, _given and _bal_row: folded into them at S1504.)
# =====================================================================================================================
KIT_S1336 = "S1336_LAB_BALANCE_BACKLOG"
BK_KINDS = ("bk_paid", "bk_owed", "bk_waive")
BK_REPORT_DAYS = 7
_BKSET = {"t": 0.0, "v": {}}


def _bk_setting(key, default):
    import time as _t
    if _t.time() - _BKSET["t"] > 30:
        _BKSET["v"] = {}
        _BKSET["t"] = _t.time()
    if key not in _BKSET["v"]:
        _BKSET["v"][key] = str(setting_fin(key, default) or default).strip()
    return _BKSET["v"][key]


def backlog_cut():
    v = _bk_setting("lab.backlog.cut", "2026-12-14")
    return v if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else "2026-12-14"


def backlog_until():
    v = _bk_setting("lab.backlog.until", "2026-12-21")
    return v if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else "2026-12-21"


def backlog_open():
    return today() <= backlog_until()


def _kept(evs):
    k = last_of(evs, "kept", "kept_undo")
    return bool(k and k["kind"] == "kept")


def _bk_over(day):
    return {"id": 0, "sample_id": None, "bkey": None, "kind": "handed_over", "who": "backlog",
            "at": "%s 23:59:00" % day, "value": json.dumps({"to": "मरीज़", "backlog": True}, ensure_ascii=False),
            "detail": None}


def final_say(login):
    """The owner's and Dr Bhawna's logins: their word on a balance is the last one."""
    v = ",".join((_bk_setting("darpan.owners", "manoj"),
                  _bk_setting("lab.desk.logins", "") or _bk_setting("lab.masters.logins", "") or "bhawna"))
    return (login or "").strip().lower() in [x.strip().lower() for x in v.split(",") if x.strip()]


def bk_mark(c, who, bk, kind, staff=None):
    """The backlog's one decision per old bill (changeable the same day)."""
    if kind not in BK_KINDS:
        raise ValueError("क्या करना है?")
    r = bal_of(c, bk)
    if not r or not r["backlog"]:
        raise ValueError("ये पुराना बिल नहीं")
    if r["letgo"] or (r["state"] == "closed" and not (r["bk"] and r["bk"]["kind"] in ("bk_paid", "bk_waive"))):
        raise ValueError("ये बिल बंद हो चुका")
    if r["bk"] and (r["bk"]["at"] or "")[:10] != today() and r["bk"]["kind"] != kind:
        raise ValueError("पुराना फ़ैसला — डॉक्टर साहब से कहिए")
    staff = ((staff or "").strip()[:40] or None) if kind == "bk_owed" else None
    if staff == "मरीज़":
        staff = None
    c.execute("INSERT INTO lab_bal (bkey, kind, staff, who, at) VALUES (?,?,?,?,?)", (bk, kind, staff, who, stamp()))
    rid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    add_event(c, kind, who, None, bk, value=staff)
    if kind == "bk_waive" and not final_say(who):
        for to in ("owner", "bhawna"):
            _alert(c, "bal|%s|waive|%d|%s" % (bk, rid, to), {"sid": None, "bkey": bk}, "amber", to,
                   "Old balance — staff says NOT to take: Lab No. %s (%s) · %s · %s · %s. Confirm 'Let go' on the "
                   "balances page." % (r["lab_no"], dm(r["day"]), r["name"] or "—", inr(r["due"]),
                                       (who or "").capitalize()))
    c.commit()
    return rid


def report_kept(c, who, sid=None, bk=None, undo=False):
    if not sid and not bk:
        raise ValueError("रिपोर्ट नहीं मिली")
    if not undo and sid:                                                   # the balance goes back off the staff who had it
        o = last_of(events_for(c, sid, bk), "handed_over")
        for st, owed, paid in c.execute(
                "SELECT staff, SUM(CASE WHEN kind='owed' THEN amount ELSE 0 END), SUM(CASE WHEN kind='paid' THEN amount ELSE 0 END)"
                " FROM staff_balance WHERE sample_id=? GROUP BY staff", (sid,)).fetchall() if o else ():
            if (owed or 0) > BAL_MIN and (paid or 0) < BAL_MIN:
                c.execute("INSERT INTO staff_balance (staff, sample_id, amount, kind, who, at, note) VALUES (?,?,?,'owed',?,?,?)",
                          (st, sid, -owed, who, stamp(), "report back with us"))
    add_event(c, "kept_undo" if undo else "kept", who, sid, bk)
    c.commit()


def _backlog_s1336(c):
    """S1336's backlog, every day's reports built fresh (no cache): backlog() below (S1341) answers the same from its cache;
    walk_s1351 checks the two against each other. Not called by any page."""
    L = ledger(c)
    rows = [r for r in L["open"] + L["closed"] if r.get("backlog")]
    und = [r for r in rows if r["state"] == "open" and not r["bk"]]
    dec = [r for r in rows if not (r["state"] == "open" and not r["bk"])]
    cut = dt.date.fromisoformat(backlog_cut())
    reps, unprinted = [], 0
    for k in range(BK_REPORT_DAYS, 0, -1):
        d = (cut - dt.timedelta(days=k)).isoformat()
        for x in items(c, d):
            if x["printed"] or x["handed"] or x["rec"]:
                reps.append(x)
            elif not x["over"]:
                unprinted += 1
    return {"cut": backlog_cut(), "until": backlog_until(), "open": backlog_open(), "undecided": und, "decided": dec,
            "total": len(rows), "done": len(dec), "reports": reps, "unprinted": unprinted,
            "kept": len([x for x in reps if x.get("kept")])}


# =====================================================================================================================
# S1341_LAB_FAST_MODULES (NK Pathology, session 707, 14-Dec-2026) -- F-2179, his 16:59: the old-balances page took 4-7 s a
# load (measured from his login 18:2x: backlog 7.2 s / 3.9 s, the balances page 0.18 s) -- the reports part rebuilt
# items() for the 7 days before the cut on every load, each re-matching (and writing lab_match). Those days are past:
# each day's list is now kept in memory and rebuilt only when something of THAT day changes -- its bills (count, asof),
# Labmate's prints for them, its samples, its matches, or an event on one of its samples/bills (a 'kept' tap included)
# -- and at most every BK_DAY_TTL seconds anyway. backlog() reads it (S1336's own, uncached, is _backlog_s1336); its answer is unchanged.
# =====================================================================================================================
KIT_S1341 = "S1341_LAB_FAST_MODULES"
BK_DAY_TTL = 600
_BK_DAYS = {}


def bk_day_sig(c, day):
    span = day_span(day)
    sig = [backlog_cut()]
    asof = "MAX(asof)" if "asof" in cols(c, "bills") else "''"
    sig.append(tuple(c.execute("SELECT COUNT(*), %s, SUM(bal), SUM(cancelled) FROM bills WHERE bill_date>=? AND "
                               "bill_date<?" % asof, span).fetchone()))
    if has(c, "lm_report"):
        sig.append(tuple(c.execute("SELECT COUNT(*), MAX(r.first_print), MAX(r.printed) FROM lm_report r JOIN bills b ON "
                                   "b.source = r.source AND b.refno = r.refno WHERE b.bill_date>=? AND b.bill_date<?", span).fetchone()))
    sig.append(tuple(c.execute("SELECT COUNT(*), MAX(id), MAX(IFNULL(cancelled_at, '')) FROM lab_sample WHERE day=?",
                               (day,)).fetchone()))
    sig.append(tuple(c.execute("SELECT COUNT(*), MAX(at) FROM lab_match WHERE sample_id IN (SELECT id FROM lab_sample WHERE "
                               "day=?)", (day,)).fetchone()))
    sig.append(tuple(c.execute("SELECT COUNT(*), MAX(id) FROM lab_event WHERE kind != 'match' AND (sample_id IN (SELECT id "
                               "FROM lab_sample WHERE day=?) OR bkey IN (SELECT source || '|' || refno FROM bills WHERE "
                               "bill_date>=? AND bill_date<?))", (day,) + span).fetchone()))
    return tuple(sig)


def bk_day_items(c, day):
    """items(c, day) for a day before the cut, kept until that day changes (or BK_DAY_TTL)."""
    import time as _t
    sig = bk_day_sig(c, day)
    hit = _BK_DAYS.get(day)
    if hit and hit[0] == sig and _t.time() - hit[1] < BK_DAY_TTL:
        return hit[2]
    its = items(c, day)
    _BK_DAYS[day] = (bk_day_sig(c, day), _t.time(), its)        # the sig read again: items() may have written lab_match
    return its


def backlog(c):
    """The backlog page's data: the old balances (undecided first) and the printed reports of the last days before the
    cut, each counted as given unless kept (S1341: the reports part from bk_day_items)."""
    L = ledger(c)
    rows = [r for r in L["open"] + L["closed"] if r.get("backlog")]
    und = [r for r in rows if r["state"] == "open" and not r["bk"]]
    dec = [r for r in rows if not (r["state"] == "open" and not r["bk"])]
    cut = dt.date.fromisoformat(backlog_cut())
    reps, unprinted = [], 0
    for k in range(BK_REPORT_DAYS, 0, -1):
        d = (cut - dt.timedelta(days=k)).isoformat()
        for x in bk_day_items(c, d):
            if x["printed"] or x["handed"] or x["rec"]:
                reps.append(x)
            elif not x["over"]:
                unprinted += 1
    return {"cut": backlog_cut(), "until": backlog_until(), "open": backlog_open(), "undecided": und, "decided": dec,
            "total": len(rows), "done": len(dec), "reports": reps, "unprinted": unprinted,
            "kept": len([x for x in reps if x.get("kept")])}


# =====================================================================================================================
# S1342_LAB_PAYMENT_RECEIVED (NK Pathology, session 707, 14-Dec-2026) -- his FINAL 20:50 on canvas 8C3apYzdezXiisL4eMmk5S:
#   * ONE 'Payment received' box everywhere: Cash + UPI in the same entry (any split), Date paid (today, or the real day
#     of a late or old payment -- never before the bill, never after today), Received from (the patient or a staff member
#     who holds it). Labmate is never updated: our record closes the line (S1336).
#   * Less than the balance = PART PAID: the rest stays due on the same line.
#   * A part payment taken by staff (not him, not Dr Bhawna, not on the old-balances page) waits for Dr Bhawna's approval:
#     lab_bal 'part_wait' (ref = the 'taken' row). Approved -> 'part_ok' + a 'release' on her word (the report may go to
#     the patient; the rest stays due and tracked). Rejected -> 'part_no' (the money stays taken; the report waits for the
#     rest). A wait whose bill is later paid in full drops off by itself.
#   * Where the report is, for every line: held . with staff . given on a doctor's word . given to the patient.
# Everything above is unchanged; con and bal_take are re-bound. Labmate is never written.
# =====================================================================================================================
KIT_S1342 = "S1342_LAB_PAYMENT_RECEIVED"
PART_KINDS = ("part_wait", "part_ok", "part_no")


def paid_on_ok(r, paid_on):
    """The day the money came: today unless given; never before the bill's day, never after today."""
    t = today()
    d = (paid_on or "").strip()[:10] or t
    if re.fullmatch(r"\d{2}-\d{2}-\d{4}", d):
        d = "%s-%s-%s" % (d[6:], d[3:5], d[:2])
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
        raise ValueError("Date paid is not a date")
    if d > t:
        raise ValueError("Date paid cannot be after today")
    if r and r.get("day") and d < r["day"]:
        raise ValueError("Date paid cannot be before the bill (%s)" % dm(r["day"]))
    return d


def bal_take(c, who, bk, cash=None, upi=None, staff=None, paid_on=None, final=True, from_who=None):
    """S1342: the payment, with the day it came and who paid it; a staff's part payment waits for Dr Bhawna."""
    r = _need(c, bk)
    day = paid_on_ok(r, paid_on)
    cash_v, upi_v = money(cash), money(upi)
    tot = round(cash_v + upi_v, 2)
    if tot <= 0:
        raise ValueError("Enter the amount")
    if tot > r["due"] + BAL_MIN:
        raise ValueError("Only %s is due" % inr(r["due"]))
    staff = (staff or "").strip()[:40] or None
    if staff == "मरीज़" or (staff or "").lower() == "patient":
        staff = None
    fw = (from_who or "").strip()[:40] or (staff or "Patient")
    c.execute("INSERT INTO lab_bal (bkey, kind, cash, upi, staff, who, at, paid_on, from_who) VALUES (?,?,?,?,?,?,?,?,?)",
              (bk, "taken", cash_v or None, upi_v or None, staff, who, stamp(), day, fw))
    rid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
    if staff:                                                              # S1418: off THIS patient's line of his account only
        m = c.execute("SELECT sample_id FROM lab_match WHERE bkey=?", (bk,)).fetchone()
        own, sid = owed_left(c), (m[0] if m else None)
        sid = sid if own.get((staff, sid), 0) > BAL_MIN else None
        held = own.get((staff, sid), 0)
        if held > BAL_MIN:
            c.execute("INSERT INTO staff_balance (staff, sample_id, amount, kind, who, at, note) VALUES (?,?,?, 'paid', ?, ?, ?)",
                      (staff, sid, min(tot, held), who, stamp(), "Lab No. %s · %s" % (r["lab_no"], dm(r["day"]))))
    left = round(r["due"] - tot, 2)
    if left > BAL_MIN and not final:
        c.execute("INSERT INTO lab_bal (bkey, kind, ref, who, at) VALUES (?,?,?,?,?)", (bk, "part_wait", rid, who, stamp()))
    add_event(c, "bal_taken", who, None, bk, value=json.dumps({"cash": cash_v, "upi": upi_v, "staff": staff,
                                                              "paid_on": day, "left": left}, ensure_ascii=False))
    c.commit()
    return tot


def part_waits(c):
    """Part payments by staff still waiting for Dr Bhawna: [{wait_id, taken_id, bkey, row, cash, upi, who, at, paid_on}]."""
    rows = c.execute("SELECT id, bkey, ref, who, at FROM lab_bal WHERE kind='part_wait' ORDER BY id").fetchall()
    if not rows:
        return []
    done = set(r[0] for r in c.execute("SELECT ref FROM lab_bal WHERE kind IN ('part_ok','part_no') AND ref IS NOT NULL"))
    out = []
    for wid, bk, ref, who, at in rows:
        if wid in done:
            continue
        r = bal_of(c, bk)
        if not r or r["state"] != "open" or r["due"] <= BAL_MIN:
            continue                                                       # paid in full since: nothing to approve
        t = c.execute("SELECT cash, upi, from_who, paid_on FROM lab_bal WHERE id=?", (ref,)).fetchone() or (0, 0, "", "")
        out.append({"wait_id": wid, "taken_id": ref, "bkey": bk, "row": r, "cash": t[0] or 0, "upi": t[1] or 0,
                    "from_who": t[2] or "Patient", "paid_on": t[3] or (at or "")[:10], "who": who, "at": at})
    return out


def part_decide(c, who, wait_id, ok, doc="bhawna"):
    w = c.execute("SELECT bkey FROM lab_bal WHERE id=? AND kind='part_wait'", (wait_id,)).fetchone()
    if not w:
        raise ValueError("Not found")
    if c.execute("SELECT 1 FROM lab_bal WHERE kind IN ('part_ok','part_no') AND ref=?", (wait_id,)).fetchone():
        return False
    c.execute("INSERT INTO lab_bal (bkey, kind, ref, doc, who, at) VALUES (?,?,?,?,?,?)",
              (w[0], "part_ok" if ok else "part_no", wait_id, doc, who, stamp()))
    if ok:
        c.execute("INSERT INTO lab_bal (bkey, kind, doc, reason, who, at) VALUES (?,?,?,?,?,?)",
                  (w[0], "release", doc, "part payment approved", who, stamp()))
    add_event(c, "part_ok" if ok else "part_no", who, None, w[0], value=str(wait_id))
    c.commit()
    return True


def payments_on(c, day):
    """Every payment recorded for that day (paid_on), each with its bill row: [{id, bkey, row, cash, upi, from_who, who,
    at, old}] -- old = the bill is from an earlier day (a previous balance received)."""
    out = []
    for rid, bk, cash, upi, fw, who, at, pd, staff in c.execute(
            "SELECT id, bkey, cash, upi, from_who, who, at, IFNULL(paid_on, substr(at,1,10)), staff FROM lab_bal WHERE "
            "kind='taken' AND IFNULL(paid_on, substr(at,1,10))=? ORDER BY id", (day,)):
        r = bal_of(c, bk)
        if not r:
            continue
        out.append({"id": rid, "bkey": bk, "row": r, "cash": cash or 0, "upi": upi or 0,
                    "from_who": fw or staff or "Patient", "staff": staff, "who": who, "at": at, "late": (at or "")[:10] > pd,
                    "old": r["day"] < day})
    # S1418: what a staff member deposited for a patient whose balance only reception's entry holds (no note = not a twin of
    # a line above)
    own = None
    for rid, st, sid, amt, upi, who, at, pd in c.execute(
            "SELECT id, staff, sample_id, amount, upi, who, at, IFNULL(paid_on, substr(at,1,10)) FROM staff_balance WHERE"
            " kind='paid' AND IFNULL(note,'')='' AND IFNULL(paid_on, substr(at,1,10))=? ORDER BY id", (day,)).fetchall():
        own = owed_left(c) if own is None else own
        was = c.execute("SELECT SUM(amount) FROM staff_balance WHERE kind='owed' AND staff=? AND sample_id=?", (st, sid)).fetchone()[0]
        r = _patient_row(c, sid, was or amt or 0, max(0, own.get((st, sid), 0)) if sid else 0)
        out.append({"id": "s%d" % rid, "bkey": r["bkey"], "row": r, "cash": (amt or 0) - (upi or 0), "upi": upi or 0, "from_who": st,
                    "staff": st, "who": who, "at": at, "late": (at or "")[:10] > pd, "old": (r["day"] or day) < day})
    return out


def report_where(r):
    """Where the report of a balance line is: ('held'|'staff'|'doctor'|'patient', words)."""
    if r.get("release") and r["release"].get("reason") != "part payment approved":
        d = dict(BAL_DOCS).get(r["release"]["doc"], r["release"]["doc"])
        return "doctor", "Given on %s's word" % d
    g = r.get("given")
    if g and r.get("holder"):
        return "staff", "With %s (staff)" % r["holder"]
    if g and g.get("to"):
        return "patient", "Given to patient"
    if r.get("release"):
        return "doctor", "Part paid — approved"
    return "held", "Held at lab"


def pay_line(c):
    """For Dr Bhawna's tile (module lab.approvals): part payments waiting + old balances received today."""
    t = today()
    w = part_waits(c)
    pays = payments_on(c, t)
    old = [p for p in pays if p["old"]]
    return {"ok": True, "kit": KIT_S1342, "part_n": len(w), "part_total_p": int(round(sum(x["cash"] + x["upi"] for x in w) * 100)),
            "old_n": len(old), "old_total_p": int(round(sum(p["cash"] + p["upi"] for p in old) * 100)),
            "today_total_p": int(round(sum(p["cash"] + p["upi"] for p in pays) * 100)), "url": "/finance/lab/payments"}


# =====================================================================================================================
# S1427_LAB_TEST_FINDER (NK Pathology, session 728, 16-Dec-2026) -- lab_finder's list (which he passed) tells the journey which lab a
# test goes to and in how many days. tat_rules is re-bound once more: a time agreed on the masters page stands above the list's; a test
# the list says NK does itself (Anti CCP) is no longer "outside"; one it sends out is. A fault in the list: everything as before.
# (tat_rules: folded at S1504.)
# =====================================================================================================================
_FND = {"names": None, "rows": ()}


def _finder():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import lab_finder
    return lab_finder


def _finder_rows(c):
    """[(the Labmate test's name, normalised; goes out?; hours or None)] -- made once for each copy of Labmate's masters."""
    names, _days = test_master(c)
    if _FND["names"] is not names:
        F, rows = _finder(), {}
        for code, nm in names.items():
            if code.startswith("G00") and not re.search(r"CULTURE|C ?/ ?S", nm or "", re.I):
                continue                                                   # a package is never one test of the list
            r = F.row_of(nm)
            if r is not None:
                rows[norm_name(nm)] = (r["w"] != F.N, F.hours(r))
        rows.pop("", None)
        _FND.update(names=names, rows=tuple((k,) + v for k, v in rows.items()))
    return _FND["rows"]


def away_lab(name):
    """The lab a test that goes out usually goes to: 'MDC' for a culture, else 'Agilus'."""
    try:
        return _finder().lab_of(_own(name)) or "Agilus"                    # S1472
    except Exception:                                                      # noqa: BLE001
        return "Agilus"


def away_labs(d):
    """... of all the bill's tests that go out: 'Agilus', 'MDC', or both."""
    return ", ".join(sorted(set(away_lab(t[1]) for t in d["tests"] if t[3] and t[0] not in d["outs"]))) or "Agilus"


def goes_out(d):
    """A test of it usually goes out and nobody has said 'in our lab': a person's word on where it is stands above the list."""
    return bool(d["sent_out"] and not (d["proc"] and not d["proc"]["lab"]))


if __name__ == "__main__":
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    sys.exit(main(sys.argv))
