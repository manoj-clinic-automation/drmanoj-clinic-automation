#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""physio_book.py -- kit S552_PHYSIO_REGISTER (session 313, 14-Oct-2026, D646). Bhati's physio register.

THE OWNER, 13-Oct 14:16-14:42 IST and 14-Oct 04:32:
  "Physiotherapist also wants to log his home visits in the physiotherapy section. And this he will be doing himself."
  "He keeps the money with himself. And it should not count in the monthly income for the accountants and stay as a separate
   report for the physiotherapy part. The usual charge per visit is 500 rupees. And instead of paisa mila, payment received is
   a better word. And for the clinic physiotherapy he is doing, now we should be able to expand it similarly to patient-wise."
  "I would like the reception not to be involved in this bookkeeping. They simply take the payment and issue the slip and
   physiotherapist then does this Parchi entry and his Parchi entry are then matched with the totals which the reception daily
   posts. And any differences are flagged."

  /finance/physio/book                Bhati's page (unit 'physiobook', maker or checker), Roman Hinglish. Two tabs:
                                      Clinic -- one row per numbered physio slip (slip no, patient, Rs 250, Cash / UPI), the
                                      day's match against reception's counter-sheet figures (clinic_physio_day, READ ONLY),
                                      missing slip numbers named; Ghar -- home-visit patients, a tap per visit (Rs 500),
                                      "Payment received", Rok do / Phir shuru / Band karo.
  /finance/physio/book/home/<id>      one home patient (the same unit and roles).
  /finance/physio/book/report         the owner's report (checker), English: day-wise, patient-wise, month and year; the switch.

  Append-only money: a correction is a void (with its reason) plus a new row, never an UPDATE of an amount.
  Switched OFF for the maker until the owner opens it (setting physio_book.on); a checker always sees everything.
  NOTHING here writes clinic_physio_day, packs, the day revenue or the morning match: home-visit money is Bhati's own and lives
  only on these pages. Every write goes through the app's audit helper. Tables on first request, never at import (F-303).

S721 (06-Nov-2026, session 390) -- the owner, 08:11 IST: "bhati home visit backfill option required for october mth, reception
shd be able to do physiotherapy clinic slips entries also".
  * BACKFILL: on a home patient's page, "Purane visit ek saath": every day from the floor (01-Oct) to today as a tick box,
    the days already written shown as done; one amount; one press writes one visit per ticked day
    (POST /finance/physio/book/home/visits). A ticked day before the patient's start moves the start back to that day
    (audited), so his payments of those days can be written too. Never a second visit on a day already written.
  * RECEPTION: a maker NOT named in the setting physio_book.home_makers (default 'bhati') writes the CLINIC slips like
    Bhati; the Ghar (home visit) tab, every home route, voiding a home row and setting a home-only patient's clinic ID are
    not for it -- home-visit money is Bhati's own. The receptionists' maker rows (alisha, shivani, the shared 'reception'
    login) are unit_role rows the installer adds (seed_s721.py); the doctors are never limited.
  * The day's match card says "Register (slips)", no longer "Bhati (slips)": reception now writes slips too.
