"""
amir_day.py -- the facts of Amir's day.  (Written once by S1797_AMIR_DAY_ONCE, Sanjeevni session 830, 02-Jan-2027: plan v2.1 step 5.)

Amir's page itself is amir_page.py: one job on the screen, one button (S1758, D1776).  This file holds what that page, the owner's day page,
the visit report (amir_visit) and the owner's Needs-you all read, so each fact is worked out in one place:

  state(cx, day, who)   every fact of the day, read once per request.  light=True is the page's own read: no stock-count stage, no watch.
  settle(cx, S)         the only writes on a read: his corrections cleared once Marg shows them, the one-time jobs proved, the correction and
                        return lists kept in step, the returns count re-made when its inputs moved.  Audited; idle when nothing is to settle.
  tick / _s494_tap      his taps, each a new row; nothing is ever deleted here.
  /finance/amir         his page (amir_page).  /finance/amir/step/<n>, the address of the old seven steps, opens it too.
  /finance/amir/day     the owner's English page of the same day; /day/api/visit-summary the same as data.
  needs_you_lines       what of Amir's work has waited too long, for the owner's hub.

What the rules rest on, kept from the file this replaces (S241 - S1758; its layers are in the repository's history):
  * He is never asked whether a report arrived: the server reads the exports it holds (D469, S244).  _export_fact is the one export fact
    (S603, F-952): the server's own receipts after the visit's first bill-entry tap, never his export tap.
  * He types no bill number.  His bills to enter come from reception's scans (D712).
  * A day left half-done stays open.  A claim is Darpan's to chase (D471).
  * A reopen never erases what he said: a job counts as said only when said after the newest reopen (S533).
  * DUTY_SQL holds the duty map's three questions; DUTY_MAP.json copies them byte for byte and the code here runs them.
  * An outside reader that fails costs its own lines only: his day never waits on it (_soft).
"""
import html
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, redirect, request

bp = Blueprint("amir_day", __name__)

_db = None
_require = None
_unit = "medical"
# Any role on the unit may open the day (the medical unit has one maker, one checker and four viewers; Amir is a viewer).
# Every write records who made it, so the record stays attributable at the wider gate.
_roles = ("maker", "checker", "viewer")

KIT = "S1797_AMIR_DAY_ONCE"
IST = timezone(timedelta(hours=5, minutes=30))

# The two reports that make up the daily pair (D469).
PAIR = (
    ("ITEMWISE", "Item-detail purchase report"),
    ("BILLWISE", "Bill-wise purchase report"),
)
REASONS = (
    ("ok",        "Theek hai"),
    ("self",      "Meri entry galat thi — Marg mein theek kar di"),    # S444 (F-670): his own slip -- no claim; clears itself
    ("short",     "Kam maal aaya"),
    ("nodeal",    "Deal nahi mili"),
    ("discount",  "Discount kam"),
    ("supplier",  "Supplier galat likha"),
    ("other",     "Aur koi baat"),
)
REASON_MAP = dict(REASONS)
# S587 (fix D of D737; the approved mock-up): the DISPLAY order of the steps -- Marg sudhar (id 6) before the Export (id 3), so the purchase
# report is taken after every entry of the morning.  Ids never change: every route, S.done, the gate, amir_step_log.step and the duty map's
# due_sql keep them (history is not rewritten).  pos(id) is the number the banner shows; id_at(pos) the step at that position.
ORDER = (1, 2, 6, 3, 4, 5, 7)


def pos(step_id):
    return ORDER.index(int(step_id)) + 1


_STAMP14 = re.compile(r"^(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})$")      # Marg's own YYYYMMDD-HHMMSS stamp
# S244: how long a freshly exported report may be in transit before the screen stops saying "aa rahi hai".  The clock starts when
# HE says he has exported (the newest step-3 row), never when the page is opened.
try:
    EXPORT_GRACE_MIN = int(os.environ.get("AMIR_EXPORT_GRACE_MIN") or 6)
except (TypeError, ValueError):
    EXPORT_GRACE_MIN = 6
if EXPORT_GRACE_MIN < 1 or EXPORT_GRACE_MIN > 60:
    EXPORT_GRACE_MIN = 6
# S246: bills dated before this are settled and never shown again (owner, 13-Sep-2026).  S533: a literal (the env override is gone).
BILLS_FROM = "2026-09-01"

# ---- the owner's settings (S444, S488, S494): setting rows; these are the defaults ----
S444_TOL_P = 100                                     # Rs 1 -- "equal within Rs 1"
S444_DUTY_MAP = os.environ.get("DUTY_MAP_JSON", "/root/deploy/repo/claude_code_briefs/DUTY_MAP.json")
S444_DEFAULTS = {"amir.salt_owed_days": 2, "amir.self_exports": 2, "amir.claim_open_days": 7, "amir.voucher_visits": 2,
                 "amir.proof_wait_hours": 48, "amir.refused_keep_hours": 36, "amir.job_wait_days": 10}
S444_NOTES = {"amir.salt_owed_days": "S444: visits a SALT WISE ITEM LIST may be owed before the owner's Needs-you line (S533: visit days)",
              "amir.self_exports": "S444: bill-wise exports after Amir's own correction before the owner's line",
              "amir.claim_open_days": "S444: days a claim for Darpan may stay open before the owner's line",
              "amir.voucher_visits": "S444: Amir's visits without opening the count vouchers before the owner's line",
              "amir.proof_wait_hours": "S488: hours a count's voucher proof may wait before the owner's warn line",
              "amir.refused_keep_hours": "S488: hours a refused report stays on the owner's Needs-you list (kept past midnight)",
              "amir.job_wait_days": "Amir's one-time Marg jobs: days before your Needs-you list names them"}

# ---- his one-time Marg jobs (S494, D686) and the questions among them (S814, S971, S973) ----
S494_DDL = ("CREATE TABLE IF NOT EXISTS amir_job (id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, subject TEXT NOT NULL, "
            "text_hi TEXT, sub_hi TEXT, created_at TEXT NOT NULL, created_by TEXT, show_from TEXT, said_at TEXT, said_by TEXT, said_what TEXT, "
            "done_at TEXT, done_how TEXT)")
S494_KINDS = {"ask": -1, "category": 0, "vendor_bill": 1, "tap": 2}      # S814: "ask" -- the owner's question from the Marg watch, first on the card
S814_ANS = {"fixed": "Marg mein theek kar diya", "right": "Sahi hai, galti nahi", "supplier": "Supplier ne bill badla", "unknown": "Pata nahi",
            "returned": "Grahak ne maal wapas kiya", "mistake": "Bill galti se bana tha",
            # S971 (kit B, D1091 -- mock-ups v7/v9): Marg's newer report lacks his voucher . a voucher nobody asked for
            "made": "Ab bana diya", "already": "Pehle bana chuka hoon",
            "vmistake": "Galti se bana", "vcount": "Ginti mein farak tha", "vbatch": "Batch theek kiya", "vdump": "Kharab / expiry",
            "printed": "Print diya — reception ko"}
S973_PRT = re.compile(r"^S973:prt:(\d+):([A-Z0-9]{0,8})$")     # the ask's id and its voucher number ('' when Amir named none)
S494_CAT_TYPE = "CATEGORY_WISE_ITEM_LIST"
# S533: a reopen no longer erases what he said -- it stamps reopened_at; a job counts as SAID only when said after the newest reopen.
S494_SAID = "said_at IS NOT NULL AND said_at > COALESCE(reopened_at, '')"
S494_OPEN = "show_from IS NOT NULL AND done_at IS NULL AND NOT (" + S494_SAID + ")"
S488_WHYS = ("no_closing", "no_figure", "pur_behind", "no_before", "rebased", "absent")   # S603 (F-786): absent = Marg's closing does not print them

# ---- what is his to key on a purchase return (scan_register S740 / S1017); the days he worked by AnyDesk (S1256); the month's payments (S1733) ----
S740_DO = ("do_revised", "do_full", "do_return", "do_own", "do_amount", "do_goods")
S1256_FROM = "2026-12-13"                                      # AnyDesk days counted from the install day
S1256_DDL = "CREATE TABLE IF NOT EXISTS s1256_register (bill_id INTEGER PRIMARY KEY, done_at TEXT NOT NULL, done_by TEXT)"
# A month's supplier payments go out by NEFT in the next month; once the bank's message confirms them (purchase_neft_event, confirmed), Amir
# enters the payments into Marg.  No Marg report that reaches the server carries payment entries, so Amir says it: one line on his Marg sudhar
# card for every month from 2026-11 whose NEFT payments are confirmed and not yet marked, two taps "Marg में entry कर दी".  The record:
# amir_marg_pay(month 'YYYY-MM', done_at IST, done_by) -- the packs page's step 5 'Entered in Marg by Amir' reads it (the parent told).
# Off: /root/finance/_off/S1733_OFF (or ALL_OFF) -- the card exactly as before.
S1733_FROM = "2026-11"
S1733_DDL = ("CREATE TABLE IF NOT EXISTS amir_marg_pay (month TEXT PRIMARY KEY, done_at TEXT NOT NULL, done_by TEXT NOT NULL DEFAULT '', "
             "note TEXT NOT NULL DEFAULT '')")
S446_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")

# ---- the duty map's three SQLs (DUTY_MAP.json copies them byte-equal; the code below RUNS them) ----
_BILLS_BASE = ("SELECT b.id, b.first_seen_day FROM purchase_bill b JOIN purchase_export e ON e.md5 = b.bw_md5 "
               "WHERE e.type = 'BILLWISE' AND e.superseded_by IS NULL AND b.bill_date >= '%s'" % BILLS_FROM)
_BILLS_UNANSWERED = (" AND NOT EXISTS (SELECT 1 FROM amir_bill_answer a WHERE a.bill_id = b.id OR (a.bill_id IS NULL AND "
                     "a.supplier_norm = b.supplier_norm AND a.bill_no = b.bill_no AND a.bill_date = b.bill_date))")
_SALT_LAST_S444 = ("SELECT MAX(substr(replace(received_at,'T',' '),1,19)) FROM mi_file "
                   "WHERE type='SALT_WISE_ITEM_LIST' AND verdict='VERIFIED'")
# S763 (F-802, D879): the newest moment the server has a verified salt list for -- its first receipt (mi_file), or the moment the very same
# bytes were EXPORTED AGAIN (setting 'mi_again:SALT_WISE_ITEM_LIST', moved forward only by marg_door._s763_again). mi_file is never moved.
_SALT_LAST = ("SELECT MAX(t) FROM (SELECT substr(replace(received_at,'T',' '),1,19) AS t FROM mi_file "
              "WHERE type='SALT_WISE_ITEM_LIST' AND verdict='VERIFIED' UNION ALL "
              "SELECT substr(replace(value,'T',' '),1,19) AS t FROM setting WHERE key='mi_again:SALT_WISE_ITEM_LIST' AND value <> '')")


def _salt_due(last):
    return ("WITH l(t) AS (" + last + ") SELECT COUNT(*) AS n, MIN(substr(replace(s.done_at,'T',' '),1,19)) AS since "
            "FROM purchase_salt_task s, l WHERE COALESCE(s.done,0) = 1 AND s.done_at IS NOT NULL AND s.done_at <> '' "
            "AND (l.t IS NULL OR substr(replace(s.done_at,'T',' '),1,19) > l.t)")

_SALT_DUE_S444 = _salt_due(_SALT_LAST_S444)                              # S763: a copy with no setting table is read as before
DUTY_SQL = {
    "amir.bills_answer": "SELECT COUNT(*) AS n, MIN(first_seen_day) AS since FROM (" + _BILLS_BASE + _BILLS_UNANSWERED + ")",
    "amir.own_correction": "SELECT COUNT(*) AS n, MIN(substr(replace(marked_at,'T',' '),1,19)) AS since FROM amir_self_wait WHERE cleared_at IS NULL",
    "amir.salt_list": _salt_due(_SALT_LAST),                            # S763 (F-802): the same list exported again counts
}


# ==========================================================================================================================================
# clock and text
# ==========================================================================================================================================
def _now():
    return datetime.now(IST)


def _today():
    return _now().strftime("%Y-%m-%d")


def _stamp():
    return _now().strftime("%Y-%m-%d %H:%M:%S")


def _norm_ts(s):
    """Any stored time -> 'YYYY-MM-DD HH:MM:SS' so stamps of different writers compare as text (charter 11): Marg's YYYYMMDD-HHMMSS,
    ISO with a 'T' and a zone, or a space."""
    if not s:
        return None
    s = str(s).strip()
    m = _STAMP14.match(s)
    if m:
        return "%s-%s-%s %s:%s:%s" % m.groups()
    s = s.replace("T", " ")
    if len(s) >= 19:
        return s[:19]
    if len(s) == 16:
        return s + ":00"
    if len(s) == 10:
        return s + " 00:00:00"
    return None


def _hhmm(s):
    t = _norm_ts(s)
    return t[11:16] if t else ""


def _dm_hm(ts, time=True):
    """'2026-09-13 08:12:00' -> '13-09 08:12' (time=False: '13-09'); '' when it cannot be read."""
    t = _norm_ts(ts)
    if not t:
        return ""
    return ("%s-%s %s" % (t[8:10], t[5:7], t[11:16])) if time else ("%s-%s" % (t[8:10], t[5:7]))


def _ddmmyyyy(day):
    """'2026-09-13' -> '13-09-2026' -- the shape Marg's own date boxes use."""
    d = str(day or "")[:10]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
        return str(day or "")
    return "%s-%s-%s" % (d[8:10], d[5:7], d[:4])


