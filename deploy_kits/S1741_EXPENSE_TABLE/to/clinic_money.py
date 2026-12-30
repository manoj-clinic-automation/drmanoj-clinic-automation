#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clinic_money.py -- S249: the clinic's money, joined into one morning verdict.

THE OWNER, 13-Sep-2026 (five rulings in one day, folded into S249_CLINIC_MONEY_FINAL_PLAN):

    "staff entered the docterz daily collection from yesterday night at end of day, you
     generated its docterz revenue from docterz export and bank mpr of same day, now i want a
     cross match of both, and a human friendly analysis take away to do away the manual
     matching in morning, only your flags will be needed to clarify"

    "reception staff do the morning first pass -- shavez does the first pass when they are
     not available, and shavez is the checker when they do the first pass, i get minimum
     required flags, all flags stay in staff apps till reconciled"

    "Physiotherapy amount is paid to me or dr Bhawna daily, in night, clubbed with the Docterz
     collection, add a backend physiotherapy revenue table ... manoj Bhati also gets this, a
     new pwa member, clinic physiotherapist ... he gets this feed and table and current month
     expanded and previous months collapsed"   /   "Bhati doesn't type in the table, reception
     does it, he only views it"   /   "the data he gets is only and only of the physiotherapy
     part, he does not get any revenue feed of my doctor's patients"

    "the extra upi input box shd have a flow so that it is very easy for staff, icici upi not
     working - paid to other upi - box opens, it accepts odd day outages also for some payment
     in each upi app"

    "reception staff want some loose currency ... 2500 rupees as 10 of 50, 10 of 100, 5 of
     200 ... at end of day put also what is the balance of this amount and what denominations
     and amount they need, so the cash flow and calculation stays stable and accurate"

THE ONE RULE (plan section 0): every rupee has exactly one declared channel, and every channel
says out loud whether an independent record exists for it.

    1 cash            no independent record   counted, never matched
    2 ICICI QR UPI    the MPR, per txn, T+1   MATCHED, transaction by transaction
    3 card            none                    compared against the counter only
    4 Razorpay/portal email only              named, never expected in the MPR
    5 other UPI       none at all             reception's word, said plainly, totalled monthly
    6 physiotherapy   none                    its own table, out of the match
    -- the float      NOT REVENUE             moves the handover, never the collection

WHAT THIS MODULE HOLDS

  the reconciler       match_day(con, date)  -- four passes, cheapest first, then the explanation
                       layer; only what no pattern claims becomes a flag.  Pure: reads, computes,
                       never changes a figure anyone entered, never invents an adjustment.
  the staff card       /finance/clinic/match/<date>  -- reception makes the first pass, the named
                       checker (setting clinic_money.checker, default shavez) the second; when the
                       checker makes the first pass himself the day closes on it, marked
                       "one pass only".  Flags live here until reconciled -- never dismissed,
                       never aged out.
  the owner's line     /finance/clinic/money  -- exactly four things reach him: a flag staff could
                       not explain, a flag where maker and checker disagree, money that never
                       lands, a counter sheet still unfilled after the day has passed.  Plus the
                       running monthly totals of every channel that has no independent record.
  other UPI            the box on the counter sheet (rendered by register_blocks, posted here):
                       amount is the only compulsory field; phone and app remember themselves;
                       one reason per day, three taps.
  the float            issued once by the owner; counted at close on the same denomination grid;
                       change requests and shortfalls recorded; NEVER part of any collection.
  physiotherapy        /finance/physio  -- the revenue table (current month open, earlier months
                       folded).  Reception writes it from the counter sheet; the physiotherapist
                       only reads it; the doctors tap "received".
  the POS stand-in     S496 (the owner, 07-Oct-2026): when the bank's statement for a day has not come
                       after its time, the counter sheet and the morning-match card offer ONE optional
                       figure -- the POS machine's UPI total.  It changes nothing until Dr Manoj confirms
                       it on /finance/clinic/money; from then the bank part of the match stands on it,
                       always marked "provisional — POS total, bank not in", until the bank's own
                       statement replaces it by itself.  The store and the rules are bank_standin.py.
  the bank's SMS       S562 (D729, 15-Oct-2026): while the switch bank_sms.standin_on is on, the bank's
                       morning settlement SMS stands in by itself ("Bank SMS 07:02: ₹X credited ...") until
                       the MPR comes, and is never called a POS total; after the MPR the card adds "Bank SMS
                       07:02 ₹X · MPR mail taken 09:56 ₹Y · same" -- a difference only on the owner's login.

WHO MAY REACH WHAT -- gated at the SERVER, never by hiding a tile (F-84):
  /finance/clinic/...  the clinic unit's maker/checker roles, as every clinic page already is.
  /finance/physio/...  a NEW unit 'physio' (the schema's role CHECK allows maker/checker/viewer
                       only, so "the physio role" is a unit, not a role word).  Bhati is a viewer
                       there and holds NO row in the clinic unit, so the front gate refuses him
                       every /finance/clinic/... address before any route runs.  The doctors and
                       the desk are seeded into the physio unit by the installer.