"""
import datetime as dt
import os
import re
from urllib.parse import quote

from flask import Blueprint, redirect, request

bp = Blueprint("physio_book", __name__)

APP_VERSION = "S721-PHYSIO-BOOK-1.2"     # S554: one floor date (setting physio_book.from, default 01-Oct-2026) for every rule
_db = None
_require = None
_audit = None
_unit = "physiobook"

ON_KEY = "physio_book.on"
CLINIC_RATE_KEY = "physio_book.clinic_rate_p"
HOME_RATE_KEY = "physio_book.home_rate_p"
CLINIC_RATE_P = 25000
HOME_RATE_P = 50000
FROM_KEY = "physio_book.from"    # S554 (14-Oct-2026, the owner: "i want him to backfill from 1st october"): the register's ONE
FROM_DEFAULT = "2026-10-01"      # floor date -- slips, visits, payments, the report's match and the duty all start here
PICK_BUTTONS = 7                 # the clinic tab: the newest seven days as buttons, every day from the floor in a list beside them
SEARCH_DAYS = 365                # Docterz patients seen in the last year
MAX_P = 10000000                 # Rs 1,00,000 for one typed figure
VOID_WHY = (("amount", "galat amount"), ("patient", "galat patient"), ("twice", "do baar entry"))
OFF_LINE = "Yeh page abhi band hai — Dr Manoj ke kehne par khulega."
HOME_MAKERS_KEY = "physio_book.home_makers"     # S721: the makers who keep home visits (comma list); every other maker
HOME_MAKERS_DEFAULT = "bhati"                   # writes clinic slips only -- reception, and anyone given the role later
BACKFILL_MAX = 62                               # S721: at most two months of ticks in one press

SCHEMA = """
CREATE TABLE IF NOT EXISTS physio_patient (
  id INTEGER PRIMARY KEY,
  clinic_id TEXT NOT NULL DEFAULT '',
  name TEXT NOT NULL,
  mobile TEXT NOT NULL DEFAULT '',
  created_by TEXT,
  created_at TEXT
);
CREATE TABLE IF NOT EXISTS physio_course (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('clinic','home')),
  rate_p INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','closed')),
  started TEXT,
  changed_at TEXT,
  changed_by TEXT
);
CREATE TABLE IF NOT EXISTS physio_session (
  id INTEGER PRIMARY KEY,
  course_id INTEGER NOT NULL,
  day TEXT NOT NULL,
  slip_no INTEGER,
  amount_p INTEGER NOT NULL,
  mode TEXT NOT NULL DEFAULT '' CHECK(mode IN ('','cash','upi')),
  by_whom TEXT,
  at TEXT,
  voided_at TEXT NOT NULL DEFAULT '',
  voided_by TEXT NOT NULL DEFAULT '',
  void_why TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS physio_payment (
  id INTEGER PRIMARY KEY,
  course_id INTEGER NOT NULL,
  day TEXT NOT NULL,
  amount_p INTEGER NOT NULL,
  mode TEXT NOT NULL CHECK(mode IN ('cash','upi')),
  by_whom TEXT,
  at TEXT,
  voided_at TEXT NOT NULL DEFAULT '',
  voided_by TEXT NOT NULL DEFAULT '',
  void_why TEXT NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_physio_session_slip ON physio_session(slip_no) WHERE slip_no IS NOT NULL AND voided_at='';
CREATE INDEX IF NOT EXISTS ix_physio_session_course ON physio_session(course_id);
CREATE INDEX IF NOT EXISTS ix_physio_session_day ON physio_session(day);
CREATE INDEX IF NOT EXISTS ix_physio_payment_course ON physio_payment(course_id);
CREATE INDEX IF NOT EXISTS ix_physio_course_patient ON physio_course(patient_id);
"""

_schema_done = False


def init(app, db_getter, require_fn, audit_fn=None, unit="physiobook"):
    """Mount only; touches no database (F-303)."""
    global _db, _require, _audit, _unit
    _db, _require, _audit, _unit = db_getter, require_fn, audit_fn, unit
    app.register_blueprint(bp)
    return bp


def _ensure(con):
    global _schema_done
    if _schema_done:
        return
    con.executescript(SCHEMA)
    con.commit()
    _schema_done = True


# ---------------------------------------------------------------- small helpers
def _now():
    """The box's clock is IST. PHYSIO_BOOK_NOW=<iso> pins it for the walk."""
    v = os.environ.get("PHYSIO_BOOK_NOW", "")
    if v:
        try:
            return dt.datetime.fromisoformat(v)
        except ValueError:
            pass
    return dt.datetime.now().replace(microsecond=0)


def _today():
    return _now().date()


def _stamp():
    return _now().strftime("%Y-%m-%d %H:%M:%S")


def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;"))


def _r(p):
    return "₹ {:,}".format(int(round((p or 0) / 100.0)))


def _iso_ok(d):
    try:
        return dt.date(int(d[:4]), int(d[5:7]), int(d[8:10])).isoformat() == d
    except (ValueError, IndexError, TypeError):
        return False


def _human(iso):
    return dt.date.fromisoformat(iso).strftime("%d-%b-%Y") if _iso_ok(iso or "") else (iso or "—")


def _short(iso):
    return dt.date.fromisoformat(iso).strftime("%a %d-%b") if _iso_ok(iso or "") else (iso or "—")


def _paise(v):
    """A rupee figure typed by a person: blank or a non-number is refused, never a quiet 0."""
    s = str(v or "").replace(",", "").replace("₹", "").strip()
    if not re.fullmatch(r"\d+(\.\d{1,2})?", s):
        return None
    p = int(round(float(s) * 100))
    return p if 0 < p <= MAX_P else None


def _mobile(v):
    d = re.sub(r"\D", "", str(v or ""))
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    if len(d) == 11 and d.startswith("0"):
        d = d[1:]
    return d if re.fullmatch(r"[6-9]\d{9}", d) else None


def _mask(m):
    m = str(m or "")
    return ("······" + m[-4:]) if len(m) >= 4 else ("—" if not m else "····")


def _setting(con, key, default=""):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return r[0] if r and r[0] not in (None, "") else default
    except Exception:                            # noqa: BLE001
        return default


def _int_setting(con, key, default):
    try:
        return int(_setting(con, key, str(default)))
    except (TypeError, ValueError):
        return default


def is_on(con):
    return str(_setting(con, ON_KEY, "0")).strip() == "1"


def _audit_safe(con, table, row_id, action, before, after, who):
    """As clinic_money does: the app's own audit helper; a fault there never loses the write."""
    if not _audit:
        return
    try:
        _audit(con, table, row_id, action, before=before, after=after, who=who)
        con.commit()
    except Exception:                            # noqa: BLE001
        pass


def floor_day(con):
    """S554: the register's floor -- the setting physio_book.from when it is a date, else 01-Oct-2026."""
    v = str(_setting(con, FROM_KEY, FROM_DEFAULT) or "").strip()
    return v if _iso_ok(v) else FROM_DEFAULT


def _days_back(con, lo=None):
    """Every day from the floor (or a later `lo`, a course's start) up to today, newest first. Today is always there: a floor
    set in the future must never lock the day's own slips out."""
    t = _today()
    f = max(floor_day(con), lo if _iso_ok(lo or "") else "")
    n = (t - dt.date.fromisoformat(f)).days + 1
    return [(t - dt.timedelta(days=i)).isoformat() for i in range(max(n, 1))]


def _day_ok(con, d, lo=None):
    return _iso_ok(d or "") and d in _days_back(con, lo)


def _clinic_only(con, u, roles):
    """S721: a maker NOT named in physio_book.home_makers (default: bhati) writes clinic slips only -- the home visits and
    their money are Bhati's. A checker is never limited."""
    if "checker" in roles:
        return False
    names = set(x.strip().lower() for x in str(_setting(con, HOME_MAKERS_KEY, HOME_MAKERS_DEFAULT) or "").split(",") if x.strip())
    return str((u or {}).get("user") or "").strip().lower() not in names


def _gate():
    """(user, roles, error_response). maker or checker of the unit; a maker only while the switch is on."""
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return None, set(), (_shell("Physio register", "<div class='card'><h2>Not permitted</h2><p>Yeh page physio register hai. "
                                    "Aapka login is par nahi hai. Galat lage to Dr Manoj se kahiye.</p></div>"), 403)
    return u, set(u.get("roles") or []), None


# ---------------------------------------------------------------- reading
def patient(con, pid):
    return con.execute("SELECT * FROM physio_patient WHERE id=?", (pid,)).fetchone()


def _course(con, cid):
    return con.execute("SELECT c.*, p.name, p.mobile, p.clinic_id FROM physio_course c JOIN physio_patient p ON p.id=c.patient_id "
                       "WHERE c.id=?", (cid,)).fetchone()


def next_slip(con):
    r = con.execute("SELECT MAX(slip_no) FROM physio_session WHERE slip_no IS NOT NULL AND voided_at=''").fetchone()
    return (r[0] or 0) + 1


def s1428_start(con, day):
    """S1428 (the owner, 16-Dec-2026 20:31: "next number auto-filled as we get in our slips desk"). The slip number the day's sheet
    starts from, and the last one written: (next, last) -- or (None, last) when a day in between still waits for its slips, since then
    only the book knows (F-1925: never guessed). Read from the day's own slips, else from the last day before it that has any; a number
    far from that day's others (a typing slip, the end of the old book) is left out: the biggest group counts, the newest on a tie."""
    d = con.execute("SELECT MAX(s.day) FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' "
                    "AND s.day<=? AND s.voided_at='' AND s.slip_no IS NOT NULL", (day,)).fetchone()[0]
    if not d:
        return None, None
    rows = list(con.execute("SELECT s.slip_no, s.id FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' "
                            "AND s.day=? AND s.voided_at='' AND s.slip_no IS NOT NULL ORDER BY s.slip_no", (d,)))
    runs = []
    for n, i in rows:
        if runs and n - runs[-1][-1][0] <= S1428_NEAR:
            runs[-1].append((n, i))
        else:
            runs.append([(n, i)])
    last = max(runs, key=lambda g: (len(g), max(i for _n, i in g)))[-1][0]
    x = dt.date.fromisoformat(d) + dt.timedelta(days=1)
    while x.isoformat() < day:
        r = s1066_rec(con, x.isoformat())
        if (r["cash"] + r["upi"] > 0) if r else s1066_clinic_open(con, x.isoformat()):
            return None, last
        x += dt.timedelta(days=1)
    return last + 1, last


S1428_NEAR = 40                                  # numbers of one book on one day are never further apart than this


def s1428_numbers(con, start, k):
    """k free numbers from start on: one already written on any day is stepped over."""
    out, n = [], start
    while len(out) < k:
        if not slip_owner(con, n):
            out.append(n)
        n += 1
    return out


def slip_owner(con, n):
    return con.execute("SELECT s.day, p.name, p.clinic_id FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                       "JOIN physio_patient p ON p.id=c.patient_id WHERE s.slip_no=? AND s.voided_at=''", (n,)).fetchone()


def search(con, q):
    """[(key, name, clinic_id, hint)] -- the register's own patients first, then Docterz's of the last year."""
    q = (q or "").strip()
    if len(q) < 2:
        return []
    like = "%" + q.replace("%", "").replace("_", "") + "%"
    out, have = [], set()
    for r in con.execute("SELECT id, name, clinic_id FROM physio_patient WHERE name LIKE ? OR clinic_id LIKE ? OR mobile LIKE ? "
                         "ORDER BY id DESC LIMIT 15", (like, like, like)):
        out.append(("p%d" % r["id"], r["name"], r["clinic_id"], "register"))
        if r["clinic_id"]:
            have.add(r["clinic_id"])
    try:
        since = (_today() - dt.timedelta(days=SEARCH_DAYS)).isoformat()
        for r in con.execute("SELECT clinic_id, patient, MAX(business_date) AS d FROM clinic_day_line WHERE business_date>=? "
                             "AND clinic_id<>'' AND (clinic_id LIKE ? OR patient LIKE ?) GROUP BY clinic_id ORDER BY d DESC LIMIT 20",
                             (since, like, like)):
            if r["clinic_id"] not in have:
                out.append(("c" + r["clinic_id"], r["patient"] or "?", r["clinic_id"], "Docterz %s" % _human(r["d"])))
    except Exception:                            # noqa: BLE001 -- no Docterz lines on this box: the register only
        pass
    return out[:25]


def pick_label(con, key):
    """(name, clinic_id) for a pick key, or None."""
    if not key:
        return None
    if key[0] == "p" and key[1:].isdigit():
        r = patient(con, int(key[1:]))
        return (r["name"], r["clinic_id"]) if r else None
    if key[0] == "c" and len(key) > 1:
        r = con.execute("SELECT patient FROM clinic_day_line WHERE clinic_id=? ORDER BY business_date DESC LIMIT 1", (key[1:],)).fetchone()
        p = con.execute("SELECT name FROM physio_patient WHERE clinic_id=? ORDER BY id LIMIT 1", (key[1:],)).fetchone()
        if p:
            return p["name"], key[1:]
        return (r["patient"], key[1:]) if r else None
    return None


def day_clinic(con, d):
    return list(con.execute("SELECT s.*, p.name, p.clinic_id, p.mobile FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                            "JOIN physio_patient p ON p.id=c.patient_id WHERE c.kind='clinic' AND s.day=? "
                            "ORDER BY (s.voided_at<>''), s.slip_no, s.id", (d,)))


def day_match(con, d):
    """Bhati's cash and UPI for the day beside reception's (clinic_physio_day, read only)."""
    b = {"cash": 0, "upi": 0}
    n = 0
    for r in con.execute("SELECT s.mode, s.amount_p FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                         "WHERE c.kind='clinic' AND s.day=? AND s.voided_at=''", (d,)):
        n += 1
        if r["mode"] in b:
            b[r["mode"]] += r["amount_p"]
    rec = None
    try:
        rec = con.execute("SELECT cash_p, upi_p FROM clinic_physio_day WHERE business_date=?", (d,)).fetchone()
    except Exception:                            # noqa: BLE001
        rec = None
    m = dict(day=d, n=n, b_cash=b["cash"], b_upi=b["upi"], has_r=rec is not None,
             r_cash=(rec["cash_p"] or 0) if rec else 0, r_upi=(rec["upi_p"] or 0) if rec else 0)
    m["agree"] = m["has_r"] and m["b_cash"] == m["r_cash"] and m["b_upi"] == m["r_upi"]
    m["differs"] = m["has_r"] and not m["agree"]
    return m


def first_clinic_day(con):
    r = con.execute("SELECT MIN(s.day) FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                    "WHERE c.kind='clinic' AND s.voided_at=''").fetchone()
    return r[0] if r else None


def differ_days(con, first, last):
    """Days from the register's floor (S554: physio_book.from) up to today, where reception and Bhati differ."""
    floor = floor_day(con)
    lo, hi = max(first, floor), min(last, _today().isoformat())
    if lo > hi:
        return []
    days = set()
    for r in con.execute("SELECT DISTINCT business_date FROM clinic_physio_day WHERE business_date BETWEEN ? AND ?", (lo, hi)):
        days.add(r[0])
    out = []
    for d in sorted(days):
        m = day_match(con, d)
        if m["differs"]:
            out.append(m)
    return out


def missing_slips(con, d):
    """Slip numbers not entered: between the day's lowest and highest, and between the previous entered day's highest and
    this day's lowest. A number entered on any day (live) is never named."""
    nums = sorted(r[0] for r in con.execute("SELECT s.slip_no FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                                            "WHERE c.kind='clinic' AND s.day=? AND s.voided_at='' AND s.slip_no IS NOT NULL", (d,)))
    if not nums:
        return [], []
    live = set(nums)

    def taken(n):
        return n in live or con.execute("SELECT 1 FROM physio_session WHERE slip_no=? AND voided_at=''", (n,)).fetchone() is not None

    inside = [n for n in range(nums[0] + 1, nums[-1]) if n not in live and not taken(n)][:60]
    before = []
    pr = con.execute("SELECT MAX(s.day) FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' "
                     "AND s.day<? AND s.voided_at='' AND s.slip_no IS NOT NULL", (d,)).fetchone()
    if pr and pr[0]:
        pm = con.execute("SELECT MAX(s.slip_no) FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' "
                         "AND s.day=? AND s.voided_at=''", (pr[0],)).fetchone()[0]
        if pm is not None and pm + 1 < nums[0]:
            span = range(pm + 1, nums[0])
            if len(span) <= 200:
                before = [n for n in span if not taken(n)]
            else:
                before = ["%d … %d" % (pm + 1, nums[0] - 1)]
    return inside, before


def course_sums(con, cid, first=None, last=None):
    w, a = "", [cid]
    if first:
        w, a = " AND day BETWEEN ? AND ?", [cid, first, last]
    v = con.execute("SELECT COUNT(*), COALESCE(SUM(amount_p),0), MAX(day) FROM physio_session WHERE course_id=? AND voided_at=''" + w, a).fetchone()
    p = con.execute("SELECT COALESCE(SUM(amount_p),0) FROM physio_payment WHERE course_id=? AND voided_at=''" + w, a).fetchone()
    return dict(visits=v[0], charged=v[1], last=v[2], received=p[0], due=v[1] - p[0])


def home_courses(con):
    return list(con.execute("SELECT c.*, p.name, p.mobile, p.clinic_id FROM physio_course c JOIN physio_patient p ON p.id=c.patient_id "
                            "WHERE c.kind='home' ORDER BY p.name COLLATE NOCASE, c.id"))


# ---------------------------------------------------------------- writing helpers
def _new_patient(con, name, mobile, clinic_id, who):
    cur = con.execute("INSERT INTO physio_patient (clinic_id, name, mobile, created_by, created_at) VALUES (?,?,?,?,?)",
                      (clinic_id or "", name, mobile or "", who, _stamp()))
    pid = cur.lastrowid
    _audit_safe(con, "physio_patient", pid, "insert", None, dict(clinic_id=clinic_id or "", name=name, mobile=_mask(mobile)), who)
    return pid


def _patient_from_form(con, f, who):
    """(patient_id, error_key). A pick (p<id> / c<clinic id>) or a new name and mobile."""
    key = (f.get("pick") or "").strip()
    if key:
        if key[0] == "p" and key[1:].isdigit():
            r = patient(con, int(key[1:]))
            return (r["id"], None) if r else (None, "patient")
        if key[0] == "c" and len(key) > 1:
            cid = key[1:]
            r = con.execute("SELECT id FROM physio_patient WHERE clinic_id=? ORDER BY id LIMIT 1", (cid,)).fetchone()
            if r:
                return r["id"], None
            d = con.execute("SELECT patient FROM clinic_day_line WHERE clinic_id=? ORDER BY business_date DESC LIMIT 1", (cid,)).fetchone()
            if not d:
                return None, "patient"
            return _new_patient(con, (d["patient"] or "?").strip(), "", cid, who), None
        return None, "patient"
    name = re.sub(r"\s+", " ", (f.get("name") or "")).strip()[:80]
    if len(name) < 2:
        return None, "patient"
    mob = _mobile(f.get("mobile"))
    if not mob:
        return None, "mobile"
    return _new_patient(con, name, mob, "", who), None


def _course_for(con, pid, kind, rate_p, who):
    r = con.execute("SELECT id FROM physio_course WHERE patient_id=? AND kind=? ORDER BY (status='closed'), id DESC LIMIT 1",
                    (pid, kind)).fetchone()
    if r:
        return r["id"]
    cur = con.execute("INSERT INTO physio_course (patient_id, kind, rate_p, status, started, changed_at, changed_by) VALUES (?,?,?,?,?,?,?)",
                      (pid, kind, rate_p, "active", _today().isoformat(), _stamp(), who))
    _audit_safe(con, "physio_course", cur.lastrowid, "insert", None, dict(patient_id=pid, kind=kind, rate_p=rate_p), who)
    return cur.lastrowid


def _back(path, **kw):
    q = "&".join("%s=%s" % (k, quote(str(v), safe="")) for k, v in kw.items() if v not in (None, ""))
    return redirect(path + ("?" + q if q else ""))


# ---------------------------------------------------------------- Bhati's page
MSG = {"saved": "✓ Slip likh di gayi", "voided": "✓ Entry hata di gayi", "visit": "✓ Visit likh diya", "paid": "✓ Payment received likh diya",
       "status": "✓ Badal diya", "newhome": "✓ Ghar ka patient jud gaya", "cid": "✓ Clinic ID jud gayi"}
ERR = {"slipno": "Slip number sahi likhiye (sirf ank).", "patient": "Patient chuniye, ya naya naam likhiye.",
       "mobile": "Mobile number 10 ank ka likhiye.", "amount": "Amount sahi likhiye.", "day": "Tareekh {floor} se aaj tak mein se ho.",
       "start": "Tareekh is patient ke shuru hone ki tareekh se pehle ki nahi ho sakti.",
       "pday": "Tareekh sahi likhiye (aage ki nahi).", "mode": "Cash ya UPI dabaiye.", "why": "Hatane ki wajah chuniye.",
       "off": OFF_LINE, "exists": "Is patient ka ghar ka hisaab pehle se hai — neeche list mein dekhiye.",
       "cidtaken": "Yeh Clinic ID kisi aur patient par lagi hai.", "cidset": "Clinic ID pehle se lagi hai, badli nahi ja sakti.",
       "cidbad": "Clinic ID sahi likhiye.", "gone": "Yeh entry nahi mili (shayad pehle hi hat chuki hai).", "notactive": "Pehle 'Phir shuru' dabaiye.",
       "clinic_only": "Ghar ke visit Bhati ji hi likhte hain. Aap Clinic ki slips likhiye.",
       "noday": "Kam se kam ek din par tick lagaiye.", "toomany": "Ek baar mein %d din tak." % BACKFILL_MAX}
MSG["visits"] = "✓ {n} visit likh diye"


@bp.route("/finance/physio/book")
def book_page():
    u, roles, err = _gate()
    if err:
        return err
    con = _db()
    _ensure(con)
    checker = "checker" in roles
    if not is_on(con) and not checker:
        return _shell("Physio register", "<div class='card'><h2>Physio register</h2><p class='big'>%s</p></div>" % OFF_LINE)
    a = request.args
    co = _clinic_only(con, u, roles)
    tab = "home" if a.get("tab") == "home" and not co else "clinic"
    head = _head(con, tab, checker, a, co)
    body = _home_tab(con, a) if tab == "home" else _clinic_tab(con, a)
    return _shell("Physio register", head + body)


def _head(con, tab, checker, a, clinic_only=False):
    note = ""
    if checker and not is_on(con):
        note = ("<div class='bad'>Preview — this page is still closed for Bhati. Open it from "
                "<a href='/finance/physio/book/report'>the report</a>.</div>")
    msg = MSG.get(a.get("msg") or "", "").replace("{n}", _esc((a.get("n") or "")[:4]))
    e = a.get("err") or ""
    etext = ERR.get(e, "").replace("{floor}", _human(floor_day(con)))
    if e == "dup":
        n = a.get("n") or ""
        o = slip_owner(con, int(n)) if n.isdigit() else None
        etext = ("Slip %s pehle hi likhi hai — %s, %s." % (_esc(n), _human(o["day"]), _esc(o["name"]))) if o else "Yeh slip pehle hi likhi hai."
    flash = ("<div class='ok'>%s</div>" % msg if msg else "") + ("<div class='bad'>%s</div>" % etext if etext else "")
    tabs = ("<div class='tabs'><a class='tab%s' href='/finance/physio/book'>Clinic</a>"
            "%s%s</div>" % (
                " on" if tab == "clinic" else "",
                "" if clinic_only else "<a class='tab%s' href='/finance/physio/book?tab=home'>Ghar (Home visit)</a>" % (" on" if tab == "home" else ""),
                "<a class='tab' href='/finance/physio/book/report'>Report ›</a>" if checker else ""))
    return note + tabs + flash


def _pick_block(con, a, action_tab, day):
    """The search box, its results as taps, and the chosen patient."""
    q = (a.get("q") or "").strip()[:40]
    hid = "<input type='hidden' name='tab' value='%s'>" % action_tab + ("<input type='hidden' name='day' value='%s'>" % day if day else "")
    out = ["<form method='get' action='/finance/physio/book' class='row'>%s<input name='q' class='note' value='%s' "
           "placeholder='Clinic ID ya naam' autocomplete='off'><button type='submit' class='save'>Dhoondo</button></form>" % (hid, _esc(q))]
    if q:
        res = search(con, q)
        if not res:
            out.append("<p class='mut'>Koi nahi mila. Naya patient neeche likhiye.</p>")
        for key, name, cid, hint in res:
            out.append("<a class='pick' href='/finance/physio/book?tab=%s%s&pick=%s'><b>%s</b> %s <span class='mut'>%s</span></a>" % (
                action_tab, ("&day=" + day) if day else "", quote(key, safe=""), _esc(name), ("· " + _esc(cid)) if cid else "", _esc(hint)))
    return "".join(out)


def _day_bar(con, day):
    """S554: the newest PICK_BUTTONS days as buttons; when the floor is further back, every day from it in a list beside them."""
    days = _days_back(con)
    out = []
    for d in days[:PICK_BUTTONS]:
        out.append("<a class='dayb%s' href='/finance/physio/book?day=%s'>%s</a>" % (" on" if d == day else "", d, _short(d)))
    more = ""
    if len(days) > PICK_BUTTONS:
        opts = "".join("<option value='%s'%s>%s</option>" % (d, " selected" if d == day else "", _short(d)) for d in days)
        more = ("<form method='get' action='/finance/physio/book' class='row dayp'><select name='day' class='note'>%s</select>"
                "<button type='submit' class='save'>Yeh din kholo</button></form>" % opts)
    return "<div class='days'>%s</div>%s" % ("".join(out), more)


def _clinic_tab(con, a):
    day = a.get("day") or _today().isoformat()
    if not _day_ok(con, day):
        day = _today().isoformat()
    rate = _int_setting(con, CLINIC_RATE_KEY, CLINIC_RATE_P)
    nxt = next_slip(con)
    out = [_day_bar(con, day)]
    key = (a.get("pick") or "").strip()
    lab = pick_label(con, key)
    common = ("<tr><th class='sec'>Slip number</th><td><input name='slip_no' class='amt' inputmode='numeric' value='%d'></td></tr>"
              "<tr><th class='sec'>Amount ₹</th><td><input name='amount' class='amt' inputmode='decimal' value='%s'></td></tr>" % (
                  nxt, "{:g}".format(rate / 100.0)))
    btns = ("<div class='two'><button type='submit' name='mode' value='cash' class='big cash'>Cash</button>"
            "<button type='submit' name='mode' value='upi' class='big upi'>UPI</button></div>")
    card = ["<div class='card'><h2>Slip likhiye — %s</h2>" % _human(day)]
    if lab:
        card.append("<form method='post' action='/finance/physio/book/slip' class='entry'><input type='hidden' name='day' value='%s'>"
                    "<input type='hidden' name='pick' value='%s'><table class='grid nums'><tbody>"
                    "<tr><th class='sec'>Patient</th><td><b>%s</b> %s <a href='/finance/physio/book?day=%s' class='mut'>badlo</a></td></tr>%s"
                    "</tbody></table>%s</form>" % (day, _esc(key), _esc(lab[0]), ("· " + _esc(lab[1])) if lab[1] else "", day, common, btns))
    else:
        card.append(_pick_block(con, a, "clinic", day))
        card.append("<details class='newp'><summary>Naya patient (naam, mobile)</summary><form method='post' action='/finance/physio/book/slip' "
                    "class='entry'><input type='hidden' name='day' value='%s'><table class='grid nums'><tbody>"
                    "<tr><th class='sec'>Naam</th><td><input name='name' class='note' maxlength='80'></td></tr>"
                    "<tr><th class='sec'>Mobile</th><td><input name='mobile' class='note' inputmode='tel' maxlength='14'></td></tr>%s"
                    "</tbody></table>%s</form></details>" % (day, common, btns))
    card.append("</div>")
    out.append("".join(card))
    # the day's slips
    rows = day_clinic(con, day)
    body = []
    for r in rows:
        if r["voided_at"]:
            body.append("<tr class='void'><td>%s</td><td>%s</td><td class='r'>%s</td><td>%s</td><td>hata di (%s)</td></tr>" % (
                r["slip_no"] or "—", _esc(r["name"]), _r(r["amount_p"]), (r["mode"] or "").upper(), _esc(dict(VOID_WHY).get(r["void_why"], r["void_why"]))))
        else:
            body.append("<tr><td><b>%s</b></td><td>%s%s</td><td class='r'>%s</td><td>%s</td><td>%s</td></tr>" % (
                r["slip_no"] or "—", _esc(r["name"]), (" <span class='mut'>%s</span>" % _esc(r["clinic_id"])) if r["clinic_id"] else "",
                _r(r["amount_p"]), (r["mode"] or "").upper(), _void_form("session", r["id"], "/finance/physio/book?day=%s" % day)))
    out.append("<div class='card'><h2>Is din ki slips</h2>%s</div>" % (
        "<table class='grid'><thead><tr><th>Slip</th><th>Patient</th><th class='r'>Amount</th><th>Mode</th><th></th></tr></thead><tbody>%s</tbody></table>" % "".join(body)
        if body else "<p class='mut'>Abhi koi slip nahi.</p>"))
    out.append(_match_card(con, day))
    return "".join(out)


def _void_form(kind, rid, back):
    opts = "".join("<option value='%s'>%s</option>" % (k, w) for k, w in VOID_WHY)
    return ("<details class='vd'><summary>Galat entry hatao</summary><form method='post' action='/finance/physio/book/void'>"
            "<input type='hidden' name='kind' value='%s'><input type='hidden' name='id' value='%d'><input type='hidden' name='back' value='%s'>"
            "<select name='why' class='note'><option value=''>— wajah —</option>%s</select>"
            "<button type='submit' class='clear'>Hatao</button></form></details>" % (kind, rid, _esc(back), opts))


def _match_card(con, day):
    m = day_match(con, day)
    lines = ["<table class='grid'><thead><tr><th></th><th class='r'>Cash</th><th class='r'>UPI</th></tr></thead><tbody>"
             "<tr><th class='sec'>Register (slips)</th><td class='r'>%s</td><td class='r'>%s</td></tr>" % (_r(m["b_cash"]), _r(m["b_upi"]))]
    if m["has_r"]:
        lines.append("<tr><th class='sec'>Reception</th><td class='r'>%s</td><td class='r'>%s</td></tr>" % (_r(m["r_cash"]), _r(m["r_upi"])))
    lines.append("</tbody></table>")
    if not m["has_r"]:
        verdict = "<p class='verdict wait'>Reception ne abhi nahi likha</p>"
    elif m["agree"]:
        verdict = "<p class='verdict good'>✓ Reception se mil gaya</p>"
    else:
        verdict = "<p class='verdict badv'>Farq: Cash %s · UPI %s</p>" % (_r(abs(m["b_cash"] - m["r_cash"])), _r(abs(m["b_upi"] - m["r_upi"])))
    inside, before = missing_slips(con, day)
    miss = ""
    if inside or before:
        parts = []
        if inside:
            parts.append("is din ke beech: %s" % ", ".join(str(n) for n in inside))
        if before:
            parts.append("pichhle din ke baad: %s" % ", ".join(str(n) for n in before))
        miss = "<p class='bad'>Slip number chhoot gaye — %s</p>" % "; ".join(parts)
    lo = floor_day(con)
    other = [x for x in differ_days(con, lo, _today().isoformat()) if x["day"] != day]
    od = ("<p class='mut'>Farq wale aur din: %s</p>" % ", ".join("<a href='/finance/physio/book?day=%s'>%s</a>" % (x["day"], _short(x["day"])) for x in other)) if other else ""
    return "<div class='card'><h2>Milaan — %s</h2>%s%s%s%s</div>" % (_human(day), "".join(lines), verdict, miss, od)


def _home_tab(con, a):
    rate = _int_setting(con, HOME_RATE_KEY, HOME_RATE_P)
    out = []
    key = (a.get("pick") or "").strip()
    lab = pick_label(con, key)
    rt = ("<tr><th class='sec'>Ek visit ₹</th><td><input name='rate' class='amt' inputmode='decimal' value='%s'></td></tr>" % "{:g}".format(rate / 100.0)
          + "<tr><th class='sec'>Shuru kab hua</th><td><input type='date' name='started' class='note' value='%s' min='%s' max='%s'></td></tr>" % (
              _today().isoformat(), floor_day(con), _today().isoformat()))
    card = ["<details class='card'%s><summary><b>+ Naya ghar patient</b></summary>" % (" open" if (key or a.get("q")) else "")]
    if lab:
        card.append("<form method='post' action='/finance/physio/book/home/new' class='entry'><input type='hidden' name='pick' value='%s'>"
                    "<table class='grid nums'><tbody><tr><th class='sec'>Patient</th><td><b>%s</b> %s</td></tr>"
                    "<tr><th class='sec'>Mobile</th><td><input name='mobile' class='note' inputmode='tel' maxlength='14' placeholder='agar register mein nahi'></td></tr>%s"
                    "</tbody></table><button type='submit' class='save'>Shuru karo</button></form>" % (
                        _esc(key), _esc(lab[0]), ("· " + _esc(lab[1])) if lab[1] else "", rt))
    else:
        card.append(_pick_block(con, a, "home", ""))
        card.append("<form method='post' action='/finance/physio/book/home/new' class='entry'><table class='grid nums'><tbody>"
                    "<tr><th class='sec'>Naam</th><td><input name='name' class='note' maxlength='80'></td></tr>"
                    "<tr><th class='sec'>Mobile</th><td><input name='mobile' class='note' inputmode='tel' maxlength='14'></td></tr>%s"
                    "</tbody></table><button type='submit' class='save'>Naya patient jodo</button></form>" % rt)
    card.append("</details>")
    out.append("".join(card))
    run, closed = [], []
    for c in home_courses(con):
        s = course_sums(con, c["id"])
        row = ("<tr><td><a href='/finance/physio/book/home/%d'><b>%s</b></a>%s<br><a href='tel:%s' class='mut'>%s</a></td><td>%s</td>"
               "<td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'><b>%s</b></td></tr>" % (
                   c["id"], _esc(c["name"]), " <span class='pill'>ruka</span>" if c["status"] == "paused" else "", _esc(c["mobile"]), _esc(c["mobile"] or "—"),
                   _short(s["last"]) if s["last"] else "—", s["visits"], _r(s["charged"]), _r(s["received"]), _r(s["due"])))
        (closed if c["status"] == "closed" else run).append(row)
    hd = ("<thead><tr><th>Patient</th><th>Aakhri visit</th><th class='r'>Visits</th><th class='r'>Charge</th><th class='r'>Mila</th>"
          "<th class='r'>Baaki</th></tr></thead>")
    out.append("<div class='card'><h2>Ghar ke patient</h2>%s</div>" % (
        "<table class='grid'>%s<tbody>%s</tbody></table>" % (hd, "".join(run)) if run else "<p class='mut'>Abhi koi nahi.</p>"))
    if closed:
        out.append("<details class='card'><summary>Band (%d)</summary><table class='grid'>%s<tbody>%s</tbody></table></details>" % (len(closed), hd, "".join(closed)))
    return "".join(out)


@bp.route("/finance/physio/book/home/<int:cid>")
def home_patient(cid):
    u, roles, err = _gate()
    if err:
        return err
    con = _db()
    _ensure(con)
    checker = "checker" in roles
    if not is_on(con) and not checker:
        return _shell("Physio register", "<div class='card'><h2>Physio register</h2><p class='big'>%s</p></div>" % OFF_LINE)
    if _clinic_only(con, u, roles):
        return _back("/finance/physio/book", err="clinic_only")
    c = _course(con, cid)
    if not c or c["kind"] != "home":
        return _back("/finance/physio/book", tab="home", err="gone")
    head = _head(con, "home", checker, request.args)
    s = course_sums(con, cid)
    back = "/finance/physio/book/home/%d" % cid
    out = [head, "<div class='card'><h2>%s</h2><p><a href='tel:%s' class='big'>%s</a></p>" % (_esc(c["name"]), _esc(c["mobile"]), _esc(c["mobile"] or "—"))]
    if c["clinic_id"]:
        out.append("<p>Clinic ID: <b>%s</b></p>" % _esc(c["clinic_id"]))
    else:
        out.append("<form method='post' action='/finance/physio/book/patient/cid' class='row'><input type='hidden' name='pid' value='%d'>"
                   "<input type='hidden' name='back' value='%s'><input name='clinic_id' class='note' placeholder='Clinic ID' maxlength='20'>"
                   "<button type='submit' class='save'>Clinic ID jodo</button></form>" % (c["patient_id"], back))
    st = {"active": "chal raha hai", "paused": "ruka hua", "closed": "band"}[c["status"]]
    out.append("<table class='grid'><tbody><tr><th class='sec'>Haal</th><td>%s</td></tr><tr><th class='sec'>Shuru</th><td>%s</td></tr><tr><th class='sec'>Ek visit</th><td class='r'>%s</td></tr>"
               "<tr><th class='sec'>Visits</th><td class='r'>%d</td></tr><tr><th class='sec'>Charge</th><td class='r'>%s</td></tr>"
               "<tr><th class='sec'>Payment received</th><td class='r'>%s</td></tr><tr><th class='sec'>Baaki</th><td class='r'><b>%s</b></td></tr>"
               "</tbody></table></div>" % (st, _human(c["started"]), _r(c["rate_p"]), s["visits"], _r(s["charged"]), _r(s["received"]), _r(s["due"])))
    days = "".join("<option value='%s'>%s</option>" % (d, _short(d)) for d in _days_back(con, c["started"]))
    if c["status"] == "active":
        out.append("<div class='card'><form method='post' action='/finance/physio/book/home/visit' class='entry'><input type='hidden' name='course' value='%d'>"
                   "<table class='grid nums'><tbody><tr><th class='sec'>Din</th><td><select name='day' class='note'>%s</select></td></tr>"
                   "<tr><th class='sec'>Amount ₹</th><td><input name='amount' class='amt' inputmode='decimal' value='%s'></td></tr></tbody></table>"
                   "<button type='submit' class='big cash'>Aaj visit hua ✓</button></form></div>" % (cid, days, "{:g}".format(c["rate_p"] / 100.0)))
        out.append(_backfill_card(con, c))
    out.append("<div class='card'><form method='post' action='/finance/physio/book/home/pay' class='entry'><input type='hidden' name='course' value='%d'>"
               "<table class='grid nums'><tbody><tr><th class='sec'>Amount ₹</th><td><input name='amount' class='amt' inputmode='decimal' value='%s'></td></tr>"
               "<tr><th class='sec'>Tareekh</th><td><input type='date' name='day' class='note' value='%s' min='%s' max='%s'></td></tr></tbody></table>"
               "<p><b>Payment received</b></p><div class='two'><button type='submit' name='mode' value='cash' class='big cash'>Cash</button>"
               "<button type='submit' name='mode' value='upi' class='big upi'>UPI</button></div></form></div>" % (
                   cid, ("{:g}".format(s["due"] / 100.0)) if s["due"] > 0 else "", _today().isoformat(), _days_back(con, c["started"])[-1], _today().isoformat()))
    sb = []
    if c["status"] == "active":
        sb.append(("paused", "Rok do"))
    if c["status"] in ("paused", "closed"):
        sb.append(("active", "Phir shuru"))
    if c["status"] != "closed":
        sb.append(("closed", "Band karo"))
    out.append("<div class='card'>%s</div>" % "".join(
        "<form method='post' action='/finance/physio/book/home/status' class='inline'><input type='hidden' name='course' value='%d'>"
        "<input type='hidden' name='status' value='%s'><button type='submit' class='%s'>%s</button></form>" % (
            cid, k, "clear" if k == "closed" else "save", w) for k, w in sb))
    hist = []
    for r in con.execute("SELECT 'session' AS k, id, day, amount_p, mode, voided_at, void_why FROM physio_session WHERE course_id=? "
                         "UNION ALL SELECT 'payment', id, day, amount_p, mode, voided_at, void_why FROM physio_payment WHERE course_id=? "
                         "ORDER BY day DESC, k, id DESC", (cid, cid)):
        what = "Visit" if r["k"] == "session" else "Payment received (%s)" % (r["mode"] or "").upper()
        if r["voided_at"]:
            hist.append("<tr class='void'><td>%s</td><td>%s</td><td class='r'>%s</td><td>hata di (%s)</td></tr>" % (
                _short(r["day"]), what, _r(r["amount_p"]), _esc(dict(VOID_WHY).get(r["void_why"], r["void_why"]))))
        else:
            hist.append("<tr><td>%s</td><td>%s</td><td class='r'>%s</td><td>%s</td></tr>" % (
                _short(r["day"]), what, _r(r["amount_p"]), _void_form(r["k"], r["id"], back)))
    out.append("<div class='card'><h2>Hisaab</h2>%s<p><a class='btn' href='/finance/physio/book?tab=home'>‹ Home visit</a></p></div>" % (
        "<table class='grid'><tbody>%s</tbody></table>" % "".join(hist) if hist else "<p class='mut'>Abhi kuch nahi.</p>"))
    return _shell("Physio register", "".join(out))


def _home_days(con, pid):
    """S721: every day this patient already has a home visit on -- across ALL his home courses, a closed one too."""
    return set(r[0] for r in con.execute(
        "SELECT DISTINCT s.day FROM physio_session s JOIN physio_course k ON k.id=s.course_id "
        "WHERE k.patient_id=? AND k.kind='home' AND s.voided_at=''", (pid,)))


def _backfill_card(con, c):
    """S721: every day from the floor to today as a tick box -- the days already written shown done, never ticked twice."""
    have = _home_days(con, c["patient_id"])
    groups, cur = [], None
    for d in _days_back(con):
        ym = d[:7]
        if ym != cur:
            groups.append((ym, []))
            cur = ym
        groups[-1][1].append(d)
    blocks = []
    for ym, ds in groups:
        cells = []
        for d in ds:
            if d in have:
                cells.append("<span class='bf done'>%s ✓</span>" % _short(d))
            else:
                cells.append("<label class='bf'><input type='checkbox' name='day' value='%s'> %s</label>" % (d, _short(d)))
        blocks.append("<p class='bfm'><b>%s</b></p><div class='bfg'>%s</div>" % (
            dt.date.fromisoformat(ym + "-01").strftime("%B %Y"), "".join(cells)))
    return ("<details class='card'><summary><b>Purane visit ek saath (backfill)</b> <span class='mut'>— %s se</span></summary>"
            "<form method='post' action='/finance/physio/book/home/visits' class='entry'><input type='hidden' name='course' value='%d'>"
            "<p class='mut'>Jin dinon visit hua, un par tick lagaiye. ✓ wale din pehle se likhe hain.</p>%s"
            "<table class='grid nums'><tbody><tr><th class='sec'>Ek visit ₹</th><td><input name='amount' class='amt' inputmode='decimal' value='%s'></td></tr>"
            "</tbody></table><button type='submit' class='big cash'>Tick kiye din likho ✓</button></form></details>" % (
                _human(floor_day(con)), c["id"], "".join(blocks), "{:g}".format(c["rate_p"] / 100.0)))


# ---------------------------------------------------------------- writes
def _write_gate(home=False):
    """(user, who, con, error_redirect) for a POST: maker while on, checker always. S721: home=True refuses a clinic-only login."""
    u, roles, err = _gate()
    if err:
        return None, "", None, err
    con = _db()
    _ensure(con)
    if not is_on(con) and "checker" not in roles:
        return None, "", None, _back("/finance/physio/book", err="off")
    if home and _clinic_only(con, u, roles):
        return None, "", None, _back("/finance/physio/book", err="clinic_only")
    return u, u.get("user", ""), con, None


@bp.route("/finance/physio/book/slip", methods=["POST"])
def post_slip():
    u, who, con, err = _write_gate()
    if err:
        return err
    f = request.form
    day = f.get("day") or ""
    keep = dict(day=day, pick=f.get("pick") or "")
    if not _day_ok(con, day):
        return _back("/finance/physio/book", err="day")
    n = (f.get("slip_no") or "").strip()
    if not n.isdigit() or not (0 < int(n) < 10 ** 9):
        return _back("/finance/physio/book", err="slipno", **keep)
    n = int(n)
    amt = _paise(f.get("amount"))
    if amt is None:
        return _back("/finance/physio/book", err="amount", **keep)
    mode = f.get("mode") or ""
    if mode not in ("cash", "upi"):
        return _back("/finance/physio/book", err="mode", **keep)
    if slip_owner(con, n):
        return _back("/finance/physio/book", err="dup", n=n, **keep)
    pid, e = _patient_from_form(con, f, who)
    if e:
        con.rollback()
        return _back("/finance/physio/book", err=e, **keep)
    cid = _course_for(con, pid, "clinic", _int_setting(con, CLINIC_RATE_KEY, CLINIC_RATE_P), who)
    try:
        cur = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at) VALUES (?,?,?,?,?,?,?)",
                          (cid, day, n, amt, mode, who, _stamp()))
    except Exception:                            # noqa: BLE001 -- the unique index: another tap took the slip first
        con.rollback()
        return _back("/finance/physio/book", err="dup", n=n, **keep)
    con.commit()
    _audit_safe(con, "physio_session", cur.lastrowid, "insert", None, dict(course_id=cid, day=day, slip_no=n, amount_p=amt, mode=mode), who)
    return _back("/finance/physio/book", day=day, msg="saved")


@bp.route("/finance/physio/book/void", methods=["POST"])
def post_void():
    u, who, con, err = _write_gate()
    if err:
        return err
    f = request.form
    back = f.get("back") or "/finance/physio/book"
    if not back.startswith("/finance/physio/book"):
        back = "/finance/physio/book"
    sep = "&" if "?" in back else "?"
    kind, rid, why = f.get("kind"), f.get("id") or "", f.get("why") or ""
    table = {"session": "physio_session", "payment": "physio_payment"}.get(kind)
    if not table or not rid.isdigit():
        return redirect(back + sep + "err=gone")
    if why not in dict(VOID_WHY):
        return redirect(back + sep + "err=why")
    r = con.execute("SELECT * FROM %s WHERE id=? AND voided_at=''" % table, (int(rid),)).fetchone()
    if not r:
        return redirect(back + sep + "err=gone")
    if _clinic_only(con, u, set(u.get("roles") or [])):           # S721: a clinic-only login voids clinic slips only
        k = con.execute("SELECT kind FROM physio_course WHERE id=?", (r["course_id"],)).fetchone()
        if table != "physio_session" or not k or k["kind"] != "clinic":
            return _back("/finance/physio/book", err="clinic_only")
    con.execute("UPDATE %s SET voided_at=?, voided_by=?, void_why=? WHERE id=? AND voided_at=''" % table, (_stamp(), who, why, int(rid)))
    con.commit()
    _audit_safe(con, table, int(rid), "void", dict(day=r["day"], amount_p=r["amount_p"]), dict(why=why), who)
    return redirect(back + sep + "msg=voided")


@bp.route("/finance/physio/book/home/new", methods=["POST"])
def post_home_new():
    u, who, con, err = _write_gate(home=True)
    if err:
        return err
    f = request.form
    rate = _paise(f.get("rate"))
    if rate is None:
        return _back("/finance/physio/book", tab="home", err="amount", pick=f.get("pick") or "")
    started = (f.get("started") or "").strip() or _today().isoformat()      # S554: may be back-dated to the floor
    if not _day_ok(con, started):
        return _back("/finance/physio/book", tab="home", err="day", pick=f.get("pick") or "")
    key = (f.get("pick") or "").strip()
    pid, e = _patient_from_form(con, f, who)
    mob = _mobile(f.get("mobile")) if key and not e else None
    if mob:                                      # a picked patient with no mobile yet: the one typed here is kept (never changed once set)
        p = patient(con, pid)
        if p and not p["mobile"]:
            con.execute("UPDATE physio_patient SET mobile=? WHERE id=? AND mobile=''", (mob, pid))
            _audit_safe(con, "physio_patient", pid, "mobile", None, dict(mobile=_mask(mob)), who)
    if e:
        con.rollback()
        return _back("/finance/physio/book", tab="home", err=e, pick=key)
    have = con.execute("SELECT id FROM physio_course WHERE patient_id=? AND kind='home' AND status<>'closed'", (pid,)).fetchone()
    if have:
        con.commit()
        return _back("/finance/physio/book/home/%d" % have["id"], err="exists")
    cur = con.execute("INSERT INTO physio_course (patient_id, kind, rate_p, status, started, changed_at, changed_by) VALUES (?,?,?,?,?,?,?)",
                      (pid, "home", rate, "active", started, _stamp(), who))
    con.commit()
    _audit_safe(con, "physio_course", cur.lastrowid, "insert", None, dict(patient_id=pid, kind="home", rate_p=rate, started=started), who)
    return _back("/finance/physio/book/home/%d" % cur.lastrowid, msg="newhome")


def _home_course(con, f):
    c = f.get("course") or ""
    if not c.isdigit():
        return None
    r = _course(con, int(c))
    return r if r and r["kind"] == "home" else None


@bp.route("/finance/physio/book/home/visit", methods=["POST"])
def post_home_visit():
    u, who, con, err = _write_gate(home=True)
    if err:
        return err
    f = request.form
    c = _home_course(con, f)
    if not c:
        return _back("/finance/physio/book", tab="home", err="gone")
    path = "/finance/physio/book/home/%d" % c["id"]
    if c["status"] != "active":
        return _back(path, err="notactive")
    day = f.get("day") or ""
    if not _day_ok(con, day):
        return _back(path, err="day")
    if not _day_ok(con, day, c["started"]):
        return _back(path, err="start")
    amt = _paise(f.get("amount"))
    if amt is None:
        return _back(path, err="amount")
    cur = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at) VALUES (?,?,NULL,?,'',?,?)",
                      (c["id"], day, amt, who, _stamp()))
    con.commit()
    _audit_safe(con, "physio_session", cur.lastrowid, "insert", None, dict(course_id=c["id"], day=day, amount_p=amt, home=1), who)
    return _back(path, msg="visit")


@bp.route("/finance/physio/book/home/visits", methods=["POST"])
def post_home_visits():
    """S721: the backfill -- one visit per ticked day, from the floor to today; a day already written is never written again."""
    u, who, con, err = _write_gate(home=True)
    if err:
        return err
    f = request.form
    c = _home_course(con, f)
    if not c:
        return _back("/finance/physio/book", tab="home", err="gone")
    path = "/finance/physio/book/home/%d" % c["id"]
    if c["status"] != "active":
        return _back(path, err="notactive")
    days = sorted(set(d for d in f.getlist("day") if d))
    if not days:
        return _back(path, err="noday")
    if len(days) > BACKFILL_MAX:
        return _back(path, err="toomany")
    if not all(_day_ok(con, d) for d in days):
        return _back(path, err="day")
    amt = _paise(f.get("amount"))
    if amt is None:
        return _back(path, err="amount")
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")                 # S721: two presses at once cannot both pass the 'already written' read
    have = _home_days(con, c["patient_id"])
    new = [d for d in days if d not in have]
    ids = []
    for d in new:
        cur = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at) VALUES (?,?,NULL,?,'',?,?)",
                          (c["id"], d, amt, who, _stamp()))
        ids.append((cur.lastrowid, d))
    moved = None
    if new and new[0] < (c["started"] or new[0]):
        con.execute("UPDATE physio_course SET started=?, changed_at=?, changed_by=? WHERE id=?", (new[0], _stamp(), who, c["id"]))
        moved = (c["started"], new[0])
    con.commit()
    for rid, d in ids:
        _audit_safe(con, "physio_session", rid, "insert", None, dict(course_id=c["id"], day=d, amount_p=amt, home=1, backfill=1), who)
    if moved:
        _audit_safe(con, "physio_course", c["id"], "started", dict(started=moved[0]), dict(started=moved[1]), who)
    return _back(path, msg="visits", n=len(new))


@bp.route("/finance/physio/book/home/pay", methods=["POST"])
def post_home_pay():
    u, who, con, err = _write_gate(home=True)
    if err:
        return err
    f = request.form
    c = _home_course(con, f)
    if not c:
        return _back("/finance/physio/book", tab="home", err="gone")
    path = "/finance/physio/book/home/%d" % c["id"]
    day = f.get("day") or ""
    if not _iso_ok(day) or day > _today().isoformat():
        return _back(path, err="pday")
    if not _day_ok(con, day):
        return _back(path, err="day")
    if not _day_ok(con, day, c["started"]):
        return _back(path, err="start")
    amt = _paise(f.get("amount"))
    if amt is None:
        return _back(path, err="amount")
    mode = f.get("mode") or ""
    if mode not in ("cash", "upi"):
        return _back(path, err="mode")
    cur = con.execute("INSERT INTO physio_payment (course_id, day, amount_p, mode, by_whom, at) VALUES (?,?,?,?,?,?)",
                      (c["id"], day, amt, mode, who, _stamp()))
    con.commit()
    _audit_safe(con, "physio_payment", cur.lastrowid, "insert", None, dict(course_id=c["id"], day=day, amount_p=amt, mode=mode), who)
    return _back(path, msg="paid")


@bp.route("/finance/physio/book/home/status", methods=["POST"])
def post_home_status():
    u, who, con, err = _write_gate(home=True)
    if err:
        return err
    f = request.form
    c = _home_course(con, f)
    if not c:
        return _back("/finance/physio/book", tab="home", err="gone")
    st = f.get("status") or ""
    path = "/finance/physio/book/home/%d" % c["id"]
    if st not in ("active", "paused", "closed") or st == c["status"]:
        return _back(path)
    con.execute("UPDATE physio_course SET status=?, changed_at=?, changed_by=? WHERE id=?", (st, _stamp(), who, c["id"]))
    con.commit()
    _audit_safe(con, "physio_course", c["id"], "status", dict(status=c["status"]), dict(status=st), who)
    return _back(path, msg="status")


@bp.route("/finance/physio/book/patient/cid", methods=["POST"])
def post_clinic_id():
    u, who, con, err = _write_gate()
    if err:
        return err
    f = request.form
    back = f.get("back") or "/finance/physio/book"
    if not back.startswith("/finance/physio/book"):
        back = "/finance/physio/book"
    sep = "&" if "?" in back else "?"
    pid = f.get("pid") or ""
    cid = re.sub(r"\s+", "", f.get("clinic_id") or "")[:20]
    p = patient(con, int(pid)) if pid.isdigit() else None
    if not p:
        return redirect(back + sep + "err=gone")
    if p["clinic_id"]:
        return redirect(back + sep + "err=cidset")
    if _clinic_only(con, u, set(u.get("roles") or [])) and not con.execute(
            "SELECT 1 FROM physio_course WHERE patient_id=? AND kind='clinic'", (p["id"],)).fetchone():
        return _back("/finance/physio/book", err="clinic_only")     # S721: a home-only patient is Bhati's
    if not re.fullmatch(r"[A-Za-z0-9/\-]{2,20}", cid):
        return redirect(back + sep + "err=cidbad")
    if con.execute("SELECT 1 FROM physio_patient WHERE clinic_id=? AND id<>?", (cid, p["id"])).fetchone():
        return redirect(back + sep + "err=cidtaken")
    con.execute("UPDATE physio_patient SET clinic_id=? WHERE id=? AND clinic_id=''", (cid, p["id"]))
    con.commit()
    _audit_safe(con, "physio_patient", p["id"], "clinic_id", None, dict(clinic_id=cid), who)
    return redirect(back + sep + "msg=cid")


# ---------------------------------------------------------------- the owner's report
def _month_bounds(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    first = dt.date(y, m, 1)
    last = dt.date(y + (m == 12), (m % 12) + 1, 1) - dt.timedelta(days=1)
    return first.isoformat(), last.isoformat()


def month_days(con, first, last):
    """Day-wise rows of the month (any day with a slip, a reception figure, a home visit or a home payment)."""
    days = set()
    for sql in ("SELECT DISTINCT s.day FROM physio_session s WHERE s.voided_at='' AND s.day BETWEEN ? AND ?",
                "SELECT DISTINCT day FROM physio_payment WHERE voided_at='' AND day BETWEEN ? AND ?",
                "SELECT DISTINCT business_date FROM clinic_physio_day WHERE business_date BETWEEN ? AND ?"):
        try:
            days.update(r[0] for r in con.execute(sql, (first, last)))
        except Exception:                        # noqa: BLE001
            pass
    floor = floor_day(con)
    out = []
    for d in sorted(days):
        m = day_match(con, d)
        h = con.execute("SELECT COUNT(*), COALESCE(SUM(s.amount_p),0) FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                        "WHERE c.kind='home' AND s.day=? AND s.voided_at=''", (d,)).fetchone()
        p = con.execute("SELECT COALESCE(SUM(amount_p),0) FROM physio_payment WHERE day=? AND voided_at=''", (d,)).fetchone()
        m.update(h_n=h[0], h_p=h[1], h_rec=p[0], before=(d < floor))
        out.append(m)
    return out


def patient_rows(con, kind, first, last):
    out = []
    for c in con.execute("SELECT c.*, p.name, p.mobile, p.clinic_id FROM physio_course c JOIN physio_patient p ON p.id=c.patient_id "
                         "WHERE c.kind=? ORDER BY p.name COLLATE NOCASE", (kind,)):
        mo = course_sums(con, c["id"], first, last)
        al = course_sums(con, c["id"])
        if kind == "clinic":
            if not mo["visits"]:
                continue
            rec = con.execute("SELECT COALESCE(SUM(amount_p),0) FROM physio_session WHERE course_id=? AND voided_at='' AND mode IN ('cash','upi') "
                              "AND day BETWEEN ? AND ?", (c["id"], first, last)).fetchone()[0]
            out.append(dict(name=c["name"], cid=c["clinic_id"], mobile=c["mobile"], status=c["status"], n=mo["visits"], charged=mo["charged"],
                            received=rec, due=mo["charged"] - rec, last=al["last"]))
        else:
            if not (mo["visits"] or mo["received"] or al["due"] or c["status"] != "closed"):
                continue
            out.append(dict(name=c["name"], cid=c["clinic_id"], mobile=c["mobile"], status=c["status"], n=mo["visits"], charged=mo["charged"],
                            received=mo["received"], due=al["due"], last=al["last"]))
    return out


@bp.route("/finance/physio/book/report")
def report_page():
    u, err = _require("checker", unit=_unit)
    if err:
        return _shell("Physio register — report", "<div class='card'><h2>Not permitted</h2><p>This report is for the doctors.</p></div>"), 403
    con = _db()
    _ensure(con)
    ym = request.args.get("m") or _today().strftime("%Y-%m")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ym):
        ym = _today().strftime("%Y-%m")
    first, last = _month_bounds(ym)
    on = is_on(con)
    out = []
    msg = {"on": "✓ The register is open for Bhati.", "off": "✓ The register is closed for Bhati."}.get(request.args.get("msg") or "")
    if msg:
        out.append("<div class='ok'>%s</div>" % msg)
    out.append("<div class='card'><h2>Physio register — %s</h2><p>For Bhati the register is <b>%s</b>. Days are matched from <b>%s</b>.</p>"
               "<form method='post' action='/finance/physio/book/switch' class='inline'><input type='hidden' name='on' value='%s'>"
               "<button type='submit' class='%s'>%s</button></form> <a class='btn' href='/finance/physio/book'>Bhati's page ›</a>"
               "<a class='btn' href='/finance/physio'>Reception's physiotherapy table ›</a></div>" % (
                   dt.date.fromisoformat(first).strftime("%B %Y"), "OPEN" if on else "CLOSED (only the doctors see it)", _human(floor_day(con)),
                   "0" if on else "1", "clear" if on else "save", "Close it" if on else "Open the register for Bhati"))
    y0 = int(ym[:4])
    t = _today()
    keys = []
    for i in range(0, 14):
        yy, mn = t.year, t.month - i
        while mn <= 0:
            mn += 12
            yy -= 1
        keys.append("%04d-%02d" % (yy, mn))
    if ym not in keys:
        keys.insert(0, ym)
    opts = ["<option value='%s'%s>%s</option>" % (k, " selected" if k == ym else "", dt.date(int(k[:4]), int(k[5:7]), 1).strftime("%B %Y"))
            for k in keys]
    out.append("<form method='get' class='row'><select name='m' class='note'>%s</select><button type='submit' class='save'>Show</button></form>" % "".join(opts))
    diffs = differ_days(con, first, last)
    if diffs:
        out.append("<div class='bad'><b>%d %s — reception and Bhati</b><ul>%s</ul></div>" % (
            len(diffs), "day differs" if len(diffs) == 1 else "days differ", "".join(
                "<li>%s: Bhati cash %s, UPI %s · reception cash %s, UPI %s</li>" % (
                    _human(m["day"]), _r(m["b_cash"]), _r(m["b_upi"]), _r(m["r_cash"]), _r(m["r_upi"])) for m in diffs)))
    rows = month_days(con, first, last)
    tot = dict(n=0, bc=0, bu=0, rc=0, ru=0, hn=0, hp=0, hr=0)
    body = []
    for m in rows:
        if m["before"] and not m["n"]:
            match = "<span class='mut'>before the register</span>"
        elif not m["has_r"]:
            match = "reception not written"
        elif m["agree"]:
            match = "✓"
        else:
            match = "<b class='badv'>cash %s · UPI %s</b>" % (_r(m["b_cash"] - m["r_cash"]), _r(m["b_upi"] - m["r_upi"]))
        body.append("<tr><td class='d'>%s</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%s</td>"
                    "<td>%s</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td></tr>" % (
                        _short(m["day"]), m["n"], _r(m["b_cash"]), _r(m["b_upi"]), _r(m["r_cash"]) if m["has_r"] else "—",
                        _r(m["r_upi"]) if m["has_r"] else "—", match, m["h_n"], _r(m["h_p"]), _r(m["h_rec"])))
        tot["n"] += m["n"]
        tot["bc"] += m["b_cash"]
        tot["bu"] += m["b_upi"]
        tot["rc"] += m["r_cash"]
        tot["ru"] += m["r_upi"]
        tot["hn"] += m["h_n"]
        tot["hp"] += m["h_p"]
        tot["hr"] += m["h_rec"]
    out.append("<div class='card'><h2>Day-wise</h2>%s</div>" % (
        "<table class='grid'><thead><tr><th>Day</th><th class='r'>Clinic sessions</th><th class='r'>Cash</th><th class='r'>UPI</th>"
        "<th class='r'>Reception cash</th><th class='r'>Reception UPI</th><th>Match</th><th class='r'>Home visits</th><th class='r'>Home charges</th>"
        "<th class='r'>Home received</th></tr></thead><tbody>%s</tbody><tfoot><tr><td>Month</td><td class='r'>%d</td><td class='r'>%s</td>"
        "<td class='r'>%s</td><td class='r'>%s</td><td class='r'>%s</td><td></td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td></tr></tfoot></table>" % (
            "".join(body), tot["n"], _r(tot["bc"]), _r(tot["bu"]), _r(tot["rc"]), _r(tot["ru"]), tot["hn"], _r(tot["hp"]), _r(tot["hr"]))
        if body else "<p class='mut'>Nothing this month.</p>"))
    for kind, title in (("clinic", "Patient-wise — clinic"), ("home", "Patient-wise — home visits (Bhati's own money; not in the accountants' income)")):
        pr = patient_rows(con, kind, first, last)
        b = "".join("<tr><td><b>%s</b>%s<br><span class='mut'>%s</span></td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td>"
                    "<td class='r'><b>%s</b></td><td>%s</td></tr>" % (
                        _esc(r["name"]), (" · " + _esc(r["cid"])) if r["cid"] else "", _esc(_mask(r["mobile"])) + (" · %s" % r["status"] if kind == "home" else ""),
                        r["n"], _r(r["charged"]), _r(r["received"]), _r(r["due"]), _human(r["last"]) if r["last"] else "—") for r in pr)
        out.append("<div class='card'><h2>%s</h2>%s</div>" % (title, (
            "<table class='grid'><thead><tr><th>Patient</th><th class='r'>Sessions (month)</th><th class='r'>Charged (month)</th>"
            "<th class='r'>Received (month)</th><th class='r'>Due (to date)</th><th>Last visit</th></tr></thead><tbody>%s</tbody></table>" % b)
            if pr else "<p class='mut'>None this month.</p>"))
    yr = []
    ty = [0] * 6
    for mn in range(1, 13):
        k = "%04d-%02d" % (y0, mn)
        f1, l1 = _month_bounds(k)
        c = con.execute("SELECT COUNT(*), COALESCE(SUM(CASE WHEN s.mode='cash' THEN s.amount_p END),0), COALESCE(SUM(CASE WHEN s.mode='upi' THEN s.amount_p END),0) "
                        "FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' AND s.voided_at='' AND s.day BETWEEN ? AND ?", (f1, l1)).fetchone()
        h = con.execute("SELECT COUNT(*), COALESCE(SUM(s.amount_p),0) FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                        "WHERE c.kind='home' AND s.voided_at='' AND s.day BETWEEN ? AND ?", (f1, l1)).fetchone()
        p = con.execute("SELECT COALESCE(SUM(amount_p),0) FROM physio_payment WHERE voided_at='' AND day BETWEEN ? AND ?", (f1, l1)).fetchone()
        vals = [c[0], c[1], c[2], h[0], h[1], p[0]]
        if any(vals):
            ty = [a + b for a, b in zip(ty, vals)]
            yr.append("<tr%s><td>%s</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td></tr>" % (
                " class='cur'" if k == ym else "", dt.date(y0, mn, 1).strftime("%B"), vals[0], _r(vals[1]), _r(vals[2]), vals[3], _r(vals[4]), _r(vals[5])))
    out.append("<div class='card'><h2>Month totals — %d</h2>%s</div>" % (y0, (
        "<table class='grid'><thead><tr><th>Month</th><th class='r'>Clinic sessions</th><th class='r'>Clinic cash</th><th class='r'>Clinic UPI</th>"
        "<th class='r'>Home visits</th><th class='r'>Home charges</th><th class='r'>Home received</th></tr></thead><tbody>%s</tbody>"
        "<tfoot><tr><td>Year</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td></tr></tfoot></table>" % (
            "".join(yr), ty[0], _r(ty[1]), _r(ty[2]), ty[3], _r(ty[4]), _r(ty[5]))) if yr else "<p class='mut'>Nothing this year yet.</p>"))
    out.append("<p class='mut'>Home visits are Bhati's own money: they appear only here and on his page — never in the accountants' pack, "
               "the day revenue or the morning match. Reception's figures are read from the physiotherapy table (the counter sheet); this "
               "register never writes them.</p>")
    return _shell("Physio register — report", "".join(out), lang="en")


@bp.route("/finance/physio/book/switch", methods=["POST"])
def post_switch():
    u, err = _require("checker", unit=_unit)
    if err:
        return err
    con = _db()
    _ensure(con)
    want = "1" if request.form.get("on") == "1" else "0"
    before = _setting(con, ON_KEY, "0")
    who = u.get("user", "")
    con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES (?,?,?)",
                (ON_KEY, want, "S552: 1 = Bhati's physio register open for him; 0 = only the doctors see it"))
    con.commit()
    _audit_safe(con, "setting", 0, "physio_book.on", dict(value=before), dict(value=want), who)
    return redirect("/finance/physio/book/report?msg=%s" % ("on" if want == "1" else "off"))


# ---------------------------------------------------------------- shell
def _shell(title, body, lang="hi"):
    """The counter sheet's large-type, high-contrast look (as clinic_money's)."""
    return """<!doctype html><html lang="%s"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5">
<title>%s</title><style>
:root{--ink:#14181c;--mut:#3c464e;--line:#8a9aa6;--accent:#14456e;--paper:#fffdf7;--bg:#dfe5e9;--entry:#fffbe6}
*{box-sizing:border-box}
body{margin:0;padding:14px;background:var(--bg);color:var(--ink);font:19px/1.6 "Segoe UI",system-ui,-apple-system,sans-serif}
h1{font-size:23px;margin:0 0 12px;color:var(--accent);font-weight:700}
h2{font-size:21px;margin:0 0 10px;color:var(--accent)}
.card{background:var(--paper);border:2px solid var(--line);border-radius:10px;padding:16px;margin:0 0 16px;overflow-x:auto}
details.card summary,details summary{cursor:pointer;font-size:19px;color:var(--accent);font-weight:600}
.mut{color:var(--mut);font-size:16px}.big{font-size:22px;font-weight:600}
table.grid{width:100%%;border-collapse:collapse;font-size:18px}
.grid th,.grid td{border:2px solid var(--line);padding:9px;vertical-align:top}
.grid thead th{background:#cfdae3;font-size:16px}
.r{text-align:right;white-space:nowrap}.d{white-space:nowrap;font-weight:600}
.sec{text-align:left;background:#eef2f5;font-size:17px;white-space:normal;width:34%%}
tfoot td{background:#dff0d8;font-weight:700}
tr.void td{color:#7a858d;text-decoration:line-through}tr.cur td{background:#eef4fb}
input.amt{width:100%%;min-height:54px;font-size:24px;padding:8px 12px;border:2px solid #5b6b76;border-radius:8px;text-align:right;background:var(--entry)}
.note{width:100%%;min-height:50px;padding:9px;border:2px solid #5b6b76;border-radius:8px;font-size:19px;background:var(--entry)}
select.note{background:#fff}
.row{display:flex;gap:8px;align-items:center;margin:0 0 10px}.row .note{flex:1}
button.save{background:var(--accent);color:#fff;border:0;border-radius:9px;padding:14px 22px;font-size:19px;font-weight:600;cursor:pointer;margin-top:6px}
button.clear{background:var(--paper);color:#8c2f2f;border:2px solid #8c2f2f;border-radius:9px;padding:11px 16px;font-size:17px;cursor:pointer;margin-top:6px}
.two{display:flex;gap:12px;margin-top:10px}
button.big{flex:1;min-height:70px;font-size:24px;font-weight:700;border:0;border-radius:12px;color:#fff;cursor:pointer;padding:10px 18px}
button.cash{background:#2c6e2f}button.upi{background:#5a3d8a}
.inline{display:inline-block;margin-right:10px}
a.btn{display:inline-block;border:2px solid var(--accent);color:var(--accent);border-radius:9px;padding:10px 14px;text-decoration:none;font-size:17px;margin:6px 8px 0 0;background:var(--paper)}
.tabs{display:flex;gap:8px;margin:0 0 14px;flex-wrap:wrap}
a.tab{flex:1;text-align:center;border:2px solid var(--accent);border-radius:10px;padding:12px;font-size:20px;font-weight:600;color:var(--accent);background:var(--paper);text-decoration:none}
a.tab.on{background:var(--accent);color:#fff}
.days{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 14px}
a.dayb{border:2px solid var(--line);border-radius:8px;padding:8px 10px;font-size:16px;color:var(--ink);background:var(--paper);text-decoration:none}
a.dayb.on{border-color:var(--accent);background:var(--accent);color:#fff}
.bfg{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}.bfm{margin:8px 0 4px}
label.bf,span.bf{display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:6px 10px;border:2px solid var(--line);border-radius:8px;background:var(--paper);font-size:16px}
label.bf input{width:22px;height:22px}span.bf.done{color:#2c6e2f;border-color:#2c6e2f;background:#eef7ee}
a.pick{display:block;border:2px solid var(--line);border-radius:9px;padding:12px;margin:6px 0;color:var(--ink);background:#fff;text-decoration:none;font-size:19px}
.newp{margin-top:12px}
.vd summary{font-size:15px;color:#8c2f2f;font-weight:400}
.ok{background:#dff0d8;border-left:6px solid #2c6e2f;padding:12px 15px;margin-bottom:14px}
.bad{background:#fadbd8;border-left:6px solid #9c2a20;padding:12px 15px;margin-bottom:14px}
.verdict{font-weight:700;margin:12px 0 6px;font-size:21px}.good{color:#2c6e2f}.badv{color:#9c2a20}.wait{color:#8a5a00}
.pill{font-size:14px;padding:2px 9px;border-radius:12px;background:#e3e8eb;border:1px solid var(--line);white-space:nowrap}
@media (max-width:620px){body{padding:10px}.card{padding:12px}table.grid{font-size:16px}.grid th,.grid td{padding:6px 5px}.sec{font-size:15px}
 a.btn{display:block;text-align:center;margin:8px 0 0}.inline{display:block;margin:6px 0 0}}
</style></head><body><h1>Dr. Manoj Agarwal Clinic — %s</h1>
%s</body></html>""" % (lang, _esc(title), _esc(title), body)


# =====================================================================================================================
# S1066_PHYSIO_DAY_SHEET (02-Dec-2026, the parent's session 598; S593_PHYSIO_PLAN_FINAL K1, D1220; the owner's "go" 09:45 IST,
# the mock-up https://claude.ai/artifact/Fc1vwQDRhswyrK8gBv17Fd passed 08:07-08:24). Bhati's page and the owner's report:
#   * THE DAY SHEET (Clinic tab): one day at a time (< > and a list from the floor), reception's figure for that day on top,
#     many slip lines and ONE Save (all or nothing), a Subah / Shaam switch that stays set (kept on each slip, column sess),
#     the slip box BLANK (F-1925: the book's own number is typed, never guessed), the patient as a clinic ID or a name with
#     a mobile, "Date galat?" on every saved slip (moves it to its right day: the old row voided 'date', a new row written --
#     the money never UPDATEd), and the day's verdict against reception.
#   * BAAKI DIN: every day from the floor to yesterday that is not yet right -- not entered, differs, Cash/UPI split differs,
#     or slips on a day the clinic was shut -- by month, each opening its day sheet; the days that match counted.
#   * HOME VISIT (the name everywhere): one card per patient -- "Visit ho gaya" in one tap (today, the patient's rate),
#     "Payment received" opens his page; the month calendar stays on his page.
#   * THE SUNDAY RULE (the owner, 08:15 + 08:24): every day stands alone. Until the setting physio_book.sunday_alone_from
#     (written by K2, the reception's Sunday box; default never) a Sunday with no reception figure is read with the Monday
#     after it -- reception wrote Sun + Mon in Monday's figure -- and nothing in the money is rewritten.
#   * THE REPORT (owner, English): opens on the latest month with Bhati's slips; four tiles; every day of the month with its
#     status -- Matched / Differs / Not entered / Cash-UPI split / Sunday (in Monday's total) / Clinic shut -- date to check;
#     patient-wise (clinic, with the record link) and home visits; month totals.
# Reception's total is the money (clinic_physio_day, READ ONLY here); Bhati's slips say who it was. Tables: one column added
# (physio_session.sess, default ''); nothing else changes in the schema. Nothing here writes clinic_physio_day, packs, the day
# revenue or the morning match.
S1066_ALONE_KEY = "physio_book.sunday_alone_from"
S1066_ALONE_DEFAULT = "9999-12-31"
S1066_ROWS = 5                                   # S1428: one short row a slip now; an unused row is not saved
S1066_ROWS_MAX = 30
S1066_SESS = (("subah", "Subah"), ("shaam", "Shaam"))
S1066_SESS_COOKIE = "physio_sess"
_s1066_ready = False

MSG["newhome"] = "✓ Home visit patient jud gaya"
MSG["sheet"] = "✓ {n} slip save ho gayi"
MSG["moved"] = "✓ Slip sahi din par chali gayi"
MSG["tap"] = "✓ Aaj ka visit likh diya"
ERR["clinic_only"] = "Home visit Bhati ji hi likhte hain. Aap Clinic ki slips likhiye."
ERR["exists"] = "Is patient ka home visit pehle se chal raha hai — neeche dekhiye."
ERR["moveday"] = "Sahi din chuniye (floor se aaj tak, aur alag din)."
ERR["twice"] = "Is patient ka aaj ka visit pehle se likha hai."


def _s1066_ensure(con):
    global _s1066_ready
    _ensure(con)
    if _s1066_ready:
        return
    have = {r[1] for r in con.execute("PRAGMA table_info(physio_session)")}
    if "sess" not in have:
        try:
            con.execute("ALTER TABLE physio_session ADD COLUMN sess TEXT NOT NULL DEFAULT ''")
            con.commit()
        except Exception:                        # noqa: BLE001 -- review NOTE: a second worker added it first
            con.rollback()
            if "sess" not in {r[1] for r in con.execute("PRAGMA table_info(physio_session)")}:
                raise
    _s1066_ready = True


def s1066_alone_from(con):
    v = str(_setting(con, S1066_ALONE_KEY, S1066_ALONE_DEFAULT) or "").strip()
    return v if _iso_ok(v) else S1066_ALONE_DEFAULT


def _s1066_wd(d):
    return dt.date.fromisoformat(d).weekday()       # Monday 0 ... Sunday 6


def _s1066_prev(d):
    return (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()


def s1066_slips(con, d):
    """Bhati's clinic slips of one day: n, cash, upi (paise)."""
    out = dict(n=0, cash=0, upi=0)
    for r in con.execute("SELECT s.mode, s.amount_p FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                         "WHERE c.kind='clinic' AND s.day=? AND s.voided_at=''", (d,)):
        out["n"] += 1
        if r["mode"] in ("cash", "upi"):
            out[r["mode"]] += r["amount_p"] or 0
    return out


def s1066_rec(con, d):
    """Reception's figure of one day (clinic_physio_day, read only), or None when nothing is written."""
    try:
        r = con.execute("SELECT cash_p, upi_p FROM clinic_physio_day WHERE business_date=?", (d,)).fetchone()
    except Exception:                            # noqa: BLE001
        return None
    return dict(cash=r["cash_p"] or 0, upi=r["upi_p"] or 0) if r else None


def s1066_clinic_open(con, d):
    """Docterz holds lines of that day -> the clinic was open."""
    try:
        return con.execute("SELECT 1 FROM clinic_day_line WHERE business_date=? LIMIT 1", (d,)).fetchone() is not None
    except Exception:                            # noqa: BLE001
        return False


def s1066_status(con, d):
    """One day's verdict. dict(key, day, b, r, pair, diff). key: ok | baaki | differs | split | shut | sunday | wait | none."""
    alone = s1066_alone_from(con)
    b = s1066_slips(con, d)
    r = s1066_rec(con, d)
    out = dict(day=d, b=b, r=r, pair=None, diff=0)
    sun = _s1066_wd(d) == 6
    if sun and d < alone and r is None:
        out["key"] = "sunday" if b["n"] else "none"
        return out
    if _s1066_wd(d) == 0:
        p = _s1066_prev(d)
        if p < alone and s1066_rec(con, p) is None:
            pb = s1066_slips(con, p)
            out["pair"] = p
            out["b_own"] = dict(b)
            b = dict(n=b["n"] + pb["n"], cash=b["cash"] + pb["cash"], upi=b["upi"] + pb["upi"])
            out["b"] = b
    if r is None:
        if not b["n"]:
            out["key"] = "none"
        elif d >= _today().isoformat() or sun or s1066_clinic_open(con, d):
            out["key"] = "wait"
        else:
            out["key"] = "shut"
        return out
    rt, bt = r["cash"] + r["upi"], b["cash"] + b["upi"]
    out["diff"] = bt - rt
    if not rt and not b["n"]:
        out["key"] = "none"
    elif not b["n"]:
        out["key"] = "baaki"
    elif b["cash"] == r["cash"] and b["upi"] == r["upi"]:
        out["key"] = "ok"
    elif bt == rt:
        out["key"] = "split"
    else:
        out["key"] = "differs"
    return out


def s1066_words(st, lang="hi"):
    """The status in words: (pill text, pill colour class)."""
    k, diff = st["key"], abs(st.get("diff") or 0)
    if lang == "en":
        return {"ok": ("Matched" + (" (with Sunday)" if st.get("pair") else ""), "pg"),
                "baaki": ("Not entered", "pr"), "differs": ("Differs %s" % _r(diff), "pa"), "split": ("Cash / UPI split differs", "pa"),
                "shut": ("Clinic shut — date to check", "pa"), "sunday": ("Sunday · in Monday's total", "pn"),
                "wait": ("Reception not written yet", "pn"), "none": ("No physio posted", "pn")}[k]
    return {"ok": ("Mil gaya", "pg"), "baaki": ("Baaki", "pr"), "differs": ("Farak %s" % _r(diff), "pa"),
            "split": ("Cash / UPI alag", "pa"), "shut": ("Date dekhiye", "pa"), "sunday": ("Ravivaar — Monday ke saath", "pn"),
            "wait": ("Reception ne abhi nahi likha", "pn"), "none": ("—", "pn")}[k]


def s1066_baaki(con):
    """Every day from the floor to yesterday that is not right yet (oldest first), and how many match."""
    lo = floor_day(con)
    y = (_today() - dt.timedelta(days=1)).isoformat()
    days = set()
    for sql in ("SELECT DISTINCT business_date FROM clinic_physio_day WHERE business_date BETWEEN ? AND ?",
                "SELECT DISTINCT s.day FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                "WHERE c.kind='clinic' AND s.voided_at='' AND s.day BETWEEN ? AND ?"):
        try:
            days.update(r[0] for r in con.execute(sql, (lo, y)))
        except Exception:                        # noqa: BLE001
            pass
    alone = s1066_alone_from(con)               # review SHOULD 2: a Sunday's slips are judged on the Monday after it
    for d in list(days):
        if _s1066_wd(d) == 6 and d < alone:
            m = (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()
            if m <= y:
                days.add(m)
    todo, ok = [], 0
    for d in sorted(days):
        st = s1066_status(con, d)
        if st["key"] == "ok":
            ok += 1
        elif st["key"] in ("baaki", "differs", "split", "shut"):
            todo.append(st)
    return todo, ok


def _s1066_sess_default():
    v = request.cookies.get(S1066_SESS_COOKIE, "")
    if v in dict(S1066_SESS):
        return v
    return "subah" if _now().hour < 14 else "shaam"


def s1066_resolve(con, text):
    """A line's patient as typed: (spec, label, err). spec: ('p', id) | ('c', clinic_id) | ('new', name, mobile)."""
    t = re.sub(r"\s+", " ", str(text or "")).strip()[:100]
    if not t:
        return None, "", "who"
    if re.fullmatch(r"[A-Za-z0-9/\-]{2,20}", t) and not re.fullmatch(r"(?:\+?91)?[6-9]\d{9}", t):
        r = con.execute("SELECT id, name, clinic_id FROM physio_patient WHERE clinic_id=? COLLATE NOCASE ORDER BY id LIMIT 1", (t,)).fetchone()
        if r:
            return ("p", r["id"]), "%s · %s" % (r["name"], r["clinic_id"]), None
        try:
            d = con.execute("SELECT clinic_id, patient FROM clinic_day_line WHERE clinic_id=? COLLATE NOCASE "
                            "ORDER BY business_date DESC LIMIT 1", (t,)).fetchone()
        except Exception:                        # noqa: BLE001
            d = None
        if d and d["clinic_id"]:
            return ("c", d["clinic_id"]), "%s · %s" % ((d["patient"] or "?").strip(), d["clinic_id"]), None
        if not re.search(r"[A-Za-z]{2}", t):
            return None, "", "id"
    m = re.search(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)", t)
    mob = _mobile(m.group(0)) if m else None
    name = re.sub(r"\s+", " ", (t[:m.start()] + " " + t[m.end():]) if m else t).strip(" ,-")
    if mob:
        named = len(re.sub(r"[^A-Za-z]", "", name)) >= 2
        if named:                                # review SHOULD 1: a shared family mobile -- the typed name decides
            r = con.execute("SELECT id, name, clinic_id FROM physio_patient WHERE mobile=? AND name=? COLLATE NOCASE ORDER BY id LIMIT 1",
                            (mob, name[:80])).fetchone()
        else:                                    # second look SHOULD: two patients on one mobile -> ask for the name, never guess
            rs = list(con.execute("SELECT id, name, clinic_id FROM physio_patient WHERE mobile=? ORDER BY id LIMIT 2", (mob,)))
            if len(rs) > 1:
                return None, "", "name"
            r = rs[0] if rs else None
        if r:
            return ("p", r["id"]), "%s%s" % (r["name"], (" · " + r["clinic_id"]) if r["clinic_id"] else ""), None
        if named:
            return ("new", name[:80], mob), "%s (naya)" % name[:80], None
        return None, "", "name"
    if re.search(r"[A-Za-z]", t) and not re.search(r"\d", t):
        rs = list(con.execute("SELECT id, name, clinic_id FROM physio_patient WHERE name=? COLLATE NOCASE ORDER BY id LIMIT 2", (t,)))
        if len(rs) == 1:
            r = rs[0]
            return ("p", r["id"]), "%s%s" % (r["name"], (" · " + r["clinic_id"]) if r["clinic_id"] else ""), None
        return None, "", "mobile"
    return None, "", "id"


S1066_LINE_ERR = {"who": "Clinic ID ya naam likhiye", "id": "Yeh Clinic ID nahi mili — naam ke saath mobile likhiye",
                  "mobile": "Naya patient: naam ke saath mobile likhiye", "name": "Mobile ke saath naam bhi likhiye",
                  "slip": "Slip number likhiye (sirf ank)", "dup": "Yeh slip number pehle se likha hai",
                  "dupform": "Yeh slip number is sheet mein do baar hai", "amount": "Amount sahi likhiye", "mode": "Cash ya UPI chuniye"}


def _s1066_nav(con, day):
    days = _days_back(con)
    i = days.index(day) if day in days else 0
    newer = days[i - 1] if i > 0 else None
    older = days[i + 1] if i + 1 < len(days) else None
    opts = "".join("<option value='%s'%s>%s</option>" % (d, " selected" if d == day else "", dt.date.fromisoformat(d).strftime("%a %d %b"))
                   for d in days)

    def arrow(d, s, w):
        if d:
            return "<a class='nv' href='/finance/physio/book?day=%s' aria-label='%s'>%s</a>" % (d, w, s)
        return "<span class='nv off' aria-hidden='true'>%s</span>" % s
    return ("<div class='card dayc'><div class='navr'>%s<form method='get' action='/finance/physio/book' class='dname'>"
            "<select name='day' class='note' aria-label='Din chuniye' onchange='this.form.submit()'>%s</select>"
            "<noscript><button type='submit' class='save'>Kholo</button></noscript></form>%s</div>" % (
                arrow(older, "‹", "Pichhla din"), opts, arrow(newer, "›", "Agla din")))


def _s1066_rec_box(con, day, st):
    r = st["r"]
    if st["key"] == "sunday":
        return "<div class='recb'>Ravivaar: reception ne yeh din Monday ke saath likha — milaan Monday par.</div></div>"
    if r is None:
        return "<div class='recb'>Reception ne is din abhi kuch nahi likha.</div></div>"
    note = ""
    if st.get("pair"):
        note = "<br>Isme %s (Ravivaar) bhi hai." % _short(st["pair"])
    return "<div class='recb'>Reception: <b>%s</b> · Cash %s · UPI %s%s</div></div>" % (
        _r(r["cash"] + r["upi"]), _r(r["cash"]), _r(r["upi"]), note)


def _s1066_line(i, v, rate, e):
    v = v or {}
    err = ("<div class='le'>%s</div>" % _esc(S1066_LINE_ERR.get(e, e))) if e else ""
    mode = v.get("mode") or ""
    amt = v.get("amt") if v.get("amt") not in (None, "") else "{:g}".format(rate / 100.0)
    return ("<div class='ln%s' data-i='%d'><div class='lg'>"
            "<input name='slip_%d' class='li no' inputmode='numeric' aria-label='Slip number' placeholder='slip' value='%s' autocomplete='off'>"
            "<input name='who_%d' class='li who' aria-label='Clinic ID, ya naam aur mobile' placeholder='Clinic ID' value='%s' autocomplete='off' data-i='%d'>"
            "<input name='amt_%d' class='li r' inputmode='decimal' aria-label='Amount' value='%s'>"
            "<span class='cu'><label><input type='radio' name='mode_%d' value='cash'%s><span>Cash</span></label>"
            "<label><input type='radio' name='mode_%d' value='upi'%s><span>UPI</span></label></span></div>"
            "<div class='lw' id='lw%d'>%s</div>%s</div>" % (
                " lerr" if e else "", i, i, _esc(v.get("slip") or ""), i, _esc(v.get("who") or ""), i, i, _esc(amt),
                i, " checked" if mode == "cash" else "", i, " checked" if mode == "upi" else "", i, _esc(v.get("label") or ""), err))


S1066_JS = """<script>
(function(){
 var box=document.getElementById('lines'); if(!box) return;
 function look(el){var i=el.getAttribute('data-i'),w=document.getElementById('lw'+i),q=el.value.trim();
  if(!w) return; if(q.length<2){w.textContent='';return;}
  fetch('/finance/physio/book/api/who?q='+encodeURIComponent(q),{credentials:'same-origin'}).then(function(r){return r.json()}).then(function(j){
   w.textContent=j.ok?('\\u2713 '+j.label):(j.why||''); w.className='lw '+(j.ok?'lok':'lno');}).catch(function(){});}
 box.addEventListener('change',function(ev){if(ev.target.classList.contains('who')) look(ev.target);});
 function nums(){return box.querySelectorAll('input.no');}
 function follow(el){var v=parseInt(el.value,10),a=nums(),on=false;if(!(v>0))return;        // S1428: the rows under it follow
  for(var k=0;k<a.length;k++){if(a[k]===el){on=true;continue}if(!on)continue;
   var w=a[k].closest('.ln').querySelector('.who');if(w&&w.value.trim())continue;v++;a[k].value=String(v);}}
 box.addEventListener('input',function(ev){if(ev.target.classList.contains('no')) follow(ev.target);});
 var add=document.getElementById('addln'); if(add){add.addEventListener('click',function(ev){
  var rows=document.getElementById('rows'),n=parseInt(rows.value,10)+1,last=box.lastElementChild; if(!last||n>%d) return; ev.preventDefault();
  var o=last.getAttribute('data-i'),c=last.cloneNode(true); c.setAttribute('data-i',String(n)); c.classList.remove('lerr');
  var ins=c.querySelectorAll('input'); for(var k=0;k<ins.length;k++){var t=ins[k],nm=t.getAttribute('name')||'';
   t.setAttribute('name',nm.replace('_'+o,'_'+n)); if(t.getAttribute('data-i')) t.setAttribute('data-i',String(n));
   if(t.type==='radio'){t.checked=false}else if(nm.indexOf('amt_')!==0){t.value=''}}
  var le=c.querySelector('.le'); if(le) le.parentNode.removeChild(le);
  var lw=c.querySelector('.lw'); if(lw){lw.textContent=''; lw.id='lw'+n; lw.className='lw';}
  var pv=parseInt(last.querySelector('.no').value,10); if(pv>0) c.querySelector('.no').value=String(pv+1);
  box.appendChild(c); rows.value=String(n);});}
})();
</script>""" % S1066_ROWS_MAX


def s1066_sheet(con, a, typed=None, errs=None, top_err=""):
    """The day sheet (the Clinic tab)."""
    _s1066_ensure(con)
    typed = typed or {}
    day = typed.get("day") or a.get("day") or _today().isoformat()
    if not _day_ok(con, day):
        day = _today().isoformat()
    rate = _int_setting(con, CLINIC_RATE_KEY, CLINIC_RATE_P)
    st = s1066_status(con, day)
    out = [_s1066_nav(con, day) + _s1066_rec_box(con, day, st)]
    try:
        nrows = int(typed.get("rows") or a.get("rows") or S1066_ROWS)
    except (TypeError, ValueError):
        nrows = S1066_ROWS
    nrows = max(1, min(S1066_ROWS_MAX, nrows))
    sess = typed.get("sess") or _s1066_sess_default()
    tl, hint = typed.get("lines"), ""
    if tl is None:                               # S1428: the next numbers of the book, filled in
        start, last = s1428_start(con, day)
        if start:
            tl = {k + 1: dict(slip=str(n)) for k, n in enumerate(s1428_numbers(con, start, nrows))}
            hint = "Pichhli slip %d. Alag ho to pehla badaliye." % last
        elif last:
            hint = "Beech ka din baaki hai — pehla number likhiye, baaki khud bharenge."
        else:
            hint = "Pehla number likhiye, baaki khud bharenge."
    lines = "".join(_s1066_line(i, (tl or {}).get(i), rate, (errs or {}).get(i)) for i in range(1, nrows + 1))
    sb = "".join("<label><input type='radio' name='sess' value='%s'%s><span>%s</span></label>" % (k, " checked" if k == sess else "", w)
                 for k, w in S1066_SESS)
    out.append("<form method='post' action='/finance/physio/book/sheet' class='card shc'><div class='sht'><h2>Slips</h2>"
               "<span class='cu ses'>%s</span></div>%s"
               "<input type='hidden' name='day' value='%s'><input type='hidden' name='rows' id='rows' value='%d'>%s"
               "<div id='lines'>%s</div>"
               "<div class='two2'><a id='addln' class='addl' href='/finance/physio/book?day=%s&amp;rows=%d'>+ Ek aur slip</a>"
               "<button type='submit' class='save'>Save karo</button></div></form>" % (
                   sb, ("<div class='bad'>%s</div>" % _esc(top_err)) if top_err else "", day, nrows,
                   ("<div class='nh'>%s</div>" % hint) if hint else "", lines, day, min(S1066_ROWS_MAX, nrows + 3)))
    out.append(_s1066_verdict(con, st))
    out.append(_s1066_saved(con, day))
    out.append(S1066_JS)
    return "".join(out)


def _s1066_verdict(con, st):
    b, r, k = st["b"], st["r"], st["key"]
    mine = "Aapki slips (%d): Cash %s · UPI %s = %s" % (b["n"], _r(b["cash"]), _r(b["upi"]), _r(b["cash"] + b["upi"]))
    if st.get("pair"):
        mine += " (Ravivaar %s ke saath)" % _short(st["pair"])
    if k == "ok":
        return "<div class='gbox'><b>✓ Din poora — reception se mil gaya</b><div>%s</div></div>" % mine
    if k == "none":
        return "<div class='nbox'>%s</div>" % mine
    if k == "sunday":
        return "<div class='nbox'>%s<div>Ravivaar ka milaan Monday ki sheet par hota hai.</div></div>" % mine
    if k == "wait":
        return "<div class='nbox'>%s<div>Reception ka jod aane par yahan milaan dikhega.</div></div>" % mine
    if k == "shut" and st.get("pair"):
        return ("<div class='ybox'>%s<div><b>%s (Ravivaar) ki slips ke liye reception ne Monday ko kuch nahi likha</b> — Ravivaar ki sheet "
                "kholkar slips aur date dekhiye.</div></div>" % (mine, _short(st["pair"])))
    if k == "shut":
        return ("<div class='ybox'>%s<div><b>Is din clinic band tha</b> — slip book dekh kar date sahi ho to theek; warna har slip par "
                "\"Date galat?\" se sahi din chuniye.</div></div>" % mine)
    rt = (r["cash"] + r["upi"]) if r else 0
    if k == "baaki":
        what = "Reception ne %s likha — is din ki slips likhiye" % _r(rt)
    elif k == "split":
        what = "Jod barabar hai, par Cash / UPI alag — reception: Cash %s · UPI %s" % (_r(r["cash"]), _r(r["upi"]))
    else:
        what = "Reception se %s %s — baaki slips likhiye ya galat hatayiye" % (_r(abs(st["diff"])), "kam" if st["diff"] < 0 else "zyada")
    return "<div class='ybox'>%s<div><b>%s</b></div></div>" % (mine, what)


def _s1066_saved(con, day):
    rows = day_clinic(con, day)
    if not rows:
        return "<p class='mut nos'>Is din abhi koi slip save nahi hui.</p>"
    opts = "".join("<option value='%s'>%s</option>" % (d, _short(d)) for d in _days_back(con) if d != day)
    body = []
    for r in rows:
        keys = r.keys()
        sess = dict(S1066_SESS).get(r["sess"], "") if "sess" in keys else ""
        if r["voided_at"]:
            why = "din badla" if r["void_why"] == "date" else dict(VOID_WHY).get(r["void_why"], r["void_why"])
            body.append("<div class='sv void'><b>%s</b> · %s · %s · hata di (%s)</div>" % (
                r["slip_no"] or "—", _esc(r["name"]), _r(r["amount_p"]), _esc(why)))
            continue
        mv = ("<form method='post' action='/finance/physio/book/move' class='row'>"
              "<input type='hidden' name='id' value='%d'><select name='to' class='note' aria-label='Sahi din'>%s</select>"
              "<button type='submit' class='save'>Is din bhejo</button></form>" % (r["id"], opts))
        rm = ("<form method='post' action='/finance/physio/book/void' class='row'><input type='hidden' name='kind' value='session'>"
              "<input type='hidden' name='id' value='%d'><input type='hidden' name='back' value='/finance/physio/book?day=%s'>"
              "<select name='why' class='note' aria-label='Hatane ki wajah'><option value=''>— wajah —</option>%s</select>"
              "<button type='submit' class='clear'>Hatao</button></form>" % (
                  r["id"], day, "".join("<option value='%s'>%s</option>" % (k, w) for k, w in VOID_WHY)))
        body.append("<details class='sv'><summary><span><b>%s</b> %s%s</span><span class='sa'>%s %s <u>Badlein</u></span></summary>"
                    "<div class='sf'>%s<b>Date galat?</b>%s<b>Galat entry?</b>%s</div></details>" % (
            r["slip_no"] or "—", _esc(r["name"]), (" <span class='mut'>%s</span>" % _esc(r["clinic_id"])) if r["clinic_id"] else "",
            _r(r["amount_p"]), {"cash": "Cash", "upi": "UPI"}.get(r["mode"], ""), ("<div class='mut'>%s ki slip</div>" % sess) if sess else "", mv, rm))
    inside, before = missing_slips(con, day)
    miss = ""
    if inside or before:
        parts = (["beech mein: %s" % ", ".join(str(n) for n in inside)] if inside else []) + (
            ["pichhle din ke baad: %s" % ", ".join(str(n) for n in before)] if before else [])
        miss = "<p class='bad'>Slip number chhoot gaye — %s</p>" % "; ".join(parts)
    return "<div class='card shc'><h2>Saved slips</h2>%s%s</div>" % ("".join(body), miss)


def s1066_baaki_tab(con):
    todo, ok = s1066_baaki(con)
    if not todo:
        return ("<div class='gbox'><b>✓ Koi din baaki nahi</b><div>%d din reception se mil gaye. Ab roz us din ki sheet bhariye.</div></div>" % ok)
    months = {}
    for st in todo:
        months.setdefault(st["day"][:7], []).append(st)
    tiles = "".join("<div class='mt'><div>%s</div><b>%d din</b><div>%s</div></div>" % (
        dt.date.fromisoformat(ym + "-01").strftime("%B"), len(xs),
        _r(sum(((x["r"] or {}).get("cash", 0) + (x["r"] or {}).get("upi", 0)) for x in xs if x["key"] == "baaki")))
        for ym, xs in sorted(months.items()))
    out = ["<div class='card'><div class='mut'>Yeh din abhi reception se nahi mile. Din tap karein — us din ki sheet khulti hai, upar reception ka jod.</div>"
           "<div class='mts'>%s</div></div>" % tiles]
    for ym, xs in sorted(months.items()):
        li = []
        for st in xs:
            pill, cls = s1066_words(st)
            r = st["r"]
            sub = ("Reception %s · aapki %d slips" % (_r(r["cash"] + r["upi"]), st["b"]["n"])) if r else (
                "Aapki %d slips · reception ne kuch nahi likha" % st["b"]["n"])
            li.append("<a class='bd' href='/finance/physio/book?day=%s'><span><b>%s</b><br><span class='mut'>%s</span></span>"
                      "<span class='pill %s'>%s</span></a>" % (st["day"], dt.date.fromisoformat(st["day"]).strftime("%a %d %b"), sub, cls, _esc(pill)))
        out.append("<div class='card'><h2>%s</h2>%s</div>" % (dt.date.fromisoformat(ym + "-01").strftime("%B %Y"), "".join(li)))
    out.append("<div class='gbox'><b>Mil gaye din — %d</b><div>Aapki slips = reception.</div></div>" % ok)
    out.append("<p class='mut'>Ravivaar physio ka din hai. Nov tak reception ne Ravivaar ka paisa Monday ke saath likha — "
               "aapki Ravivaar ki slips Ravivaar par hi rahengi, milaan Monday par.</p>")
    return "".join(out)


def _s1066_home_cards(con):
    t = _today().isoformat()
    m0 = t[:7] + "-01"
    cards = []
    for c in home_courses(con):
        if c["status"] == "closed":
            continue
        s = course_sums(con, c["id"])
        mn = con.execute("SELECT COUNT(*) FROM physio_session WHERE course_id=? AND voided_at='' AND day BETWEEN ? AND ?", (c["id"], m0, t)).fetchone()[0]
        today_done = t in _home_days(con, c["patient_id"])
        if c["status"] != "active":
            tap = "<span class='mut'>Ruka hua — patient kholiye</span>"
        elif today_done:
            tap = "<button type='button' class='hb done' disabled>Aaj likha gaya</button>"
        else:
            tap = ("<form method='post' action='/finance/physio/book/home/tap' class='inline0'><input type='hidden' name='course' value='%d'>"
                   "<button type='submit' class='hb go'>Visit ho gaya ✓</button></form>" % c["id"])
        cards.append("<div class='card hc'><div class='hrow'><a href='/finance/physio/book/home/%d'><b>%s</b></a>%s<span class='mut'>%s / visit</span></div>"
                     "<div class='mut'>Aakhri visit: %s · Is mahine %d visit · Baaki <b>%s</b></div>"
                     "<div class='two2'>%s<a class='hb pay' href='/finance/physio/book/home/%d'>Payment received</a></div></div>" % (
                         c["id"], _esc(c["name"]), (" <span class='mut'>· ID %s</span>" % _esc(c["clinic_id"])) if c["clinic_id"] else "",
                         _r(c["rate_p"]), _short(s["last"]) if s["last"] else "—", mn, _r(s["due"]), tap, c["id"]))
    return "".join(cards) if cards else "<div class='card'><p class='mut'>Abhi koi home visit patient nahi.</p></div>"


def _s1066_home_new(con, a):
    rate = _int_setting(con, HOME_RATE_KEY, HOME_RATE_P)
    key = (a.get("pick") or "").strip()
    lab = pick_label(con, key)
    rt = ("<tr><th class='sec'>Ek visit ₹</th><td><input name='rate' class='amt' inputmode='decimal' value='%s'></td></tr>" % "{:g}".format(rate / 100.0)
          + "<tr><th class='sec'>Shuru kab hua</th><td><input type='date' name='started' class='note' value='%s' min='%s' max='%s'></td></tr>" % (
              _today().isoformat(), floor_day(con), _today().isoformat()))
    card = ["<details class='card'%s><summary><b>+ Naya home visit patient</b> <span class='mut'>(Clinic ID ya naam + mobile)</span></summary>" % (
        " open" if (key or a.get("q")) else "")]
    if lab:
        card.append("<form method='post' action='/finance/physio/book/home/new' class='entry'><input type='hidden' name='pick' value='%s'>"
                    "<table class='grid nums'><tbody><tr><th class='sec'>Patient</th><td><b>%s</b> %s</td></tr>"
                    "<tr><th class='sec'>Mobile</th><td><input name='mobile' class='note' inputmode='tel' maxlength='14' placeholder='agar register mein nahi'></td></tr>%s"
                    "</tbody></table><button type='submit' class='save'>Shuru karo</button></form>" % (
                        _esc(key), _esc(lab[0]), ("· " + _esc(lab[1])) if lab[1] else "", rt))
    else:
        card.append(_pick_block(con, a, "home", ""))
        card.append("<form method='post' action='/finance/physio/book/home/new' class='entry'><table class='grid nums'><tbody>"
                    "<tr><th class='sec'>Naam</th><td><input name='name' class='note' maxlength='80'></td></tr>"
                    "<tr><th class='sec'>Mobile</th><td><input name='mobile' class='note' inputmode='tel' maxlength='14'></td></tr>%s"
                    "</tbody></table><button type='submit' class='save'>Naya patient jodo</button></form>" % rt)
    card.append("</details>")
    return "".join(card)


def _s1066_home_tab(con, a):
    closed = [c for c in home_courses(con) if c["status"] == "closed"]
    tail = ""
    if closed:
        tail = "<details class='card'><summary>Band (%d)</summary>%s</details>" % (len(closed), "".join(
            "<p><a href='/finance/physio/book/home/%d'>%s</a></p>" % (c["id"], _esc(c["name"])) for c in closed))
    return ("<div class='card'><div class='mut'>Visit ka din</div><b class='big'>Aaj · %s</b> <span class='mut'>— purane din ka visit: patient kholiye "
            "(mahine ka calendar)</span></div>%s%s%s<p class='mut'>Home visit ka paisa aapka — clinic ki kamaai mein nahi; Dr sahab ki report "
            "mein alag dikhta hai.</p>" % (_today().strftime("%a %d %b"), _s1066_home_cards(con), _s1066_home_new(con, a), tail))


S1066_CSS = """<style>
body{padding:8px;font-size:17px;line-height:1.4}h1{font-size:16px;margin:0 0 6px}
.tabs{gap:5px;margin:0 0 8px;flex-wrap:nowrap}a.tab{padding:9px 2px;font-size:15px;border-radius:8px;white-space:nowrap}
.dayc{padding:6px 8px;margin:0 0 8px}.navr{display:flex;align-items:center;gap:8px}
a.nv,span.nv{min-width:44px;min-height:44px;display:inline-flex;align-items:center;justify-content:center;border:2px solid var(--line);border-radius:9px;
 background:#fff;font-size:24px;text-decoration:none;color:var(--accent)}span.nv.off{color:#8a9aa6}
.dname{flex:1;margin:0}.dname select.note{min-height:44px;padding:4px 8px;font-size:19px;font-weight:700;text-align:center;text-align-last:center}
.recb{font-size:15px;margin-top:5px;text-align:center}
.shc{padding:8px;margin:0 0 8px}.shc h2{font-size:17px;margin:0}.sht{display:flex;align-items:center;justify-content:space-between;gap:8px}
.nh{font-size:14px;color:#14451f;background:#dff0d8;border-radius:6px;padding:3px 8px;margin-top:6px}
.cu{display:flex;gap:4px}.cu label{position:relative;flex:1}.cu input{position:absolute;opacity:0;inset:0;width:100%;height:100%;margin:0}
.cu span{display:flex;align-items:center;justify-content:center;min-height:44px;border:2px solid var(--line);border-radius:8px;background:#fff;font-size:14px;font-weight:600;padding:0 4px}
.cu input:checked+span{background:var(--accent);border-color:var(--accent);color:#fff}.cu input:focus-visible+span{outline:3px solid #b7791f}
.ses span{min-height:40px;padding:0 12px;font-size:15px}
.two2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:8px 0}
.lg{display:grid;grid-template-columns:58px minmax(0,1fr) 52px 92px;gap:5px;align-items:center}
.ln{padding:5px 0 0}.ln.lerr{background:#fdecea}
input.li{width:100%;min-height:44px;font-size:17px;border:2px solid #5b6b76;border-radius:8px;padding:2px 6px;background:var(--entry)}
input.li.no{font-weight:700}.shc .two2{margin:8px 0 0}
.lw{font-size:14px;padding-left:63px}.lw:empty{display:none}.lok{color:#1e6b3a}.lno{color:#9c2a20}.le{color:#9c2a20;font-weight:600;font-size:15px}
a.addl{display:flex;align-items:center;justify-content:center;border:2px dashed var(--accent);border-radius:9px;min-height:46px;font-size:16px;text-decoration:none;font-weight:600}
.hb{text-align:center}.shc button.save{min-height:46px;margin:0;padding:4px 10px;font-size:18px}.nos{margin:0 0 8px;text-align:center}
.gbox{background:#dff0d8;border:2px solid #1e6b3a;border-radius:10px;padding:7px 10px;margin:0 0 8px;color:#14451f}
.ybox{background:#fff4d6;border:2px solid #b7791f;border-radius:10px;padding:7px 10px;margin:0 0 8px;color:#5b4210}
.nbox{background:#eef2f5;border:2px solid var(--line);border-radius:10px;padding:7px 10px;margin:0 0 8px}
.sv{border-top:1px solid #cfdae3;font-size:16px}div.sv{padding:8px 0}.sv.void{color:#5f6a72;text-decoration:line-through}
details.sv summary{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:42px;font-size:16px;font-weight:400;color:var(--ink);list-style:none}
details.sv summary::-webkit-details-marker{display:none}.sa{white-space:nowrap}.sa u{color:#8c2f2f;font-size:14px}.sf{padding:2px 0 8px}
.sf .row{margin:2px 0 8px}.sf button.save,.sf button.clear{margin:0;min-height:46px;padding:4px 10px;font-size:15px}
.mts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px}.mt{background:#fbe9e9;border-radius:8px;padding:8px;color:#6b1f1f}.mt b{font-size:20px}
a.bd{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:10px 0;border-top:1px solid #cfdae3;text-decoration:none;color:var(--ink);min-height:44px}
.pill.pr{background:#8c2f2f;color:#fff}.pill.pa{background:#8a5a00;color:#fff}.pill.pg{background:#1e6b3a;color:#fff}.pill.pn{background:#e3e8eb}
a.tab.bk{color:#8c2f2f;border-color:#8c2f2f}a.tab.bk.on{background:#8c2f2f;color:#fff}
.hrow{display:flex;justify-content:space-between;gap:8px;align-items:baseline;flex-wrap:wrap}
.hb{display:flex;align-items:center;justify-content:center;min-height:54px;border-radius:9px;font-size:18px;font-weight:700;text-decoration:none;width:100%}
.hb.go{background:#1e6b3a;color:#fff;border:0}.hb.done{background:#eef2f5;color:var(--mut);border:2px solid var(--line)}
.hb.pay{background:#fff;color:var(--accent);border:2px solid var(--accent)}.inline0{margin:0}
</style>"""


def _s1066_head(con, tab, checker, a, clinic_only=False):
    note = ""
    if checker and not is_on(con):
        note = ("<div class='bad'>Preview — this page is still closed for Bhati. Open it from "
                "<a href='/finance/physio/book/report'>the report</a>.</div>")
    msg = MSG.get(a.get("msg") or "", "").replace("{n}", _esc((a.get("n") or "")[:4]))
    e = a.get("err") or ""
    etext = ERR.get(e, "").replace("{floor}", _human(floor_day(con)))
    flash = ("<div class='ok'>%s</div>" % msg if msg else "") + ("<div class='bad'>%s</div>" % etext if etext else "")
    baaki = a.get("tab") == "baaki"
    try:
        nb = len(s1066_baaki(con)[0])
    except Exception:                            # noqa: BLE001
        nb = 0
    tabs = ("<div class='tabs'><a class='tab%s' href='/finance/physio/book'>Clinic</a>%s"
            "<a class='tab bk%s' href='/finance/physio/book?tab=baaki'>Baaki din%s</a>%s</div>" % (
                " on" if tab == "clinic" and not baaki else "",
                "" if clinic_only else "<a class='tab%s' href='/finance/physio/book?tab=home'>Home visit</a>" % (" on" if tab == "home" else ""),
                " on" if baaki else "", (" · %d" % nb) if nb else "",
                "<a class='tab' href='/finance/physio/book/report'>Report ›</a>" if checker else ""))
    return S1066_CSS + note + tabs + flash


def _s1066_clinic_tab(con, a):
    _s1066_ensure(con)
    if a.get("tab") == "baaki":
        return s1066_baaki_tab(con)
    return s1066_sheet(con, a)


_clinic_tab = _s1066_clinic_tab
_home_tab = _s1066_home_tab
_head = _s1066_head


@bp.route("/finance/physio/book/api/who")
def s1066_api_who():
    from flask import jsonify                     # noqa: PLC0415
    u, roles, err = _gate()
    if err:
        return jsonify(ok=False, why=""), 403
    con = _db()
    _s1066_ensure(con)
    if not is_on(con) and "checker" not in roles:   # review SHOULD 3: closed register, no names
        return jsonify(ok=False, why="")
    spec, label, e = s1066_resolve(con, request.args.get("q") or "")
    if spec:
        return jsonify(ok=True, label=label)
    return jsonify(ok=False, why=S1066_LINE_ERR.get(e, ""))


def _s1066_page_again(con, u, typed, errs, top):
    roles = set(u.get("roles") or [])
    head = _head(con, "clinic", "checker" in roles, {}, _clinic_only(con, u, roles))
    return _shell("Physio register", head + s1066_sheet(con, {}, typed, errs, top))


@bp.route("/finance/physio/book/sheet", methods=["POST"])
def s1066_post_sheet():
    u, who, con, err = _write_gate()
    if err:
        return err
    _s1066_ensure(con)
    f = request.form
    day = f.get("day") or ""
    if not _day_ok(con, day):
        return _back("/finance/physio/book", err="day")
    sess = f.get("sess") if f.get("sess") in dict(S1066_SESS) else ""
    try:
        nrows = max(1, min(S1066_ROWS_MAX, int(f.get("rows") or S1066_ROWS)))
    except (TypeError, ValueError):
        nrows = S1066_ROWS
    typed = dict(day=day, rows=nrows, sess=sess, lines={})
    errs, good, seen = {}, [], {}
    for i in range(1, nrows + 1):
        v = dict(slip=(f.get("slip_%d" % i) or "").strip(), who=(f.get("who_%d" % i) or "").strip(),
                 amt=(f.get("amt_%d" % i) or "").strip(), mode=f.get("mode_%d" % i) or "")
        typed["lines"][i] = v
        if not v["who"] and (not v["slip"] or not v["mode"]):      # S1428: the number is filled in; a row nobody used is not a slip
            continue
        if not re.fullmatch(r"\d{1,9}", v["slip"]) or int(v["slip"]) <= 0:
            errs[i] = "slip"
            continue
        n = int(v["slip"])
        if n in seen:
            errs[i] = "dupform"
            continue
        if slip_owner(con, n):
            errs[i] = "dup"
            continue
        spec, label, e = s1066_resolve(con, v["who"])
        v["label"] = label
        if not spec:
            errs[i] = e
            continue
        amt = _paise(v["amt"])
        if amt is None:
            errs[i] = "amount"
            continue
        if v["mode"] not in ("cash", "upi"):
            errs[i] = "mode"
            continue
        seen[n] = i
        good.append((i, n, spec, amt, v["mode"]))
    if errs or not good:
        top = "Kuch lines theek kijiye — kuch bhi save nahi hua." if errs else "Kam se kam ek slip par patient likhiye."
        return _s1066_page_again(con, u, typed, errs, top)
    rate = _int_setting(con, CLINIC_RATE_KEY, CLINIC_RATE_P)
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    made, newp, newc = [], [], []
    try:
        for i, n, spec, amt, mode in good:
            if con.execute("SELECT 1 FROM physio_session WHERE slip_no=? AND voided_at=''", (n,)).fetchone():
                raise ValueError("dup:%d" % i)
            if spec[0] == "p":
                pid = spec[1]
            elif spec[0] == "c":
                r = con.execute("SELECT id FROM physio_patient WHERE clinic_id=? ORDER BY id LIMIT 1", (spec[1],)).fetchone()
                if r:
                    pid = r["id"]
                else:
                    d = con.execute("SELECT patient FROM clinic_day_line WHERE clinic_id=? ORDER BY business_date DESC LIMIT 1", (spec[1],)).fetchone()
                    pid = con.execute("INSERT INTO physio_patient (clinic_id, name, mobile, created_by, created_at) VALUES (?,?,?,?,?)",
                                      (spec[1], ((d["patient"] if d else "") or "?").strip(), "", who, _stamp())).lastrowid
                    newp.append((pid, dict(clinic_id=spec[1])))
            else:
                r = con.execute("SELECT id FROM physio_patient WHERE mobile=? AND name=? COLLATE NOCASE ORDER BY id LIMIT 1",
                                (spec[2], spec[1])).fetchone()
                if r:
                    pid = r["id"]
                else:
                    pid = con.execute("INSERT INTO physio_patient (clinic_id, name, mobile, created_by, created_at) VALUES ('',?,?,?,?)",
                                      (spec[1], spec[2], who, _stamp())).lastrowid
                    newp.append((pid, dict(name=spec[1], mobile=_mask(spec[2]))))
            c = con.execute("SELECT id FROM physio_course WHERE patient_id=? AND kind='clinic' ORDER BY (status='closed'), id DESC LIMIT 1",
                            (pid,)).fetchone()
            if c:
                cid = c["id"]
            else:
                cid = con.execute("INSERT INTO physio_course (patient_id, kind, rate_p, status, started, changed_at, changed_by) VALUES (?,?,?,?,?,?,?)",
                                  (pid, "clinic", rate, "active", day, _stamp(), who)).lastrowid
                newc.append((cid, dict(patient_id=pid, kind="clinic", rate_p=rate)))
            sid = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at, sess) VALUES (?,?,?,?,?,?,?,?)",
                              (cid, day, n, amt, mode, who, _stamp(), sess)).lastrowid
            made.append((sid, dict(course_id=cid, day=day, slip_no=n, amount_p=amt, mode=mode, sess=sess)))
        con.commit()
    except Exception as ex:                      # noqa: BLE001 -- another tap took a slip number first: nothing kept
        con.rollback()
        m = re.match(r"dup:(\d+)", str(ex))
        return _s1066_page_again(con, u, typed, {int(m.group(1)): "dup"} if m else {}, "Kuch bhi save nahi hua — dobara dabaiye.")
    for pid, after in newp:
        _audit_safe(con, "physio_patient", pid, "insert", None, after, who)
    for cid, after in newc:
        _audit_safe(con, "physio_course", cid, "insert", None, after, who)
    for sid, after in made:
        _audit_safe(con, "physio_session", sid, "insert", None, after, who)
    resp = _back("/finance/physio/book", day=day, msg="sheet", n=len(made))
    if sess:
        resp.set_cookie(S1066_SESS_COOKIE, sess, max_age=12 * 3600, samesite="Lax", secure=True, httponly=True)
    return resp


@bp.route("/finance/physio/book/move", methods=["POST"])
def s1066_post_move():
    """'Date galat?': the slip to its right day -- the old row voided 'date', a new row with the same number, amount and mode."""
    u, who, con, err = _write_gate()
    if err:
        return err
    _s1066_ensure(con)
    f = request.form
    rid, to = f.get("id") or "", f.get("to") or ""
    r = con.execute("SELECT s.*, c.kind FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE s.id=? AND s.voided_at=''",
                    (int(rid),)).fetchone() if rid.isdigit() else None
    if not r or r["kind"] != "clinic":
        return _back("/finance/physio/book", err="gone")
    if not _day_ok(con, to) or to == r["day"]:
        return _back("/finance/physio/book", day=r["day"], err="moveday")
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    try:
        con.execute("UPDATE physio_session SET voided_at=?, voided_by=?, void_why='date' WHERE id=? AND voided_at=''", (_stamp(), who, r["id"]))
        nid = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at, sess) VALUES (?,?,?,?,?,?,?,?)",
                          (r["course_id"], to, r["slip_no"], r["amount_p"], r["mode"], who, _stamp(), r["sess"] or "")).lastrowid
        con.commit()
    except Exception:                            # noqa: BLE001
        con.rollback()
        return _back("/finance/physio/book", day=r["day"], err="gone")
    _audit_safe(con, "physio_session", r["id"], "void", dict(day=r["day"], amount_p=r["amount_p"]), dict(why="date", moved_to=to, new_id=nid), who)
    _audit_safe(con, "physio_session", nid, "insert", None, dict(course_id=r["course_id"], day=to, slip_no=r["slip_no"], amount_p=r["amount_p"],
                                                                   mode=r["mode"], moved_from=r["day"], old_id=r["id"]), who)
    return _back("/finance/physio/book", day=to, msg="moved")


@bp.route("/finance/physio/book/home/tap", methods=["POST"])
def s1066_post_home_tap():
    """One tap on the Home visit list: today's visit at the patient's rate; never a second visit on the same day."""
    u, who, con, err = _write_gate(home=True)
    if err:
        return err
    c = _home_course(con, request.form)
    if not c:
        return _back("/finance/physio/book", tab="home", err="gone")
    if c["status"] != "active":
        return _back("/finance/physio/book", tab="home", err="notactive")
    day = _today().isoformat()
    if not _day_ok(con, day, c["started"]):
        return _back("/finance/physio/book", tab="home", err="start")
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    if day in _home_days(con, c["patient_id"]):
        con.rollback()
        return _back("/finance/physio/book", tab="home", err="twice")
    sid = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at) VALUES (?,?,NULL,?,'',?,?)",
                      (c["id"], day, c["rate_p"], who, _stamp())).lastrowid
    con.commit()
    _audit_safe(con, "physio_session", sid, "insert", None, dict(course_id=c["id"], day=day, amount_p=c["rate_p"], home=1, tap=1), who)
    return _back("/finance/physio/book", tab="home", msg="tap")


