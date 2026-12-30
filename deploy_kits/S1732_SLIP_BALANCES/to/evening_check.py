#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""evening_check.py -- kit S960_EVENING_CHECK (session S527, 26-Nov-2026; D1080, the Morning Match kit A). PARENT. NEW.
S972_EVENING_WIDENED (session S539, 27-Nov-2026; D1099, D1100 -- K1 of S537_MORNING_CHECK_FINAL_BUILD_PLAN): the evening also
compares the MONEY of each patient's X-ray / procedure slip lines with the same export (X-ray = Laboratory + Radiology, net =
amount - discount, as revenue.py), for patients who have a slip today, and names four Docterz shapes on the same push and the
same desk box -- the owner's words 14:31 27-Nov: "only same-day Docterz edits should be there":
    chhoot   Docterz billed the full rate, the slip carries a chhoot      -> "Docterz mein chhoot lagaiye"
    kam      the slip carries more than Docterz (not a repeated line)    -> "Docterz bill mein jodiye" (or, when Docterz holds a
             chhoot the slip does not, "chhoot sahi hai to parchi par bhi, nahi to Docterz mein hataiye")
    tdoc     Docterz billed one slip line twice                            -> "dono taraf hua tha?"  [Haan, parchi theek karo]
             (writes the slip's second line -- offered only for a line with no chhoot) / Nahi: Docterz se ek hataiye
    tslip    the slip carries a line twice, Docterz once (day_check's pdup) -> "dono taraf hua tha?"  [Nahi, parchi se ek hataiye]
             (removes exactly the repeat -- not when a chhoot waits on it) / Haan: Docterz mein doosra jodiye
    more     Docterz has more than the slip (or a kind the slip lacks)     -> "kaunsa sahi?" (Docterz, or Shavez's parchi)
A line clears by itself when the next export (or the slip) agrees -- every line is worked out afresh from the stored export and
the slips as they stand. Payment mode is NOT compared (D1099). A patient with a radd today, a pair already answered on his
"Slips not in Docterz" list (nid_mark), and a kind the export lacks altogether (the S960 missing line) are left out.
EVCHK_SHAPES=0 turns the four shapes off (the S960 check as it was). The table gains one additive column, shapes (keys, no names).
S1001_EVENING_REFUNDS (session S562, 29-Nov-2026; D1109 screen 3 of the six, his "ok" 13:42 28-Nov, FINAL): the evening also
names the day's refunds -- the register's own list (clinic_register.desk_refunds: every whole refund and every part given back
in cash, written at the desk today), each with the slip, how much, Cash / UPI, who wrote it, when, and how it was approved. A
whole refund of TODAY's slip that the export still bills is the evening's one job for reception ("Docterz mein bill radd
karein, phir export dobara"): it makes the push "<day>: N kaam baaki -- N refund ka radd Docterz mein", and the desk box shows
"Aaj wapas diye" with one tap, "Docterz mein radd kar diya" (recorded against that export; the next export judges afresh).
The all-clear push also states the refunds ("sab theek -- aaj N refund Rs X"), and a refund written after an all-clear is told
once at the next export. A part refund (Docterz keeps the bill) and a refund of an earlier day's slip ask nothing of Docterz
tonight; a patient with a radd today raises no money line of his own (one fault, one line). EVCHK_REFUNDS=0 turns it off (the S999 evening as it was). One additive column (evening_check_push.refunds: adj_id:what,
no names) and one table of its own (evening_refund_ack), both created on first write.

THE OWNER, 26-Nov-2026 (12:21, 12:30, his "ok" 12:58 IST on the Morning Match mock-up v2.1): at closing, reception AND Shavez are
told in the least time which slips of the day Docterz does not carry, and again when a corrected export clears them -- "15 minutes
is too much at closing"; "a all good notification also if 1st export has no issues".

WHAT IT DOES. The moment a consultation report of TODAY is taken by docterz_pickup.take() -- either road: the reception PC's direct
upload (reception_door.py) or the Drive pickup -- take() starts this file in its own process (it never waits for it, and nothing
here can fail the take). It reads the stored export itself (never through the tracker's 180-second quiet, its runner or
docterz_ingest -- that chain takes half an hour) and finds the day's slips Docterz does not carry:
    an OPD slip whose clinic ID has no row in the export;  an X-ray / procedure slip whose clinic ID has no row of that kind
    (X-ray = Laboratory + Radiology, as the tracker's revenue.py reads it; procedure = Procedure amount or discount)
-- the same rules as the owner's "Slips not in Docterz" list (not_in_docterz.rows): state ok, a clinic ID of digits, no radd, no
name-only slip, a free line left out, and a slip he (or the desk) has already answered there left out.
It then pushes ONCE PER EXPORT to the logins in EVCHK_TO (shavez, reception) through the call-back clock's own road
(callback_clock.send: the portal's Web Push; ntfy for a login with no device, when a staff topic is set):
    slips missing          -> "N parchi Docterz mein nahi" + the names
    the day's first export clean            -> "<day>: sab parchi Docterz mein" -- "PC band kar sakte hain"
    a later export clears a list it named    -> "Sab parchi Docterz mein" -- "kaam poora"
    a later clean export after a clean one   -> nothing (already told)
Only an export of TODAY taken from EVCHK_FROM (17:00; Sunday EVCHK_SUN_FROM 12:00) is judged ("PC band kar sakte hain" only after
the closing, EVCHK_CLOSE 20:30 / Sunday 14:30) -- a morning catch-up of an
earlier day, or an afternoon export, is left alone. Pushes go out only when the database is the live one (EVCHK_LIVE_DB): a
walk or a rehearsal on a made-up database records its answer and pushes nothing.

THE DESK. parchi_desk.page() shows panel_html() at the top of the slip desk (today, after an evening export): each slip, its
clinic ID and number, what, the amount, and "Paise nahi liye" (the owner's answer 'free' on the same nid_mark row his list
uses -- the row then leaves his list and this one). The panel re-reads itself every 30 seconds, so it clears by itself about a
minute after a corrected export. Its two doors (GET /finance/slips/desk/api/evening, POST .../evening/free) carry the desk's
own gate (unit slips, maker / checker).

ONE TABLE OF ITS OWN, created on first use (F-303 -- the readers never create it):
    evening_check_push  export_id (the docterz_export row), day, at, missing, outcome (claimed | missing | clean | cleared |
                        quiet | unread | off), slips (slip_id:kind, no names), sent
It reads docterz_export (and the stored file it names), slip, slip_item, slip_adjust, nid_mark, dx_visit, clinic_day_line
(the usual fee), patient_ref. It writes evening_check_push, and nid_mark only through "Paise nahi liye" (audited).
No patient name, no number, no secret in this file (F-185).

    /root/wa/venv/bin/python3 -B /root/finance/evening_check.py --export ID [--db PATH]    (started by docterz_pickup.take)
    /root/wa/venv/bin/python3 -B /root/finance/evening_check.py --status [--day YYYY-MM-DD] (counts only)
"""
import csv
import datetime as dt
import fcntl
import html as _h
import io
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "S1096 1"
DB_DEFAULT = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
LIVE_DB = os.environ.get("EVCHK_LIVE_DB", "/root/finance/finance.db")
PORTAL_DIR = os.environ.get("RING_PORTAL_DIR", "/root/portal")
TO_DEFAULT = "shavez,reception"
DESK_URL = "/finance/slips/desk"
HOME_URL = "/portal"
DESK_LOGINS = ("shavez", "bhati", "manoj")                # logins the desk admits (unit slips); any other lands on the portal
FROM_DEFAULT = "17:00"
SUN_FROM_DEFAULT = "12:00"
API = "/finance/slips/desk/api/evening"
KIND_EN = {"opd": "OPD consultation", "xray": "X-ray", "proc": "Procedure"}
KIND_HI = {"opd": "OPD consultation", "xray": "X-ray", "proc": "Procedure"}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
UID_OK = re.compile(r"[A-Z0-9]{8,14}")
CLOSE_DEFAULT = "20:30"                                   # the clinic's closing (callback_clock's CLOSE_HM); Sunday 14:30
SUN_CLOSE_DEFAULT = "14:30"
NOON_FROM_DEFAULT = "11:00"                               # S1096: the afternoon round opens (weekdays; EVCHK_NOON_FROM)
NOON_GRACE_DEFAULT = 5                                   # S1096: minutes before the export a slip must be written by
PUSHER = None                                             # the walk hands in a stub (login, payload) -> (ok, failed)
CC_MOD = None                                             # the walk may hand in a callback_clock module
_U = {"db": None, "require": None, "audit": None, "unit": "slips"}

DDL = """
CREATE TABLE IF NOT EXISTS evening_check_push (
  export_id  INTEGER PRIMARY KEY,
  day        TEXT NOT NULL,
  at         TEXT NOT NULL,
  missing    INTEGER NOT NULL DEFAULT 0,
  outcome    TEXT NOT NULL DEFAULT 'claimed',
  slips      TEXT NOT NULL DEFAULT '',
  sent       TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_evening_check_push_day ON evening_check_push(day);
CREATE TABLE IF NOT EXISTS evening_refund_ack (
  adj_id     INTEGER NOT NULL,
  export_id  INTEGER NOT NULL,
  who        TEXT NOT NULL,
  at         TEXT NOT NULL,
  PRIMARY KEY (adj_id, export_id)
);
"""


# ---------------------------------------------------------------------------------------------------------------- basics
def now_ist():
    """The IST clock; EVCHK_NOW=<iso> pins it for the walk."""
    v = os.environ.get("EVCHK_NOW", "")
    if v:
        try:
            return dt.datetime.fromisoformat(v)
        except ValueError:
            pass
    return dt.datetime.now(IST).replace(tzinfo=None, microsecond=0)


def _stamp(t=None):
    return (t or now_ist()).strftime("%Y-%m-%d %H:%M:%S")


def _has(con, table):
    try:
        return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None
    except sqlite3.Error:
        return False


def ensure(con):
    con.executescript(DDL)
    try:                                                  # S972: one additive column, the shape keys of the export's lines
        cols = [r[1] for r in con.execute("PRAGMA table_info(evening_check_push)")]
        if "shapes" not in cols:
            con.execute("ALTER TABLE evening_check_push ADD COLUMN shapes TEXT NOT NULL DEFAULT ''")
        if "refunds" not in cols:                         # S1001: what each push told of the day's refunds (adj_id:what, no names)
            con.execute("ALTER TABLE evening_check_push ADD COLUMN refunds TEXT NOT NULL DEFAULT ''")
    except sqlite3.Error:
        pass
    con.commit()


def _cc():
    """The call-back clock (its settings reader and its send road), or None."""
    if CC_MOD is not None:
        return CC_MOD
    try:
        if PORTAL_DIR not in sys.path:
            sys.path.insert(0, PORTAL_DIR)
        import callback_clock as cc                       # noqa: PLC0415
        return cc
    except Exception:                                     # noqa: BLE001
        return None


def cfg(name, default=""):
    """As the portal reads a setting (portal_config.py, then the environment) -- through the clock's own reader."""
    cc = _cc()
    if cc is not None:
        try:
            return cc.cfg(name, default)
        except Exception:                                 # noqa: BLE001
            pass
    v = os.environ.get(name, "").strip()
    return v or default


def _hm(s, default):
    """'HH:MM' -> a time; a bad setting falls back to the default, never to an error."""
    for v in (s, default):
        m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*", str(v or ""))
        if m and int(m.group(1)) < 24 and int(m.group(2)) < 60:
            return dt.time(int(m.group(1)), int(m.group(2)))
    return dt.time(17, 0)


def evening_from(day_iso):
    d = dt.date.fromisoformat(day_iso)
    if d.weekday() == 6:
        return _hm(cfg("EVCHK_SUN_FROM", SUN_FROM_DEFAULT), SUN_FROM_DEFAULT)
    return _hm(cfg("EVCHK_FROM", FROM_DEFAULT), FROM_DEFAULT)


def closing(day_iso):
    d = dt.date.fromisoformat(day_iso)
    if d.weekday() == 6:
        return _hm(cfg("EVCHK_SUN_CLOSE", SUN_CLOSE_DEFAULT), SUN_CLOSE_DEFAULT)
    return _hm(cfg("EVCHK_CLOSE", CLOSE_DEFAULT), CLOSE_DEFAULT)


def noon_from(day_iso):
    """S1096: the afternoon round's opening on a weekday (EVCHK_NOON_FROM, 11:00). None on a Sunday (one session, one round), when
    EVCHK_NOON=0 (the S1001 evening exactly as it was), or when the setting is not before the evening's own opening."""
    if cfg("EVCHK_NOON", "1").lower() in ("0", "off", "no", "false"):
        return None
    d = dt.date.fromisoformat(day_iso)
    if d.weekday() == 6:
        return None
    t = _hm(cfg("EVCHK_NOON_FROM", NOON_FROM_DEFAULT), NOON_FROM_DEFAULT)
    return t if t < evening_from(day_iso) else None


def round_of(e, day_iso):
    """S1096: 'evening' | 'noon' | None -- the round an export of `day_iso` belongs to, by the time it reached the server."""
    try:
        taken = dt.datetime.strptime(str((e or {}).get("taken_at") or "")[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None
    if taken.date().isoformat() != day_iso:
        return None
    if taken.time() >= evening_from(day_iso):
        return "evening"
    nf = noon_from(day_iso)
    if nf is not None and taken.time() >= nf:
        return "noon"
    return None


def _noon_cut(e):
    """S1096: the afternoon export's own time (its file time in IST, else when it reached the server) less EVCHK_NOON_GRACE
    minutes, as 'YYYY-MM-DD HH:MM:SS' -- a slip written or changed after it is the evening's to judge."""
    t = utc_to_ist(e.get("drive_mtime"))
    if t is None:
        try:
            t = dt.datetime.strptime(str(e.get("taken_at") or "")[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return ""
    try:
        g = max(0, int(str(cfg("EVCHK_NOON_GRACE", str(NOON_GRACE_DEFAULT))).strip() or NOON_GRACE_DEFAULT))
    except ValueError:
        g = NOON_GRACE_DEFAULT
    return (t - dt.timedelta(minutes=g)).strftime("%Y-%m-%d %H:%M:%S")


def _late_slips(con, day, cut):
    """S1096: {slip_id} of `day` written or last changed after `cut` -- left to the evening. Every slip of the day when the cut is
    unknown (an afternoon answer then names nothing rather than something wrong)."""
    if not _has(con, "slip"):
        return set()
    out = set()
    for r in con.execute("SELECT id, logged_at, updated_at FROM slip WHERE day=?", (day,)):
        la, ua = str(r[1] or "")[:19], str(r[2] or "")[:19]
        if not cut or la > cut or ua > cut:
            out.add(int(r[0]))
    return out


def is_on():
    return cfg("EVCHK_ON", "1").lower() not in ("0", "off", "no", "false")


def shapes_on():
    """S972: the four money shapes (EVCHK_SHAPES=0 -> the S960 check as it was)."""
    return cfg("EVCHK_SHAPES", "1").lower() not in ("0", "off", "no", "false")


def refunds_on():
    """S1001: the day's refunds named on the push and the desk box (EVCHK_REFUNDS=0 -> the S999 evening as it was)."""
    return cfg("EVCHK_REFUNDS", "1").lower() not in ("0", "off", "no", "false")


def _num(x):
    try:
        return float(str(x or "").replace(",", "").strip() or 0)
    except ValueError:
        return 0.0


def _cid(x):
    s = str(x or "").strip()
    if not s or s.lower() == "nan":
        return ""
    try:
        return str(int(float(s)))
    except (ValueError, OverflowError):
        return s if re.fullmatch(r"\d{1,12}", s) else ""


def _parse_date(s):
    s = str(s or "").strip()
    for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    return None


def utc_to_ist(s):
    """A Drive / reception time ('2026-11-26T15:40:12.000Z') -> an IST datetime, or None."""
    try:
        u = dt.datetime.strptime(str(s or "")[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    return u + dt.timedelta(hours=5, minutes=30)


def dm(day_iso):
    try:
        return dt.date.fromisoformat(day_iso).strftime("%d-%b")
    except ValueError:
        return day_iso


# ---------------------------------------------------------------------------------------------------------------- the export
def read_export(raw, day):
    """{clinic_id: {'opd', 'xray', 'proc'}} -- the patients of `day` the consultation report carries. None if not readable."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = raw.decode("cp1252")
        except UnicodeDecodeError:
            return None
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error:
        return None
    if not rows:
        return None
    idx = {h.strip(): i for i, h in enumerate(rows[0])}
    if "Consultation Date" not in idx or "Clinic Specific Id" not in idx:
        return None

    def get(r, k):
        i = idx.get(k)
        return r[i] if i is not None and len(r) > i else ""

    out = {}
    for r in rows[1:]:
        d = _parse_date(get(r, "Consultation Date"))
        if d is None or d.isoformat() != day:
            continue
        c = _cid(get(r, "Clinic Specific Id"))
        if not c or not UID_OK.fullmatch(str(get(r, "Patient UID") or "").strip()):
            continue                                      # revenue.py's guard: only a UID-shaped row is a patient
        k = out.setdefault(c, set())
        k.add("opd")
        if _num(get(r, "Laboratory Amount")) + _num(get(r, "Radiology Amount")) > 0:   # revenue.py: Xray > 0
            k.add("xray")
        if _num(get(r, "Procedure Amount")) > 0 or _num(get(r, "Procedure Discount")) > 0:
            k.add("proc")
    return out


def read_amounts(raw, day):
    """S972: {clinic_id: {'xray'|'proc': [net_p, gross_p, disc_p]}} -- the money of `day`'s rows, read as revenue.py reads it
    (X-ray = Laboratory + Radiology; net = amount - discount, never below 0 per row), in paise. The same rows read_export
    counts (a UID-shaped row of the day). None if not readable."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = raw.decode("cp1252")
        except UnicodeDecodeError:
            return None
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error:
        return None
    if not rows:
        return None
    idx = {h.strip(): i for i, h in enumerate(rows[0])}
    if "Consultation Date" not in idx or "Clinic Specific Id" not in idx:
        return None

    def get(r, k):
        i = idx.get(k)
        return r[i] if i is not None and len(r) > i else ""

    cols = (("xray", (("Laboratory Amount", "Laboratory Discount"), ("Radiology Amount", "Radiology Discount"))),
            ("proc", (("Procedure Amount", "Procedure Discount"),)),
            ("consult", (("Consultation Amount", "Consultation Discount"),)))   # S999 (F-1813): the desk's consultation discount
    out = {}
    for r in rows[1:]:
        d = _parse_date(get(r, "Consultation Date"))
        if d is None or d.isoformat() != day:
            continue
        c = _cid(get(r, "Clinic Specific Id"))
        if not c or not UID_OK.fullmatch(str(get(r, "Patient UID") or "").strip()):
            continue
        for kind, pairs in cols:
            g = int(round(sum(_num(get(r, a)) for a, _b in pairs) * 100))
            dd = int(round(sum(_num(get(r, b)) for _a, b in pairs) * 100))
            if g <= 0 and dd <= 0:
                continue
            v = out.setdefault(c, {}).setdefault(kind, [0, 0, 0])
            v[0] += max(0, g - dd)
            v[1] += g
            v[2] += dd
    return out


def current_export(con, day):
    if not _has(con, "docterz_export"):
        return None
    r = con.execute("SELECT * FROM docterz_export WHERE kind='consultation' AND business_date=? AND status='current' "
                    "ORDER BY id DESC LIMIT 1", (day,)).fetchone()
    return dict(r) if r is not None else None


def _usual_fee(con, day):
    """slip_log.usual_fee, read here (no Flask in this process): the consultation amount billed most often in 60 days."""
    since = (dt.date.fromisoformat(day) - dt.timedelta(days=60)).isoformat()
    try:
        r = con.execute("SELECT amount_p, COUNT(*) n FROM clinic_day_line WHERE section='consult' AND business_date BETWEEN ? AND ? "
                        "AND amount_p>0 GROUP BY amount_p ORDER BY n DESC LIMIT 1", (since, day)).fetchone()
    except sqlite3.Error:
        return 0
    return int(r[0]) if r else 0


def _name_of(con, cid):
    try:
        r = con.execute("SELECT name FROM patient_ref WHERE clinic_id=? AND (merged_into IS NULL OR merged_into='') ORDER BY id LIMIT 1",
                        (cid,)).fetchone()
        return (r[0] or "") if r else ""
    except sqlite3.Error:
        return ""


def _balances(con, d0, d1=None):
    """S1732 (D1760): the slip lines standing as a balance (pay later) -- never asked for in Docterz. set() without slip_balance."""
    try:
        import slip_balance                               # noqa: PLC0415
        return slip_balance.covered(con, d0, d1)
    except Exception:                                     # noqa: BLE001
        return set()


def missing_slips(con, day, carried):
    """The day's slips the export does not carry -- not_in_docterz.rows' rules, read against `carried` (read_export's answer),
    leaving out every slip already answered on nid_mark. [{slip_id, series, slip_no, cid, kind, what, amount_p, name}]"""
    if not _has(con, "slip"):
        return []
    slips = [dict(r) for r in con.execute("SELECT * FROM slip WHERE state='ok' AND day=? ORDER BY series, slip_no", (day,))]
    radd, marks, rejected, its, dx = set(), set(), set(), {}, set()
    if _has(con, "slip_adjust"):
        radd = {r[0] for r in con.execute("SELECT slip_id FROM slip_adjust WHERE kind='cancel' AND state IN ('pending','approved')")}
    if _has(con, "nid_mark"):
        marks = {(r[0], r[1]) for r in con.execute("SELECT slip_id, kind FROM nid_mark WHERE state='live' AND day=?", (day,))}
    ids = [s["id"] for s in slips if s["series"] != "opd"]
    if ids and _has(con, "slip_item"):
        bal = _balances(con, day)                         # S1732
        for it in con.execute("SELECT * FROM slip_item WHERE slip_id IN (%s) ORDER BY slip_id, sort" % ",".join("?" * len(ids)), ids):
            if it["id"] not in bal:
                its.setdefault(it["slip_id"], []).append(dict(it))
        iids = [it["id"] for v in its.values() for it in v]
        if iids and _has(con, "slip_adjust"):
            rejected = {r[0] for r in con.execute("SELECT item_id FROM slip_adjust WHERE state='rejected' AND item_id IN (%s)"
                                                  % ",".join("?" * len(iids)), iids)}
    if _has(con, "dx_visit"):
        dx = {str(r[0] or "").strip() for r in con.execute("SELECT clinic_id FROM dx_visit WHERE substr(visit_date,1,10)=?", (day,))}
    fee = None
    out = []
    for s in slips:
        sid = s["id"]
        c = str(s.get("clinic_id") or "").strip()
        if sid in radd or s.get("no_id_name") or not c or not re.fullmatch(r"\d{1,12}", c):
            continue
        have = carried.get(c, set())
        name = (s.get("name_seen") or "").strip()
        if s["series"] == "opd":
            if have or c in dx or (sid, "opd") in marks:
                continue
            if fee is None:
                fee = _usual_fee(con, day)
            out.append(dict(slip_id=sid, series="opd", slip_no=s["slip_no"], cid=c, kind="opd", what=KIND_EN["opd"],
                            amount_p=fee, name=name))
            continue
        for kind in ("xray", "proc"):
            mine = [it for it in its.get(sid, []) if it["kind"] == kind]
            if not mine or kind in have or (sid, kind) in marks:
                continue
            net = sum(max(0, int(it["price_p"] or 0) - (0 if it["id"] in rejected else int(it.get("discount_p") or 0))) for it in mine)
            if net <= 0:
                continue
            what = "%s: %s" % (KIND_EN[kind], ", ".join(("%s %s" % (it["name"] or "", it.get("side") or "")).strip() for it in mine)[:120])
            out.append(dict(slip_id=sid, series=s["series"], slip_no=s["slip_no"], cid=c, kind=kind, what=what, amount_p=net, name=name))
    for r in out:
        if not r["name"]:
            r["name"] = _name_of(con, r["cid"])
    return out


SHAPES = ("chhoot", "kam", "tdoc", "tslip", "more", "head")


def _word(it):
    return ("%s %s" % (it.get("name") or "", it.get("side") or "")).strip()


def _twice(its, extra):
    """day_check._duplicate's rule: (slip, [items]) when lines written twice on the slip come to exactly `extra`."""
    seen, rep = set(), []
    for s, it in its:
        k = ((it.get("name") or "").strip().lower(), (it.get("side") or "").strip().lower())
        if k in seen:
            rep.append((s, it))
        seen.add(k)
    if not rep or extra <= 0:
        return None
    for s, it in rep:
        if it["expect_p"] == extra:
            return s, [it]
    if sum(it["expect_p"] for _s, it in rep) == extra:
        return rep[0][0], [it for _s, it in rep]
    return None


def shape_lines(con, day, carried, amounts):
    """S972: the day's money shapes, patient by patient and kind by kind, for patients with a slip of the day:
    [{key, shape, cid, name, kind, p, d, gross, disc, extra, slip_id, slip_no, items (ids), what, can}] -- `can` says whether
    the one slip-side write is offered (tdoc: the line has no chhoot and no adjustment; tslip: no adjustment on the repeat).
    The slip's money is day_check's: rate - chhoot, a REJECTED chhoot puts the full rate back (the newest entry not replaced)."""
    if not _has(con, "slip"):
        return []
    slips = [dict(r) for r in con.execute("SELECT * FROM slip WHERE state='ok' AND day=? ORDER BY series, slip_no", (day,))]
    slips = [s for s in slips if not s.get("no_id_name") and re.fullmatch(r"\d{1,12}", str(s.get("clinic_id") or "").strip())]
    if not slips:
        return []
    radd, marks, adj, its = set(), set(), {}, {}
    if _has(con, "slip_adjust"):
        radd = {r[0] for r in con.execute("SELECT slip_id FROM slip_adjust WHERE kind='cancel' AND state IN ('pending','approved')")}
    rcid = set()                                          # S1001 (cold review M1): an approved radd turns its slip 'cancelled', so
    if radd and refunds_on():                             # the patient is found here too -- one fault, one line (the refund's)
        try:
            rcid = {str(r[0] or "").strip() for r in con.execute(
                "SELECT DISTINCT s.clinic_id FROM slip s JOIN slip_adjust a ON a.slip_id=s.id WHERE s.day=? AND a.kind='cancel' "
                "AND a.state IN ('pending','approved')", (day,))}
        except sqlite3.Error:
            rcid = set()
    if _has(con, "nid_mark"):
        marks = {(r[0], r[1]) for r in con.execute("SELECT slip_id, kind FROM nid_mark WHERE state='live' AND day=?", (day,))}
    ids = [s["id"] for s in slips if s["series"] == "xp"]
    if ids and _has(con, "slip_item"):
        bal = _balances(con, day)                         # S1732
        for it in con.execute("SELECT * FROM slip_item WHERE slip_id IN (%s) ORDER BY slip_id, sort, id" % ",".join("?" * len(ids)), ids):
            if it["id"] not in bal:
                its.setdefault(it["slip_id"], []).append(dict(it))
        iids = [it["id"] for v in its.values() for it in v]
        if iids and _has(con, "slip_adjust"):
            for a in con.execute("SELECT * FROM slip_adjust WHERE item_id IN (%s) AND state<>'replaced' ORDER BY id"
                                 % ",".join("?" * len(iids)), iids):
                adj[a["item_id"]] = dict(a)
    opd = {}                                              # S999 (F-1813): {clinic ID: the live OPD discount -- not a cash refund}
    oids = [s["id"] for s in slips if s["series"] == "opd"]
    if oids and _has(con, "slip_adjust"):
        try:
            for a in con.execute("SELECT * FROM slip_adjust WHERE item_id IS NULL AND kind='discount' AND state IN ('pending','approved') "
                                 "AND slip_id IN (%s) ORDER BY id" % ",".join("?" * len(oids)), oids):
                a = dict(a)
                if (a.get("refund_t") or "").strip().lower() == "cash":
                    continue                              # given back in cash: Docterz keeps the bill, the register's line holds it
                s0 = next((x for x in slips if x["id"] == a["slip_id"]), None)
                if s0 is None:
                    continue
                o = opd.setdefault(str(s0["clinic_id"]).strip(), dict(disc=0, slip_id=s0["id"], slip_no=s0["slip_no"]))
                o["disc"] += int(a.get("amount_p") or 0)
        except Exception:                                 # noqa: BLE001 -- the evening stands without it
            opd = {}
    by = {}
    for s in slips:
        c = str(s["clinic_id"]).strip()
        b = by.setdefault(c, dict(slips=[], radd=False, name=""))
        b["slips"].append(s)
        b["radd"] = b["radd"] or s["id"] in radd or c in rcid
        b["name"] = b["name"] or (s.get("name_seen") or "").strip()
    out = []
    for c in sorted(by, key=lambda x: (len(x), x)):
        b = by[c]
        if b["radd"]:                                     # a radd today: the morning matches its refund (S962)
            continue
        have = carried.get(c, set())
        money = amounts.get(c, {})
        _o = opd.get(c)                                   # S999 (F-1813): an OPD discount at the desk -- Docterz should carry it
        if _o and "opd" in have and _o["disc"] > 0:
            dn, gr, dd = money.get("consult", [0, 0, 0])
            _fee = _usual_fee(con, day)                   # review: Docterz's net already at fee - discount is right too
            if gr > 0 and dd != _o["disc"] and not (_fee and dn == _fee - _o["disc"]):
                ln = dict(cid=c, name=b["name"], kind="consult", p=max(0, gr - _o["disc"]), d=dn, gross=gr, disc=dd,
                          slip_id=_o["slip_id"], slip_no=_o["slip_no"], series="opd", items=[], what="", can=False)
                if dd < _o["disc"]:
                    ln.update(shape="chhoot", extra=_o["disc"] - dd)
                else:
                    ln.update(shape="kam", extra=dd - _o["disc"])
                ln["key"] = "ev:%s:%s:consult" % (ln["shape"], c)
                out.append(ln)
        lines_of = {}
        for kind in ("xray", "proc"):
            mine = []
            for s in b["slips"]:
                for it in its.get(s["id"], []):
                    if it["kind"] != kind:
                        continue
                    a = adj.get(it["id"])
                    disc = 0 if (a and a.get("state") == "rejected") else int(it.get("discount_p") or 0)
                    rf = (min(disc, int(a.get("amount_p") or 0)) if (a and a.get("kind") == "discount" and a.get("state") in
                          ("pending", "approved") and (a.get("refund_t") or "").strip().lower() == "cash") else 0)   # S999 (F-1813)
                    it = dict(it, expect_p=max(0, int(it.get("price_p") or 0) - disc + rf), adjusted=a is not None, refund_p=rf)
                    mine.append((s, it))
            lines_of[kind] = mine
        if not any((s["id"], k) in marks for s in b["slips"] for k in ("xray", "proc")):
            pk = {k: sum(it["expect_p"] for _s, it in lines_of[k]) for k in ("xray", "proc")}
            dk = {k: (money.get(k, [0, 0, 0])[0] if k in have else 0) for k in ("xray", "proc")}
            reps = [((it.get("name") or "").strip().lower(), (it.get("side") or "").strip().lower()) for k in ("xray", "proc") for _s, it in lines_of[k]]
            if sum(pk.values()) == sum(dk.values()) > 0 and pk != dk and len(reps) == len(set(reps)):   # re-look: not with a repeat
                # second look MUST: the money agrees, the head does not (an X-ray billed as a procedure, or the other way) --
                # ONE line, no tap; the per-kind lines would ask for a wrong edit or a phantom slip line
                s0 = (lines_of["xray"] or lines_of["proc"])[0][0] if (lines_of["xray"] or lines_of["proc"]) else b["slips"][0]
                out.append(dict(cid=c, name=b["name"], kind="both", shape="head", p=sum(pk.values()), d=sum(dk.values()), gross=0, disc=0,
                                extra=0, px=pk["xray"], pp=pk["proc"], dx=dk["xray"], dp=dk["proc"], slip_id=s0["id"], slip_no=s0["slip_no"],
                                series=s0["series"], items=[], what="", can=False, key="ev:head:%s:both" % c))
                continue
        for kind in ("xray", "proc"):
            if any((s["id"], kind) in marks for s in b["slips"]):
                continue                                  # already answered on his list
            mine = lines_of[kind]
            in_doc = kind in have
            if not in_doc:
                continue                                  # the S960 missing line (or nothing at all on either side)
            d, gross, ddisc = money.get(kind, [0, 0, 0])
            p = sum(it["expect_p"] for _s, it in mine)
            pg = sum(int(it.get("price_p") or 0) for _s, it in mine)
            _rf = sum(int(it.get("refund_p") or 0) for _s, it in mine)   # S999: given back in cash -- Docterz keeps the full bill,
            if p == d or (not mine and d <= 0) or (_rf and d == p - _rf):   # or was lowered for it (the S998 interim): both right
                continue
            s0 = mine[0][0] if mine else b["slips"][0]
            ln = dict(cid=c, name=b["name"], kind=kind, p=p, d=d, gross=gross, disc=ddisc, slip_id=s0["id"],
                      slip_no=s0["slip_no"], series=s0["series"], items=[], what=", ".join(_word(it) for _s, it in mine)[:120], can=False)
            if p > d:
                tw = _twice(mine, p - d)
                if tw is not None:
                    ln.update(shape="tslip", extra=p - d, slip_id=tw[0]["id"], slip_no=tw[0]["slip_no"],
                              items=[it["id"] for it in tw[1]], what=" + ".join(_word(it) for it in tw[1])[:120],
                              can=not any(it["adjusted"] for it in tw[1]) and all(it["slip_id"] == tw[0]["id"] for it in tw[1]))
                else:
                    ln.update(shape="kam", extra=p - d)
            elif mine and pg - p > 0 and d == pg:
                ln.update(shape="chhoot", extra=pg - p)
            else:
                once = []
                if mine:
                    cnt = {}
                    for _s, it in mine:
                        k = ((it.get("name") or "").strip().lower(), (it.get("side") or "").strip().lower())
                        cnt[k] = cnt.get(k, 0) + 1
                    once = [(s, it) for s, it in mine if it["expect_p"] == d - p and it["expect_p"] > 0
                            and cnt[((it.get("name") or "").strip().lower(), (it.get("side") or "").strip().lower())] == 1]
                if len(once) == 1:                      # cold review M1: two lines at the same price -> which one is unknown
                    s1, it1 = once[0]
                    ln.update(shape="tdoc", extra=d - p, slip_id=s1["id"], slip_no=s1["slip_no"], items=[it1["id"]], what=_word(it1)[:120],
                              can=(int(it1.get("discount_p") or 0) == 0 and not it1["adjusted"]
                                   and (it1.get("side") or "").strip().upper() in ("R", "L")))   # second look 3: the copy is the other side
                else:
                    ln.update(shape="more", extra=d - p)
            ln["key"] = "ev:%s:%s:%s" % (ln["shape"], c, kind)
            out.append(ln)
    for r in out:
        if not r["name"]:
            r["name"] = _name_of(con, r["cid"])
    return out


def _sk(kind, eng=False):
    return {"xray": "X-ray", "proc": "Procedure", "both": "X-ray/Procedure", "consult": "Consultation"}.get(kind, kind)   # S999


def shape_text(ln, eng=False):
    """One line's words: (the sentence, the instruction beside its button). No number but the money."""
    nm, k = ln["name"] or ("ID " + ln["cid"]), _sk(ln["kind"], eng)
    w = (" (%s)" % ln["what"]) if ln["what"] else ""
    P, Dz, X = _rs(ln["p"]), _rs(ln["d"]), _rs(ln["extra"])
    sh = ln["shape"]
    if sh == "head":
        return ((("%s: slip X-ray %s + Procedure %s, Docterz X-ray %s + Procedure %s — the total agrees, the head does not: "
                  "move it to the right head in Docterz" if eng else
                  "%s: parchi X-ray %s + Procedure %s, Docterz X-ray %s + Procedure %s — jod barabar, head galat: "
                  "Docterz mein sahi head mein daaliye") % (nm, _rs(ln["px"]), _rs(ln["pp"]), _rs(ln["dx"]), _rs(ln["dp"]))), "")
    if sh == "chhoot":
        return ((("%s: %s%s slip %s (discount %s), Docterz %s — apply the discount %s in Docterz" if eng else
                  "%s: %s%s parchi %s (chhoot %s), Docterz %s — Docterz mein chhoot %s lagaiye") % (nm, k, w, P, X, Dz, X)), "")
    if sh == "kam":
        if ln["disc"] > 0 and ln["gross"] >= ln["p"]:
            return ((("%s: %s%s slip %s, Docterz has a discount %s (%s) — if the discount is right, have it written on the slip too; "
                      "if not, remove it in Docterz" if eng else
                      "%s: %s%s parchi %s, Docterz mein chhoot %s (%s) — chhoot sahi hai to parchi par bhi likhwayein, "
                      "nahi to Docterz mein hataiye") % (nm, k, w, P, _rs(ln["disc"]), Dz)), "")
        return ((("%s: %s%s slip %s, Docterz %s — add %s to the Docterz bill" if eng else
                  "%s: %s%s parchi %s, Docterz %s — Docterz bill mein %s jodiye") % (nm, k, w, P, Dz, X)), "")
    if sh == "tdoc":
        if ln["can"]:
            return ((("%s: %s %s — twice in Docterz (%s), once on the slip (%s). Was the other side (R and L) done too?" if eng else
                      "%s: %s %s — Docterz mein do baar (%s), parchi par ek (%s). Doosri taraf (R aur L dono) bhi hua tha?") % (nm, k, ln["what"], Dz, P)),
                    ("No: remove one in Docterz, then export again." if eng else "Nahi: Docterz se ek hataiye, phir dobara export."))
        return ((("%s: %s %s — Docterz has %s more (%s), the slip one (%s). Done twice, or another view?" if eng else
                  "%s: %s %s — Docterz mein %s zyada (%s), parchi par ek (%s). Do baar / doosra view hua tha?") % (nm, k, ln["what"], X, Dz, P)),
                ("Yes: Shavez writes it on the slip. No: remove it in Docterz, then export again." if eng else
                 "Haan: Shavez parchi par likhein. Nahi: Docterz se hataiye, phir dobara export."))
    if sh == "tslip":
        return ((("%s: %s %s — twice on the slip (%s), once in Docterz (%s). Were both sides done?" if eng else
                  "%s: %s %s — parchi par do baar (%s), Docterz mein ek (%s). Dono taraf hua tha?") % (nm, k, ln["what"], P, Dz)),
                ("Yes: add the second in Docterz, then export again." if eng else "Haan: Docterz mein doosra jodiye, phir dobara export."))
    if ln["p"] <= 0:
        return ((("%s: Docterz %s %s, no %s on the slip — which is right?" if eng else
                  "%s: Docterz %s %s, parchi par %s nahi — kaunsa sahi?") % (nm, k, Dz, k)),
                ("Docterz wrong: correct it and export again. Slip wrong: Shavez writes the slip." if eng else
                 "Docterz galat: theek karke dobara export. Parchi galat: Shavez parchi likhein."))
    return ((("%s: %s%s Docterz %s, slip %s — which is right?" if eng else "%s: %s%s Docterz %s, parchi %s — kaunsa sahi?") % (nm, k, w, Dz, P)),
            ("Docterz wrong: correct it and export again. Slip wrong: Shavez corrects the slip." if eng else
             "Docterz galat: theek karke dobara export. Parchi galat: Shavez parchi theek karein."))


def _short(ln):
    """The push's few words for one line (Hindi; staff)."""
    k = _sk(ln["kind"])
    return {"chhoot": "%s chhoot %s lagaiye" % (k, _rs(ln["extra"])), "kam": "%s %s jodiye" % (k, _rs(ln["extra"])),
            "tdoc": "%s do baar — dono taraf?" % k, "tslip": "%s parchi par do baar — dono taraf?" % k,
            "more": "%s kaunsa sahi?" % k, "head": "head galat (jod barabar)"}.get(ln["shape"], k)


def check(con, day, export=None):
    """The day's answer, worked out now: None when no consultation report of the day is here; else {day, export_id,
    export_at (IST), taken_at, road, err, rows}."""
    e = export or current_export(con, day)
    if e is None:
        return None
    t = utc_to_ist(e.get("drive_mtime"))
    out = dict(day=day, export_id=e["id"], export_at=t.strftime("%H:%M") if t else "", taken_at=str(e.get("taken_at") or "")[11:16],
               road="direct" if str(e.get("drive_id") or "").startswith(("reception:", "manojz:")) else "drive", err="", rows=[], shapes=[], refunds=[])
    raw = None
    try:
        with open(e.get("stored") or "", "rb") as fh:
            raw = fh.read()
    except OSError:
        raw = None
    carried = read_export(raw, day) if raw is not None else None
    if carried is None:
        out["err"] = "the stored export could not be read"
        return out
    out["rows"] = missing_slips(con, day, carried)
    if shapes_on():                                       # S972: the four money shapes on the same export
        amounts = read_amounts(raw, day)
        out["shapes"] = shape_lines(con, day, carried, amounts or {}) if amounts is not None else []
        out["rows"], out["shapes"] = merge_lines(out["rows"], out["shapes"])
    try:                                                  # S1001: the day's refunds, read beside the same export
        out["refunds"] = day_refunds(con, day, carried, read_amounts(raw, day), e["id"], consult_rows(raw, day))
    except Exception as ex:                               # noqa: BLE001 -- the evening stands without it
        sys.stderr.write("evening_check S1001: the refunds were not read (%s)\n" % type(ex).__name__)
        out["refunds"] = []
    out["round"] = round_of(e, day) or "evening"          # S1096
    if out["round"] == "noon" and day == now_ist().date().isoformat():   # today's afternoon: only what was written before it
        late = _late_slips(con, day, _noon_cut(e))
        if late:                                          # a patient with a late slip is the evening's, every line of his
            lc = {str(r[0] or "").strip() for r in con.execute("SELECT clinic_id FROM slip WHERE day=? AND id IN (%s)"
                                                                % ",".join("?" * len(late)), [day] + sorted(late))}
            gone = lambda x: x.get("slip_id") in late or str(x.get("cid") or "").strip() in lc   # noqa: E731
            out["rows"] = [r for r in out["rows"] if not gone(r)]
            out["shapes"] = [x for x in out["shapes"] if not gone(x)]
            out["refunds"] = [x for x in out["refunds"] if not gone(x)]
    return out


# ---------------------------------------------------------------------------------------------------------------- S1001: refunds
REFUND_WORD = {"cash": "Cash", "upi": "UPI", "card": "Card"}


def _cr():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import clinic_register as cr                          # noqa: PLC0415 -- the register's own list, read the register's way
    return cr


def consult_rows(raw, day):
    """S1001: {clinic_id: the export's rows of `day` with consultation money left (amount - discount > 0)} -- the rows
    read_export counts (a UID-shaped row of the day). {} if not readable."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = raw.decode("cp1252")
        except UnicodeDecodeError:
            return {}
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except csv.Error:
        return {}
    if not rows:
        return {}
    idx = {h.strip(): i for i, h in enumerate(rows[0])}
    if "Consultation Date" not in idx or "Clinic Specific Id" not in idx:
        return {}

    def get(r, k):
        i = idx.get(k)
        return r[i] if i is not None and len(r) > i else ""

    out = {}
    for r in rows[1:]:
        d = _parse_date(get(r, "Consultation Date"))
        if d is None or d.isoformat() != day:
            continue
        c = _cid(get(r, "Clinic Specific Id"))
        if not c or not UID_OK.fullmatch(str(get(r, "Patient UID") or "").strip()):
            continue
        if _num(get(r, "Consultation Amount")) - _num(get(r, "Consultation Discount")) > 0:
            out[c] = out.get(c, 0) + 1
    return out


def day_refunds(con, day, carried=None, amounts=None, export_id=None, crows=None):
    """S1001 (D1109 screen 3): the money given back at the desk on `day` -- clinic_register.desk_refunds (every whole refund and
    every part given back in cash, written that day), each with who wrote it, when, how it was approved, and what Docterz shows:
    docterz = 'todo' (a whole refund of today's slip the export still bills -- reception's one evening job), 'ok' (the export no
    longer bills it), 'old' (a slip of an earlier day: nothing in tonight's export), 'part' (part given back: nothing to change
    in Docterz), 'noid' (a name-only slip: found by name in Docterz), '' (no export read). [] when it cannot be read. Read only."""
    if not refunds_on() or not _has(con, "slip_adjust") or not _has(con, "slip"):
        return []
    try:
        base = _cr().desk_refunds(con, day)
    except Exception as ex:                               # noqa: BLE001
        sys.stderr.write("evening_check S1001: the register's refunds were not read (%s)\n" % type(ex).__name__)
        return []
    acks = {}
    if export_id is not None and _has(con, "evening_refund_ack"):
        try:
            acks = {int(r[0]): (r[1], r[2]) for r in con.execute("SELECT adj_id, who, at FROM evening_refund_ack WHERE export_id=?",
                                                                  (int(export_id),))}
        except sqlite3.Error:
            acks = {}
    out, judge = [], []
    for r in base:
        try:
            a = con.execute("SELECT a.*, s.day AS sday, s.clinic_id AS scid FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE a.id=?",
                            (int(r["id"]),)).fetchone()
        except sqlite3.Error:
            a = None
        if a is None:
            continue
        a = dict(a)
        cid = str(a.get("scid") or a.get("clinic_id") or "").strip()
        if not re.fullmatch(r"\d{1,12}", cid):
            cid = ""
        made = str(a.get("made_by") or "")
        tender = "cash" if not r.get("whole") else (a.get("refund_t") or "").strip().lower()
        ln = dict(adj_id=int(r["id"]), slip_id=int(r["slip_id"]), slip_no=r.get("slip_no"), series=r.get("series") or "",
                  sday=str(a.get("sday") or ""), cid=cid, name=(r.get("name") or "").strip(), amount_p=int(r.get("amount_p") or 0),
                  whole=bool(r.get("whole")), tender=tender, made_by=made, made_hm=str(a.get("made_at") or "")[11:16],
                  state=str(a.get("state") or ""), checker=str(a.get("checked_by") or ""),
                  own=(a.get("state") == "approved" and (a.get("checked_by") or "").lower() == made.lower()),
                  docterz="", ack=None, key="ev:radd:%d" % int(r["id"]), export_id=export_id)
        if not ln["whole"]:
            ln["docterz"] = "part"
        elif ln["sday"] != day:
            ln["docterz"] = "old"
        elif not cid:
            ln["docterz"] = "noid"
        elif carried is not None and amounts is not None:
            judge.append(ln)
        if not ln["name"] and cid:
            ln["name"] = _name_of(con, cid)
        out.append(ln)
    if judge:
        _judge(con, day, judge, carried, amounts, crows or {})
    for ln in out:
        if ln["docterz"] == "todo" and ln["adj_id"] in acks:
            ln["ack"] = acks[ln["adj_id"]]
    return out


def _xp_expect(con, slip_ids):
    """S1001: what Docterz should bill for these X-ray / procedure slips -- shape_lines' rule: rate - chhoot (the newest entry not
    replaced; a rejected one puts the full rate back), plus what went back in cash (Docterz keeps the full bill for it)."""
    tot, bal = 0, _balances(con, None)                    # S1732
    for sid in slip_ids:
        for it in con.execute("SELECT id, price_p, discount_p FROM slip_item WHERE slip_id=? AND kind IN ('xray','proc')", (sid,)).fetchall():
            if it[0] in bal:
                continue
            a = con.execute("SELECT * FROM slip_adjust WHERE item_id=? AND state<>'replaced' ORDER BY id DESC LIMIT 1", (it[0],)).fetchone()
            a = dict(a) if a is not None else None
            disc = 0 if (a and a.get("state") == "rejected") else int(it[2] or 0)
            rf = (min(disc, int(a.get("amount_p") or 0)) if (a and a.get("kind") == "discount" and a.get("state") in ("pending", "approved")
                  and (a.get("refund_t") or "").strip().lower() == "cash") else 0)
            tot += max(0, int(it[1] or 0) - disc + rf)
    return tot


def _judge(con, day, lines, carried, amounts, crows):
    """S1001: today's whole refunds, judged patient by patient and head by head against the export. The bill Docterz still
    carries beyond what the patient's other live slips of today account for is shared out over the refunds in the order they
    were written: each one it covers is 'todo', the rest 'ok'. OPD by the count of consultation rows with money (each other live
    OPD slip accounts for one); X-ray and procedure as ONE head (an X-ray billed as a procedure is still billed)."""
    try:
        radd = {r[0] for r in con.execute("SELECT a.slip_id FROM slip_adjust a JOIN slip s ON s.id=a.slip_id WHERE s.day=? "
                                          "AND a.kind='cancel' AND a.state IN ('pending','approved')", (day,))}
    except sqlite3.Error:
        radd = set()
    groups = {}
    for ln in lines:
        groups.setdefault((ln["cid"], "opd" if ln["series"] == "opd" else "xp"), []).append(ln)
    for (c, g), lns in groups.items():
        lns.sort(key=lambda x: x["adj_id"])
        if c not in carried:
            for x in lns:
                x["docterz"] = "ok"
            continue
        others = [r for r in con.execute("SELECT id, series FROM slip WHERE state='ok' AND day=? AND clinic_id=?", (day, c)).fetchall()
                  if r[0] not in radd]
        if g == "opd":
            left = int(crows.get(c, 0)) - sum(1 for r in others if r[1] == "opd")
            for x in lns:
                x["docterz"] = "todo" if left > 0 else "ok"
                left -= 1
            continue
        money = amounts.get(c, {})
        left = (money.get("xray", [0, 0, 0])[0] + money.get("proc", [0, 0, 0])[0]
                - _xp_expect(con, [r[0] for r in others if r[1] != "opd"]))
        for x in lns:
            x["docterz"] = "todo" if left > 0 else "ok"
            left -= max(1, _xp_expect(con, [x["slip_id"]]) or x["amount_p"])


def _refund_sum(rfs):
    """S1001: the all-clear push's few words on the day's refunds -- '' when there were none."""
    if not rfs:
        return ""
    tail = " (Docterz mein radd)" if all(x["docterz"] == "ok" for x in rfs) else ""
    return " · aaj %d refund %s%s" % (len(rfs), _rs(sum(x["amount_p"] for x in rfs)), tail)


def _new_refunds(con, day, export_id, rfs):
    """S1001: a refund no earlier push of the day has told (so money going back is never silent)."""
    told = set()
    try:
        for (v,) in con.execute("SELECT refunds FROM evening_check_push WHERE day=? AND export_id<>? AND outcome IN ('missing','clean','cleared')",
                                (day, export_id)):
            told.update(x.split(":")[0] for x in str(v or "").split(",") if x)
    except sqlite3.Error:
        return False
    return any(str(x["adj_id"]) not in told for x in rfs)


def merge_lines(rows, shapes):
    """One fault, one line (cold review 7, second look 1): a patient named 'head' leaves the missing list for X-ray / procedure;
    a 'more' with nothing on the slip for a patient on the missing list is not named twice; a patient still on the missing list
    gets no slip-side tap (its money is not settled yet)."""
    head = {x["cid"] for x in shapes if x["shape"] == "head"}
    rows = [r for r in rows if not (r["cid"] in head and r["kind"] in ("xray", "proc"))]
    miss = {r["cid"] for r in rows}
    shapes = [x for x in shapes if not (x["shape"] == "more" and x["p"] <= 0 and x["cid"] in miss)]
    for x in shapes:
        if x["cid"] in miss:
            x["can"] = False
    return rows, shapes


def evening_export(con, day, at=None):
    """The current consultation report of `day`, when `day` is today and it was taken in the evening window -- or, S1096, in the
    afternoon round (round_of) -- else None."""
    at = at or now_ist()
    if day != at.date().isoformat():
        return None
    e = current_export(con, day)
    if e is None:
        return None
    if round_of(e, day) is None:                          # S1096: the evening window, or the afternoon round
        return None
    return e


# ---------------------------------------------------------------------------------------------------------------- the push
def _names(rows, n=5):
    seen = []
    for r in rows:
        w = r["name"] or ("ID " + r["cid"])
        if w not in seen:
            seen.append(w)
    more = len(seen) - n
    return " · ".join(seen[:n]) + ((" +%d" % more) if more > 0 else "")


def _live(con):
    try:
        path = con.execute("PRAGMA database_list").fetchone()[2]
        return bool(path) and os.path.realpath(path) == os.path.realpath(LIVE_DB)
    except Exception:                                     # noqa: BLE001
        return False


def _nodev(res):
    """S1682 (D12 B): ' · no device: <logins>' when the send reached a login on no device at all (callback_clock.words); '' otherwise."""
    try:
        cc = _cc()
        return cc.words(res) if cc is not None and hasattr(cc, "words") else ""
    except Exception:                                     # noqa: BLE001 -- the words only; the push has gone
        return ""


def _send(who, title, body, tag):
    """(sent, failed, ntfy) through callback_clock.send -- or a word on why nothing went."""
    cc = _cc()
    if cc is None:
        return None, "the call-back clock is not here"
    try:
        pusher = cc.get_pusher(PUSHER)
        url = (lambda w: DESK_URL if w in DESK_LOGINS else HOME_URL)
        return cc.send(pusher, who, title, body, url, tag), ""
    except Exception as ex:                               # noqa: BLE001
        return None, "send: %s" % str(ex)[:100]


def _day_lock(con):
    """One check at a time on this database (cold review, S960): two exports close together are judged in turn, so the second
    sees the first's outcome, and a check whose export was replaced meanwhile never pushes."""
    try:
        path = con.execute("PRAGMA database_list").fetchone()[2]
    except Exception:                                     # noqa: BLE001
        path = ""
    fh = open(os.path.join(os.path.dirname(path) if path else HERE, ".evening_check.lock"), "a")
    fcntl.flock(fh, fcntl.LOCK_EX)
    return fh


def on_export(con, export_id, push=True, at=None):
    """Judge one taken export, once (one at a time). Returns the outcome word."""
    lk = _day_lock(con)
    try:
        return _on_export(con, export_id, push, at)
    finally:
        try:
            fcntl.flock(lk, fcntl.LOCK_UN)
            lk.close()
        except Exception:                                 # noqa: BLE001
            pass


def _on_export(con, export_id, push=True, at=None):
    at = at or now_ist()
    if not _has(con, "docterz_export"):
        return "skip: no docterz_export"
    e = con.execute("SELECT * FROM docterz_export WHERE id=?", (int(export_id),)).fetchone()
    if e is None:
        return "skip: no such export"
    e = dict(e)
    if e["kind"] != "consultation" or e["status"] != "current":
        return "skip: not the current consultation report"
    day = e["business_date"]
    ev = evening_export(con, day, at)
    if ev is None or ev["id"] != e["id"]:
        return "skip: not today's evening export"
    ensure(con)
    cur = con.execute("INSERT OR IGNORE INTO evening_check_push (export_id, day, at) VALUES (?,?,?)", (e["id"], day, _stamp(at)))
    con.commit()
    if cur.rowcount == 0:
        return "skip: already judged"
    if not is_on():
        con.execute("UPDATE evening_check_push SET outcome='off' WHERE export_id=?", (e["id"],))
        con.commit()
        return "off"
    rnd = round_of(e, day) or "evening"                   # S1096: the afternoon and the evening are two rounds, each told afresh
    prev = None
    for _r in con.execute("SELECT p.outcome, x.taken_at FROM evening_check_push p LEFT JOIN docterz_export x ON x.id=p.export_id "
                          "WHERE p.day=? AND p.export_id<>? AND p.outcome IN ('missing','clean','cleared','quiet') "
                          "ORDER BY p.export_id DESC", (day, e["id"])):
        if (round_of({"taken_at": _r[1]}, day) or "evening") == rnd:
            prev = _r[0]
            break
    chk = check(con, day, e)
    if chk is None or chk["err"]:
        con.execute("UPDATE evening_check_push SET outcome='unread', sent=? WHERE export_id=?", ((chk or {}).get("err", "no export"), e["id"]))
        con.commit()
        return "unread"
    rows = chk["rows"]
    shp = chk.get("shapes") or []                         # S972
    rfs = chk.get("refunds") or []                        # S1001
    todo = [x for x in rfs if x["docterz"] == "todo"]
    t_at = chk["export_at"] or at.strftime("%H:%M")
    title = body = ""
    if rows or shp or todo:
        outcome = "missing"
        sl = " · ".join("%s: %s" % (x["name"] or ("ID " + x["cid"]), _short(x)) for x in shp[:4]) + ((" +%d" % (len(shp) - 4)) if len(shp) > 4 else "")
        if not rows and not shp:                          # S1001: a refund's radd is the evening's one job
            title = "%s: %d kaam baaki — %d refund ka radd Docterz mein" % (dm(day), len(todo), len(todo))
            body = "Baaki sab theek. Tap karke dekhein."
        elif rows and not shp:
            title = "%d parchi Docterz mein nahi" % len(rows)
            body = "%s — abhi Docterz mein daalein, phir dobara export" % _names(rows)
        elif shp and not rows:
            title = "%d farq — Docterz aur parchi" % len(shp)
            body = "%s — desk par dekhein, theek karke dobara export" % sl
        else:
            title = "%d parchi Docterz mein nahi · %d farq" % (len(rows), len(shp))
            body = "%s — Docterz mein daalein · farq: %s — phir dobara export" % (_names(rows), sl)
        if todo and (rows or shp):                        # S1001
            title += " · %d refund radd" % len(todo)
            body += " · Docterz mein %d refund ka bill radd karein" % len(todo)
    elif prev is None:
        outcome = "clean"
        title = ("✓ %s: Docterz aur parchi sab mile" if shapes_on() else "✓ %s: sab parchi Docterz mein") % dm(day)
        if rfs:                                           # S1001: the all-clear states the day's refunds
            title = "%s: sab theek ✓%s" % (dm(day), _refund_sum(rfs))
        body = "Kuch nahi karna — PC band kar sakte hain" if at.time() >= closing(day) and rnd == "evening" else "Kuch nahi karna"
    elif prev == "missing":
        outcome = "cleared"
        title = "✓ Docterz aur parchi sab mile" if shapes_on() else "✓ Sab parchi Docterz mein"
        if rfs:                                           # S1001
            title = "%s: sab theek ✓%s" % (dm(day), _refund_sum(rfs))
        body = ("Dobara export %s — kaam poora, PC band kar sakte hain" if at.time() >= closing(day) and rnd == "evening" else "Dobara export %s — kaam poora") % t_at
    elif rfs and _new_refunds(con, day, e["id"], rfs):    # S1001: a refund written after the last all-clear is told once
        outcome = "clean"
        title = "%s: sab theek ✓%s" % (dm(day), _refund_sum(rfs))
        body = "Kuch nahi karna — PC band kar sakte hain" if at.time() >= closing(day) and rnd == "evening" else "Kuch nahi karna"
    else:
        outcome = "quiet"
    if rnd == "noon" and title:                           # S1096: the afternoon's answer says so
        title = "Dopahar: " + title
    sent = ""
    now_cur = current_export(con, day)
    if outcome != "quiet" and (now_cur is None or now_cur["id"] != e["id"]):
        outcome, sent = "superseded", "not pushed (a newer export came during the check)"
    if outcome not in ("quiet", "superseded"):
        who = [w.strip() for w in cfg("EVCHK_TO", TO_DEFAULT).split(",") if w.strip()]
        if not push:
            sent = "not pushed (asked not to)"
        elif not _live(con):
            sent = "not pushed (not the live database)"
        elif not who:
            sent = "not pushed (no login in EVCHK_TO)"
        else:
            res, why = _send(who, title, body, "evening-" + day)
            sent = ("sent %d, failed %d, ntfy %d" % tuple(res) + _nodev(res)) if res else ("not pushed (%s)" % why)
    con.execute("UPDATE evening_check_push SET outcome=?, missing=?, slips=?, sent=?, shapes=?, refunds=? WHERE export_id=?",
                (outcome, len(rows), ",".join("%d:%s" % (r["slip_id"], r["kind"]) for r in rows), sent,
                 ",".join("%s:%d:%s" % (x["shape"], x["slip_id"], x["kind"]) for x in shp),
                 ",".join("%d:%s" % (x["adj_id"], x["docterz"] or "-") for x in rfs), e["id"]))
    con.commit()
    return "%s %d shapes %d (%s)" % (outcome, len(rows), len(shp), sent or "nothing to send")


def sweep(con, push=True, at=None):
    """The every-minute safety net at closing: today's current evening (S1096: or afternoon) export judged if no check judged it (the spawn failed, or
    the check died). Under the same lock as every check, so a 'claimed' row seen here belongs to a check that is gone (a live one
    holds the lock from its claim to its answer). '' when there was nothing to do."""
    at = at or now_ist()
    day = at.date().isoformat()
    if evening_export(con, day, at) is None:
        return ""
    lk = _day_lock(con)
    try:
        e = evening_export(con, day, at)
        if e is None or round_of(e, day) != "evening":    # S1096: the closing's safety net judges the evening round only
            return ""
        if _has(con, "evening_check_push"):
            r = con.execute("SELECT outcome FROM evening_check_push WHERE export_id=?", (e["id"],)).fetchone()
            if r is not None:
                if r[0] != "claimed":
                    return ""
                con.execute("DELETE FROM evening_check_push WHERE export_id=? AND outcome='claimed'", (e["id"],))
                con.commit()
        return "swept: " + _on_export(con, e["id"], push, at)
    finally:
        try:
            fcntl.flock(lk, fcntl.LOCK_UN)
            lk.close()
        except Exception:                                 # noqa: BLE001
            pass


# ---------------------------------------------------------------------------------------------------------------- the desk
def _rs(p):
    return "₹{:,}".format(int(p or 0) // 100)


def panel_html(con, eng=False, at=None):
    """The slip desk's evening box -- '' when there is nothing to show (no evening export of today yet)."""
    at = at or now_ist()
    day = at.date().isoformat()
    e = evening_export(con, day, at)
    if e is None:
        return ""
    chk = check(con, day, e)
    if chk is None:
        return ""
    E = _h.escape
    noon = chk.get("round") == "noon"                     # S1096
    rfs = chk.get("refunds") or []                        # S1001
    road = ("direct" if chk["road"] == "direct" else "via Drive") if eng else ("seedha server par" if chk["road"] == "direct" else "Drive se")
    line = ("Docterz export %s · reached the server %s (%s) · checked %s" if eng else
            "Docterz export %s · server par %s (%s) · check %s") % (chk["export_at"] or "?", chk["taken_at"] or "?", road, at.strftime("%H:%M"))
    if chk["err"]:
        body = '<p style="color:#9c2a20;font-weight:600">%s</p>' % (
            "The export could not be read -- export the consultation report again." if eng else
            "Export padha nahi gaya — consultation report dobara export karein.")
        head, color = (("Afternoon check" if noon else "Evening check") if eng else ("Dopahar ka check" if noon else "Shaam ka check")), "#9c2a20"
    elif not chk["rows"] and not chk.get("shapes"):
        head, color = (("✓ Every slip of today is in Docterz, the money agrees" if eng else "✓ Aaj ki sab parchi Docterz mein, paise mile")
                       if shapes_on() else ("✓ Every slip of today is in Docterz" if eng else "✓ Aaj ki sab parchi Docterz mein")), "#1f6b3a"
        body = '<p style="margin:4px 0">%s</p>' % ("Nothing to do — the PC can be switched off." if eng else
                                                  "Kuch nahi karna — PC band kar sakte hain.")
        if noon:                                          # S1096: the afternoon's all-clear -- the evening export is still to come
            head = ("Afternoon check: " if eng else "Dopahar ka check: ") + head
            body = '<p style="margin:4px 0">%s</p>' % ("Nothing to do now — the evening export is checked again." if eng else
                                                      "Abhi kuch nahi karna — shaam ke export par phir jaanch.")
        _n = sum(1 for x in rfs if x["docterz"] == "todo")
        if _n:                                            # S1001: a refund's radd still waits -- not 'nothing to do'
            body = '<p style="margin:4px 0;color:#1f6b3a;font-weight:600">%s</p>' % E(head)
            head, color = ((("%s check: %d job left — cancel the refund's bill in Docterz" if eng else
                             "%s ki jaanch: %d kaam baaki — refund ka radd Docterz mein")
                            % ((("Afternoon" if noon else "Evening") if eng else ("Dopahar" if noon else "Shaam")), _n)), "#8A5200")
    elif not chk["rows"]:
        head, color = ((("Docterz and the slips differ: %d" if eng else "Docterz aur parchi mein farq: %d") % len(chk["shapes"])), "#9c2a20")
        if noon:                                          # S1096
            head = ("Afternoon check: " if eng else "Dopahar ka check: ") + head
        body = _shapes_html(chk["shapes"], eng)
    else:
        rows = chk["rows"]
        tot = sum(r["amount_p"] for r in rows)
        head, color = (("Slips of today not in Docterz: %d · %s" if eng else "Aaj ki parchi jo Docterz mein nahi: %d · %s")
                       % (len(rows), _rs(tot))), "#9c2a20"
        if noon:                                          # S1096
            head = ("Afternoon check: " if eng else "Dopahar ka check: ") + head
        trs = []
        for r in rows:
            trs.append(
                '<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 0;border-top:1px solid #e1e7eb">'
                '<div style="flex:1 1 220px"><b>%s</b> &middot; ID %s &middot; %s %d</div><div style="flex:1 1 200px">%s</div>'
                '<div style="min-width:70px;font-weight:700">%s</div>'
                '<button type="button" class="s960f" data-sid="%d" data-kind="%s" style="min-height:44px;padding:0 14px;border:1px solid #14456e;'
                'border-radius:10px;background:#fff;color:#14456e;font-size:15px">%s</button></div>'
                % (E(r["name"] or "?"), E(r["cid"]), "slip" if eng else "parchi", int(r["slip_no"] or 0), E(r["what"]), _rs(r["amount_p"]),
                   int(r["slip_id"]), E(r["kind"]), "Money not taken" if eng else "Paise nahi liye"))
        steps = ("1 · Enter them in Docterz on today's date. 2 · Reception exports today's consultation report again. 3 · This list clears "
                 "by itself about a minute later, and everyone is told." if eng else
                 "1 · Docterz mein aaj ki tareekh par daalein. 2 · Reception: aaj ka consultation report dobara export. "
                 "3 · Lagbhag 1 minute mein list apne aap saaf, aur sabko notification.")
        body = "".join(trs) + '<p style="margin:8px 0 0;font-size:14px;color:#3b4a55">%s</p>' % steps
        if chk.get("shapes"):                             # S972
            body += ('<div style="font-size:17px;font-weight:700;color:#9c2a20;margin-top:12px">%s</div>'
                     % E(("Docterz and the slips differ: %d" if eng else "Docterz aur parchi mein farq: %d") % len(chk["shapes"]))
                     + _shapes_html(chk["shapes"], eng))
    if not chk["err"] and rfs:                            # S1001 -- the box stands without it
        try:
            body += _refunds_html(rfs, eng)
        except Exception:                                 # noqa: BLE001
            pass
    try:                                                  # S1732 (D1760): the day's balances, one grey line -- no button
        import slip_balance                               # noqa: PLC0415
        body += slip_balance.evening_html(con, day)
    except Exception:                                     # noqa: BLE001
        pass
    return ('<section id="s960" class="box" style="margin:0 0 10px;border:2px solid %s;border-radius:10px;padding:10px 12px">'
            '<div style="font-size:18px;font-weight:700;color:%s">%s</div><div style="font-size:13px;color:#3b4a55;margin-top:2px">%s</div>'
            '%s<div id="s960m" style="color:#9c2a20;font-weight:600"></div></section>'
            % (color, color, E(head), E(line), body))


def _shapes_html(shapes, eng=False):
    """S972: the money lines, each with its words and -- for tdoc / tslip -- its one slip-side tap."""
    E = _h.escape
    out = []
    for ln in shapes:
        txt, alt = shape_text(ln, eng)
        btn = ""
        if ln["shape"] == "tdoc" and ln["can"]:
            btn = ('<button type="button" class="s972a" data-key="%s" data-items="%s" data-act="addline" style="min-height:44px;padding:0 14px;border:1px solid #14456e;'
                   'border-radius:10px;background:#fff;color:#14456e;font-size:15px">%s</button>' % (E(ln["key"]), E(",".join(str(i) for i in ln["items"])),
                                                                                    "Yes, correct the slip" if eng else "Haan, parchi theek karo"))
        elif ln["shape"] == "tslip" and ln["can"]:
            btn = ('<button type="button" class="s972a" data-key="%s" data-items="%s" data-act="dropdup" style="min-height:44px;padding:0 14px;border:1px solid #14456e;'
                   'border-radius:10px;background:#fff;color:#14456e;font-size:15px">%s</button>' % (E(ln["key"]), E(",".join(str(i) for i in ln["items"])),
                                                                                    "No, remove one from the slip" if eng else "Nahi, parchi se ek hataiye"))
        out.append('<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 0;border-top:1px solid #e1e7eb">'
                   '<div style="flex:1 1 320px">%s%s</div>%s</div>'
                   % (E(txt), ('<div style="font-size:14px;color:#3b4a55;margin-top:2px">%s</div>' % E(alt)) if alt else "", btn))
    steps = ("Docterz is corrected the same evening; the line clears by itself about a minute after the export agrees." if eng else
             "Docterz aaj shaam hi theek karein; export milte hi lagbhag 1 minute mein line apne aap hat jayegi.")
    return "".join(out) + '<p style="margin:8px 0 0;font-size:14px;color:#3b4a55">%s</p>' % steps


def _refunds_html(rfs, eng=False):
    """S1001 (D1109 screen 3): 'Aaj wapas diye' -- every refund the desk wrote today: the slip, the name, the ID, how much,
    Cash / UPI, who wrote it and when, how it was approved, and what Docterz shows; a whole refund the export still bills
    carries reception's one tap, 'Docterz mein radd kar diya'."""
    E = _h.escape
    out = ['<div style="font-size:17px;font-weight:700;color:#6B3F00;margin-top:12px">%s</div>'
           % E("↩ Given back today" if eng else "↩ Aaj wapas diye")]
    wait = False
    for x in rfs:
        tw = REFUND_WORD.get(x["tender"], "")
        top = "%s %s · %s%s" % ("Slip" if eng else "Parchi", x["slip_no"] if x["slip_no"] is not None else "?", x["name"] or "—",
                                (" · ID %s" % x["cid"]) if x["cid"] else "")
        amt = _rs(x["amount_p"]) + ((" " + tw) if tw else "")
        if x["own"]:
            appr = "within the limit, approved by self" if eng else "limit mein, khud manzoor"
        elif x["state"] == "approved":
            appr = ("approved by %s" if eng else "%s ne manzoor kiya") % (x["checker"].title() or "?")
        else:
            appr = "waiting for Sir's approval" if eng else "Sir ki manzoori baaki"
        who = ("%s wrote it at %s · %s" if eng else "%s ne %s par likha · %s") % (x["made_by"].title() or "?", x["made_hm"] or "?", appr)
        head = "OPD" if x["series"] == "opd" else "X-ray / procedure"
        d, btn = x["docterz"], ""
        if d == "todo" and x["ack"]:
            act = (("✓ %s at %s: cancelled in Docterz — now export the consultation report again." if eng else
                    "✓ %s ne %s par likha: Docterz mein radd kar diya — ab consultation report dobara export karein.")
                   % (str(x["ack"][0] or "?").title(), str(x["ack"][1] or "")[11:16]))
        elif d == "todo":
            wait = True
            act = (("Docterz still has the bill → cancel the %s bill, then export again." if eng else
                    "Docterz mein abhi bhi bill hai → %s bill radd karein, phir export dobara.") % head)
            btn = ('<button type="button" class="s972a" data-key="%s" data-items="e%s" data-act="raddone" style="min-height:44px;padding:0 14px;'
                   'border:1px solid #8A5200;border-radius:10px;background:#fff;color:#6B3F00;font-size:15px;margin-top:6px">%s</button>'
                   % (E(x["key"]), E(str(x.get("export_id") or "")), E("Cancelled in Docterz" if eng else "Docterz mein radd kar diya")))
        elif d == "ok":
            act = "✓ Cancelled in Docterz too." if eng else "✓ Docterz mein bhi radd ho chuka."
        elif d == "old":
            act = (("An earlier slip (%s) — nothing to change in Docterz tonight." if eng else
                    "Purani parchi (%s) — aaj Docterz mein kuch nahi.") % dm(x["sday"]))
        elif d == "noid":
            act = ("No clinic ID on the slip — find the bill by name in Docterz and cancel it." if eng else
                   "Parchi par ID nahi — Docterz mein naam se dekh kar bill radd karein.")
        elif d == "part":
            act = "Part given back — nothing to change in Docterz." if eng else "Hissa wapas — Docterz mein kuch badalna nahi."
        else:
            act = ""
        out.append('<div style="border:1px solid #E0B266;background:#FFF8EC;border-radius:10px;padding:8px 10px;margin-top:6px">'
                   '<div style="display:flex;justify-content:space-between;gap:8px;font-weight:600"><span>%s</span><span>%s</span></div>'
                   '<div style="font-size:14px;color:#3b4a55;margin-top:2px">%s</div>%s%s</div>'
                   % (E(top), E(amt), E(who), ('<div style="margin-top:4px">%s</div>' % E(act)) if act else "", btn))
    if wait:
        out.append('<p style="margin:8px 0 0;font-size:14px;color:#3b4a55">%s</p>'
                   % E("The line clears by itself when the next export no longer bills it." if eng else
                       "Agla export aate hi yeh line apne aap hat jaayegi."))
    return "".join(out)


SHAPE_JS = ('<script>(function(){var A=%s;document.addEventListener("click",function(ev){var b=ev.target&&ev.target.closest?ev.target.closest(".s972a"):null;'
            'if(!b)return;b.disabled=true;fetch(A+"/answer",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},'
            'body:JSON.stringify({key:b.getAttribute("data-key"),act:b.getAttribute("data-act"),items:b.getAttribute("data-items")||""})})'
            '.then(function(r){return r.json();})'
            '.then(function(r){if(r.ok){if(window.s960load){window.s960load();}else{location.reload();}}else{b.disabled=false;var m=document.getElementById("s960m");if(m)m.textContent=r.err||"";}})'
            '.catch(function(){b.disabled=false;var m=document.getElementById("s960m");if(m)m.textContent="Nahi hua — dobara koshish karein.";});});})();</script>')


PANEL_JS = ('<script>(function(){var A=%s,T=%s;function wire(){[].forEach.call(document.querySelectorAll(".s960f"),function(b){b.onclick=function(){'
            'b.disabled=true;fetch(A+"/free",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json"},'
            'body:JSON.stringify({slip_id:+b.getAttribute("data-sid"),kind:b.getAttribute("data-kind")})}).then(function(r){return r.json();})'
            '.then(function(r){if(r.ok){load();}else{b.disabled=false;var m=document.getElementById("s960m");if(m)m.textContent=r.err||"";}})'
            '.catch(function(){b.disabled=false;});};});}'
            'function load(){fetch(A,{credentials:"same-origin"}).then(function(r){return r.json();}).then(function(r){if(!r||!r.ok)return;'
            'if(r.today)T=r.today;var w=document.getElementById("s960w");if(w){w.innerHTML=r.html||"";wire();vis();}}).catch(function(){});}'
            'function vis(){var s=document.getElementById("day"),w=document.getElementById("s960w");if(!w)return;'
            'w.style.display=(s&&s.value&&T&&s.value!==T)?"none":"";}'
            'var sd=document.getElementById("day");if(sd)sd.addEventListener("change",vis);'
            'window.s960load=load;wire();vis();document.addEventListener("DOMContentLoaded",vis);setInterval(function(){load();vis();},30000);})();</script>')


def desk_box(con, eng=False, at=None):
    """What parchi_desk.page() puts at the top of the desk: the panel in its own wrapper (always there, so it can appear later);
    the page's own day picker decides whether it shows (today only) -- the box is always today's."""
    at = at or now_ist()
    return '<div id="s960w" data-today="%s">%s</div>%s%s' % (at.date().isoformat(), panel_html(con, eng, at),
                                                              PANEL_JS % (json.dumps(API), json.dumps(at.date().isoformat())),
                                                              SHAPE_JS % json.dumps(API))


class FreeError(Exception):
    pass


def mark_free(con, who, slip_id, kind, at=None):
    """'Paise nahi liye' -- the answer 'free' on nid_mark, for a slip on TODAY's evening list only. Returns the new mark's id."""
    at = at or now_ist()
    day = at.date().isoformat()
    e = evening_export(con, day, at)
    chk = check(con, day, e) if e is not None else None
    r = next((x for x in (chk or {}).get("rows", []) if x["slip_id"] == int(slip_id) and x["kind"] == kind), None)
    if r is None:
        raise FreeError("Yeh parchi ab list mein nahi — page taaza hai.")
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import not_in_docterz as nid                          # noqa: PLC0415 -- its table, its schema
    nid.ensure(con)
    try:
        cur = con.execute("INSERT INTO nid_mark (slip_id, kind, act, amount_p, day, who, at) VALUES (?,?,?,?,?,?,?)",
                          (int(slip_id), kind, "free", int(r["amount_p"] or 0), day, who, _stamp(at)))
    except sqlite3.IntegrityError:
        con.rollback()
        raise FreeError("Pehle hi jawab diya ja chuka hai.")
    if _U["audit"]:
        try:
            _U["audit"](con, "nid_mark", cur.lastrowid, "nid_mark", before=None,
                        after=json.dumps({"slip": int(slip_id), "kind": kind, "act": "free", "by": "evening desk"}), who=who)
        except Exception:                                 # noqa: BLE001 -- the audit never blocks the work
            pass
    con.commit()
    return cur.lastrowid


def _audit_w(con, table, row_id, action, before, after, who):
    if _U["audit"]:
        try:
            _U["audit"](con, table, row_id, action, before=before, after=after, who=who)
        except Exception:                                 # noqa: BLE001 -- the audit never blocks the work
            pass


def answer(con, who, key, act, at=None, items=None):
    """S972: the slip-side answer of one money line of TODAY's evening list -- 'addline' (tdoc: both sides were done; the slip's
    second line is written, a copy of the first, no chhoot) or 'dropdup' (tslip: one side only; exactly the repeat is removed).
    Each row audited whole. Returns the words to show. `items` (the ids the box showed) must be the line's ids now (cold review 2);
    the check and the write run in ONE immediate transaction, so two taps cannot both write (cold review 3)."""
    con.commit()
    if act == "raddone":                                  # S1001: its table first -- executescript would end the transaction
        ensure(con)
    con.execute("BEGIN IMMEDIATE")
    try:
        if act == "raddone":
            return _radd_done(con, who, key, at, items)
        return _answer(con, who, key, act, at, items)
    except BaseException:
        con.rollback()
        raise


def _radd_done(con, who, key, at=None, items=None):
    """S1001: reception's 'Docterz mein radd kar diya' on one refund line of TODAY's evening box -- recorded against the export the
    box was judged on (the next export judges the line afresh). Audited. Returns the words to show."""
    at = at or now_ist()
    day = at.date().isoformat()
    e = evening_export(con, day, at)
    chk = check(con, day, e) if e is not None else None
    ln = next((x for x in (chk or {}).get("refunds", []) if x["key"] == key), None)
    if ln is None or ln["docterz"] != "todo":
        raise FreeError("Yeh line ab list mein nahi — page taaza hai.")
    if items is not None and str(items) != "e%d" % int(e["id"]):
        raise FreeError("Naya export aa gaya — page taaza hai.")
    if ln["ack"]:
        raise FreeError("Pehle hi likha ja chuka hai.")
    cur = con.execute("INSERT OR IGNORE INTO evening_refund_ack (adj_id, export_id, who, at) VALUES (?,?,?,?)",
                      (ln["adj_id"], int(e["id"]), who, _stamp(at)))
    if cur.rowcount == 0:
        raise FreeError("Pehle hi likha ja chuka hai.")
    _audit_w(con, "evening_refund_ack", ln["adj_id"], "evening_refund_radd_done_s1001", None,
             json.dumps({"adj": ln["adj_id"], "export": int(e["id"]), "by": "evening desk"}), who)
    con.commit()
    return "Likh liya — ab consultation report dobara export karein."


def _answer(con, who, key, act, at=None, items=None):
    at = at or now_ist()
    day = at.date().isoformat()
    e = evening_export(con, day, at)
    chk = check(con, day, e) if e is not None else None
    ln = next((x for x in (chk or {}).get("shapes", []) if x["key"] == key), None)
    if ln is None:
        raise FreeError("Yeh line ab list mein nahi — page taaza hai.")
    want = {"addline": "tdoc", "dropdup": "tslip"}.get(act)
    if want is None or ln["shape"] != want or not ln["can"] or not ln["items"]:
        raise FreeError("Yeh jawab is line ke liye nahi.")
    if items is not None and sorted(str(i) for i in ln["items"]) != sorted(x for x in str(items).split(",") if x):
        raise FreeError("Parchi badal chuki — page taaza hai.")
    s = con.execute("SELECT * FROM slip WHERE id=? AND state='ok' AND day=?", (ln["slip_id"], day)).fetchone()
    if s is None:
        raise FreeError("Parchi badal chuki — page taaza hai.")
    stamp = _stamp(at)
    if act == "addline":
        it = con.execute("SELECT * FROM slip_item WHERE id=? AND slip_id=?", (ln["items"][0], s["id"])).fetchone()
        if it is None or int(it["discount_p"] or 0) != 0:
            raise FreeError("Yeh line badal chuki — page taaza hai.")
        it = dict(it)
        srt = con.execute("SELECT COALESCE(MAX(sort),0)+1 FROM slip_item WHERE slip_id=?", (s["id"],)).fetchone()[0]
        side = {"R": "L", "L": "R"}.get((it.get("side") or "").strip().upper())
        if side is None:
            raise FreeError("Is line par taraf (R/L) nahi — Shavez desk par theek karein.")
        cur = con.execute("INSERT INTO slip_item (slip_id, kind, service_id, name, side, price_p, sort, discount_p) VALUES (?,?,?,?,?,?,?,0)",
                          (s["id"], it["kind"], it.get("service_id"), it.get("name") or "", side, int(it["price_p"] or 0), srt))
        con.execute("UPDATE slip SET updated_by=?, updated_at=? WHERE id=?", (who, stamp, s["id"]))
        _audit_w(con, "slip_item", cur.lastrowid, "slip_item_added_evening_s972", None,
                 json.dumps({"slip": s["id"], "copy_of": it["id"], "side": side, "why": "the other side too (evening check)"}), who)
        con.commit()
        return "Parchi %d par doosri taraf (%s) likh di." % (int(s["slip_no"]), side)
    n = 0
    for iid in ln["items"]:
        row = con.execute("SELECT * FROM slip_item WHERE id=? AND slip_id=?", (iid, s["id"])).fetchone()
        if row is None:
            continue
        if _has(con, "slip_adjust") and con.execute("SELECT 1 FROM slip_adjust WHERE item_id=? AND state<>'replaced'", (iid,)).fetchone():
            raise FreeError("Is line par chhoot ki entry hai — Shavez desk par theek karein.")
        con.execute("DELETE FROM slip_item WHERE id=?", (iid,))
        _audit_w(con, "slip_item", iid, "slip_item_removed_duplicate_s972", json.dumps(dict(row)), None, who)
        n += 1
    if n != len(ln["items"]):
        raise FreeError("Pehle hi hat chuki — page taaza hai.")
    con.execute("UPDATE slip SET updated_by=?, updated_at=? WHERE id=?", (who, stamp, s["id"]))
    con.commit()
    return "Parchi %d se doosri line hata di." % int(s["slip_no"])


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount the desk's two doors (called by parchi_desk.init); touches no database (F-303). Flask is imported only here."""
    from flask import jsonify, request                    # noqa: PLC0415

    _U.update(db=db_getter, require=require_fn, audit=audit_fn, unit=unit)

    def _gate():
        return require_fn("maker", "checker", unit=_U["unit"])

    def _eng(u):
        rs = set((u or {}).get("roles") or [])
        return "checker" in rs and "maker" not in rs

    def api_evening():
        u, err = _gate()
        if err:
            return jsonify(ok=False, err="not allowed"), 403
        try:
            return jsonify(ok=True, html=panel_html(db_getter(), _eng(u)), today=now_ist().date().isoformat())
        except Exception:                                 # noqa: BLE001
            return jsonify(ok=False, err="could not be read"), 200

    def api_free():
        u, err = _gate()
        if err:
            return jsonify(ok=False, err="not allowed"), 403
        j = request.get_json(silent=True) or {}
        kind = str(j.get("kind") or "")
        try:
            sid = int(j.get("slip_id") or 0)
        except (TypeError, ValueError):
            sid = 0
        if kind not in KIND_EN or sid <= 0:
            return jsonify(ok=False, err="Samajh nahi aaya."), 200
        try:
            mark_free(db_getter(), str((u or {}).get("user", "") or ""), sid, kind)
        except FreeError as ex:
            return jsonify(ok=False, err=str(ex)), 200
        return jsonify(ok=True)

    def api_answer():                                     # S972: the money line's one slip-side tap
        u, err = _gate()
        if err:
            return jsonify(ok=False, err="not allowed"), 403
        j = request.get_json(silent=True) or {}
        key, act = str(j.get("key") or "")[:80], str(j.get("act") or "")
        if not key.startswith("ev:") or act not in ("addline", "dropdup", "raddone"):
            return jsonify(ok=False, err="Samajh nahi aaya."), 200
        try:
            msg = answer(db_getter(), str((u or {}).get("user", "") or ""), key, act, items=str(j.get("items") or "")[:200])
        except FreeError as ex:
            return jsonify(ok=False, err=str(ex)), 200
        return jsonify(ok=True, msg=msg)

    app.add_url_rule(API, "s960_evening", api_evening, methods=["GET"])
    app.add_url_rule(API + "/free", "s960_evening_free", api_free, methods=["POST"])
    app.add_url_rule(API + "/answer", "s972_evening_answer", api_answer, methods=["POST"])
    return True


# ---------------------------------------------------------------------------------------------------------------- command line
def main(argv=None):
    import argparse                                       # noqa: PLC0415
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DB_DEFAULT)
    ap.add_argument("--export", type=int)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--day")
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db, timeout=30)
    con.row_factory = sqlite3.Row
    t = now_ist()
    if a.sweep:
        w = sweep(con, push=not a.no_push, at=t)
        if w:                                             # silent when there was nothing to do (it runs every minute)
            print("%s evening_check %s %s" % (_stamp(t), VERSION, w))
        return 0
    if a.export:
        print("%s evening_check %s export %d: %s" % (_stamp(t), VERSION, a.export, on_export(con, a.export, push=not a.no_push, at=t)))
        return 0
    day = a.day or t.date().isoformat()
    chk = check(con, day)
    pushes = con.execute("SELECT COUNT(*) FROM evening_check_push WHERE day=?", (day,)).fetchone()[0] if _has(con, "evening_check_push") else 0
    if chk is None:
        print("EVENING %s %s: no consultation report of the day; pushes %d" % (VERSION, day, pushes))
    else:
        _rf = chk.get("refunds") or []                    # S1001: counts only
        print("EVENING %s %s: export %s (%s) taken %s; missing %d; shapes %d; refunds %d (radd %d)%s; pushes %d" % (
            VERSION, day, chk["export_at"], chk["road"], chk["taken_at"], len(chk["rows"]), len(chk.get("shapes") or []),
            len(_rf), sum(1 for x in _rf if x["docterz"] == "todo"),
            (" -- " + chk["err"]) if chk["err"] else "", pushes))
    return 0


# ---------------------------------------------------------------------------------------------------------------- S1181
# S1181_FOLLOWUP_LOG_NUDGE (the parent, S645, 07-Dec-2026, kit taken at v3586). THE OWNER 22:30-22:44 IST: reception exported only the
# consultation report one evening and nobody was told but him at 21:45 -- "if followup logs aren't exported ... it should also be
# flagged"; "seconds later, not 10 minutes"; "send 2 messages, one with 1st report, asking for 2nd export, and then the final
# confirmation and prompt to close the reception pc".
#   MESSAGE 1 -- the moment an evening consultation report of today is on the server (a new one, or an evening re-export with the
#     same bytes) and the follow-up log of today is not: "Consultation report aa gayi ✓ / Ab Follow-up log export kijiye". When the
#     parchi check's own push goes out at that moment and would say "PC band kar sakte hain", that push asks for the log instead --
#     one message, not two, and never "PC band" while the log is missing.
#   MESSAGE 2 -- once message 1 went and the follow-up log arrives: "✓ <day>: dono Docterz report aa gayi / Kuch nahi karna -- PC band
#     kar sakte hain" (after the closing; before it, "Kuch nahi karna"; while the parchi check still has work, it says so instead).
#   "The log is on the server" is docterz_missing_alert.read_day's own rule (a current follow-up log of the day reaching the next
#   call day, S507) -- the 21:45 alert and Aaj ka kaam read the same, nothing re-invented here.
#   Each message is CLAIMED in evening_fu_nudge before it is sent (once per day, a crash never sends twice), under the evening
#   check's own lock. Same people and road as the parchi check (EVCHK_TO; callback_clock.send). Pushes only from the live database.
#   Nothing on an off day, a not-sitting day, or before the evening window. EVCHK_FU=0 turns it off (the evening as it was).
#   Runs inside the every-minute sweep (19:00-22:59 Mon-Sat, straight after each Drive pickup) and right after each export's own
#   check (the reception PC's direct upload) -- so within the minute.
S1181_VERSION = "S1181 1"
S1181_DDL = """
CREATE TABLE IF NOT EXISTS evening_fu_nudge (
  day        TEXT PRIMARY KEY,
  asked_at   TEXT NOT NULL DEFAULT '',
  asked_sent TEXT NOT NULL DEFAULT '',
  done_at    TEXT NOT NULL DEFAULT '',
  done_sent  TEXT NOT NULL DEFAULT ''
);
"""
S1181_ASK_T = "Consultation report aa gayi ✓"
S1181_ASK_B = "Ab Follow-up log export kijiye — dono report ke baad PC band karein"


def s1181_on():
    return cfg("EVCHK_FU", "1").lower() not in ("0", "off", "no", "false")


def _s1181_ensure(con):
    con.executescript(S1181_DDL)


def _s1181_db_path(con):
    try:
        return con.execute("PRAGMA database_list").fetchone()[2] or ""
    except Exception:                                     # noqa: BLE001
        return ""


def _s1181_mal():
    if PORTAL_DIR not in sys.path:
        sys.path.insert(0, PORTAL_DIR)
    import docterz_missing_alert as M                     # noqa: PLC0415 -- its read_day is the one rule for 'the log came'
    return M


def s1181_state(con, day):
    """{'cons', 'fu', 'mark'} for `day` by docterz_missing_alert.read_day, or None when it cannot be read."""
    path = _s1181_db_path(con)
    if not path:
        return None
    try:
        st = _s1181_mal().read_day(path, dt.date.fromisoformat(day))
    except Exception:                                     # noqa: BLE001
        return None
    return {"cons": bool(st.get("cons")), "fu": bool(st.get("fu")), "mark": bool(st.get("cons_mark"))}


def s1181_evening_cons(con, day):
    """True when a consultation report of `day` reached the server in the evening window -- a new one or an evening re-export of the
    same bytes (status duplicate) -- and the day has a current consultation report."""
    if not _has(con, "docterz_export"):
        return False
    frm = evening_from(day).strftime("%H:%M")
    try:
        r = con.execute("SELECT 1 FROM docterz_export WHERE kind='consultation' AND business_date=? AND status IN ('current','duplicate') "
                        "AND drive_id NOT LIKE 'offday:%' AND substr(taken_at,1,10)=? AND substr(taken_at,12,5)>=? LIMIT 1",
                        (day, day, frm)).fetchone()
        c = con.execute("SELECT 1 FROM docterz_export WHERE kind='consultation' AND business_date=? AND status='current' LIMIT 1",
                        (day,)).fetchone()
    except sqlite3.Error:
        return False
    return bool(r) and bool(c)


def _s1181_row(con, day):
    if not _has(con, "evening_fu_nudge"):
        _s1181_ensure(con)
    r = con.execute("SELECT asked_at, asked_sent, done_at, done_sent FROM evening_fu_nudge WHERE day=?", (day,)).fetchone()
    if r is None:
        con.execute("INSERT OR IGNORE INTO evening_fu_nudge (day) VALUES (?)", (day,))
        con.commit()
        r = con.execute("SELECT asked_at, asked_sent, done_at, done_sent FROM evening_fu_nudge WHERE day=?", (day,)).fetchone()
    return r


def _s1181_claim(con, day, col, at):
    """Claim one message for the day: True only for the run that writes the stamp."""
    cur = con.execute("UPDATE evening_fu_nudge SET %s=? WHERE day=? AND %s=''" % (col, col), (_stamp(at), day))
    con.commit()
    return cur.rowcount == 1


def _s1181_note(con, day, col, text):
    con.execute("UPDATE evening_fu_nudge SET %s=? WHERE day=?" % col, (text[:200], day))
    con.commit()


def _s1181_push(con, title, body, day, push):
    who = [w.strip() for w in cfg("EVCHK_TO", TO_DEFAULT).split(",") if w.strip()]
    if not push:
        return "not pushed (asked not to)"
    if not _live(con):
        return "not pushed (not the live database)"
    if not who:
        return "not pushed (no login in EVCHK_TO)"
    res, why = _s1181_send_raw(who, title, body, "evening-fu-" + day)
    return ("sent %d, failed %d, ntfy %d" % tuple(res) + _nodev(res)) if res else ("not pushed (%s)" % why)


def _s1181_parchi_open(con, day):
    """The latest evening parchi-check outcome of the day is 'missing' (work still open)."""
    try:
        r = con.execute("SELECT outcome FROM evening_check_push WHERE day=? AND outcome IN ('missing','clean','cleared','quiet') "
                        "ORDER BY export_id DESC LIMIT 1", (day,)).fetchone()
    except sqlite3.Error:
        return False
    return bool(r) and r[0] == "missing"


def _s1181_off(con, day):
    """The day is on the clinic's off list (off_days.py's table)."""
    try:
        return bool(con.execute("SELECT 1 FROM clinic_off_day WHERE day=?", (day,)).fetchone())
    except sqlite3.Error:
        return False


def s1181_step(con, push=True, at=None):
    """One look at today: message 1 or message 2 when due. '' when nothing was done."""
    at = at or now_ist()
    day = at.date().isoformat()
    if not s1181_on() or not is_on():
        return ""
    if at.weekday() == 6 or at.time() < evening_from(day):    # never on a Sunday (no call day, no evening sweep)
        return ""
    if _s1181_off(con, day):
        return ""
    if not s1181_evening_cons(con, day):
        return ""
    st = s1181_state(con, day)
    if st is None:
        return "fu: the report state could not be read (docterz_missing_alert) -- nothing sent"
    if not st["cons"] or st["mark"]:
        return ""
    if not push or not _live(con):                        # a no-push look or a copy: say what is due, write nothing
        return "" if st["fu"] else ("fu: ask due, not pushed (%s)" % ("asked not to" if not push else "not the live database"))
    row = _s1181_row(con, day)
    if not st["fu"]:
        if row[0]:
            return ""
        if not _s1181_claim(con, day, "asked_at", at):
            return ""
        sent = _s1181_push(con, S1181_ASK_T, S1181_ASK_B, day, push)
        _s1181_note(con, day, "asked_sent", sent)
        return "fu-ask (%s)" % sent
    if not row[0] or row[2]:
        return ""
    if not _s1181_claim(con, day, "done_at", at):
        return ""
    title = "✓ %s: dono Docterz report aa gayi" % dm(day)
    if _s1181_parchi_open(con, day):
        body = "Follow-up log aa gaya ✓ — parchi ka kaam baaki, desk dekhein"
    elif at.time() >= closing(day):
        body = "Kuch nahi karna — PC band kar sakte hain"
    else:
        body = "Kuch nahi karna"
    sent = _s1181_push(con, title, body, day, push)
    _s1181_note(con, day, "done_sent", sent)
    return "fu-done (%s)" % sent


_s1181_send_raw = _send


def _s1181_rewrite(title, body):
    """The parchi check's all-clear / cleared body asking for the follow-up log instead of 'PC band' or 'Kuch nahi karna'; None when
    the body is not one of those (a list of slips, a refund's radd: sent as it is, message 1 goes separately)."""
    b = body or ""
    if str(title or "").startswith("Dopahar:"):
        return None                                       # the afternoon round asks nothing of the log
    if b.startswith("Kuch nahi karna"):
        return "Parchi theek — ab Follow-up log export kijiye"
    m = re.match(r"Dobara export (\S+) — kaam poora", b)
    if m:
        return "Dobara export %s — parchi poori, ab Follow-up log export kijiye" % m.group(1)
    if "PC band kar sakte hain" in b:
        return b.replace("PC band kar sakte hain", "ab Follow-up log export kijiye")
    return None


def _send(who, title, body, tag):                         # noqa: F811 -- S1181: never 'PC band' while the log is missing
    sent_once = None
    try:
        day = tag[len("evening-"):] if str(tag).startswith("evening-") and not str(tag).startswith("evening-fu-") else ""
        con = _S1181_CON.get("con")
        nb = _s1181_rewrite(title, body) if (day and con is not None and s1181_on()) else None
        if nb is not None:
            dd = dt.date.fromisoformat(day)
            st = s1181_state(con, day) if dd.weekday() != 6 and not _s1181_off(con, day) else None
            if st is not None and st["cons"] and not st["fu"] and not st["mark"]:
                body = nb                                 # set first: a busy database below still never sends 'PC band'
                _s1181_row(con, day)
                if _s1181_claim(con, day, "asked_at", now_ist()):
                    sent_once = _s1181_send_raw(who, title, nb, tag)
                    try:
                        _s1181_note(con, day, "asked_sent", ("parchi push: sent %d, failed %d, ntfy %d" % tuple(sent_once[0]) + _nodev(sent_once[0]))
                                    if sent_once[0] else ("parchi push: not pushed (%s)" % sent_once[1]))
                    except Exception:                     # noqa: BLE001 -- the note only; the push has gone
                        pass
                    return sent_once
    except Exception:                                     # noqa: BLE001 -- the parchi push always goes, once
        if sent_once is not None:
            return sent_once
    return _s1181_send_raw(who, title, body, tag)


_S1181_CON = {"con": None}
_s1181_on_export_raw = _on_export
_s1181_sweep_raw = sweep


def _on_export(con, export_id, push=True, at=None):       # noqa: F811 -- S1181: the parchi push knows the database
    _S1181_CON["con"] = con
    try:
        return _s1181_on_export_raw(con, export_id, push, at)
    finally:
        _S1181_CON["con"] = None


def _s1181_locked_step(con, push, at):
    lk = _day_lock(con)
    try:
        return s1181_step(con, push, at)
    except Exception as ex:                               # noqa: BLE001 -- one line, the evening check unharmed
        return "fu: %s" % str(ex)[:80]
    finally:
        try:
            fcntl.flock(lk, fcntl.LOCK_UN)
            lk.close()
        except Exception:                                 # noqa: BLE001
            pass


_s1181_on_export_pub = on_export


def on_export(con, export_id, push=True, at=None):        # noqa: F811 -- S1181: the follow-up log looked at straight after
    out = _s1181_on_export_pub(con, export_id, push, at)
    w = _s1181_locked_step(con, push, at)
    return out + ((" · " + w) if w else "")


def sweep(con, push=True, at=None):                       # noqa: F811 -- S1181: every minute at closing, after each Drive pickup
    w0 = _s1181_sweep_raw(con, push, at)
    w1 = _s1181_locked_step(con, push, at)
    return " · ".join(x for x in (w0, w1) if x)


if __name__ == "__main__":
    sys.exit(main())
