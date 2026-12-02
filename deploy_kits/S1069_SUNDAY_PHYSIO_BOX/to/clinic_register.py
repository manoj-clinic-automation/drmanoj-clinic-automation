#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clinic_register.py -- S223: the counter's physical register, entered on the box.

THE OWNER, 04-Sep-2026: "wont add in tracker folder for data discipline reasons, and add a card
column, solves the issue, put the sheet on vps as a day entry card, easy to fill, less errors,
automatic matching by your setup"

WHY THIS EXISTS, AND WHY IT IS WORTH A SCREEN

Until now the clinic has had TWO records of a day's money: what Docterz says, and what the bank
settled. When they disagree there is no way to adjudicate -- you can only guess, and the guessing
has gone both ways: sometimes the POS is believed, sometimes the physical entry is accepted with
nobody checking the MPR.

The register is a THIRD, INDEPENDENT record, and three is categorically better than two:

    register agrees with bank, Docterz differs  ->  the entry was mis-keyed
    register agrees with Docterz, bank differs  ->  look at the feed, not at the counter
    all three differ                            ->  that day needs a person, not a formula

Two-way checks produce arguments. Three-way checks produce answers.

WHAT IS ENTERED. Nine numbers: consultation / x-ray / procedures, each as cash, UPI and CARD.
Nothing else -- no names, no bills, no patients. It is the register's own daily totals and it
takes under a minute.

WHY CARD IS HERE. The owner added it, and it closes a hole: the ICICI feed carries no card at all
(measured -- all 1,115 ingested transactions read UPI), so card money is invisible to the bank
side. Without a card column the counter would have had to bury it inside UPI, and the comparison
would have inherited that error and blamed the counter for it.

WHO MAY WRITE. `require("maker", "checker", unit="clinic")` -- the clinic desk, the same people
who already do the day entry. Every save is audited: who, when, and what changed.