# ---------------------------------------------------------------- the owner's report, reworked
def s1066_latest_month(con):
    r = con.execute("SELECT MAX(s.day) FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' AND s.voided_at='' "
                    "AND s.day<=?", (_today().isoformat(),)).fetchone()
    return (r[0] or _today().isoformat())[:7]


def s1066_month(con, ym):
    """Every day of a month up to today, from the floor (or with a reception figure): (day, status, own slips) + the tally."""
    first, last = _month_bounds(ym)
    upto = min(last, _today().isoformat())
    rows, tally = [], dict(rec=0, recdays=0, bn=0, bp=0, nb=0, nbp=0, ok=0)
    d = dt.date.fromisoformat(first)
    fl = floor_day(con)
    while d.isoformat() <= upto:
        di = d.isoformat()
        d += dt.timedelta(days=1)
        if di < fl and s1066_rec(con, di) is None:
            continue
        st = s1066_status(con, di)
        own = s1066_slips(con, di)
        r = st["r"]
        if r:
            tally["rec"] += r["cash"] + r["upi"]
            tally["recdays"] += 1
        tally["bn"] += own["n"]
        tally["bp"] += own["cash"] + own["upi"]
        if st["key"] == "baaki":
            tally["nb"] += 1
            tally["nbp"] += r["cash"] + r["upi"]
        if st["key"] == "ok":
            tally["ok"] += 1
        rows.append((di, st, own))
    return rows, tally