NO JAVASCRIPT on any page here.  Tables are created on first request, never at import (F-303).
Every write is audited through the app's audit() when it is passed in.
"""
import datetime as dt
import itertools
import json
import os

from flask import Blueprint, redirect, request

bp = Blueprint("clinic_money", __name__)
_db = None
_require = None
_audit = None
_unit = "clinic"
PHYSIO_UNIT = "physio"
APP_VERSION = "S496-CLINIC-MONEY-1.4-POS-STANDIN"

DEFAULT_CHECKER = "shavez"                 # setting clinic_money.checker overrides
CHECKER_SETTING = "clinic_money.checker"
CONSULT_FEES_P = (60000, 50000)            # "whole fee" hints: a multiple of 600 or 500
SMALL_P = 10000                            # under Rs 100: a note, never a flag
MPR_EXPECT_HHMM = (10, 0)                  # the DEFAULT only (S496): the live time is the owner's setting -- _mpr_expect(con)
UNFILLED_OWNER_HHMM = (14, 0)              # a sheet still empty at 14:00 the next day reaches the owner

# the float's standing composition -- the owner's words: 10 x 50, 10 x 100, 5 x 200
FLOAT_NOTES = ((500, "n500"), (200, "n200"), (100, "n100"), (50, "n50"), (20, "n20"), (10, "n10"))
FLOAT_KEYS = [k for _, k in FLOAT_NOTES]
FLOAT_DEFAULT = {"n200": 5, "n100": 10, "n50": 10}

UPI_APPS = ("PhonePe", "Google Pay", "Paytm", "BHIM", "other")
OUTAGE_REASONS = (("just_one", "just this one payment", "sirf yeh ek payment"),
                  ("a_while", "ICICI UPI was down for a while", "kuch der ke liye band tha"),
                  ("all_day", "ICICI UPI was down all day", "poora din band tha"))

# S253: money that Docterz and the counter book under DIFFERENT HEADS by habit -- the owner's own
# facts, one line each: (amount, Docterz head, counter head, what it is).  A head move is never money.
HEAD_MOVES = ((5000, "xray", "proc", "₹50 blood sugar test"),)      # Docterz: under X-ray; the counter: under procedures

ONLINE_MODES = ("Online Payment", "Net Banking", "Patient APP", "Wallet")


def _gateway_col(con):
    """S257: 'gateway_ref' when clinic_day_line carries the S256 column, else a blank literal."""
    try:
        cols = [r[1] for r in con.execute("PRAGMA table_info(clinic_day_line)")]
        return "gateway_ref" if "gateway_ref" in cols else "'' AS gateway_ref"
    except Exception:                                  # noqa: BLE001
        return "'' AS gateway_ref"


def _channel_of(ref, section="consult"):
    """S257 D510: "portal" when a Razorpay id was on the line, else "icici". Never the mode word.
    S541 (F-869): only a CONSULTATION line is the booking; another line of the visit carrying the number is ICICI money."""
    return "portal" if (ref or "").strip() and (section or "") == "consult" else "icici"
CARD_MODES = ("Debit Card", "Credit Card")

SCHEMA = """
CREATE TABLE IF NOT EXISTS clinic_physio_day (
  business_date TEXT PRIMARY KEY,
  cash_p INTEGER NOT NULL DEFAULT 0,
  upi_p  INTEGER NOT NULL DEFAULT 0,
  note TEXT NOT NULL DEFAULT '', entered_by TEXT NOT NULL DEFAULT '',
  entered_at TEXT NOT NULL DEFAULT '', updated_by TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS clinic_other_upi (
  id INTEGER PRIMARY KEY,
  business_date TEXT NOT NULL,
  amount_p INTEGER NOT NULL,
  phone TEXT NOT NULL DEFAULT '',
  app TEXT NOT NULL DEFAULT '',
  bill_no TEXT NOT NULL DEFAULT '',
  note TEXT NOT NULL DEFAULT '',
  entered_by TEXT NOT NULL DEFAULT '', entered_at TEXT NOT NULL DEFAULT '',
  settled_at TEXT NOT NULL DEFAULT '', settled_by TEXT NOT NULL DEFAULT '',
  settled_to TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS ix_clinic_other_upi_date ON clinic_other_upi(business_date);
CREATE TABLE IF NOT EXISTS clinic_other_upi_day (
  business_date TEXT PRIMARY KEY,
  reason TEXT NOT NULL DEFAULT 'just_one',
  note TEXT NOT NULL DEFAULT '',
  by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS clinic_float_event (
  id INTEGER PRIMARY KEY,
  business_date TEXT NOT NULL,
  kind TEXT NOT NULL,
  amount_p INTEGER NOT NULL,
  n500 INTEGER NOT NULL DEFAULT 0, n200 INTEGER NOT NULL DEFAULT 0, n100 INTEGER NOT NULL DEFAULT 0,
  n50 INTEGER NOT NULL DEFAULT 0, n20 INTEGER NOT NULL DEFAULT 0, n10 INTEGER NOT NULL DEFAULT 0,
  given_to TEXT NOT NULL DEFAULT '',
  note TEXT NOT NULL DEFAULT '',
  by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS clinic_float_day (
  business_date TEXT PRIMARY KEY,
  n500 INTEGER NOT NULL DEFAULT 0, n200 INTEGER NOT NULL DEFAULT 0, n100 INTEGER NOT NULL DEFAULT 0,
  n50 INTEGER NOT NULL DEFAULT 0, n20 INTEGER NOT NULL DEFAULT 0, n10 INTEGER NOT NULL DEFAULT 0,
  kept_p INTEGER NOT NULL DEFAULT 0,
  open_p INTEGER NOT NULL DEFAULT 0,
  standing_p INTEGER NOT NULL DEFAULT 0,
  need TEXT NOT NULL DEFAULT '',
  note TEXT NOT NULL DEFAULT '',
  by_whom TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS clinic_money_day (
  business_date TEXT PRIMARY KEY,
  status TEXT NOT NULL DEFAULT 'open',
  maker TEXT NOT NULL DEFAULT '', maker_at TEXT NOT NULL DEFAULT '',
  checker TEXT NOT NULL DEFAULT '', checker_at TEXT NOT NULL DEFAULT '',
  one_pass INTEGER NOT NULL DEFAULT 0,
  closed_at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS clinic_money_flag (
  id INTEGER PRIMARY KEY,
  business_date TEXT NOT NULL,
  key TEXT NOT NULL,
  code TEXT NOT NULL,
  amount_p INTEGER NOT NULL DEFAULT 0,
  text TEXT NOT NULL DEFAULT '',
  owner INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'open',
  explanation TEXT NOT NULL DEFAULT '',
  explained_by TEXT NOT NULL DEFAULT '', explained_at TEXT NOT NULL DEFAULT '',
  checker_word TEXT NOT NULL DEFAULT '',
  checker_by TEXT NOT NULL DEFAULT '', checker_at TEXT NOT NULL DEFAULT '',
  reconciled_by TEXT NOT NULL DEFAULT '', reconciled_at TEXT NOT NULL DEFAULT '',
  owner_note TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT '',
  UNIQUE (business_date, key)
);
CREATE INDEX IF NOT EXISTS ix_clinic_money_flag_status ON clinic_money_flag(status, owner);
"""
# physio handover columns -- the table predates this kit (S223), so an existing box needs them.
MIGRATE = ["ALTER TABLE clinic_physio_day ADD COLUMN handed_to TEXT NOT NULL DEFAULT ''",
           "ALTER TABLE clinic_physio_day ADD COLUMN handed_at TEXT NOT NULL DEFAULT ''",
           "ALTER TABLE clinic_physio_day ADD COLUMN received_by TEXT NOT NULL DEFAULT ''",
           "ALTER TABLE clinic_physio_day ADD COLUMN received_at TEXT NOT NULL DEFAULT ''",
           # S252: a change request is closed by the person who hands the notes over
           "ALTER TABLE clinic_float_day ADD COLUMN need_done TEXT NOT NULL DEFAULT ''"]

_schema_done = False


def _ensure(con):
    """On first use, inside a request -- never at import (the S223 outage, F-303)."""
    global _schema_done
    if _schema_done:
        return
    con.executescript(SCHEMA)
    for stmt in MIGRATE:
        try:
            con.execute(stmt)
        except Exception:                        # noqa: BLE001
            pass
    con.commit()
    _schema_done = True


def init(app, db_getter, require_fn, audit_fn=None, unit="clinic", url_prefix=""):
    """Mount only; touches no database (F-303)."""
    global _db, _require, _audit, _unit
    _db, _require, _audit, _unit = db_getter, require_fn, audit_fn, unit
    app.register_blueprint(bp, url_prefix=url_prefix)
    try:                                         # S496: a POS total confirmed, or replaced by the bank -> the day is worked again
        import bank_standin                                      # noqa: PLC0415
        bank_standin.on_change(unit, _standin_changed)
    except Exception as ex:                      # noqa: BLE001 -- without it the pages are today's pages
        print("clinic_money: bank_standin not beside us: %s" % ex)
    try:                                         # S1712: his clinic revenue page, /finance/clinic/revenue (clinic_revenue.py beside this file)
        import clinic_revenue                                    # noqa: PLC0415
        clinic_revenue.init(app, db_getter, require_fn)
    except Exception as ex:                      # noqa: BLE001 -- every other page keeps serving
        print("clinic_money: clinic_revenue NOT mounted: %r" % (ex,))
    try:                                         # S1741: his Group pages, /finance/group/... (group_revenue.py beside this file)
        import group_revenue                                     # noqa: PLC0415
        group_revenue.init(app, db_getter, require_fn)
    except Exception as ex:                      # noqa: BLE001 -- every other page keeps serving
        print("clinic_money: group_revenue NOT mounted: %r" % (ex,))
    return bp


# ---------------------------------------------------------------- small helpers
def _r(p):
    return "—" if p is None else "{:,}".format(int(round(p / 100.0)))


def _esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _iso_ok(d):
    try:
        return dt.date(int(d[:4]), int(d[5:7]), int(d[8:10])).isoformat() == d
    except (ValueError, IndexError, TypeError):
        return False


def _human(iso):
    return dt.date.fromisoformat(iso).strftime("%d-%b-%Y") if _iso_ok(iso) else (iso or "—")


def _now():
    """The box's clock is IST.  CLINIC_MONEY_NOW=<iso> pins it for the walk."""
    v = os.environ.get("CLINIC_MONEY_NOW", "")
    if v:
        try:
            return dt.datetime.fromisoformat(v)
        except ValueError:
            pass
    return dt.datetime.now().replace(microsecond=0)


def _stamp():
    return _now().strftime("%Y-%m-%d %H:%M:%S")


def _paise(v):
    """A rupee figure typed by a person: blank is None, a non-number is refused, never a quiet 0."""
    s = str(v or "").replace(",", "").replace("₹", "").strip()
    if s == "":
        return None, None
    try:
        f = float(s)
    except ValueError:
        return None, "%r is not a number" % s[:12]
    if f < 0:
        return None, "a negative amount"
    if f > 10_000_000:
        return None, "far too large"
    return int(round(f * 100)), None


def _setting(con, key, default=""):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
        return r["value"] if r and r["value"] else default
    except Exception:                            # noqa: BLE001
        return default


def checker_name(con):
    return (_setting(con, CHECKER_SETTING, DEFAULT_CHECKER) or DEFAULT_CHECKER).strip().lower()


def _table(con, name):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def _audit_safe(con, table, row_id, action, before, after, who):
    if not _audit:
        return
    try:
        _audit(con, table, row_id, action, before=before, after=after, who=who)
        con.commit()
    except Exception:                            # noqa: BLE001
        pass


def _banking_days_after(d, n):
    """d + n banking days (Sunday is not one), as a date."""
    x = d
    while n > 0:
        x += dt.timedelta(days=1)
        if x.weekday() != 6:
            n -= 1
    return x


# ------------------------------------------------------------ channel 4: portal (Razorpay)
def _portal_month_row(con, first, last):
    """One table row for the month's portal money: every line that carries a Razorpay id.
    Returns "" when there is none, so a month without a portal payment shows no row."""
    if _gateway_col(con) != "gateway_ref":
        return ""
    try:
        r = con.execute("SELECT COALESCE(SUM(amount_p),0) AS s, COUNT(*) AS c FROM clinic_day_line "
                        "WHERE business_date BETWEEN ? AND ? AND gateway_ref != ''", (first, last)).fetchone()
    except Exception:                                  # noqa: BLE001
        return ""
    total, count = r["s"] or 0, r["c"] or 0
    if not count:
        return ""
    return ('<tr><th class="sec">Portal (Razorpay → Yes Bank)</th><td class="r">₹ %s</td>'
            '<td>%d payment%s, each with its Razorpay id · settles to Yes Bank, never in the ICICI file</td></tr>'
            % (_r(total), count, "s" if count != 1 else ""))


# ---------------------------------------------------------------- channel 5: other UPI
def other_upi_rows(con, d):
    _ensure(con)
    return list(con.execute("SELECT * FROM clinic_other_upi WHERE business_date=? ORDER BY id", (d,)))


def other_upi_total_p(con, d):
    """The day's money that went to a personal phone -- NOT in the bank by nature."""
    try:
        _ensure(con)
        r = con.execute("SELECT COALESCE(SUM(amount_p),0) s FROM clinic_other_upi WHERE business_date=?",
                        (d,)).fetchone()
        return int(r["s"] or 0)
    except Exception:                            # noqa: BLE001
        return 0


def other_upi_day(con, d):
    return con.execute("SELECT * FROM clinic_other_upi_day WHERE business_date=?", (d,)).fetchone()


def _remembered(con, col):
    return [r[0] for r in con.execute(
        "SELECT %s FROM clinic_other_upi WHERE %s<>'' GROUP BY %s ORDER BY MAX(id) DESC LIMIT 6" % (col, col, col))]


# ---------------------------------------------------------------- the float
def float_standing_p(con, on=None):
    """The agreed float: what has been ISSUED minus what was taken back, up to a date.  A top-up
    restores a shortfall -- it changes what is physically at the counter, never the standing amount."""
    _ensure(con)
    q = "SELECT kind, amount_p FROM clinic_float_event"
    args = ()
    if on:
        q += " WHERE business_date<=?"
        args = (on,)
    tot = 0
    for r in con.execute(q, args):
        if r["kind"] == "issue":
            tot += r["amount_p"]
        elif r["kind"] == "return":
            tot -= r["amount_p"]
    return max(tot, 0)


def float_day(con, d):
    _ensure(con)
    return con.execute("SELECT * FROM clinic_float_day WHERE business_date=?", (d,)).fetchone()


def float_open_p(con, d):
    """The float at the start of day d: what was kept aside at the last count, plus anything
    issued / topped up / taken back since that count (up to and including d).  With no count
    yet, the standing amount.  Nothing when no float is in use."""
    standing = float_standing_p(con, d)
    if not standing:
        return 0
    prev = con.execute("SELECT kept_p, business_date FROM clinic_float_day WHERE business_date<? "
                       "ORDER BY business_date DESC LIMIT 1", (d,)).fetchone()
    if prev is None:
        return standing
    delta = 0
    for r in con.execute("SELECT kind, amount_p FROM clinic_float_event WHERE business_date>? AND business_date<=?",
                         (prev["business_date"], d)):
        delta += r["amount_p"] if r["kind"] in ("issue", "topup") else -r["amount_p"]
    return max(prev["kept_p"] + delta, 0)


def float_adjust_p(con, d):
    """How much the float moved the handover on day d: open - kept.  Positive = the float was
    released (handover is bigger), negative = the float was restored (handover is smaller).
    None when no float is in use, or it has not been counted for the day."""
    if not float_standing_p(con, d):
        return None
    row = float_day(con, d)
    if row is None:
        return None
    return float_open_p(con, d) - row["kept_p"]


def expected_handover_p(con, d):
    """day's collection (register cash + physio cash, UNCHANGED by the float)
       + float open - float kept.  On a normal day the float appears nowhere."""
    try:
        import clinic_register                                   # noqa: PLC0415  beside this file
        exp = clinic_register.expected_cash_p(con, d)
    except Exception:                            # noqa: BLE001
        exp = None
    if exp is None:
        return None
    adj = float_adjust_p(con, d)
    return exp + (adj or 0)


# ---------------------------------------------------------------- the float: composition, what is owed (S252)
FLOAT_KEEP = ((200, "n200"), (100, "n100"), (50, "n50"))       # the notes the counter actually keeps


def float_composition(con):
    """The agreed notes: what was issued (issue events only), else the owner's stated default."""
    comp = {k: 0 for k in FLOAT_KEYS}
    for ev in con.execute("SELECT * FROM clinic_float_event WHERE kind='issue' ORDER BY id"):
        for k in FLOAT_KEYS:
            comp[k] += ev[k] or 0
    if not any(comp.values()):
        comp.update(FLOAT_DEFAULT)
    return comp


def _comp_words(comp, only=FLOAT_NOTES):
    return ", ".join("%d × ₹%d" % (comp.get(k, 0), rs) for rs, k in only if comp.get(k))


def float_last_count(con):
    _ensure(con)
    return con.execute("SELECT * FROM clinic_float_day ORDER BY business_date DESC, at DESC LIMIT 1").fetchone()


def float_owed(con):
    """What the owner has to give reception, from the LAST count: dict(short_p, notes{k:n}, since, by)
    or None when the float is intact (or was topped up after that count)."""
    standing = float_standing_p(con)
    if not standing:
        return None
    row = float_last_count(con)
    if row is None:
        return None
    short = standing - row["kept_p"]
    if short <= 0:
        return None
    made_up = con.execute("SELECT COALESCE(SUM(amount_p),0) s FROM clinic_float_event WHERE kind='topup' "
                          "AND (business_date>? OR (business_date=? AND at>=?))",
                          (row["business_date"], row["business_date"], row["at"])).fetchone()["s"]
    short -= int(made_up or 0)
    if short <= 0:
        return None
    comp = float_composition(con)
    notes, left = {}, short
    for rs, k in FLOAT_KEEP:                                  # the missing notes, largest first, never more than the agreed count
        n = min(max(comp.get(k, 0) - (row[k] or 0), 0), left // (rs * 100))
        if n > 0:
            notes[k] = n
            left -= n * rs * 100
    for rs, k in FLOAT_KEEP:                                  # any remainder in whatever note fits
        if left <= 0:
            break
        n = left // (rs * 100)
        if n > 0:
            notes[k] = notes.get(k, 0) + n
            left -= n * rs * 100
    return dict(short_p=short, notes=notes, remainder_p=left, since=row["business_date"], by=row["by_whom"], row=row)


def float_change_asked(con):
    """The newest change request nobody has answered yet, or None."""
    _ensure(con)
    return con.execute("SELECT * FROM clinic_float_day WHERE need<>'' AND need_done='' "
                       "ORDER BY business_date DESC, at DESC LIMIT 1").fetchone()


def float_line(con):
    """ONE line about the float, for the owner's page and the day card."""
    standing = float_standing_p(con)
    if not standing:
        return "Float not issued yet."
    owed = float_owed(con)
    ask = float_change_asked(con)
    if owed is None:
        last = float_last_count(con)
        when = (" — last short day %s, made up" % _human(last["business_date"])) if (last is not None and last["standing_p"] - last["kept_p"] > 0) else ""
        line = "Float ₹%s intact%s." % (_r(standing), when)
    else:
        line = "Float ₹%s — ₹%s short since %s (%s). Give reception: %s%s." % (
            _r(standing - owed["short_p"]), _r(owed["short_p"]), _human(owed["since"]), owed["by"] or "reception",
            _comp_words(owed["notes"]) or "—", (" + ₹%s" % _r(owed["remainder_p"])) if owed["remainder_p"] else "")
    if ask is not None:
        line += " Change asked %s: %s." % (_human(ask["business_date"]), ask["need"])
    return line


# ---------------------------------------------------------------- physiotherapy
def physio_row(con, d):
    _ensure(con)
    return con.execute("SELECT * FROM clinic_physio_day WHERE business_date=?", (d,)).fetchone()


def physio_months(con):
    """[(ym, rows)] newest first, each row the day's record."""
    _ensure(con)
    out, cur = [], None
    for r in con.execute("SELECT * FROM clinic_physio_day WHERE cash_p>0 OR upi_p>0 OR handed_to<>'' "
                         "ORDER BY business_date DESC"):
        ym = r["business_date"][:7]
        if cur is None or cur[0] != ym:
            cur = (ym, [])
            out.append(cur)
        cur[1].append(r)
    return out


# ---------------------------------------------------------------- the data the match reads
def _register(con, d):
    if not _table(con, "clinic_register_day"):
        return None
    row = con.execute("SELECT * FROM clinic_register_day WHERE business_date=?", (d,)).fetchone()
    try:                                         # S999 (D1109 screen 2): a day written with its own refund line is read NET here,
        import clinic_register                   # noqa: PLC0415  as the register was always written for this match
        return clinic_register.net_row(con, d, row)
    except Exception:                            # noqa: BLE001 -- the match stands on the row as it is
        return row


def _reg_totals(reg):
    heads = {}
    for sec in ("cons", "xray", "proc", "dress"):
        heads[sec] = {t: (reg["%s_%s_p" % (sec, t)] if reg is not None else 0) for t in ("cash", "upi", "card")}
    tender = {t: sum(heads[s][t] for s in heads) for t in ("cash", "upi", "card")}
    by_head = {"consult": sum(heads["cons"].values()),
               "xray": sum(heads["xray"].values()),
               "proc": sum(heads["proc"].values()) + sum(heads["dress"].values())}
    return tender, by_head


def _cancelled_s442(con, d, rows):
    """S442 (D644, F-664): Docterz cannot cancel a bill. A parchi marked "Radd" after billing, with its clinic ID and
    APPROVED by a checker (slip_adjust), takes that Docterz line out of the expected cash / UPI. -> (the rows kept,
    [the lines taken out, each with the radd's who / how / parchi]). Fail-soft: no module, nothing taken out."""
    try:
        import slip_adjust                                          # noqa: PLC0415
        cs = slip_adjust.cancels_for_day(con, d, ("approved",))
    except Exception:                                    # noqa: BLE001
        return rows, []
    keep, out, gone = list(rows), [], set()
    for c in cs:
        secs = ("consult",) if c["series"] == "opd" else ("xray", "proc")
        hit = [i for i, r in enumerate(keep) if i not in gone and str(r["clinic_id"] or "") == c["clinic_id"] and r["section"] in secs]
        for i in (hit[:1] if c["series"] == "opd" else hit):
            gone.add(i)
            r = keep[i]
            out.append(dict(clinic_id=r["clinic_id"], patient=r["patient"], section=r["section"], amount_p=r["amount_p"] or 0,
                            mode=r["mode"], slip_no=c["slip_no"], how=c["cancel_how"], made_by=c["made_by"], checked_by=c["checked_by"]))
    return [r for i, r in enumerate(keep) if i not in gone], out


def _docterz(con, d):
    """What Docterz says for the day: by tender (split legs resolved) and by head; the online
    entries for pairing; the cash entries by amount.  known=False when no day was read."""
    out = {"known": False, "tender": {"cash": 0, "upi": 0, "card": 0, "other": 0},
           "head": {"consult": 0, "xray": 0, "proc": 0}, "online": [], "cash_by_amt": {}, "cash_entries": [], "cancelled": []}
    if not _table(con, "clinic_day_line"):
        return out
    rows = list(con.execute("SELECT section, sn, patient, clinic_id, amount_p, mode, shift, %s FROM clinic_day_line "
                            "WHERE business_date=? AND section IN ('consult','xray','proc') ORDER BY section, sn"
                            % _gateway_col(con), (d,)))
    if not rows:
        return out
    out["known"] = True
    rows, out["cancelled"] = _cancelled_s442(con, d, rows)             # S442: radd after billing, approved
    gone_ids = {c["clinic_id"] for c in out["cancelled"]}
    split_ids = set()
    legs = []
    if _table(con, "clinic_day_tender"):
        legs = list(con.execute("SELECT clinic_id, invoice_no, tender, amount_p FROM clinic_day_tender "
                                "WHERE business_date=? ORDER BY clinic_id, invoice_no", (d,)))
    if gone_ids:                                                       # S442: a split bill cancelled whole leaves with its legs
        left_ids = {r["clinic_id"] for r in rows}
        legs = [l for l in legs if l["clinic_id"] not in gone_ids or l["clinic_id"] in left_ids]
    for l in legs:
        split_ids.add(l["clinic_id"])
        t = l["tender"]
        k = "cash" if t == "Cash" else ("card" if t in CARD_MODES else "upi")
        out["tender"][k] += l["amount_p"]
        if k == "upi":
            out["online"].append(dict(patient="", clinic_id=l["clinic_id"], amount_p=l["amount_p"],
                                      channel="icici", gateway_ref="",
                                      how="%s (part of bill %s)" % (t, l["invoice_no"] or "")))
        elif k == "cash":
            out["cash_by_amt"][l["amount_p"]] = out["cash_by_amt"].get(l["amount_p"], 0) + 1
            out["cash_entries"].append(dict(patient="", clinic_id=l["clinic_id"], amount_p=l["amount_p"]))
    for r in rows:
        out["head"][r["section"]] += r["amount_p"] or 0
        if r["clinic_id"] in split_ids:
            continue
        m, p = (r["mode"] or "").strip(), r["amount_p"] or 0
        if m == "Cash":
            out["tender"]["cash"] += p
            out["cash_by_amt"][p] = out["cash_by_amt"].get(p, 0) + 1
            out["cash_entries"].append(dict(patient=r["patient"], clinic_id=r["clinic_id"], amount_p=p))
        elif m in CARD_MODES:
            out["tender"]["card"] += p
        elif m in ONLINE_MODES:
            out["tender"]["upi"] += p
            out["online"].append(dict(patient=r["patient"], clinic_id=r["clinic_id"], amount_p=p, how=m,
                                      gateway_ref=r["gateway_ref"] or "", channel=_channel_of(r["gateway_ref"], r["section"])))
        elif m == "Split Payment":
            out["tender"]["other"] += p          # its legs were not recorded: counts in the total, not by tender
            out["split_nolegs"] = out.get("split_nolegs", 0) + 1
        else:
            out["tender"]["other"] += p
    try:                                                 # S1732 (D1760): an old balance paid on this day -- expected beside Docterz
        import slip_balance                              # noqa: PLC0415
        out["balances"] = slip_balance.received(con, d)
    except Exception:                                    # noqa: BLE001
        out["balances"] = []
    for b in out["balances"]:
        out["tender"][b["mode"]] += b["amount_p"]
        out["head"][b["kind"]] += b["amount_p"]
        e = dict(patient=b["name"], clinic_id=b["clinic_id"] or "", amount_p=b["amount_p"])
        if b["mode"] == "upi":
            out["online"].append(dict(e, how="UPI, balance of slip %s" % b["slip_no"], gateway_ref="", channel="icici"))
        else:
            out["cash_by_amt"][b["amount_p"]] = out["cash_by_amt"].get(b["amount_p"], 0) + 1
            out["cash_entries"].append(e)
    return out


def our_online_p(con, d):
    """THE one 'our online' figure (F-459): Docterz online entries + the online halves of split
    bills.  finance_clinic_day.our_online_p is the same definition; this is the fallback."""
    try:
        import finance_clinic_day                                # noqa: PLC0415
        if hasattr(finance_clinic_day, "our_online_p"):
            return finance_clinic_day.our_online_p(con, d)
    except Exception:                            # noqa: BLE001
        pass
    return _docterz(con, d)["tender"]["upi"]


def _bank(con, d, now=None):
    """(state dict or None, [txn rows]).  state from bank_mpr_status when it is beside us."""
    state = None
    try:
        import bank_mpr_status                                   # noqa: PLC0415
        state = bank_mpr_status.mpr_state(con, d, unit=_unit, now=now)
    except Exception:                            # noqa: BLE001
        state = None
    rows = []
    if _table(con, "upi_txn"):
        rows = [dict(r) for r in con.execute(
            "SELECT txn_time, amount_p, rrn, mode FROM upi_txn WHERE unit=? AND txn_date=? ORDER BY txn_time, id",
            (_unit, d))]
    return state, rows


def _sms_early_p(con, d):
    """S295: the bank's own settlement SMS for this unit's day (bank_sms.py, S290), or None when no SMS
    came. An early signal only -- the MPR file stays the record and everything below still waits for it."""
    try:
        import bank_sms                                          # noqa: PLC0415
        return bank_sms.sms_total_p(con, _unit, d)
    except Exception:                            # noqa: BLE001
        return None


def _mpr_expect(con):
    """S496: (h, m) by which the bank's statement is expected on the next morning -- the owner's setting."""
    try:
        import bank_standin                                      # noqa: PLC0415
        return bank_standin.expect_hhmm(con)
    except Exception:                            # noqa: BLE001
        return MPR_EXPECT_HHMM


def _standin(con, d, now=None):
    """S496: the owner-confirmed POS total standing in for the bank on this day, or None.  Fail-soft: no
    module, no table, nothing confirmed, or the bank's own statement is in -> None, and the match is today's."""
    try:
        import bank_standin                                      # noqa: PLC0415
        return bank_standin.standing(con, _unit, d, now=now)
    except Exception:                            # noqa: BLE001
        return None


def _sms_after_mpr(con, d, u):
    """S562: once the MPR is in, the morning SMS beside it -- ' Bank SMS 07:02 ₹X · MPR mail taken 09:56 ₹Y · same'.  Only
    while the switch bank_sms.standin_on is on and an SMS came.  A difference is shown to the owner's login alone (his
    ruling of 12-Oct: day-by-day bank differences are not raised to anyone else); '' otherwise.  Fail-soft."""
    try:
        import bank_standin                                      # noqa: PLC0415
        if not bank_standin.sms_on(con):
            return ""
        b = bank_standin.bank_day(con, _unit, d, now=_now())
        if b["source"] != "mpr" or b["sms_p"] is None:
            return ""
        if b["diff_p"]:
            if not bank_standin.is_owner(con, u):
                return ""
            tail = "difference ₹%s (MPR %s)" % (_r(abs(b["diff_p"])), "more" if b["diff_p"] > 0 else "less")
        else:
            tail = "same"
        return " Bank SMS %s ₹%s · MPR mail taken %s ₹%s · %s." % (b["sms_at"], _r(b["sms_p"]), b["mpr_at"] or "—", _r(b["mpr_p"]), tail)
    except Exception:                            # noqa: BLE001
        return ""


def _standin_changed(con, d):
    """S496: bank_standin calls this when a figure for the clinic starts standing (confirmed) or stops (the
    bank landed).  The day's flags are worked again -- only for a day whose counter sheet exists."""
    if _register(con, d) is None:
        return
    sync_flags(con, d, match_day(con, d))


def _pairs(bank, ours):
    """Pair by amount, first come first served -- the S240 MPR page's rule."""
    left = list(ours)
    pairs, bank_only = [], []
    for b in bank:
        hit = next((i for i, o in enumerate(left) if o["amount_p"] == b["amount_p"]), None)
        if hit is None:
            bank_only.append(b)
        else:
            pairs.append((b, left.pop(hit)))
    return pairs, bank_only, left


def _whole_fee(p):
    a = abs(p)
    for fee in CONSULT_FEES_P:
        if a and a % fee == 0:
            return a // fee, fee
    return None


def _s1358_combo(rows, want, sizes):
    """The first set of 2..n rows whose amounts make exactly `want` -- the fewest rows first, in the day's own order."""
    for k in sizes:
        for c in itertools.combinations(range(len(rows)), k):
            if sum(rows[i]["amount_p"] for i in c) == want:
                return c
    return None


def _s1358_sums(bank, ours, cash):
    """S1358 (D1442, the owner, 15-Dec-2026): one payment is often several entries (two Rs 500 entries = one Rs 1,000 UPI), and one
    entry several payments. After the equal amounts are paired, the rest are paired by sums -> (groups, bank left, ours left);
    a group is (bank rows, our entries, the same patient's cash entries in it). The same patient's entries are tried first."""
    bank, ours, groups = list(bank), list(ours), []
    cash = [dict(c) for c in cash]
    if len(bank) > 40 or len(ours) > 40:                     # a day that odd is read by a person
        return groups, bank, ours

    def take(bi, oi, ci=()):
        groups.append(([bank[i] for i in bi], [ours[i] for i in oi], [cash[i] for i in ci]))
        for lst, ix in ((bank, bi), (ours, oi), (cash, ci)):
            for i in sorted(ix, reverse=True):
                lst.pop(i)

    def ids(rows):
        return sorted({r.get("clinic_id") for r in rows if r.get("clinic_id")})

    moved = True
    while moved:                                             # one bank payment = several online entries
        moved = False
        for bi in sorted(range(len(bank)), key=lambda i: -bank[i]["amount_p"]):
            want, hit, part = bank[bi]["amount_p"], None, ()
            for cid in ids(ours):                            # 1. the same patient's entries
                ix = [i for i, o in enumerate(ours) if o.get("clinic_id") == cid]
                c = _s1358_combo([ours[i] for i in ix], want, (2, 3, 4))
                if c:
                    hit = [ix[i] for i in c]
                    break
            if hit is None:                                  # 2. the same patient's online entries + his entries written as cash
                for cid in ids(ours):
                    ix = [i for i, o in enumerate(ours) if o.get("clinic_id") == cid]
                    left = want - sum(ours[i]["amount_p"] for i in ix)
                    cx = [i for i, c in enumerate(cash) if c.get("clinic_id") == cid]
                    if left > 0 and cx:
                        one = [i for i in cx if cash[i]["amount_p"] == left]
                        c = _s1358_combo([cash[i] for i in cx], left, (2, 3))
                        if one or c:
                            hit, part = ix, ([one[0]] if one else [cx[i] for i in c])
                            break
            if hit is None:                                  # 3. any two to five online entries of the day (a family on one phone)
                c = _s1358_combo(ours, want, (2, 3) if len(ours) > 16 else (2, 3, 4, 5))
                hit = list(c) if c else None
            if hit:
                take([bi], hit, part)
                moved = True
                break
    moved = True
    while moved:                                             # one online entry = several bank payments
        moved = False
        for oi in sorted(range(len(ours)), key=lambda i: -ours[i]["amount_p"]):
            c = _s1358_combo(bank, ours[oi]["amount_p"], (2, 3) if len(bank) > 16 else (2, 3, 4))
            if c:
                take(list(c), [oi])
                moved = True
                break
    return groups, bank, ours


S1360_LAB_DB = os.environ.get("LAB_DB", "/root/labdata/lab.db")
S1360_SLACK_P = 10000                                        # a day's small change: Rs 100


def _s1360_pharmacy(con, d, amount_p):
    """S1360 (the owner, 15-Dec-2026 10:46: "same date pharmacy filing would be a better check"): the pharmacy's UPI comes from its own
    bank, its sale from Marg, its cash from Darpan. A pharmacy customer who paid HERE leaves that day's handed cash short by the
    same money -- so the pharmacy is named only when one bill has exactly this amount AND Darpan's cash was short by it."""
    if not (_table(con, "sale_bill") and _table(con, "darpan_kal_day")):
        return ""
    k = con.execute("SELECT expected_p, handed_p FROM darpan_kal_day WHERE unit='medical' AND business_date=? AND handed_p IS NOT NULL "
                    "AND expected_p IS NOT NULL", (d,)).fetchone()
    if k is None or int(k[0]) - int(k[1]) < amount_p - S1360_SLACK_P:
        return ""
    r = con.execute("SELECT bill_no FROM sale_bill WHERE unit='medical' AND business_date=? AND net_p=? AND is_credit_note=0 LIMIT 2", (d, amount_p)).fetchall()
    return str(r[0][0]) if len(r) == 1 else ""


def _s1360_lab(con, d, amount_p):
    """The lab's day the same way: its bills and their UPI from Labmate (lab.db, read only), its UPI in the bank from its own statement.
    Named only when one lab bill of the day was received by UPI for exactly this amount AND the lab's bank is short by it."""
    import sqlite3                                           # noqa: PLC0415
    bank = con.execute("SELECT COUNT(*), COALESCE(SUM(amount_p),0) FROM upi_txn WHERE unit='lab' AND txn_date=?", (d,)).fetchone()
    if not bank[0] or not os.path.isfile(S1360_LAB_DB):      # no statement of the lab's that day: nothing to lay it beside
        return ""
    lab = sqlite3.connect("file:%s?mode=ro" % S1360_LAB_DB, uri=True, timeout=5)
    try:
        per = {}
        for ref, amt in lab.execute("SELECT refno, amount FROM lm_receipt_user WHERE source='labpc' AND rdate LIKE ? AND IFNULL(cancelled,0)=0 "
                                    "AND UPPER(TRIM(IFNULL(mode,''))) NOT IN ('CASH','')", (d + "%",)):
            per[ref] = per.get(ref, 0) + int(round(float(amt or 0) * 100))
        if sum(per.values()) - int(bank[1]) < amount_p - S1360_SLACK_P:
            return ""
        hit = [ref for ref, p in per.items() if p == amount_p]
        if len(hit) != 1:
            return ""
        b = lab.execute("SELECT srlno FROM bills WHERE source='labpc' AND refno=? AND bill_date LIKE ? AND cancelled=0", (hit[0], d + "%")).fetchone()
        return str(b[0]) if b else ""
    finally:
        lab.close()


def _s1360_whose(con, d, amount_p):
    """Whose is a payment in the clinic's bank that no clinic bill explains? ('told'|'lab'|'pharmacy'|'', the bill)."""
    try:
        if _table(con, "owner_day_entry") and con.execute(
                "SELECT 1 FROM owner_day_entry WHERE unit='medical' AND business_date=? AND kind='other_account' AND amount_p=? AND removed_at IS NULL",
                (d, amount_p)).fetchone():
            return "told", ""
    except Exception:                                        # noqa: BLE001
        pass
    for who, fn in (("lab", _s1360_lab), ("pharmacy", _s1360_pharmacy)):
        try:
            no = fn(con, d, amount_p)
            if no:
                return who, no
        except Exception:                                    # noqa: BLE001 -- the flag stands without the name
            pass
    return "", ""


S1360_WORDS = {"lab": " It is NK Pathology's: lab bill %s of that day is exactly this amount, written UPI, and the lab's own bank is short by it — the "
                      "patient paid into the clinic's UPI.",
               "pharmacy": " It is the pharmacy's: bill %s of that day is exactly this amount and Darpan's cash that day was short by it — the customer "
                           "paid into the clinic's UPI."}
S1360_TAP = {"lab": "settled — lab bill %s, paid into the clinic UPI", "pharmacy": "settled — pharmacy bill %s, paid into the clinic UPI"}


def _s1358_name(o):
    return "%s%s" % (o.get("patient") or "entry", (" · ID " + o["clinic_id"]) if o.get("clinic_id") else "")


def _s1358_group_text(g):
    b, o, c = g
    bw = " + ".join("₹%s at %s" % (_r(x["amount_p"]), (x.get("txn_time") or "—")[:5]) for x in b)
    ow = " + ".join("₹%s (%s)" % (_r(x["amount_p"]), _s1358_name(x)) for x in o)
    if c:
        ow += " + ₹%s of the same patient written as cash — that mode is wrong in Docterz" % _r(sum(x["amount_p"] for x in c))
    return "%s in the bank = %s in Docterz. Same money, written in parts." % (bw, ow)


# ---------------------------------------------------------------- THE RECONCILER
def _s846_explained(con, d):
    """S846 (the owner, 16-Nov-2026): the day's slips he answered 'Entered in Docterz' (back-dated, not in this day's
    export yet) or 'Not entering in Docterz' -- [(amount_p, act)]. [] when absent or unreadable (the match stands as before)."""
    try:
        import not_in_docterz                             # noqa: PLC0415
        return not_in_docterz.explained_for_day(con, d)
    except Exception:                                    # noqa: BLE001
        return []


def _s846_upi(con, d):
    """S846 (S474 review): the answered slips not marked as paid in cash -- the only ones a stray bank UPI may be. [] on a fault."""
    try:
        import not_in_docterz                             # noqa: PLC0415
        return not_in_docterz.upi_for_day(con, d)
    except Exception:                                    # noqa: BLE001
        return []


def match_day(con, d, now=None):
    """Four passes, cheapest first, then the explanation layer.  Pure.

    Returns dict(date, filled, doc_known, bank, verdict, lines (the takeaway), explained[],
    flags[], notes[], p1, p2, p3, p4).  A flag is {key, code, amount_p, text, owner}."""
    now = now or _now()
    day = dt.date.fromisoformat(d)
    reg = _register(con, d)
    doc = _docterz(con, d)
    other = other_upi_total_p(con, d)
    other_rows = other_upi_rows(con, d)
    phy = physio_row(con, d)
    state, bank_rows = _bank(con, d, now)
    bank_state = (state or {}).get("state", "unknown")
    bank_known = bank_state in ("applied", "late", "no_rows")
    bank_p = sum(b["amount_p"] for b in bank_rows) if bank_known else None
    standin = None if bank_known else _standin(con, d, now)    # S496: a confirmed POS total, only while the bank is not in

    res = dict(date=d, filled=reg is not None, doc_known=doc["known"], bank_state=bank_state,
               bank_known=bank_known, bank_p=bank_p, other_upi_p=other, physio=phy, standin=standin,
               explained=[], flags=[], notes=[], lines=[], verdict="")
    explained, flags, notes = res["explained"], res["flags"], res["notes"]

    def flag(key, code, amount_p, text, owner=False):
        flags.append(dict(key=key, code=code, amount_p=int(amount_p or 0), text=text, owner=bool(owner)))

    def expl(code, amount_p, text):
        explained.append(dict(code=code, amount_p=int(amount_p or 0), text=text))

    # ---- the sheet itself ----------------------------------------------------------
    if reg is None:
        late = now >= dt.datetime.combine(day + dt.timedelta(days=1), dt.time(*UNFILLED_OWNER_HHMM))
        flag("not_filled", "not_filled", 0,
             "The counter sheet for %s has not been filled in%s." % (_human(d), " — the day has passed" if late else ""),
             owner=late)
        res["verdict"] = "not_filled"
        res["lines"] = ["%s: the counter sheet is not filled in yet — nothing can be matched until it is." % dt.date.fromisoformat(d).strftime("%A %d-%b")]
        return res
    if not doc["known"]:
        flag("no_docterz", "no_docterz", 0, "Docterz's day for %s has not been read yet — the sheet is filled, "
             "the match waits for the export." % _human(d))
        res["verdict"] = "waiting_docterz"
        res["lines"] = ["%s: waiting for the Docterz export. Nothing to do yet." % dt.date.fromisoformat(d).strftime("%A %d-%b")]
        return res

    r_t, r_h = _reg_totals(reg)
    d_t, d_h = doc["tender"], doc["head"]
    r_total = sum(r_t.values())
    d_total = sum(d_t.values())

    # ---- pass 1: the day's money ---------------------------------------------------
    diff1 = r_total - d_total
    res["p1"] = dict(counter_p=r_total, docterz_p=d_total, diff_p=diff1)
    # ---- pass 2: by head -----------------------------------------------------------
    p2 = [(h, r_h[h], d_h[h], r_h[h] - d_h[h]) for h in ("consult", "xray", "proc")]
    res["p2"] = p2
    # ---- pass 3: by tender ---------------------------------------------------------
    p3 = [(t, r_t[t], d_t[t], r_t[t] - d_t[t]) for t in ("cash", "upi", "card")]
    res["p3"] = p3
    if doc.get("split_nolegs"):
        notes.append("%d bill%s ha%s no payment parts recorded — that money counts in the day's total but not by mode."
                     % (doc["split_nolegs"], "s" if doc["split_nolegs"] > 1 else "", "ve" if doc["split_nolegs"] > 1 else "s"))
    elif d_t["other"]:
        notes.append("Docterz carries ₹%s under a mode this page does not know; it counts in the day's total." % _r(d_t["other"]))

    # known head moves first (S253): the same money booked under different heads by habit
    hd = {h: x for h, _a, _b, x in p2}
    for amt, doc_head, cnt_head, what in HEAD_MOVES:
        n = 0
        while hd.get(doc_head, 0) <= -amt and hd.get(cnt_head, 0) >= amt:
            hd[doc_head] += amt
            hd[cnt_head] -= amt
            n += 1
        if n:
            expl("head_move", amt * n, "%s%s — Docterz counts it under %s, the counter under %s. Same money."
                 % (what, (" × %d" % n) if n > 1 else "", _HEAD[doc_head], _HEAD[cnt_head]))
    res["p2"] = [(h, a, b, hd[h]) for h, a, b, _x in p2]
    head_diffs = [(h, hd[h]) for h, _a, _b, _x in p2 if hd[h]]
    tender_diffs = [(t, x) for t, _a, _b, x in p3 if x]
    _s846_x = _s846_explained(con, d)                    # S846: his answered slips explain counter > Docterz exactly
    _s846_sum = sum(a for a, _k in _s846_x)
    if _s846_sum and diff1 == _s846_sum:
        _ent = sum(a for a, k in _s846_x if k == "entered")
        expl("slips_not_in_docterz", _s846_sum, "The counter sheet has ₹%s more than Docterz's export — %s. Same money."
             % (_r(_s846_sum), "; ".join(w for w in (
                 ("₹%s entered in Docterz back-dated by Dr Manoj, not in this day's export yet" % _r(_ent)) if _ent else "",
                 ("₹%s on slips Dr Manoj keeps outside Docterz" % _r(_s846_sum - _ent)) if _s846_sum - _ent else "") if w)))
    elif diff1 == 0:
        if head_diffs:
            expl("head_swap", sum(abs(x) for _h, x in head_diffs) // 2,
                 "Same money, different head: " + "; ".join(
                     "%s ₹%s %s on the counter" % (_HEAD[h], _r(abs(x)), "more" if x > 0 else "less") for h, x in head_diffs) + ".")
        if tender_diffs:
            if len(tender_diffs) == 2 and tender_diffs[0][1] == -tender_diffs[1][1]:
                hi = tender_diffs[0] if tender_diffs[0][1] > 0 else tender_diffs[1]
                lo = tender_diffs[1] if hi is tender_diffs[0] else tender_diffs[0]
                expl("tender_swap", abs(hi[1]), "₹%s the counter put under %s, Docterz billed as %s."
                     % (_r(abs(hi[1])), _TENDER[hi[0]], _TENDER[lo[0]]))
            else:
                expl("tender_mix", sum(abs(x) for _t, x in tender_diffs) // 2,
                     "Same total, tenders written differently: " + "; ".join(
                         "%s ₹%s %s on the counter" % (_TENDER[t], _r(abs(x)), "more" if x > 0 else "less") for t, x in tender_diffs) + ".")
    else:
        more = "more" if diff1 > 0 else "less"
        where = "; ".join("%s ₹%s %s" % (_HEAD[h], _r(abs(x)), "more" if x > 0 else "less") for h, x in head_diffs)
        text = "The counter sheet has ₹%s %s than Docterz%s." % (_r(abs(diff1)), more, (" — " + where) if where else "")
        # the likely cause, in one plain sentence
        td = dict(tender_diffs)
        likely = []
        for t in ("card", "upi"):
            if td.get(t, 0) < 0 and td.get("cash", 0) > 0:
                k = min(-td[t], td["cash"])
                likely.append("₹%s paid by %s was written as cash" % (_r(k), _TENDER[t]))
                td["cash"] -= k
        if td.get("cash", 0) < 0 and td.get("upi", 0) > 0:
            k = min(-td["cash"], td["upi"])
            likely.append("₹%s paid in cash was written as UPI" % _r(k))
        wf = _whole_fee(diff1)
        if wf:
            likely.append("the counter has %s consultation%s %s than Docterz" % (
                wf[0] if wf[0] > 1 else "one", "s" if wf[0] > 1 else "", "more" if diff1 > 0 else "fewer"))
        if likely:
            text += " Most likely: " + "; ".join(likely) + "."
        if abs(diff1) < SMALL_P:
            notes.append(text + " Under ₹100 — noted, not flagged.")
        elif _s641_day_check():                         # S641 (the owner, 24-Oct): the day check names it, patient by patient
            res["handed_p"] = diff1
            notes.append("The counter sheet has ₹%s %s than Docterz — explained patient by patient on the day check: "
                         "/finance/clinic/check/%s" % (_r(abs(diff1)), more, d))
        else:
            flag("total:%d" % diff1, "total_diff", diff1, text)

    for b in doc.get("balances") or []:                  # S1732 (D1760)
        expl("balance_received", b["amount_p"], "₹%s (%s) came for the balance of slip %s of %s — counted beside Docterz, which never carries it."
             % (_r(b["amount_p"]), "UPI" if b["mode"] == "upi" else "cash", b["slip_no"], _human(b["slip_day"])))
    # ---- pass 4: the bank, transaction by transaction ------------------------------
    for c in doc.get("cancelled") or []:                               # S442 (F-664): Docterz cannot cancel; the parchi said Radd
        expl("cancelled_after_billing", c["amount_p"], "₹%s %s (%s · ID %s, parchi %s) was billed in Docterz and cancelled after billing — "
             "%s; approved by %s. Out of the expected money." % (_r(c["amount_p"]), _HEAD.get(c["section"], c["section"]), c["patient"] or "entry",
                                                                c["clinic_id"], c["slip_no"],
                                                                "money returned" if c["how"] == "returned" else "money never taken", c["checked_by"]))
    portal_rows = [o for o in doc["online"] if o.get("channel") == "portal"]
    portal_p = sum(o["amount_p"] for o in portal_rows)
    res["portal_p"] = portal_p
    expected_bank = d_t["upi"] - other - portal_p          # S257 D510: Razorpay settles to Yes Bank
    res["expected_bank_p"] = expected_bank
    ours = [o for o in doc["online"] if o.get("channel") != "portal"]
    for o in portal_rows:                                  # channel 4, explained by its own id
        who = "%s%s" % (o.get("patient") or "entry", (" · ID " + o["clinic_id"]) if o.get("clinic_id") else "")
        expl("portal", o["amount_p"], "₹%s (%s) is a portal payment — Razorpay id …%s — settled to the Yes Bank "
             "account, so it is never in the ICICI file." % (_r(o["amount_p"]), who, (o.get("gateway_ref") or "")[-4:]))
    for o in other_rows:                                   # channel 5 is explained before the bank is even read
        hit = next((i for i, x in enumerate(ours) if x["amount_p"] == o["amount_p"]), None)
        who = " (%s%s)" % (o["app"] or "UPI", (", " + o["phone"]) if o["phone"] else "")
        if hit is not None:
            x = ours.pop(hit)
            expl("other_upi", o["amount_p"], "₹%s went to another UPI%s — %s%s. Not in the bank by nature."
                 % (_r(o["amount_p"]), who, x.get("patient") or "entry", (" · ID " + x["clinic_id"]) if x.get("clinic_id") else ""))
        else:
            expl("other_upi", o["amount_p"], "₹%s went to another UPI%s — no Docterz online entry of that amount; "
                 "it is in the day's cash or card, or part of a bill paid two ways. Not in the bank by nature." % (_r(o["amount_p"]), who))
    if not bank_known:
        if standin is not None and standin.get("source") == "sms":   # S562: the bank's own settlement SMS stands in, by itself
            sdiff = int(standin["amount_p"]) - expected_bank
            res["standin_diff_p"] = sdiff
            if abs(sdiff) <= int(standin["tolerance_p"]):
                notes.append("Bank SMS %s: ₹%s credited stands in for the bank's MPR (%s). Docterz expects ₹%s of online money in the ICICI "
                             "account — %s. Payment-by-payment matching waits for the MPR." % (standin.get("sms_at") or "", _r(standin["amount_p"]),
                                                                                              standin["label"], _r(expected_bank),
                                                                                              "they agree" if not sdiff else "₹%s apart, within the tolerance" % _r(abs(sdiff))))
            else:
                flag("sms_diff", "sms_diff", sdiff, "The bank's SMS for %s says ₹%s credited (%s) — ₹%s %s than the ₹%s of online money "
                     "Docterz expects in the ICICI account." % (_human(d), _r(standin["amount_p"]), standin["label"],
                                                               _r(abs(sdiff)), "more" if sdiff > 0 else "less", _r(expected_bank)))
        elif standin is not None:                              # S496: Dr Manoj confirmed the POS machine's UPI total for this day
            sdiff = int(standin["amount_p"]) - expected_bank
            res["standin_diff_p"] = sdiff
            who_s = ("typed and confirmed by %s" % standin["confirmed_by"]) if standin["by_owner"] else \
                    ("typed by %s, confirmed by %s" % (standin["typed_by"] or "staff", standin["confirmed_by"]))
            if abs(sdiff) <= int(standin["tolerance_p"]):
                notes.append("POS total ₹%s stands in for the bank (%s; %s). Docterz expects ₹%s of online money in the ICICI "
                             "account — %s. Payment-by-payment matching waits for the bank's own statement."
                             % (_r(standin["amount_p"]), standin["label"], who_s, _r(expected_bank),
                                "they agree" if not sdiff else "₹%s apart, within the tolerance" % _r(abs(sdiff))))
            else:
                flag("pos_diff", "pos_diff", sdiff, "The POS machine's UPI total for %s is ₹%s (%s) — ₹%s %s than the ₹%s of online "
                     "money Docterz expects in the ICICI account." % (_human(d), _r(standin["amount_p"]), standin["label"],
                                                                     _r(abs(sdiff)), "more" if sdiff > 0 else "less", _r(expected_bank)))
        elif bank_state in ("waiting",):
            notes.append("The bank's MPR for this day has not arrived yet (expected about %02d:%02d the next day)." % _mpr_expect(con))
        elif bank_state == "not_received":
            flag("mpr_missing", "mpr_missing", expected_bank, "The bank's MPR for %s has not arrived and its time has passed — "
                 "₹%s of online money cannot be checked until it does." % (_human(d), _r(expected_bank)))
        elif bank_state == "rejected":
            flag("mpr_rejected", "mpr_rejected", expected_bank, "The bank's MPR for %s was received but refused by the reader — "
                 "see /finance/clinic/bank/mpr/%s." % (_human(d), d))
        else:
            notes.append("The bank's word for this day is not known (%s)." % bank_state)
        res["p4"] = dict(pairs=[], bank_only=[], ours_only=ours)
    else:
        pairs, bank_only, ours_only = _pairs(bank_rows, ours)
        groups, bank_only, ours_only = _s1358_sums(bank_only, ours_only, doc["cash_entries"])    # S1358 (D1442): paid in parts
        for g in groups:
            expl("sum_pair", sum(b["amount_p"] for b in g[0]), _s1358_group_text(g))
        res["p4"] = dict(pairs=pairs, sums=groups, bank_only=bank_only, ours_only=ours_only, bank_open=[])
        bdiff = (bank_p or 0) - expected_bank
        res["bank_diff_p"] = bdiff
        # bank rows with no partner but a cash entry of the same amount: rung as cash
        cash_left = dict(doc["cash_by_amt"])
        for g in groups:                                     # S1358: a cash entry already read as part of a UPI is not offered twice
            for c in g[2]:
                cash_left[c["amount_p"]] = cash_left.get(c["amount_p"], 0) - 1
        # S1358 (D1442): the counter sheet's own UPI is the second witness. When it is exactly what the bank has, every payment
        # landed and what is left over is only a mode written wrongly in Docterz; otherwise a mode is read as wrong only as
        # far as the counter sheet's own difference goes.
        ctr_upi = r_t["upi"] - other - portal_p
        all_in = bank_p > 0 and ctr_upi == bank_p
        more_upi = max(0, r_t["upi"] - d_t["upi"] - sum(c["amount_p"] for g in groups for c in g[2]))
        more_cash = min(max(0, d_t["upi"] - r_t["upi"]), max(0, r_t["cash"] - d_t["cash"]))
        still_bank = []
        for b in bank_only:
            if cash_left.get(b["amount_p"], 0) > 0:
                cash_left[b["amount_p"]] -= 1
                more_upi = max(0, more_upi - b["amount_p"])  # S1358: this much of the counter's extra UPI is told
                if not _s641_day_check():                    # S641: the day check names the patient; no guess here
                    whose = next((c for c in doc["cash_entries"] if c["amount_p"] == b["amount_p"]), None)
                    expl("rung_as_cash", b["amount_p"], "The ₹%s at %s in the bank is almost certainly %s's ₹%s — paid by UPI, "
                         "written down as cash. No money is missing; the drawer will be short by the same."
                         % (_r(b["amount_p"]), b.get("txn_time") or "—", (whose or {}).get("patient") or "a cash entry", _r(b["amount_p"])))
            else:
                still_bank.append(b)
        _s846_left = _s846_upi(con, d) if _s846_x else []
        _s846_cap = max(0, r_t["upi"] - d_t["upi"])          # never more than the counter's UPI over Docterz's
        for b in still_bank:
            if b["amount_p"] in _s846_left and b["amount_p"] <= _s846_cap:   # S846: UPI for a slip he answered
                _s846_left.remove(b["amount_p"])
                _s846_cap -= b["amount_p"]
                expl("slip_not_in_docterz_upi", b["amount_p"], "₹%s reached the bank at %s (UPI ref …%s) — a slip Dr Manoj "
                     "answered on 'Slips not in Docterz'. Not a gap." % (_r(b["amount_p"]), b.get("txn_time") or "—",
                                                                     (b.get("rrn") or "")[-4:]))
                continue
            if all_in or b["amount_p"] <= more_upi:          # S1358: the counter sheet has it as UPI
                more_upi = max(0, more_upi - b["amount_p"])
                expl("mode_differs", b["amount_p"], "₹%s at %s in the bank has no Docterz entry of that amount, but the counter sheet has it under "
                     "UPI%s — %s. No money is missing." % (
                         _r(b["amount_p"]), b.get("txn_time") or "—", (" (its UPI ₹%s is exactly what the bank has)" % _r(ctr_upi)) if all_in else "",
                         "Docterz has it under another mode, or has no bill for it: the day check names that one" if diff1 > 0
                         else "Docterz has it under another mode"))
                continue
            ph, ph_no = _s1360_whose(con, d, b["amount_p"])
            if ph == "told":                                 # S1358: he has already written that a pharmacy customer paid here
                expl("pharmacy_upi", b["amount_p"], "₹%s at %s in the bank is the pharmacy's — Dr Manoj wrote it on the pharmacy's day as money paid "
                     "into this UPI. Nothing to do." % (_r(b["amount_p"]), b.get("txn_time") or "—"))
                continue
            res["p4"]["bank_open"].append(dict(b, whose=ph, whose_no=ph_no))
            flag("bank_extra:%s:%d" % ((b.get("rrn") or "")[-4:], b["amount_p"]), "bank_extra", b["amount_p"],
                 "₹%s reached the bank at %s (UPI ref …%s) and no Docterz entry of that amount exists — money arrived "
                 "that was not billed.%s" % (_r(b["amount_p"]), b.get("txn_time") or "—", (b.get("rrn") or "")[-4:],
                                             (S1360_WORDS[ph] % ph_no) if ph_no else ""),
                 owner=now >= dt.datetime.combine(_banking_days_after(day, 2), dt.time(*_mpr_expect(con))))     # S1358
        # our online entries the bank has not shown: unsettled first, missing only after two banking days
        deadline = dt.datetime.combine(_banking_days_after(day, 2), dt.time(*_mpr_expect(con)))
        for o in ours_only:
            who = "%s%s" % (o.get("patient") or "entry", (" · ID " + o["clinic_id"]) if o.get("clinic_id") else "")
            if all_in or o["amount_p"] <= more_cash:         # S1358 (D1442): Docterz's mode is wrong, not the money
                more_cash = max(0, more_cash - o["amount_p"])
                expl("mode_differs", o["amount_p"], "₹%s (%s, %s) — %s. Docterz's mode is wrong; no money is missing." % (
                    _r(o["amount_p"]), who, o["how"],
                    ("the counter sheet's UPI ₹%s is exactly what the bank has, so this was paid in cash or inside another payment" % _r(ctr_upi))
                    if all_in else "the counter sheet has that much more cash and that much less UPI, so it was paid in cash"))
                res["p4"]["ours_only"] = [x for x in res["p4"]["ours_only"] if x is not o]
                continue
            if now < deadline:
                notes.append("₹%s (%s, %s) is not in the bank yet — still to reach it; tomorrow's file." % (_r(o["amount_p"]), who, o["how"]))
            else:
                flag("not_in_bank:%s:%d" % (o.get("clinic_id") or "", o["amount_p"]), "not_in_bank", o["amount_p"],
                     "₹%s (%s, %s) never reached the ICICI account — two banking days have passed. Looks like portal "
                     "money, a card, or a UPI to another phone that was not recorded." % (_r(o["amount_p"]), who, o["how"]),
                     owner=True)

    if phy is not None and (phy["cash_p"] or phy["upi_p"]):
        notes.append("Physiotherapy ₹%s cash + ₹%s UPI is kept out of this match (its own table)." % (_r(phy["cash_p"]), _r(phy["upi_p"])))
    fl = float_day(con, d)
    if fl is not None:
        short = fl["standing_p"] - fl["kept_p"]
        notes.append("The float was kept aside at ₹%s%s — it is not part of the day's money." % (
            _r(fl["kept_p"]), (" (₹%s short of ₹%s)" % (_r(short), _r(fl["standing_p"]))) if short > 0 else ""))
    dayword = dt.date.fromisoformat(d).strftime("%A %d-%b")
    if not flags and res.get("handed_p"):                # S641: only the counter-vs-Docterz difference, and the day check has it
        res["verdict"] = "day_check"
        res["lines"] = ["%s: the counter sheet has ₹%s %s than Docterz — see the day check, patient by patient. Nothing else to do here."
                        % (dayword, _r(abs(res["handed_p"])), "more" if res["handed_p"] > 0 else "less")]
    elif not flags:
        res["verdict"] = "nothing_to_do"
        res["lines"] = [("%s: the counter sheet and Docterz agree; the bank part stands on the bank's SMS (%s) until the MPR comes. "
                         "Nothing to do." % (dayword, standin["label"])) if (standin is not None and standin.get("source") == "sms") else   # S562
                        ("%s: the counter sheet and Docterz agree; the bank part stands on the POS total (%s). Nothing to do."
                         % (dayword, standin["label"])) if standin is not None else                       # S496
                        ("%s: the counter sheet, Docterz and the bank agree. Nothing to do." % dayword) if bank_known else
                        ("%s: the counter sheet and Docterz agree. The bank's file has not come yet -- it is matched when it "
                         "comes. Nothing to do now." % dayword)]                                          # S511 (F-796)
    else:
        res["verdict"] = "flags"
        tot = next((f for f in flags if f["code"] == "total_diff"), None)
        if tot is not None and len(flags) == 1:
            res["lines"] = ["%s: the counter sheet has ₹%s %s than Docterz. Everything else matches or is explained."
                            % (dayword, _r(abs(tot["amount_p"])), "more" if tot["amount_p"] > 0 else "less")]
        else:
            n = len(flags)
            res["lines"] = ["%s: %d thing%s need%s a person. Everything else matches or is explained." % (dayword, n, "s" if n > 1 else "", "" if n > 1 else "s")]
    if res.get("handed_p") and res["verdict"] == "flags":           # S641
        res["lines"][0] += " The counter sheet's ₹%s difference with Docterz is on the day check, patient by patient." % _r(abs(res["handed_p"]))
    return res


_HEAD = {"consult": "consultation", "xray": "X-ray", "proc": "procedures + dressing"}
_HEAD_SHORT = {"consult": "Consult", "xray": "X-ray", "proc": "Proc + dress"}
_TENDER = {"cash": "cash", "upi": "UPI", "card": "card"}


def _s641_day_check():
    """S641: True when day_check.py is beside this file (it then names the counter-vs-Docterz difference itself)."""
    try:
        import day_check                         # noqa: F401,PLC0415
        return True
    except Exception:                            # noqa: BLE001
        return False


BANK_CODES = ("not_in_bank", "bank_extra", "mpr_missing", "mpr_rejected", "sms_diff", "pos_diff")


def bank_part(con, d, u=None):
    """S641 (the owner, 24-Oct: "all can see the bank arrival part as it was existing"): Morning match's bank words for one
    day, for the day check page -- the bank line, the money still on its way, and the bank's flags. Pure read."""
    m = match_day(con, d)
    if not m.get("p1"):
        return None
    waiting = [n for n in m["notes"] if "not in the bank yet" in n]
    if m["bank_known"] and not m.get("expected_bank_p") and not m["bank_p"]:
        line = "No online payments this day."
    elif m["bank_known"]:
        oo = m["p4"]["ours_only"]
        line = "Bank: ₹%s received of ₹%s online%s." % (_r(m["bank_p"]), _r(m.get("expected_bank_p")),
                                                        ("; ₹%s still on its way (%d payment%s)" % (_r(sum(o["amount_p"] for o in oo)), len(oo),
                                                                                                   "s" if len(oo) != 1 else "")) if oo else "")
        line += _sms_after_mpr(con, d, u or {})
    elif m.get("standin") and m["standin"].get("source") == "sms":
        line = "Bank SMS %s: ₹%s credited — the bank's MPR mail has not come yet; this figure stands until it does." % (
            m["standin"].get("sms_at") or "", _r(m["standin"]["amount_p"]))
    elif m.get("standin"):
        line = "Bank: %s. POS total ₹%s stands in for the bank's statement; Docterz expects ₹%s online." % (
            m["standin"]["label"], _r(m["standin"]["amount_p"]), _r(m.get("expected_bank_p")))
    else:
        _sp = _sms_early_p(con, d)
        line = (("Bank SMS this morning: ₹%s credited to the clinic account — the early figure; the bank file (MPR) has not "
                 "arrived yet, so the match waits for it." % _r(_sp)) if _sp is not None else
                "Bank: the file for this day has not arrived yet (%s)." % m["bank_state"].replace("_", " "))
    flags = [f for f in m["flags"] if f["code"] in BANK_CODES]
    return dict(line=line, waiting=waiting, flags=flags)


# ---------------------------------------------------------------- flags that persist
def sync_flags(con, d, m):
    """Upsert the computed flags for the day; a flag whose cause has gone from the data is
    marked 'cleared' (never deleted -- the record that it was raised stays)."""
    _ensure(con)
    now = _stamp()
    have = {r["key"]: r for r in con.execute("SELECT * FROM clinic_money_flag WHERE business_date=?", (d,))}
    seen = set()
    for f in m["flags"]:
        seen.add(f["key"])
        r = have.get(f["key"])
        if r is None:
            con.execute("INSERT INTO clinic_money_flag (business_date, key, code, amount_p, text, owner, status, created_at) "
                        "VALUES (?,?,?,?,?,?,'open',?)", (d, f["key"], f["code"], f["amount_p"], f["text"], 1 if f["owner"] else 0, now))
        else:
            if r["status"] == "cleared":
                con.execute("UPDATE clinic_money_flag SET status='open', text=?, owner=? WHERE id=?",
                            (f["text"], 1 if f["owner"] else 0, r["id"]))
            elif r["text"] != f["text"] or bool(r["owner"]) != f["owner"]:
                con.execute("UPDATE clinic_money_flag SET text=?, owner=? WHERE id=?",
                            (f["text"], 1 if (f["owner"] or r["owner"]) else 0, r["id"]))
    for k, r in have.items():
        if k not in seen and r["status"] not in ("reconciled", "cleared"):
            con.execute("UPDATE clinic_money_flag SET status='cleared', reconciled_at=?, reconciled_by='the data' WHERE id=?", (now, r["id"]))
    con.commit()
    return list(con.execute("SELECT * FROM clinic_money_flag WHERE business_date=? ORDER BY owner DESC, id", (d,)))


def money_sync(con, days=10, today=None, now=None):
    """S1358 (cron # S1358_MONEY_SYNC, 11:10 daily): the last days' bank part matched again and its flags written -- since the day check
    (S641) took the morning over nobody opens the match card, so money that never landed reached nobody. Also every day that
    still has an open bank flag. A day without its sheet, its Docterz day or its bank file is left alone. -> [(day, open flags)]"""
    _ensure(con)
    t = dt.date.fromisoformat(today) if today else _now().date()
    lst = {(t - dt.timedelta(days=i)).isoformat() for i in range(1, int(days) + 1)}
    lst |= {r[0] for r in con.execute("SELECT DISTINCT business_date FROM clinic_money_flag WHERE code IN ('not_in_bank','bank_extra') "
                                      "AND status NOT IN ('reconciled','cleared')")}
    out = []
    for d in sorted(lst):
        m = match_day(con, d, now=now)
        if m.get("p1") and m.get("bank_known"):
            rows = sync_flags(con, d, m)
            out.append((d, sum(1 for r in rows if r["status"] not in ("reconciled", "cleared"))))
    return out


def day_state(con, d):
    _ensure(con)
    return con.execute("SELECT * FROM clinic_money_day WHERE business_date=?", (d,)).fetchone()


def owner_queue(con):
    """Exactly the four things: unexplained (checker agreed it cannot be explained), maker/checker
    disagreement, money that never lands, a sheet unfilled after the day has passed."""
    _ensure(con)
    return list(con.execute(
        "SELECT * FROM clinic_money_flag WHERE status='to_owner' OR (owner=1 AND status IN ('open','explained','cannot')) "
        "ORDER BY business_date DESC, id"))


# ---------------------------------------------------------------- the counter sheet's blocks
def register_blocks(con, d, u):
    """HTML rendered INTO the counter sheet (clinic_register.py calls this): the other-UPI box and,
    when a float is in use, the float count.  Both post to routes in this module and come back."""
    _ensure(con)
    return _pos_block(con, d, "register") + _other_upi_block(con, d) + _float_block(con, d)


def _pos_block(con, d, back):
    """S496: the ONE optional figure -- the POS machine's UPI total -- drawn into the counter sheet and the
    morning-match card ONLY while that day's bank statement is missing after its expected time, or while a
    figure already typed for it is waiting / standing (bank_standin.day).  Roman Hindi, for the desk.
    Fail-soft: without the module, or on any fault, nothing is drawn and the page is today's page."""
    try:
        import bank_standin                                      # noqa: PLC0415
        s = bank_standin.day(con, _unit, d, now=_now())
        if not s.get("show"):
            return ""
        rs = bank_standin.rupees
    except Exception:                            # noqa: BLE001
        return ""
    day_w = _human(d)
    conf, typed, rej = s.get("confirmed"), s.get("typed"), s.get("rejected")
    lines = []
    if conf is not None:
        lines.append("<p class='verdict all_agree'>✓ POS total ₹ %s — Dr Manoj ne haan kar di. Bank ki report aane tak yahi gina jayega.</p>"
                     % rs(conf["amount_p"]))
    elif typed is not None:
        lines.append("<p class='verdict waiting_bank'>POS total ₹ %s likha hai (%s, %s) — Dr Manoj ki haan baaki. Tab tak kuch nahi badla.</p>"
                     % (rs(typed["amount_p"]), _esc(typed["typed_by"]), _esc(str(typed["typed_at"])[11:16])))
    elif rej is not None:
        lines.append("<p class='verdict all_differ'>Dr Manoj ne ₹ %s wala total nahi maana%s. POS machine dobara dekh kar likho.</p>"
                     % (rs(rej["amount_p"]), (" — “%s”" % _esc(rej["note"])) if rej.get("note") else ""))
    form = ""
    if s.get("offer"):
        if typed is not None:
            intro = "<p class='mut'>Galat number likh diya? Sahi total likh kar “Dobara likho” dabao.</p>"
        elif rej is not None:
            intro = ""
        else:
            intro = ("<p class='mut'>%s ki bank report abhi tak nahi aayi. POS machine se us din ka UPI total dekh kar yahan likh do — "
                     "sirf yeh ek number. Dr Manoj ke haan karne par hi gina jayega.</p>" % day_w)
        form = """%s
        <form method="post" action="/finance/clinic/money/%s/pos-total"><input type="hidden" name="back" value="%s">
        <table class="grid entry"><tbody>
          <tr><th class="sec">%s ka UPI total (₹) <span class="hint">POS machine se · zaroori nahi</span></th>
              <td><input name="amount" inputmode="decimal" autocomplete="off" class="amt" placeholder="0" value="%s"></td></tr>
        </tbody></table>
        <button type="submit" class="save">%s</button></form>""" % (intro, d, _esc(back), day_w,
                                                                 rs(typed["amount_p"]).replace(",", "") if typed is not None else "",
                                                                 "Dobara likho" if (typed is not None or rej is not None) else "Save")
    return """
      <details class="card" id="postotal" open><summary>Bank ki report nahi aayi — POS machine ka UPI total <span class="hint">(zaroori nahi)</span></summary>
        %s%s
      </details>""" % ("".join(lines), form)


def _other_upi_block(con, d):
    rows = other_upi_rows(con, d)
    dayrow = other_upi_day(con, d)
    reason = dayrow["reason"] if dayrow is not None else "just_one"
    phones = _remembered(con, "phone")
    apps = _remembered(con, "app")
    listed = []
    for r in rows:
        listed.append("<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;border:2px solid #8a9aa6;border-radius:9px;padding:10px;margin:8px 0;background:#fff'>"
                      "<span><b>&#8377; %s</b> &middot; %s &middot; %s%s</span>"
                      "<form method='post' action='/finance/clinic/money/%s/other-upi' class='inline noprint' style='margin:0'>"
                      "<input type='hidden' name='del' value='%d'><button type='submit' class='clear' style='padding:6px 12px;margin:0'>remove</button></form></div>"
                      % (_r(r["amount_p"]), _esc(r["app"] or "UPI"), _esc(r["phone"] or "—"),
                         (" &middot; bill " + _esc(r["bill_no"])) if r["bill_no"] else "", d, r["id"]))
    total = sum(r["amount_p"] for r in rows)
    table = ""
    if rows:
        table = ("%s<p class='verdict all_agree'>&#8377; %s to another UPI today &mdash; kept out of the bank match.</p>"
                 % ("".join(listed), _r(total)))
    radios = "".join(
        "<label class='radio' style='display:block;margin:4px 0'><input type='radio' name='reason' value='%s'%s> %s <span class='hint'>(%s)</span></label>"
        % (code, " checked" if code == reason else "", en, hi) for code, en, hi in OUTAGE_REASONS)
    return """
      <details class="card" id="otherupi"%s><summary>ICICI UPI not working? &rarr; Paid to another UPI%s</summary>
        <p class="mut">ICICI QR nahi chala aur payment kisi aur phone / app par aaya? Yahan likho. Sirf amount zaroori hai.</p>
        %s
        <form method="post" action="/finance/clinic/money/%s/other-upi">
        <table class="grid entry"><tbody>
          <tr><th class="sec">Amount <span class="hint">(zaroori)</span></th>
              <td><input name="amount" inputmode="numeric" pattern="[0-9]*" autocomplete="off" class="amt" placeholder="0"></td></tr>
          <tr><th class="sec">App</th><td><input name="app" list="upiapps" class="note" placeholder="PhonePe / Google Pay / Paytm" value="%s">
              <datalist id="upiapps">%s</datalist></td></tr>
          <tr><th class="sec">Whose phone</th><td><input name="phone" list="upiphones" class="note" placeholder="e.g. Shivani ka phone" value="%s">
              <datalist id="upiphones">%s</datalist></td></tr>
          <tr><th class="sec">Bill no. <span class="hint">(optional)</span></th><td><input name="bill_no" class="note" inputmode="numeric" placeholder="Docterz bill"></td></tr>
          <tr><th class="sec">Today, ICICI UPI was</th><td class="radios">%s</td></tr>
        </tbody></table>
        <button type="submit" class="save">%s</button>
        </form>
      </details>""" % (" open" if rows else "", (" · &#8377; %s recorded" % _r(total)) if rows else "", table, d, _esc(apps[0]) if apps else "", "".join("<option value='%s'>" % _esc(a) for a in list(dict.fromkeys(apps + list(UPI_APPS)))),
                   _esc(phones[0]) if phones else "", "".join("<option value='%s'>" % _esc(p) for p in phones), radios,
                   "+ add another" if rows else "Add this payment")


def _float_block(con, d):
    """S252: ZERO taps on a normal day.  The card states what to keep aside and what to hand over;
    "poora rakha" is already the answer.  Only when the full float could not be kept do three boxes
    open (?float=short).  Change requests are three buttons."""
    standing = float_standing_p(con, d)
    if not standing:
        return ""
    row = float_day(con, d)
    open_p = float_open_p(con, d)
    comp = float_composition(con)
    try:
        import clinic_register                                   # noqa: PLC0415
        coll = clinic_register.expected_cash_p(con, d)
    except Exception:                            # noqa: BLE001
        coll = None
    hand = None if coll is None else coll + open_p - standing      # the hand-over WHEN the full float is kept
    words = _comp_words(comp, FLOAT_KEEP) or _comp_words(comp)
    line = "<p class='verdict'>Kal ke liye alag rakho: <b>%s</b> (₹ %s).%s</p>" % (
        words, _r(standing),
        (" Baaki <b>₹ %s</b> hand over karo." % _r(hand)) if hand is not None and hand >= 0 else
        (" (Aaj ki cash se ₹ %s ka float poora nahi hoga — jitna rakh sako rakho, neeche batao.)" % _r(standing) if hand is not None else ""))
    if open_p < standing and row is None:
        line += "<p class='mut'>Aaj float ₹ %s se shuru hua (₹ %s kam tha). Poora ₹ %s rakh sako to rakho.</p>" % (_r(open_p), _r(standing - open_p), _r(standing))
    expand = request.args.get("float") == "short"
    status = ""
    if row is not None:
        short = standing - row["kept_p"]
        if short <= 0:
            status = "<p class='verdict all_agree'>✓ Poora ₹ %s alag rakha — %s, %s.</p>" % (_r(row["kept_p"]), _esc(row["by_whom"]), _esc(row["at"][11:16]))
        else:
            status = ("<p class='verdict waiting_bank'>₹ %s rakha — ₹ %s kam. Dr Manoj / Dr Bhawna ko pata chal gaya; agle din mil jayega.</p>"
                      % (_r(row["kept_p"]), _r(short)))
        if row["need"]:
            status += "<p class='mut'>Chutta maanga: <b>%s</b>%s</p>" % (_esc(row["need"]), " — ✓ mil gaya" if row["need_done"] else " — abhi milna baaki")
    if expand or (row is not None and standing - row["kept_p"] > 0):
        boxes = "".join("<tr><th class='sec'>₹ %d</th><td><input name='%s' value='%s' inputmode='numeric' pattern='[0-9]*' autocomplete='off' class='amt'></td>"
                        "<td class='mut'>poora: %d</td></tr>"
                        % (rs, k, _esc("" if row is None else (row[k] or "")), comp.get(k, 0)) for rs, k in FLOAT_KEEP)
        form = """<form method="post" action="/finance/clinic/money/%s/float"><input type="hidden" name="mode" value="short">
          <p class="mut">Kitne note rakh paaye? (sirf yeh teen)</p>
          <table class="grid entry"><thead><tr><th>Note</th><th>Kitne rakhe</th><th></th></tr></thead><tbody>%s</tbody></table>
          <button type="submit" class="save">Save — itna rakha</button></form>""" % (d, boxes)
    else:
        form = ("<p class='navrow'><a class='btn' href='/finance/clinic/register/%s?float=short#float'>Nahi — poora nahi rakh paaye</a></p>" % d
                if row is None else "")
    chg = "".join("<form method='post' action='/finance/clinic/money/%s/float' class='inline'><input type='hidden' name='mode' value='need'>"
                  "<input type='hidden' name='need' value='%s'><button type='submit' class='clear'>₹%d ke note chahiye</button></form>"
                  % (d, k, rs) for rs, k in FLOAT_KEEP)
    fold_open = " open" if (expand or (row is not None and (standing - row["kept_p"] > 0 or (row["need"] and not row["need_done"])))) else ""
    fold_line = "Float — alag rakho %s%s" % (words, (" · hand over &#8377; %s" % _r(hand)) if hand is not None and hand >= 0 else "")
    return """
      <details class="card" id="float"%s><summary>%s</summary>
        %s%s%s
        <p class="mut" style="margin-top:12px">Chutta kam pad raha hai? Ek tap:</p>%s
        <p class="hint">Yeh ₹ %s din ki kamai ka hissa nahi hai — sirf chutta. Kuch nahi karna agar poora rakha.</p>
      </details>""" % (fold_open, fold_line, line, status, form, chg, _r(standing))


@bp.route("/finance/clinic/money/<date>/other-upi", methods=["POST"])
def post_other_upi(date):
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return err
    if not _iso_ok(date):
        return _shell("Not a date", "<div class='card'><h2>Not a date.</h2></div>"), 400
    con = _db()
    _ensure(con)
    who, now = u.get("user", ""), _stamp()
    back = redirect("/finance/clinic/register/%s#otherupi" % date)
    if request.form.get("del"):
        try:
            rid = int(request.form.get("del"))
        except ValueError:
            return back
        before = con.execute("SELECT * FROM clinic_other_upi WHERE id=? AND business_date=?", (rid, date)).fetchone()
        if before is not None:
            con.execute("DELETE FROM clinic_other_upi WHERE id=?", (rid,))
            con.commit()
            _audit_safe(con, "clinic_other_upi", rid, "delete", dict(before), None, who)
        return back
    amt, e = _paise(request.form.get("amount"))
    if e or not amt:
        return _shell("Other UPI", "<div class='card'><div class='bad'><b>Nothing was saved.</b> The amount is the one thing that is "
                      "needed%s.</div><p class='navrow'><a class='btn' href='/finance/clinic/register/%s#otherupi'>back</a></p></div>"
                      % ((" — " + e) if e else "", date)), 400
    reason = request.form.get("reason") or "just_one"
    if reason not in [c for c, _e, _h in OUTAGE_REASONS]:
        reason = "just_one"
    cur = con.execute("INSERT INTO clinic_other_upi (business_date, amount_p, phone, app, bill_no, note, entered_by, entered_at) "
                      "VALUES (?,?,?,?,?,?,?,?)",
                      (date, amt, (request.form.get("phone") or "").strip()[:60], (request.form.get("app") or "").strip()[:40],
                       (request.form.get("bill_no") or "").strip()[:30], (request.form.get("note") or "").strip()[:200], who, now))
    if other_upi_day(con, date) is None:
        con.execute("INSERT INTO clinic_other_upi_day (business_date, reason, by_whom, at) VALUES (?,?,?,?)", (date, reason, who, now))
    else:
        con.execute("UPDATE clinic_other_upi_day SET reason=?, by_whom=?, at=? WHERE business_date=?", (reason, who, now, date))
    con.commit()
    _audit_safe(con, "clinic_other_upi", cur.lastrowid, "insert", None, dict(amount_p=amt, reason=reason), who)
    return back


@bp.route("/finance/clinic/money/<date>/pos-total", methods=["POST"])
def post_pos_total(date):
    """S496: the POS machine's UPI total for a day whose bank statement has not come.  A staff figure changes
    nothing until Dr Manoj confirms it; his own stands at once.  One number.  No money row is written."""
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return err
    if not _iso_ok(date):
        return _shell("Not a date", "<div class='card'><h2>Not a date.</h2></div>"), 400
    con = _db()
    _ensure(con)
    who = u.get("user", "")
    here = "/finance/clinic/%s/%s#postotal" % ("match" if request.form.get("back") == "match" else "register", date)
    try:
        import bank_standin                                      # noqa: PLC0415
    except Exception:                            # noqa: BLE001
        return redirect(here)
    amt, e = _paise(request.form.get("amount"))
    if e or amt is None:
        return _shell("POS total", "<div class='card'><div class='bad'><b>Kuch save nahi hua.</b> Sirf ek number chahiye — POS machine ka "
                      "UPI total%s.</div><p class='navrow'><a class='btn' href='%s'>back</a></p></div>" % ((" — " + e) if e else "", here)), 400
    ok, code, row = bank_standin.type_figure(con, _unit, date, amt, who, owner=bank_standin.is_owner(con, u), now=_now())
    if not ok:
        why = {"bank_in": "Bank ki report aa chuki hai — ab POS total ki zaroorat nahi.",
               "not_due": "Bank ki report ka time abhi nahi nikla — abhi kuch likhne ki zaroorat nahi.",
               "already_confirmed": "Is din ka POS total Dr Manoj confirm kar chuke hain.",
               "future": "Yeh din abhi poora nahi hua.", "off": "Yeh box abhi band hai."}.get(code, "Kuch save nahi hua.")
        return _shell("POS total", "<div class='card'><div class='bad'>%s</div><p class='navrow'><a class='btn' href='%s'>back</a></p></div>"
                      % (why, here)), 409
    _audit_safe(con, "bank_standin", row["id"], "pos_total_" + code, None, dict(unit=_unit, date=date, amount_p=amt), who)
    return redirect(here)


@bp.route("/finance/clinic/money/<date>/float", methods=["POST"])
def post_float(date):
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return err
    if not _iso_ok(date):
        return _shell("Not a date", "<div class='card'><h2>Not a date.</h2></div>"), 400
    con = _db()
    _ensure(con)
    standing = float_standing_p(con, date)
    if not standing:
        return redirect("/finance/clinic/register/%s" % date)
    who, now = u.get("user", ""), _stamp()
    mode = request.form.get("mode") or "short"
    back = redirect("/finance/clinic/register/%s#float" % date)
    before = float_day(con, date)
    if mode == "need":                                        # a change request: one tap, no count needed
        key = request.form.get("need") or ""
        rs = next((r for r, k in FLOAT_NOTES if k == key), None)
        if rs is None:
            return back
        word = "₹%d ke note" % rs
        if before is None:
            comp = float_composition(con)
            con.execute("INSERT INTO clinic_float_day (business_date, %s, kept_p, open_p, standing_p, need, note, by_whom, at) "
                        "VALUES (?,%s,?,?,?,?,?,?,?)" % (",".join(FLOAT_KEYS), ",".join("?" * len(FLOAT_KEYS))),
                        [date] + [comp.get(k, 0) for k in FLOAT_KEYS] + [standing, float_open_p(con, date), standing, word, "", who, now])
        else:
            need = before["need"]
            if word not in need:
                need = (need + ", " + word) if need else word
            con.execute("UPDATE clinic_float_day SET need=?, need_done='', by_whom=?, at=? WHERE business_date=?", (need, who, now, date))
        con.commit()
        _audit_safe(con, "clinic_float_day", date, "need", None, dict(need=word), who)
        return back
    vals = {k: 0 for k in FLOAT_KEYS}
    comp = float_composition(con)
    if mode == "intact":
        vals.update({k: comp.get(k, 0) for k in FLOAT_KEYS})
    else:
        for _rs, k in FLOAT_KEEP:
            raw = (request.form.get(k) or "").strip()
            if raw == "":
                continue
            if not raw.isdigit():
                return _shell("The float", "<div class='card'><div class='bad'><b>Nothing was saved.</b> Whole numbers of notes only.</div>"
                              "<p class='navrow'><a class='btn' href='/finance/clinic/register/%s?float=short#float'>back</a></p></div>" % date), 400
            vals[k] = int(raw)
    kept = sum(rs * 100 * vals[k] for rs, k in FLOAT_NOTES)
    if kept > standing:
        kept = standing                                       # more than the float is the day's cash, not the float
    open_p = float_open_p(con, date)
    need = before["need"] if before is not None else ""
    if before is None:
        con.execute("INSERT INTO clinic_float_day (business_date, %s, kept_p, open_p, standing_p, need, note, by_whom, at) "
                    "VALUES (?,%s,?,?,?,?,?,?,?)" % (",".join(FLOAT_KEYS), ",".join("?" * len(FLOAT_KEYS))),
                    [date] + [vals[k] for k in FLOAT_KEYS] + [kept, open_p, standing, need, "", who, now])
    else:
        con.execute("UPDATE clinic_float_day SET %s, kept_p=?, open_p=?, standing_p=?, by_whom=?, at=? WHERE business_date=?"
                    % ",".join("%s=?" % k for k in FLOAT_KEYS),
                    [vals[k] for k in FLOAT_KEYS] + [kept, open_p, standing, who, now, date])
    try:
        exp = expected_handover_p(con, date)
        if exp is not None and _table(con, "clinic_drawer_day"):
            con.execute("UPDATE clinic_drawer_day SET expected_p=? WHERE business_date=?", (exp, date))
    except Exception:                            # noqa: BLE001
        pass
    con.commit()
    _audit_safe(con, "clinic_float_day", date, "update" if before is not None else "insert",
                dict(before) if before is not None else None, dict(kept_p=kept, mode=mode), who)
    return back


# ---------------------------------------------------------------- THE STAFF CARD
def _is_named_checker(con, u):
    return (u.get("user") or "").strip().lower() == checker_name(con)


def _is_clinic_checker(u):
    return "checker" in (u.get("roles") or [])


MATCH_FROM = "2026-10-01"          # S511: no staff screen shows a day before this (D687); setting clinic_money.match_from moves it later


def waiting_days(con, named, today=None):
    """S511 (the owner's list, S302 close: 'Morning match lists the October days still waiting for a first pass, oldest first'):
    every working day from MATCH_FROM to yesterday that had a clinic day (Docterz lines or a counter sheet) and is still open --
    and, for the named checker, the days waiting for his check. [(iso, word)], oldest first."""
    today = today or _now().date()
    start = max(MATCH_FROM, _setting(con, "clinic_money.match_from", MATCH_FROM) or MATCH_FROM)
    days = set()
    if _table(con, "clinic_day_line"):
        days |= {r[0] for r in con.execute("SELECT DISTINCT business_date FROM clinic_day_line WHERE business_date>=? AND business_date<?",
                                           (start, today.isoformat()))}
    if _table(con, "clinic_register_day"):
        days |= {r[0] for r in con.execute("SELECT business_date FROM clinic_register_day WHERE business_date>=? AND business_date<?",
                                           (start, today.isoformat()))}
    st = {r["business_date"]: r for r in con.execute("SELECT * FROM clinic_money_day WHERE business_date>=?", (start,))}
    out = []
    for d in sorted(days):
        if not _iso_ok(d) or dt.date.fromisoformat(d).weekday() == 6:
            continue
        r = st.get(d)
        if r is None or r["status"] == "open":
            out.append((d, "pehli jaanch baaki"))
        elif named and r["status"] == "maker_done":
            out.append((d, "aapki jaanch baaki (pehli jaanch: %s)" % (r["maker"] or "-")))
    return out


@bp.route("/finance/clinic/match")
def match_index():
    """S511: the days still waiting for this person, oldest first -- one day goes straight to it; none goes to yesterday."""
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return _shell("Morning match", _denied())
    con = _db()
    _ensure(con)
    if _is_clinic_checker(u) and not _is_named_checker(con, u):
        return redirect("/finance/clinic/money")
    wait = waiting_days(con, _is_named_checker(con, u))
    if len(wait) == 1:
        return redirect("/finance/clinic/match/%s" % wait[0][0])
    if not wait:
        y = (_now().date() - dt.timedelta(days=1)).isoformat()
        return redirect("/finance/clinic/match/%s" % y)
    items = "".join("<li><a class='btn' href='/finance/clinic/match/%s'>%s</a> <span class='mut'>%s</span></li>"
                    % (d, _esc(dt.date.fromisoformat(d).strftime("%A %d-%b")), _esc(w)) for d, w in wait)
    return _shell("Morning match", "<div class='card'><h2>Ye din abhi baaki hain — sabse purana pehle</h2>"
                  "<p class='mut'>%d din. Pehle wale din se shuru kijiye.</p><ul style='list-style:none;padding:0;line-height:2.4'>%s</ul></div>"
                  % (len(wait), items))


@bp.route("/finance/clinic/match/<date>", methods=["GET", "POST"])
def match_card(date):
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return _shell("Morning match", _denied())
    if not _iso_ok(date):
        return _shell("Morning match", "<div class='card'><h2>Not a date.</h2></div>")
    con = _db()
    _ensure(con)
    who, now = u.get("user", ""), _stamp()
    named = _is_named_checker(con, u)
    msg = ""
    if request.method == "POST":
        msg = _match_post(con, date, u, named, who, now)
    m = match_day(con, date)
    rows = sync_flags(con, date, m)
    st = day_state(con, date)
    return _shell("Morning match — %s" % _human(date), _match_html(con, date, u, named, m, rows, st, msg))


def _match_post(con, date, u, named, who, now):
    f = request.form
    act = f.get("act") or ""
    st = day_state(con, date)
    if act == "answer":                                  # maker answers one flag
        try:
            fid = int(f.get("flag"))
        except (TypeError, ValueError):
            return "<div class='bad'>Which flag?</div>"
        r = con.execute("SELECT * FROM clinic_money_flag WHERE id=? AND business_date=?", (fid, date)).fetchone()
        if r is None or r["status"] in ("reconciled", "cleared"):
            return "<div class='bad'>That flag is no longer open.</div>"
        text = (f.get("explanation") or "").strip()[:400]
        cannot = f.get("cannot") == "1"
        if not cannot and not text:
            return "<div class='bad'><b>Nothing was saved.</b> Write what happened, or press <i>Cannot explain</i>.</div>"
        con.execute("UPDATE clinic_money_flag SET status=?, explanation=?, explained_by=?, explained_at=? WHERE id=?",
                    ("cannot" if cannot else "explained", text, who, now, fid))
        con.commit()
        _audit_safe(con, "clinic_money_flag", fid, "answer", None, dict(status="cannot" if cannot else "explained", by=who), who)
        return "<div class='ok'>Saved.</div>"
    if act == "verdict":                                 # the checker's word on one flag
        if not named:
            return "<div class='bad'>Only the checker (%s) decides this.</div>" % _esc(checker_name(con))
        try:
            fid = int(f.get("flag"))
        except (TypeError, ValueError):
            return "<div class='bad'>Which flag?</div>"
        r = con.execute("SELECT * FROM clinic_money_flag WHERE id=? AND business_date=?", (fid, date)).fetchone()
        if r is None or r["status"] in ("reconciled", "cleared"):
            return "<div class='bad'>That flag is no longer open.</div>"
        word = f.get("word") or ""
        if word == "agree":
            if r["status"] == "explained" and not r["owner"]:
                new = "reconciled"
            else:
                new = "to_owner"                        # agreed it cannot be explained, or an owner-level flag
            con.execute("UPDATE clinic_money_flag SET status=?, checker_word='agree', checker_by=?, checker_at=?, "
                        "reconciled_by=CASE WHEN ?='reconciled' THEN ? ELSE reconciled_by END, "
                        "reconciled_at=CASE WHEN ?='reconciled' THEN ? ELSE reconciled_at END WHERE id=?",
                        (new, who, now, new, who, new, now, fid))
        elif word == "disagree":
            con.execute("UPDATE clinic_money_flag SET status='to_owner', checker_word='disagree', checker_by=?, checker_at=? WHERE id=?",
                        (who, now, fid))
        else:
            return "<div class='bad'>Agree or disagree.</div>"
        con.commit()
        _audit_safe(con, "clinic_money_flag", fid, "verdict", None, dict(word=word, by=who), who)
        return "<div class='ok'>Saved.</div>"
    if act == "pass1":
        if st is not None and st["status"] != "open":
            return "<div class='bad'>The first pass is already done for this day.</div>"
        m = match_day(con, date)
        rows = sync_flags(con, date, m)
        if any(r["status"] == "open" and not r["owner"] for r in rows):
            return "<div class='bad'><b>Not yet.</b> Answer every flag first — a line each, or <i>Cannot explain</i>.</div>"
        if named:                                        # the checker made the first pass: the day closes on it
            for r in rows:
                if r["status"] == "cannot" or (r["owner"] and r["status"] in ("open", "explained", "cannot")):
                    con.execute("UPDATE clinic_money_flag SET status='to_owner', checker_word='one pass', checker_by=?, checker_at=? WHERE id=?", (who, now, r["id"]))
                elif r["status"] == "explained":
                    con.execute("UPDATE clinic_money_flag SET status='reconciled', checker_word='one pass', checker_by=?, checker_at=?, "
                                "reconciled_by=?, reconciled_at=? WHERE id=?", (who, now, who, now, r["id"]))
            con.execute("INSERT OR REPLACE INTO clinic_money_day (business_date, status, maker, maker_at, checker, checker_at, one_pass, closed_at) "
                        "VALUES (?,?,?,?,?,?,1,?)", (date, "closed", who, now, who, now, now))
            con.commit()
            _audit_safe(con, "clinic_money_day", date, "close_one_pass", None, dict(by=who), who)
            return ("<div class='ok'><b>Day closed on one pass — %s.</b> Anything you could not explain has gone to Dr Manoj. %s</div>"   # S1695: back to his list
                    % (_esc(who), "<a class='btn' href='/finance/aaj'>&larr; Aaj ka kaam</a>"
                       "<script>setTimeout(function(){location.href='/finance/aaj';},2500);</script>" if who != "manoj" else ""))
        con.execute("INSERT OR REPLACE INTO clinic_money_day (business_date, status, maker, maker_at, checker, checker_at, one_pass, closed_at) "
                    "VALUES (?,?,?,?,'','',0,'')", (date, "maker_done", who, now))
        con.commit()
        _audit_safe(con, "clinic_money_day", date, "pass1", None, dict(by=who), who)
        return "<div class='ok'><b>First pass done.</b> %s will check it.</div>" % _esc(checker_name(con).capitalize())
    if act == "pass2":
        if not named:
            return "<div class='bad'>Only the checker (%s) closes the day.</div>" % _esc(checker_name(con))
        if st is None or st["status"] != "maker_done":
            return "<div class='bad'>The first pass has not been done yet — do it yourself and the day closes on one pass.</div>"
        m = match_day(con, date)
        rows = sync_flags(con, date, m)
        if any(r["status"] in ("open", "explained", "cannot") and not r["owner"] for r in rows):
            return "<div class='bad'><b>Not yet.</b> Give your word on every flag first.</div>"
        for r in rows:
            if r["owner"] and r["status"] in ("open", "explained", "cannot"):
                con.execute("UPDATE clinic_money_flag SET status='to_owner', checker_by=?, checker_at=? WHERE id=?", (who, now, r["id"]))
        con.execute("UPDATE clinic_money_day SET status='closed', checker=?, checker_at=?, closed_at=? WHERE business_date=?",
                    (who, now, now, date))
        con.commit()
        _audit_safe(con, "clinic_money_day", date, "pass2", None, dict(by=who), who)
        return ("<div class='ok'><b>Day closed.</b> Two passes: %s, then %s. %s</div>"                                              # S1695: back to his list
                % (_esc(st["maker"]), _esc(who), "<a class='btn' href='/finance/aaj'>&larr; Aaj ka kaam</a>"
                   "<script>setTimeout(function(){location.href='/finance/aaj';},2500);</script>" if who != "manoj" else ""))
    if act == "reopen":
        if not named:
            return "<div class='bad'>Only the checker reopens a day.</div>"
        con.execute("UPDATE clinic_money_day SET status='open', maker='', maker_at='', checker='', checker_at='', one_pass=0, closed_at='' "
                    "WHERE business_date=?", (date,))
        con.commit()
        return "<div class='ok'>Reopened. Both passes again.</div>"
    return "<div class='bad'>Nothing happened.</div>"


_STATUS_WORD = {"open": "needs an answer", "explained": "explained — waiting for the checker",
                "cannot": "could not be explained — waiting for the checker", "to_owner": "with Dr Manoj",
                "reconciled": "reconciled", "cleared": "cleared by the data"}


def _match_html(con, date, u, named, m, rows, st, msg):
    """S253: the answer first, the working folded.  The owner, 13-Sep: 'very taxing and cumbersome
    ... to understand your mathematics' -- so one sentence, the flags in plain words with their
    buttons, and everything else behind three collapsed lines."""
    d = dt.date.fromisoformat(date)
    prev, nxt = (d - dt.timedelta(days=1)).isoformat(), (d + dt.timedelta(days=1)).isoformat()
    status = st["status"] if st is not None else "open"
    who = u.get("user", "")
    verdict_cls = {"nothing_to_do": "all_agree", "flags": "all_differ", "not_filled": "not_entered", "waiting_docterz": "waiting_bank"}.get(m["verdict"], "")
    head = ["""
      <div class="card"><h2>Morning match — %s</h2>
        %s
        <p class="verdict %s" style="font-size:21px">%s</p>
        <p class="mut">%s</p>
        <p class="navrow noprint"><a class="btn" href="/finance/clinic/match/%s">&lsaquo; %s</a>
           <a class="btn" href="/finance/clinic/match/%s">%s &rsaquo;</a></p>
      </div>""" % (_human(date), msg, verdict_cls, _esc(" ".join(m["lines"])), _day_line(st, con),
                   prev, _human(prev), nxt, _human(nxt))]
    # flags -- the only thing that asks for a person
    live = [r for r in rows if r["status"] != "cleared"]
    if live:
        head.append("<div class='card'><h2>%s</h2>%s</div>" % (
            "Needs a person" if len(live) == 1 else "Needs a person (%d)" % len(live),
            "".join(_flag_html(r, named, status, who) for r in live)))
    head.append(_pos_block(con, date, "match"))            # S496: the one optional figure, only while the bank's statement is missing
    # the pass buttons
    head.append(_pass_html(con, date, named, status, st, live, who))
    # the working, folded
    if m["explained"]:
        head.append("<details class='card'><summary>Explained (%d) — nothing to do</summary><ul class='lines'>%s</ul></details>"
                    % (len(m["explained"]), "".join("<li>%s</li>" % _esc(e["text"]) for e in m["explained"])))
    waiting = [n for n in m["notes"] if "not in the bank yet" in n]
    other_notes = [n for n in m["notes"] if n not in waiting]
    if m.get("p1"):
        if m["bank_known"] and not m.get("expected_bank_p") and not m["bank_p"]:
            bank_line = "No online payments this day."
        elif m["bank_known"]:
            bank_line = "Bank: ₹%s received of ₹%s online%s." % (
                _r(m["bank_p"]), _r(m.get("expected_bank_p")),
                ("; ₹%s still on its way (%d payment%s)" % (_r(sum(o["amount_p"] for o in m["p4"]["ours_only"])), len(m["p4"]["ours_only"]),
                                                            "s" if len(m["p4"]["ours_only"]) != 1 else "")) if m["p4"]["ours_only"] else "")
        elif m.get("standin") and m["standin"].get("source") == "sms":   # S562: the bank's SMS stands by itself until the MPR comes
            bank_line = ("Bank SMS %s: ₹%s credited — the bank's MPR mail has not come yet; this figure stands until it does%s."
                         % (m["standin"].get("sms_at") or "", _r(m["standin"]["amount_p"]),
                            " (the MPR has not come at all so far)" if m["standin"].get("never") else ""))
        elif m.get("standin"):                                     # S496: the confirmed POS total stands where the bank would
            bank_line ="Bank: %s. POS total ₹%s stands in for the bank's statement; Docterz expects ₹%s online." % (
                m["standin"]["label"], _r(m["standin"]["amount_p"]), _r(m.get("expected_bank_p")))
        else:
            _sp = _sms_early_p(con, date)                          # S295: the morning SMS, when it came
            bank_line = (("Bank SMS this morning: ₹%s credited to the clinic account — the early figure; "
                          "the bank file (MPR) has not arrived yet, so the match waits for it." % _r(_sp))
                         if _sp is not None else
                         "Bank: the file for this day has not arrived yet (%s)." % _esc(m["bank_state"].replace("_", " ")))
        if m["bank_known"]:
            bank_line += _sms_after_mpr(con, date, u)              # S562: the SMS beside the MPR, both times; a difference for the owner only
        if waiting or (m["bank_known"] and m["p4"]["ours_only"]):
            head.append("<details class='card'><summary>Waiting for the bank (%d)</summary><p class='mut'>%s</p><ul class='lines mut'>%s</ul>"
                        "<p class='mut'>Money still on its way is not a flag; it becomes one only if it has not arrived after two banking days.</p></details>"
                        % (len(waiting), _esc(bank_line), "".join("<li>%s</li>" % _esc(n) for n in waiting)))
        else:
            head.append("<p class='mut' style='margin:6px 2px'>%s</p>" % _esc(bank_line))
        p1, p2, p3 = m["p1"], m["p2"], m["p3"]
        head.append("""<details class="card"><summary>Show the numbers</summary><table class="grid nums"><thead><tr><th></th><th class="r">Counter</th>
          <th class="r">Docterz</th><th class="r">Diff</th></tr></thead><tbody>
          <tr><th class="sec">Day's money<br><span class="hint">physio out</span></th><td class="r">%s</td><td class="r">%s</td><td class="r"><b>%s</b></td></tr>
          %s%s
          <tr><th class="sec">Bank expects</th><td class="r">—</td><td class="r">%s</td><td class="r"></td></tr>
          <tr><th class="sec">Bank has</th><td class="r">—</td><td class="r">%s</td><td class="r"><b>%s</b></td></tr>
          </tbody></table><p class="mut">Bank expects = Docterz online − other UPI (₹%s) − portal (Razorpay, by id). Bank: %s%s.</p>%s
          <p class="navrow noprint"><a class="btn" href="/finance/clinic/register/%s">the counter sheet</a>
           <a class="btn" href="/finance/clinic/day/%s">Docterz entries</a>
           <a class="btn" href="/finance/clinic/day/%s/mpr">bank MPR</a></p></details>""" % (
            _r(p1["counter_p"]), _r(p1["docterz_p"]), _diff(p1["diff_p"]),
            "".join("<tr><th class='sec'>%s</th><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%s</td></tr>"
                    % (_HEAD_SHORT[h], _r(a), _r(b), _diff(x)) for h, a, b, x in p2),
            "".join("<tr><th class='sec'>%s</th><td class='r'>%s</td><td class='r'>%s</td><td class='r'>%s</td></tr>"
                    % (_TENDER[t].capitalize(), _r(a), _r(b), _diff(x)) for t, a, b, x in p3),
            _r(m.get("expected_bank_p")),
            _r(m["bank_p"]) if m["bank_known"] else (("%s ₹%s" % ("SMS" if m["standin"].get("source") == "sms" else "POS", _r(m["standin"]["amount_p"])))
                                                     if m.get("standin") else "not yet"),      # S562: an SMS figure is never called a POS total
            _diff(m.get("bank_diff_p", 0)) if m["bank_known"] else (_diff(m.get("standin_diff_p", 0)) if m.get("standin") else ""),
            _r(m["other_upi_p"]), _esc(m["bank_state"].replace("_", " ") + ((" — " + m["standin"]["label"]) if m.get("standin") else "")),
            (" · %d paired, %d bank-only, %d ours-only" % (len(m["p4"]["pairs"]), len(m["p4"]["bank_only"]), len(m["p4"]["ours_only"]))) if m.get("p4") and m["bank_known"] else "",
            ("<ul class='lines mut'>%s</ul>" % "".join("<li>%s</li>" % _esc(n) for n in other_notes)) if other_notes else "",
            date, date, date))
    else:
        head.append("<p class='navrow noprint'><a class='btn' href='/finance/clinic/register/%s'>the counter sheet</a>"
                    "<a class='btn' href='/finance/clinic/day/%s'>Docterz entries</a></p>" % (date, date))
    return "".join(head)


def _diff(x):
    if not x:
        return "none"
    return "%s₹ %s" % ("+" if x > 0 else "−", _r(abs(x)))


def _day_line(st, con):
    if st is None or st["status"] == "open":
        return "First pass: reception (or %s when reception is away). Then %s checks." % (checker_name(con).capitalize(), checker_name(con).capitalize())
    if st["status"] == "maker_done":
        return "First pass done by %s at %s. Waiting for %s." % (_esc(st["maker"]), _esc(st["maker_at"]), checker_name(con).capitalize())
    if st["one_pass"]:
        return "Closed — one pass only, %s at %s." % (_esc(st["maker"]), _esc(st["closed_at"]))
    return "Closed — %s, then %s at %s." % (_esc(st["maker"]), _esc(st["checker"]), _esc(st["closed_at"]))


def _flag_html(r, named, day_status, who):
    cls = {"open": "f_open", "explained": "f_expl", "cannot": "f_cannot", "to_owner": "f_owner", "reconciled": "f_done"}.get(r["status"], "")
    out = ["<div class='flag %s'><p class='ftext'><b>%s</b>%s</p>" % (cls, _esc(r["text"]), (" <span class='pill'>Dr Manoj's</span>" if r["owner"] else ""))]
    if r["code"] == "total_diff" and r["status"] == "open":
        out.append("<p class='hint'>Counter sheet mein ₹%s %s hai — kya hua tha, ek line likho, ya <i>Cannot explain</i> dabao.</p>"
                   % (_r(abs(r["amount_p"])), "zyada" if r["amount_p"] > 0 else "kam"))
    out.append("<p class='mut'>%s%s%s</p>" % (
        _STATUS_WORD.get(r["status"], r["status"]),
        (" · %s: “%s”" % (_esc(r["explained_by"]), _esc(r["explanation"]))) if r["explanation"] else "",
        (" · checker %s: %s" % (_esc(r["checker_by"]), _esc(r["checker_word"]))) if r["checker_word"] else ""))
    if r["status"] == "open" and day_status == "open" and r["code"] != "not_filled":
        out.append("""<form method="post" class="answer"><input type="hidden" name="act" value="answer"><input type="hidden" name="flag" value="%d">
          <input name="explanation" class="note" maxlength="400" placeholder="What happened? (kya hua tha)">
          <button type="submit" class="save">Explained</button>
          <button type="submit" name="cannot" value="1" class="clear">Cannot explain</button></form>""" % r["id"])
    elif r["status"] == "open" and r["code"] == "not_filled":
        out.append("<p class='navrow'><a class='btn' href='/finance/clinic/register/%s'>fill the counter sheet</a></p>" % r["business_date"])
    if named and r["status"] in ("explained", "cannot") and day_status == "maker_done":
        out.append("""<form method="post" class="answer"><input type="hidden" name="act" value="verdict"><input type="hidden" name="flag" value="%d">
          <button type="submit" name="word" value="agree" class="save">Agree%s</button>
          <button type="submit" name="word" value="disagree" class="clear">Disagree — to Dr Manoj</button></form>"""
                   % (r["id"], " — reconciled" if (r["status"] == "explained" and not r["owner"]) else " — to Dr Manoj"))
    out.append("</div>")
    return "".join(out)


def _pass_html(con, date, named, status, st, live, who):
    open_left = [r for r in live if r["status"] == "open" and not r["owner"]]
    if status == "open":
        if named:
            label = "Close the day — one pass only (%s)" % who
            note = "Reception has not made the first pass. Yours closes the day and is marked <b>one pass only</b>."
        else:
            label = "First pass done"
            note = "Answer every flag, then press this. %s checks after you." % checker_name(con).capitalize()
        dis = " disabled" if open_left else ""
        return ("<div class='card'><form method='post'><input type='hidden' name='act' value='pass1'>"
                "<button type='submit' class='save'%s>%s</button></form><p class='mut'>%s%s</p></div>"
                % (dis, label, note, (" <b>%d flag%s still unanswered.</b>" % (len(open_left), "s" if len(open_left) > 1 else "")) if open_left else ""))
    if status == "maker_done":
        if named:
            waiting = [r for r in live if r["status"] in ("explained", "cannot") and not r["owner"]]
            dis = " disabled" if waiting else ""
            return ("<div class='card'><form method='post'><input type='hidden' name='act' value='pass2'>"
                    "<button type='submit' class='save'%s>Close the day — checked</button></form>"
                    "<p class='mut'>Give your word on every flag first.%s</p></div>"
                    % (dis, (" <b>%d waiting.</b>" % len(waiting)) if waiting else ""))
        return "<div class='card'><p class='mut'>First pass done. Waiting for %s.</p></div>" % checker_name(con).capitalize()
    reopen = ("<form method='post' class='inline'><input type='hidden' name='act' value='reopen'>"
              "<button type='submit' class='clear'>Reopen this day</button></form>") if named else ""
    return "<div class='card'><p class='verdict all_agree'>This day is closed.</p>%s</div>" % reopen


# ---------------------------------------------------------------- THE OWNER'S LINE
@bp.route("/finance/clinic/money", methods=["GET", "POST"])
def owner_page():
    u, err = _require("checker", unit=_unit)
    if err:
        return _shell("Clinic money", _denied())
    con = _db()
    _ensure(con)
    if _is_named_checker(con, u):                             # S252: the morning-match checker works the staff card, not this page
        return _shell("Clinic money", _denied())
    who, now = u.get("user", ""), _stamp()
    msg = ""
    if request.method == "POST":
        msg = _owner_post(con, u, who, now)
    ym = (request.args.get("m") or _now().strftime("%Y-%m"))[:7]
    return _shell("Clinic money — %s" % ym, _owner_html(con, ym, msg, u))


def _owner_post(con, u, who, now):
    f = request.form
    act = f.get("act") or ""
    if act.startswith("standin_"):                            # S496: the POS total standing in for a missing bank statement
        try:
            import bank_standin                                  # noqa: PLC0415
            msg = bank_standin.owner_post(con, f, who, bank_standin.is_owner(con, u), bank_standin.units_for_page(con, _unit), now=_now())
        except Exception as ex:                  # noqa: BLE001
            return "<div class='bad'>The POS-total step did not run (%s). Nothing changed.</div>" % _esc(str(ex)[:120])
        _audit_safe(con, "bank_standin", 0, act, None, dict(word=f.get("word") or "", id=f.get("id") or "", unit=f.get("unit") or "",
                                                           date=f.get("date") or "", amount=f.get("amount") or ""), who)
        return msg
    if act == "reconcile":
        try:
            fid = int(f.get("flag"))
        except (TypeError, ValueError):
            return "<div class='bad'>Which flag?</div>"
        r = con.execute("SELECT * FROM clinic_money_flag WHERE id=?", (fid,)).fetchone()
        if r is None:
            return "<div class='bad'>No such flag.</div>"
        con.execute("UPDATE clinic_money_flag SET status='reconciled', reconciled_by=?, reconciled_at=?, owner_note=? WHERE id=?",
                    (who, now, (f.get("quick") or f.get("note") or "").strip()[:300], fid))
        con.commit()
        _audit_safe(con, "clinic_money_flag", fid, "owner_reconciled", None, dict(by=who, note=(f.get("quick") or "")[:120]), who)
        return "<div class='ok'>Reconciled%s.</div>" % ((" — " + _esc(f.get("quick"))) if f.get("quick") else "")
    if act == "settle_upi":
        try:
            rid = int(f.get("row"))
        except (TypeError, ValueError):
            return "<div class='bad'>Which payment?</div>"
        con.execute("UPDATE clinic_other_upi SET settled_at=?, settled_by=?, settled_to=? WHERE id=? AND settled_at=''",
                    (now, who, (f.get("to") or who).strip()[:40], rid))
        con.commit()
        return "<div class='ok'>Marked settled.</div>"
    if act == "float_given":                                  # S252: one tap -- the top-up with the notes already worked out
        owed = float_owed(con)
        if owed is None:
            return "<div class='ok'>The float is already intact — nothing to give.</div>"
        vals = {k: owed["notes"].get(k, 0) for k in FLOAT_KEYS}
        amt = sum(rs * 100 * vals[k] for rs, k in FLOAT_NOTES) + owed["remainder_p"]
        cur = con.execute("INSERT INTO clinic_float_event (business_date, kind, amount_p, %s, given_to, note, by_whom, at) VALUES (?,?,?,%s,?,?,?,?)"
                          % (",".join(FLOAT_KEYS), ",".join("?" * len(FLOAT_KEYS))),
                          [_now().date().isoformat(), "topup", amt] + [vals[k] for k in FLOAT_KEYS] + ["reception", "given (one tap)", who, now])
        con.commit()
        _audit_safe(con, "clinic_float_event", cur.lastrowid, "topup", None, dict(amount_p=amt), who)
        return "<div class='ok'>Recorded: ₹%s given to reception (%s). The float is whole again.</div>" % (_r(amt), _comp_words(owed["notes"]) or "notes")
    if act == "need_given":
        ask = float_change_asked(con)
        if ask is None:
            return "<div class='ok'>No change request is open.</div>"
        con.execute("UPDATE clinic_float_day SET need_done=? WHERE business_date=?", ("%s %s" % (who, now), ask["business_date"]))
        con.commit()
        _audit_safe(con, "clinic_float_day", ask["business_date"], "need_given", None, dict(need=ask["need"]), who)
        return "<div class='ok'>Change given — %s.</div>" % _esc(ask["need"])
    if act == "float":
        kind = f.get("kind") or "issue"
        if kind not in ("issue", "topup", "return"):
            return "<div class='bad'>issue, topup or return.</div>"
        vals, bad = {}, []
        for _rs, k in FLOAT_NOTES:
            raw = (f.get(k) or "").strip()
            if raw == "":
                vals[k] = 0
            elif not raw.isdigit():
                bad.append(k)
            else:
                vals[k] = int(raw)
        if bad:
            return "<div class='bad'>Whole numbers of notes only.</div>"
        amt = sum(rs * 100 * vals[k] for rs, k in FLOAT_NOTES)
        if not amt:
            return "<div class='bad'>Nothing was recorded — no notes given.</div>"
        d = (f.get("date") or _now().date().isoformat())[:10]
        if not _iso_ok(d):
            return "<div class='bad'>Not a date.</div>"
        cur = con.execute("INSERT INTO clinic_float_event (business_date, kind, amount_p, %s, given_to, note, by_whom, at) VALUES (?,?,?,%s,?,?,?,?)"
                          % (",".join(FLOAT_KEYS), ",".join("?" * len(FLOAT_KEYS))),
                          [d, kind, amt] + [vals[k] for k in FLOAT_KEYS] + [(f.get("given_to") or "reception").strip()[:40],
                                                                            (f.get("note") or "").strip()[:200], who, now])
        con.commit()
        _audit_safe(con, "clinic_float_event", cur.lastrowid, kind, None, dict(amount_p=amt), who)
        return "<div class='ok'>Float %s: ₹%s recorded. It is not revenue and not an expense.</div>" % (kind, _r(amt))
    return "<div class='bad'>Nothing happened.</div>"


def _float_card(con):
    """S252: the float in ONE line, and the one tap that answers it."""
    standing = float_standing_p(con)
    if not standing:
        return "<div class='card'><h2>The float</h2><p class='mut'>Not issued yet — see the last card on this page.</p></div>"
    owed = float_owed(con)
    ask = float_change_asked(con)
    cls = "all_agree" if (owed is None and ask is None) else "waiting_bank"
    taps = ""
    if owed is not None:
        taps += ("<form method='post' class='inline'><input type='hidden' name='act' value='float_given'>"
                 "<button type='submit' class='save'>Given — %s%s</button></form>"
                 % (_esc(_comp_words(owed["notes"]) or "the shortfall"), (" + ₹%s" % _r(owed["remainder_p"])) if owed["remainder_p"] else ""))
    if ask is not None:
        taps += ("<form method='post' class='inline'><input type='hidden' name='act' value='need_given'>"
                 "<button type='submit' class='save'>Change given — %s</button></form>" % _esc(ask["need"]))
    return "<div class='card'><h2>The float</h2><p class='verdict %s'>%s</p>%s</div>" % (cls, _esc(float_line(con)), taps)


def _s1358_heal(con, q):
    """The bank flags on his list, their days matched again (a day answered by the data leaves by itself). The other flags as they
    are. Fail-soft: the list as it was."""
    try:
        days = sorted({r["business_date"] for r in q if r["code"] in ("not_in_bank", "bank_extra")}, reverse=True)[:12]
        for d in days:
            m = match_day(con, d)
            if m.get("bank_known"):                          # never on a day whose bank file cannot be read just now
                sync_flags(con, d, m)
        return owner_queue(con) if days else q
    except Exception:                                        # noqa: BLE001
        return q


S1358_TAPS = {"not_in_bank": ("mode was cash", "mode was card", "paid to another phone"),
              "bank_extra": ("Docterz has it as cash", "Docterz has it as card", "not a patient payment")}


def _s1358_taps(con, r):
    """One tap settles: 'settled — mode was ...' / 'paired with ...' (the day's bank payments, or online entries, that no pass used)."""
    if r["code"] not in S1358_TAPS:
        return ""
    opts = ["settled — %s" % w for w in S1358_TAPS[r["code"]]]
    try:
        p4 = match_day(con, r["business_date"]).get("p4") or {}
        ph = next((S1360_TAP[b["whose"]] % b["whose_no"] for b in p4.get("bank_open", []) if r["code"] == "bank_extra" and b.get("whose_no")
                   and r["key"] == "bank_extra:%s:%d" % ((b.get("rrn") or "")[-4:], b["amount_p"])), "")
        if ph:
            opts.insert(0, ph)
        if r["code"] == "not_in_bank":
            opts += ["paired with ₹%s at %s" % (_r(b["amount_p"]), (b.get("txn_time") or "—")[:5]) for b in p4.get("bank_open", [])][:4]
        else:
            opts += ["paired with ₹%s, ID %s" % (_r(o["amount_p"]), o.get("clinic_id") or "—") for o in p4.get("ours_only", [])][:4]
    except Exception:                                        # noqa: BLE001 -- the mode taps stand without the pairs
        pass
    return ("<form method='post' class='answer'><input type='hidden' name='act' value='reconcile'><input type='hidden' name='flag' value='%d'>%s</form>"
            % (r["id"], " ".join("<button type='submit' class='clear' name='quick' value='%s'>%s</button>"
                                 % (_esc(o), _esc(o[0].upper() + o[1:])) for o in opts)))


def _owner_html(con, ym, msg, u):
    first = ym + "-01"
    y, mth = int(ym[:4]), int(ym[5:7])
    last = (dt.date(y + (mth == 12), (mth % 12) + 1, 1) - dt.timedelta(days=1)).isoformat()
    prev = (dt.date(y, mth, 1) - dt.timedelta(days=1)).strftime("%Y-%m")
    nxt = (dt.date.fromisoformat(last) + dt.timedelta(days=1)).strftime("%Y-%m")
    q = owner_queue(con)
    out = [_float_card(con)]
    try:                                                               # S496: POS totals waiting for his word; his own typing; the two settings
        import bank_standin                                            # noqa: PLC0415
        out.append(bank_standin.owner_block_html(con, bank_standin.units_for_page(con, _unit), bank_standin.is_owner(con, u), now=_now()))
    except Exception:                                    # noqa: BLE001
        pass
    try:                                                               # S443 (D645): the Docterz export alarm -- heals by itself
        import docterz_pickup                                          # noqa: PLC0415 -- absent until S443 is installed
        for line in docterz_pickup.owner_lines(con):
            out.append("<div class=\"card\" style=\"border-left:6px solid #9c2a20;background:#fadbd8\"><p><b>%s</b></p></div>" % _esc(line))
    except Exception:                                    # noqa: BLE001
        pass
    try:                                                               # S442 (D644): the month's discounts and free lines
        import slip_adjust                                             # noqa: PLC0415
        sm = slip_adjust.month_summary(con, ym)
        if sm["lines"] or sm["cancels"]:
            out.append("""<div class="card"><p><b>Discounts &amp; free, %s:</b> ₹%s approved on %d line%s%s%s%s ·
              <a href="/finance/slips/discounts?m=%s">who asked, who approved</a></p></div>""" % (
                dt.date(y, mth, 1).strftime("%b %Y"), _r(sm["approved_p"]), sm["lines"], "" if sm["lines"] == 1 else "s",
                (" · ₹%s waiting (%d)" % (_r(sm["pending_p"]), sm["pending"])) if sm["pending"] else "",
                (" · %d rejected" % sm["rejected"]) if sm["rejected"] else "",
                (" · %d radd after billing" % sm["cancels"]) if sm["cancels"] else "", ym))
    except Exception:                                    # noqa: BLE001
        pass
    q = _s1358_heal(con, q)                                             # S1358: read again on today's data; what is answered leaves
    out.append("""<div class="card"><h2>Clinic money — what needs you</h2>%s
        <p class="mut">Only these reach this page: a flag staff could not explain · a flag where maker and checker
        disagree · money that never lands · money in the bank that no bill explains · a counter sheet still unfilled after the day has passed. Everything else is
        handled on the staff card and stays there until reconciled.</p>""" % msg)
    if not q:
        out.append("<p class='verdict all_agree'>✓ Nothing needs you.</p>")
    else:
        for r in q:
            why = {"disagree": "maker and checker disagree", "agree": "checker agrees it cannot be explained",
                   "one pass": "one pass only"}.get(r["checker_word"], "")
            if r["code"] == "not_in_bank":
                why = "money that never landed"
            if r["code"] == "bank_extra":                    # S1358
                why = "money in the bank that no bill explains"
            if r["code"] == "not_filled":
                why = "sheet unfilled after the day"
            out.append("""<div class="flag f_owner"><p class="ftext"><b>%s</b> — %s</p><p class="mut">%s%s%s</p>
              %s<form method="post" class="answer"><input type="hidden" name="act" value="reconcile"><input type="hidden" name="flag" value="%d">
              <input name="note" class="note" maxlength="300" placeholder="your note (optional)">
              <button type="submit" class="save">Reconciled</button>
              <a class="btn" href="/finance/clinic/match/%s">open the day</a></form></div>""" % (
                _human(r["business_date"]), _esc(r["text"]), _esc(why),
                (" · %s: “%s”" % (_esc(r["explained_by"]), _esc(r["explanation"]))) if r["explanation"] else "",
                (" · checker %s" % _esc(r["checker_by"])) if r["checker_by"] else "", _s1358_taps(con, r), r["id"], r["business_date"]))
    out.append("</div>")

    # ---- the month: every channel without an independent record, totalled ----
    days = list(con.execute("SELECT * FROM clinic_money_day WHERE business_date BETWEEN ? AND ? ORDER BY business_date", (first, last)))
    one_pass = [x["business_date"] for x in days if x["one_pass"]]
    closed = [x for x in days if x["status"] == "closed"]
    oth = list(con.execute("SELECT * FROM clinic_other_upi WHERE business_date BETWEEN ? AND ? ORDER BY business_date, id", (first, last)))
    oth_total = sum(r["amount_p"] for r in oth)
    oth_unsettled = [r for r in oth if not r["settled_at"]]
    phy = list(con.execute("SELECT * FROM clinic_physio_day WHERE business_date BETWEEN ? AND ? ORDER BY business_date", (first, last)))
    phy_cash, phy_upi = sum(r["cash_p"] for r in phy), sum(r["upi_p"] for r in phy)
    phy_unrec = [r for r in phy if (r["cash_p"] or r["upi_p"]) and not r["received_at"]]
    fl = list(con.execute("SELECT * FROM clinic_float_day WHERE business_date BETWEEN ? AND ? ORDER BY business_date", (first, last)))
    fl_short = [r for r in fl if r["standing_p"] - r["kept_p"] > 0]
    fl_need = [r for r in fl if r["need"]]
    standing = float_standing_p(con)
    out.append("""<div class="card"><h2>%s %d — the channels that have no independent record</h2>
      <p class="navrow noprint"><a class="btn" href="?m=%s">&lsaquo; %s</a><a class="btn" href="?m=%s">%s &rsaquo;</a>
         <a class="btn" href="/finance/physio">physiotherapy table</a><a class="btn" href="/finance/clinic/day?m=%s">Docterz month</a></p>
      <table class="grid"><tbody>
      %s
      <tr><th class="sec">Other UPI (personal phones)</th><td class="r">₹ %s</td><td>%d payment%s · %s</td></tr>
      <tr><th class="sec">Physiotherapy</th><td class="r">₹ %s</td><td>cash ₹ %s + UPI ₹ %s · %s</td></tr>
      <tr><th class="sec">The float</th><td class="r">₹ %s</td><td>%s</td></tr>
      <tr><th class="sec">Morning passes</th><td class="r">%d</td><td>days closed%s</td></tr>
      </tbody></table></div>""" % (
        dt.date(y, mth, 1).strftime("%B"), y, prev, prev, nxt, nxt, ym, _portal_month_row(con, first, last),
        _r(oth_total), len(oth), "s" if len(oth) != 1 else "",
        ("<b>₹ %s not yet settled</b>" % _r(sum(r["amount_p"] for r in oth_unsettled))) if oth_unsettled else "all settled",
        _r(phy_cash + phy_upi), _r(phy_cash), _r(phy_upi),
        ("<b>%d day%s not yet marked received</b>" % (len(phy_unrec), "s" if len(phy_unrec) != 1 else "")) if phy_unrec else "all received",
        _r(standing),
        ("not issued yet — issue it below" if not standing else
         ("short on %d day%s%s%s" % (len(fl_short), "s" if len(fl_short) != 1 else "",
                                    (" (₹ %s made up)" % _r(sum(r["standing_p"] - r["kept_p"] for r in fl_short))) if fl_short else "",
                                    ("; change asked on %d day%s" % (len(fl_need), "s" if len(fl_need) != 1 else "")) if fl_need else ""))),
        len(closed), (" · one pass only on %s" % ", ".join(_human(x) for x in one_pass)) if one_pass else ""))
    if oth_unsettled:
        rows = "".join("<tr><td>%s</td><td class='r'>₹ %s</td><td>%s</td><td>%s</td><td class='noprint'><form method='post' class='inline'>"
                       "<input type='hidden' name='act' value='settle_upi'><input type='hidden' name='row' value='%d'>"
                       "<button type='submit' class='save'>Settled — passed on</button></form></td></tr>"
                       % (_human(r["business_date"]), _r(r["amount_p"]), _esc(r["app"] or "—"), _esc(r["phone"] or "—"), r["id"]) for r in oth_unsettled)
        out.append("<div class='card'><h2>Other UPI — not yet passed on</h2><table class='grid'><thead><tr><th>Day</th><th class='r'>Amount</th>"
                   "<th>App</th><th>Phone</th><th></th></tr></thead><tbody>%s</tbody></table></div>" % rows)
    # the float: a fresh issue or taking it back -- rare, folded away (S252)
    cells = "".join("<tr><th class='sec'>₹ %d</th><td><input name='%s' inputmode='numeric' pattern='[0-9]*' class='amt' value='%s'></td></tr>"
                    % (rs, k, FLOAT_DEFAULT.get(k, "") if not standing else "") for rs, k in FLOAT_NOTES)
    out.append("""<details class="card"><summary>%s</summary>
      <p class="mut">Clinic cash placed at the counter and still clinic cash: not revenue, not an expense, never part of any
      collection. Day to day it is handled by the one line at the top of this page.</p>
      <form method="post"><input type="hidden" name="act" value="float">
      <table class="grid entry"><tbody>%s
        <tr><th class="sec">This is</th><td><select name="kind" class="note"><option value="issue">issued (first time / raising it)</option>
            <option value="return">taken back</option></select></td></tr>
        <tr><th class="sec">Given to</th><td><input name="given_to" class="note" value="reception" maxlength="40"></td></tr>
        <tr><th class="sec">Date</th><td><input name="date" class="note" value="%s" maxlength="10"></td></tr>
      </tbody></table><button type="submit" class="save">Record</button></form></details>""" % (
        ("Issue the float (not issued yet)" if not standing else "Raise or take back the float (rare)"), cells, _now().date().isoformat()))
    return "".join(out)


# ---------------------------------------------------------------- PHYSIOTHERAPY
@bp.route("/finance/physio")
def physio_page():
    u, err = _require("viewer", "maker", "checker", unit=PHYSIO_UNIT)
    if err:
        return _shell("Physiotherapy", _denied_physio())
    con = _db()
    _ensure(con)
    hindi = (u.get("roles") or []) == ["viewer"]
    checker = "checker" in (u.get("roles") or [])
    return _shell("Physiotherapy", _physio_html(con, hindi, checker, u, request.args.get("msg") or ""))


@bp.route("/finance/physio/received/<date>", methods=["POST"])
def physio_received(date):
    u, err = _require("checker", unit=PHYSIO_UNIT)
    if err:
        return err
    if not _iso_ok(date):
        return redirect("/finance/physio")
    con = _db()
    _ensure(con)
    who, now = u.get("user", ""), _stamp()
    r = physio_row(con, date)
    if r is not None and not r["received_at"]:
        con.execute("UPDATE clinic_physio_day SET received_by=?, received_at=? WHERE business_date=?", (who, now, date))
        con.commit()
        _audit_safe(con, "clinic_physio_day", date, "received", None, dict(by=who), who)
    return redirect("/finance/physio?msg=received")


def _physio_html(con, hindi, checker, u, msg):
    months = physio_months(con)
    cur = _now().strftime("%Y-%m")
    L = (dict(title="Physiotherapy ka hisaab", date="Tareekh", cash="Cash", upi="UPI", total="Kul", to="Kisko diya", rec="Mila",
              month="Mahina", year="Saal", none="Abhi koi entry nahi.", got="mil gaya", notyet="abhi nahi",
              note="Reception yeh table bharti hai. Aap sirf dekh sakte hain.")
         if hindi else
         dict(title="Physiotherapy — the revenue table", date="Day", cash="Cash", upi="UPI", total="Total", to="Handed to", rec="Received",
              month="Month", year="Year", none="No entries yet.", got="received", notyet="not yet",
              note="Reception writes this table from the counter sheet. Physiotherapy is out of the bank match — it has no "
                   "software and no MPR — so this table is its record."))
    out = []
    try:                                         # S552 (D646): the physio register's door, for a login with any role in unit 'physiobook'
        _pb = set(r[0] for r in con.execute("SELECT role FROM unit_role WHERE unit='physiobook' AND lower(username)=lower(?) AND active=1",
                                             ((u or {}).get("user") or "",)))
    except Exception:                            # noqa: BLE001 -- no unit_role here: no link, the page as before
        _pb = set()
    if _pb:
        out.append("<div class='card'><a class='btn' href='/finance/physio/book'>%s</a>%s</div>" % (
            "Patient-wise register ›" if hindi else "Physio register ›",
            "<a class='btn' href='/finance/physio/book/report'>Report ›</a>" if "checker" in _pb else ""))
    out.append("<div class='card'><h2>%s</h2><p class='mut'>%s</p>%s</div>" % (
        L["title"], L["note"], "<div class='ok'>✓</div>" if msg else ""))
    if not months:
        out.append("<div class='card'><p>%s</p></div>" % L["none"])
    years = {}
    for ym, rows in months:
        tc, tu = sum(r["cash_p"] for r in rows), sum(r["upi_p"] for r in rows)
        years[ym[:4]] = years.get(ym[:4], 0) + tc + tu
        body = []
        for r in rows:
            rec = ("✓ %s %s" % (L["got"], _esc(r["received_by"]))) if r["received_at"] else L["notyet"]
            if checker and not r["received_at"] and (r["cash_p"] or r["upi_p"]):
                rec = ("<form method='post' action='/finance/physio/received/%s' class='inline'>"
                       "<button type='submit' class='save'>Received</button></form>" % r["business_date"])
            body.append("<tr><td class='d'>%s</td><td class='r'>%s</td><td class='r'>%s</td><td class='r'><b>%s</b></td><td>%s</td><td>%s</td></tr>"
                        % (_human(r["business_date"]), _r(r["cash_p"]), _r(r["upi_p"]), _r(r["cash_p"] + r["upi_p"]),
                           _esc(r["handed_to"] or "—"), rec))
        out.append("""<details class="card"%s><summary><b>%s</b> — ₹ %s <span class="mut">(%d din)</span></summary>
          <table class="grid"><thead><tr><th>%s</th><th class="r">%s</th><th class="r">%s</th><th class="r">%s</th><th>%s</th><th>%s</th></tr></thead>
          <tbody>%s</tbody><tfoot><tr><td>%s</td><td class="r">%s</td><td class="r">%s</td><td class="r">%s</td><td></td><td></td></tr></tfoot></table>
          </details>""" % (" open" if ym == cur else "", dt.date(int(ym[:4]), int(ym[5:7]), 1).strftime("%B %Y"), _r(tc + tu), len(rows),
                           L["date"], L["cash"], L["upi"], L["total"], L["to"], L["rec"], "".join(body),
                           L["month"], _r(tc), _r(tu), _r(tc + tu)))
    if years:
        out.append("<div class='card'><table class='grid'><tbody>%s</tbody></table></div>"
                   % "".join("<tr><th class='sec'>%s %s</th><td class='r'><b>₹ %s</b></td></tr>" % (L["year"], y, _r(v)) for y, v in sorted(years.items(), reverse=True)))
    return "".join(out)


# ---------------------------------------------------------------- shells
def _denied():
    return """<div class="card"><h2>Not permitted</h2><p>This screen belongs to the clinic desk. Your login is not on it.
      If that is wrong, ask Dr Manoj.</p></div>"""


def _denied_physio():
    return """<div class="card"><h2>Not permitted</h2><p>This screen is the physiotherapy table. Your login is not on it.
      If that is wrong, ask Dr Manoj.</p></div>"""


def _shell(title, body):
    """The counter sheet's own large-type, high-contrast look (S223, the owner's eyes)."""
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5">
<title>%s</title><style>
:root{--ink:#14181c;--mut:#3c464e;--line:#8a9aa6;--accent:#14456e;--paper:#fffdf7;--bg:#dfe5e9;--entry:#fffbe6}
*{box-sizing:border-box}
body{margin:0;padding:14px;background:var(--bg);color:var(--ink);font:18px/1.6 "Segoe UI",system-ui,-apple-system,sans-serif}
h1{font-size:23px;margin:0 0 12px;color:var(--accent);font-weight:700}
h2{font-size:20px;margin:0 0 10px;color:var(--accent)}
.card{background:var(--paper);border:2px solid var(--line);border-radius:10px;padding:16px;margin:0 0 16px;overflow-x:auto}
details.card summary{cursor:pointer;font-size:18px;color:var(--accent);font-weight:600}
.mut{color:var(--mut);font-size:16px}.hint{color:var(--mut);font-size:15px;font-weight:400}
table.grid{width:100%%;border-collapse:collapse;font-size:17px}
.grid th,.grid td{border:2px solid var(--line);padding:9px}
.grid thead th{background:#cfdae3;font-size:16px}
.r{text-align:right;white-space:nowrap}.d{white-space:nowrap;font-weight:600}
.sec{text-align:left;background:#eef2f5;font-size:17px;white-space:normal}
table.nums .sec{width:34%%}
tfoot td{background:#dff0d8;font-weight:700}
.entry input.amt{width:100%%;min-height:52px;font-size:22px;padding:8px 12px;border:2px solid #5b6b76;border-radius:8px;text-align:right;background:var(--entry)}
.note{width:100%%;min-height:48px;padding:9px;border:2px solid #5b6b76;border-radius:8px;font-size:17px;background:var(--entry)}
select.note{background:#fff}
button.save{background:var(--accent);color:#fff;border:0;border-radius:9px;padding:14px 22px;font-size:19px;font-weight:600;cursor:pointer;margin-top:6px}
button.save[disabled]{background:#9aa7b1;cursor:not-allowed}
button.clear{background:var(--paper);color:#8c2f2f;border:2px solid #8c2f2f;border-radius:9px;padding:11px 16px;font-size:17px;cursor:pointer;margin-top:6px}
.inline{display:inline-block;margin-right:10px}
a.btn{display:inline-block;border:2px solid var(--accent);color:var(--accent);border-radius:9px;padding:10px 14px;text-decoration:none;font-size:16px;margin:6px 8px 0 0;background:var(--paper)}
.navrow{margin-top:12px}
.ok{background:#dff0d8;border-left:6px solid #2c6e2f;padding:12px 15px;margin-bottom:14px}
.bad{background:#fadbd8;border-left:6px solid #9c2a20;padding:12px 15px;margin-bottom:14px}
.verdict{font-weight:700;margin:12px 0 6px;font-size:19px}
.all_agree{color:#2c6e2f}.all_differ{color:#9c2a20}.waiting_bank{color:#8a5a00}.not_entered{color:var(--mut)}
.lines li{margin:6px 0}
.flag{border:2px solid var(--line);border-radius:9px;padding:12px;margin:10px 0;background:#fff}
.flag.f_open{border-color:#9c2a20;background:#fff4f2}.flag.f_expl{border-color:#8a5a00;background:#fff9ec}
.flag.f_cannot{border-color:#9c2a20}.flag.f_owner{border-color:#14456e;background:#eef4fb}.flag.f_done{opacity:.7}
.ftext{margin:0 0 6px}
.answer{margin-top:8px}.answer .note{margin-bottom:6px}
.pill{font-size:14px;padding:2px 9px;border-radius:12px;background:#e3e8eb;border:1px solid var(--line);white-space:nowrap}
.radios label.radio{display:block;margin:4px 0}
@media (max-width:620px){body{padding:10px}.card{padding:12px}table.grid{font-size:15px}.grid th,.grid td{padding:6px 5px}.sec{font-size:15px}
 a.btn{display:block;text-align:center;margin:8px 0 0}.inline{display:block;margin:6px 0 0}}
@media print{@page{size:A4 portrait;margin:12mm}.noprint,form{display:none!important}body{background:#fff;padding:0;font-size:12pt}.card{border:none;padding:0}}
</style></head><body><h1>Dr. Manoj Agarwal Clinic — %s</h1>
%s</body></html>""" % (_esc(title), _esc(title), body)


if __name__ == "__main__":                                   # S1358: python3 clinic_money.py --sync [days]
    import sqlite3
    import sys
    if sys.argv[1:2] == ["--sync"]:
        _c = sqlite3.connect(os.environ.get("FINANCE_DB", "/root/finance/finance.db"), timeout=30)
        _c.row_factory = sqlite3.Row
        _res = money_sync(_c, int(sys.argv[2]) if len(sys.argv) > 2 else 10)
        print("%s S1358 money sync: %d day(s) read, %d open flag(s)" % (_stamp(), len(_res), sum(n for _d, n in _res)))
        _c.close()