def _mins_since(ts):
    t = _norm_ts(ts)
    if not t:
        return None
    try:
        d = datetime.strptime(t, "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
    except (TypeError, ValueError):
        return None
    return max(0, int((_now() - d).total_seconds() // 60))


def _days_since(ts):
    """Calendar days from a stored stamp's day to today (IST); None when it cannot be read."""
    t = _norm_ts(ts)
    if not t:
        return None
    try:
        return (datetime.strptime(_today(), "%Y-%m-%d") - datetime.strptime(t[:10], "%Y-%m-%d")).days
    except ValueError:
        return None


def _rupees(paise):
    """Paise -> '1,234' (whole rupees); '-' when there is no figure."""
    try:
        return "{:,}".format(int(round(int(paise) / 100.0)))
    except (TypeError, ValueError):
        return "-"


def _s1733_rs(p):
    """paise -> Indian grouping, whole rupees: 34868100 -> '3,48,681'."""
    try:
        s = str(int(round(int(p or 0) / 100.0)))
    except (TypeError, ValueError):
        return "0"
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(([head] if head else []) + parts) + "," + tail


def _esc(v):
    return html.escape("" if v is None else str(v))


def _plural(n, one, many):
    return one if int(n) == 1 else many


# ==========================================================================================================================================
# schema -- one function, once per process per database file (additive, never at import)
# ==========================================================================================================================================
_ENSURED = set()


def _db_file(cx):
    try:
        for r in cx.execute("PRAGMA database_list").fetchall():
            if r[1] == "main":
                return r[2] or ("mem:%d" % id(cx))
    except Exception:                                                  # noqa: BLE001
        pass
    return "mem:%d" % id(cx)


def _cols(cx, table):
    return {r[1] for r in cx.execute("PRAGMA table_info(%s)" % table).fetchall()}


def ensure(cx):
    """amir_day, amir_step_log, amir_bill_answer, amir_claim, amir_self_wait (+bill_id), amir_job (+reopened_at) and their indexes.
    CREATE IF NOT EXISTS / ALTER only where absent.  The two older tables (the step ticks and the bill dispositions) are history: never created, read or
    written here (data_s533 copied them)."""
    key = _db_file(cx)
    if key in _ENSURED:
        return
    cx.execute("CREATE TABLE IF NOT EXISTS amir_day (day TEXT PRIMARY KEY, opened_at TEXT, closed_at TEXT, closed_by TEXT, "
               "reopened_at TEXT, reopened_by TEXT)")
    cx.execute("CREATE TABLE IF NOT EXISTS amir_step_log (id INTEGER PRIMARY KEY, day TEXT NOT NULL, step INTEGER NOT NULL, "
               "done_at TEXT NOT NULL, by_user TEXT, note TEXT, replaces INTEGER)")
    cx.execute("CREATE INDEX IF NOT EXISTS ix_amir_step_log_day ON amir_step_log (day, step, id)")
    cx.execute("CREATE TABLE IF NOT EXISTS amir_bill_answer (id INTEGER PRIMARY KEY, bill_id INTEGER, supplier_norm TEXT NOT NULL, "
               "bill_no TEXT NOT NULL, bill_date TEXT NOT NULL, day TEXT, reason TEXT NOT NULL, by_user TEXT, at TEXT NOT NULL, "
               "note TEXT, replaces INTEGER)")
    cx.execute("CREATE INDEX IF NOT EXISTS ix_amir_bill_answer_bill ON amir_bill_answer (bill_id, id)")
    cx.execute("CREATE INDEX IF NOT EXISTS ix_amir_bill_answer_triple ON amir_bill_answer (supplier_norm, bill_no, bill_date, id)")
    cx.execute("""CREATE TABLE IF NOT EXISTS amir_claim(
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier      TEXT,
        supplier_norm TEXT,
        bill_no       TEXT,
        bill_date     TEXT,
        amount_p      INTEGER,
        reason        TEXT,
        raised_by     TEXT,
        raised_at     TEXT,
        state         TEXT NOT NULL DEFAULT 'open',
        contacted_note TEXT,
        settled_outcome TEXT,
        settled_at    TEXT,
        settled_by    TEXT,
        closed_auto   INTEGER NOT NULL DEFAULT 0
    )""")
    cx.execute("CREATE INDEX IF NOT EXISTS ix_amir_claim_state ON amir_claim(state, raised_at)")
    cx.execute("""CREATE TABLE IF NOT EXISTS amir_self_wait(
        supplier_norm TEXT NOT NULL,
        bill_no       TEXT NOT NULL,
        bill_date     TEXT NOT NULL,
        marked_at     TEXT NOT NULL,
        marked_by     TEXT,
        marg_p        INTEGER,                 -- Marg's amount on the newest export when he said 'self'
        paper_p       INTEGER,                 -- the paper's amount then
        paper_src     TEXT,
        export_md5    TEXT,                    -- that newest bill-wise export
        export_at     TEXT,                    -- its received_at: only LATER exports can clear the bill
        cleared_at    TEXT,
        cleared_how   TEXT,
        PRIMARY KEY(supplier_norm, bill_no, bill_date))""")
    if "bill_id" not in _cols(cx, "amir_self_wait"):
        cx.execute("ALTER TABLE amir_self_wait ADD COLUMN bill_id INTEGER")
    cx.execute(S494_DDL)
    if "reopened_at" not in _cols(cx, "amir_job"):
        cx.execute("ALTER TABLE amir_job ADD COLUMN reopened_at TEXT")
    cx.commit()
    _ENSURED.add(key)


def _table_exists(cx, name):
    return cx.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def _setting(cx, key):
    try:
        r = cx.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        v = r[0] if r is not None else None
        return max(0, int(v)) if v not in (None, "") else S444_DEFAULTS[key]
    except Exception:                                                  # noqa: BLE001
        return S444_DEFAULTS[key]


def _audit(cx, who, action, ref, detail):
    """Every write of this file leaves one purchase_audit row.  A failed audit is said on stderr; the write still commits."""
    try:
        d = dict(detail or {})
        d.setdefault("kit", KIT)
        cx.execute("INSERT INTO purchase_audit (at, who, action, ref, detail) VALUES (?,?,?,?,?)",
                   (_stamp(), who, action, ref, json.dumps(d, sort_keys=True, default=str)))
    except Exception as e:                                             # noqa: BLE001
        print("amir_day: audit %s %s not written: %s" % (action, ref, str(e)[:120]), file=sys.stderr)


def _export_day_sql(p=""):
    """The DAY of a purchase_export row, in SQL, from Marg's own stamp -- one expression, purchase_app's (S533)."""
    import purchase_app                                                # noqa: PLC0415
    return purchase_app.EXPORT_DAY_SQL.format(p=p)


# ==========================================================================================================================================
# the facts, each read in one place
# ==========================================================================================================================================
class State(object):
    pass


def _door_receipt(cx, kind, day, first):
    """S678: the server's OWN receipt of a pair report -- the newest VERIFIED mi_file of type PURCHASE_<kind> that Marg stamped on `day`
    (its YYYYMMDD-HHMMSS name) and whose printed period covers first..day -> {stamp, at (hh:mm)}; None when there is none.  The door
    takes the medical PC's push within seconds; purchase_export waits for manojz's pull (29-Oct: manojz asleep 00:22-09:43)."""
    try:
        if not _table_exists(cx, "mi_file"):
            return None
        r = cx.execute("SELECT stamp, received_at FROM mi_file WHERE verdict='VERIFIED' AND type=? AND substr(stamp,1,8)=? "
                       "AND date_from<>'' AND date_to<>'' "
                       "AND substr(date_from,1,10)<=? AND substr(date_to,1,10)>=? ORDER BY stamp DESC LIMIT 1",
                       ("PURCHASE_" + kind, str(day).replace("-", ""), first, day)).fetchone()
    except Exception:                                                  # noqa: BLE001
        return None
    if not r:
        return None
    try:                                                               # a bill entered after this file: the re-export band rules, not the door
        t = cx.execute("SELECT MAX(done_at) FROM amir_step_log WHERE day=? AND step=2", (day,)).fetchone() \
            if _table_exists(cx, "amir_step_log") else None
    except Exception:                                                  # noqa: BLE001
        t = None
    t2 = _norm_ts(t[0]) if (t and t[0]) else None
    if t2 and (_norm_ts(r[1]) or "") < t2:                             # the server's receipt clock against the server's tap clock
        return None
    return {"stamp": r[0], "at": _hhmm(r[0]) or _hhmm(r[1])}


def _export_state(cx, day, wait_since=None):
    """Did today's pair arrive, is each one verified -- and is one still on its way?  (S241 / S243 / S244, kept)

        ok    verified -- arrived, today's stamp, 1st to date
        wait  he has exported and the grace window has not run out yet
        bad   the window ran out, or a file of his DID arrive and is wrong
        none  he has not said he exported yet -- nothing is expected
    S603: of the day's exports the one that COVERS the 1st..today is read first, then the newest (a month-end export taken second no longer
    hides the covering one); a pair that did not arrive carries since = his tap's hh:mm in its reason.
    `wait_since` is the newest step-3 row: the moment he last said the export was taken.  Each entry carries reason (hi) and
    reason_en (the owner's)."""
    waited = _mins_since(wait_since) if wait_since else None
    within = (waited is not None) and (waited < EXPORT_GRACE_MIN)
    ws = _norm_ts(wait_since) if wait_since else None
    out = []
    if not _table_exists(cx, "purchase_export"):
        for kind, label in PAIR:
            out.append({"kind": kind, "label": label, "have": False, "state": "bad", "waited": waited,
                        "reason": "purchase_export table not present yet", "reason_en": "purchase_export table not present yet"})
        return out
    first = day[:8] + "01"
    for kind, label in PAIR:
        row = cx.execute(
            """SELECT md5, period_from, period_to, export_stamp, n_rows, received_at
                 FROM purchase_export
                WHERE type = ?
                  AND superseded_by IS NULL
                  AND """ + _export_day_sql() + """ = ?
             ORDER BY CASE WHEN substr(COALESCE(period_from,''),1,10) <= ? AND substr(COALESCE(period_to,''),1,10) >= ? THEN 0 ELSE 1 END,
                      COALESCE(export_stamp, received_at) DESC
                LIMIT 1""",
            (kind, day, first, day),
        ).fetchone()
        door = _door_receipt(cx, kind, day, first) if str(day) >= _today() else None   # S678: today only -- a past day keeps its own reading
        if row is None and door is not None:
            out.append({"kind": kind, "label": label, "have": False, "state": "wait", "waited": waited, "door": door["at"],
                        "reason": "server par %s baje aa gayi -- padhi ja rahi hai, dobara nahi nikaalni" % door["at"],
                        "reason_en": "at the server since %s (VERIFIED at the door) -- its rows wait for the manojz leg" % door["at"]})
            continue
        if row is None:
            since = None
            if wait_since is None:
                state, why, en = "none", "abhi nikaali nahi gayi", "not received"
            elif within:
                state, why, en = "wait", "file ban gayi hai, aa rahi hai", "still arriving"
            else:
                since = _hhmm(wait_since)                      # S603: since when -- the moment of his tap rides in the reason
                state, why, en = "bad", "%s baje se nahi aayi" % since, "not received since %s (his tap)" % since
            out.append({"kind": kind, "label": label, "have": False, "state": state, "waited": waited, "reason": why, "reason_en": en, "since": since})
            continue
        d = dict(zip(("md5", "period_from", "period_to", "export_stamp", "n_rows", "received_at"), tuple(row)))
        ok_from = (d.get("period_from") or "")[:10] <= first
        ok_to = (d.get("period_to") or "")[:10] >= day
        if not (ok_from and ok_to) and door is not None and (_norm_ts(door["stamp"]) or "") > (_norm_ts(d.get("export_stamp") or d.get("received_at")) or ""):   # S678: a NEWER covering one is at the door
            out.append({"kind": kind, "label": label, "have": False, "state": "wait", "waited": waited, "door": door["at"],
                        "reason": "server par %s baje aa gayi -- padhi ja rahi hai, dobara nahi nikaalni" % door["at"],
                        "reason_en": "at the server since %s (VERIFIED at the door) -- its rows wait for the manojz leg" % door["at"]})
            continue
        if not (ok_from and ok_to):
            arrived = _norm_ts(d.get("export_stamp") or d.get("received_at"))
            fresh = bool(arrived and ws and arrived >= ws)
            if fresh or not within:
                state, why, en = "bad", "tareekh galat hai -- 1 tareekh se aaj tak chahiye", "wrong period -- it must run from the 1st to today"
            else:
                state, why, en = "wait", "file ban gayi hai, aa rahi hai", "still arriving"
            out.append({"kind": kind, "label": label, "have": False, "state": state, "waited": waited, "rows": d.get("n_rows"),
                        "at": _hhmm(d.get("export_stamp") or d.get("received_at")), "reason": why, "reason_en": en})
            continue
        out.append({"kind": kind, "label": label, "have": True, "state": "ok", "waited": waited, "rows": d.get("n_rows"),
                    "period": "%s se %s" % (_ddmmyyyy(d.get("period_from")), _ddmmyyyy(d.get("period_to"))),
                    "period_en": "%s to %s" % (_ddmmyyyy(d.get("period_from")), _ddmmyyyy(d.get("period_to"))),
                    "at": _hhmm(d.get("export_stamp") or d.get("received_at"))})
    return out


def _export_fact(cx, day):
    """S603 (F-952): THE export fact of a visit day, in one place -- (lo, fact, t2).  lo = the day's OLDEST step-2 tap ('Sab bill daal diye'),
    t2 = its newest; fact = the newest moment the SERVER received a purchase export after lo: a VERIFIED mi_file of the pair's families (the
    collector) or a purchase_export row of them (the pusher; superseded or not -- a receipt is a receipt), any day (a file landing after midnight
    counts).  Every moment through _norm_ts.  (None, None, None) when the day has no step-2 tap.  Read by _reexport_due (his band) and by
    _s603_export_lines (the owner's line) -- never his step-3 tap."""
    if not _table_exists(cx, "amir_step_log"):
        return None, None, None
    r = cx.execute("SELECT MIN(done_at), MAX(done_at) FROM amir_step_log WHERE day=? AND step=2", (day,)).fetchone()
    lo = _norm_ts(r[0]) if (r and r[0]) else None
    t2 = _norm_ts(r[1]) if (r and r[1]) else None
    if not lo or not t2:
        return None, None, None
    facts = []
    for table, sql in (("mi_file", "SELECT MAX(substr(replace(received_at,'T',' '),1,19)) FROM mi_file WHERE verdict='VERIFIED' "
                                   "AND type IN ('PURCHASE_BILLWISE','PURCHASE_ITEMWISE','PURCHASE_BILLITEMWISE') AND substr(replace(received_at,'T',' '),1,19) > ?"),
                       ("purchase_export", "SELECT MAX(substr(replace(received_at,'T',' '),1,19)) FROM purchase_export "
                                           "WHERE type IN ('BILLWISE','ITEMWISE','BILLITEMWISE') AND substr(replace(received_at,'T',' '),1,19) > ?")):
        try:
            if _table_exists(cx, table):
                x = cx.execute(sql, (lo,)).fetchone()
                f = _norm_ts(x[0]) if (x and x[0]) else None
                if f:
                    facts.append(f)
        except Exception:                                                  # noqa: BLE001
            pass
    return lo, (max(facts) if facts else None), t2


def _reexport_due(cx, day, ticks):
    """S587 (F-926 / D737 D), rewritten by S603 (F-952): (due, since) -- True when the day's newest step-2 tap ('Sab bill daal diye') is later
    than the day's export FACT (_export_fact: the server's newest receipt of a purchase export after the day's first step-2 tap).  Rests on his
    step-2 taps and the server's own receipts -- never on his step-3 tap (F-952: on 18-Oct the tap cleared the band and no file ever came).
    (False, None) while no fact exists yet (then the step-4 gate says the report is not taken; no band before the visit's first file).
    `ticks` is kept for the callers and is unused here.  since = the newest step-2 tap's moment."""
    _lo, fact, t2 = _export_fact(cx, day)
    if not t2 or not fact:
        return False, None
    return (t2 > fact), t2


def _answers(cx):
    """Every amir_bill_answer row, oldest first, keyed two ways: {bill_id: [rows]} and {(sn, no, date): [rows]} (bill_id NULL only)."""
    by_id, by_triple = {}, {}
    if not _table_exists(cx, "amir_bill_answer"):
        return by_id, by_triple
    for r in cx.execute("SELECT id, bill_id, supplier_norm, bill_no, bill_date, day, reason, by_user, at, note, replaces "
                        "FROM amir_bill_answer ORDER BY id").fetchall():
        a = dict(zip(("id", "bill_id", "supplier_norm", "bill_no", "bill_date", "day", "reason", "by_user", "at", "note", "replaces"), tuple(r)))
        if a["bill_id"] is not None:
            by_id.setdefault(int(a["bill_id"]), []).append(a)
        else:
            by_triple.setdefault((a["supplier_norm"], a["bill_no"], a["bill_date"]), []).append(a)
    return by_id, by_triple


def _newest_answer(ans, bill_id, sn, bno, bdt):
    """The newest answer of one bill: MAX(id) over its rows by bill_id, and the rows with no bill_id that carry its triple."""
    by_id, by_triple = ans
    rows = list(by_id.get(int(bill_id), [])) if bill_id is not None else []
    rows += by_triple.get((sn, bno, bdt), [])
    return max(rows, key=lambda a: a["id"]) if rows else None


def _bills(cx, day, ans):
    """The bills of the base set (DUTY_SQL["amir.bills_answer"]'s inner select without its answer filter) in four states by the newest
    answer: pending (none -- today = first sight today, carry = earlier), waiting (his own 'self'), flagged (not ok), answered (ok, not
    listed).  The pending set is the duty's own SQL; one "since when": purchase_bill.first_seen_day."""
    out = dict(today=[], carry=[], flagged=[], waiting=[], by_id={})
    if not (_table_exists(cx, "purchase_bill") and _table_exists(cx, "purchase_export") and _table_exists(cx, "amir_bill_answer")):
        return out
    try:
        base = [int(r[0]) for r in cx.execute(_BILLS_BASE).fetchall()]
        pending = {int(r[0]) for r in cx.execute(_BILLS_BASE + _BILLS_UNANSWERED).fetchall()}
    except Exception as e:                                             # noqa: BLE001 -- first_seen_day not yet there: said, not hidden
        print("amir_day: the bills could not be read: %s" % str(e)[:160], file=sys.stderr)
        return out
    if not base:
        return out
    rows = {}
    q = ("SELECT b.id, b.supplier_norm, b.bill_no, b.bill_date, b.supplier, b.amount_p, b.bw_amount_p, b.scan_bill_id, b.bw_md5, "
         "COALESCE(b.first_seen_day, " + _export_day_sql("e.") + ") AS first_seen_day, e.export_stamp, e.received_at "
         "FROM purchase_bill b JOIN purchase_export e ON e.md5 = b.bw_md5 WHERE b.id IN (%s)")
    for i in range(0, len(base), 400):
        chunk = base[i:i + 400]
        for r in cx.execute(q % ",".join("?" * len(chunk)), chunk).fetchall():
            d = dict(zip(("id", "supplier_norm", "bill_no", "bill_date", "supplier", "amount_p", "bw_amount_p", "scan_bill_id", "bw_md5",
                          "first_seen_day", "export_stamp", "export_received"), tuple(r)))
            d["marg_p"] = d["bw_amount_p"] if d["bw_amount_p"] is not None else d["amount_p"]
            rows[d["id"]] = d
    for bid, d in rows.items():
        a = _newest_answer(ans, bid, d["supplier_norm"], d["bill_no"], d["bill_date"])
        d["answer"] = a
        if bid in pending:
            (out["today"] if d["first_seen_day"] == day else out["carry"]).append(d)
        elif a and a["reason"] == "self":
            out["waiting"].append(d)
        elif a and a["reason"] != "ok":
            out["flagged"].append(d)
        out["by_id"][bid] = d
    for k in ("today", "carry", "flagged", "waiting"):
        out[k].sort(key=lambda x: ((x.get("bill_date") or ""), (x.get("supplier") or "")), reverse=True)
    return out


def _scan_links(cx, bill_ids):
    """{bill_id: asset_bill_id} -- purchase_bill.scan_bill_id first, else the newest purchase_scan_link row (S439 / S440's order)."""
    out = {}
    if not bill_ids:
        return out
    try:
        if _table_exists(cx, "purchase_scan_link"):
            ids = list(bill_ids)
            for i in range(0, len(ids), 400):
                chunk = ids[i:i + 400]
                for bid, sid in cx.execute("SELECT bill_id, MAX(asset_bill_id) FROM purchase_scan_link WHERE bill_id IN (%s) GROUP BY bill_id"
                                           % ",".join("?" * len(chunk)), chunk).fetchall():
                    if sid is not None:
                        out[int(bid)] = int(sid)
    except Exception:                                                  # noqa: BLE001
        pass
    return out


def _paper(cx, bills):
    """ONE pass for every listed bill: Marg's amount (its live bill-wise export, with that export's stamp) beside the paper's amount and
    the scan's day.  The paper amount in purchase_scan_state first, else the scan's read total in assets.db -- opened once, read only,
    closed.  Sets b["paper"] = dict(marg_p, export_at, paper_p, scan_day, state ok|diff|noscan|noamount)."""
    if not bills:
        return 0
    links = _scan_links(cx, [b["id"] for b in bills])
    sid_of = {}
    for b in bills:
        sid = b.get("scan_bill_id")
        sid_of[b["id"]] = int(sid) if sid is not None else links.get(b["id"])
    sids = sorted({s for s in sid_of.values() if s is not None})
    paper_amount, scan_info = {}, {}
    opened = 0
    if sids:
        try:
            if "paper_amount" in _cols(cx, "purchase_scan_state"):
                for sid, amt in cx.execute("SELECT asset_bill_id, paper_amount FROM purchase_scan_state WHERE asset_bill_id IN (%s)"
                                           % ",".join("?" * len(sids)), sids).fetchall():
                    if amt is not None:
                        paper_amount[int(sid)] = int(amt)
        except Exception:                                              # noqa: BLE001
            pass
        try:
            import purchase_app                                        # noqa: PLC0415 -- its read-only door to assets.db
            acon = purchase_app._assets_con()
            opened = 1
            if acon is not None:
                try:
                    for r in acon.execute("SELECT id, total_amount, created_at FROM bills WHERE id IN (%s)" % ",".join("?" * len(sids)), sids).fetchall():
                        scan_info[int(r[0])] = (r[1], r[2])
                finally:
                    acon.close()
        except Exception:                                              # noqa: BLE001
            pass
    for b in bills:
        sid = sid_of.get(b["id"])
        marg = b.get("marg_p")
        p = dict(marg_p=marg, export_at=b.get("export_stamp") or b.get("export_received"), paper_p=None, scan_day=None, state="noscan", src=None)
        if sid is not None:
            tot, created = scan_info.get(sid, (None, None))
            p["scan_day"], p["src"] = created, "scan"
            if sid in paper_amount:
                p["paper_p"], p["src"] = paper_amount[sid], "paper"
            elif tot not in (None, ""):
                try:
                    p["paper_p"] = int(round(float(tot) * 100))
                except (TypeError, ValueError):
                    p["paper_p"] = None
            if p["paper_p"] is not None and marg is not None:
                p["state"] = "ok" if abs(int(marg) - int(p["paper_p"])) <= S444_TOL_P else "diff"
            else:
                p["state"] = "noamount"
        b["paper"] = p
    return opened


def _s444_salt(cx):
    """The salt list (rule B, F-839): owed while salt ticks are newer than the newest VERIFIED SALT WISE ITEM LIST by received_at.
    Runs DUTY_SQL["amir.salt_list"]; days / owed_days are Amir's VISIT days since the oldest owed tick (stock_app._s446_visits_since).
    -> dict(pending, ticks, last_list, oldest_tick, days, owed_days, fresh)."""
    out = {"pending": False, "ticks": 0, "last_list": None, "oldest_tick": None, "days": None, "owed_days": None, "fresh": False}
    try:
        again = _table_exists(cx, "setting")                                # S763: every real copy has it; a bare test db may not
        r = cx.execute(_SALT_LAST if again else _SALT_LAST_S444).fetchone()
        out["last_list"] = r[0] if r else None
        r = cx.execute(DUTY_SQL["amir.salt_list"] if again else _SALT_DUE_S444).fetchone()
        n, since = (int(r[0] or 0), r[1]) if r else (0, None)
        if n:
            visits = 0
            try:
                import stock_app                                       # noqa: PLC0415 -- the one rule for his visits
                visits = len(stock_app._s446_visits_since(cx, since))
            except Exception:                                          # noqa: BLE001
                visits = 0
            out.update(pending=True, ticks=n, oldest_tick=since, days=visits, owed_days=visits)
        else:
            out["fresh"] = bool(out["last_list"])
    except Exception:                                                  # noqa: BLE001
        pass
    return out


def _salt_owner(s):
    """The salt list in the owner's English: (css warn|ok|mut, one line) -- rule B, the same fact as Amir's card."""
    s = s or {}
    if s.get("pending"):
        last = ("last list %s" % _dm_hm(s["last_list"])) if s.get("last_list") else "no list seen yet"
        return "warn", ("Waiting for Marg's SALT WISE ITEM LIST -- %d salt task%s ticked since the last list (%s); owed for %d of Amir's visits."
                        % (int(s.get("ticks") or 0), _plural(s.get("ticks") or 0, "", "s"), last, int(s.get("owed_days") or 0)))
    if s.get("fresh"):
        return "ok", "Salt list arrived %s, after the last salt tick." % _dm_hm(s.get("last_list"))
    return "mut", "No salt tick waiting. No SALT WISE ITEM LIST seen yet."


def _s446_prev_months(n=3):
    t = _now()
    y, mo = t.year, t.month
    out = []
    for _i in range(n):
        mo -= 1
        if mo == 0:
            y, mo = y - 1, 12
        out.append("%04d-%02d" % (y, mo))
    return list(reversed(out))                                 # oldest first


def _s494_cat(sp, item, md5=None):
    """Marg's category of an item by its exact name: in one list (its md5), else the newest by as_on. None when there is none."""
    if md5:
        r = sp.q("SELECT value FROM sp_item_fact WHERE fact='category' AND name=? AND source_md5=? LIMIT 1", item, md5)
    else:
        r = sp.q("SELECT value FROM sp_item_fact WHERE fact='category' AND name=? ORDER BY as_on DESC LIMIT 1", item)
    v = str(r[0]["value"] or "").strip() if r else ""
    return v or None


def _s494_label(cx, sp):
    """The orthotic label: the most common newest category among the Orthotics names (the category jobs' items left out); None with
    fewer than ten names carrying one."""
    skip = {r[0] for r in cx.execute("SELECT subject FROM amir_job WHERE kind='category'")}
    count, order = {}, []
    for (nm,) in cx.execute("SELECT item FROM stock_item_section WHERE section='Orthotics' ORDER BY item").fetchall():
        if nm in skip:
            continue
        v = _s494_cat(sp, nm)
        if v:
            if v not in count:
                order.append(v)
            count[v] = count.get(v, 0) + 1
    if sum(count.values()) < 10:
        return None
    return max(order, key=lambda k: (count[k], -order.index(k)))


def _s494_lists(cx, sp):
    """(newest, newest_read): Marg's VERIFIED category lists by received_at -- the newest of all, and the newest the spine has read."""
    out = []
    for md5_, rec, dfrom, dto in cx.execute("SELECT md5, received_at, date_from, date_to FROM mi_file WHERE type=? AND verdict='VERIFIED'",
                                            (S494_CAT_TYPE,)).fetchall():
        at = _norm_ts(rec)
        if at:
            out.append(dict(md5=md5_, at=at, day=(str(dto or "")[:10] or str(dfrom or "")[:10] or at[:10])))
    out.sort(key=lambda x: x["at"], reverse=True)
    newest = out[0] if out else None
    read = None
    for x in out:
        if sp.q("SELECT 1 AS x FROM sp_item_fact WHERE fact='category' AND source_md5=? LIMIT 1", x["md5"]):
            read = x
            break
    return newest, read


def _s494_bank(cx, vendor):
    try:
        return cx.execute("SELECT 1 FROM purchase_vendor_contact WHERE vendor_norm=? AND COALESCE(acct_no,'') <> '' AND COALESCE(ifsc,'') <> ''",
                          (vendor,)).fetchone() is not None
    except Exception:                                          # noqa: BLE001
        return False


def _s494_scanned(cx, vendor):
    try:
        return cx.execute("SELECT 1 FROM purchase_scan_link l JOIN purchase_bill b ON b.id = l.bill_id WHERE b.supplier_norm = ? LIMIT 1",
                          (vendor,)).fetchone() is not None
    except Exception:                                          # noqa: BLE001
        return False


def _s494_read(cx):
    """The jobs, read once: every row not done (for the system's part) and the open ones (his card), the category label and Marg's
    category of each category job's item -- the spine opened once and closed.  dict(rows, jobs, label, newest, read, cat_read, cat_newest)."""
    out = dict(rows=[], jobs=[], label=None, newest=None, read=None, cat_read={}, cat_newest={})
    try:
        rows = [dict(zip(("id", "key", "kind", "subject", "text_hi", "sub_hi", "show_from", "said_at", "said_what", "reopened_at", "done_at", "said"), tuple(r)))
                for r in cx.execute("SELECT id, key, kind, subject, text_hi, sub_hi, show_from, said_at, said_what, reopened_at, done_at, "
                                    "CASE WHEN " + S494_SAID + " THEN 1 ELSE 0 END FROM amir_job ORDER BY id").fetchall()]
        out["rows"] = [r for r in rows if r["done_at"] is None]
        jobs = [r for r in out["rows"] if r["kind"] in S494_KINDS and r["show_from"] is not None and not r["said"]
                and not str(r["key"] or "").startswith("S969:wo:")]   # S1758: the owner's write-offs are amir_vouchers' alone
        jobs.sort(key=lambda j: (S494_KINDS[j["kind"]], j["id"]))
        cats = [r for r in out["rows"] if r["kind"] == "category"]
        if cats:
            sp = None
            try:
                import stock_watch                             # noqa: PLC0415 -- never spine_read.Spine: it raises when the spine is missing
                sp = stock_watch.Spine()
                if sp.ok:
                    out["label"] = _s494_label(cx, sp)
                    if out["label"]:
                        out["newest"], out["read"] = _s494_lists(cx, sp)
                        for j in cats:
                            out["cat_read"][j["subject"]] = _s494_cat(sp, j["subject"], out["read"]["md5"] if out["read"] else None)
                            if out["newest"]:
                                out["cat_newest"][j["subject"]] = _s494_cat(sp, j["subject"], out["newest"]["md5"])
            finally:
                try:
                    if sp is not None and getattr(sp, "con", None) is not None:
                        sp.con.close()
                except Exception:                              # noqa: BLE001
                    pass
            for j in jobs:
                if j["kind"] == "category":
                    j["label"] = out["label"]
        for j in jobs:
            if j["kind"] == "vendor_bill":
                b = cx.execute("SELECT bill_no, bill_date FROM purchase_bill WHERE supplier_norm=? ORDER BY bill_date DESC, id DESC LIMIT 1",
                               (j["subject"],)).fetchone()
                j["bill"] = (b[0], b[1]) if b else None
        out["jobs"] = jobs
    except Exception:                                          # noqa: BLE001
        pass
    return out


def _s1254_sg():
    try:
        import scan_gayab                                     # noqa: PLC0415
        return None if scan_gayab.is_off() else scan_gayab
    except Exception:                                          # noqa: BLE001
        return None


def _s1256_remote_today(S):
    t1 = (S.ticks or {}).get(1)
    return bool(t1 and t1.get("note") == "remote")


def s1256_remote_days(cx):
    """The days whose newest step-1 answer is 'AnyDesk se kaam'."""
    out = []
    for d, note in cx.execute("SELECT day, note FROM amir_step_log l WHERE step=1 AND day>=? AND id=(SELECT MAX(id) FROM amir_step_log x "
                              "WHERE x.day=l.day AND x.step=1)", (S1256_FROM,)).fetchall():
        if note == "remote":
            out.append(str(d))
    return out


def s1256_pending(cx):
    """The bills first carried by Marg's report on an AnyDesk day whose Marg number is not yet in the physical register."""
    days = s1256_remote_days(cx)
    if not days:
        return []
    cx.execute(S1256_DDL)
    q = ("SELECT b.id, b.supplier_norm, b.bill_no, b.bill_date, b.amount_p, b.first_seen_day FROM purchase_bill b WHERE b.first_seen_day IN (%s) "
         "AND b.id NOT IN (SELECT bill_id FROM s1256_register) AND EXISTS (SELECT 1 FROM purchase_export e WHERE e.superseded_by IS NULL AND "
         "(e.md5=b.bw_md5 OR e.md5=b.sw_md5)) ORDER BY b.first_seen_day, b.bill_date, b.id" % ",".join("?" * len(days)))
    return [dict(id=r[0], supplier=r[1] or "", bill_no=r[2] or "", bill_date=r[3] or "", amount_p=r[4] or 0, seen=r[5] or "")
            for r in cx.execute(q, days).fetchall()]


def s1733_due(cx):
    """[(month, amount_p, sms_date)] -- months from S1733_FROM whose NEFT payments are confirmed and Amir has not marked."""
    try:
        cx.execute(S1733_DDL)
        done = {r[0] for r in cx.execute("SELECT month FROM amir_marg_pay")}
        out = []
        for m, a, d in cx.execute("SELECT month, MAX(amount_p), MAX(sms_date) FROM purchase_neft_event WHERE month >= ? "
                                  "AND COALESCE(confirmed_at,'') <> '' GROUP BY month ORDER BY month", (S1733_FROM,)):
            if m not in done:
                out.append((m, int(a or 0), str(d or "")))
        return out
    except Exception:                                          # noqa: BLE001 -- no line rather than a broken page
        return []


# ==========================================================================================================================================
# state -- READ ONCE PER REQUEST.  No write of this file's own (the callees' own writes on read are theirs: the returns desk's sweep, the
# voucher questions' sync, amir_stage's once-only stage events, scans_for_amir's rematch, amir_rate_due's mirror).
# ==========================================================================================================================================
def _soft(what, read, default):
    """One outside fact.  A reader that fails is said in the log and leaves its default: his day never waits on it."""
    try:
        return read()
    except Exception as e:                                     # noqa: BLE001
        print("amir_day: %s could not be read: %s" % (what, str(e)[:200]), file=sys.stderr)
        return default


def _pick_up(cx, who, owner):
    """Before his day is read: the slips scanned since the last look reach the returns desk (S1017); the voucher questions are kept in
    step (S971) -- for Amir's page and the owner's reads, never for another reader."""
    try:
        import purchase_return as PR                           # noqa: PLC0415
        rf = cx.row_factory
        cx.row_factory = sqlite3.Row
        try:
            PR.sweep(cx)
        finally:
            cx.row_factory = rf
    except Exception as e:                                     # noqa: BLE001
        print("amir_day: the returns desk could not be read: %s" % str(e)[:200], file=sys.stderr)
        try:
            cx.rollback()
        except sqlite3.Error:
            pass
    if owner or str(who or "").lower() in ("", "amir"):
        def sync():
            import voucher_inquiry as VI                       # noqa: PLC0415
            VI.sync_maybe(cx)
        _soft("the voucher questions", sync, None)


def state(cx, day, who="", owner=False, light=False):
    """Every fact the pages need, read once.  `owner` adds what only the owner's Needs-you reads (the count's open vouchers); `light` is
    Amir's page: no stage and no watch (the stock report is built for them), and what is new on a scanned bill said beside it."""
    _pick_up(cx, who, owner)
    S = State()
    S.day = day
    # ---- the log: the newest row per step of the day; the close and the reopen
    S.log, S.ticks = [], {}
    if _table_exists(cx, "amir_step_log"):
        for r in cx.execute("SELECT id, step, done_at, by_user, note, replaces FROM amir_step_log WHERE day=? ORDER BY id", (day,)).fetchall():
            row = dict(zip(("id", "step", "done_at", "by_user", "note", "replaces"), tuple(r)))
            S.log.append(row)
            S.ticks[int(row["step"])] = row
    t7 = S.ticks.get(7)
    S.closed = dict(at=t7["done_at"], by=t7["by_user"], id=t7["id"]) if (t7 and t7["note"] == "close") else None
    reo = [r for r in S.log if int(r["step"]) == 7 and r["note"] == "reopen"]
    S.reopened = dict(at=reo[-1]["done_at"], by=reo[-1]["by_user"], id=reo[-1]["id"]) if reo else None
    od = cx.execute("SELECT opened_at FROM amir_day WHERE day=?", (day,)).fetchone() if _table_exists(cx, "amir_day") else None
    S.opened_at = od[0] if od else None
    # ---- the pair of purchase reports
    S.exports = _export_state(cx, day, (S.ticks.get(3) or {}).get("done_at"))
    S.export_wait = any(e.get("state") == "wait" for e in S.exports)
    S.reexport_due, S.reexport_since = _reexport_due(cx, day, S.ticks)   # S587: a bill entered after the export
    # ---- the bills Marg's report carries, and his own corrections waiting for Marg
    S.answers = _answers(cx)
    S.bills = _bills(cx, day, S.answers)
    S.open_waits = []
    if _table_exists(cx, "amir_self_wait"):
        S.open_waits = [dict(zip(("supplier_norm", "bill_no", "bill_date", "marked_at", "marg_p", "paper_p", "export_md5", "export_at", "bill_id"), tuple(r)))
                        for r in cx.execute("SELECT supplier_norm, bill_no, bill_date, marked_at, marg_p, paper_p, export_md5, export_at, bill_id "
                                            "FROM amir_self_wait WHERE cleared_at IS NULL ORDER BY marked_at").fetchall()]
    if S.open_waits:
        _paper(cx, S.bills["today"] + S.bills["carry"] + S.bills["flagged"] + S.bills["waiting"])
    S.salt = _s444_salt(cx)
    _read_count(cx, S, owner, light)
    _read_scans(cx, S, light)
    _read_corrections(cx, S)
    _read_rest(cx, S, day)
    _derive(S)
    return S


def _read_count(cx, S, owner, light):
    """The stock count's stage and its words, the Sunday and the fixes, the open vouchers (the owner's reads)."""
    S.stage, S.sw, S.vouchers_open, S.watch = None, {}, [], dict(sunday=False, fixes=0, bill_pending=[])

    def stage():
        import stock_app                                       # noqa: PLC0415
        S.stage = stock_app.amir_stage(cx)
        S.sw = (stock_app._s521_stage_words(cx, S.stage) or {}) if S.stage else {}

    def watch():
        import stock_watch                                     # noqa: PLC0415
        v = stock_watch.amir_view(cx)
        if v.get("ok"):
            S.watch = dict(sunday=((v.get("plan") or {}).get("status") == "open"), fixes=len(v.get("fixes") or []),
                           bill_pending=list(v.get("bill_pending") or []))
    if not light:
        _soft("the count's stage", stage, None)
        _soft("the stock watch", watch, None)
    if owner:
        def vouchers():
            import stock_app                                   # noqa: PLC0415
            return stock_app.amir_vouchers_open(cx)
        S.vouchers_open = _soft("the count's vouchers", vouchers, [])


def _read_scans(cx, S, light):
    """The scans reception made that Marg's report does not carry (D712) -- less the ones he is being asked about (S849) and the ones he
    said are already in Marg, until the next report (S1253)."""
    S.scans, S.held, S.s849, S.s1253_gayab = [], [], [], []

    def lists():
        import purchase_app                                    # noqa: PLC0415
        r = purchase_app.scans_for_amir(cx)
        S.scans, S.held = list(r.get("list") or []), list(r.get("held") or [])

    def new_on():                                              # S1436: a new pack or price said beside the bill, before he enters it
        import provisional_s781 as PV                          # noqa: PLC0415
        new = PV.new_on_scans(cx, [b["id"] for b in S.scans])
        S.scans = [dict(b, s1436=new.get(int(b["id"])) or []) for b in S.scans]

    def questions():
        import scan_ask                                        # noqa: PLC0415
        ids, S.s849 = scan_ask.amir_view(cx)
        if ids:
            S.scans = [b for b in S.scans if int(b.get("id") or 0) not in ids]

    def gone():
        SG = _s1254_sg()
        if SG is None:
            return
        S.s1253_gayab = SG.gayab_rows(cx)
        waiting = SG.said_state(cx)[0]
        S.scans = [b for b in S.scans if int(b.get("id") or 0) not in waiting]
    _soft("the scanned bills", lists, None)
    if S.scans and light:
        _soft("what is new on the bills", new_on, None)
    _soft("the scan questions", questions, None)
    _soft("the bills gone from Marg", gone, None)


def _read_corrections(cx, S):
    """What Marg still has wrong against the papers: bills (S738), returns to dealers (S740), a dealer's accepted summary (S750), the marks
    reception made on the bill-wise statement (S1007)."""
    S.s738, S.s738_ok, S.s740, S.s740_ok, S.s740_no = [], False, [], False, set()

    def bills():
        import scan_register as SR                             # noqa: PLC0415
        S.s738 = SR.s738_fixes(cx)
        S.s738_ok = True
        if S.s738:                                             # S1436: the line that is wrong, named on the correction
            import provisional_s781 as PV                      # noqa: PLC0415
            for f in S.s738:
                if f.get("kind") in ("less", "more") and f.get("scan") is not None:
                    f["s1436_why"] = PV.why_hi(cx, int(f["bill_id"]))

    def returns():
        import scan_register as SR                             # noqa: PLC0415
        S.s740 = [r for r in SR.s740_model(cx)["returns"] if not r["resolved"]]
        S.s740_ok = True
        ans = SR._s740_answers(cx)
        for f in S.s738:                                       # the bills reception answered "no return is written on it"
            b = cx.execute("SELECT supplier_norm, bill_no, bill_date FROM purchase_bill WHERE id=?", (int(f["bill_id"]),)).fetchone()
            if b is not None and (ans.get((str(b[0]), SR._s740_nl(b[1]), str(b[2]))) or {}).get("answer") == "no":
                S.s740_no.add(int(f["bill_id"]))

    def summary():
        import scan_register as SR                             # noqa: PLC0415
        return SR.s750_amir_enter(cx)

    def marks():
        import purchase_statement                              # noqa: PLC0415
        return purchase_statement.amir_lines(cx)
    _soft("the corrections", bills, None)
    _soft("the returns", returns, None)
    S.s750 = _soft("the dealers' summaries", summary, [])
    S.s1007 = _soft("the bill-wise marks", marks, [])


def _read_rest(cx, S, day):
    """The rates, the one-time jobs, the expiry watch, last month's pair, the register, the month's payments."""
    def rates():
        import stock_app                                       # noqa: PLC0415
        return stock_app.amir_rate_due(cx) or []

    def neft():
        import supplier_msg                                    # noqa: PLC0415
        return {m: bool(supplier_msg.s452_neft_confirmed(cx, m)) for m in _s446_prev_months(3)}

    def expiry():
        import expiry_watch                                    # noqa: PLC0415
        return expiry_watch.amir_rows(cx)

    def batches():
        import expiry_watch                                    # noqa: PLC0415
        return expiry_watch.batch_stock_state(cx)

    def pair():
        import month_asks                                      # noqa: PLC0415
        return month_asks.amir_pairs(cx, day=day)
    S.rates = _soft("the rates", rates, [])
    S.neft_ok = _soft("the NEFT sheets", neft, {})
    S.jobs = _s494_read(cx) if _table_exists(cx, "amir_job") else dict(rows=[], jobs=[], label=None, newest=None, read=None, cat_read={}, cat_newest={})
    S.expiry = _soft("the expiry watch", expiry, [])
    S.batchstock = _soft("the Batch Stock", batches, {})
    S.s864 = _soft("the finished month's pair", pair, [])
    S.s1256_register = _soft("the register's bills", lambda: s1256_pending(cx), [])
    S.s1733 = s1733_due(cx)


# ==========================================================================================================================================
# the derivation -- what is done, what holds the day, what is only said
# ==========================================================================================================================================
def _his_work(S):
    """The kinds of Marg work open for him now: while there is none, his 'corrections done' is not needed."""
    kinds = (("stage", S.stage and any(x.get("anchor") for x in (S.sw or {}).get("lines") or [])),
             ("sunday", S.watch.get("sunday")), ("fixes", S.watch.get("fixes")), ("scans", S.scans), ("rates", S.rates),
             ("jobs", (S.jobs or {}).get("jobs")), ("expiry", any(r[3] for r in S.expiry or [])), ("corrections", S.s738),
             ("returns", any(r.get("stage") in S740_DO for r in S.s740)), ("summaries", S.s750), ("questions", S.s849),
             ("month", S.s864), ("marks", any(f.get("amir_said") != "marg_right" for f in S.s1007)), ("payments", S.s1733))
    return [k for k, v in kinds if v]


def _derive(S):
    S.his_work = _his_work(S)
    b = S.bills
    S.done = {
        1: 1 in S.ticks,
        2: 2 in S.ticks,
        3: 3 in S.ticks,
        4: all(e["have"] for e in S.exports),                  # proven, never ticked
        5: True,                                               # S1758: the system compares the bills with their papers, he taps none
        6: (6 in S.ticks) or (not S.his_work),
        7: S.closed is not None,
    }
    gate = []                                                  # [(step, the owner's words)]
    if not S.done[2]:
        gate.append((2, "bills not confirmed entered"))
    if S.reexport_due:                                         # S587: the day waits for a fresh export
        gate.append((3, "re-export due: a bill was entered after the export"))
    for e in S.exports:
        if e["have"]:
            continue
        gate.append((4, {"wait": "%s still arriving" % e["label"], "none": "%s not received" % e["label"]}.get(
            e.get("state"), "%s bad: %s" % (e["label"], e.get("reason_en") or e.get("reason") or ""))))
    n = len(b["today"]) + len(b["carry"])
    if n:
        gate.append((5, "%d bill%s still to tap" % (n, _plural(n, "", "s"))))
    if not S.done[6]:
        gate.append((6, "Marg corrections not confirmed"))
    S.gate_open = gate
    extra = []
    if S.salt.get("pending"):
        extra.append("SALT WISE ITEM LIST not received")
    if S.stage and (S.sw or {}).get("card_hi") and (S.sw or {}).get("owner_en"):
        extra.append(S.sw["owner_en"])
    if b["flagged"]:
        extra.append("flagged bills: %d" % len(b["flagged"]))
    if b["waiting"]:
        extra.append("his corrections awaiting Marg: %d" % len(b["waiting"]))
    S.extra = extra


def _next_step(S):
    for n in ORDER:                                            # S587: the display order (ids unchanged)
        if n == 7:
            continue
        if n == 4 and S.export_wait and not S.done.get(4):   # S244: a report in transit never parks him on step 4
            continue
        if not S.done.get(n):
            return n
    return 7


def owner_state_line(S):
    """The owner's state line for the day: (head, second line or '')."""
    if S.closed:
        head = "CLOSED at %s" % _hhmm(S.closed["at"])
    elif S.gate_open:
        head = "OPEN — holding: " + "; ".join(g[1] for g in S.gate_open)
    else:
        head = "OPEN — ready to close"
    if S.reopened:
        head += " (reopened %s by %s)" % (_hhmm(S.reopened["at"]), S.reopened["by"] or "?")
    second = ("not holding: " + "; ".join(S.extra)) if S.extra else ""
    return head, second


# ==========================================================================================================================================
# settle -- the ONLY writes of this file on a read (Amir's page and Needs-you; never the owner's day or the visit summary)
# ==========================================================================================================================================
def _bill_row(cx, bill_id, sn, bno, bdt):
    cols = ("id", "supplier_norm", "bill_no", "bill_date", "supplier", "amount_p", "bw_amount_p", "bw_md5", "scan_bill_id")
    r = None
    if bill_id is not None:
        r = cx.execute("SELECT %s FROM purchase_bill WHERE id=?" % ", ".join(cols), (int(bill_id),)).fetchone()
    if r is None and sn is not None:
        r = cx.execute("SELECT %s FROM purchase_bill WHERE supplier_norm=? AND bill_no=? AND bill_date=? ORDER BY id DESC LIMIT 1" % ", ".join(cols),
                       (sn, bno, bdt)).fetchone()
    if r is None:
        return None
    d = dict(zip(cols, tuple(r)))
    d["marg_p"] = d["bw_amount_p"] if d["bw_amount_p"] is not None else d["amount_p"]
    return d


def _export_row(cx, md5):
    if not md5:
        return None
    r = cx.execute("SELECT md5, received_at, export_stamp, superseded_by FROM purchase_export WHERE md5=?", (md5,)).fetchone()
    return dict(zip(("md5", "received_at", "export_stamp", "superseded_by"), tuple(r))) if r else None


def _self_clear(cx, S, notes):
    """His 'Meri entry galat thi' waits clear THEMSELVES, judged only on exports received LATER than the one he flagged:
      (i)   the bill's live bill-wise export carries the paper's amount (+-Rs 1)          -> marg_matches, a system 'ok' row
      (i-b) no paper amount known and that export's amount differs from the one he flagged -> marg_changed, a system 'ok' row
      (ii)  the export the bill names has been superseded (Marg no longer lists the bill)  -> left_export, a system 'ok' row
      (iii) his own newest answer is no longer 'self'                                      -> 'answered <reason>', no system row
    His row is never touched: a system row replaces it.  Returns the count cleared."""
    n = 0
    for w in list(S.open_waits):
        sn, bno, bdt = w["supplier_norm"], w["bill_no"], w["bill_date"]
        b = _bill_row(cx, w.get("bill_id"), sn, bno, bdt)
        bid = b["id"] if b else w.get("bill_id")
        a = _newest_answer(S.answers, bid, sn, bno, bdt)
        if not a or a["reason"] != "self":
            how = "answered %s" % ((a or {}).get("reason") or "-")
            cx.execute("UPDATE amir_self_wait SET cleared_at=?, cleared_how=? WHERE supplier_norm=? AND bill_no=? AND bill_date=? AND cleared_at IS NULL",
                       (_stamp(), how, sn, bno, bdt))
            _audit(cx, "system", "amir_self_cleared", "%s|%s|%s" % (sn, bno, bdt), {"how": how, "bill_id": bid})
            S.open_waits.remove(w)
            n += 1
            continue
        if not b:
            continue
        ex_at = _norm_ts(w.get("export_at")) or ""
        e = _export_row(cx, b["bw_md5"])
        if not e:
            continue
        how, note, said = None, None, None
        if e["superseded_by"]:
            sup = _export_row(cx, e["superseded_by"])
            if sup and (_norm_ts(sup["received_at"]) or "") > ex_at:
                how, note = "left_export", "auto: the bill left the live export"
                said = "%s bill %s — Marg ki nayi export mein yeh bill nahi hai; aapka 'galat thi' clear ho gaya &#10003;"
        elif (_norm_ts(e["received_at"]) or "") > ex_at:
            m = b["marg_p"]
            listed = S.bills["by_id"].get(b["id"]) or {}
            paper = (listed.get("paper") or {}).get("paper_p")
            if paper is None:
                paper = w.get("paper_p")
            if paper is not None:
                if m is not None and abs(int(m) - int(paper)) <= S444_TOL_P:
                    how, note = "marg_matches", "auto: Marg carries the paper amount"
            elif m is not None and w.get("marg_p") is not None and int(m) != int(w["marg_p"]):
                how, note = "marg_changed", "auto: Marg's amount changed"
            if how:
                said = "%s bill %s — Marg mein ab theek, aapka 'galat thi' clear ho gaya &#10003;"
        if not how:
            continue
        now = _stamp()
        cx.execute("UPDATE amir_self_wait SET cleared_at=?, cleared_how=? WHERE supplier_norm=? AND bill_no=? AND bill_date=? AND cleared_at IS NULL",
                   (now, how, sn, bno, bdt))
        cx.execute("INSERT INTO amir_bill_answer (bill_id, supplier_norm, bill_no, bill_date, day, reason, by_user, at, note, replaces) "
                   "VALUES (?,?,?,?,?,?,?,?,?,?)", (b["id"], b["supplier_norm"], b["bill_no"], b["bill_date"], S.day, "ok", "system", now, note, a["id"]))
        _audit(cx, "system", "amir_self_cleared", "%s|%s|%s" % (sn, bno, bdt),
               {"how": how, "bill_id": b["id"], "marg_p": b["marg_p"], "flagged_marg_p": w.get("marg_p"), "export": e["md5"], "replaces": a["id"]})
        S.open_waits.remove(w)
        S.bills["waiting"] = [x for x in S.bills["waiting"] if x["id"] != b["id"]]
        notes.append(said % (_esc(b.get("supplier") or sn), _esc(bno)))
        n += 1
    return n


def _s494_refresh(cx, S):
    """The system's part of the one-time jobs (S494 4.3), on what state() read: the category rows come onto his card with his rename
    list (stage B / C / done); Marg's newest category list read by the spine proves them -- or brings one back (reopened_at, his
    words kept) when it still shows another category; a vendor's row is done once its bank details are on record or a scan is linked.
    Every change audited."""
    n = 0
    J = S.jobs or {}
    rows = J.get("rows") or []
    if not rows:
        return 0
    now = _stamp()
    cats = [r for r in rows if r["kind"] == "category"]
    if cats:
        if any(r["show_from"] is None for r in cats) and S.stage and S.stage.get("stage") in ("B", "C", "done"):
            for r in cats:
                if r["show_from"] is None:
                    k = cx.execute("UPDATE amir_job SET show_from=? WHERE id=? AND show_from IS NULL AND done_at IS NULL", (now, r["id"])).rowcount or 0
                    if k:
                        _audit(cx, "system", "job_shown", r["key"], {"with": "the rename list"})
                    n += k
        label, newest, read = J.get("label"), J.get("newest"), J.get("read")
        if label:
            for r in cats:
                cat = (J.get("cat_read") or {}).get(r["subject"])
                if cat is not None and cat.upper() == label.upper():
                    k = cx.execute("UPDATE amir_job SET done_at=?, done_how='seen in Marg' WHERE id=? AND done_at IS NULL", (now, r["id"])).rowcount or 0
                    if k:
                        _audit(cx, "system", "job_done", r["key"], {"how": "seen in Marg", "category": cat})
                    n += k
                    continue
                if r["said"] and newest and read and newest["md5"] == read["md5"] and newest["at"] > (_norm_ts(r["said_at"]) or ""):
                    if cat is not None:                        # that list shows it under another category: back on his card
                        k = cx.execute("UPDATE amir_job SET reopened_at=? WHERE id=?", (now, r["id"])).rowcount or 0
                        if k:
                            _audit(cx, "system", "job_reopened", r["key"], {"category": cat, "list": newest["md5"]})
                        n += k
    for r in rows:
        if r["kind"] != "vendor_bill":
            continue
        how = "bank details on record" if _s494_bank(cx, r["subject"]) else ("scan linked" if _s494_scanned(cx, r["subject"]) else None)
        if how:
            k = cx.execute("UPDATE amir_job SET done_at=?, done_how=? WHERE id=? AND done_at IS NULL", (now, how, r["id"])).rowcount or 0
            if k:
                _audit(cx, "system", "job_done", r["key"], {"how": how})
            n += k
    return n


def _returns_basis(cx):
    """The owner's returns rule kept as setting returns.pending_ok = '<n>|<oldest yyyy-mm-dd>' (S454 12), re-made only when its input
    stamp moves (charter 4).  The stamp, setting returns.pending_ok_basis: the six months joined with ',' + '|' + the count of notes
    returns_kinds.month_notes gives over them + '|' + the newest of their `date` and `approval.decided_at`.  Returns 1 when re-made."""
    try:
        import returns_kinds                                   # noqa: PLC0415
        t = _now().date()
        y, m = t.year, t.month
        months = []
        for _i in range(6):
            months.append("%04d-%02d" % (y, m))
            m -= 1
            if m == 0:
                y, m = y - 1, 12
        months = list(reversed(months))
        per = {ym: returns_kinds.month_notes(cx, "medical", ym) for ym in months}
        notes = [x for ym in months for x in per[ym]]
        newest = max([str(x.get("date") or "") for x in notes] + [str((x.get("approval") or {}).get("decided_at") or "") for x in notes] + [""])
        basis = "%s|%d|%s" % (",".join(months), len(notes), newest)
        r = cx.execute("SELECT value FROM setting WHERE key='returns.pending_ok_basis'").fetchone()
        have = cx.execute("SELECT value FROM setting WHERE key='returns.pending_ok'").fetchone()
        if r is not None and r[0] == basis and have is not None:
            return 0
        n, dates = 0, []
        for ym in months:
            s = returns_kinds.enrich(cx, "medical", ym, per[ym], with_prev=False)
            n += int(s.get("pending_ok") or 0)
            dates += [str(x.get("date"))[:10] for x in per[ym] if x.get("pending_ok") and x.get("date")]
        cx.execute("INSERT INTO setting (key, value, note) VALUES ('returns.pending_ok', ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                   ("%d|%s" % (n, min(dates) if dates else ""), "S454 (12): the owner's returns rule's own count, kept for the duty map (manoj.returns_ok)"))
        cx.execute("INSERT INTO setting (key, value, note) VALUES ('returns.pending_ok_basis', ?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                   (basis, "S533: what returns.pending_ok was made from -- re-made only when this moves (charter 4)"))
        _audit(cx, "system", "returns_pending_ok", "returns.pending_ok", {"value": "%d|%s" % (n, min(dates) if dates else ""), "basis": basis})
        return 1
    except Exception as e:                                     # noqa: BLE001
        print("amir_day: returns.pending_ok not re-made: %s" % str(e)[:160], file=sys.stderr)
        return 0


def settle(cx, S, needs_you=False):
    """The writes on a read, in order: his corrections cleared, the jobs proved, the returns count (Needs-you only) -- one commit; then the
    correction list and the return list kept in step, each its own.  Nothing is written when there is nothing to settle."""
    notes = []
    try:
        _self_clear(cx, S, notes)
        _s494_refresh(cx, S)
        if needs_you:
            _returns_basis(cx)
        cx.commit()
    except Exception as e:                                     # noqa: BLE001
        print("amir_day: settle failed: %s" % str(e)[:200], file=sys.stderr)
        try:
            cx.rollback()
        except Exception:                                      # noqa: BLE001
            pass
    for ok, what, name in ((S.s738_ok, "the corrections", "s738_sync"), (S.s740_ok, "the returns", "s740_sync")):
        if not ok:
            continue
        try:
            import scan_register as SR                         # noqa: PLC0415
            try:
                getattr(SR, name)(*((cx, S.s738) if name == "s738_sync" else (cx,)))
            except Exception:                                  # noqa: BLE001
                cx.rollback()
                raise
        except Exception as e:                                 # noqa: BLE001
            print("amir_day: %s could not be kept: %s" % (what, str(e)[:200]), file=sys.stderr)
    _derive(S)
    return notes


# ==========================================================================================================================================
# his taps -- each a new row, or an audited UPDATE of a job.  Never a delete.
# ==========================================================================================================================================
def tick(cx, S, step, user, note=None):
    """One row per tap.  `replaces` = the newest row of that step today (a re-tick)."""
    now = _stamp()
    cx.execute("INSERT OR IGNORE INTO amir_day (day, opened_at) VALUES (?,?)", (S.day, now))
    prev = cx.execute("SELECT MAX(id) FROM amir_step_log WHERE day=? AND step=?", (S.day, int(step))).fetchone()[0]
    cur = cx.execute("INSERT INTO amir_step_log (day, step, done_at, by_user, note, replaces) VALUES (?,?,?,?,?,?)",
                     (S.day, int(step), now, user, note, prev))
    _audit(cx, user, "amir_step_log", "%s|%d" % (S.day, int(step)), {"note": note, "row": cur.lastrowid, "replaces": prev})
    return cur.lastrowid


def _s494_tap(cx, who, val, note=""):
    """A tap on one of his jobs: 'ask:<id>:<answer>' (the owner's or a voucher's question), 'cat' (every shown, open category row),
    'scan:<id>' / 'nf:<id>' (a vendor_bill row), 'tap:<id>' (a tap row), 's1256reg:<ids>' (the Marg numbers written in the register).
    A row not shown, not open, of another kind, or not a number changes nothing.  One audit row per row changed.  How many changed."""
    val = str(val or "").strip()
    if val.startswith("s1256reg:"):
        return _register_tap(cx, who, val[9:])
    ma = re.match(r"^ask:(\d{1,9}):([a-z]{3,10})$", val)
    if ma:
        n = _answer_tap(cx, who, int(ma.group(1)), ma.group(2), note)
        if n:
            _soft("what follows his answer", lambda: _after_answer(cx, who, int(ma.group(1)), ma.group(2)), None)
        return n
    try:
        now = _stamp()
        if val == "cat":
            hit = [(r[0], r[1], "done") for r in cx.execute("SELECT id, key FROM amir_job WHERE kind='category' AND " + S494_OPEN).fetchall()]
        else:
            m = re.match(r"^(scan|nf|tap):(\d{1,9})$", val)
            if not m:
                return 0
            kind = "tap" if m.group(1) == "tap" else "vendor_bill"
            r = cx.execute("SELECT id, key FROM amir_job WHERE id=? AND kind=? AND " + S494_OPEN, (int(m.group(2)), kind)).fetchone()
            hit = [(r[0], r[1], "not_found" if m.group(1) == "nf" else "done")] if r else []
        for jid, key, what in hit:
            if val.startswith("tap:"):
                cx.execute("UPDATE amir_job SET said_at=?, said_by=?, said_what=?, done_at=?, done_how='tap' WHERE id=?", (now, who, what, now, jid))
            else:
                cx.execute("UPDATE amir_job SET said_at=?, said_by=?, said_what=? WHERE id=?", (now, who, what, jid))
            _audit(cx, who, "job", key, {"tapped": val, "said": what})
        if hit:
            cx.commit()
        return len(hit)
    except Exception:                                          # noqa: BLE001 -- a tap that fails changes nothing
        _undo(cx)
        return 0


def _undo(cx):
    try:
        cx.rollback()
    except Exception:                                          # noqa: BLE001
        pass


def _answer_tap(cx, who, jid, code, note):
    """S814: his answer to a question -- one tap, and a short line when there is one."""
    try:
        now = _stamp()
        r = cx.execute("SELECT id, key, sub_hi FROM amir_job WHERE id=? AND kind='ask' AND " + S494_OPEN, (jid,)).fetchone()
        if not r or code not in S814_ANS or code not in str(r[2] or "").split(","):
            return 0
        line = re.sub(r"[\s|]+", " ", str(note or "")).strip()[:300]
        what = code + (("|" + line) if line else "")
        if cx.execute("UPDATE amir_job SET said_at=?, said_by=?, said_what=?, done_at=?, done_how='answered' WHERE id=? AND done_at IS NULL",
                      (now, who, what, now, r[0])).rowcount != 1:      # a double tap answers once
            cx.rollback()
            return 0
        _audit(cx, who, "job", r[1], {"answered": code, "line": line or None})
        cx.commit()
        return 1
    except Exception:                                          # noqa: BLE001
        _undo(cx)
        return 0


def _after_answer(cx, who, jid, code):
    """S973: 'the print is given' tells reception at once; 'already made' syncs the claims at once, so the print is asked without a wait."""
    key = (cx.execute("SELECT key FROM amir_job WHERE id=?", (jid,)).fetchone() or [""])[0] or ""
    if code == "printed" and S973_PRT.match(key):
        import voucher_scan                                    # noqa: PLC0415
        voucher_scan.after_print(cx, jid, who)
    elif code == "already" and key.startswith("S971:clm:"):
        import voucher_inquiry                                 # noqa: PLC0415
        voucher_inquiry.sync_maybe(cx, force=True)


def _register_tap(cx, who, ids):
    """S1256: the bills entered by AnyDesk whose Marg numbers he has now written in the paper register."""
    try:
        cx.execute(S1256_DDL)
        ids = [int(x) for x in ids.split(",") if x.strip().isdigit()]
        t = _stamp()
        n = sum(cx.execute("INSERT OR IGNORE INTO s1256_register (bill_id, done_at, done_by) VALUES (?,?,?)", (i, t, who)).rowcount for i in ids)
        _audit(cx, who, "s1256_register", ",".join(str(i) for i in ids), {"rows": n, "kit": KIT})
        cx.commit()
        return n
    except Exception as e:                                     # noqa: BLE001
        print("amir_day: the register tap failed: %s" % str(e)[:160], file=sys.stderr)
        return 0


# ==========================================================================================================================================
# the frame of the pages drawn here (the owner's day, the visit report, the salt sheet's card)
# ==========================================================================================================================================
_CSS = """
:root{--ink:#1b1b1b;--soft:#6b6b6b;--line:#e3e3e3;--ok:#137333;--warn:#8a6d00;
      --bad:#a50e0e;--bg:#fafafa;--accent:#12457a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
     font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
.wrap{max-width:720px;margin:0 auto;padding:14px}
h1{font-size:20px;margin:0 0 4px}
h2{font-size:17px;margin:0 0 10px}
p{margin:0 0 10px}
.sub{color:var(--soft);font-size:14px;margin:0 0 14px}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;
      padding:14px;margin:0 0 14px}
.steps{display:flex;gap:6px;margin:0 0 14px;flex-wrap:wrap}
.steps span,.steps a{flex:1 1 auto;min-width:38px;text-align:center;font-size:12px;
            padding:6px 4px;border-radius:8px;border:1px solid var(--line);
            background:#fff;color:var(--soft);text-decoration:none;display:block}
.steps .on{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:600}
.steps .ok{background:#e7f3e9;border-color:#bfe0c6;color:var(--ok)}
.steps .wait{background:#fff8e1;border-color:#f0e0a8;color:var(--warn)}
.band{background:#fff8e1;border:1px solid #f0e0a8;border-radius:10px;padding:11px 12px;
      margin:0 0 14px;font-size:15px}
.band a{color:var(--accent)}
.dates{background:#f3f7fb;border:1px solid #cfe0ef;border-radius:10px;padding:12px;
       margin:10px 0 0}
.dates .d{font-size:21px;font-weight:700;letter-spacing:.5px}
.btn{display:block;width:100%;padding:14px 18px;font-size:17px;font-weight:600;
     border-radius:10px;border:1px solid var(--accent);background:var(--accent);
     color:#fff;text-align:center;text-decoration:none;cursor:pointer;margin:0 0 10px}
.btn.plain{background:#fff;color:var(--accent)}
.btn.quiet{background:#fff;color:var(--soft);border-color:var(--line);font-weight:400;font-size:15px}
.good,.ok{color:var(--ok)}
.bad{color:var(--bad)}
.warn{color:var(--warn)}
.mut{color:var(--soft)}
.line{padding:10px 0;border-bottom:1px solid var(--line)}
.line:last-child{border-bottom:0}
.big{font-size:17px;font-weight:600}
.bill{border:1px solid var(--line);border-radius:10px;padding:12px;margin:0 0 12px}
.bill .who{font-weight:600}
.bill .meta{color:var(--soft);font-size:14px;margin:2px 0 10px}
.bill .tap{display:block;padding:15px 13px;border:1px solid #bfe0c6;border-radius:10px;
           background:#f2f9f4;color:var(--ok);font-size:17px;font-weight:600;margin:0 0 8px}
.bill .tap input{margin-right:11px;transform:scale(1.35);vertical-align:-2px}
.bill .swarn{margin:0 0 8px;padding:11px 13px;border:1px solid #f0c36d;border-radius:10px;
            background:#fff8e6;color:#6b4e00;font-size:15px;line-height:1.45}
.bill details.notok{border:1px solid var(--line);border-radius:10px;background:#fff}
.bill details.notok summary{padding:15px 13px;font-size:17px;font-weight:600;
            color:var(--bad);cursor:pointer;list-style:none}
.bill details.notok summary::-webkit-details-marker{display:none}
.bill details.notok summary::after{content:" \25BE";color:var(--soft);float:right}
.bill details.notok[open] summary{border-bottom:1px solid var(--line)}
.bill details.notok[open] summary::after{content:" \25B4"}
.why{padding:4px 13px 13px}
.why label{display:block;padding:13px 11px;border:1px solid var(--line);border-radius:8px;
           margin:9px 0 0;font-size:16px}
.why input{margin-right:10px;transform:scale(1.3);vertical-align:-2px}
.bill .was{background:#fff8e1;border:1px solid #f0e0a8;border-radius:8px;
           padding:9px 11px;margin:0 0 10px;font-size:14px;color:var(--warn)}
.bill:has(input:checked){border-color:var(--ok);box-shadow:0 0 0 1px var(--ok) inset}
.bill:has(details input:checked){border-color:var(--bad);box-shadow:0 0 0 1px var(--bad) inset}
.savebar{position:sticky;bottom:0;background:var(--bg);padding:10px 0 4px;
         border-top:1px solid var(--line);margin:14px 0 0}
.savebar .btn{margin:0}
.note{background:#fff8e1;border:1px solid #f0e0a8;border-radius:10px;padding:12px;margin:0 0 14px}
.settled{background:#e7f3e9;border:1px solid #bfe0c6;border-radius:10px;padding:10px 12px;margin:0 0 14px;color:var(--ok)}
.tscroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
th{color:var(--soft);font-weight:600}
.foot{color:var(--soft);font-size:13px;margin:16px 0 0;text-align:center}
details.visit{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:0 0 14px}
details.visit summary{cursor:pointer;font-weight:600;font-size:17px}
details.visit .k{color:var(--soft);font-size:13px}
"""


def _shell(title, body, head_extra=""):
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>"
            "%s<title>%s</title><style>%s</style></head><body><div class=wrap>%s</div>"
            "<a href='#' id=s738up aria-label='Upar jaiye' style='position:fixed;right:16px;bottom:16px;width:52px;height:52px;border-radius:26px;"
            "background:var(--accent);color:#fff;font-size:24px;font-weight:800;display:flex;align-items:center;justify-content:center;"
            "text-decoration:none;z-index:70'>&#8593;</a>"
            "</body></html>" % (head_extra, _esc(title), _CSS, body))


def _denied():
    return _shell("Nahin khul saka",
                  "<div class=card><h2>Yeh page aapke liye nahin hai</h2>"
                  "<p>Apne login se kholiye, ya doctor sahab ko bataiye.</p>"
                  "</div>"), 403


def _s444_salt_card(w, close=False):
    """The salt list's one card (rule B) -- from w["s444"]["salt"] (amir_salts builds that `w` by hand; the shape stays)."""
    s = (w.get("s444") or {}).get("salt") or {}
    if not s.get("pending"):
        return ""
    last = ("aakhri list %s ki" % _dm_hm(s["last_list"])) if s.get("last_list") else "abhi tak koi list nahi aayi"
    v = int(s.get("days") or 0)
    owed = ("list aapki %d visit se nahi aayi" % v) if v else "list aaj ke tick ke baad nahi aayi"
    return ("<div class=card id=s444salt style='border:2px solid var(--bad);background:#fff4f4'>"
            "<p class='big bad'>Ek export aur: SALT WISE ITEM LIST</p>"
            "<p>Marg se SALT WISE ITEM LIST nikaalo &mdash; yahan khud tick ho jayegi. Text ya Excel, dono chalte hain.</p>"
            "<p class=sub>%d salt kaam tick hue, %s &middot; %s.</p>%s</div>"
            % (int(s.get("ticks") or 0), _esc(owed), _esc(last),
               ("<p class=sub><b>Nahi nikli to Shavez subah nikaalega.</b> Din band karne se nahi rukta.</p>" if close else "")))


# ==========================================================================================================================================
# his page -- amir_page draws it; these are its doors
# ==========================================================================================================================================
def _who(u):
    return str((u or {}).get("username") or (u or {}).get("user") or "")


def _login(u):
    return str((u or {}).get("user") or (u or {}).get("username") or "").lower()


@bp.route("/finance/amir")
def home():
    u, err = _require(*_roles, unit=_unit)
    if err:
        return _denied()
    import amir_page                                           # noqa: PLC0415 -- it reads this file
    cx = _db()
    ensure(cx)
    return amir_page.home(cx, _today(), _who(u))


@bp.route("/finance/amir/job", methods=["POST"])
def job():
    """One tap on the one job.  Only Amir taps: the owner's look at the page writes nothing."""
    u, err = _require(*_roles, unit=_unit)
    if err or _who(u).lower() != "amir":
        return _denied()
    import amir_page                                           # noqa: PLC0415
    cx = _db()
    ensure(cx)
    return amir_page.tap(cx, _today(), _who(u))


@bp.route("/finance/amir/step/<int:n>", methods=["GET", "POST"])
def step(n):
    """The old seven steps' addresses (notices already sent, links on other pages) open his page.  A tap from one writes nothing."""
    u, err = _require(*_roles, unit=_unit)
    return _denied() if err else redirect("/finance/amir", code=303)


@bp.route("/finance/amir/bws/act", methods=["POST"])
def bws_act():
    """S1007: 'Marg is right, the paper differs' and its like on a mark of the bill-wise statement -- the logins of bws.amir_logins only."""
    u, err = _require(*_roles, unit=_unit)
    if err:
        return _denied()
    cx = _db()
    try:
        import purchase_statement as PS                        # noqa: PLC0415
        if str((u or {}).get("user") or "").lower() not in PS.logins(cx, "bws.amir_logins"):
            return _denied()
        mid = request.form.get("mark_id") or ""
        m = cx.execute("SELECT month FROM bws_mark WHERE id=?", (int(mid) if str(mid).isdigit() else -1,)).fetchone()
        if m is not None:
            if cx.in_transaction:                              # the request's own bookkeeping first
                cx.commit()
            PS.act(cx, "amir", _who(u), dict(month=m[0], mark_id=mid, action=request.form.get("action") or ""))
    except Exception as e:                                     # noqa: BLE001
        if cx.in_transaction:
            cx.rollback()
        print("amir_day: the mark's tap failed: %r" % (e,), file=sys.stderr)
    from urllib.parse import urlparse                          # noqa: PLC0415 -- back only to one of his own pages
    back = urlparse(request.referrer or "").path or ""
    return redirect((back if re.match(r"^/finance/amir(/[A-Za-z0-9/_-]*)?$", back) else "/finance/amir") + "#bws", code=303)


@bp.route("/finance/amir/api/bws_line")
def bws_line():
    """S1046: the bill check's line for his Aaj ka kaam -- his login has no Purchase orders unit.  Another login gets zeros."""
    def answer(d, code=200):
        r = jsonify(d)
        r.status_code = code
        r.headers["Cache-Control"] = "no-store"
        return r
    u, err = _require(*_roles, unit=_unit)
    if err:
        return answer(dict(ok=False, amir_open=0), 401)
    cx = _db()
    try:
        if cx.in_transaction:                                  # the request's own bookkeeping first
            cx.commit()
        import purchase_statement as PS                        # noqa: PLC0415
        login = str((u or {}).get("user") or "").lower()
        return answer(PS.s1041_line(cx, login) if login in PS.logins(cx, "bws.amir_logins") else dict(ok=True, amir_open=0, amir_text="", green=[]))
    except Exception as e:                                     # noqa: BLE001
        if cx.in_transaction:
            cx.rollback()
        print("amir_day: the bill check's line: %r" % (e,), file=sys.stderr)
        return answer(dict(ok=False, amir_open=0), 500)


@bp.route("/finance/amir/visit")
def visit():
    """S1048: the owner's report of one visit -- the stored one once sent, else as it stands now.  The owner only (amir_visit.owners)."""
    u, err = _require(*_roles, unit=_unit)
    if err:
        return _denied()
    cx = _db()
    import amir_visit                                          # noqa: PLC0415
    if _login(u) not in amir_visit.owners(cx):
        return _denied()
    try:
        body = amir_visit.page_html(cx, _day_asked("d"))
    except Exception as e:                                     # noqa: BLE001
        if cx.in_transaction:
            cx.rollback()
        print("amir_day: the visit page: %r" % (e,), file=sys.stderr)
        body = "<div class=card><p class=big>The report could not be read just now.</p></div>"
    return _shell("Amir's visit", body)


@bp.route("/finance/amir/visit/amir-number", methods=["POST"])
def amir_number():
    """S1234: the owner's door for Amir's WhatsApp number.  The answer carries the last four digits only; the number is never printed,
    logged or audited."""
    u, err = _require(*_roles, unit=_unit)
    if err:
        return jsonify(ok=False, error="login"), 401
    cx = _db()
    import amir_visit                                          # noqa: PLC0415
    if _login(u) not in amir_visit.owners(cx):
        return jsonify(ok=False, error="not_allowed"), 403
    ok, msg = amir_visit.save_amir_to(cx, _login(u), (request.get_json(silent=True) or {}).get("number"))
    return jsonify(ok=ok, message=msg), (200 if ok else 400)


@bp.route("/finance/amir/api/healthz")
def healthz():
    return {"ok": True, "kit": KIT, "at": _stamp()}


# ==========================================================================================================================================
# the owner's page of the same day, in English.  Reads; writes nothing.
# ==========================================================================================================================================
def _day_asked(*names):
    d = next((request.args.get(n) for n in names if request.args.get(n)), "")[:10]
    return d if re.match(r"^\d{4}-\d{2}-\d{2}$", d) else _today()


@bp.route("/finance/amir/day")
def owner_day():
    u, err = _require(*_roles, unit=_unit)
    if err:
        return _denied()
    cx = _db()
    ensure(cx)
    day = _day_asked("d")
    S = state(cx, day, _who(u))
    rows = []
    for e in S.exports:
        rows.append("<tr><td>%s</td><td class='%s'>%s</td><td>%s</td><td>%s</td></tr>"
                    % (_esc(e["label"]), "good" if e["have"] else "bad", "verified" if e["have"] else _esc(e.get("reason_en") or "not verified"),
                       _esc(e.get("rows", "")), _esc(e.get("at", ""))))
    head, second = owner_state_line(S)
    oc = cx.execute("SELECT COUNT(*), COALESCE(SUM(amount_p),0), MIN(raised_at) FROM amir_claim WHERE state <> 'settled'").fetchone()
    b = S.bills
    body = ("<div class=card><h2>Amir -- %s</h2><p class=big id=daystate>%s</p>%s</div>"
            "<div class=card><h2>The daily pair</h2><div class=tscroll><table>"
            "<tr><th>report</th><th>state</th><th>rows</th><th>when</th></tr>%s</table></div></div>"
            "<div class=card><h2>Bills</h2>"
            "<div class=line>Today's bills, still to tap: <b>%d</b></div>"
            "<div class=line>Carried from earlier days: <b>%d</b></div>"
            "<div class=line>Flagged: <b>%d</b></div>"
            "<div class=line>His corrections awaiting Marg: <b>%d</b></div></div>"
            "<div class=card><h2>Claims for Darpan</h2>"
            "<div class=line>Open: <b>%d</b>, worth &#8377;%s</div>"
            "<div class=line>Oldest raised: <b>%s</b></div></div>"
            % (_esc(_ddmmyyyy(day)), _esc(head), ("<p class=sub id=daynothold>%s</p>" % _esc(second)) if second else "", "".join(rows),
               len(b["today"]), len(b["carry"]), len(b["flagged"]), len(b["waiting"]),
               int(oc[0] or 0), _rupees(oc[1] or 0), _esc(_dm_hm(oc[2]) if oc[2] else "-")))
    if S.reexport_due:                                         # S587 (F-926)
        body += "<div class=card id=reexport><p class='big bad'>re-export due since %s</p><p class=sub>a bill was entered after the purchase export; the day waits for a fresh export</p></div>" % _esc(_hhmm(S.reexport_since))
    body += _his_list_card(cx)
    cls, line = _salt_owner(S.salt)
    body += "<div class=card id=s444salt><h2>Salt list from Marg</h2><p class='big %s'>%s</p></div>" % (cls, _esc(line))
    import amir_page                                           # noqa: PLC0415
    body += amir_page.owner_card(cx)
    body += _visit_details_html(_visit_summary(cx, S))
    return _shell("Amir's day", body)


def _his_list_card(cx):
    """The owner's English card: his list as his page carries it. Reads only; a fault is one line."""
    try:
        import scan_register as SR                             # noqa: PLC0415
        fx = SR.s738_fixes(cx, fast=True)
        names = ", ".join("%s %s" % (f["supplier"].title(), f["bill_no"]) for f in fx[:8]) + (" and %d more" % (len(fx) - 8) if len(fx) > 8 else "")
        rets = [r for r in SR.s740_pending(cx)]
        rnames = ", ".join("%s %s" % (r["supplier"].title(), r.get("bill_no") or r.get("item") or "") + (" (dealer's paper awaited)" if r.get("stage") == "waiting" else "")
                           for r in rets[:6])
        cut = (datetime.now(IST).replace(tzinfo=None) - timedelta(days=14)).replace(microsecond=0).isoformat()
        proved = sum(1 for t in SR.s738_tracked(cx).values() if t.get("settled_at") and str(t["settled_at"]) >= cut)
        try:
            import purchase_app                                # noqa: PLC0415
            waiting = len(purchase_app.scans_for_amir(cx).get("list") or [])
        except Exception:                                      # noqa: BLE001
            waiting = -1
        return ("<div class=card id=s749amir><h2>Amir -- his list today</h2>"
                "<div class=line>Marg sudhar: <b>%d</b> bill%s to correct%s</div>"
                "<div class=line>Wapsi baaki: <b>%d</b>%s</div>"
                "<div class=line>Proved by his exports (14 days): <b>%d</b> &#10003;</div>"
                "<div class=line>Bills scanned, waiting for his entry: <b>%s</b></div>"
                "<p class=sub>The same list his page carries. A correction leaves only when his export shows Marg = the paper.</p>"
                "<div class=line><a href='/finance/purchase/page/check'>Your purchase check</a> &middot; <a href='/finance/amir'>his page</a></div></div>"
                % (len(fx), "" if len(fx) == 1 else "s", (" (%s)" % _esc(names)) if names else "", len(rets), (" (%s)" % _esc(rnames)) if rnames else "",
                   proved, waiting if waiting >= 0 else "not read"))
    except Exception as e:                                     # noqa: BLE001
        return "<div class=card id=s749amir><h2>Amir -- his list today</h2><div class=line>not read: %s</div></div>" % _esc(str(e)[:120])


def _visit_summary(cx, S):
    """Everything the owner reads about one visit, JSON-safe, from the same S (one verdict per step 1-7)."""
    day = S.day
    nxt = _next_step(S)
    closed = S.closed is not None
    ticks = S.ticks
    # ---- bills he tapped that day: his own rows (never the system's), the newest per bill
    mine = {}
    if _table_exists(cx, "amir_bill_answer"):
        for r in cx.execute("SELECT id, bill_id, supplier_norm, bill_no, bill_date, reason FROM amir_bill_answer "
                            "WHERE day=? AND COALESCE(by_user,'') <> 'system' ORDER BY id", (day,)).fetchall():
            k = ("id", r[1]) if r[1] is not None else ("t", r[2], r[3], r[4])
            mine[k] = r[5]
    by_reason = {}
    for reason in mine.values():
        x = by_reason.setdefault(reason, {"label": REASON_MAP.get(reason, reason), "n": 0})
        x["n"] += 1
    tapped = sum(v["n"] for v in by_reason.values())
    remaining = len(S.bills["today"]) + len(S.bills["carry"])
    bills_line = ", ".join("%s %d" % (v["label"], v["n"]) for _k, v in sorted(by_reason.items())) or "none"
    # ---- purchase reports the server received that day
    reports = []
    if _table_exists(cx, "purchase_export"):
        for r in cx.execute("SELECT type, n_rows, grand_amount_p, export_stamp, received_at, period_from, period_to FROM purchase_export "
                            "WHERE superseded_by IS NULL AND " + _export_day_sql() + " = ? ORDER BY COALESCE(export_stamp, received_at)", (day,)).fetchall():
            d = dict(zip(("type", "n_rows", "grand_amount_p", "export_stamp", "received_at", "period_from", "period_to"), tuple(r)))
            reports.append({"type": d["type"], "rows": d["n_rows"], "amount_p": d["grand_amount_p"],
                            "amount": _rupees(d["grand_amount_p"]) if d["grand_amount_p"] is not None else "",
                            "at": _hhmm(d["export_stamp"] or d["received_at"]),
                            "period": "%s to %s" % (_ddmmyyyy(d["period_from"]), _ddmmyyyy(d["period_to"]))})
    bw = [r for r in reports if r["type"] == "BILLWISE"]
    rep_bills = bw[-1]["rows"] if bw else None
    rep_amount_p = bw[-1]["amount_p"] if bw and bw[-1]["amount_p"] is not None else None
    reports_line = ("; ".join("%s %s rows%s at %s" % (r["type"], r["rows"] if r["rows"] is not None else "?",
                                                     (" Rs %s" % r["amount"]) if r["amount"] else "", r["at"]) for r in reports) or "none received")
    # ---- salt work
    by_section, ticked_by = {}, []
    if _table_exists(cx, "purchase_salt_task"):
        for sec, by, at in cx.execute("SELECT section, done_by, done_at FROM purchase_salt_task WHERE COALESCE(done, 0) = 1 AND done_at IS NOT NULL").fetchall():
            t = _norm_ts(at)
            if t and t[:10] == day:
                by_section[sec] = by_section.get(sec, 0) + 1
                if by and by not in ticked_by:
                    ticked_by.append(by)
    salt_ticked = sum(by_section.values())
    uploads = {"n": 0, "ticked": 0}
    if _table_exists(cx, "amir_salt_upload"):
        r = cx.execute("SELECT COUNT(*), COALESCE(SUM(ticked), 0) FROM amir_salt_upload WHERE substr(uploaded_at, 1, 10) = ?", (day,)).fetchone()
        uploads = {"n": int(r[0] or 0), "ticked": int(r[1] or 0)}
    salts_line = ("renames %d, new salts %d, salt changes %d, cleanup %d; %d sheet upload%s"
                  % (by_section.get("rename", 0), by_section.get("create", 0), by_section.get("change", 0),
                     by_section.get("cleanup", 0), uploads["n"], _plural(uploads["n"], "", "s")))
    # ---- claims he raised
    claims_by, claims_n, claims_p = {}, 0, 0
    for reason, n, v in cx.execute("SELECT reason, COUNT(*), COALESCE(SUM(amount_p), 0) FROM amir_claim WHERE substr(raised_at, 1, 10) = ? "
                                   "GROUP BY reason", (day,)).fetchall():
        claims_by[reason] = {"label": REASON_MAP.get(reason, reason), "n": int(n), "amount_p": int(v or 0)}
        claims_n += int(n)
        claims_p += int(v or 0)

    # ---- one verdict per step
    def tick_note(n):
        t = ticks.get(n) or {}
        who = (" by %s" % t["by_user"]) if t.get("by_user") else ""
        return "%s%s" % (_hhmm(t.get("done_at")), who)

    def tap_step(n, label, skipped_note):
        if n in ticks:
            return {"n": n, "label": label, "state": "done", "note": tick_note(n)}
        if closed or pos(nxt) > pos(n):                        # S587 (R1-B1): by position
            return {"n": n, "label": label, "state": "skipped", "note": skipped_note}
        return {"n": n, "label": label, "state": "not yet", "note": ""}

    s1 = tap_step(1, "Punch", "no tap")
    if 1 in ticks and ticks[1].get("note") == "punched":
        s1["note"] = "punched -- " + tick_note(1)
    elif 1 in ticks and ticks[1].get("note") == "no_punch":
        s1.update(state="not done", note="no punch -- he tapped 'Punch nahi ho paya' " + tick_note(1))
    steps = [s1, tap_step(2, "Bill entry", "no 'all bills entered' tap")]
    have_all = all(e["have"] for e in S.exports)
    if 3 in ticks:
        steps.append({"n": 3, "label": "Export", "state": "done", "note": tick_note(3)})
    elif have_all:
        steps.append({"n": 3, "label": "Export", "state": "done", "note": "both reports arrived; the tap itself was not made"})
    elif closed or pos(nxt) > pos(3):                          # S587 (R1-B1): by position
        steps.append({"n": 3, "label": "Export", "state": "skipped", "note": "no export tap"})
    else:
        steps.append({"n": 3, "label": "Export", "state": "not yet", "note": ""})
    if have_all:
        steps.append({"n": 4, "label": "Check", "state": "done",
                      "note": "; ".join("%s %s rows at %s" % (e["label"], e.get("rows", ""), e.get("at", "")) for e in S.exports)})
    else:
        steps.append({"n": 4, "label": "Check", "state": "not done", "note": "; ".join(g[1] for g in S.gate_open if g[0] == 4)})
    counts = "today %d, carried %d, flagged %d, his corrections %d" % (len(S.bills["today"]), len(S.bills["carry"]), len(S.bills["flagged"]), len(S.bills["waiting"]))
    if remaining == 0 and tapped == 0:
        steps.append({"n": 5, "label": "Bills", "state": "not needed", "note": "no bill waited for a tap (%s)" % counts})
    elif remaining == 0:
        steps.append({"n": 5, "label": "Bills", "state": "done", "note": "%d tapped (%s)" % (tapped, bills_line)})
    elif tapped:
        steps.append({"n": 5, "label": "Bills", "state": "partly", "note": "%d tapped, %d still to tap (%s)" % (tapped, remaining, counts)})
    else:
        steps.append({"n": 5, "label": "Bills", "state": "not yet", "note": "%d to tap (%s)" % (remaining, counts)})
    if 6 not in ticks and not S.his_work:
        s6 = {"n": 6, "label": "Marg sudhar", "state": "not needed", "note": "nothing of his on the card"}
    else:
        s6 = tap_step(6, "Marg sudhar", "no 'Aaj ke item theek kar diye' tap")
    if salt_ticked:
        s6["note"] = ("%s; %d salt task%s ticked" % (s6["note"], salt_ticked, _plural(salt_ticked, "", "s"))).strip("; ")
    steps.append(s6)
    gate_en = [g[1] for g in S.gate_open]
    extra_en = list(S.extra)
    if closed:
        steps.append({"n": 7, "label": "Band", "state": "done", "note": "%s%s" % (_hhmm(S.closed["at"]), (" by %s" % S.closed["by"]) if S.closed.get("by") else "")})
    else:
        steps.append({"n": 7, "label": "Band", "state": "open",
                      "note": ("; ".join(gate_en) or "ready to close") + ((" · not holding: " + "; ".join(extra_en)) if extra_en else "")})
    css, owner_line = _salt_owner(S.salt)
    return {
        "ok": True, "kit": KIT, "day": day,
        "state": "CLOSED" if closed else "OPEN",
        "closed_at": _norm_ts(S.closed["at"]) if closed else None,
        "reopened_at": _norm_ts(S.reopened["at"]) if S.reopened else None,
        "reopened_by": S.reopened["by"] if S.reopened else None,
        "opened_at": S.opened_at,
        "next_step": nxt, "left": gate_en + extra_en,
        "bills": {"tapped": tapped, "by_reason": by_reason, "remaining_today": len(S.bills["today"]),
                  "carried": len(S.bills["carry"]), "flagged": len(S.bills["flagged"]), "waiting": len(S.bills["waiting"]), "line": bills_line},
        "reports": {"rows": reports, "bills": rep_bills, "amount_p": rep_amount_p,
                    "amount": _rupees(rep_amount_p) if rep_amount_p is not None else "", "line": reports_line},
        "salts": {"ticked": salt_ticked, "by_section": by_section, "renames": by_section.get("rename", 0),
                  "ticked_by": ticked_by, "uploads": uploads, "line": salts_line},
        "claims": {"n": claims_n, "amount_p": claims_p, "amount": _rupees(claims_p), "by_reason": claims_by},
        "salt_list": {"pending": bool(S.salt.get("pending")), "fresh": bool(S.salt.get("fresh")), "owner_line": owner_line, "css": css},
        "steps": steps,
        "generated_at": _stamp(),
    }


def _visit_details_html(v):
    """The collapsed block for /finance/amir/day.  Server-rendered, no JavaScript."""
    rows = []
    for st in v["steps"]:
        cls = "good" if st["state"] == "done" else ("" if st["state"] == "not needed" else "warn")
        rows.append("<tr><td>%d</td><td>%s</td><td class='%s'>%s</td><td class=k>%s</td></tr>"
                    % (st["n"], _esc(st["label"]), cls, _esc(st["state"]), _esc(st.get("note", ""))))
    sl = v["salt_list"]
    head = "%s -- %s%s%s" % (_ddmmyyyy(v["day"]), v["state"],
                             (" at %s" % _hhmm(v["closed_at"])) if v.get("closed_at") else "",
                             (" (reopened %s)" % _hhmm(v["reopened_at"])) if v.get("reopened_at") else "")
    return ("<details class=visit><summary>Amir's visit &mdash; what was done</summary>"
            "<p class=sub>%s</p>"
            "<div class=tscroll><table><tr><th>step</th><th></th><th>verdict</th><th>detail</th></tr>%s</table></div>"
            "<div class=line>Bills tapped: <b>%d</b> <span class=k>(%s)</span></div>"
            "<div class=line>Purchase reports received: <span class=k>%s</span></div>"
            "<div class=line>Salt tasks ticked: <b>%d</b> <span class=k>(%s%s)</span></div>"
            "<div class=line>Claims raised for Darpan: <b>%d</b>, worth &#8377;%s</div>"
            "<div class=line>Salt list from Marg: <span class='%s'>%s</span></div>"
            "</details>"
            % (_esc(head), "".join(rows),
               v["bills"]["tapped"], _esc(v["bills"]["line"]),
               _esc(v["reports"]["line"]),
               v["salts"]["ticked"], _esc(v["salts"]["line"]),
               (" by %s" % ", ".join(v["salts"]["ticked_by"])) if v["salts"]["ticked_by"] else "",
               v["claims"]["n"], _esc(v["claims"]["amount"]),
               _esc(sl.get("css", "")), _esc(sl.get("owner_line", ""))))


@bp.route("/finance/amir/day/api/visit-summary")
def visit_summary():
    """The owner's summary of one visit.  Checker only -- the hub's block reads this.  Reads; writes nothing."""
    u, err = _require("checker", unit=_unit)
    if err:
        return {"ok": False, "error": "not_permitted", "message": "Only the checker may read the visit summary."}, 403
    day = (request.args.get("date") or request.args.get("d") or _today())[:10]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", day):
        return {"ok": False, "error": "bad_date", "message": "date must be yyyy-mm-dd"}, 400
    cx = _db()
    ensure(cx)
    return _visit_summary(cx, state(cx, day, _who(u)))


# ==========================================================================================================================================
# the owner's Needs-you: what of Amir's work has waited too long
# ==========================================================================================================================================
def _s488_why(pr):
    pr = pr or {}
    return pr.get("why") if (pr.get("state") == "export" and pr.get("why") in S488_WHYS) else None


def _s488_ending(pr):
    """The owner's English ending for a waiting proof; '' when no reason can be had (the caller keeps its own words).
    stock_app._s524_english_ending reads this."""
    why = _s488_why(pr)
    if not why:
        return ""
    if why == "no_closing":
        return "waiting for a closing-stock export since %s (Amir / Shavez)" % _dm_hm(pr.get("since"))
    head = "Marg's closing of %s arrived %s; " % (str(pr.get("closing_day") or "")[:5], _dm_hm(pr.get("closing_at")))
    if why == "no_figure":
        return head + ("waiting for our own figure for that day (made when its sale report lands — Shavez; on a no-sale day, "
                       "the empty report)")
    if why == "absent":                                    # S603 (F-786): the closing came; the items are not printed under their name
        names = [str(x) for x in (pr.get("absent") or [])]
        return head + "%d item(s) not printed under their name in it: %s (still wrong in Marg — the hub's correction list; Amir)" % (
            len(names), ", ".join(names[:3]) + (" …" if len(names) > 3 else ""))
    if why == "pur_behind":
        return head + "waiting for a purchase export that reaches that day (Amir)"
    return head + "held on the system's side (no comparable export before the vouchers / figures re-based) — for the chat"


def _s488_wait_line(cx, st):
    """The owner's warn line once the proof -- stage A's, or stage C's oldest waiting lot -- has waited amir.proof_wait_hours or more."""
    try:
        import stock_app                                       # noqa: PLC0415
        pr = stock_app._s488_stage_proof(st)
    except Exception:                                          # noqa: BLE001
        return None
    e = _s488_ending(pr)
    m = _mins_since((pr or {}).get("since")) if e else None
    if m is None:
        return None
    h = m // 60
    if h < _setting(cx, "amir.proof_wait_hours"):
        return None
    return dict(cls="warn", target="stock", text="Count #%d: the voucher proof has waited %s — %s"
                % (int(st["count_id"]), ("%d days" % (h // 24)) if h >= 48 else "%d hours" % h, e))


def _s444_duty_lines(cx):
    """The duty map's machine part: every ORPHAN duty (no door on the person's own home) whose owner line no code raises yet ('coded'
    empty) -- its due_sql run read-only; due longer than allowed_days -> one line.  A missing map is silence; an unreadable one is one
    grey line."""
    import sqlite3                                                     # noqa: PLC0415 -- the read-only door for the map's queries
    path = os.environ.get("DUTY_MAP_JSON") or S444_DUTY_MAP
    if not path or not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as fh:
            m = json.load(fh)
        duties = list(m.get("duties") or [])
    except Exception as e:                                             # noqa: BLE001
        return [dict(cls="info", target="checks-marg", text="The duty map (DUTY_MAP.json) could not be read: %s" % str(e)[:80])]
    try:
        dbfile = [r[2] for r in cx.execute("PRAGMA database_list").fetchall() if r[1] == "main"][0]
    except Exception:                                                  # noqa: BLE001
        dbfile = ""
    if not dbfile:
        return []
    out = []
    ro = sqlite3.connect("file:%s?mode=ro" % dbfile, uri=True, timeout=5)
    try:
        people = m.get("people") or {}
        for du in duties:
            sql = str(du.get("due_sql") or "").strip().rstrip(";").strip()
            if du.get("coded") or (du.get("door") and du.get("raise") is not True) or not du.get("owner_line") or not sql:
                continue
            if not re.match(r"(?is)^(select|with)\b", sql) or ";" in sql:
                continue
            try:
                r = ro.execute(sql).fetchone()
                n = int((r[0] if r else 0) or 0)
                since = r[1] if (r is not None and len(r) > 1) else None
            except Exception:                                          # noqa: BLE001
                continue
            if n <= 0:
                continue
            days = _days_since(since) if since else None
            try:
                allowed = int(du.get("allowed_days") or 0)
            except (TypeError, ValueError):
                allowed = 0
            if days is not None and days < allowed:
                continue
            try:
                text = str(du["owner_line"]).format(n=n, days=(days if days is not None else "?"), since=_dm_hm(since, time=False) if since else "-",
                                                    person=people.get(du.get("person"), du.get("person") or ""))
            except Exception:                                          # noqa: BLE001
                text = "%s: %d due (%s)" % (du.get("duty") or du.get("id"), n, people.get(du.get("person"), du.get("person") or ""))
            out.append(dict(cls="warn", target="checks-marg", text=text, duty=du.get("id")))
    finally:
        ro.close()
    return out


def _s444_refused_lines(cx):
    """A report refused in the last amir.refused_keep_hours hours (S488) -- one line per known type, its newest refusal, dropped once a
    VERIFIED file of that type arrives later; every unrecognised file together in ONE line."""
    out = []
    if not _table_exists(cx, "mi_file"):
        return out
    cut = (_now() - timedelta(hours=_setting(cx, "amir.refused_keep_hours"))).strftime("%Y-%m-%d %H:%M:%S")
    known, unknown = {}, []
    for typ, verdict, reason, pcv, at in cx.execute(
            "SELECT type, verdict, reason, pc_verdict, received_at FROM mi_file WHERE substr(received_at,1,10) >= ? "
            "AND (verdict <> 'VERIFIED' OR COALESCE(pc_verdict,'') = 'REFUSED')", (cut[:10],)).fetchall():
        t = _norm_ts(at)
        if not t or t < cut:
            continue
        if typ in (None, "", "_UNKNOWN"):
            unknown.append(t)
        elif typ not in known or t >= known[typ][0]:
            known[typ] = (t, verdict, reason, pcv)
    today = _today()
    for typ in sorted(known, key=lambda k: known[k][0]):
        t, verdict, reason, pcv = known[typ]
        if any((_norm_ts(r[0]) or "") > t for r in cx.execute("SELECT received_at FROM mi_file WHERE type=? AND verdict='VERIFIED'", (typ,)).fetchall()):
            continue                                                   # exported again and verified: gone by itself
        why = (reason or "").strip() or (("the medical PC refused it (%s)" % pcv) if pcv else (verdict or ""))
        out.append(dict(cls="warn", target="checks-marg",
                        text="Report refused %s %s: %s -- %s (Shavez / Amir to export it again)"
                             % ("today" if t[:10] == today else _dm_hm(t, time=False), t[11:16], typ, why[:120])))
    if unknown:
        out.append(dict(cls="warn", target="checks-marg",
                        text="%d unrecognised file(s) refused since %s (newest %s)" % (len(unknown), _dm_hm(min(unknown)), max(unknown)[11:16])))
    return out


def _voucher_line(cx, S):
    """(d) the count's vouchers, named by stage: the lot he has not touched for amir.voucher_visits of his visits (stock_app's one rule
    for a visit)."""
    out = []
    st = S.stage
    try:
        if not st or st.get("stage") not in ("A", "C"):
            return out
        import stock_app                                       # noqa: PLC0415
        oc = {c["count_id"]: c for c in (S.vouchers_open or [])}.get(st["count_id"]) or {}
        A, C = st.get("A") or {}, st.get("C") or {}
        n = A.get("open") if st["stage"] == "A" else len(C.get("today") or [])
        if not n:
            return out
        since = max([x for x in ((C.get("lot_at") if st["stage"] == "C" else oc.get("made_first")), oc.get("last_touch")) if x] or [""])
        visits = stock_app._s446_visits_since(cx, _norm_ts(since) or "")
        if len(visits) >= _setting(cx, "amir.voucher_visits"):
            what = "Stage A, orthotic" if st["stage"] == "A" else "Stage C, medicine lot"
            out.append(dict(cls="warn", target="checks-marg",
                            text="Count vouchers waiting (%s): %d -- Amir has not opened them in %d visits (%s), count #%d"
                                 % (what, n, len(visits), ", ".join(_dm_hm(v, time=False) for v in visits[-3:]), st["count_id"])))
    except Exception:                                          # noqa: BLE001
        pass
    return out


def _d712_owner_lines(cx, S):
    """D712: goods tapped as arrived (stock_watch's own list, read inside amir_view) with NO scan from that supplier on or after the
    arrival day less arrival.bill_grace_days -- the owner's eyes only; Amir's card counts the scans, never the taps."""
    out = []
    try:
        import purchase_app                                    # noqa: PLC0415
        try:
            import stock_watch                                 # noqa: PLC0415
            grace = int(stock_watch.settings(cx).get("bill_grace_days") or 3)
        except Exception:                                      # noqa: BLE001
            grace = 3
        scans = [(purchase_app.supplier_key(x.get("supplier") or x.get("read_vendor") or ""), str(x.get("scan_day") or "")[:10])
                 for x in (S.scans or []) + (S.held or [])]
        for row in S.watch.get("bill_pending") or []:
            day = str(row.get("date") or "")[:10]
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", day):
                continue
            k = purchase_app.supplier_key(row.get("vendor") or "")
            low = (datetime.strptime(day, "%Y-%m-%d") - timedelta(days=grace)).strftime("%Y-%m-%d")
            if any(sk == k and sd and sd >= low for sk, sd in scans):
                continue
            out.append(dict(cls="info", target="porders",
                            text="Goods tapped as arrived on %s from %s: no bill scanned, nothing in Marg (%s days) -- for your eyes only"
                                 % (_dm_hm(day, time=False), row.get("vendor") or "-", _days_since(day))))
    except Exception as e:                                     # noqa: BLE001
        print("amir_day: the arrivals without a bill could not be read: %s" % str(e)[:200], file=sys.stderr)
    return out


def _s494_owner_lines(cx, S):
    """The jobs' owner lines (S494 4.6) -- English, target checks-marg, each gone by itself; on what state() read."""
    out = []
    try:
        if not _table_exists(cx, "amir_job"):
            return out
        for _jid, vendor, said_what, done_how in cx.execute("SELECT id, subject, said_what, done_how FROM amir_job WHERE kind='vendor_bill' ORDER BY id").fetchall():
            if _s494_bank(cx, vendor):
                continue
            if done_how == "scan linked":
                out.append(dict(cls="warn", target="checks-marg", text="Bank details to type for %s -- its bill is scanned" % vendor))
            elif done_how is None and said_what == "done":
                out.append(dict(cls="warn", target="checks-marg", text="Bank details to type for %s -- Amir says its bill is scanned" % vendor))
            elif done_how is None and said_what == "not_found":
                out.append(dict(cls="warn", target="checks-marg", text="Amir could not find a bill of %s -- its bank details are still needed" % vendor))
        J = S.jobs or {}
        newest, read = J.get("newest"), J.get("read")
        if J.get("label") and newest and read and newest["md5"] == read["md5"]:
            for r in J.get("rows") or []:
                if r["kind"] == "category" and r["said"] and r.get("said_what") == "done":
                    if newest["at"] > (_norm_ts(r["said_at"]) or "") and (J.get("cat_newest") or {}).get(r["subject"]) is None:
                        out.append(dict(cls="info", target="checks-marg",
                                        text="%s is not on Marg's category list of %s -- its category could not be proved" % (r["subject"], _dm_hm(newest["day"], time=False))))
        wait = _setting(cx, "amir.job_wait_days")
        old = []
        for subject, show in cx.execute("SELECT subject, show_from FROM amir_job WHERE " + S494_OPEN + " ORDER BY show_from, id").fetchall():
            dd = _days_since(show)
            if dd is not None and dd >= wait:
                old.append((subject, show, dd))
        if old:
            out.append(dict(cls="warn", target="checks-marg", text="Amir's one-time Marg jobs not done: %d -- since %s (%d days): %s"
                            % (len(old), _dm_hm(old[0][1], time=False), old[0][2], ", ".join(x[0] for x in old[:3]))))
    except Exception:                                          # noqa: BLE001
        return out
    return out


def _s603_export_lines(cx):
    """S603 (rule (c) of 05-Oct; F-952): the owner's one line per OPEN visit day of the last 7 days (start_capture_lines's window) whose newest
    step-3 tap ('Dono report nikaal di') is amir.proof_wait_hours old or more: no export fact after the visit's first bill-entry tap -> 'never
    reached the server'; a step-2 tap after the fact -> 're-export owed'.  The fact is _export_fact's -- never _export_state (a past day's live
    pair is superseded by the next export).  Gone by itself when the fact lands.  English; a closed day (state()'s rule: the newest step-7 row
    is the close) is never named."""
    out = []
    try:
        if not _table_exists(cx, "amir_step_log"):
            return out
        lo_day = (_now() - timedelta(days=7)).strftime("%Y-%m-%d")
        wait_min = _setting(cx, "amir.proof_wait_hours") * 60
        for (day,) in cx.execute("SELECT DISTINCT day FROM amir_step_log WHERE day >= ? ORDER BY day", (lo_day,)).fetchall():
            rows = cx.execute("SELECT step, done_at, note FROM amir_step_log WHERE day=? ORDER BY id", (day,)).fetchall()
            t7 = [r for r in rows if int(r[0]) == 7]
            if t7 and t7[-1][2] == "close":
                continue
            t3s = [r[1] for r in rows if int(r[0]) == 3]
            t3 = _norm_ts(t3s[-1]) if t3s else None
            m = _mins_since(t3) if t3 else None
            if m is None or m < wait_min:
                continue
            lo, fact, t2 = _export_fact(cx, day)
            if not lo:
                continue
            ddmm = _dm_hm(day, time=False)
            if not fact:
                out.append(dict(cls="warn", target="checks-marg",
                                text="Amir's purchase export of %s never reached the server — he tapped 'nikaal di' at %s; the day stays open until the pair lands (Amir)"
                                     % (ddmm, _dm_hm(t3))))
            elif t2 > fact:
                out.append(dict(cls="warn", target="checks-marg",
                                text="Amir entered a bill at %s on %s after that day's export and no purchase export has landed since — re-export owed (Amir)"
                                     % (_hhmm(t2), ddmm)))
    except Exception:                                                  # noqa: BLE001
        return out
    return out


def needs_you_lines(con):
    """The owner's Needs-you lines: settle first; then (a) the salt list, (b) his own correction, (c) Darpan's claims, the count's
    stage line and verdict lines, the orthotics verified, (d) the count's vouchers, the proof's wait, D712's arrivals, S603's export
    waits (never reached / re-export owed, after amir.proof_wait_hours), the one-time jobs, Sarvam, the duty map's orphans and the
    refused reports."""
    out = []
    try:
        ensure(con)
        S = state(con, _today(), "", owner=True)
        settle(con, S, needs_you=True)
        # (a) the salt list owed -- counted in Amir's visits
        s = S.salt
        if s.get("pending") and (s.get("owed_days") or 0) >= _setting(con, "amir.salt_owed_days"):
            out.append(dict(cls="warn", target="checks-marg",
                            text="Salt list not received for %d of Amir's visits -- %d salt corrections unproven (Amir; Shavez if it did not come; owed since %s)"
                                 % (int(s.get("owed_days") or 0), int(s.get("ticks") or 0), _dm_hm(s.get("oldest_tick"), time=False))))
        # (b) his own corrections not yet seen in Marg after amir.self_exports exports
        r = con.execute(DUTY_SQL["amir.own_correction"]).fetchone()
        if r and int(r[0] or 0):
            need = _setting(con, "amir.self_exports")
            hit = []
            for marked, ex_at in con.execute("SELECT marked_at, export_at FROM amir_self_wait WHERE cleared_at IS NULL ORDER BY marked_at").fetchall():
                k = con.execute("SELECT COUNT(DISTINCT md5) FROM purchase_export WHERE type='BILLWISE' AND substr(replace(received_at,'T',' '),1,19) > ?",
                                (_norm_ts(ex_at) or "",)).fetchone()[0]
                if k >= need:
                    hit.append((marked, k))
            if hit:
                out.append(dict(cls="warn", target="checks-marg",
                                text="Amir's own correction not yet seen in Marg: %d bill%s -- since %s (%d exports since)"
                                     % (len(hit), _plural(len(hit), "", "s"), _dm_hm(hit[0][0], time=False), hit[0][1])))
        # (c) Darpan's claims open too long (calendar days)
        days_c = _setting(con, "amir.claim_open_days")
        for _cid, sup, bno, amt, raised, by in con.execute("SELECT id, supplier, bill_no, amount_p, raised_at, raised_by FROM amir_claim "
                                                            "WHERE state <> 'settled' ORDER BY raised_at").fetchall():
            dd = _days_since(raised)
            if dd is not None and dd >= days_c:
                out.append(dict(cls="warn", target="checks-marg",
                                text="Claim for Darpan open %d days: %s bill %s Rs %s (raised by %s %s)" % (dd, sup or "-", bno, _rupees(amt), by or "-", _dm_hm(raised, time=False))))
        st = S.stage
        if st:
            sw = S.sw or {}
            out.append(dict(cls="info", target="stock", text="Count #%d: %s" % (st["count_id"], sw.get("owner_en") or "")))
            out.extend(sw.get("owner_lines") or [])
            # S536: only once the count has passed the orthotic stages (C or done). The moment is the root's FIRST stage-C release --
            # amir_stage releases the first medicine lot on the read that first finds A and B passed, and state() has just called it on
            # this connection -- else B's verification (a count with no medicine batch goes straight to done). Its own try: a fault here
            # drops this one line only. Read-only (amir_day writes no stage event).
            try:
                if st.get("stage") in ("C", "done"):
                    r = con.execute("SELECT MIN(at) FROM stock_stage_event WHERE count_id=? AND stage='C' AND event='release'",
                                    (int(st["count_id"]),)).fetchone()
                    mom = (r[0] if r else None) or (st.get("B") or {}).get("verified_at")
                    dd = _days_since(mom) if mom else None
                    if dd is not None and dd <= 2:
                        out.append(dict(cls="warn", target="stock", text="Orthotics verified and renamed -- live orthotic ordering can start (count #%d, %s)"
                                        % (st["count_id"], _dm_hm(mom, time=False))))
            except Exception:                              # noqa: BLE001
                pass
            out.extend(_voucher_line(con, S))
            w = _s488_wait_line(con, st)
            if w:
                out.append(w)
        out.extend(_d712_owner_lines(con, S))
        out.extend(_s603_export_lines(con))                    # S603 (F-952): a visit's export that never came / a re-export owed, after 48 h
        out.extend(_s494_owner_lines(con, S))
        try:
            import purchase_app                                # noqa: PLC0415
            out.extend(purchase_app.sarvam_lines(con))
        except Exception:                                      # noqa: BLE001
            pass
        out.extend(_s444_duty_lines(con))
        out.extend(_s444_refused_lines(con))
    except Exception as e:                                     # noqa: BLE001
        print("amir_day: needs_you_lines stopped: %s" % str(e)[:200], file=sys.stderr)

    def questions():                                           # S971: the export line, the claims and the questions that are his
        import voucher_inquiry                                 # noqa: PLC0415
        return voucher_inquiry.owner_lines(con)
    out.extend(_soft("the voucher questions' lines", questions, []))
    return out


def init(app, db_getter, require_fn, unit="medical", roles=("maker", "checker", "viewer"), url_prefix=""):
    global _db, _require, _unit, _roles
    _db, _require, _unit, _roles = db_getter, require_fn, unit, tuple(roles)
    app.register_blueprint(bp, url_prefix=url_prefix)
    # The salt sheet rides on this mount rather than on a second one, so adding it never touches finance_app.py again.
    try:
        import amir_salts                                    # noqa: PLC0415
        amir_salts.init(app, db_getter, require_fn, unit=unit, roles=roles, url_prefix=url_prefix)
    except Exception:
        pass
    return bp