def s1066_report():
    u, err = _require("checker", unit=_unit)
    if err:
        return _shell("Physio register — report", "<div class='card'><h2>Not permitted</h2><p>This report is for the doctors.</p></div>"), 403
    con = _db()
    _s1066_ensure(con)
    ym = request.args.get("m") or ""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", ym):
        ym = s1066_latest_month(con)
    first, last = _month_bounds(ym)
    on = is_on(con)
    out = [S1066_CSS]
    msg = {"on": "✓ The register is open for Bhati.", "off": "✓ The register is closed for Bhati."}.get(request.args.get("msg") or "")
    if msg:
        out.append("<div class='ok'>%s</div>" % msg)
    t0 = _today()
    keys = []
    for i in range(0, 14):
        yy, mn = t0.year, t0.month - i
        while mn <= 0:
            mn += 12
            yy -= 1
        keys.append("%04d-%02d" % (yy, mn))
    if ym not in keys:
        keys.insert(0, ym)
    opts = "".join("<option value='%s'%s>%s</option>" % (k, " selected" if k == ym else "", dt.date(int(k[:4]), int(k[5:7]), 1).strftime("%B %Y"))
                   for k in keys)
    out.append("<div class='card'><h2>Physiotherapy — Bhati's register beside reception · %s</h2>"
               "<p class='mut'>Reception's daily total is the clinic's money. Bhati's slips say who it was, patient by patient.</p>"
               "<form method='get' class='row'><select name='m' class='note' aria-label='Month'>%s</select><button type='submit' class='save'>Show</button></form>"
               "<p>For Bhati the register is <b>%s</b>. Days are matched from <b>%s</b>.</p>"
               "<form method='post' action='/finance/physio/book/switch' class='inline'><input type='hidden' name='on' value='%s'>"
               "<button type='submit' class='%s'>%s</button></form> <a class='btn' href='/finance/physio/book'>Bhati's page ›</a>"
               "<a class='btn' href='/finance/physio'>Reception's physiotherapy table ›</a></div>" % (
                   dt.date.fromisoformat(first).strftime("%B %Y"), opts, "OPEN" if on else "CLOSED (only the doctors see it)", _human(floor_day(con)),
                   "0" if on else "1", "clear" if on else "save", "Close it" if on else "Open the register for Bhati"))
    rows, tally = s1066_month(con, ym)
    out.append("<div class='rt'><div class='card'><div class='mut'>Reception — month</div><b class='big'>%s</b><div class='mut'>%d days posted</div></div>"
               "<div class='card'><div class='mut'>Bhati's slips — month</div><b class='big'>%s</b><div class='mut'>%d slips</div></div>"
               "<div class='card rbad'><div>Days not entered by Bhati</div><b class='big'>%d</b><div>%s at reception</div></div>"
               "<div class='card rok'><div>Days that match</div><b class='big'>%d</b></div></div>" % (
                   _r(tally["rec"]), tally["recdays"], _r(tally["bp"]), tally["bn"], tally["nb"], _r(tally["nbp"]), tally["ok"]))
    body = []
    for di, st, own in rows:
        r = st["r"]
        pill, cls = s1066_words(st, "en")
        body.append("<tr><td class='d'>%s</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%d</td><td class='r'>%s</td>"
                    "<td><span class='pill %s'>%s</span>%s</td></tr>" % (
                        dt.date.fromisoformat(di).strftime("%a %d %b"), _r(r["cash"]) if r else "—", _r(r["upi"]) if r else "—",
                        _r(r["cash"] + r["upi"]) if r else "—", own["n"], _r(own["cash"] + own["upi"]) if own["n"] else "—", cls, _esc(pill),
                        (" <span class='mut'>with %s's slips</span>" % dt.date.fromisoformat(st["pair"]).strftime("%a %d")) if st.get("pair") else ""))
    out.append("<div class='card'><h2>Day by day</h2>%s<p class='mut'>Until reception writes Sunday under Sunday's own date, a Sunday's "
               "physio money sits in Monday's figure: Sunday reads 'in Monday's total' and Monday is matched against both days' slips. "
               "Nothing in the money is rewritten.</p></div>" % (
                   ("<table class='grid'><thead><tr><th>Day</th><th class='r'>Reception cash</th><th class='r'>Reception UPI</th>"
                    "<th class='r'>Reception total</th><th class='r'>Bhati slips</th><th class='r'>Bhati total</th><th>Status</th></tr></thead>"
                    "<tbody>%s</tbody></table>" % "".join(body)) if body else "<p class='mut'>Nothing this month.</p>"))
    pr = patient_rows(con, "clinic", first, last)
    b = "".join("<tr><td><b>%s</b>%s</td><td class='r'>%d</td><td class='r'>%s</td><td>%s</td><td>%s</td></tr>" % (
        _esc(r["name"]), (" · " + _esc(r["cid"])) if r["cid"] else " <span class='mut'>· mobile %s</span>" % _esc(_mask(r["mobile"])), r["n"],
        _r(r["received"]), _human(r["last"]) if r["last"] else "—",
        ("<a href='/finance/records/p/%s'>Open record</a>" % quote(r["cid"], safe="")) if r["cid"] else "<span class='mut'>Add clinic ID</span>")
        for r in pr)
    hr = patient_rows(con, "home", first, last)
    h = "".join("<tr><td><b>%s</b>%s</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'><b>%s</b></td></tr>" % (
        _esc(r["name"]), (" · " + _esc(r["cid"])) if r["cid"] else "", r["n"], _r(r["charged"]), _r(r["received"]), _r(r["due"])) for r in hr)
    out.append("<div class='card'><h2>Patient by patient — clinic</h2>%s</div>" % (
        "<table class='grid'><thead><tr><th>Patient</th><th class='r'>Sessions</th><th class='r'>Paid</th><th>Last session</th><th></th></tr></thead>"
        "<tbody>%s</tbody></table>" % b if pr else "<p class='mut'>None this month.</p>"))
    out.append("<div class='card'><h2>Home visits</h2><p class='mut'>Bhati's own money — not in the clinic's income</p>%s</div>" % (
        "<table class='grid'><thead><tr><th>Patient</th><th class='r'>Visits</th><th class='r'>Charged</th><th class='r'>Received</th>"
        "<th class='r'>Due (to date)</th></tr></thead><tbody>%s</tbody></table>" % h if hr else "<p class='mut'>None this month.</p>"))
    y0 = int(ym[:4])
    yr, ty = [], [0] * 6
    for mn in range(1, 13):
        k = "%04d-%02d" % (y0, mn)
        f1, l1 = _month_bounds(k)
        c = con.execute("SELECT COUNT(*), COALESCE(SUM(CASE WHEN s.mode='cash' THEN s.amount_p END),0), COALESCE(SUM(CASE WHEN s.mode='upi' THEN s.amount_p END),0) "
                        "FROM physio_session s JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' AND s.voided_at='' AND s.day BETWEEN ? AND ?",
                        (f1, l1)).fetchone()
        hh = con.execute("SELECT COUNT(*), COALESCE(SUM(s.amount_p),0) FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                         "WHERE c.kind='home' AND s.voided_at='' AND s.day BETWEEN ? AND ?", (f1, l1)).fetchone()
        p = con.execute("SELECT COALESCE(SUM(amount_p),0) FROM physio_payment WHERE voided_at='' AND day BETWEEN ? AND ?", (f1, l1)).fetchone()
        vals = [c[0], c[1], c[2], hh[0], hh[1], p[0]]
        if any(vals):
            ty = [x + y for x, y in zip(ty, vals)]
            yr.append("<tr%s><td>%s</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%d</td><td class='r'>%s</td>"
                      "<td class='r'>%s</td></tr>" % (" class='cur'" if k == ym else "", dt.date(y0, mn, 1).strftime("%B"), vals[0], _r(vals[1]),
                                                      _r(vals[2]), vals[3], _r(vals[4]), _r(vals[5])))
    out.append("<div class='card'><h2>Month totals — %d (Bhati's register)</h2>%s</div>" % (y0, (
        "<table class='grid'><thead><tr><th>Month</th><th class='r'>Clinic sessions</th><th class='r'>Clinic cash</th><th class='r'>Clinic UPI</th>"
        "<th class='r'>Home visits</th><th class='r'>Home charges</th><th class='r'>Home received</th></tr></thead><tbody>%s</tbody>"
        "<tfoot><tr><td>Year</td><td class='r'>%d</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%d</td><td class='r'>%s</td>"
        "<td class='r'>%s</td></tr></tfoot></table>" % ("".join(yr), ty[0], _r(ty[1]), _r(ty[2]), ty[3], _r(ty[4]), _r(ty[5])))
        if yr else "<p class='mut'>Nothing this year yet.</p>"))
    out.append("<p class='mut'>Home visits are Bhati's own money: they appear only here and on his page — never in the accountants' pack, "
               "the day revenue or the morning match. Reception's figures are read from the physiotherapy table; this register never writes them.</p>")
    out.append("<style>.rt{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.rt .card{margin:0 0 16px}.rbad{background:#fbe9e9!important;"
               "border-color:#8c2f2f!important;color:#6b1f1f}.rok{background:#dff0d8!important;border-color:#1e6b3a!important;color:#14451f}"
               "@media (max-width:820px){.rt{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>")
    return _shell("Physio register — report", "".join(out), lang="en")


_s1066_init = init


def init(app, db_getter, require_fn, audit_fn=None, unit="physiobook"):   # noqa: F811 -- S1066: the reworked report on the same address
    b = _s1066_init(app, db_getter, require_fn, audit_fn, unit)
    try:
        app.view_functions["physio_book.report_page"] = s1066_report
    except Exception:                            # noqa: BLE001 -- the old report stays, nothing else changes
        pass
    return b


# ==================================================================================================================================
# S1135_PHYSIO_SAVE_GOOD (the parent, S632, 06-Dec-2026; his 14:17 + Bhati's screen 14:44: "Kuch lines theek kijiye -- kuch bhi save
# nahi hua" -- every one of his 1-5 Dec sheets was refused whole because one line on it was wrong, and nothing was kept).
# The day sheet now SAVES THE GOOD LINES and keeps ONLY the wrong ones on the screen, each with its reason, for him to fix and save
# again. Every check of S1066 is kept, line by line, unchanged (slip number, the same number twice on the sheet, a number already
# used, the patient, the amount, cash / UPI). The saving itself is S1066's: one transaction, the same rows and audit; a slip number
# taken by another tap at the same moment still refuses the whole save (nothing kept, as before). Nothing else changes.
# ==================================================================================================================================
S1135_KIT = "S1135_PHYSIO_SAVE_GOOD"
import sys as _s1135_sys  # noqa: E402
from flask import make_response  # noqa: E402


def _s1135_same(con, n, day, spec, amt, mode):
    """True when slip n is already kept for this very line: same day, amount, cash/UPI and the same patient."""
    r = con.execute("SELECT s.day, s.amount_p, s.mode, p.id, p.clinic_id, p.mobile FROM physio_session s JOIN physio_course c ON "
                    "c.id=s.course_id JOIN physio_patient p ON p.id=c.patient_id WHERE s.slip_no=? AND s.voided_at=''", (n,)).fetchone()
    if not r or r[0] != day or r[1] != amt or r[2] != mode:
        return False
    if spec[0] == "p":
        return r[3] == spec[1]
    if spec[0] == "c":
        return str(r[4] or "").lower() == str(spec[1]).lower()
    return str(r[5] or "") == str(spec[2])


def s1135_post_sheet():
    u, who, con, err = _write_gate()
    if err:
        return err
    _s1066_ensure(con)
    f = request.form
    day = f.get("day") or ""
    if not _day_ok(con, day):
        return _back("/finance/physio/book", err="day")
    sess = f.get("sess") if f.get("sess") in dict(S1066_SESS) else ""
    try:
        nrows = max(1, min(S1066_ROWS_MAX, int(f.get("rows") or S1066_ROWS)))
    except (TypeError, ValueError):
        nrows = S1066_ROWS
    lines, errs, good, seen, already = {}, {}, [], {}, 0
    for i in range(1, nrows + 1):
        v = dict(slip=(f.get("slip_%d" % i) or "").strip(), who=(f.get("who_%d" % i) or "").strip(),
                 amt=(f.get("amt_%d" % i) or "").strip(), mode=f.get("mode_%d" % i) or "")
        lines[i] = v
        if not v["who"] and (not v["slip"] or not v["mode"]):      # S1428: the number is filled in; a row nobody used is not a slip
            continue
        if not re.fullmatch(r"\d{1,9}", v["slip"]) or int(v["slip"]) <= 0:
            errs[i] = "slip"
            continue
        n = int(v["slip"])
        if n in seen:
            errs[i] = "dupform"
            continue
        spec, label, e = s1066_resolve(con, v["who"])
        v["label"] = label
        if slip_owner(con, n):
            if spec and _s1135_same(con, n, day, spec, _paise(v["amt"]), v["mode"]):
                already += 1                     # a reload / second Save of a line already kept: not an error, never saved twice
                seen[n] = i
                continue
            errs[i] = "dup"
            continue
        if not spec:
            errs[i] = e
            continue
        amt = _paise(v["amt"])
        if amt is None:
            errs[i] = "amount"
            continue
        if v["mode"] not in ("cash", "upi"):
            errs[i] = "mode"
            continue
        seen[n] = i
        good.append((i, n, spec, amt, v["mode"]))
    if not good and already and not errs:
        return _back("/finance/physio/book", day=day, msg="sheet", n=0)
    if not good and already:                     # a reload: the kept lines stay out, only the wrong ones come back
        keep = sorted(errs)
        typed = dict(day=day, rows=max(len(keep), 1), sess=sess, lines={k + 1: lines[i] for k, i in enumerate(keep)})
        page = _s1066_page_again(con, u, typed, {k + 1: errs[i] for k, i in enumerate(keep)},
                                 "Neeche ki %d line%s save nahi hui — theek karke dobara Save dabaiye." % (len(keep), "" if len(keep) == 1 else "ein"))
        ok = "<div class='gbox'><b>✓ %d slip pehle se save hai</b> — neeche 'Saved slips' mein.</div>" % already
        return page.replace("<div class='bad'>", ok + "<div class='bad'>", 1) if isinstance(page, str) else page
    if not good:
        typed = dict(day=day, rows=nrows, sess=sess, lines=lines)
        top = "Kuch lines theek kijiye — kuch bhi save nahi hua." if errs else "Kam se kam ek slip par patient likhiye."
        return _s1066_page_again(con, u, typed, errs, top)
    rate = _int_setting(con, CLINIC_RATE_KEY, CLINIC_RATE_P)
    if con.in_transaction:
        con.commit()
    con.execute("BEGIN IMMEDIATE")
    made, newp, newc = [], [], []
    try:
        for i, n, spec, amt, mode in good:
            if con.execute("SELECT 1 FROM physio_session WHERE slip_no=? AND voided_at=''", (n,)).fetchone():
                raise ValueError("dup:%d" % i)
            if spec[0] == "p":
                pid = spec[1]
            elif spec[0] == "c":
                r = con.execute("SELECT id FROM physio_patient WHERE clinic_id=? ORDER BY id LIMIT 1", (spec[1],)).fetchone()
                if r:
                    pid = r["id"]
                else:
                    d = con.execute("SELECT patient FROM clinic_day_line WHERE clinic_id=? ORDER BY business_date DESC LIMIT 1", (spec[1],)).fetchone()
                    pid = con.execute("INSERT INTO physio_patient (clinic_id, name, mobile, created_by, created_at) VALUES (?,?,?,?,?)",
                                      (spec[1], ((d["patient"] if d else "") or "?").strip(), "", who, _stamp())).lastrowid
                    newp.append((pid, dict(clinic_id=spec[1])))
            else:
                r = con.execute("SELECT id FROM physio_patient WHERE mobile=? AND name=? COLLATE NOCASE ORDER BY id LIMIT 1",
                                (spec[2], spec[1])).fetchone()
                if r:
                    pid = r["id"]
                else:
                    pid = con.execute("INSERT INTO physio_patient (clinic_id, name, mobile, created_by, created_at) VALUES ('',?,?,?,?)",
                                      (spec[1], spec[2], who, _stamp())).lastrowid
                    newp.append((pid, dict(name=spec[1], mobile=_mask(spec[2]))))
            c = con.execute("SELECT id FROM physio_course WHERE patient_id=? AND kind='clinic' ORDER BY (status='closed'), id DESC LIMIT 1",
                            (pid,)).fetchone()
            if c:
                cid = c["id"]
            else:
                cid = con.execute("INSERT INTO physio_course (patient_id, kind, rate_p, status, started, changed_at, changed_by) VALUES (?,?,?,?,?,?,?)",
                                  (pid, "clinic", rate, "active", day, _stamp(), who)).lastrowid
                newc.append((cid, dict(patient_id=pid, kind="clinic", rate_p=rate)))
            sid = con.execute("INSERT INTO physio_session (course_id, day, slip_no, amount_p, mode, by_whom, at, sess) VALUES (?,?,?,?,?,?,?,?)",
                              (cid, day, n, amt, mode, who, _stamp(), sess)).lastrowid
            made.append((sid, dict(course_id=cid, day=day, slip_no=n, amount_p=amt, mode=mode, sess=sess)))
        con.commit()
    except Exception as ex:                      # noqa: BLE001 -- another tap took a slip number first: nothing kept (as S1066)
        con.rollback()
        m = re.match(r"dup:(\d+)", str(ex))
        typed = dict(day=day, rows=nrows, sess=sess, lines=lines)
        return _s1066_page_again(con, u, typed, {int(m.group(1)): "dup"} if m else {}, "Kuch bhi save nahi hua — dobara dabaiye.")
    for pid, after in newp:
        _audit_safe(con, "physio_patient", pid, "insert", None, after, who)
    for cid, after in newc:
        _audit_safe(con, "physio_course", cid, "insert", None, after, who)
    for sid, after in made:
        _audit_safe(con, "physio_session", sid, "insert", None, after, who)
    if errs:                                     # the good lines are kept; only the wrong ones come back, renumbered 1..k
        keep = sorted(errs)
        typed = dict(day=day, rows=max(len(keep), 1), sess=sess, lines={k + 1: lines[i] for k, i in enumerate(keep)})
        e2 = {k + 1: errs[i] for k, i in enumerate(keep)}
        top = "Neeche ki %d line%s save nahi hui — theek karke dobara Save dabaiye." % (len(keep), "" if len(keep) == 1 else "ein")
        page = _s1066_page_again(con, u, typed, e2, top)
        ok = "<div class='gbox'><b>✓ %d slip save ho gayi</b>%s — neeche 'Saved slips' mein dikh rahi hain.</div>" % (
            len(made), (" (%d pehle se save thi)" % already) if already else "")
        resp = page.replace("<div class='bad'>", ok + "<div class='bad'>", 1) if isinstance(page, str) else page
    else:
        resp = _back("/finance/physio/book", day=day, msg="sheet", n=len(made))
    if sess:
        resp = make_response(resp)
        resp.set_cookie(S1066_SESS_COOKIE, sess, max_age=12 * 3600, samesite="Lax", secure=True, httponly=True)
    return resp


_s1135_init = init


def init(app, db_getter, require_fn, audit_fn=None, unit="physiobook"):   # noqa: F811 -- S1135: the day sheet keeps its good lines
    b = _s1135_init(app, db_getter, require_fn, audit_fn, unit)
    try:
        app.view_functions["physio_book.s1066_post_sheet"] = s1135_post_sheet
        print("physio_book mounted S1135", file=_s1135_sys.stderr)
    except Exception as ex:                      # noqa: BLE001 -- the S1066 sheet stays, nothing else changes
        print("S1135 NOT mounted: %s" % str(ex)[:120], file=_s1135_sys.stderr)
    return b


# ==================================================================================================================================
# S1146_PHYSIO_MONTH (the parent, S640, 06-Dec-2026; F-2037; plan S638_MORNING_ENTRIES_PLAN s3, the owner's mock-up v6 FINAL,
# 'Okay' 19:03 IST -- built as S638's S1143, renumbered: S1143 is the Scan App's). Bhati's OWN month table, Roman Hinglish, read only:
#   /finance/physio/book/month[?ym=YYYY-MM]  a 'Mahina' tab beside Clinic / Home visit / Baaki din. Every day of the month up to today
#   (from the floor): his clinic slips (count + Rs), reception's figure of that day (clinic_physio_day, READ ONLY), the verdict the
#   day sheet and the report use (s1066_month / s1066_status / s1066_words -- one reader, never a second sum) and -- for a home-visit
#   keeper or a doctor -- that day's home visits and home money received. Red rows: Baaki, Farak, Cash / UPI alag, Date dekhiye.
#   A day opens its sheet. Below: slip numbers missing inside a day (missing_slips, the page's own reader). Month < > from the
#   floor's month to this month. Same gate as the book (maker or checker of the unit; a maker only while physio_book.on).
#   Writes nothing; no table; no setting; no other file.
# ==================================================================================================================================
S1146_KIT = "S1146_PHYSIO_MONTH"
import sys as _s1146_sys  # noqa: E402

S1146_TAB = "<a class='tab%s' href='/finance/physio/book/month'>Mahina</a>"
S1146_RED = ("baaki", "differs", "split", "shut")
S1146_SPAN = 500                                 # slip numbers inside one day walked for gaps, at most


def _s1146_ym(con, v):
    """The month asked, held between the floor's month and this month; this month when unreadable."""
    lo, hi = floor_day(con)[:7], _today().isoformat()[:7]
    v = str(v or "").strip()[:7]
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", v):
        return hi
    return min(max(v, lo), hi)


def _s1146_step(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) + k
    y, m = (y - 1, 12) if m == 0 else ((y + 1, 1) if m == 13 else (y, m))
    return "%04d-%02d" % (y, m)


def s1146_home_day(con, d):
    """Home visits written for a day, and the home money received that day (paise)."""
    v = con.execute("SELECT COUNT(*) FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                    "WHERE c.kind='home' AND s.day=? AND s.voided_at=''", (d,)).fetchone()[0]
    p = con.execute("SELECT COALESCE(SUM(p.amount_p),0) FROM physio_payment p JOIN physio_course c ON c.id=p.course_id "
                    "WHERE c.kind='home' AND p.day=? AND p.voided_at=''", (d,)).fetchone()[0]
    return v or 0, p or 0


def s1146_month_html(con, ym, show_home):
    rows, t = s1066_month(con, ym)
    lo, hi = floor_day(con)[:7], _today().isoformat()[:7]
    prv, nxt = _s1146_step(ym, -1), _s1146_step(ym, 1)
    title = dt.date.fromisoformat(ym + "-01").strftime("%B %Y")
    nav = ("<div class='navr s1146nav'>%s<b class='big'>%s</b>%s</div>" % (
        ("<a class='nv' href='/finance/physio/book/month?ym=%s' aria-label='pichhla mahina'>&lsaquo;</a>" % prv) if prv >= lo
        else "<span class='nv off'>&lsaquo;</span>",
        _esc(title),
        ("<a class='nv' href='/finance/physio/book/month?ym=%s' aria-label='agla mahina'>&rsaquo;</a>" % nxt) if nxt <= hi
        else "<span class='nv off'>&rsaquo;</span>"))
    body, hv, hp, gaps, nred = [], 0, 0, [], 0
    for di, st, own in rows:
        pill, cls = s1066_words(st)
        r = st["r"]
        mine = ("%d · %s" % (own["n"], _r(own["cash"] + own["upi"]))) if own["n"] else "—"
        if st.get("pair"):                       # a Monday judged with its Sunday: the slips the verdict compares, said so
            b = st["b"]
            mine = "%d · %s (Ravivaar %s ke saath)" % (b["n"], _r(b["cash"] + b["upi"]), dt.date.fromisoformat(st["pair"]).strftime("%d"))
        rec = _r(r["cash"] + r["upi"]) if r else "—"
        home = ""
        if show_home:
            v, p = s1146_home_day(con, di)
            hv, hp = hv + v, hp + p
            txt = (("%d" % v) if v else "") + ((" · %s mile" % _r(p)) if p else "")
            home = "<td class='r'>%s</td>" % (txt.strip(" ·") or "—")
        try:
            lohi = con.execute("SELECT MIN(s.slip_no), MAX(s.slip_no) FROM physio_session s JOIN physio_course c ON c.id=s.course_id "
                               "WHERE c.kind='clinic' AND s.day=? AND s.voided_at='' AND s.slip_no IS NOT NULL", (di,)).fetchone()
            if lohi[0] is not None and lohi[1] - lohi[0] > S1146_SPAN:
                inside = []                      # a mistyped number would make a span too long to walk; the day sheet names it
            else:
                inside, _before = missing_slips(con, di)
        except Exception:                        # noqa: BLE001 -- the table stands without the gap line
            inside = []
        gaps.extend(inside)
        bad = st["key"] in S1146_RED
        nred += 1 if bad else 0
        body.append("<tr%s><td class='d'><a href='/finance/physio/book?day=%s'>%s</a></td><td class='r'>%s</td><td class='r'>%s</td>"
                    "<td><span class='pill %s'>%s</span></td>%s</tr>" % (
                        " class='s1146bad'" if bad else "", di, dt.date.fromisoformat(di).strftime("%a %d"), mine, rec, cls,
                        _esc(pill), home))
    if not body:
        body.append("<tr><td colspan='%d' class='mut'>Is mahine abhi koi din nahi.</td></tr>" % (5 if show_home else 4))
    foot = "<tr><td>Mahina</td><td class='r'>%d · %s</td><td class='r'>%s</td><td>%d din mile · %d din dekhne hain</td>%s</tr>" % (
        t["bn"], _r(t["bp"]), _r(t["rec"]), t["ok"], nred, ("<td class='r'>%d · %s mile</td>" % (hv, _r(hp))) if show_home else "")
    head = "<tr><th>Din</th><th>Meri slips</th><th>Reception</th><th>Milaan</th>%s</tr>" % ("<th>Ghar</th>" if show_home else "")
    gl = ""
    if gaps:
        g = sorted(set(gaps))
        gl = "<p class='mut s1146gap'>Chhooti slip number (din ke beech): %s%s</p>" % (
            ", ".join(str(x) for x in g[:30]), " …" if len(g) > 30 else "")
    return ("<style>tr.s1146bad td{background:#fdecea}tr.s1146bad td a{color:#9c2a20}"
            ".s1146nav{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:8px}"
            ".s1146nav .nv{font-size:30px;text-decoration:none;padding:0 14px}.s1146nav .off{color:#b8c2c9}"
            "table.s1146 td.r{text-align:right;white-space:nowrap}table.s1146 td.d{white-space:nowrap}</style>"
            "<div class='card'>%s<p class='mut'>Aapki slips din ba din, reception ke jod ke saath. "
            "Din par tap karein — us din ki sheet khulti hai.</p>"
            "<table class='grid s1146'><thead>%s</thead><tbody>%s</tbody><tfoot>%s</tfoot></table>%s</div>" % (
                nav, head, "".join(body), foot, gl))


@bp.route("/finance/physio/book/month")
def s1146_month_page():
    u, roles, err = _gate()
    if err:
        return err
    con = _db()
    _ensure(con)
    _s1066_ensure(con)
    checker = "checker" in roles
    if not is_on(con) and not checker:
        return _shell("Physio register", "<div class='card'><h2>Physio register</h2><p class='big'>%s</p></div>" % OFF_LINE)
    co = _clinic_only(con, u, roles)
    head = _head(con, "month", checker, {}, co)
    return _shell("Physio register", head + s1146_month_html(con, _s1146_ym(con, request.args.get("ym")), not co))


_s1146_head0 = _head


def _s1146_head(con, tab, checker, a, clinic_only=False):   # S1146: the 'Mahina' tab, just before 'Baaki din'
    h = _s1146_head0(con, tab, checker, a, clinic_only)
    mark = "<a class='tab bk"
    if mark in h and "/finance/physio/book/month" not in h:
        h = h.replace(mark, (S1146_TAB % (" on" if tab == "month" else "")) + mark, 1)
    return h


_head = _s1146_head
_s1146_init = init


def init(app, db_getter, require_fn, audit_fn=None, unit="physiobook"):   # noqa: F811 -- S1146: Bhati's month table
    b = _s1146_init(app, db_getter, require_fn, audit_fn, unit)
    if "physio_book.s1146_month_page" in app.view_functions:
        print("physio_book mounted S1146", file=_s1146_sys.stderr)
    else:
        print("S1146 NOT mounted: the month door is missing", file=_s1146_sys.stderr)
    return b


# S1428_BHATI_SLIPS_PETTY (the parent, S727, 16-Dec-2026): the owner, 20:31 "he is not getting the number, next number auto-filled as we get in
# our slips desk" and 20:38 "it should be compact so as to accommodate the mobile phone screen": the day sheet is one short row a slip, the next
# numbers of the book filled in (s1428_start; blank where a day between still waits -- F-1925 stands), the rows under a changed number follow it,
# a saved slip is one line whose tap opens "Date galat?" and "Galat entry?". No table, no route, no figure changed.