THIS SCREEN NEVER JUDGES. It shows the three records side by side and says which two agree. It
does not decide who is right, and it never says anyone is short.
"""
import datetime as dt
import json

from flask import Blueprint, redirect, request

# --- S249 begin: clinic_money.py beside this file -- other UPI (channel 5), the float, the match.
# Guarded: with the module absent this page is exactly the S242 page.
try:
    import clinic_money as _cm                    # noqa: E402
except Exception:                                 # noqa: BLE001
    _cm = None
# --- S249 end ---

bp = Blueprint("clinic_register", __name__)
_db = None
_require = None
_audit = None
_unit = "clinic"

SECTIONS = (("cons", "Consultation"), ("xray", "X-ray"), ("proc", "Procedures"),
            ("dress", "Dressing"))
TENDERS = (("cash", "Cash"), ("upi", "UPI"), ("card", "Card"))
FIELDS = ["%s_%s_p" % (s, t) for s, _ in SECTIONS for t, _ in TENDERS]

# Physiotherapy is kept at reception, is NOT a Docterz billing head, and -- the owner confirmed on
# 04-Sep -- takes its UPI on a SEPARATE CHANNEL. So it settles on its own rail and never reaches
# the clinic merchant feed. It lives in its own table, is shown on its own line, and is kept OUT
# of the bank arithmetic entirely: folding it in would invent a difference on every day physio
# took a payment. It is a fifth money channel, and like card it cannot be reconciled here.
PHYSIO_FIELDS = ["physio_cash_p", "physio_upi_p"]

# THE DRAWER COUNT. The owner's design, 04-Sep: "staff hands over the cash before leaving, to dr
# Bhawna, and ... they can type the quantities of currencies, with option for coins at bottom, as a
# sweep for any such days, it sums up for them, they click ok, or do a recount."
#
# Quantities, never amounts -- counting notes into piles is what a person actually does at the end
# of a day, and typing a total invites the total they EXPECT rather than the one in their hand.
NOTES = ((500, "n500"), (200, "n200"), (100, "n100"), (50, "n50"), (20, "n20"), (10, "n10"))
COINS = ((20, "c20"), (10, "c10"), (5, "c5"), (2, "c2"), (1, "c1"))
DENOMS = NOTES + COINS
DRAWER_FIELDS = [k for _, k in DENOMS]

SCHEMA = """
CREATE TABLE IF NOT EXISTS clinic_register_day (
  business_date TEXT PRIMARY KEY,
  cons_cash_p INTEGER NOT NULL DEFAULT 0, cons_upi_p INTEGER NOT NULL DEFAULT 0,
  cons_card_p INTEGER NOT NULL DEFAULT 0,
  xray_cash_p INTEGER NOT NULL DEFAULT 0, xray_upi_p INTEGER NOT NULL DEFAULT 0,
  xray_card_p INTEGER NOT NULL DEFAULT 0,
  proc_cash_p INTEGER NOT NULL DEFAULT 0, proc_upi_p INTEGER NOT NULL DEFAULT 0,
  proc_card_p INTEGER NOT NULL DEFAULT 0,
  dress_cash_p INTEGER NOT NULL DEFAULT 0, dress_upi_p INTEGER NOT NULL DEFAULT 0,
  dress_card_p INTEGER NOT NULL DEFAULT 0,
  note TEXT NOT NULL DEFAULT '', entered_by TEXT NOT NULL DEFAULT '',
  entered_at TEXT NOT NULL DEFAULT '', updated_by TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS clinic_drawer_day (
  business_date TEXT PRIMARY KEY,
  n500 INTEGER NOT NULL DEFAULT 0, n200 INTEGER NOT NULL DEFAULT 0,
  n100 INTEGER NOT NULL DEFAULT 0, n50 INTEGER NOT NULL DEFAULT 0,
  n20 INTEGER NOT NULL DEFAULT 0,  n10 INTEGER NOT NULL DEFAULT 0,
  c20 INTEGER NOT NULL DEFAULT 0,  c10 INTEGER NOT NULL DEFAULT 0,
  c5 INTEGER NOT NULL DEFAULT 0,   c2 INTEGER NOT NULL DEFAULT 0,
  c1 INTEGER NOT NULL DEFAULT 0,
  counted_p INTEGER NOT NULL DEFAULT 0,
  expected_p INTEGER,
  status TEXT NOT NULL DEFAULT 'counted',
  counted_by TEXT NOT NULL DEFAULT '', handed_to TEXT NOT NULL DEFAULT '',
  note TEXT NOT NULL DEFAULT '',
  counted_at TEXT NOT NULL DEFAULT '', confirmed_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS clinic_physio_day (
  business_date TEXT PRIMARY KEY,
  cash_p INTEGER NOT NULL DEFAULT 0,
  upi_p  INTEGER NOT NULL DEFAULT 0,
  note TEXT NOT NULL DEFAULT '', entered_by TEXT NOT NULL DEFAULT '',
  entered_at TEXT NOT NULL DEFAULT '', updated_by TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL DEFAULT ''
);
"""

# The dressing columns arrived after the table did, so an existing box needs them added.
MIGRATE = ["ALTER TABLE clinic_register_day ADD COLUMN dress_cash_p INTEGER NOT NULL DEFAULT 0",
           "ALTER TABLE clinic_register_day ADD COLUMN dress_upi_p INTEGER NOT NULL DEFAULT 0",
           "ALTER TABLE clinic_register_day ADD COLUMN dress_card_p INTEGER NOT NULL DEFAULT 0",
           # S999 (D1109 screen 2): the register's own refund line -- the cash given back, as the book writes it
           "ALTER TABLE clinic_register_day ADD COLUMN refund_cash_p INTEGER NOT NULL DEFAULT 0",
           "ALTER TABLE clinic_register_day ADD COLUMN refund_line INTEGER NOT NULL DEFAULT 0"]


_schema_done = False


def _ensure(con):
    """Create the table on FIRST USE, inside a request -- never at import.

    THIS COST AN OUTAGE. The first version of init() called db_getter() to create the table while
    the module was being imported. finance_app's db() lives on flask.g, which only exists inside an
    application context, so it raised at import, the import failed, and gunicorn went down with it:
    the whole finance app 503'd, not just this screen.

    stock_app has done it correctly since S213 -- `ensure_schema(con)` at the top of each route,
    never in init(). Its init() was read for the MOUNT signature and not for this, which is reading
    half a pattern and assuming the other half.
    """
    global _schema_done
    if _schema_done:
        return
    con.executescript(SCHEMA)
    for stmt in MIGRATE:
        try:
            con.execute(stmt)
        except Exception:                        # noqa: BLE001
            pass                                 # the column is already there; that is the norm
    con.commit()
    _schema_done = True


def init(app, db_getter, require_fn, audit_fn=None, unit="clinic", url_prefix=""):
    """Mount only. It touches no database and opens no connection: at import time there is no
    application context to open one in."""
    global _db, _require, _audit, _unit
    _db, _require, _audit, _unit = db_getter, require_fn, audit_fn, unit
    app.register_blueprint(bp, url_prefix=url_prefix)
    try:                                         # S636 (D776): the day's corrections page, day_check.py beside this file
        import day_check as _s636_dc             # noqa: PLC0415
        _s636_dc.init(app, db_getter, require_fn, audit_fn, unit=unit)
    except Exception as _ex_s636:                # noqa: BLE001 -- the register works without it
        import sys as _sys                       # noqa: PLC0415
        print("day_check NOT mounted: %s" % _ex_s636, file=_sys.stderr)
    return bp


def _s636_summary(con, d):
    """S636 (D776, F-1018): the day's check in words -- every kind named, 'all correct' on a clean day -- or None when
    day_check.py is absent or cannot read the day. Display only."""
    try:
        import day_check as _dc                  # noqa: PLC0415
        chk = _dc.check_day(con, d)
        if chk.get("state") != "checked":
            return None
        return _dc.summary_en(chk).split(": ", 1)[1], _dc.is_clean(chk)
    except Exception:                            # noqa: BLE001
        return None


def _s968_spawn(con, d):
    """S968 (27-Nov-2026, the owner): start register_push.py for the day just saved, in its own fully detached process -- never
    waited for, never a reason for the Save to fail. REGPUSH_SPAWN=0 turns it off; REGPUSH_PY names the python."""
    import os as _os                             # noqa: PLC0415
    import subprocess as _sp                     # noqa: PLC0415
    import sys as _sys                           # noqa: PLC0415
    if _os.environ.get("REGPUSH_SPAWN", "1") == "0":
        return False
    try:
        here = _os.path.dirname(_os.path.abspath(__file__))
        script = _os.path.join(here, "register_push.py")
        path = con.execute("PRAGMA database_list").fetchone()[2]
        if not path or not _os.path.isfile(script):
            return False
        py = _os.environ.get("REGPUSH_PY", "/root/wa/venv/bin/python3")
        if not _os.path.isfile(py):
            py = _sys.executable
        logd = _os.path.join(here, "logs")
        _os.makedirs(logd, exist_ok=True)
        env = dict(_os.environ, REGPUSH_LOGF=_os.path.join(logd, "register_push.log"), TZ="Asia/Kolkata")
        p = _sp.Popen(["/bin/sh", "-c", '"$@" </dev/null >>"$REGPUSH_LOGF" 2>&1 &', "s968", py, "-B", script,
                       "--day", str(d), "--db", path], env=env, cwd=here, close_fds=True,
                      stdin=_sp.DEVNULL, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
        p.wait(timeout=10)
        return True
    except Exception:                            # noqa: BLE001 -- the Save never fails for this
        return False


S978_MORNING_UNTIL = 13                         # S978: the register opens on the last working day until 13:00 IST


def _s978_now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30)))


def _s978_hour():
    """The hour in IST, whatever the box's own clock says."""
    return _s978_now().hour


def _s978_today():
    """Today in IST (second look: one clock for the hour and the day)."""
    return _s978_now().date().isoformat()


def s978_set_cell(con, d, field, new_p, who, why="day check S978"):
    """S978 (K2.4): ONE register cell set from the day check -- the register's own record, audited as the Save is (every figure
    before and after), the push re-run as the Save does (S968). Returns the value it replaced. Raises ValueError on a refusal."""
    if field not in FIELDS:
        raise ValueError("not a register figure")
    new_p = int(new_p)
    if new_p < 0 or new_p > 1_000_000_000:
        raise ValueError("not a register figure")
    before = register_row(con, d)
    if before is None:
        raise ValueError("the register of this day is not saved")
    was = int(before[field] or 0)
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    con.execute("UPDATE clinic_register_day SET %s=?, updated_by=?, updated_at=? WHERE business_date=?" % field,
                (new_p, who, now, d))
    con.commit()
    if _audit:
        try:
            b = {k: before[k] for k in FIELDS}
            a = dict(b)
            a[field] = new_p
            a["via"] = why
            _audit(con, "clinic_register_day", d, "update", before=b, after=a, who=who)
            con.commit()
        except Exception:                        # noqa: BLE001
            pass
    _s968_spawn(con, d)
    return was


def _s636_check(con, d, u):
    """S636 (D776): the day's corrections, as one-line cards with their buttons, under the three records."""
    try:
        import day_check as _dc                  # noqa: PLC0415
    except Exception:                            # noqa: BLE001
        return ""
    try:
        chk = _dc.check_day(con, d)
        eng = "checker" in set((u or {}).get("roles") or [])
        return ("<div class='card' id='check'><h2>%s</h2>%s</div>%s"
                % ("The day's corrections" if eng else "Din ki galtiyan", _dc.cards_html(con, chk, u, eng), _dc.STYLE))
    except Exception as ex:                      # noqa: BLE001
        return "<div class='card'><p class='mut'>day check: %s</p></div>" % _esc(ex)


# ---------------------------------------------------------------- helpers
def _r(p):
    return "—" if p is None else "{:,}".format(int(round(p / 100.0)))


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _iso_ok(d):
    try:
        dt.date(int(d[:4]), int(d[5:7]), int(d[8:10]))
        return True
    except (ValueError, IndexError, TypeError):
        return False


def _human(iso):
    return (dt.date(int(iso[:4]), int(iso[5:7]), int(iso[8:10])).strftime("%d-%b-%Y")
            if _iso_ok(iso) else iso)


def _paise(v):
    """A rupee figure typed by a human. Blank is zero. Anything not a number is REFUSED, never
    silently read as zero -- a typo must not become a quiet 0 in a money record."""
    s = str(v or "").replace(",", "").replace("₹", "").strip()
    if s == "":
        return 0, None
    try:
        f = float(s)
    except ValueError:
        return None, "%r is not a number" % s[:12]
    if f < 0:
        return None, "a negative amount (%s)" % s[:12]
    if f > 10_000_000:
        return None, "%s looks far too large" % s[:12]
    return int(round(f * 100)), None


# --- S999 begin: kit S999_REGISTER_REFUND (session S561, 29-Nov-2026; D1109 screen 2 of the six, FINAL). ---------------------
# THE OWNER, 28/29-Nov-2026 13:10-13:42 IST: the register is entered as written in the book -- what was TAKEN, and on its own
# line what was GIVEN BACK ("Cash wapas diye") -- instead of staff netting a refund in their head. Yesterday's desk entries
# (S998's Refund at the parchi desk) are shown beside the line as one question; a refund in the register with no desk entry,
# or a desk entry missing from the register, becomes one card for Shavez (day_check). The match is gross minus refunds on
# both sides. Every refund is paid in cash: it comes off the cash in the drawer; the UPI figure stays as it came in.
# A day saved with the line carries refund_line=1 and its cells are GROSS; a day saved before it (refund_line 0) is NET and
# is read exactly as before -- nothing already written changes meaning. REGREFUND=0 stops offering the line on new entries.
S999 = "S999.1"
S999_FROM = "2026-11-29"                         # the desk's own refunds began on 29-Nov (S998); no older day gets the line


def s999_on():
    import os as _os                             # noqa: PLC0415
    return _os.environ.get("REGREFUND", "1") != "0"


def s999_gross(reg):
    """True when the day was saved with its refund line: the cells are as taken, the line holds the cash given back."""
    if reg is None:
        return False
    try:
        return int(reg["refund_line"] or 0) == 1
    except (IndexError, KeyError, TypeError, ValueError):
        return False


def refund_p(reg):
    """The register's 'Cash wapas diye' of a gross day, in paise; 0 for a day written net."""
    if not s999_gross(reg):
        return 0
    try:
        return int(reg["refund_cash_p"] or 0)
    except (IndexError, KeyError, TypeError, ValueError):
        return 0


def s999_offered(con, d, reg):
    """The line is offered on a day from S999_FROM that is not entered yet, or was saved with it -- a day saved net keeps its
    shape (re-saving it never turns its net cells into gross ones)."""
    if s999_gross(reg):                          # review: a day saved with the line keeps it, whatever the switch says
        return True
    return s999_on() and str(d) >= S999_FROM and reg is None


def _s999_paid(pm):
    pm = (pm or "").strip().lower()
    if not pm:
        return ""
    return "cash" if "cash" in pm else ("card" if "card" in pm else "upi")


def _s999_whole(con, s):
    """{cons|xray|proc: paise} a whole refund gave back: the slip's paid lines, as the desk reads them (desk_money.slip_lines);
    the slip's own lines (rate - chhoot) or the usual fee when the desk module is not beside this file."""
    heads = {}
    try:
        import desk_money as _dmn                # noqa: PLC0415
        for x in _dmn.slip_lines(con, s):
            sec = {"consult": "cons", "xray": "xray"}.get(x["head"], "proc")
            heads[sec] = heads.get(sec, 0) + int(x["paid_p"] or 0)
        return heads
    except Exception:                            # noqa: BLE001
        heads = {}
    try:
        if s["series"] == "opd":
            import slip_log as _sl               # noqa: PLC0415
            return {"cons": int(_sl.usual_fee(con, s["day"]) or 0)}
        for it in con.execute("SELECT kind, price_p, discount_p FROM slip_item WHERE slip_id=?", (s["id"],)):
            sec = "xray" if it["kind"] == "xray" else "proc"
            heads[sec] = heads.get(sec, 0) + max(0, int(it["price_p"] or 0) - int(it["discount_p"] or 0))
    except Exception:                            # noqa: BLE001
        pass
    return heads


def desk_refunds(con, d):
    """The cash given back ON day d -- the money's own day, whatever the slip's day: every whole refund (slip_adjust's radd
    'returned', pending or approved) and every part given back (a discount row marked refund_t 'cash'). Read only.
    [{id, slip_id, slip_no, series, name, paid, amount_p, heads {cons|xray|proc: paise}, whole, state}]; [] when unread."""
    q = ("SELECT a.*, s.series, s.slip_no, s.name_seen, s.no_id_name, s.paid_mode, s.day AS sday FROM slip_adjust a "
         "JOIN slip s ON s.id=a.slip_id WHERE substr(a.made_at,1,10)=? AND a.state IN ('pending','approved') AND "
         "((a.kind='cancel' AND a.cancel_how='returned') OR (a.kind='discount' AND a.refund_t='cash')) ORDER BY a.id")
    try:
        rows = [dict(r) for r in con.execute(q, (d,))]
    except Exception:                            # noqa: BLE001 -- no refund_t column (before S962): the whole refunds alone
        try:
            rows = [dict(r) for r in con.execute(q.replace(" OR (a.kind='discount' AND a.refund_t='cash')", ""), (d,))]
        except Exception:                        # noqa: BLE001
            return []
    out, seen = [], set()
    for a in rows:
        whole = a["kind"] == "cancel"
        if whole:
            if a["slip_id"] in seen:
                continue
            seen.add(a["slip_id"])
            try:
                s = dict(con.execute("SELECT * FROM slip WHERE id=?", (a["slip_id"],)).fetchone())
            except Exception:                    # noqa: BLE001
                continue
            heads = _s999_whole(con, s)
        else:
            sec = "cons"
            if a.get("item_id") is not None:
                try:
                    k = con.execute("SELECT kind FROM slip_item WHERE id=?", (a["item_id"],)).fetchone()
                    sec = "xray" if (k is not None and k[0] == "xray") else "proc"
                except Exception:                # noqa: BLE001
                    sec = "proc"
            heads = {sec: int(a.get("amount_p") or 0)}
        out.append(dict(id=a["id"], slip_id=a["slip_id"], slip_no=a.get("slip_no"), series=a.get("series") or "",
                        name=(a.get("name_seen") or a.get("no_id_name") or "").strip(), paid=_s999_paid(a.get("paid_mode")),
                        amount_p=sum(heads.values()), heads=heads, whole=whole, state=a["state"]))
    return out


def net_row(con, d, reg=None):
    """The day as the register used to be written -- NET of the cash given back -- for the pages that read it that way
    (clinic_money's match and the owner's console line). The line comes off the cash of the heads the desk gave back on,
    then off whatever cash is written; a day saved without the line is returned as it is."""
    reg = register_row(con, d) if reg is None else reg
    if reg is None or not s999_gross(reg):
        return reg
    out = dict(reg)
    left = refund_p(reg)
    if left <= 0:
        return out
    want = {}
    for r in desk_refunds(con, d):
        for sec, p in r["heads"].items():
            want[sec] = want.get(sec, 0) + int(p or 0)
    for pass_ in (0, 1):
        for sec in (("cons", "xray", "proc") if pass_ == 0 else ("cons", "xray", "proc", "dress")):
            k = "%s_cash_p" % sec
            have = max(0, int(out.get(k) or 0))
            take = min(left, have, want.get(sec, 0)) if pass_ == 0 else min(left, have)
            out[k] = int(out.get(k) or 0) - take
            left -= take
            if pass_ == 0:
                want[sec] = want.get(sec, 0) - take
    if left > 0:                                 # more given back than the cash written: the day's total stays exact
        out["cons_cash_p"] = int(out.get("cons_cash_p") or 0) - left
    return out


def _s999_was(before):
    return {"refund_cash_p": refund_p(before)} if s999_gross(before) else {}


def _s999_form_html(con, d, reg):
    """The 'Cash wapas diye' line under the boxes, the desk's entries of the day as one question, and the day's sum."""
    if not s999_offered(con, d, reg):
        return ""
    w = refund_p(reg) if reg is not None else 0
    v = "" if not w else "%d" % int(round(w / 100.0))
    out = ["<div class='s999' style='border-top:1px solid #E3E7ED;margin-top:12px;padding-top:10px'>"
           "<label for='refund_cash_p' style='font-weight:600;color:#6B3F00'>&#8617; Cash wapas diye "
           "<span class='hint'>(register mein likha refund)</span></label><br>"
           "<input id='refund_cash_p' name='refund_cash_p' value='%s' inputmode='numeric' pattern='[0-9]*' autocomplete='off' "
           "class='amt' style='max-width:160px;border:2px solid #8A5200;background:#FFF9F0'>"
           "<input type='hidden' name='refund_line' value='1'>" % _esc(v)]
    rows = desk_refunds(con, d)
    if rows:
        tot = sum(r["amount_p"] for r in rows)
        what = " ; ".join("Parchi %s &middot; %s &middot; &#8377; %s cash wapas%s%s" % (
            _esc(r["slip_no"]), _esc(r["name"]) if r["name"] else "&mdash;", _r(r["amount_p"]), " (UPI se liya tha)" if r["paid"] == "upi" else "",
            "" if r["state"] == "approved" else " &mdash; Sir ki manzoori baaki") for r in rows)
        out.append("<div style='background:#FFF4E5;border-radius:10px;padding:10px;margin-top:8px;color:#6B3F00'>"
                   "Desk par likha gaya: <b>%s</b> &mdash; register mein bhi yahi hai?<br>"
                   "<button type='button' class='btn' style='margin-top:8px;min-height:44px' "
                   "onclick=\"document.getElementById('refund_cash_p').value='%d';document.getElementById('s999no').style.display='none'\">"
                   "Haan, &#8377; %s likha hai</button> "
                   "<button type='button' class='btn' style='margin-top:8px;min-height:44px' "
                   "onclick=\"document.getElementById('s999no').style.display='block'\">Register mein nahi hai</button>"
                   "<div id='s999no' style='display:none;margin-top:6px'>Theek hai &mdash; register mein jo likha hai wahi bhariye. "
                   "Fark ho to Shavez ko ek card jaayega.</div></div>"
                   % (what, int(round(tot / 100.0)), _r(tot)))
    if reg is not None and s999_gross(reg):
        g = sum(int(reg[f] or 0) for f in FIELDS)
        c = sum(int(reg["%s_cash_p" % sec] or 0) for sec, _ in SECTIONS)
        u = sum(int(reg["%s_upi_p" % sec] or 0) for sec, _ in SECTIONS)
        out.append("<p class='mut' style='margin-top:8px'>Register &#8377; %s &minus; wapas &#8377; %s = <b>&#8377; %s</b><br>"
                   "Galle mein cash: &#8377; %s &minus; &#8377; %s = <b>&#8377; %s</b> &middot; UPI &#8377; %s (jaisa aaya)</p>"
                   % (_r(g), _r(w), _r(g - w), _r(c), _r(w), _r(c - w), _r(u)))
    out.append("</div>")
    return "".join(out)
# --- S999 end ---


def register_row(con, d):
    return con.execute("SELECT * FROM clinic_register_day WHERE business_date=?", (d,)).fetchone()


def drawer_row(con, d):
    try:
        return con.execute("SELECT * FROM clinic_drawer_day WHERE business_date=?", (d,)).fetchone()
    except Exception:                            # noqa: BLE001
        return None


def drawer_total_p(vals):
    return sum(rupees * 100 * int(vals.get(key) or 0) for rupees, key in DENOMS)


def expected_cash_p(con, d):
    """What the drawer SHOULD hold: the register's cash across every section PLUS physiotherapy
    cash -- the owner's instruction of 04-Sep, and correct because it is one physical drawer.
    Returns None when the register has not been filled, because there is then nothing to expect."""
    reg = register_row(con, d)
    if reg is None:
        return None
    total = sum(reg["%s_cash_p" % sec] for sec, _ in SECTIONS)
    phy = physio_row(con, d)
    if phy is not None:
        total += phy["cash_p"]
    total -= refund_p(reg)                       # S999: the cash given back leaves the drawer (UPI stays as it came in)
    return total


def expected_handover_p(con, d):
    """S249: what physically LEAVES the counter at night = the day's cash (expected_cash_p, unchanged
    by the float) + the float as it opened - the float kept aside for tomorrow.  On a normal day the
    float opens and closes at its standing amount and this equals expected_cash_p exactly."""
    exp = expected_cash_p(con, d)
    if exp is None or _cm is None:
        return exp
    try:
        adj = _cm.float_adjust_p(con, d)
    except Exception:                            # noqa: BLE001
        adj = None
    return exp + (adj or 0)


def _float_note(con, d):
    """' - Rs X kept back into the float' / ' + Rs X released from the float', or nothing."""
    if _cm is None:
        return ""
    try:
        adj = _cm.float_adjust_p(con, d)
    except Exception:                            # noqa: BLE001
        adj = None
    if not adj:
        return ""
    return (" + &#8377; %s released from the float" % _r(adj)) if adj > 0 else (" &minus; &#8377; %s kept back into the float" % _r(-adj))


def _s249_blocks(con, d, u):
    """The other-UPI box and the float count, rendered by clinic_money; nothing when it is absent."""
    if _cm is None:
        return ""
    try:
        return _cm.register_blocks(con, d, u)
    except Exception as ex:                      # noqa: BLE001
        return "<div class='card'><p class='mut'>clinic_money: %s</p></div>" % _esc(ex)


def physio_row(con, d):
    try:
        return con.execute("SELECT * FROM clinic_physio_day WHERE business_date=?", (d,)).fetchone()
    except Exception:                            # noqa: BLE001
        return None


def docterz_day(con, d):
    """What Docterz says, split by tender, with split bills resolved into their legs."""
    out = {"cash": 0, "upi": 0, "card": 0, "other": 0, "known": False}
    try:
        split_ids, legs = set(), {"cash": 0, "upi": 0, "card": 0}
        for r in con.execute("SELECT clinic_id, tender, amount_p FROM clinic_day_tender "
                             "WHERE business_date=?", (d,)):
            split_ids.add(r["clinic_id"])
            t = r["tender"]
            k = ("cash" if t == "Cash" else
                 "card" if t in ("Debit Card", "Credit Card") else "upi")
            legs[k] += r["amount_p"]
        rows = list(con.execute("SELECT clinic_id, mode, amount_p FROM clinic_day_line "
                                "WHERE business_date=? AND section IN (?,?,?)",
                                (d, "consult", "xray", "proc")))
    except Exception:                                  # noqa: BLE001
        return out
    if not rows:
        return out
    out["known"] = True
    for k in ("cash", "upi", "card"):
        out[k] += legs[k]
    for r in rows:
        if r["clinic_id"] in split_ids:
            continue
        m, p = (r["mode"] or "").strip(), r["amount_p"] or 0
        if m == "Cash":
            out["cash"] += p
        elif m in ("Debit Card", "Credit Card"):
            out["card"] += p
        elif m in ("Online Payment", "Net Banking", "Patient APP", "Wallet"):
            out["upi"] += p
        else:
            out["other"] += p
    return out


def bank_upi(con, d):
    """(amount, known). known=False means the statement for that date has not arrived -- which is
    not the same as zero, and must never be shown as zero."""
    try:
        upto = con.execute("SELECT MAX(txn_date) m FROM upi_txn WHERE unit=?",
                           (_unit,)).fetchone()["m"]
        if not upto or d > upto:
            return None, False
        r = con.execute("SELECT COALESCE(SUM(amount_p),0) s FROM upi_txn "
                        "WHERE unit=? AND txn_date=?", (_unit, d)).fetchone()
        return r["s"], True
    except Exception:                                  # noqa: BLE001
        return None, False


def three_way(con, d):
    """The three records of one day, and which two agree. It states; it does not accuse."""
    reg = register_row(con, d)
    doc = docterz_day(con, d)
    phy = physio_row(con, d)
    bank, bank_known = bank_upi(con, d)
    r_cash = r_upi = r_card = None
    if reg is not None:
        # DRESSING clubs into PROCEDURES -- the owner's ruling. It is entered and stored on its
        # own line so the counter's register is reproduced exactly, and added here because that
        # is the head Docterz bills it under.
        r_cash = sum(reg["%s_cash_p" % s] for s, _ in SECTIONS)
        r_upi = sum(reg["%s_upi_p" % s] for s, _ in SECTIONS)
        r_card = sum(reg["%s_card_p" % s] for s, _ in SECTIONS)
    p_cash = phy["cash_p"] if phy is not None else None
    p_upi = phy["upi_p"] if phy is not None else None
    # S249: channel 5 -- a payment taken on a personal phone is NOT in the bank by nature.  It is
    # taken out of both our UPI figures before the bank is asked to agree, and named on the line.
    _oth = 0
    if _cm is not None:
        try:
            _oth = _cm.other_upi_total_p(con, d)
        except Exception:                        # noqa: BLE001
            _oth = 0
    verdict, why = "", ""
    if reg is None:
        verdict, why = "not entered", "the register has not been filled in for this day"
    elif not doc["known"]:
        verdict, why = "no docterz", "no Docterz day has been read for this date"
    elif not bank_known:
        verdict = "waiting_bank"
        why = ("the bank statement for this date has not arrived. Register and Docterz %s on UPI."
               % ("agree" if r_upi == doc["upi"] else "do NOT agree"))
    else:
        # PHYSIO IS NOT IN THIS COMPARISON. The owner, 04-Sep: "physio seperate upi channel used."
        # It settles on its own rail, so it never reaches the clinic merchant feed -- adding it to
        # our side would manufacture a difference on every day physio took a UPI payment. It is
        # recorded, shown on its own line, and left out of the arithmetic.
        rd = r_upi == doc["upi"]
        rb = (r_upi - _oth) == bank                                   # S249
        db_ = (doc["upi"] - _oth) == bank                             # S249
        if rd and rb:
            verdict, why = "all agree", "all three records agree on UPI"
        elif rd:
            verdict, why = "bank differs", ("the register and Docterz agree; the BANK differs. "
                                            "Look at the feed, not at the counter.")
        elif rb:
            verdict, why = "docterz differs", ("the register and the bank agree; DOCTERZ differs. "
                                               "The entry was most likely mis-keyed.")
        elif db_:
            verdict, why = "register differs", ("Docterz and the bank agree; the REGISTER differs. "
                                                "Most likely the register total was written wrong.")
        else:
            verdict, why = "all differ", "all three differ — this day needs a person, not a formula"
    # S968 (27-Nov-2026, the owner): the heading was read off UPI alone, so a cash or card difference between the register
    # and Docterz sat under a green "all agree" (26-Nov: cash Rs 100 apart). Now the heading and its line say so.
    if reg is not None and doc["known"] and verdict in ("all agree", "waiting_bank", "bank differs"):
        _s968 = [(n, a, b) for n, a, b in (("cash", r_cash, doc["cash"]), ("card", r_card, doc["card"])) if a != b]
        if _s968:
            _s968w = "; ".join("%s: register Rs %s, Docterz Rs %s" % (n, _r(a), _r(b)) for n, a, b in _s968)
            if verdict == "all agree":
                verdict = ("%s differs" % _s968[0][0]) if len(_s968) == 1 else "cash and card differ"
                why = ("UPI agrees in all three, but the register and Docterz differ on %s — see the day's corrections below"
                       % _s968w)
            else:
                why = why + " The register and Docterz also differ on %s." % _s968w
    # THE DRAWER IS A FOURTH SIGNAL, and the fastest one. The owner, 04-Sep: "a figure for the
    # Docterz and mpr reconciliation also? just a thought, but it will solve drawer cash."
    # He is right, and it closes the loop from the other end. A bill paid by UPI but rung as CASH
    # makes the register's cash too high -- so the DRAWER comes up short by exactly that amount,
    # the same evening, without waiting days for a statement. And when the MPR finally lands, the
    # bank is over by the same figure. Two independent measurements of one mistake, from opposite
    # directions. When they agree, nothing is missing and nobody need be asked about it.
    dr = drawer_row(con, d)
    exp = expected_handover_p(con, d)                                 # S249: the float moves the handover, never the collection
    drawer_diff = (dr["counted_p"] - exp) if (dr is not None and exp is not None) else None
    bank_diff = (bank - (doc["upi"] - _oth)) if (bank_known and doc["known"]) else None
    closed = (drawer_diff is not None and bank_diff is not None
              and drawer_diff < 0 and bank_diff > 0 and abs(drawer_diff) == bank_diff)
    same_way = (drawer_diff is not None and bank_diff is not None
                and drawer_diff < 0 and bank_diff > 0 and not closed)
    return dict(other_upi=_oth, reg=reg, doc=doc, phy=phy, bank=bank, bank_known=bank_known,
                drawer=dr, expected_cash=exp, drawer_diff=drawer_diff, bank_diff=bank_diff,
                closed=closed, same_way=same_way,
                r_cash=r_cash, r_upi=r_upi, r_card=r_card,
                p_cash=p_cash, p_upi=p_upi, verdict=verdict, why=why)


def _with_today(days):
    """S242 (D482): TODAY LEADS.

    The candidate days come from `clinic_day_revenue`, which is Docterz's record of a day. Docterz
    sends AFTER the day, so at the end of today that table's newest row is yesterday -- and the
    screen opened on yesterday, which is not the day the person came to fill.

    The register is the counter's own record and it does not wait for anybody. Today belongs at the
    head of the list whether Docterz has heard of it or not. A day with no Docterz row still renders
    correctly: `docterz_day` returns known=False and `bank_upi` returns (None, False), so the other
    two records read "not known" rather than a zero that would invent a difference.
    """
    t = dt.date.today().isoformat()
    return days if t in days else [t] + list(days)


def _floor_days(con, u, days):
    """S495: a STAFF login is shown no day before the lists' floor (aaj_floor.py: 01-Oct-2026, and only while the lists
    are started). The doctors' list is whole. Display only: no figure is worked from this list, and a day opened by its own
    address is as before. Without the helper, or if it fails, the list is what it has always been."""
    try:
        import aaj_floor                                         # noqa: PLC0415
        f = aaj_floor.floor_for(con, _require, u)
        return [d for d in days if str(d) >= f] if f else days
    except Exception:                                            # noqa: BLE001
        return days


# ---------------------------------------------------------------- pages
@bp.route("/finance/clinic/register")
def register_index():
    """MINIMUM TAPS: this does not show a list first. It opens the most recent day that has not
    been filled in, because that is what the person opening it came to do. The list is underneath."""
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return _shell("Register", _denied())
    con = _db()
    _ensure(con)
    days = [r[0] for r in con.execute(
        "SELECT business_date FROM clinic_day_revenue ORDER BY business_date DESC LIMIT 45")]
    if not days:
        today = dt.date.today()
        days = [(today - dt.timedelta(days=i)).isoformat() for i in range(21)]
    days = _floor_days(con, u, _with_today(days))
    done = {r[0] for r in con.execute("SELECT business_date FROM clinic_register_day")}
    todo = [d for d in days if d not in done]
    _t = _s978_today()                                 # S978 (K2b; his 15:09 27-Nov "morning for register work"): in the
    _pv = next((d for d in days if d < _t), None)       # morning, before the last working day is saved, it opens on THAT day
    if _pv and _pv in todo and _s978_hour() < S978_MORNING_UNTIL:   # review S5: the evening opens today, as before
        return redirect("/finance/clinic/register/%s" % _pv)
    if todo:
        return redirect("/finance/clinic/register/%s" % todo[0])
    return _shell("Daily register", _list_html(con, days, only_todo=True))


@bp.route("/finance/clinic/register/list")
def register_list():
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return _shell("Register", _denied())
    con = _db()
    _ensure(con)
    days = [r[0] for r in con.execute(
        "SELECT business_date FROM clinic_day_revenue ORDER BY business_date DESC LIMIT 45")]
    days = _floor_days(con, u, _with_today(days))
    return _shell("Daily register", _list_html(con, days, only_todo=False))


def _list_html(con, days, only_todo=True):
    """A DONE DAY DISAPPEARS. The owner's instruction: the list is a to-do, not an archive, so a
    day that has been filled leaves it. `all days` brings the finished ones back when someone
    needs to correct one."""
    done = {r[0] for r in con.execute("SELECT business_date FROM clinic_register_day")}
    if only_todo:
        days = [d for d in days if d not in done]
        if not days:
            return """<div class="card"><h2>Nothing left to fill</h2>
              <p>Every day the clinic has a record for has been entered. Well done.</p>
              <p class="navrow"><a class="btn" href="/finance/clinic/register/list">see all days</a>
              </p></div>"""
    body = ['<div class="card"><h2>%s</h2>' % ("Days still to fill" if only_todo else "Every day"),
            """<table class="grid"><thead><tr><th>Day</th><th class="r">Register</th>
      <th>Status</th><th></th></tr></thead><tbody>"""]
    for d in days:
        t = three_way(con, d)
        reg_tot = None if t["reg"] is None else (t["r_cash"] + t["r_upi"] + t["r_card"])
        _sm = _s636_summary(con, d) if t["reg"] is not None else None          # S636 (D776, F-1018)
        if _sm is not None:
            chip = ("<a class='pill %s' href='/finance/clinic/check/%s'>%s</a>"
                    % ("all_agree" if _sm[1] else "docterz_differs", d, _esc(_sm[0])))
        else:
            chip = "<span class='pill %s'>%s</span>" % (t["verdict"].replace(" ", "_"), _esc(t["verdict"] or "—"))
        body.append(
            "<tr><td class='d'>%s</td><td class='r'>%s</td>"
            "<td>%s</td>"
            "<td class='noprint'><a class='btn' href='/finance/clinic/register/%s'>%s</a></td></tr>"
            % (_human(d), _r(reg_tot) if reg_tot is not None else "—",
               chip, d,
               "edit" if t["reg"] is not None else "FILL"))
    body.append("</tbody></table>")
    body.append('<p class="navrow noprint"><a class="btn" href="/finance/clinic/register/%s">%s</a>'
                '</p></div>' % ("list" if only_todo else "", "all days" if only_todo
                                else "back to what is left"))
    return "".join(body)


@bp.route("/finance/clinic/register/<date>", methods=["GET", "POST"])
def register_card(date):
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return _shell("Register", _denied())
    if not _iso_ok(date):
        return _shell("Register", '<div class="card"><h2>Not a date.</h2></div>')
    con = _db()
    _ensure(con)
    msg = ""
    if request.method == "POST":
        now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        who = u.get("user", "")
        if request.form.get("drawer") == "count":
            vals, bad = {}, []
            for _rs, key in DENOMS:
                raw = (request.form.get(key) or "").strip()
                if raw == "":
                    vals[key] = 0
                    continue
                if not raw.isdigit():
                    bad.append("%s — %r is not a whole number of notes/coins" % (key, raw[:8]))
                else:
                    vals[key] = int(raw)
            if bad:
                msg = ("<div class='bad'><b>Nothing was saved.</b><br>%s</div>"
                       % "<br>".join(_esc(x) for x in bad))
            else:
                counted = drawer_total_p(vals)
                exp = expected_handover_p(con, date)                  # S249
                prev = drawer_row(con, date)
                cols = DRAWER_FIELDS
                if prev is None:
                    con.execute("INSERT INTO clinic_drawer_day (business_date, %s, counted_p, "
                                "expected_p, status, counted_by, handed_to, note, counted_at) "
                                "VALUES (?,%s,?,?,?,?,?,?,?)"
                                % (",".join(cols), ",".join("?" * len(cols))),
                                [date] + [vals[c] for c in cols] + [
                                    counted, exp, "counted", who,
                                    (request.form.get("handed_to") or "Dr Bhawna").strip()[:60],
                                    (request.form.get("dnote") or "").strip()[:200], now])
                else:
                    con.execute("UPDATE clinic_drawer_day SET %s, counted_p=?, expected_p=?, "
                                "status='counted', counted_by=?, handed_to=?, note=?, counted_at=? "
                                "WHERE business_date=?" % ",".join("%s=?" % c for c in cols),
                                [vals[c] for c in cols] + [
                                    counted, exp, who,
                                    (request.form.get("handed_to") or "Dr Bhawna").strip()[:60],
                                    (request.form.get("dnote") or "").strip()[:200], now, date])
                con.commit()
                if exp is None:
                    msg = ("<div class='ok'><b>Counted: ₹%s.</b> The register for this day has not "
                           "been filled in yet, so there is nothing to compare it with.</div>"
                           % _r(counted))
                elif counted == exp:
                    msg = ("<div class='ok'><b>₹%s counted, and that is exactly what the day's "
                           "takings say.</b> Confirm the handover below.</div>" % _r(counted))
                else:
                    d_ = counted - exp
                    msg = ("<div class='bad'><b>₹%s counted; the day's takings come to ₹%s.</b><br>"
                           "That is ₹%s %s. Count again, or write a line saying why and confirm."
                           "</div>" % (_r(counted), _r(exp), _r(abs(d_)),
                                       "more in the drawer" if d_ > 0 else "less in the drawer"))
        elif request.form.get("drawer") == "confirm":
            con.execute("UPDATE clinic_drawer_day SET status='confirmed', handed_to=?, "
                        "confirmed_at=? WHERE business_date=?",
                        ((request.form.get("handed_to") or "Dr Bhawna").strip()[:60], now, date))
            con.commit()
            if _audit:
                try:
                    _audit(con, "clinic_drawer_day", date, "confirm", before=None,
                           after={"counted_p": (drawer_row(con, date) or {})["counted_p"]}, who=who)
                    con.commit()
                except Exception:                # noqa: BLE001
                    pass
            msg = "<div class='ok'><b>Handover confirmed.</b> The cash is signed over.</div>"
        elif request.form.get("drawer") == "recount":
            con.execute("DELETE FROM clinic_drawer_day WHERE business_date=?", (date,))
            con.commit()
            msg = "<div class='ok'>Count cleared. Count again from the start.</div>"
        elif request.form.get("clear") == "yes":
            # An empty day saved by accident is worse than an unfilled one: it looks answered.
            # One tap undoes it, and the removal is audited like any other change.
            before = register_row(con, date)
            con.execute("DELETE FROM clinic_register_day WHERE business_date=?", (date,))
            con.execute("DELETE FROM clinic_physio_day WHERE business_date=?", (date,))
            con.commit()
            if _audit and before is not None:
                try:
                    _audit(con, "clinic_register_day", date, "delete",
                           before=dict({k: before[k] for k in FIELDS}, **_s999_was(before)), after=None, who=who)
                    con.commit()
                except Exception:                # noqa: BLE001
                    pass
            msg = ("<div class='ok'>Cleared. This day is back to not entered, and the removal is "
                   "in the audit log.</div>")
        else:
            vals, bad = {}, []
            for f in FIELDS + PHYSIO_FIELDS:
                p, e = _paise(request.form.get(f))
                if e:
                    bad.append("%s — %s" % (f.replace("_p", "").replace("_", " "), e))
                else:
                    vals[f] = p
            _s999_val = 0                                                     # S999: the "Cash wapas diye" line
            _s999_take = request.form.get("refund_line") == "1" and s999_offered(con, date, register_row(con, date))
            if _s999_take:
                p, e = _paise(request.form.get("refund_cash_p"))
                if e:
                    bad.append("Cash wapas diye — %s" % e)
                else:
                    _s999_val = p
            if bad:
                msg = ("<div class='bad'><b>Nothing was saved.</b><br>Fix these and press Save "
                       "again:<br>%s</div>" % "<br>".join(_esc(x) for x in bad))
            else:
                note = (request.form.get("note") or "").strip()[:300]
                before = register_row(con, date)
                if before is None:
                    con.execute("INSERT INTO clinic_register_day (business_date, %s, note, "
                                "entered_by, entered_at, updated_by, updated_at) "
                                "VALUES (?,%s,?,?,?,?,?)"
                                % (",".join(FIELDS), ",".join("?" * len(FIELDS))),
                                [date] + [vals[f] for f in FIELDS] + [note, who, now, who, now])
                else:
                    con.execute("UPDATE clinic_register_day SET %s, note=?, updated_by=?, "
                                "updated_at=? WHERE business_date=?"
                                % ",".join("%s=?" % f for f in FIELDS),
                                [vals[f] for f in FIELDS] + [note, who, now, date])
                if _s999_take:                                                # S999: written with the day, in the same commit
                    con.execute("UPDATE clinic_register_day SET refund_cash_p=?, refund_line=1 WHERE business_date=?",
                                (_s999_val, date))
                pb = physio_row(con, date)
                if pb is None:
                    con.execute("INSERT INTO clinic_physio_day (business_date, cash_p, upi_p, "
                                "entered_by, entered_at, updated_by, updated_at) "
                                "VALUES (?,?,?,?,?,?,?)",
                                (date, vals["physio_cash_p"], vals["physio_upi_p"],
                                 who, now, who, now))
                else:
                    con.execute("UPDATE clinic_physio_day SET cash_p=?, upi_p=?, updated_by=?, "
                                "updated_at=? WHERE business_date=?",
                                (vals["physio_cash_p"], vals["physio_upi_p"], who, now, date))
                # S249: who the physiotherapy money was handed to (Dr Manoj / Dr Bhawna), stamped
                # when it is first named; the doctors tap "received" on the physiotherapy table.
                _ht = (request.form.get("physio_handed_to") or "").strip()[:40]
                if _cm is not None:
                    try:
                        _cm._ensure(con)
                        _pr = physio_row(con, date)
                        _was = (_pr["handed_to"] if _pr is not None else "") or ""
                        if _ht and _was != _ht:
                            con.execute("UPDATE clinic_physio_day SET handed_to=?, handed_at=? WHERE business_date=?",
                                        (_ht, now, date))
                        elif not _ht and _was:
                            con.execute("UPDATE clinic_physio_day SET handed_to='', handed_at='' WHERE business_date=?", (date,))
                    except Exception:            # noqa: BLE001
                        pass
                con.commit()
                if _audit:
                    try:
                        _audit(con, "clinic_register_day", date,
                               "update" if before is not None else "insert",
                               before=(dict({k: before[k] for k in FIELDS}, **_s999_was(before))
                                       if before is not None else None),
                               after=(dict(vals, refund_cash_p=_s999_val) if _s999_take else vals), who=who)
                        con.commit()
                    except Exception:            # noqa: BLE001
                        pass
                msg = "<div class='ok'><b>Saved.</b> %s</div>" % _esc(three_way(con, date)["why"])
                _s968_spawn(con, date)                                          # S968: Shavez and reception told by push
                _sm = _s636_summary(con, date)                                  # S636 (D776): checked on the Save
                if _sm is not None:
                    msg += ("<div class='%s'><b>The day's check:</b> %s · <a href='#check'>see below</a></div>"
                            % ("ok" if _sm[1] else "bad", _esc(_sm[0])))
    return _shell("Register — %s" % _human(date), _card_html(con, date, u, msg))


def _card_html(con, date, u, msg):
    reg = register_row(con, date)
    phy = physio_row(con, date)
    t = three_way(con, date)

    def box(name, val):
        v = "" if not val else "%d" % int(round(val / 100.0))
        return ("<td><input name='%s' value='%s' inputmode='numeric' pattern='[0-9]*' "
                "autocomplete='off' class='amt'></td>" % (name, _esc(v)))

    rows = []
    for sec, label in SECTIONS:
        cells = "".join(box("%s_%s_p" % (sec, tn), None if reg is None else reg["%s_%s_p" % (sec, tn)])
                        for tn, _ in TENDERS)
        extra = " <span class='hint'>(counts with Procedures)</span>" if sec == "dress" else ""
        # S254 phone layout: the label on a row of its own, the three boxes on the next -- each box a
        # third of the screen, so a typed amount is readable in full on a regular Android phone.
        rows.append("<tr class='head'><th colspan='3'>%s%s</th></tr><tr class='boxes'>%s</tr>" % (label, extra, cells))

    _ht = ""
    if phy is not None:
        try:
            _ht = phy["handed_to"] or ""
        except (IndexError, KeyError):
            _ht = ""
    phys = ("<tr class='head'><th colspan='3'>Physiotherapy <span class='hint'>cash · UPI · handed to</span></th></tr>"
            "<tr class='boxes'>%s%s<td><select name='physio_handed_to' class='note' style='font-size:15px;padding:6px 2px;min-height:56px'>%s</select></td></tr>"
            % (box("physio_cash_p", None if phy is None else phy["cash_p"]),
               box("physio_upi_p", None if phy is None else phy["upi_p"]),
               "".join("<option value='%s'%s>%s</option>" % (v, " selected" if v == _ht else "", t)
                       for v, t in (("", "handed to…"), ("Dr Manoj", "Dr Manoj"), ("Dr Bhawna", "Dr Bhawna")))))

    who = ""
    if reg is not None:
        who = ("<p class='mut'>last saved by <b>%s</b> at %s</p>"
               % (_esc(reg["updated_by"] or reg["entered_by"]),
                  _esc(reg["updated_at"] or reg["entered_at"])))
    clear = ""
    if reg is not None:
        clear = ("<form method='post' class='clearf' "
                 "onsubmit='return confirm(\"Clear this day completely?\")'>"
                 "<input type='hidden' name='clear' value='yes'>"
                 "<button type='submit' class='clear'>Clear this day</button></form>")
    return """
      <div class="card"><h2>%s</h2>
        <p class="mut">What the counter register says. Leave a box empty for nothing.</p>
        %s
        <form method="post">
        <table class="grid entry"><thead><tr><th>Cash</th><th>UPI</th><th>Card</th>
          </tr></thead><tbody>%s
          <tr class="sep"><td colspan="3">kept separately at reception</td></tr>
          %s</tbody></table>
        %s
        <p><label class="mut" for="note">Note (optional)</label><br>
           <input id="note" name="note" class="note" value="%s" maxlength="300"></p>
        <button type="submit" class="save">Save this day</button>
        </form>
        %s%s
        <p class="noprint navrow"><a class="btn" href="/finance/clinic/register">next unfilled day</a>
        <a class="btn" href="/finance/clinic/register/list">all days</a>
        <a class="btn" href="/finance/clinic/day/%s">the day&#8217;s entries</a>
        <a class="btn" href="/finance/clinic/match/%s">morning match</a></p>
      </div>%s""" % (_human(date), msg, "".join(rows), phys, _s999_form_html(con, date, reg),
                     _esc("" if reg is None else (reg["note"] or "")), clear, who,
                     date, date, _s249_blocks(con, date, u) + _drawer_html(con, date) + _compare_html(t, date)
                     + _s636_check(con, date, u))                               # S636 (D776)


def _drawer_html(con, date):
    """The end-of-day count. Quantities in, the total done for them, then OK or count again."""
    row = drawer_row(con, date)
    exp = expected_handover_p(con, date)                              # S249
    counted = row["counted_p"] if row is not None else None

    def qty(key):
        v = "" if row is None or not row[key] else str(row[key])
        return ("<td><input name='%s' value='%s' inputmode='numeric' pattern='[0-9]*' "
                "autocomplete='off' class='amt qty' data-rs='%d'></td>"
                % (key, _esc(v), [r for r, k in DENOMS if k == key][0]))

    def band(title, rows_):
        out = ["<tr class='sep'><td colspan='3'>%s</td></tr>" % title]
        for rs, key in rows_:
            out.append("<tr><th class='sec'>&#8377; %d</th>%s"
                       "<td class='r' id='sub_%s'>&mdash;</td></tr>" % (rs, qty(key), key))
        return "".join(out)

    status = ""
    if row is not None:
        if row["status"] == "confirmed":
            status = ("<p class='verdict all_agree'>Handed over to %s and confirmed at %s.</p>"
                      % (_esc(row["handed_to"] or "Dr Bhawna"), _esc(row["confirmed_at"])))
        else:
            status = ("<p class='mut'>counted by <b>%s</b> at %s — not yet confirmed</p>"
                      % (_esc(row["counted_by"]), _esc(row["counted_at"])))

    lines = []
    if exp is not None:
        lines.append("<tr><th class='sec'>To hand over</th><td class='r'>&#8377; %s</td>"
                     "<td class='mut'>register + physiotherapy%s</td></tr>" % (_r(exp), _float_note(con, date)))
    if counted is not None:
        lines.append("<tr><th class='sec'>Counted in the drawer</th>"
                     "<td class='r'><b>&#8377; %s</b></td><td class='mut'></td></tr>" % _r(counted))
    if exp is not None and counted is not None:
        d_ = counted - exp
        lines.append("<tr><th class='sec'>Difference</th><td class='r'><b>%s</b></td>"
                     "<td class='mut'>%s</td></tr>"
                     % (("&#8377; %s" % _r(abs(d_))) if d_ else "none",
                        "" if not d_ else ("more in the drawer" if d_ > 0
                                           else "less in the drawer")))
    summary = ("<table class='grid'>%s</table>" % "".join(lines)) if lines else ""

    confirm = ""
    if row is not None and row["status"] != "confirmed":
        confirm = ("""<form method="post" class="inline">
          <input type="hidden" name="drawer" value="confirm">
          <label class="mut" for="ht">Handed to</label>
          <input id="ht" name="handed_to" class="note" value="%s" maxlength="60">
          <button type="submit" class="save">Yes — handed over, correct</button></form>
          <form method="post" class="inline"><input type="hidden" name="drawer" value="recount">
          <button type="submit" class="clear">Count again</button></form>"""
                   % _esc(row["handed_to"] or "Dr Bhawna"))

    # S254: folded. The line on the fold says what to hand over, or what was counted.
    if counted is not None:
        fold_line = "End of day — cash handed over · counted &#8377; %s%s" % (
            _r(counted), " ✓ confirmed" if (row is not None and row["status"] == "confirmed") else "")
    elif exp is not None:
        fold_line = "End of day — cash handed over · &#8377; %s to hand over" % _r(exp)
    else:
        fold_line = "End of day — cash handed over"
    fold_open = " open" if (row is not None and row["status"] != "confirmed") else ""
    return """
      <details class="card"%s><summary>%s</summary>
        <p class="mut">Count the notes into piles and type how many of each. The total is worked
        out for you. Coins are at the bottom — leave them empty on a day with none.</p>
        <form method="post">
        <input type="hidden" name="drawer" value="count">
        <table class="grid entry"><thead><tr><th>Note</th><th>How many</th><th class="r">Comes to</th>
          </tr></thead><tbody>%s%s</tbody>
          <tfoot><tr><th class="sec">Total counted</th><td></td>
            <td class="r" id="drawer_total"><b>&mdash;</b></td></tr></tfoot></table>
        <p><label class="mut" for="dnote">Note (optional)</label><br>
           <input id="dnote" name="dnote" class="note" value="%s" maxlength="200"></p>
        <button type="submit" class="save">Work out the total</button>
        </form>
        %s%s%s
      </details>
<script>
(function(){
  var f=document.querySelectorAll('.qty');
  function draw(){
    var t=0;
    for(var i=0;i<f.length;i++){
      var n=parseInt(f[i].value,10); if(isNaN(n)||n<0){n=0;}
      var rs=parseInt(f[i].getAttribute('data-rs'),10)*n; t+=rs;
      var c=document.getElementById('sub_'+f[i].name);
      if(c){c.innerHTML = rs ? ('\u20B9 '+rs.toLocaleString('en-IN')) : '\u2014';}
    }
    var d=document.getElementById('drawer_total');
    if(d){d.innerHTML='<b>'+(t?('\u20B9 '+t.toLocaleString('en-IN')):'\u2014')+'</b>';}
  }
  for(var i=0;i<f.length;i++){f[i].addEventListener('input',draw);}
  draw();
})();
</script>""" % (fold_open, fold_line, band("Notes", NOTES), band("Coins", COINS),
                 _esc("" if row is None else (row["note"] or "")), summary, status, confirm)


def _compare_html(t, date):
    doc, bank = t["doc"], t["bank"]

    def line(label, reg_v, doc_v, bank_v, note=""):
        return ("<tr><th class='sec'>%s</th><td class='r'>%s</td><td class='r'>%s</td>"
                "<td class='r'>%s</td><td class='mut'>%s</td></tr>"
                % (label, _r(reg_v) if reg_v is not None else "—",
                   _r(doc_v) if doc_v is not None else "—",
                   _r(bank_v) if bank_v is not None else "—", note))

    upi_note = ("" if t["bank_known"] else "statement not arrived") + (
        (" · &#8377; %s other UPI kept out" % _r(t["other_upi"])) if t.get("other_upi") else "")   # S249
    body = [line("Cash", t["r_cash"], doc["cash"] if doc["known"] else None, None,
                 "no bank feed exists for cash"),
            line("UPI", t["r_upi"], doc["upi"] if doc["known"] else None,
                 bank if t["bank_known"] else None, upi_note),
            line("Card", t["r_card"], doc["card"] if doc["known"] else None, None,
                 "the bank feed carries no card"),
            line("Physiotherapy", t["p_upi"] if t["p_upi"] is not None else None, None, None,
                 "its own UPI channel — not in the bank line above")]
    extra = ""
    if t.get("drawer") is not None and t.get("drawer_diff") is not None:
        dd = t["drawer_diff"]
        extra = ("<tr><th class='sec'>Drawer counted</th><td class='r'>%s</td><td class='r'>%s</td>"
                 "<td class='r'>—</td><td class='mut'>%s</td></tr>"
                 % (_r(t["drawer"]["counted_p"]), _r(t["expected_cash"]),
                    "matches the day's cash" if dd == 0 else
                    ("%s %s in the drawer" % (_r(abs(dd)), "more" if dd > 0 else "less"))))
    closer = ""
    if t.get("closed"):
        closer = ("<p class='verdict all_agree'>The drawer is short by exactly what the bank is "
                  "over — ₹%s. That is a bill paid by UPI and written down as cash. <b>No money is "
                  "missing</b>, and two separate records say so independently.</p>"
                  % _r(abs(t["drawer_diff"])))
    elif t.get("same_way"):
        closer = ("<p class='verdict waiting_bank'>The drawer is ₹%s light and the bank is ₹%s "
                  "over. Both point the same way — UPI written down as cash — but they do not "
                  "match to the rupee, so something else is in there too.</p>"
                  % (_r(abs(t["drawer_diff"])), _r(t["bank_diff"])))

    return """
      <details class="card"><summary>The three records, side by side · <span class="pill %s">%s</span></summary>
        <div style="overflow-x:auto"><table class="grid"><thead><tr><th></th><th class="r">Register</th>
          <th class="r">Docterz</th><th class="r">Bank</th><th></th></tr></thead>
          <tbody>%s%s</tbody></table></div>
        <p class="verdict %s">%s</p>%s
        <p class="mut">This screen states what the three records say. It does not decide who is
        right, and it never accuses anyone. Where two agree and one differs, that is the one to
        look at first.</p>
      </details>""" % (t["verdict"].replace(" ", "_"), _esc(t["verdict"] or "—"),
                       "".join(body), extra, t["verdict"].replace(" ", "_"), _esc(t["why"]), closer)


def _denied():
    return """<div class="card"><h2>Not permitted</h2><p>The daily register belongs to the clinic
      desk. Your login is not on it. If that is wrong, ask Dr Manoj.</p></div>"""


def _shell(title, body):
    """LARGE TYPE, HIGH CONTRAST, VISIBLE BOXES. The owner, 04-Sep: "your smallest font is very eye
    straining for me, background hurts the eyes, boxes are barely visible."

    So: nothing on this screen is below 16px, the body sits on a soft grey rather than a bright
    white, every input has a 2px border and a 54px tap target, and the type is near-black on warm
    off-white. It is used on a phone, at the counter, early in the morning."""
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5">
<title>%s</title><style>
:root{--ink:#14181c;--mut:#3c464e;--line:#8a9aa6;--accent:#14456e;--paper:#fffdf7;--bg:#dfe5e9;
      --entry:#fffbe6}
*{box-sizing:border-box}
body{margin:0;padding:14px;background:var(--bg);color:var(--ink);
 font:18px/1.6 "Segoe UI",system-ui,-apple-system,sans-serif;-webkit-text-size-adjust:100%%}
h1{font-size:23px;margin:0 0 12px;color:var(--accent);font-weight:700}
h2{font-size:20px;margin:0 0 10px;color:var(--accent)}
.card{background:var(--paper);border:2px solid var(--line);border-radius:10px;padding:16px;
 margin:0 0 16px}
.mut{color:var(--mut);font-size:16px}
.hint{color:var(--mut);font-size:15px;font-weight:400}
table.grid{width:100%%;border-collapse:collapse;font-size:18px}
.grid th,.grid td{border:2px solid var(--line);padding:10px}
.grid thead th{background:#cfdae3;font-size:17px;color:var(--ink)}
.r{text-align:right;white-space:nowrap}.d{white-space:nowrap;font-weight:600}
.sec{text-align:left;background:#eef2f5;width:33%%;font-size:18px}
.none{text-align:center;color:var(--mut)}
tr.sep td{background:#eef2f5;color:var(--mut);font-size:16px;text-align:center;padding:8px}
.entry input.amt{width:100%%;min-height:54px;font-size:22px;padding:10px 12px;
 border:2px solid #5b6b76;border-radius:8px;text-align:right;background:var(--entry);color:var(--ink)}
.entry input.amt:focus{border-color:var(--accent);background:#fff;outline:3px solid #9dc0e0}
.note{width:100%%;min-height:50px;padding:10px;border:2px solid #5b6b76;border-radius:8px;
 font-size:18px;background:var(--entry)}
button.save{background:var(--accent);color:#fff;border:0;border-radius:9px;padding:16px 26px;
 font-size:20px;font-weight:600;cursor:pointer;width:100%%;margin-top:6px}
button.clear{background:var(--paper);color:#8c2f2f;border:2px solid #8c2f2f;border-radius:9px;
 padding:11px 18px;font-size:17px;cursor:pointer}
.clearf,.inline{margin-top:14px}
.inline{display:inline-block;margin-right:12px}
.inline .note{display:inline-block;width:auto;min-width:170px;margin:0 8px}
.inline button.save{width:auto;margin-top:0}
tfoot th.sec,tfoot td{background:#dff0d8;font-size:20px}
#drawer_total{font-size:22px}
a.btn{display:inline-block;border:2px solid var(--accent);color:var(--accent);border-radius:9px;
 padding:11px 16px;text-decoration:none;font-size:17px;margin:6px 8px 0 0;background:var(--paper)}
.navrow{margin-top:14px}
.ok{background:#dff0d8;border-left:6px solid #2c6e2f;padding:13px 15px;margin-bottom:14px;
 font-size:18px}
.bad{background:#fadbd8;border-left:6px solid #9c2a20;padding:13px 15px;margin-bottom:14px;
 font-size:18px}
.pill{font-size:16px;padding:4px 11px;border-radius:12px;background:#e3e8eb;white-space:nowrap;
 border:1px solid var(--line)}
.pill.all_agree{background:#dff0d8}.pill.not_entered{background:#eceff1;color:var(--mut)}
.pill.docterz_differs,.pill.register_differs,.pill.all_differ,.pill.cash_differs,.pill.card_differs,.pill.cash_and_card_differ{background:#fadbd8}
.pill.bank_differs,.pill.waiting_bank{background:#fdeecd}
a.pill{color:var(--ink);text-decoration:underline;white-space:normal;display:inline-block}
.verdict{font-weight:700;margin:14px 0 6px;font-size:19px}
/* S254 phone layout: every head on its own row, three equal boxes beneath; the extras folded */
tr.head th{text-align:left;background:#eef2f5;font-size:18px;padding:8px 10px}
tr.boxes td{width:33.3%%;padding:6px 4px}
.entry input.amt{padding:8px 6px}
.entry thead th{font-size:16px;padding:6px}
details.card>summary{cursor:pointer;font-size:19px;font-weight:700;color:var(--accent);list-style-position:inside}
details.card[open]>summary{margin-bottom:10px}
@media (max-width:620px){
 body{padding:10px;font-size:19px}
 .card{padding:12px}
 .grid th,.grid td{padding:8px 6px}
 .sec{width:30%%;font-size:17px}
 tr.boxes td{padding:5px 3px}
 .entry input.amt{font-size:22px;min-height:56px;padding:6px 6px;letter-spacing:.3px}
 details.card>summary{font-size:18px}
 a.btn{display:block;text-align:center;margin:10px 0 0}
}
@media print{@page{size:A4 portrait;margin:12mm}.noprint,form{display:none!important}
 body{background:#fff;padding:0;font-size:12pt}.card{border:none;padding:0}}
</style></head><body><h1>Dr. Manoj Agarwal Clinic — daily register</h1>
%s</body></html>""" % (_esc(title), body)


# =====================================================================================================================
# S1069_SUNDAY_PHYSIO_BOX (02-Dec-2026, the parent's session 598; S593_PHYSIO_PLAN_FINAL K2, D1220; mock-up board 7 passed
# by the owner 08:07-08:24: "Sunday's collection and slips stay on Sunday only"). Reception's register for a day D shows, on
# top, one box per physio day just before D that has no register of its own -- a Sunday, or a holiday on which Bhati wrote
# slips -- walking back from D-1 to the last day with a register (at most S1069_BACK days), from the setting
# physio_book.sunday_alone_from on (laid by this kit's installer to the next Sunday; never before it, so the history written
# into Monday stays as it is). The box writes ONLY clinic_physio_day for that day, under that day's own date (a new row, or
# the box's own row corrected; audited). It never touches the register row of either day. Bhati's slips of that day are shown
# beside it. The drawer is unchanged in practice: the box day's physio cash reaches the counter with D's money, so D's
# expected cash counts it (expected_cash_p below), exactly as when reception wrote it into D's own figure.
S1069_ALONE_KEY = "physio_book.sunday_alone_from"
S1069_BACK = 3


def _s1069_alone_from(con):
    try:
        r = con.execute("SELECT value FROM setting WHERE key=?", (S1069_ALONE_KEY,)).fetchone()
        v = str(r[0] if r and r[0] else "").strip()
    except Exception:                            # noqa: BLE001
        v = ""
    return v if _iso_ok(v) and len(v) == 10 else "9999-12-31"


def _s1069_slips(con, d):
    """Bhati's clinic slips of a day (physio_book's tables, read only): (n, cash_p, upi_p); (0, 0, 0) when there are none."""
    try:
        r = con.execute("SELECT COUNT(*), COALESCE(SUM(CASE WHEN s.mode='cash' THEN s.amount_p END),0), "
                        "COALESCE(SUM(CASE WHEN s.mode='upi' THEN s.amount_p END),0) FROM physio_session s "
                        "JOIN physio_course c ON c.id=s.course_id WHERE c.kind='clinic' AND s.voided_at='' AND s.day=?", (d,)).fetchone()
        return int(r[0] or 0), int(r[1] or 0), int(r[2] or 0)
    except Exception:                            # noqa: BLE001
        return 0, 0, 0


def _s1069_open(con, d):
    """Docterz holds lines of that day -> the clinic was open (physio_book's own S1066 rule)."""
    try:
        return con.execute("SELECT 1 FROM clinic_day_line WHERE business_date=? LIMIT 1", (d,)).fetchone() is not None
    except Exception:                            # noqa: BLE001
        return False


def s1069_box_days(con, d):
    """[(day, physio row or None)] -- the physio days just before d with no register of their own, oldest first."""
    if not _iso_ok(d):
        return []
    alone = _s1069_alone_from(con)
    base = dt.date(int(d[:4]), int(d[5:7]), int(d[8:10]))
    out = []
    for k in range(1, S1069_BACK + 1):
        p = (base - dt.timedelta(days=k)).isoformat()
        if register_row(con, p) is not None:
            break
        if p < alone:
            break
        ph = physio_row(con, p)
        if _s1069_open(con, p):                  # an open day (a Sunday too) not yet entered: its own page, never a box here
            break
        if (base - dt.timedelta(days=k)).weekday() == 6:
            out.append((p, ph))
            continue
        if ph is not None or _s1069_slips(con, p)[0]:
            out.append((p, ph))
    return list(reversed(out))


_s1069_expected_cash_p = expected_cash_p


def expected_cash_p(con, d):                    # noqa: F811 -- S1069: the box days' physio cash reaches the counter with d's money
    total = _s1069_expected_cash_p(con, d)
    if total is None:
        return None
    try:
        for _p, ph in s1069_box_days(con, d):
            if ph is not None:
                total += ph["cash_p"] or 0
    except Exception:                            # noqa: BLE001 -- the drawer as before
        pass
    return total


def _s1069_box_html(con, date):
    out = []
    for p, ph in s1069_box_days(con, date):
        pd = dt.date(int(p[:4]), int(p[5:7]), int(p[8:10]))
        name = ("Kal Ravivaar" if (dt.date(int(date[:4]), int(date[5:7]), int(date[8:10])) - pd).days == 1 and pd.weekday() == 6
                else ("Ravivaar" if pd.weekday() == 6 else "Chhutti ka din"))
        n, bc, bu = _s1069_slips(con, p)
        v = lambda x: "" if not x else "%d" % int(round(x / 100.0))     # noqa: E731
        line = ""
        if n:
            line = "Bhati ki is din ki slips: %d · Cash &#8377; %s · UPI &#8377; %s" % (n, _r(bc), _r(bu))
            if ph is not None:
                line += (" — <b>mil gaya &#10003;</b>" if (bc == (ph["cash_p"] or 0) and bu == (ph["upi_p"] or 0)) else " — <b>farak hai</b>")
        done = ("<p class='mut'>Likha gaya: Cash &#8377; %s · UPI &#8377; %s (%s). Galat ho to badal kar dobara save karein.</p>"
                % (_r(ph["cash_p"] or 0), _r(ph["upi_p"] or 0), _esc(ph["updated_by"] or ph["entered_by"] or ""))) if ph is not None else ""
        out.append("<div class='card noprint' style='border-color:var(--accent)'><h2>%s (%s) ka physio</h2>"
                   "<p class='mut'>Is din ki physio slips ka paisa — <b>%s ki tareekh par</b> jaata hai, aaj ke din mein nahi. Iska cash aaj ke drawer mein gina jaata hai.</p>%s"
                   "<form method='post'><input type='hidden' name='s1069_day' value='%s'>"
                   "<table class='grid entry'><thead><tr><th>Cash</th><th>UPI</th></tr></thead><tbody><tr class='boxes'>"
                   "<td><input name='s1069_cash' value='%s' inputmode='numeric' pattern='[0-9]*' autocomplete='off' class='amt'></td>"
                   "<td><input name='s1069_upi' value='%s' inputmode='numeric' pattern='[0-9]*' autocomplete='off' class='amt'></td>"
                   "</tr></tbody></table>%s<button type='submit' class='save'>%s ka physio save karo</button></form></div>" % (
                       name, pd.strftime("%a %d %b"), pd.strftime("%d %b"), done, p,
                       v(ph["cash_p"] if ph is not None else 0), v(ph["upi_p"] if ph is not None else 0),
                       ("<p class='mut'>%s</p>" % line) if line else "", name))
    return "".join(out)


_s1069_card_html = _card_html


def _card_html(con, date, u, msg):              # noqa: F811 -- S1069: the box on top; the register below exactly as before
    try:
        box = _s1069_box_html(con, date)
    except Exception:                            # noqa: BLE001 -- the register as before
        box = ""
    return box + _s1069_card_html(con, date, u, msg)


@bp.before_request
def _s1069_post():
    """The box's own POST, answered before the register's view (whose other branches would read it as a whole day)."""
    if request.method != "POST" or request.endpoint != "clinic_register.register_card" or not request.form.get("s1069_day"):
        return None
    u, err = _require("maker", "checker", unit=_unit)
    if err:
        return _shell("Register", _denied())
    date = (request.view_args or {}).get("date") or ""
    p = request.form.get("s1069_day") or ""
    if not _iso_ok(date) or len(date) != 10:
        return _shell("Register", "<div class='bad'><b>Nothing was saved.</b> Not a date.</div>")
    con = _db()
    _ensure(con)
    days = dict(s1069_box_days(con, date)) if _iso_ok(date) else {}
    if p not in days:
        return _shell("Register — %s" % _human(date), _card_html(con, date, u, "<div class='bad'><b>Nothing was saved.</b> "
                      "Yeh din yahan se nahi likha ja sakta.</div>"))
    cash, e1 = _paise(request.form.get("s1069_cash"))
    upi, e2 = _paise(request.form.get("s1069_upi"))
    if e1 or e2:
        return _shell("Register — %s" % _human(date), _card_html(con, date, u, "<div class='bad'><b>Nothing was saved.</b> %s</div>"
                      % _esc(e1 or e2)))
    who = u.get("user", "")
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    before = physio_row(con, p)
    if register_row(con, p) is not None:           # a register written for that day since the page opened: never touched from here
        return _shell("Register — %s" % _human(date), _card_html(con, date, u, "<div class='bad'><b>Nothing was saved.</b> "
                      "Us din ka register ab likha hua hai — wahin badlein.</div>"))
    con.execute("INSERT INTO clinic_physio_day (business_date, cash_p, upi_p, entered_by, entered_at, updated_by, updated_at) "
                "VALUES (?,?,?,?,?,?,?) ON CONFLICT(business_date) DO UPDATE SET cash_p=excluded.cash_p, upi_p=excluded.upi_p, "
                "updated_by=excluded.updated_by, updated_at=excluded.updated_at", (p, cash, upi, who, now, who, now))
    con.commit()
    if _audit:
        try:
            _audit(con, "clinic_physio_day", p, "update" if before is not None else "insert",
                   before=(dict(cash_p=before["cash_p"], upi_p=before["upi_p"]) if before is not None else None),
                   after=dict(cash_p=cash, upi_p=upi, via="S1069 box on %s" % date), who=who)
            con.commit()
        except Exception:                        # noqa: BLE001
            pass
    pd = dt.date(int(p[:4]), int(p[5:7]), int(p[8:10]))
    return _shell("Register — %s" % _human(date), _card_html(con, date, u, "<div class='ok'><b>Saved.</b> %s ka physio %s ki tareekh par likha gaya: "
                  "Cash &#8377; %s · UPI &#8377; %s.</div>" % (pd.strftime("%a %d %b"), pd.strftime("%d %b"), _r(cash), _r(upi))))
