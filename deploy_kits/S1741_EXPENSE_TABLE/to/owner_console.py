#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""owner_console.py -- S481_COMMAND_CONSOLE (parent; session 294, 05-Oct-2026). The owner's word of that morning: "a small
informative tile at top of my pwa, clickable and expandable ... who and when the exports and entries were done for the day,
what all is pending where ... the daily revenues ... anything I need to review, approve ... all collapsible, expandable
sections, down to granular details, across sanjeevni, docterz, attendance, scanapp ... this tile should lead to my command
console type of page".

ONE READING LAYER over what the estate already computes. It makes no figure of its own: every line is the answer of the
module that owns it (clinic_money.match_day, sanjeevni_cash.days, darpan_kal, packs, slip_adjust, slip_log, records,
sanjeevni_approvals.needs_you, att_core.compute_day), the duty map's own due_sql (DUTY_MAP.json, D648), or one plain
SELECT on the owner's table.

HOW IT CANNOT WRITE. Several of those readers write (they create tables, keep counters, refresh a cached figure), so none
of them is ever called on the live connection. The page asks for a reading; a SEPARATE SHORT PROCESS
(owner_console.py --build) copies finance.db with SQLite's own backup into a private temp folder, points FINANCE_DB at the
copy BEFORE it imports any module of the app, calls the owners on the copy, writes ONE json file and deletes the copy.
The service only ever reads that file. The asset app's and the staff register's databases are opened read-only.

NO PATIENT IN THE READING. Where an owner's answer carries a patient's name, clinic ID, phone or a bank reference (the
slip match, the bank pairs, a flag's sentence), only its count, code and amount are taken.

Doors (the owner only -- checker of unit 'packs'):
  GET /finance/console              the page (owner_console.html beside this file)
  GET /finance/console/api/state    the last reading, and whether a new one is being made (?refresh=1 asks for one)
  GET /finance/console/api/tile     the figures of the Today tile on the Clinic app's home
A reading older than five minutes is replaced in the background when either door is asked; there is no timer job.

1.1 (S487_AAJ_KA_KAAM, 05-Oct-2026, D679): the staff's lines and the owner's own lines are now cut from the SAME list the
staff see (aaj_kaam.build_all on the copy): the duty map by its own due_sql with NOTHING BEFORE THE FLOOR (01-Sep-2026)
counted, the parent's extra lines, and the taps with who and when. What the floor hides from the owner's own lines is
said in one grey line. Each queue's head line opens that person's list as they see it. Without aaj_kaam.py (or with a
fault in it) the reading falls back to 1.0's own reading of the map. Three wording slips seen live on 05-Oct are mended
('no punch yet' late in the day, '0 min late').
"""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

VERSION = "S697 1.5"
# S697 (01-Nov-2026, the parent, S377; D818, F-1079, F-1080, the owner's words 20:17-20:32 IST on the Sanjeevni chat's list):
# the Sanjeevni section gains, under its Needs-you lines, the owner's daily and periodic Sanjeevni pages with their own
# figures (the purchase-orders page with the reception phone's state, the review queue, the expiry watch, the stock check,
# Darpan's corrections) and ONE Marg-reports line (reports_tile.status: today's pair, the monthly ones, his own lists overdue;
# the retired Stock Expiry never listed); every figure is the page's own reader on the copy. The month's section carries two
# month chips and no second link to its page. A line may carry a figure (fig) drawn bold at its end; the page tints a line
# by its dot. TARGET_DOOR learns the expiry page and the owner's purchase-orders page (?old=1).
# S696 (01-Nov-2026, the parent, S376; the owner's "Build now" 18:01 IST on the mock-up): THE MONTH -- one more section of the
# reading ("The month": the month just ended and the running one, where each stands, his actions) and its own page
# /finance/console/month, filled from /finance/console/api/month. The reading is month_read.py's, made inside this builder on
# the copy like every other section; the page is month_page.html beside this file. Nothing new is written anywhere.
# S542 (13-Oct-2026, the owner 07:26: "check why my command console does not show the amounts. Although the 12th October amounts
# are showing in the relevant page of doctor's revenue ... whenever I update something through the command console, and then I
# come back to command console and even refresh it, then also those stale messages are not cleared"): the clinic's day reads
# Docterz's own day total while the counter sheet is not filled (it read Rs 0 -- the match stops early and carries no totals);
# the page asks for a fresh reading when it is opened and when he comes back to it (owner_console.html).
# S512 (10-Oct-2026, the owner's list item 8 -- the console's small kit): F-779 the work section follows HIS PANEL -- each person's
# list exactly as they see it (his switches, his own lines, the green 'done' rows) and their tasks with the answers; F-774 the
# System line says how old the freshness reading is and never calls feeds fresh on a reading older than a day; F-795 the flag
# codes in words (pos_diff, mpr_missing, mpr_rejected).
FIN = os.path.dirname(os.path.abspath(__file__))


def _env(name, default):
    return os.environ.get(name) or default


# the reading is NOT named *.json: the nightly code bundle takes every /root/finance/*.json to Drive, and a reading holds
# the day's revenue and the staff's punches. *.dat, *.lock, *.err and *.log are in none of the bundle's lists.
SNAP = _env("CONSOLE_SNAPSHOT", os.path.join(FIN, "console_reading.dat"))
LOCK = SNAP + ".lock"
ERRF = SNAP + ".err"
LOG = _env("CONSOLE_BUILD_LOG", os.path.join(FIN, "console_build.log"))
PAGE = os.path.join(FIN, "owner_console.html")
MONTH_PAGE = os.path.join(FIN, "month_page.html")   # S696: the owner's page "The month"
ATT_DIR = _env("CONSOLE_ATT_DIR", "/root")
ASSETS_DB = _env("CONSOLE_ASSETS_DB", "/root/assetapp/assets.db")
REGISTER_DB = _env("CONSOLE_REGISTER_DB", "/root/staff_register/staff_register.db")
DUTY_MAP = _env("DUTY_MAP_JSON", "/root/deploy/repo/claude_code_briefs/DUTY_MAP.json")
FRESH = _env("CONSOLE_FRESHNESS", os.path.join(FIN, "freshness.json"))
BEAT = _env("CONSOLE_BEAT", os.path.join(FIN, "reception_heartbeat.json"))
MAX_AGE = 300            # seconds: a reading older than this is replaced when the page or the tile asks
LOCK_STALE = 150         # seconds: a lock older than this belongs to a build that was killed outright
BUILD_LIMIT = 120        # seconds: the builder stops itself, says so, and cleans up
FAIL_WAIT = 60           # seconds: after a build that FAILED, no new one is started (a fault never becomes a loop)

# ============================================================================================ the service's part
_db = None
_require = None
_unit = "packs"
_CHILDREN = []

DENIED = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
          "<title>Command console</title><body style='font-family:system-ui;margin:40px 20px;color:#1d211f'>"
          "<h2>This page is the owner's.</h2><p>Your login does not open it.</p><p><a href='/portal'>Back to the Clinic app</a></p>")


def _read_snapshot():
    try:
        with open(SNAP, encoding="utf-8") as fh:
            s = json.load(fh)
        return s, max(0, int(time.time() - float(s.get("built_epoch") or 0)))
    except Exception:                                                  # noqa: BLE001 -- no reading yet, or half a file
        return None, None


def _label(s):
    """'as of 16:20' for a reading of today, 'as of 04-Oct 21:40' for an older one -- the owner must never take
    yesterday's reading for today's."""
    if not s:
        return ""
    d = str(s.get("as_of") or "")[:10]
    if d == dt.date.today().isoformat():
        return "as of %s" % (s.get("as_of_hm") or "")
    return "as of %s %s" % (dm(d), s.get("as_of_hm") or "")


def _building():
    try:
        return (time.time() - os.stat(LOCK).st_mtime) < LOCK_STALE
    except OSError:
        return False


def _reap():
    for p in list(_CHILDREN):
        if p.poll() is not None:
            _CHILDREN.remove(p)


def _note_err(kind, text):
    """One line beside the reading: '<epoch>|<failed or stopped>|<HH:MM -- words>'. Best effort; never raises."""
    try:
        part = "%s.part%d" % (ERRF, os.getpid())
        with open(part, "w", encoding="utf-8") as fh:
            fh.write("%d|%s|%s -- %s" % (int(time.time()), kind, time.strftime("%H:%M"), str(text)[:200]))
        os.chmod(part, 0o600)
        os.replace(part, ERRF)
    except OSError:
        pass


def _read_err():
    """(kind, words, age in seconds) of the note beside the reading, or (None, None, None)."""
    try:
        with open(ERRF, encoding="utf-8") as fh:
            raw = fh.read(400)
        t, kind, words = raw.split("|", 2)
        return kind, words, max(0, int(time.time()) - int(t))
    except (OSError, ValueError):
        return None, None, None


def _kick(db_path):
    """Start ONE builder, detached. True when one is running after the call."""
    _reap()
    try:
        if (time.time() - os.stat(LOCK).st_mtime) < LOCK_STALE:
            return True
        # a stale lock: that build was killed before it could clean up. Exactly ONE asker takes it over -- a rename
        # succeeds for one caller only -- and the page is told what happened until the next reading is whole.
        dead = "%s.dead%d" % (LOCK, os.getpid())
        os.rename(LOCK, dead)
        os.unlink(dead)
        _note_err("stopped", "the reading before this one was stopped before it finished")
    except OSError:
        pass                                                           # no lock, or the other asker took the stale one
    kind, _words, age = _read_err()
    if kind == "failed" and age is not None and age < FAIL_WAIT:
        return False                                                   # it failed a moment ago: the page says so; no loop
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        return True                                                    # the other worker took it this instant
    except OSError:
        return False                                                   # the folder cannot be written (a full disk)
    try:
        try:
            os.write(fd, ("%d %s" % (os.getpid(), time.strftime("%Y-%m-%d %H:%M:%S"))).encode("ascii"))
        except OSError:
            pass
    finally:
        os.close(fd)
    try:
        log = open(LOG, "wb")
        try:
            os.chmod(LOG, 0o600)
            p = subprocess.Popen([sys.executable or "/usr/bin/python3", "-B", os.path.abspath(__file__), "--build",
                                  "--db", db_path, "--out", SNAP, "--lock", LOCK],
                                 cwd=FIN, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                 start_new_session=True, close_fds=True)
        finally:
            log.close()
        _CHILDREN.append(p)
        return True
    except Exception:                                                  # noqa: BLE001
        try:
            os.unlink(LOCK)
        except OSError:
            pass
        return False


def init(app, db_getter, require_fn, unit="packs"):
    global _db, _require, _unit
    from flask import Blueprint, Response, jsonify, request            # noqa: PLC0415
    _db, _require, _unit = db_getter, require_fn, unit
    bp = Blueprint("owner_console", __name__)

    def _gate():
        return _require("checker", unit=_unit)

    def _db_path():
        try:
            for r in _db().execute("PRAGMA database_list").fetchall():
                if r[1] == "main":
                    return r[2] or ""
        except Exception:                                              # noqa: BLE001 -- no path: no builder, the older reading stands
            pass
        return ""

    def _state(force):
        snap, age = _read_snapshot()
        stale = snap is None or age is None or age > MAX_AGE
        building = _building()
        if not building and (stale or (force and (age is None or age > 15))):
            p = _db_path()
            building = bool(p) and _kick(p)
        _kind, berr, _age = _read_err()
        return snap, age, stale, building, berr

    @bp.route("/finance/console")
    def console_page():
        _u, err = _gate()
        if err:
            return Response(DENIED, status=403, mimetype="text/html")
        try:
            with open(PAGE, encoding="utf-8") as fh:
                html = fh.read()
        except OSError as e:
            return Response("The console's page file could not be read (%s)." % e, status=500, mimetype="text/plain")
        r = Response(html, mimetype="text/html")
        r.headers["Cache-Control"] = "no-store"
        return r

    @bp.route("/finance/console/api/state")
    def console_state():
        _u, err = _gate()
        if err:
            return err
        snap, age, stale, building, berr = _state(request.args.get("refresh") == "1")
        r = jsonify(ok=True, snapshot=snap, age_s=age, stale=stale, building=building, build_error=berr,
                    as_of_label=_label(snap), max_age_s=MAX_AGE, version=VERSION)
        r.headers["Cache-Control"] = "no-store"
        return r

    @bp.route("/finance/console/api/tile")
    def console_tile():
        _u, err = _gate()
        if err:
            return err
        snap, age, stale, building, _berr = _state(False)
        s = snap or {}
        r = jsonify(ok=True, tile=s.get("tile"), as_of_label=_label(snap), as_of=s.get("as_of"), day_words=s.get("day_words"),
                    age_s=age, stale=stale, building=building)
        r.headers["Cache-Control"] = "no-store"
        return r

    @bp.route("/finance/console/month")
    def console_month_page():                                      # S696: the owner's page "The month" (his login alone)
        _u, err = _gate()
        if err:
            return Response(DENIED, status=403, mimetype="text/html")
        try:
            with open(MONTH_PAGE, encoding="utf-8") as fh:
                html = fh.read()
        except OSError as e:
            return Response("The month page's file could not be read (%s)." % e, status=500, mimetype="text/plain")
        r = Response(html, mimetype="text/html")
        r.headers["Cache-Control"] = "no-store"
        return r

    @bp.route("/finance/console/api/month")
    def console_month():                                           # S696: the month reading, from the same snapshot as the console
        _u, err = _gate()
        if err:
            return err
        snap, age, stale, building, berr = _state(request.args.get("refresh") == "1")
        s = snap or {}
        r = jsonify(ok=True, month=s.get("month"), as_of_label=_label(snap), as_of=s.get("as_of"), age_s=age, stale=stale,
                    building=building, build_error=berr, failed=s.get("failed"), max_age_s=MAX_AGE, version=VERSION)
        r.headers["Cache-Control"] = "no-store"
        return r

    app.register_blueprint(bp)
    try:                                                               # S851: the Patients page (his login alone, the same gate)
        import patients_page as _s851_pp                               # noqa: PLC0415 -- beside this file
        _s851_pp.init(app, db_getter, require_fn, unit)
    except Exception as _ex_s851:                                      # noqa: BLE001 -- the console stands without it
        print("patients_page NOT mounted: %s" % _ex_s851, file=sys.stderr)
    try:                                                               # S882: the two ledgers (his login alone, the same gate)
        import payment_ledgers as _s882_pl                             # noqa: PLC0415 -- beside this file
        _s882_pl.init(app, db_getter, require_fn, unit)
    except Exception as _ex_s882:                                      # noqa: BLE001 -- the console stands without it
        print("payment_ledgers NOT mounted: %s" % _ex_s882, file=sys.stderr)
    try:                                                               # S868: the days he is not sitting (the same gate)
        import off_days as _s868_od                                    # noqa: PLC0415 -- beside this file
        _s868_od.init(app, db_getter, require_fn, unit)
    except Exception as _ex_s868:                                      # noqa: BLE001 -- the console stands without it
        print("off_days NOT mounted: %s" % _ex_s868, file=sys.stderr)
    try:                                                               # S897: the Docterz reports -- one door (the same gate)
        import docterz_door as _s897_dd                                # noqa: PLC0415 -- beside this file
        _s897_dd.init(app, db_getter, require_fn, unit)
    except Exception as _ex_s897:                                      # noqa: BLE001 -- the console stands without it
        print("docterz_door NOT mounted: %s" % _ex_s897, file=sys.stderr)
    try:                                                               # S1404: the Clean-up plan card (the same gate)
        import cleanup_plan as _s1404_cp                               # noqa: PLC0415 -- beside this file
        _s1404_cp.init(app, db_getter, require_fn, unit)
    except Exception as _ex_s1404:                                     # noqa: BLE001 -- the console stands without it
        print("cleanup_plan NOT mounted: %s" % _ex_s1404, file=sys.stderr)
    try:                                                               # S1621: the Doctor card (the same gate)
        import doctor_core as _s1621_dc                                # noqa: PLC0415 -- beside this file
        _s1621_dc.init(app, db_getter, require_fn, unit)
    except Exception as _ex_s1621:                                     # noqa: BLE001 -- the console stands without it
        print("doctor_core NOT mounted: %s" % _ex_s1621, file=sys.stderr)
    try:                                                               # was S1264: the act door
        if _s1264_esc is not None:
            _s1264_esc.init(app, db_getter, require_fn, unit)
    except Exception as e:                                           # noqa: BLE001
        print("S1264 act door NOT mounted: %r" % (e,), file=sys.stderr)
    try:                                                               # S1509: who is in, the counts and the lab's day on the home's tile
        import console_tile as _s1509_ct                               # noqa: PLC0415 -- beside this file
        _s1509_ct.init(app, _gate, db_getter, _read_snapshot, sys.modules[__name__])
    except Exception as e:                                           # noqa: BLE001 -- the tile shows dashes for them
        print("S1509 console_tile NOT mounted: %r" % (e,), file=sys.stderr)
    try:                                                               # was S1273: the revenue tile's door
        def s1273_revenue_tile():
            _u, err = _require("checker", unit=_unit)
            if err:
                return err
            try:
                r = jsonify(dict(s1273_line(_db(), s1273_now()), ok=True))
            except Exception as e:                                   # noqa: BLE001 -- the tile keeps its own words
                r = jsonify(ok=False, error="%s: %s" % (type(e).__name__, str(e)[:120]))
            r.headers["Cache-Control"] = "no-store"
            return r
        app.add_url_rule("/finance/console/api/revenue-tile", "s1273_revenue_tile", s1273_revenue_tile)
    except Exception as e:                                           # noqa: BLE001
        print("S1273 revenue tile door NOT mounted: %r" % (e,), file=sys.stderr)


# ============================================================================================ the builder's part
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DOW = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def inr(p):
    """paise -> '₹1,62,880' (Indian grouping; the paise are shown only when there are any)."""
    if p is None:
        return "–"
    p = int(p)
    neg, p = p < 0, abs(p)
    r, ps = divmod(p, 100)
    s = str(r)
    if len(s) > 3:
        head, tail, parts = s[:-3], s[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return ("\u2212\u2060" if neg else "") + "₹" + s + ((".%02d" % ps) if ps else "")       # a minus that never leaves its amount


def _iso(d):
    return d if isinstance(d, str) else d.isoformat()


def dmy(iso):
    """'2026-10-03...' -> 'Sat 03-Oct'."""
    try:
        d = dt.date.fromisoformat(str(iso)[:10])
        return "%s %02d\u2011%s" % (DOW[d.weekday()], d.day, MON[d.month - 1])        # a hyphen that never breaks a line
    except Exception:                                                  # noqa: BLE001
        return str(iso or "")[:10]


def hm(ts):
    m = re.search(r"[T ](\d{2}:\d{2})", str(ts or ""))
    return m.group(1) if m else ""


def when(ts, today):
    """A stamp as the owner reads it: '21:41' today, '03-Oct 21:41' otherwise."""
    s = str(ts or "")
    if not s:
        return ""
    if s[:10] == today:
        return hm(s) or "today"
    try:
        d = dt.date.fromisoformat(s[:10])
        return ("%02d\u2011%s %s" % (d.day, MON[d.month - 1], hm(s))).strip()
    except Exception:                                                  # noqa: BLE001
        return s[:16]


def days_since(since):
    try:
        return (dt.date.today() - dt.date.fromisoformat(str(since)[:10])).days
    except Exception:                                                  # noqa: BLE001
        return None


def tidy(text):
    """Typography only, never a figure: the estate's lines are written for a log (' -- ', 'day(s)', a setting's name in
    brackets); the owner reads them on a phone. '3 day(s)' -> '3 days', '1 day(s)' -> '1 day', ' -- ' -> ' — '."""
    t = str(text)
    t = re.sub(r"\s*\((?:after )?[a-z_]+\.[a-z_]+\)", "", t)                      # '(after purchase.scan_wait_days)'
    t = re.sub(r"(\d+)(\s+(?:[A-Za-z']+\s+){0,3}?[A-Za-z]+)\(s\)", lambda m: m.group(1) + m.group(2) + ("" if m.group(1) == "1" else "s"), t)
    t = t.replace("(s)", "s")
    t = re.sub(r"\b(\d{1,2})-([A-Z][a-z]{2}|\d{1,2})(?:-(\d{2,4}))?\b",                # a date never breaks across two lines
               lambda m: m.group(1) + "\u2011" + m.group(2) + (("\u2011" + m.group(3)) if m.group(3) else ""), t)
    return t.replace(" -- ", " — ").replace("X-ray", "X\u2011ray")


def L(dot, text, b=None, who=None, href=None, link=None, table=None, tlabel=None, sub=False, fill=None, why=None, fig=None):
    d = dict(dot=dot, text=tidy(text))
    if table:
        table = dict(head=list(table.get("head") or []), rows=[[tidy(c) for c in r] for r in (table.get("rows") or [])])
    for k, v in (("b", b), ("who", tidy(who) if who else None), ("href", href), ("link", link), ("table", table), ("tlabel", tlabel),
                 ("fill", fill), ("why", why), ("fig", str(fig) if fig is not None else None)):           # S697: fig = the figure, bold at the end
        if v:
            d[k] = v
    if sub:
        d["sub"] = True
    return d


def unread(what, e):
    """One grey line in plain words; the technical reason travels in 'why' (kept in the reading, not drawn on the page)."""
    return L("n", "%s could not be read just now." % what, why="%s: %s" % (type(e).__name__, str(e)[:160]))


def piece(lines, what, fn):
    """One piece of a section: its lines, or one grey line saying it could not be read. A piece never takes its section down."""
    try:
        got = fn()
        if got:
            lines.extend(got if isinstance(got, list) else [got])
    except Exception as e:                                             # noqa: BLE001
        lines.append(unread(what, e))


def nlen(v):
    if isinstance(v, (list, tuple, dict, set)):
        return len(v)
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


FLAG_WORDS = {"not_filled": "the counter sheet is not filled", "total_diff": "the counter sheet and Docterz differ",
              "bank_extra": "money reached the bank with no Docterz entry", "no_docterz": "no Docterz export for the day",
              "not_in_bank": "a Docterz online payment has not reached the bank",
              "pos_diff": "the POS machine's UPI total differs from the bank's",                     # S512 (F-795)
              "mpr_missing": "the bank's daily statement (MPR) has not come",
              "mpr_rejected": "the bank's daily statement (MPR) could not be read"}
HEAD_WORDS = {"consult": "Consultation", "xray": "X-ray", "proc": "Procedures + dressing", "cash": "Cash", "upi": "UPI",
              "card": "Card"}
STATUS_WORDS = {"submitted": "filed, to approve", "draft": "draft, to approve", "approved": "approved", "locked": "locked",
                "closed_holiday": "closed (holiday)"}
TARGET_DOOR = {"days": "/finance/approvals", "returns": "/finance/approvals", "bank": "/finance/approvals",
               "porders": "/finance/porders?old=1", "stock": "/finance/stock/page/hub", "checks-kal": "/finance/darpan/kal",
               "checks-marg": "/finance/approvals", "expiry": "/finance/sanjeevni/expiry"}     # S697: the owner's pages, not the staff's
# S697: the owner's Sanjeevni pages, as the Sanjeevni chat listed them (S375, 01-Nov-2026) -- links only, the pages unchanged
SANJ_PAGES = dict(porders="/finance/porders?old=1", review="/finance/review", expiry="/finance/sanjeevni/expiry", stock="/finance/stock/page/hub",
                  corr="/finance/darpan/corrections", reports="/finance/reports/aaj",
                  mwatch="/finance/sanjeevni/marg-watch")                       # S811 (the Sanjeevni chat): the Marg watch


def flag_word(code, amount_p):
    w = FLAG_WORDS.get(code) or str(code or "flag").replace("_", " ")
    return w + ((" (%s)" % inr(amount_p)) if amount_p else "")


# ------------------------------------------------------------------------------------------- the duty map (D648)
def read_duties(copy_path):
    """Every duty of DUTY_MAP.json with its own due_sql run on the copy, read-only -- the same guard amir_day keeps
    (one SELECT/WITH, no ';'). late = due for allowed_days or more (or since unknown), exactly as amir_day raises it."""
    with open(DUTY_MAP, encoding="utf-8") as fh:
        m = json.load(fh)
    out = []
    ro = sqlite3.connect("file:%s?mode=ro" % copy_path, uri=True, timeout=5)
    try:
        for du in list(m.get("duties") or []):
            sql = str(du.get("due_sql") or "").strip().rstrip(";").strip()
            row = dict(id=du.get("id"), person=du.get("person"), duty=str(du.get("duty") or du.get("id") or ""),
                       tile=du.get("tile"), door=du.get("door"), n=0, since=None, days=None, late=False, err=None,
                       owner_line=du.get("owner_line"), who=str((m.get("people") or {}).get(du.get("person"), du.get("person") or "")))
            try:
                row["allowed"] = int(du.get("allowed_days") or 0)
            except (TypeError, ValueError):
                row["allowed"] = 0
            if not sql or not re.match(r"(?is)^(select|with)\b", sql) or ";" in sql:
                row["err"] = "no readable due_sql"
            else:
                try:
                    r = ro.execute(sql).fetchone()
                    row["n"] = int((r[0] if r else 0) or 0)
                    row["since"] = r[1] if (r is not None and len(r) > 1) else None
                except Exception as e:                                 # noqa: BLE001
                    row["err"] = str(e)[:90]
            if row["n"] > 0:
                row["days"] = days_since(row["since"]) if row["since"] else None
                row["late"] = row["days"] is None or row["days"] >= row["allowed"]
            out.append(row)
    finally:
        ro.close()
    return dict(version=m.get("version"), people=m.get("people") or {}, shared=m.get("shared") or {}, duties=out)


def dm(iso):
    """'2026-10-03...' -> '03-Oct'."""
    return dmy(iso)[4:] if re.match(r"\d{4}-\d{2}-\d{2}", str(iso or "")) else str(iso or "")[:10]


def duty_line(d, sub=True):
    """One due duty in the duty map's OWN owner's words (its owner_line, filled as amir_day fills it); where the map
    gives a duty no such line, the duty's own description with the count in front."""
    if d["err"]:
        return L("n", "Not read just now: %s" % d["duty"], sub=sub, why=d["err"])
    dot, link = ("b" if d["late"] else "w"), (d["tile"] or "open")
    if d.get("owner_line"):
        try:
            text = str(d["owner_line"]).format(n=d["n"], days=(d["days"] if d["days"] is not None else "?"),
                                               since=dm(d["since"]) if d["since"] else "-", person=d.get("who") or "")
            return L(dot, text, href=d["door"], link=link, sub=sub)
        except Exception:                                              # noqa: BLE001 -- a line the map cannot fill: its description
            pass
    tail = ""
    if d["since"]:
        tail = " · since %s" % dm(d["since"])
        if d["days"] is not None and d["days"] > 0:
            tail += " (%d day%s)" % (d["days"], "" if d["days"] == 1 else "s")
    return L(dot, d["duty"] + tail, b=str(d["n"]), href=d["door"], link=link, sub=sub)


# ------------------------------------------------------------------------------------------- attendance
def read_attendance(now):
    """att_core.compute_day for today (the attendance system's own engine and files, read only), and each person's USUAL
    first punch -- the median of the last 30 days that have one."""
    if ATT_DIR not in sys.path:
        sys.path.append(ATT_DIR)                                       # appended: the finance app's own modules win
    import att_core                                                    # noqa: PLC0415
    staff = att_core.load_staff()
    punches = att_core.load_punches()
    day = att_core.compute_day(now.date(), staff, punches)
    first = {}
    lo = now.date() - dt.timedelta(days=30)
    for uid, t in punches:
        d = t.date()
        if lo <= d < now.date():
            k = (uid, d)
            if k not in first or t < first[k]:
                first[k] = t
    mins = {}
    for (uid, _d), t in first.items():
        mins.setdefault(uid, []).append(t.hour * 60 + t.minute)
    usual = {}
    for uid, v in mins.items():
        if len(v) >= 3:
            v.sort()
            m = v[len(v) // 2]
            usual[uid] = (m, "%02d:%02d" % divmod(m, 60))
    return dict(day=day, usual=usual, staff=staff)


def punch_by_login(att, logins, now=None):
    """login -> that person's line of today, ONLY where exactly one active staff name carries the login as a word."""
    out = {}
    if not att:
        return out
    day, usual = att["day"], att["usual"]
    nowm = (now.hour * 60 + now.minute) if now is not None else None
    rows = [(r, True) for r in day["present"]] + [(r, False) for r in day["absent"]]
    for lg in logins:
        hit = [(r, here) for r, here in rows if lg.lower() in re.findall(r"[a-z]+", str(r.get("name") or "").lower())]
        if len(hit) != 1:
            continue
        r, here = hit[0]
        if here:
            out[lg] = "in %s" % r["first"].strftime("%H:%M") + ((" · %d min late" % r["late_min"]) if (r.get("late") and r.get("late_min")) else "")
        else:
            u = usual.get(r["uid"])
            past = bool(u and nowm is not None and nowm > u[0] + 30)       # well past the usual hour: 'today', not 'yet'
            out[lg] = ("no punch today" if past else "no punch yet") + ((" (usual %s)" % u[1]) if u else "")
    return out


# ------------------------------------------------------------------------------------------- the sections
def _s786_when(a):
    try:
        t = dt.datetime.strptime(a or "", "%Y-%m-%d %H:%M")
    except ValueError:
        return "time not read"
    return "%s %d %s, %d:%02d %s" % (t.strftime("%a"), t.day, t.strftime("%b"), (t.hour % 12) or 12, t.minute, "PM" if t.hour >= 12 else "AM")


def _s786_booking_line(con):
    """S786 (the owner, 11-Nov-2026 07:15 / 07:59 IST): a Needs-you line while an online booking paid on Docterz is booked for
    today or later -- red while one booked outside his timings has not been called by staff. None when there are none, or
    anything fails (no table yet: nothing has come)."""
    try:
        today = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
        rs = con.execute("SELECT name, appt_at, out_of_hours, COALESCE(called_at,'') FROM online_booking "
                         "WHERE substr(COALESCE(appt_at,''),1,10) >= ? ORDER BY appt_at LIMIT 20", (today,)).fetchall()
    except Exception:                                                  # noqa: BLE001 -- the section stands without it
        return None
    if not rs:
        return None
    need = sum(1 for r in rs if r[2] and not r[3])
    if len(rs) == 1:
        t = "Online booking paid on Docterz: %s, %s" % (rs[0][0] or "?", _s786_when(rs[0][1]))
    else:
        t = "%d online bookings paid on Docterz, the next %s" % (len(rs), _s786_when(rs[0][1]))
    if need:
        t += " -- %d outside your timings, staff have not called yet" % need
    return L("b" if need else "w", t, href="/portal/booking", link="Online booking")


def _s785_xray_line(con):
    """S785 (the owner, 11-Nov-2026 06:38 IST): a Needs-you line while X-ray photos older than check_screens.STAFF_DAYS wait --
    since S782 they are off reception's list and his and Shavez's to file. None when there are none, or anything fails."""
    try:
        import check_screens as CS                                     # noqa: PLC0415
        old = len(CS._parked(con)) - len(CS._parked(con, recent=True))
        days = int(CS.STAFF_DAYS)
    except Exception:                                                  # noqa: BLE001 -- the section stands without it
        return None
    if old <= 0:
        return None
    return L("w", "%d X-ray photo%s waiting more than %d days -- yours and Shavez's to file" % (old, "" if old == 1 else "s", days),
             href="/finance/records/xray-check", link="X-ray photos")


def _s846_nid_line(con):
    """S846 (the owner, 16-Nov-2026): slips whose patient is not in Docterz -- his to enter back-dated. None when none."""
    try:
        import not_in_docterz as NID                     # noqa: PLC0415
        n, _o = NID.counts(con)
    except Exception:                                    # noqa: BLE001 -- the section stands without it
        return None
    if not n:
        return None
    return L("w", "%d slip%s not in Docterz -- yours to enter back-dated" % (n, "" if n == 1 else "s"),
             href=NID.PAGE_URL, link="Slips not in Docterz")


def _s1732_lines(con):
    """S1732 (D1760): Shavez's new balances and the payments he took -- each opens the slip desk's Balances box. [] when none."""
    try:
        import slip_balance                              # noqa: PLC0415
        return [L("w", t, href=slip_balance.DESK, link="Slip desk") for t in slip_balance.needs_lines(con)]
    except Exception:                                    # noqa: BLE001 -- the section stands without it
        return []


def _sec_needs_map(con, cx):
    lines = []
    duties = cx.get("duties")
    if duties:
        allmine = [d for d in duties["duties"] if d["person"] == "manoj"]
        mine = [d for d in allmine if d["n"] > 0]
        mine.sort(key=lambda d: (0 if d["late"] else 1, -(d["days"] or 0)))
        for d in mine:
            ln = duty_line(d, sub=False)
            first = str(d.get("tile") or "").split(" ")[0].lower()
            if first and not d["err"] and not ln.get("b") and not ln["text"].lower().startswith(first):
                ln["b"], ln["text"] = "%s:" % d["tile"], " " + ln["text"]          # whose page the line belongs to
            try:
                if d["id"] == "manoj.slip_adjust":
                    import slip_adjust                                 # noqa: PLC0415
                    pend = slip_adjust.pending(con)
                    amt = any(a.get("amount_p") for a in pend)
                    rows = [[str(a.get("kind") or ""), "%s %s" % (str(a.get("series") or "").upper(), a.get("slip_no") or "")]
                            + ([inr(a.get("amount_p")) if a.get("amount_p") else "–"] if amt else [])
                            + [str(a.get("made_by") or ""), when(a.get("made_at"), cx["today"])] for a in pend]
                    if rows:
                        ln["table"] = dict(head=["Kind", "Slip"] + (["Amount"] if amt else []) + ["By", "When"], rows=rows[:40])
                        ln["tlabel"] = "see the %d" % len(rows)
                elif d["id"] == "manoj.clinic_flags":
                    import clinic_money                                # noqa: PLC0415
                    rows = [[dmy(q["business_date"]), flag_word(q["code"], q["amount_p"])]
                            for q in (dict(x) for x in clinic_money.owner_queue(con))]
                    if rows:
                        ln["table"] = dict(head=["Day", "What"], rows=rows[:40])
                        ln["tlabel"] = "see the %d" % len(rows)
                elif d["id"] == "manoj.cash_received":
                    rows = [[dmy(r[0]), inr(r[1]), str(r[2] or "").replace("dr_", "Dr ").title()] for r in con.execute(
                        "SELECT business_date, handed_p, handed_to FROM darpan_kal_day WHERE unit='medical' AND handed_p IS NOT NULL "
                        "AND received_at IS NULL ORDER BY business_date DESC LIMIT 40")]
                    if rows:
                        ln["table"] = dict(head=["Day", "Cash", "Handed to"], rows=rows)
                        ln["tlabel"] = "see the %d" % len(rows)
                elif d["id"] == "manoj.approve_days":
                    wait = [str(r[0]) for r in con.execute(
                        "SELECT business_date FROM day_entry WHERE unit='medical' AND status IN ('submitted','draft') "
                        "ORDER BY business_date LIMIT 40")]
                    if wait:                                   # S852 (AF-41): the oldest day's age; a day passed over between approved ones
                        last_ok = str(con.execute("SELECT MAX(business_date) FROM day_entry WHERE unit='medical' "
                                                  "AND status IN ('approved','locked')").fetchone()[0] or "")
                        skipped = [x for x in wait if last_ok and x < last_ok]
                        bits = []
                        try:
                            age = (dt.date.fromisoformat(cx["today"]) - dt.date.fromisoformat(wait[0])).days
                            bits.append("the oldest has waited %d day%s" % (age, "" if age == 1 else "s"))
                        except Exception:                      # noqa: BLE001
                            pass
                        if skipped:
                            bits.append("passed over while later days were approved: %s" % ", ".join(dmy(x) for x in skipped))
                            ln["dot"] = "b"
                        ln["who"] = " · ".join(bits + [", ".join(dmy(x) for x in wait)])
            except Exception:                                          # noqa: BLE001 -- the line stands without its detail
                pass
            lines.append(ln)
        n = len(mine)
        late = sum(1 for d in mine if d["late"])
        if not lines:
            lines.append(L("g", "Nothing is waiting for you."))
        errs = [d for d in allmine if d["err"]]
        if errs:
            lines.append(L("n", "%d of your own lines could not be checked just now." % len(errs),
                           why="; ".join("%s: %s" % (d["id"], d["err"]) for d in errs)[:400]))
    else:
        # the duty map could not be read: the approvals page's own lines, so the section is never silently empty
        lines.append(L("n", "The duty map could not be read just now; these are the approvals page's own lines instead.",
                       why=cx.get("duties_err") or "no map"))
        nn = [x for x in (cx.get("needs_you") or {}).get("lines") or [] if x.get("cls") in ("bad", "warn")]
        for x in nn:
            lines.append(L("b" if x.get("cls") == "bad" else "w", x.get("text") or "", href=TARGET_DOOR.get(x.get("target"), "/finance/approvals"),
                           link="open"))
        n, late = len(nn), sum(1 for x in nn if x.get("cls") == "bad")
    cx["tile"]["needs_n"] = n
    cx["tile"]["needs_late"] = late
    return dict(ok=True, name="Needs you", chip=str(n), cls=("b" if late else ("w" if n else "g")),
                word=("%d late" % late) if late else ("waiting" if n else "all clear"), open=bool(n), lines=lines)


def _needs_detail(con, cx, did, ln, aaj):
    """The rows behind one of the owner's lines -- never older than the floor the count itself stands on."""
    fl = aaj.get("floor") or "0000-00-00"
    if did == "manoj.slip_adjust":
        import slip_adjust                                             # noqa: PLC0415
        pend = slip_adjust.pending(con)
        amt = any(a.get("amount_p") for a in pend)
        rows = [[str(a.get("kind") or ""), "%s %s" % (str(a.get("series") or "").upper(), a.get("slip_no") or "")]
                + ([inr(a.get("amount_p")) if a.get("amount_p") else "–"] if amt else [])
                + [str(a.get("made_by") or ""), when(a.get("made_at"), cx["today"])] for a in pend]
        if rows:
            ln["table"] = dict(head=["Kind", "Slip"] + (["Amount"] if amt else []) + ["By", "When"], rows=[[tidy(c) for c in r] for r in rows[:40]])
            ln["tlabel"] = "see the %d" % len(rows)
    elif did == "manoj.clinic_flags":
        import clinic_money                                            # noqa: PLC0415
        f2 = (aaj.get("views") or {}).get("clinic_money_flag") or fl
        rows = [[dmy(q["business_date"]), flag_word(q["code"], q["amount_p"])]
                for q in (dict(x) for x in clinic_money.owner_queue(con)) if str(q["business_date"]) >= f2]
        if rows:
            ln["table"] = dict(head=["Day", "What"], rows=[[tidy(c) for c in r] for r in rows[:40]])
            ln["tlabel"] = "see the %d" % len(rows)
    elif did == "manoj.cash_received":
        rows = [[dmy(r[0]), inr(r[1]), str(r[2] or "").replace("dr_", "Dr ").title()] for r in con.execute(
            "SELECT business_date, handed_p, handed_to FROM darpan_kal_day WHERE unit='medical' AND handed_p IS NOT NULL "
            "AND received_at IS NULL ORDER BY business_date DESC LIMIT 40")]
        if rows:
            ln["table"] = dict(head=["Day", "Cash", "Handed to"], rows=[[tidy(c) for c in r] for r in rows])
            ln["tlabel"] = "see the %d" % len(rows)
    elif did == "manoj.approve_days":
        f2 = (aaj.get("views") or {}).get("day_entry") or fl
        days = [dmy(r[0]) for r in con.execute(
            "SELECT business_date FROM day_entry WHERE unit='medical' AND status IN ('submitted','draft') AND business_date >= ? "
            "ORDER BY business_date LIMIT 40", (f2,))]
        if days:
            ln["who"] = tidy(", ".join(days))


def _needs_own(con, cx):
    """1.1: the owner's own lines, cut from the same engine as the staff's lists (the floor laid under the map's SQL)."""
    aaj = cx.get("aaj")
    if not aaj:
        return _sec_needs_map(con, cx)
    lines = []
    allmine = [i for i in aaj["items"] if i["person"] == "manoj" and i["kind"] == "sql"]
    mine = sorted([i for i in allmine if i["n"] > 0 and not i["err"]], key=lambda i: (0 if i["late"] else 1, -(i["days"] or 0)))
    for i in mine:
        ln = L("b" if i["late"] else "w", i["en"], href=i["door"], link=i["tile"] or "open")
        first = str(i.get("tile") or "").split(" ")[0].lower()
        if first and not ln["text"].lower().startswith(first):
            ln["b"], ln["text"] = "%s:" % i["tile"], " " + ln["text"]              # whose page the line belongs to
        try:
            _needs_detail(con, cx, i["id"], ln, aaj)
        except Exception:                                              # noqa: BLE001 -- the line stands without its detail
            pass
        lines.append(ln)
    xl = _s785_xray_line(con)                                          # S785: X-ray photos that are now his and Shavez's
    if xl:
        lines.append(xl)
    bl = _s786_booking_line(con)                                       # S786: online bookings paid on Docterz
    if bl:
        lines.append(bl)
    nl = _s846_nid_line(con)                                           # S846: slips not in Docterz, his to enter
    if nl:
        lines.append(nl)
    bals = _s1732_lines(con)                                           # S1732: balances waiting for his OK / accept
    lines += bals
    # S836 (the owner 13-Nov: 'Not in Docterz' is a complimentary X-ray, not a payment gap): S791's red line is gone; the X-ray page
    # and Shavez's Check karein close each one with one tap (Muft X-ray / Parchi bana di).
    n, late = len(mine) + (1 if xl else 0) + (1 if bl else 0) + (1 if nl else 0) + len(bals), sum(1 for i in mine if i["late"])
    if not lines:
        lines.append(L("g", "Nothing is waiting for you."))
    hidden = sum(max(0, int(i["n_all"]) - int(i["n"])) for i in allmine if not i["err"])
    if hidden:
        lines.append(L("n", "%d older item%s from before %s %s not shown here; %s own page still holds %s."
                       % (hidden, "" if hidden == 1 else "s", dm(aaj.get("floor")), "is" if hidden == 1 else "are",
                          "its" if hidden == 1 else "their", "it" if hidden == 1 else "them"),
                       why="; ".join("%s: %d of %d" % (i["id"], i["n"], i["n_all"]) for i in allmine if i["n_all"] > i["n"])[:300]))
    errs = [i for i in allmine if i["err"]]
    if errs:
        lines.append(L("n", "%d of your own lines could not be checked just now." % len(errs),
                       why="; ".join("%s: %s" % (i["id"], i["err"]) for i in errs)[:400]))
    cx["tile"]["needs_n"] = n
    cx["tile"]["needs_late"] = late
    return dict(ok=True, name="Needs you", chip=str(n), cls=("b" if late else ("w" if n else "g")),
                word=("%d late" % late) if late else ("waiting" if n else "all clear"), open=bool(n), lines=lines)


def sec_needs(con, cx):
    """Needs you: his own lines, then what each kit laid on them, in the order they came."""
    r = _needs_own(con, cx)
    try:                                                 # was S1076: the purchase-flow line opens his grouped page here too
        r = dict(r, lines=[dict(l, href="/finance/porders/flow") if str(l.get("text") or "").lstrip().startswith("Purchase orders:") else l
                           for l in (r.get("lines") or [])])
    except Exception as e:                               # noqa: BLE001
        print("S1076 needs dress failed: %r" % (e,), file=sys.stderr)
    r = s1245_add(r, cx)                                 # was S1245: Sukhveer's late job, or a battery problem
    try:                                                 # S1453: the call list's patients who need him
        r = s1453_calls(r, cx)
    except Exception as e:                               # noqa: BLE001
        print("S1453 call list needs: %r" % (e,), file=sys.stderr)
    try:                                                 # was S1269: new and older
        r = s1269_split(r, cx)
    except Exception as e:                               # noqa: BLE001
        print("S1269 needs split: %r" % (e,), file=sys.stderr)
    try:                                                 # was S1272: the two lines at the bottom, the older ones folded
        r = s1272_needs(r, cx)
    except Exception as e:                               # noqa: BLE001
        s1272_say("needs", e)
    return r


def _money_own(con, cx):
    import bank_mpr_status as BM                                       # noqa: PLC0415
    import clinic_money as CM                                          # noqa: PLC0415
    import clinic_register as CR                                       # noqa: PLC0415
    import darpan_kal as DK                                            # noqa: PLC0415
    import packs as PK                                                 # noqa: PLC0415
    import sanjeevni_cash as SC                                        # noqa: PLC0415
    D, S, today, T = cx["clinic_day"], cx["sanj_day"], cx["today"], cx["tile"]
    lines = []
    state = {"flags": 0, "bad": False}

    def clinic():
        m = CM.match_day(con, D)
        p1 = m.get("p1") or {}
        v = m.get("verdict")
        flags = m.get("flags") or []
        rev = con.execute("SELECT total_amount_p FROM clinic_day_revenue WHERE business_date=?", (D,)).fetchone()
        if p1 and m.get("doc_known"):                                  # the match ran: its own Docterz figure
            amt = int(p1.get("docterz_p") or 0)
        elif rev is not None:                                          # S542: no match yet -- Docterz's day, as the Revenue page shows it
            amt = int(rev[0] or 0)
        elif m.get("filled"):                                          # S542: the counter sheet in, Docterz not yet -- the sheet's total
            try:
                amt = sum(CM._reg_totals(CM._register(con, D))[0].values())
            except Exception:                                          # noqa: BLE001
                amt = None
        else:
            amt = None
        word, dot = {"nothing_to_do": ("matched", "g"), "day_check": ("see the day check", "w"), "flags": ("%d flag%s" % (len(flags), "" if len(flags) == 1 else "s"), "w"),
                     "not_filled": ("counter sheet not filled", "b"), "waiting_docterz": ("waiting for the Docterz export", "w")
                     }.get(v, (str(v or "not read").replace("_", " "), "n"))
        state["flags"] += len(flags)
        state["bad"] = state["bad"] or dot == "b"
        who = []
        reg = CR.register_row(con, D)
        who.append(("counter sheet by %s %s" % (reg["entered_by"], when(reg["entered_at"], today))) if reg else "counter sheet not filled")
        ex = con.execute("SELECT rows, taken_at FROM docterz_export WHERE kind='consultation' AND business_date=? AND status='current' "
                         "ORDER BY id DESC LIMIT 1", (D,)).fetchone()
        who.append(("Docterz export %s (%d rows)" % (when(ex["taken_at"], today), int(ex["rows"] or 0))) if ex else "no Docterz export yet")
        try:
            bs = BM.mpr_state(con, D, unit="clinic")
            if bs.get("state") == "applied":
                who.append("bank UPI %s in%s" % (inr(bs.get("total_p")), (" " + when(bs.get("applied_at"), today)) if bs.get("applied_at") else ""))
            else:
                who.append("bank file: %s" % str(bs.get("state") or "not known").replace("_", " "))
        except Exception:                                              # noqa: BLE001
            pass
        rows = []
        for k, ctr, doc, diff in list(m.get("p2") or []) + list(m.get("p3") or []):
            rows.append([HEAD_WORDS.get(k, str(k)), inr(ctr), inr(doc), inr(diff) if diff else "–"])
        if p1:
            rows.append(["Total", inr(p1.get("counter_p")), inr(p1.get("docterz_p")), inr(p1.get("diff_p")) if p1.get("diff_p") else "–"])
        out = [L(dot, " · %s · %s" % (dmy(D), word), b="Clinic %s" % (inr(amt) if amt is not None else "–"), who=" · ".join(who),
                 href="/finance/clinic/match", link="Morning match",
                 table=dict(head=["", "Counter", "Docterz", "Diff"], rows=rows) if rows else None, tlabel="by head and tender")]
        for f in flags:
            out.append(L("b" if f.get("owner") else "w", flag_word(f.get("code"), f.get("amount_p"))
                         + (" — reached you" if f.get("owner") else " — with the staff"), sub=True))
        try:                                                           # S846: his 'Not entering in Docterz' slips of the day
            import not_in_docterz as NID                             # noqa: PLC0415
            xo = NID.outside_for_day(con, D)
            if xo:
                out.append(L("n", "Slips outside Docterz (your answer): %d · %s — they explain the counter's extra over Docterz"
                             % (len(xo), inr(sum(xo))), href=NID.PAGE_URL, link="Slips not in Docterz", sub=True))
        except Exception:                                              # noqa: BLE001 -- the line stands without it
            pass
        try:                                                           # S1732 (D1760): marked and received that day; open over 7 days
            import slip_balance                                     # noqa: PLC0415
            out += [L("n", t, href=slip_balance.DESK, link="Slip desk", sub=True) for t in slip_balance.day_lines(con, D)]
        except Exception:                                              # noqa: BLE001 -- the line stands without it
            pass
        T.update(clinic=inr(amt) if amt is not None else "–", clinic_word="Clinic %s · %s" % (dmy(D)[4:], word), clinic_cls=dot)
        return out

    def sanj():
        rows = (SC.days(con, S, S, "medical") or {}).get("rows") or []
        r = rows[0] if rows else None
        k = DK._row(con, S)
        if not r:
            T.update(sanj="–", sanj_word="Sanjeevni %s · not filed" % dmy(S)[4:], sanj_cls="w")
            return L("w", " · %s · no day filed yet" % dmy(S), b="Sanjeevni –", href="/finance/approvals", link="approvals")
        st = STATUS_WORDS.get(r.get("status"), str(r.get("status") or ""))
        who = ["UPI %s" % inr(r.get("upi_p")), "cash %s" % inr(r.get("cash_p"))]
        hand = "cash not handed yet"
        dot = "g" if r.get("status") in ("approved", "locked") else "w"
        if k and k.get("handed_p") is not None:
            hand = "%s handed to %s (Kal ka hisaab by %s %s)" % (inr(k["handed_p"]), str(k.get("handed_to") or "").replace("dr_", "Dr ").title(),
                                                                k.get("created_by") or "?", when(k.get("created_at"), today))
            hand += " · received ✓" if k.get("received_at") else " · not yet marked received"
            if k.get("state") == "needs_owner":
                hand += " · his word and the data differ"
                dot = "b"
        who.append(hand)
        T.update(sanj=inr(r.get("sale_p")), sanj_word="Sanjeevni %s · %s" % (dmy(S)[4:], st.split(",")[0]), sanj_cls=dot)
        return L(dot, " sale · %s · %s" % (dmy(S), st), b="Sanjeevni %s" % inr(r.get("sale_p")), who=" · ".join(who),
                 href="/finance/approvals", link="approvals")

    def physio():
        p = CR.physio_row(con, D)
        if not p:
            return L("n", "Physiotherapy · %s · nothing entered" % dmy(D), href="/finance/physio", link="physiotherapy")
        tot = int(p["cash_p"] or 0) + int(p["upi_p"] or 0)
        who = "entered by %s %s" % (p["entered_by"], when(p["entered_at"], today))
        who += " · cash %s, UPI %s" % (inr(p["cash_p"]), inr(p["upi_p"]))
        if tot:
            who += " · received ✓" if p["received_at"] else " · not yet marked received"
        return L("g" if (p["received_at"] or not tot) else "w", " · %s" % dmy(D), b="Physiotherapy %s" % inr(tot), who=who,
                 href="/finance/physio", link="physiotherapy")

    def month():
        ym = today[:7]
        c = con.execute("SELECT COALESCE(SUM(total_amount_p),0), COUNT(*) FROM clinic_day_revenue WHERE substr(business_date,1,7)=?",
                        (ym,)).fetchone()
        srows = (SC.days(con, ym + "-01", today, "medical") or {}).get("rows") or []
        s = sum(int(r.get("sale_p") or 0) for r in srows)
        ph = con.execute("SELECT COALESCE(SUM(cash_p+upi_p),0) FROM clinic_physio_day WHERE substr(business_date,1,7)=?", (ym,)).fetchone()[0]
        return L("n", "%s so far: clinic %s (%d days) · Sanjeevni %s (%d days) · physiotherapy %s"
                 % (MON[int(ym[5:7]) - 1], inr(c[0]), int(c[1]), inr(s), len(srows), inr(ph)),
                 href="/finance/clinic/day", link="Docterz Revenue")

    def shelf():
        out = []
        road = PK.statement_road(con)
        out.append(L({"ok": "g", "info": "n"}.get(road.get("state"), "w"), str(road.get("text") or "The statement road was not read."),
                     href="/finance/packs", link="packs"))
        first = dt.date.fromisoformat(today[:8] + "01")
        pm = (first - dt.timedelta(days=1)).isoformat()[:7]
        cells = PK.cells(con, pm)
        on = sum(1 for c in cells if c.get("state") != "empty")
        out.append(L("g" if on == len(cells) else "w", "%s statements: %d of %d on the shelf" % (MON[int(pm[5:7]) - 1], on, len(cells)),
                     href="/finance/packs", link="packs", sub=True))
        return out

    piece(lines, "The clinic's day", clinic)

    def corrections():                                                 # S636 (D776): his line -- counts only, no patient
        import day_check as DC                                         # noqa: PLC0415
        out = []
        for i in range(7):
            day = (dt.date.fromisoformat(D) - dt.timedelta(days=i)).isoformat()
            chk = DC.check_day(con, day)
            if i and (chk.get("state") != "checked" or DC.is_clean(chk)):
                continue                                               # an earlier day shows only while it has lines
            dot = "g" if DC.is_clean(chk) else ("w" if chk.get("state") == "checked" else "n")
            out.append(L(dot, DC.summary_en(chk), href="/finance/clinic/check/%s" % day, link="corrections", sub=bool(i)))
        return out

    piece(lines, "The day's corrections", corrections)
    piece(lines, "Sanjeevni's day", sanj)
    piece(lines, "The physiotherapy day", physio)
    piece(lines, "The month so far", month)
    piece(lines, "The statement shelf", shelf)
    fl = state["flags"]
    return dict(ok=True, name="Money", chip=("%d flag%s" % (fl, "" if fl == 1 else "s")) if fl else T.get("clinic_word", "").split(" · ")[-1] or "read",
                cls="b" if state["bad"] else ("w" if fl else "g"), word="clinic %s · Sanjeevni %s" % (dmy(D)[4:], dmy(S)[4:]), lines=lines)


def sec_money(con, cx):
    """Clinic day: the money's own reading, dressed as his FINAL of K2b (was S1272 (4))."""
    mv = list(cx.get("s1272_moved") or [])                 # Today's work gave these up: they are never lost, whatever fails below
    try:
        r = _money_own(con, cx)
    except Exception as e:                               # noqa: BLE001
        s1272_say("money (its own reading)", e)
        return dict(ok=False, name="Clinic day", chip="not read", cls="b" if any(l.get("dot") == "b" for l in mv) else "n", word="",
                    open=True, lines=[unread("The clinic's day", e)] + mv, why="%s: %s" % (type(e).__name__, str(e)[:160]))
    try:
        return s1272_money(r, con, cx)
    except Exception as e:                               # noqa: BLE001
        s1272_say("money", e)
        return dict(r, lines=list(r.get("lines") or []) + mv)


def _work_people_map(lines, cx):
    """1.0's reading of the map by person -- the fallback when the staff's list engine cannot be used."""
    duties = cx.get("duties")
    late_n = open_n = 0
    if duties:
        people, shared = duties["people"], duties["shared"]
        sharers = {}
        for a, b in shared.items():
            sharers.setdefault(b, []).append(a)
        punch = cx.get("punch") or {}
        for p in [k for k in people if k != "manoj"]:
            mine = [d for d in duties["duties"] if d["person"] == p]
            if not mine:
                continue
            due = [d for d in mine if d["n"] > 0]
            late = [d for d in due if d["late"]]
            late_n += len(late)
            open_n += len(due)
            name = str(people.get(p) or p)
            extra = [str(people.get(s) or s) for s in sharers.get(p, [])]
            pv = [("%s %s" % (str(people.get(x) or x), punch[x])) for x in [p] + sharers.get(p, []) if x in punch]
            who = ("%d open, %d late" % (len(due), len(late))) if due else "nothing open"
            who += " · %d dut%s watched" % (len(mine), "y" if len(mine) == 1 else "ies")
            if pv:
                who = " · ".join(pv) + " · " + who
            lines.append(L("b" if late else ("w" if due else "g"), (" (with %s)" % ", ".join(extra)) if extra else "", b=name, who=who))
            due.sort(key=lambda d: (0 if d["late"] else 1, -(d["days"] or 0)))
            for d in due:
                lines.append(duty_line(d))
            errs = [d for d in mine if d["err"]]
            if errs:
                lines.append(L("n", "%d of %s's duties could not be checked just now." % (len(errs), name), sub=True,
                               why="; ".join("%s: %s" % (d["id"], d["err"]) for d in errs)[:400]))
    else:
        lines.append(L("n", "The duty map could not be read just now, so the list by person is not shown.", why=cx.get("duties_err") or "no map"))
    return late_n, open_n


def list_blocks(aaj):
    """[(queues, [member logins])] -- one block per LIST: the logins that see exactly the same queues share a block (the
    desk's two people), and a login that sees only part of another's list (the desk's shared login) has no block of its own."""
    names, works = aaj["names"], aaj["works"]
    persons = []
    for i in aaj["items"]:
        if i["person"] and i["person"] != "manoj" and i["person"] not in persons:
            persons.append(i["person"])
    logins = list(dict.fromkeys(persons + [lg for lg in list(names) + list(works) if lg != "manoj"]))
    sets = {lg: tuple(works.get(lg) or [lg]) for lg in logins}
    blocks = []
    for lg in logins:
        qs = sets[lg]
        if not any(q in persons for q in qs) or any(set(qs) < set(o) for o in sets.values()):
            continue
        for b in blocks:
            if set(b[0]) == set(qs):
                b[1].append(lg)
                break
        else:
            blocks.append((qs, [lg]))
    blocks.sort(key=lambda b: min(persons.index(q) for q in b[0] if q in persons))
    return blocks


def _work_people_aaj(lines, cx, aaj):
    """1.1: list by list, exactly what the staff's own lists hold -- the open lines in the owner's English, what waits to
    be tapped, and what was tapped, by whom and when. The head line opens that list as its people see it."""
    names, punch = aaj["names"], (cx.get("punch") or {})
    late_n = open_n = 0
    for qs, members in list_blocks(aaj):
        mine = [i for i in aaj["items"] if i["person"] in qs and i["kind"] in ("sql", "tick") and not i.get("fact")]
        if not mine:
            continue
        sql = [i for i in mine if i["kind"] == "sql" and not i["err"]]
        due = sorted([i for i in sql if i["n"] > 0 and not i.get("soft")], key=lambda i: (0 if i["late"] else 1, -(i["days"] or 0)))
        soft = [i for i in sql if i["n"] > 0 and i.get("soft")]
        ticks = [i for i in mine if i["kind"] == "tick" and i.get("live")] if aaj.get("on") else []     # no tap exists until the lists are on
        topen, tdone = [i for i in ticks if not i.get("done")], [i for i in ticks if i.get("done")]
        late = [i for i in due if i["late"]] + [i for i in topen if i["late"]]
        late_n += len(late)
        open_n += len(due) + len(topen)
        head = " / ".join(str(names.get(w, w)) for w in members)
        extra = [str(names.get(q, q)) for q in qs if q not in members]
        pv = [("%s %s" % (str(names.get(w, w)), punch[w])) for w in members if w in punch]
        who = ("%d open, %d late" % (len(due) + len(topen), len(late))) if (due or topen) else "nothing open"
        who += " · %d line%s watched" % (len(mine), "" if len(mine) == 1 else "s")
        if pv:
            who = " · ".join(pv) + " · " + who
        lines.append(L("b" if late else ("w" if (due or topen) else "g"), (" (with the %s desk's lines)" % ", ".join(extra)) if extra else "",
                       b=head, who=who, href="/finance/aaj?as=%s" % members[0], link="%s's list" % str(names.get(members[0], members[0]))))
        for i in due:
            lines.append(L("b" if i["late"] else "w", i["en"], href=i["door"], link=i["tile"] or "open", sub=True))
        for i in soft:
            lines.append(L("n", i["en"], href=i["door"], link=i["tile"] or "open", sub=True))
        for i in topen:
            lines.append(L("b" if i["late"] else "w", "To be tapped: %s" % i["en"], sub=True))
        for i in tdone:
            lines.append(L("g", "Tapped done: %s — %s %s" % (i["en"], i["done"].get("by_name") or i["done"].get("by") or "?",
                                                             when(i["done"].get("at"), cx["today"])), sub=True))
        hidden = sum(max(0, int(i["n_all"]) - int(i["n"])) for i in sql)
        if hidden:                                                     # what the floor keeps off this list is said, never silent
            lines.append(L("n", "%d older item%s %s kept off this list (nothing before %s, or before a duty's own first day)."
                           % (hidden, "" if hidden == 1 else "s", "is" if hidden == 1 else "are", dm(aaj.get("floor"))), sub=True,
                           why="; ".join("%s: %d of %d" % (i["id"], i["n"], i["n_all"]) for i in sql if i["n_all"] > i["n"])[:300]))
        errs = [i for i in mine if i["kind"] == "sql" and i["err"]]
        if errs:
            lines.append(L("n", "%d of %s's lines could not be checked just now." % (len(errs), head), sub=True,
                           why="; ".join("%s: %s" % (i["id"], i["err"]) for i in errs)[:400]))
    return late_n, open_n


def read_panel(K, copy, now):
    """S512 (F-779): every person on his panel, their list as they see it (person_list in the owner's view) and their tasks."""
    rd = K.Reader(copy, now)
    try:
        out = []
        for key, doc in rd.people.items():
            if key == "manoj":
                continue
            lst = K.person_list(rd, doc, True)
            en = {ln["id"]: (ln.get("en") or ln.get("hi") or ln["id"]) for ln in doc["lines"]}
            rows = [dict(r, en=en.get(r["id"], r.get("text") or r["id"])) for sec in lst["sections"].values() for r in sec]
            out.append(dict(key=key, name=doc.get("name") or key, on=bool(doc.get("on")), list_on=bool(rd.on), rows=rows,
                            unread=lst.get("unread", 0), tasks=K.tasks_of_person(rd, key),
                            as_login=((K.SEED.VIEW_AS.get(key) if getattr(K, "SEED", None) is not None else None) or key)))
        return out
    finally:
        rd.close()


def _work_people_panel(lines, cx):
    """S512 (F-779): list by list, as his panel cuts them -- the open lines in his English, what waits to be tapped, what
    was tapped and by whom, the green 'done' rows, and each person's tasks with their answers."""
    open_n, today = 0, cx["today"]
    for p in cx["panel"]:
        if not p["on"] or not p["list_on"]:
            lines.append(L("n", "%s: the list is switched off" % p["name"], href="/finance/aaj?as=%s" % p["as_login"], link="the list"))
            continue
        job = [r for r in p["rows"] if r["kind"] == "job"]
        topen = [r for r in p["rows"] if r["kind"] == "tick" and not r.get("done") and not r.get("later")]
        tdone = [r for r in p["rows"] if r["kind"] == "tick" and r.get("done")]
        green = [r for r in p["rows"] if r["kind"] == "done"]
        fetch = [r for r in p["rows"] if r["kind"] == "fetch"]
        tasks = p["tasks"]
        t_open = [t for t in tasks if t["state"] == "open"]
        t_ans = [t for t in tasks if t["state"] in ("done", "cant")]
        n = len(job) + len(topen) + len(t_open)
        open_n += n
        lines.append(L("w" if n else "g", "", b=p["name"], who=("%d open" % n if n else "nothing open") + (" · %d task%s answered" % (len(t_ans), "" if len(t_ans) == 1 else "s") if t_ans else ""),
                       href="/finance/aaj?as=%s" % p["as_login"], link="%s's list" % p["name"]))
        for r in job:
            lines.append(L("w", r["en"], href=r.get("door"), link=r.get("tile") or "open", sub=True))
        for r in topen:
            lines.append(L("w", "To be tapped: %s" % r["en"], sub=True))
        for r in fetch:
            lines.append(L("n", "Shown only when something waits behind its page: %s" % r["en"], sub=True))
        for r in tdone:
            d = r["done"]
            lines.append(L("g", "Tapped done: %s — %s %s" % (r["en"], d.get("by_name") or d.get("by") or "?", when(d.get("at"), today)), sub=True))
        for r in green:
            lines.append(L("g", "Done: %s" % r["en"], sub=True))
        for t in t_open:
            lines.append(L("w", "Task: %s — given by %s %s" % (t["text"], t.get("by_name") or t.get("by_whom"), when(t.get("at"), today)), sub=True))
        for t in t_ans:
            last = (t.get("notes") or [{}])[-1]
            lines.append(L("g" if t["state"] == "done" else "b", "Task %s: %s — %s %s%s" % (
                "done" if t["state"] == "done" else "could not be done", t["text"], last.get("by_name") or t.get("state_by") or "?",
                when(t.get("state_at"), today), (": " + last["note"]) if last.get("note") else ""), href="/finance/tasks?s=jobs", link="see it", sub=True))
        if p.get("unread"):
            lines.append(L("n", "%d of %s's lines could not be read just now." % (p["unread"], p["name"]), sub=True))
    return 0, open_n


FUT_DIR = os.path.join(os.path.dirname(FIN), "followup_tracker")                       # S911: the server's tracker folder
FUT_RUNNER_LOG = os.path.join(FUT_DIR, "logs", "runner.log")
FUT_OFF = os.path.join(FUT_DIR, "OFF")                                                  # present = the PC makes the list


CALL_RULES_STORE = os.environ.get("CALL_RULES_STORE") or os.path.join(os.path.dirname(FIN), "portal", "call_rules.db")      # S1451
CALL_LIST_OFF = os.environ.get("CALL_LIST_OFF") or os.path.join(os.path.dirname(FIN), "portal", "_off", "S1448_CALL_LIST")


def _s1451_call_list_line(today=None):
    """S1451: the call list as the Call Console shows it since S1448 -- its own counts, read only. None (the old line stands) when they are not there or the old
    list is switched back on."""
    if os.path.exists(CALL_LIST_OFF) or not os.path.exists(CALL_RULES_STORE):
        return None
    try:
        c = sqlite3.connect("file:%s?mode=ro" % CALL_RULES_STORE, uri=True, timeout=2)
        try:
            v, at = c.execute("SELECT v, at FROM summary WHERE k=1").fetchone()
        finally:
            c.close()
        v, at = json.loads(v), dt.datetime.strptime(at, "%Y-%m-%d %H:%M")
        n, goal, called, reached, needs = (int(v[k]) for k in ("whole", "goal", "called", "reached", "needs"))
    except Exception:                                                # noqa: BLE001
        return None
    here = at.date() == (today or dt.date.today())
    t = "Call list: %d patient%s not back yet" % (n, "" if n == 1 else "s")
    if here:
        t += " -- called today %d of %d, reached %d" % (called, goal, reached)
        if needs:
            t += " -- %d need%s you" % (needs, "s" if needs == 1 else "")
    return L("n", t + " (read %s%s)" % ("" if here else at.strftime("%d-%b "), at.strftime("%H:%M")), href="/portal/console#followups", link="Call Console")


def _s911_call_cap_lines():
    """S911 (D1027): the newest 'CALL CAP' line of the server runner's log -- how many of the day's due calls fitted under the
    120-call cap, and how many wait for the next run. Read only; the cap itself stays. While the OFF file is present the PC
    makes the list, and the log is not read at all -- the line says so."""
    new = _s1451_call_list_line()                                    # S1451: the whole list from the server, when it is the one in use
    if new:
        return [new]
    if not os.path.isdir(FUT_DIR):
        return []
    if os.path.exists(FUT_OFF):
        return [L("n", "Call list: the clinic PC makes it until the switch; how many fit under the 120-call cap shows here from the "
                  "server's first run")]
    found, stamp, last_stamp = None, "", ""
    try:
        with open(FUT_RUNNER_LOG, "rb") as fh:
            fh.seek(0, 2)
            n = fh.tell()
            fh.seek(max(0, n - 65536))
            tail = fh.read().decode("utf-8", "replace")
        for ln in tail.splitlines():
            m = re.match(r"\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2})", ln)
            if m:
                last_stamp = m.group(1)
            m = re.search(r"CALL CAP: kept (\d+) of (\d+) due for a call -- (\d+) wait", ln)
            if m:
                found, stamp = (int(m.group(1)), int(m.group(2)), int(m.group(3))), last_stamp
    except OSError:
        pass
    if not found:
        return [L("n", "Call list: the server has not yet reported its 120-call cap count -- it shows here after its first evening run")]
    kept, due, wait = found
    at = ""
    if stamp:
        try:
            d = dt.datetime.strptime(stamp, "%Y-%m-%d %H:%M")
            at = " (the server's run of %s %s)" % (d.strftime("%d-%b"), d.strftime("%H:%M"))
        except ValueError:
            at = ""
    if wait <= 0:
        return [L("g", "Call list: all %d due calls are on the sheet%s" % (due, at))]
    return [L("n", "Call list: %d of %d due calls on the sheet -- %d wait for tomorrow (the 120-call cap)%s" % (kept, due, wait, at),
              href="/finance/console/patients", link="Patients", fig="%d of %d" % (kept, due))]


def sec_work(con, cx):
    today, D, S, T = cx["today"], cx["clinic_day"], cx["sanj_day"], cx["tile"]
    lines = []

    def exports():
        out = []
        for kind, label in (("consultation", "Consultation report"), ("followup", "Follow-up log")):
            r = con.execute("SELECT rows, taken_at, drive_id FROM docterz_export WHERE kind=? AND business_date=? AND status='current' "
                            "ORDER BY id DESC LIMIT 1", (kind, cx["lwd"])).fetchone()
            if r and kind == "consultation" and int(r["rows"] or 0) == 0:     # S868: a day he did not sit
                out.append(L("g", "No consultations on %s -- you were not sitting (%s)" % (
                    dmy(cx["lwd"]), "marked" if str(r["drive_id"] or "").startswith("offday:") else "the empty report reached the server %s"
                    % when(r["taken_at"], today))))
            elif r:
                road = {"reception": "straight from the reception PC", "manojz": "straight from your PC"}.get(str(r["drive_id"] or "").split(":")[0], "through Drive")
                out.append(L("g", "Docterz %s of %s reached the server %s (%d rows, %s)" % (label, dmy(cx["lwd"]), when(r["taken_at"], today),
                                                                                         int(r["rows"] or 0), road)))
            else:
                out.append(L("b", "Docterz %s of %s has NOT reached the server" % (label, dmy(cx["lwd"])), who="reception exports it; "
                             "the Callback Tracker, the follow-up tracker and the revenue sheet wait on it", href="/finance/clinic/day",
                             link="Docterz Revenue"))
        if os.path.exists(os.path.join(FIN, "off_days.py")):         # S868: one line that opens the not-sitting days
            out.append(L("n", "Not sitting today, or on a day ahead? Mark it -- nothing then asks for that day's consultation report",
                         href="/finance/console/off-days", link="Days not sitting"))
        if os.path.exists(os.path.join(FIN, "docterz_door.py")):     # S897: one line that opens the Docterz reports door
            out.append(L("n", "Any Docterz CSV -- a long-period report, a clinical data report, a patient list -- goes in at one door",
                         href="/finance/console/docterz-reports", link="Docterz reports"))
        try:                                                          # S911: the 120-call cap's count (D1027), read only
            out.extend(_s911_call_cap_lines())
        except Exception:
            pass
        return out

    def entries():
        out = []
        reg = con.execute("SELECT entered_by, entered_at FROM clinic_register_day WHERE business_date=?", (D,)).fetchone()
        out.append(L("g", "Docterz daily collection of %s entered by %s %s" % (dmy(D), reg["entered_by"], when(reg["entered_at"], today)))
                   if reg else L("b", "Docterz daily collection of %s is NOT entered" % dmy(D), href="/finance/clinic/register",
                                 link="daily collection"))
        e = con.execute("SELECT status, entered_by, entered_at, approved_by, approved_at FROM day_entry WHERE unit='medical' AND business_date=?",
                        (S,)).fetchone()
        if e:
            t = "Sanjeevni day of %s filed by %s %s" % (dmy(S), "the system" if e["entered_by"] == "auto" else e["entered_by"],
                                                         when(e["entered_at"], today))
            t += (" · approved by %s %s" % (e["approved_by"], when(e["approved_at"], today))) if e["approved_by"] else " · not approved yet"
            out.append(L("g" if e["approved_by"] else "w", t))
        else:
            out.append(L("w", "Sanjeevni day of %s is not filed yet" % dmy(S), href="/finance/reports/aaj", link="Aaj ki reports"))
        k = con.execute("SELECT created_by, created_at, handed_p FROM darpan_kal_day WHERE unit='medical' AND business_date=?", (S,)).fetchone()
        out.append(L("g", "Darpan's Kal ka hisaab of %s entered by %s %s" % (dmy(S), k["created_by"], when(k["created_at"], today)))
                   if k and k["handed_p"] is not None else L("w", "Darpan's Kal ka hisaab of %s is not entered yet" % dmy(S),
                                                              href="/finance/darpan/kal", link="Kal ka hisaab"))
        return out

    def marg():
        rows = con.execute("SELECT type, verdict, COUNT(*), MAX(received_at) FROM mi_file WHERE substr(received_at,1,10)=? "
                           "GROUP BY type, verdict ORDER BY 4", (today,)).fetchall()
        if not rows:
            return L("n", "No Marg report has reached the server today", href="/finance/reports/aaj", link="Aaj ki reports")
        good = ["%s %s" % (str(r[0] or "unnamed").replace("_", " ").lower(), hm(r[3])) for r in rows if r[1] == "VERIFIED"]
        bad = sum(int(r[2]) for r in rows if r[1] != "VERIFIED")
        return L("w" if bad else "g", "Marg reports today: " + (", ".join(good) if good else "none accepted")
                 + ((" · %d refused" % bad) if bad else ""), href="/finance/reports/aaj", link="Aaj ki reports")

    def petty():
        r = con.execute("SELECT by_whom, entry_date, at FROM petty_entry WHERE void_at='' ORDER BY at DESC LIMIT 1").fetchone()
        wait = con.execute("SELECT COUNT(*) FROM petty_entry WHERE void_at='' AND confirm_at='' AND kind IN ('receive','loan_out')").fetchone()[0]
        if not r:
            return L("n", "Petty book: no entry yet", href="/finance/petty", link="petty book")
        gap = days_since(r["at"][:10])                   # S1428: an entry may now be for an earlier day
        t = "Petty book: last entry by %s, %s" % (r["by_whom"], when(r["at"], today))
        if wait:
            t += " · %d waiting for a confirmation" % wait
        return L("g" if (gap is not None and gap <= 1) else "w", t, href="/finance/petty", link="petty book")

    piece(lines, "The Docterz exports", exports)
    piece(lines, "The day's entries", entries)
    piece(lines, "The Marg reports", marg)
    piece(lines, "The petty book", petty)
    lines.append(L("n", "Staff register: reading…", href="/register/review", link="Staff Register", fill="reg"))
    not_done = sum(1 for x in lines if x.get("dot") == "b")

    aaj = cx.get("aaj")
    lines.append(L("n", "Staff lists: reading…", fill="aaj"))
    late_n, open_n = (_work_people_panel(lines, cx) if cx.get("panel") else                      # S512 (F-779)
                      _work_people_aaj(lines, cx, aaj) if aaj else _work_people_map(lines, cx))
    T.update(work_late=late_n, work_open=open_n, work_not_done=not_done)
    bad = late_n + not_done
    r = dict(ok=True, name="Today's work", chip=("%d late" % bad) if bad else "up to date",
             cls="b" if not_done else ("w" if late_n else "g"), word="who did what, when · %d open" % open_n, lines=lines)
    try:                                                             # was S1272 (4): its Docterz lines go to Clinic day
        keep, mv = [], []
        for l in r.get("lines") or []:
            (mv if (not l.get("sub") and S1272_MOVE.match(str(l.get("text") or ""))) else keep).append(l)
        cx["s1272_moved"] = mv
        chip, cls = r.get("chip"), r.get("cls")
        m = _re1272.match(r"(\d+) late$", str(chip or ""))
        red = sum(1 for l in mv if l.get("dot") == "b")
        if m and red:
            left = max(int(m.group(1)) - red, 0)
            chip = ("%d late" % left) if left else "up to date"
            if not any(l.get("dot") == "b" for l in keep):
                cls = "w" if left else "g"
        r = dict(r, lines=s1272_named(keep), name="Today's entries & staff lists", chip=chip, cls=cls, open=False)
    except Exception as e:                                           # noqa: BLE001
        s1272_say("work", e)
    try:                                                             # was S1361: morning entries filled late, by name
        import morning_entry as ME                                   # noqa: PLC0415
        add = []
        for name, n, d0, d1, f, h0, h1 in ME.filled_late(con, cx["today"]):
            days = dmy(d0) if d0 == d1 else "%s to %s" % (dmy(d0), dmy(d1))
            add.append(L("w", "Morning entries filled late: %s answered %d old line%s (%s) as 'nothing happened'" % (name, n, "" if n == 1 else "s", days),
                         who="all on %s, %s" % (dmy(f), h0 if h0 == h1 else "%s to %s" % (h0, h1)), href="/finance/subah/strip", link="Morning entries"))
        return dict(r, lines=list(r.get("lines") or []) + add) if add else r
    except Exception as e:                                           # noqa: BLE001 -- the section as it was
        print("S1361 filled late: %r" % (e,), file=sys.stderr)
        return r


def _s792_clock_line(today):
    """S792 (the owner, 11-Nov-2026 12:10 IST): an amber line while today's punches carry the server's time because the
    attendance machine's clock was off (punches.csv's last column 'machine_time', written by the listener). None when
    there are none, or anything fails."""
    try:
        import csv as _csv                                             # noqa: PLC0415
        import att_core                                                # noqa: PLC0415
        n, worst = 0, 0
        with open(att_core.cfg.PUNCH_CSV, newline="", encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                mt, d = (r.get("machine_time") or "").strip(), (r.get("datetime") or "").strip()
                if not mt or mt == d or not d.startswith(today[:10]):
                    continue
                n += 1
                worst = max(worst, abs((dt.datetime.strptime(d[:19], "%Y-%m-%d %H:%M:%S")
                                        - dt.datetime.strptime(mt[:19], "%Y-%m-%d %H:%M:%S")).total_seconds()) / 60)
    except Exception:                                                  # noqa: BLE001 -- the section stands without it
        return None
    if not n:
        return None
    off = ("%d h %d min" % (worst // 60, worst % 60)) if worst >= 60 else ("%d min" % worst)
    return L("w", "The attendance machine's clock is wrong (up to %s off today) -- %d punch%s show%s the server's true time instead. "
             "Its clock needs setting and its backup battery checking (BL Computers)." % (off, n, "" if n == 1 else "es", "s" if n == 1 else ""))


def sec_att(con, cx):
    att, today = cx.get("att"), cx["today"]
    T = cx["tile"]
    lines = []
    if not att:
        lines.append(L("n", "Today's punches could not be read just now.", why=cx.get("att_err") or "not read"))
        chip, cls, word = "not read", "n", ""
    else:
        day, usual = att["day"], att["usual"]
        nowm = cx["now"].hour * 60 + cx["now"].minute
        late = [r for r in day["present"] if r.get("late")]
        due_absent, later = [], []
        for r in day["absent"]:
            u = usual.get(r["uid"])
            (due_absent if (u is None or nowm > u[0] + 30) else later).append((r, u))
        T.update(att_in=day["present_count"], att_total=day["total"], att_late=len(late), att_absent=len(due_absent))
        if late:
            lines.append(L("w", "Late: " + ", ".join(("%s %s (%d min)" % (r["name"], r["first"].strftime("%H:%M"), r["late_min"])) if r.get("late_min")
                                                     else ("%s %s" % (r["name"], r["first"].strftime("%H:%M"))) for r in late)))
        if due_absent:
            lines.append(L("b", "No punch: " + ", ".join("%s%s" % (r["name"], (" (usual %s)" % u[1]) if u else "") for r, u in due_absent),
                           who="a leave marked in the staff register is not read here yet"))
        if later:
            lines.append(L("n", "Not due yet: " + ", ".join("%s (usual %s)" % (r["name"], u[1]) for r, u in later)))
        rows = [[r["name"], r["first"].strftime("%H:%M"), r["last"].strftime("%H:%M") if r["n"] >= 2 else "–",
                 ("%d min late" % r["late_min"]) if r.get("late") else ""] for r in day["present"]]
        lines.append(L("g", "In today: %d of %d" % (day["present_count"], day["total"]),
                       table=dict(head=["Name", "First", "Last", ""], rows=rows) if rows else None, tlabel="see who and when",
                       href="https://attendance.dr-manoj.in", link="attendance"))
        ck = _s792_clock_line(today)                                   # S792: the attendance machine's clock
        if ck:
            lines.insert(0, ck)
        chip = "%d of %d in" % (day["present_count"], day["total"])
        cls = "b" if due_absent else ("w" if late else "g")
        word = " · ".join(x for x in (("%d late" % len(late)) if late else "", ("%d no punch" % len(due_absent)) if due_absent else "") if x)
    lines.append(L("n", "Staff register: reading…", href="/register/review", link="Staff Register", fill="reg"))

    def lock():
        first = dt.date.fromisoformat(today[:8] + "01")
        pm = (first - dt.timedelta(days=1)).isoformat()[:7]
        rc = sqlite3.connect("file:%s?mode=ro" % REGISTER_DB, uri=True, timeout=5)
        try:
            r = rc.execute("SELECT status, locked_by, locked_ts FROM locked_run WHERE ym=?", (pm,)).fetchone()
        finally:
            rc.close()
        mon = MON[int(pm[5:7]) - 1]
        if r and r[0] == "locked":
            return L("g", "%s salary month: locked by %s %s" % (mon, r[1], when(r[2], today)), href="/register/salary?ym=%s" % pm, link="the month")
        return L("w", "%s salary month: not locked yet" % mon, href="/register/salary?ym=%s" % pm, link="the month")

    piece(lines, "The salary month's lock", lock)

    def attcorr():                     # S650 (D786, 25-Oct-2026): the month-end attendance corrections, read-only
        first = dt.date.fromisoformat(today[:8] + "01")
        pm = (first - dt.timedelta(days=1)).isoformat()[:7]
        rc = sqlite3.connect("file:%s?mode=ro" % REGISTER_DB, uri=True, timeout=5)
        try:
            if not rc.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='attcorr_month'").fetchone():
                return None
            m = rc.execute("SELECT entered_by, entered_ts, checked_by, checked_ts, approved_by, approved_ts "
                           "FROM attcorr_month WHERE ym=?", (pm,)).fetchone()
            pend = rc.execute("SELECT COUNT(*) FROM attcorr_day WHERE ym=? AND COALESCE(mark,'') <> "
                              "COALESCE(applied_mark,'')", (pm,)).fetchone()[0]
        finally:
            rc.close()
        if not m or not m[1]:
            return None                # nothing before reception saves (the mock-up)
        mon = dt.date(int(pm[:4]), int(pm[5:7]), 1).strftime("%B")
        href = "/register/attcorr?ym=%s" % pm
        if m[5] and not pend:
            return L("g", "Attendance correction: %s approved by %s %s" % (mon, m[4], when(m[5], today)),
                     href=href, link="the month")
        who = (("checked by %s %s" % (m[2], when(m[3], today))) if m[3]
               else ("entered by %s %s; Shavez has not checked yet" % (m[0], when(m[1], today))))
        return L("w", "Attendance correction: %s ready \u2014 approve & save" % mon, who=who, href=href, link="approve")

    piece(lines, "Attendance correction", attcorr)
    return dict(ok=True, name="Attendance", chip=chip, cls=cls, word=word, lines=lines)


def _sanj_own(con, cx):
    ny = cx.get("needs_you")
    lines = []
    if not ny:                                                         # S697: the list unread is one grey line; his pages still follow it
        lines.append(L("n", "The approvals page's list could not be read just now.", href="/finance/approvals", link="approvals", why=cx.get("needs_you_err") or "not read"))
        more, due = _sanj_pages(con, cx)
        lines.extend(more)
        return dict(ok=True, name="Sanjeevni", chip=("%d report%s due" % (due, "" if due == 1 else "s")) if due else "not read", cls="w" if due else "n",
                    word="the approvals list not read", lines=lines)
    rows = ny.get("lines") or []
    for x in rows:
        dot = {"bad": "b", "warn": "w", "info": "n", "ok": "g"}.get(x.get("cls"), "n")
        if s1437_moved(x, cx):                                         # S1437: said under The month
            continue
        lines.append(dict(L(dot, str(x.get("text") or ""), href=x.get("href") or TARGET_DOOR.get(x.get("target"), "/finance/approvals"), link="open"),
                          tg=str(x.get("target") or ""), own=str(x.get("href") or "")))     # S1437: the line's own page first
    n = ny["n_items"] if isinstance(ny.get("n_items"), int) else sum(1 for x in rows if x.get("cls") in ("bad", "warn"))   # S761 (F-1199)
    if not rows:
        lines.append(L("g", "Nothing open on the approvals page."))
    if cx.get("darpan_err"):
        lines.append(L("n", "Darpan's own card could not be read here; the Kal ka hisaab page has it.",
                       href="/finance/darpan/kal", link="Kal ka hisaab", why=cx["darpan_err"]))
    cx["tile"]["sanj_open"] = n
    # S697: his daily and periodic Sanjeevni pages, each with its own figure, then ONE Marg-reports line (links only)
    more, due = _sanj_pages(con, cx)
    lines.extend(more)
    chip = ("%d open" % n) if n else "clear"
    if due:
        chip = (chip + " · " if n else "") + "%d report%s due" % (due, "" if due == 1 else "s")
    cls = "b" if any(x.get("cls") == "bad" for x in rows) else ("w" if (n or due) else "g")
    return dict(ok=True, name="Sanjeevni", chip=chip, cls=cls,
                word="%d line%s" % (len(rows), "" if len(rows) == 1 else "s"), lines=lines)


def sec_sanj(con, cx):
    """Sanjeevni: the approvals list and his pages, then what each kit laid on them."""
    r = _sanj_own(con, cx)
    try:                                                 # was S1076: one number per line
        r = s1076_dress(r, (cx.get("tile") or {}).get("sanj_open"))
    except Exception as e:                               # noqa: BLE001
        print("S1076 sanj dress failed: %r" % (e,), file=sys.stderr)
    try:                                                 # was S1272 (6): to act first, the rest folded
        r = s1272_sanj(r, cx, con)
    except Exception as e:                               # noqa: BLE001
        s1272_say("sanj", e)
    return r


def _sanj_pages(con, cx):
    """S697: the owner's Sanjeevni pages as lines with their own figures -- each figure the page's own reader on the copy; a page
    that cannot be read is one grey line. Returns (lines, reports_due). Daily first, then the when-a-number-shows pages, then
    the Marg reports. Nothing is written; the pages are unchanged (links only, the Sanjeevni chat's word)."""
    lines, due = [], 0
    now, today = cx["now"], cx["now"].date()

    def phone():                                                       # the purchase-orders page (?old=1): the reception phone and the orders
        import supplier_msg as SM                                      # noqa: PLC0415
        import porders as PO                                           # noqa: PLC0415
        f = SM.s454_card_facts(con)
        parts, amber = [], False
        if f.get("last_ask"):
            try:
                age = int((now - dt.datetime.fromisoformat(str(f["last_ask"])[:19])).total_seconds() // 60)
            except ValueError:
                age = None
            if age is None:
                parts.append("phone last asked %s" % str(f["last_ask"])[:16])
            elif age < 0:
                parts.append("phone asked the server just now")
            else:
                parts.append("phone asked the server %s ago" % (("%d min" % age) if age < 120 else ("%d h" % (age // 60))))
                amber = amber or age > 30
            if f.get("code") and str(f["code"]) != "200":
                parts.append("answered %s (wrong key)" % f["code"]); amber = True
        else:
            parts.append("phone has never asked the server"); amber = True
        ow, pw = int(f.get("orders_wait") or 0), int(f.get("pay_wait") or 0)
        parts.append("%d order message%s and %d payment message%s waiting for the phone" % (ow, "" if ow == 1 else "s", pw, "" if pw == 1 else "s"))
        amber = amber or bool(ow or pw)
        sh = PO.shortage_summary(con)
        ns = int(sh.get("n") or 0) if sh.get("ok") else 0
        if sh.get("ok"):
            parts.append("%d orthotic item%s short" % (ns, "" if ns == 1 else "s") + ("" if not ns else (" · an order is out" if sh.get("sent") else " · order not sent")))
        else:
            parts.append("orthotic shortages not read")
        amber = amber or bool(ns)
        return L("w" if amber else "g", "Purchase orders · " + " · ".join(parts), href=SANJ_PAGES["porders"], link="purchase orders", fig=ow + pw + ns)
    piece(lines, "The purchase-orders page", phone)

    def review():                                                      # the Review & Approve page's own tile: open exceptions by kind, days awaiting
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='recon_exception'").fetchone():
            raise RuntimeError("no recon_exception table")
        kinds = con.execute("SELECT kind, COUNT(*) FROM recon_exception WHERE unit='medical' AND status='open' GROUP BY kind ORDER BY 2 DESC").fetchall()
        n = sum(int(k[1]) for k in kinds)
        aw = con.execute("SELECT COUNT(*) FROM day_entry WHERE unit='medical' AND status='submitted'").fetchone()[0]
        words = ", ".join("%s %d" % (str(k[0] or "").replace("_", " "), k[1]) for k in kinds[:4])
        t = "Review queue · %s" % (("%d exception%s open (%s)" % (n, "" if n == 1 else "s", words)) if n else "no exception open")
        if aw:
            t += " · %d day%s awaiting approval" % (aw, "" if aw == 1 else "s")
        return L("w" if (n or aw) else "g", t, href=SANJ_PAGES["review"], link="review queue", fig=n + aw)
    piece(lines, "The review queue", review)

    def expiry():                                                      # the expiry watch's own count (the home box's rule, S657)
        import expiry_watch as EW                                      # noqa: PLC0415
        run_, sec = EW.newest(con)
        nxt = EW.ym_add(today.strftime("%Y-%m"), 1)
        on = "1-%s" % EW.MON[int(nxt[5:7])]
        if not run_:
            return L("n", "Expiry watch · no Batch Stock list yet", href=SANJ_PAGES["expiry"], link="expiry watch", fig=0)
        sec = EW.now_view(sec, today)
        ex = [x for x in sec.get("expired", []) if (x.get("units") or 0) > 0]
        soon = [x for x in sec.get("near", []) if x.get("expiry") and x["expiry"] <= nxt]
        n = len(ex) + len(soon)
        return L("w" if n else "g", "Expiry watch · %d expired · %d stop%s selling on %s · list of %s" % (len(ex), len(soon), "s" if len(soon) == 1 else "", on, str(run_.get("at") or "")[:10]),
                 href=SANJ_PAGES["expiry"], link="expiry watch", fig=n)
    piece(lines, "The expiry watch", expiry)

    def mwatch():                                                      # S811 (the Sanjeevni chat): the Marg watch's own count -- its page's reader
        import marg_billwatch as MB                                    # noqa: PLC0415
        B = MB.build(con, paper=True)
        op = [f for f in B["findings"] if f["status"] == "open"]
        new = sum(1 for f in op if not f["before"])
        if not op:
            return L("g", "Marg watch · no changed bill to look at", href=SANJ_PAGES["mwatch"], link="Marg watch", fig=0)
        return L("w", "Marg watch · %d changed bill%s to look at%s" % (len(op), "" if len(op) == 1 else "s", (" · %d new" % new) if new else ""),
                 href=SANJ_PAGES["mwatch"], link="Marg watch", fig=len(op))
    piece(lines, "The Marg watch", mwatch)

    def stock():                                                       # the stock check's open differences (stock_diff, as its /api/open counts them)
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='stock_diff'").fetchone():
            raise RuntimeError("no stock_diff table")
        n = con.execute("SELECT COUNT(*) FROM stock_diff WHERE status='open'").fetchone()[0]
        return L("w" if n else "g", "Stock check · %s" % (("%d difference%s open" % (n, "" if n == 1 else "s")) if n else "no difference open"),
                 href=SANJ_PAGES["stock"], link="stock check", fig=n)
    piece(lines, "The stock check", stock)

    def corr():                                                        # Darpan's corrections page: CASH -> UPI bills of the running month not yet ticked
        for t in ("upi_match", "darpan_correction"):
            if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone():
                raise RuntimeError("no %s table" % t)
        n = con.execute("SELECT COUNT(*) FROM upi_match m LEFT JOIN darpan_correction c ON c.match_id=m.id WHERE m.unit='medical' AND m.status='cash' "
                        "AND substr(m.business_date,1,7)=? AND c.ticked_by IS NULL", (today.strftime("%Y-%m"),)).fetchone()[0]
        return L("w" if n else "g", "Corrections · %s" % (("%d Marg correction%s for Darpan not ticked this month" % (n, "" if n == 1 else "s")) if n else "nothing open this month"),
                 href=SANJ_PAGES["corr"], link="corrections", fig=n)
    piece(lines, "The corrections page", corr)

    def reports():                                                     # ONE line: reports_tile.status -- today's pair, the monthly ones, his own lists
        import reports_tile as RT                                      # noqa: PLC0415
        st = cx["s1437_rt"] = RT.status(con, today, now)
        rows = [r for r in (st.get("rows") or []) if r.get("key") != "STOCK_EXPIRY"]      # retired 24-Oct (the Sanjeevni chat): never listed
        words = {"ok": "arrived, certified", "arrived": "arrived, awaiting the check", "bad": "FAILED the check", "held": "held (reader stopped)",
                 "refused": "refused", "due": "due"}
        tab = []
        n_due = 0
        for r in rows:
            s = str(r.get("state") or "")
            if s in ("due", "bad", "refused", "held"):
                n_due += 1
            tab.append([str(r.get("label") or r.get("key") or ""), words.get(s, s), str(r.get("due_ddmm") or r.get("hint") or "")[:40]])
        for l in st.get("owner_lists") or []:
            od = bool(l.get("overdue"))
            n_due += 1 if od else 0
            tab.append([str(l.get("label") or ""), ("OVERDUE" if od else "fresh"), ("%s · every %s days" % (("last %s" % dmy(l["last"])) if l.get("last") else "never", l.get("limit")))[:40]])
        try:                                                           # the monthly Batch Stock (Amir's first visit): the expiry watch's newest list
            import expiry_watch as EW                                  # noqa: PLC0415
            run_, _sec = EW.newest(con)
            tab.append(["Batch Stock (monthly)", "on file" if run_ else "none yet", ("list of %s" % str(run_.get("at") or "")[:10]) if run_ else ""])
        except Exception:                                              # noqa: BLE001
            pass
        arrived = sum(1 for r in rows if str(r.get("state") or "") in ("ok", "arrived", "bad", "held"))     # the retired kind never counted
        total = len(rows)
        over = [l for l in (st.get("owner_lists") or []) if l.get("overdue")]
        text = "Marg reports · today %d of %d in" % (arrived, total)
        if st.get("bad"):
            text += " · %d failed the check" % int(st["bad"])
        if over:
            text += " · overdue: " + ", ".join(("%s %d days" % (l["label"], l["age_days"])) if l.get("age_days") is not None else ("%s never" % l["label"]) for l in over)
        dot = "b" if st.get("bad") else ("w" if n_due else "g")
        return L(dot, text, href=SANJ_PAGES["reports"], link="Aaj ki reports", fig=n_due, table=dict(head=["report", "state", "when"], rows=tab), tlabel="the seven kinds")
    piece(lines, "The Marg reports", reports)
    for ln in lines:
        if ln.get("link") == "Aaj ki reports":
            try:
                due = int(ln.get("fig") or 0)
            except ValueError:
                due = 0
    try:                                                      # was S1043: the bill-wise staff paper check, at the head
        import purchase_statement as _ps1043                  # noqa: PLC0415 -- beside this file
        st = _ps1043.s1043_owner(con)
        if st:
            lines.insert(0, L(st["dot"], st["text"], href=st["href"], link="bill check"))
    except Exception as e:                                    # noqa: BLE001
        lines.insert(0, unread("The bill-wise staff paper check", e))
    return lines, due


def sec_papers(con, cx):
    D = cx["clinic_day"]
    lines = []
    tot = {"n": 0}

    def lanes():
        ac = sqlite3.connect("file:%s?mode=ro" % ASSETS_DB, uri=True, timeout=5)
        try:
            n = ac.execute("SELECT COUNT(*) FROM bills b WHERE COALESCE(b.lane,'clinic')='clinic' AND b.status IN ('draft','approved') "
                           "AND b.dup_of IS NULL AND b.page_of IS NULL AND COALESCE(b.subgroup,'')=''").fetchone()[0]
        finally:
            ac.close()
        tot["n"] += int(n)
        return L("w" if n else "g", "%d clinic paper%s to sort into lanes" % (n, "" if n == 1 else "s"), href="/scanapp", link="Asset Register")

    def recs():
        import records                                                 # noqa: PLC0415
        text, n, _old = records.check_line(con)
        tot["n"] += int(n or 0)
        return L("w" if n else "g", str(text), href="/finance/checks?go=first", link="Check karein")   # S1026: opens at the item

    def s757():                                                        # S757 (D875): the four tiles of his X-ray page
        import check_screens                                           # noqa: PLC0415
        c = check_screens.counts(con)
        tot["n"] += int(c["nox"]) + int(c["lab"])                      # the waiting photos are in the records line already
        t = ("X-ray photos & lab reports: %d photo%s waiting to be filed · %d X-ray%s with no X-ray slip · %d lab report%s with no "
             "blood slip · %d filed by themselves since 8-Nov" % (c["wait"], "" if c["wait"] == 1 else "s", c["nox"],
                                                                  "" if c["nox"] == 1 else "s", c["lab"], "" if c["lab"] == 1 else "s",
                                                                  c["filed"]))
        return L("w" if (c["wait"] or c["nox"] or c["lab"]) else "g", t, href="/finance/records/xray-check", link="X-ray photos")

    def baaki():
        import slip_log                                                # noqa: PLC0415
        c = slip_log.pending_counts(con)
        n = int(c.get("blood") or 0) + int(c.get("xray") or 0)
        tot["n"] += n
        red = int(c.get("blood_red") or 0) + int(c.get("xray_red") or 0)
        t = "Report baaki: X-ray %d (%d late) · blood %d (%d late)" % (int(c.get("xray") or 0), int(c.get("xray_red") or 0),
                                                                      int(c.get("blood") or 0), int(c.get("blood_red") or 0))
        if c.get("orphans"):
            t += " · %d report%s with no slip" % (int(c["orphans"]), "" if int(c["orphans"]) == 1 else "s")
        if c.get("no_id"):
            t += " · %d without an ID" % int(c["no_id"])
        return L("b" if red else ("w" if n else "g"), t, href="/finance/slips/pending", link="Report baaki")

    def slips():
        import slip_log                                                # noqa: PLC0415
        m = slip_log.match_day(con, D)
        fl, orph = nlen(m.get("flags")), nlen(m.get("orphans"))
        t = "Slips of %s: %d OPD, %d X-ray / procedure" % (dmy(D), nlen(m.get("opd")), nlen(m.get("xp")))
        t += " · %d question%s" % (fl, "" if fl == 1 else "s") if fl else " · no question"
        if orph:
            t += " · %d Docterz line%s with no slip" % (orph, "" if orph == 1 else "s")
        return L("w" if (fl or orph) else "g", t, href="/finance/slips", link="slips")

    def xray():
        with open(BEAT, encoding="utf-8") as fh:
            x = ((json.load(fh).get("beat") or {}).get("xray") or {})
        w, c = int(x.get("inbox_waiting") or 0), int(x.get("check_waiting") or 0)
        return L("w" if (w or c) else "g", "X-ray pictures on the reception PC: %d waiting to be filed · %d to check" % (w, c))

    piece(lines, "The scanned papers", lanes)
    piece(lines, "The patient-record checks", recs)
    piece(lines, "The X-ray photo and lab-report checks", s757)
    piece(lines, "Report baaki", baaki)
    piece(lines, "The day's slips", slips)
    piece(lines, "The reception PC's X-ray folder", xray)
    n = tot["n"]
    r = dict(ok=True, name="Scans & papers", chip=str(n), cls="w" if n else "g", word="waiting" if n else "clear", lines=lines)
    try:                                                 # was S1079: the Scan App's Repair & maintenance line
        t = s1079_rm_line()
        line = L("n", t, href="/scanapp/rm", link="Repair & maintenance") if t else None
    except Exception as e:                               # noqa: BLE001
        line = unread("Repair & maintenance", e)
    if line:
        r = dict(r, lines=list(r.get("lines") or []) + [line])
    try:                                                 # was S1269: the reception PC's folder line opens the X-ray photos page
        r = dict(r, lines=[dict(l, href="/finance/records/xray-check", link="X-ray photos")
                           if "pictures on the reception PC" in str(l.get("text") or "") and not l.get("href") else l
                           for l in (r.get("lines") or [])])
    except Exception as e:                               # noqa: BLE001
        print("S1269 papers link: %r" % (e,), file=sys.stderr)
    return r


SREC = _env("CONSOLE_SERVER_RECORD", os.path.join(FIN, "server_record", "LATEST.json"))   # S943 (A1): the nightly server record


def _s943_server_lines(cx):
    """S943 (roadmap S510 A1, plan L1): one line from the nightly server record -- disk, RAM, load, when it was taken -- and its
    warnings under it (disk 80 %, RAM under 1 GB, load at or above the CPUs). Read only; the record is server_record.py's."""
    if not os.path.exists(SREC):
        return [L("n", "Server record: not written yet -- the first comes at 02:50 tonight (disk, RAM, load, the biggest processes)")]
    with open(SREC, encoding="utf-8") as fh:
        r = json.load(fh)
    when_s = str(r.get("when_iso") or "")
    try:
        hours = (cx["now"].replace(tzinfo=None) - dt.datetime.fromisoformat(when_s[:19])).total_seconds() / 3600.0
    except (ValueError, TypeError):
        hours = None
    if hours is None or hours > 30:
        return [L("w", "The server record has not been written since %s -- server_record.py (02:50) did not run" % (when(when_s, cx["today"]) or "never"))]
    disks = r.get("disks") or []
    root = next((d for d in disks if d.get("mount") == "/"), disks[0] if disks else None)
    ram = (r.get("ram") or {}).get("available_b")
    load = (r.get("load") or {}).get("l1")
    parts = []
    if root:
        parts.append("disk %s%% used (%.0f GB free)" % (root.get("pct"), (root.get("avail_b") or 0) / 1e9))
    if ram is not None:
        parts.append("RAM %.1f GB available" % (ram / 1e9))
    if load is not None:
        parts.append("load %.2f" % load)
    warn = [str(w) for w in (r.get("warn") or [])]
    procs = ", ".join(str(p.get("comm") or "?") for p in (r.get("procs") or [])[:5])
    out = [L("w" if warn else "g", "Server: %s -- recorded %s" % (" · ".join(parts) or "no figures", when(when_s, cx["today"])),
             why=("the five biggest processes: %s" % procs) if procs else None)]
    for w in warn[:4]:
        out.append(L("w", w, sub=True))
    return out


def sec_system(con, cx):
    lines = [L("n", "Health: reading…", href="/finance/health", link="health", fill="health")]
    T = cx["tile"]
    st = {"stale": 0, "bad": False}

    def fresh():
        with open(FRESH, encoding="utf-8") as fh:
            f = json.load(fh)
        c = f.get("counts") or {}
        legs = [x for x in (f.get("legs") or []) if str(x.get("verdict") or "").upper() not in ("OK", "PARKED")]
        st["stale"] = len(legs)
        try:                                                           # S512 (F-774): a reading has an age
            gen = dt.datetime.fromisoformat(str(f.get("generated_iso") or "")[:19])
            hours = (cx["now"] - gen).total_seconds() / 3600.0
        except ValueError:
            hours = None
        if hours is None or hours > 26:
            st["stale"] = max(st["stale"], 1)
            T.update(sys_word="the freshness check has not run since %s" % when(f.get("generated_iso"), cx["today"]), sys_cls="w")
            return [L("w", "The freshness check last ran %s — its %d of %d is too old to call anything fresh" % (
                when(f.get("generated_iso"), cx["today"]), int(c.get("ok") or 0), int(c.get("total") or 0)), href="/finance/freshness", link="freshness")]
        T.update(sys_word="%d of %d feeds fresh" % (int(c.get("ok") or 0), int(c.get("total") or 0)), sys_cls="w" if legs else "g")
        out = [L("w" if legs else "g", "%d of %d feeds fresh (as of %s, %d hour%s ago)" % (int(c.get("ok") or 0), int(c.get("total") or 0),
                                                                                      when(f.get("generated_iso"), cx["today"]), int(hours),
                                                                                      "" if int(hours) == 1 else "s"),
                 href="/finance/freshness", link="freshness")]
        for x in legs[:12]:
            out.append(L("w", "%s — %s, last %s" % (x.get("name"), str(x.get("verdict") or "").lower(), x.get("age_words") or "never"), sub=True))
        return out

    def beat():
        with open(BEAT, encoding="utf-8") as fh:
            h = json.load(fh)
        b = h.get("beat") or {}
        age = int(time.time() - int(h.get("received_ts") or 0)) // 60
        att = nlen(b.get("attention"))
        t = "Reception PC: last heard %s" % (("%d min ago" % age) if age < 120 else ("%d hours ago" % (age // 60)))
        why = "agent %s" % (b.get("agent_version") or "?")
        if age > 30:
            st["bad"] = True
            return L("w", t + " — it is off or offline", href="/finance/pcs", link="Clinic PCs", why=why)
        if b.get("pc_uptime_hours") is not None:
            t += " · on for %s hours" % b.get("pc_uptime_hours")
        t += (" · %d thing%s attention" % (att, " needs" if att == 1 else "s need")) if att else " · nothing needs attention"
        return L("w" if att else "g", t, href="/finance/pcs", link="Clinic PCs", why=why)

    piece(lines, "The freshness page", fresh)
    piece(lines, "The reception PC's heartbeat", beat)
    piece(lines, "The server record", lambda: _s943_server_lines(cx))     # S943 (A1): one health line from the nightly record
    lines.append(L("n", "This reading took %s seconds." % cx.get("took", "?"),
                   why="duty map v%s · lists %s · %s" % ((cx.get("duties") or {}).get("version", "?"),
                                                          ("floor %s" % cx["aaj"].get("floor")) if cx.get("aaj") else ("fallback: %s" % cx.get("aaj_err")), VERSION)))
    chip = " · ".join(x for x in (("%d stale" % st["stale"]) if st["stale"] else "", "PC silent" if st["bad"] else "") if x) or "ok"
    return dict(ok=True, name="System", chip=chip, cls="w" if (st["stale"] or st["bad"]) else "g", word=T.get("sys_word", ""), lines=lines)


def sec_month(con, cx):
    """S696: THE MONTH -- the month just ended and the running one, as month_read.py reads them on the copy. The whole reading
    is kept in the snapshot (snap["month"]) for the page /finance/console/month; this section shows its first lines."""
    import month_read as MR                                        # noqa: PLC0415 -- beside this file
    r = MR.read(con, dict(register=REGISTER_DB, assets=ASSETS_DB), cx["now"])
    cx["month"] = r
    ended = r["months"][0]
    s = ended["summary"]
    yours = s["yours"]
    chip = ("%d need you" % yours) if yours else ("pack sent" if s["pack_sent"] else "read")
    cls = "b" if s["pack_late"] else ("w" if yours else "g")
    word = "%s: %d of %d done" % (ended["label"].split(" ")[0], s["done"], s["n"])
    lines = MR.section_lines(r)
    if os.path.exists(os.path.join(FIN, "patients_page.py")):         # S851: one line that opens the Patients page
        lines.append(L("n", "Patients — month by month, the follow-ups you gave, diagnosis groups, late returners",
                       href="/finance/console/patients", link="Patients"))
    try:                                                              # S1437: the two month-end lines of the approvals list, here and not under Sanjeevni
        mine = s1437_month_lines(cx)
        lines[1:1] = mine
        cls = "w" if (mine and cls == "g") else cls
    except Exception as e:                                            # noqa: BLE001
        s1272_say("month lines", e)
    # S697: no second link to the page (the owner's word, S376) -- the month chips on the bar open it on either month
    chips = [dict(t=m["label"].split(" ")[0], href="/finance/console/month#%s" % m["ym"], state=m["state"]) for m in r["months"]]
    return dict(ok=True, name="The month", chip=chip, cls=cls, word=word, lines=lines, chips=chips)


def build(db_path, out_path):
    """Copy -> read -> one file. Returns the snapshot. The source database is opened read-only and never written."""
    t0 = time.time()
    now = dt.datetime.now()
    for old in os.listdir(tempfile.gettempdir()):                      # a copy left by a build that was killed
        if old.startswith("console_build_"):
            p = os.path.join(tempfile.gettempdir(), old)
            try:
                if time.time() - os.stat(p).st_mtime > LOCK_STALE + 60:
                    shutil.rmtree(p, ignore_errors=True)
            except OSError:
                pass
    tmp = tempfile.mkdtemp(prefix="console_build_")
    copy = os.path.join(tmp, "copy.db")
    con = None
    try:
        src = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=30)
        try:
            dst = sqlite3.connect(copy)
            try:
                src.backup(dst)
            finally:
                dst.close()
        finally:
            src.close()
        os.environ["FINANCE_DB"] = copy                                # BEFORE any module of the app is imported
        if FIN not in sys.path:
            sys.path.insert(0, FIN)
        con = sqlite3.connect(copy, timeout=30)
        con.row_factory = sqlite3.Row
        today = now.date()
        yday = today - dt.timedelta(days=1)
        lwd = yday
        while lwd.weekday() == 6:                                      # Sunday: no counter day (docterz_pickup's own rule)
            lwd -= dt.timedelta(days=1)

        def has(sql, d):
            try:
                return con.execute(sql, (d.isoformat(),)).fetchone() is not None
            except Exception:                                          # noqa: BLE001
                return False
        clinic_day = yday if (yday.weekday() != 6 or has("SELECT 1 FROM clinic_day_revenue WHERE business_date=?", yday)) else lwd
        sanj_day = yday if (yday.weekday() != 6 or has("SELECT 1 FROM day_entry WHERE unit='medical' AND business_date=?", yday)) else lwd
        cx = dict(now=now, today=today.isoformat(), yday=yday.isoformat(), lwd=lwd.isoformat(), clinic_day=clinic_day.isoformat(),
                  sanj_day=sanj_day.isoformat(), tile={})
        # FIRST the owner's own Needs-you tree, as the approvals page builds it -- on the copy, inside a request of the builder's
        # own. It comes before the duty map because it refreshes figures some duties read (returns.pending_ok): read the other
        # way round, 'Needs you' would carry the count of the last time somebody opened the approvals page.
        try:
            import flask                                               # noqa: PLC0415
            import sanjeevni_approvals                                 # noqa: PLC0415
            try:
                import darpan_kal                                      # noqa: PLC0415
                darpan_kal._db = lambda: con                           # his card reads through the module's own door: the copy
                darpan_kal._require = lambda *a, **k: ({"user": "manoj", "role": "doctor", "roles": ["checker"]}, None)
            except Exception as e:                                     # noqa: BLE001
                cx["darpan_err"] = "%s: %s" % (type(e).__name__, str(e)[:80])
            with flask.Flask("owner_console_build").test_request_context("/finance/darpan/kal/api/owner"):
                # the tree swallows a fault in Darpan's card (its own fail-soft). Asked once here first, so that a card that
                # cannot be read through this door is SAID on the page instead of silently missing from the list.
                if not cx.get("darpan_err"):
                    try:
                        r = darpan_kal.api_owner()
                        j = r.get_json() if not isinstance(r, tuple) else None
                        if not (j and j.get("ok")):
                            cx["darpan_err"] = "the card answered %s" % (r[1] if isinstance(r, tuple) else "not ok")
                    except Exception as e:                             # noqa: BLE001
                        cx["darpan_err"] = "%s: %s" % (type(e).__name__, str(e)[:80])
                cx["needs_you"] = sanjeevni_approvals.needs_you(con)
        except Exception as e:                                         # noqa: BLE001
            cx["needs_you"], cx["needs_you_err"] = None, "%s: %s" % (type(e).__name__, str(e)[:100])
        try:
            con.commit()                                               # ON THE COPY: the duty map's own reader opens the file again
        except Exception:                                              # noqa: BLE001
            pass
        try:
            import aaj_kaam                                            # noqa: PLC0415 -- 1.1: the staff's own list engine, on the copy
            cx["aaj"] = aaj_kaam.build_all(copy, now)
            try:                                                       # S512 (F-779): the lists as his panel cuts them
                cx["panel"] = read_panel(aaj_kaam, copy, now)
            except Exception as e:                                     # noqa: BLE001 -- 1.1's reading stands in
                cx["panel"], cx["panel_err"] = None, "%s: %s" % (type(e).__name__, str(e)[:100])
            if cx["aaj"].get("map_err"):
                raise RuntimeError("the duty map: %s" % cx["aaj"]["map_err"])
            if cx["aaj"].get("extra_err"):                              # no duties file = no floor: never shown as if it were the list
                raise RuntimeError("the duties file: %s" % cx["aaj"]["extra_err"])
        except Exception as e:                                         # noqa: BLE001 -- 1.0's own reading of the map stands in
            cx["aaj"], cx["aaj_err"] = None, "%s: %s" % (type(e).__name__, str(e)[:100])
        try:
            cx["duties"] = read_duties(copy)
        except Exception as e:                                         # noqa: BLE001
            cx["duties"], cx["duties_err"] = None, "%s: %s" % (type(e).__name__, str(e)[:100])
        try:
            cx["att"] = read_attendance(now)
        except Exception as e:                                         # noqa: BLE001
            cx["att"], cx["att_err"] = None, "%s: %s" % (type(e).__name__, str(e)[:100])
        try:
            cx["punch"] = punch_by_login(cx["att"], list(((cx.get("aaj") or {}).get("names") or (cx.get("duties") or {}).get("people") or {}).keys()), now)
        except Exception:                                              # noqa: BLE001
            cx["punch"] = {}
        sections, failed = {}, []
        for key, fn in ORDER:
            cx["took"] = "%.1f" % (time.time() - t0)
            try:
                sections[key] = fn(con, cx)
            except Exception as e:                                     # noqa: BLE001 -- one section never takes the page down
                failed.append(key)
                sections[key] = dict(ok=False, name={"needs": "Needs you", "money": "Money", "work": "Today's work", "att": "Attendance",
                                                     "sanj": "Sanjeevni", "papers": "Scans & papers", "system": "System", "month": "The month"}[key],
                                     chip="not read", cls="n", word="", lines=[unread("This section", e)])
                sections[key]["why"] = "%s: %s" % (type(e).__name__, str(e)[:160])
        T = cx["tile"]
        T["as_of_hm"] = now.strftime("%H:%M")
        fa = sys.modules.get("finance_app")                            # the guard, said in every reading: which database did the app's
        guard = dict(env_is_copy=os.environ.get("FINANCE_DB") == copy,  # own modules see? Only ever the copy.
                     app_loaded=fa is not None, app_db_is_copy=(getattr(fa, "DB_PATH", None) == copy) if fa is not None else None)
        lists = dict(engine=bool(cx.get("aaj")), err=cx.get("aaj_err"), floor=(cx.get("aaj") or {}).get("floor"), on=bool((cx.get("aaj") or {}).get("on")),
                     views=(cx.get("aaj") or {}).get("views"))
        snap = dict(ok=True, version=VERSION, guard=guard, lists=lists, built_epoch=time.time(), as_of=now.replace(microsecond=0).isoformat(),
                    as_of_hm=now.strftime("%H:%M"), day=cx["today"], day_words=dmy(cx["today"]), clinic_day=cx["clinic_day"],
                    sanj_day=cx["sanj_day"], lwd=cx["lwd"], order=[k for k, _f in ORDER], sections=sections, tile=T, failed=failed,
                    month=cx.get("month"),                                      # S696: the month reading, whole, for its page
                    took_s=round(time.time() - t0, 2))
        if out_path:
            part = "%s.part%d" % (out_path, os.getpid())
            with open(part, "w", encoding="utf-8") as fh:
                json.dump(snap, fh, ensure_ascii=False)
            os.chmod(part, 0o600)
            os.replace(part, out_path)
        return snap
    finally:
        if con is not None:
            try:
                con.close()
            except Exception:                                          # noqa: BLE001
                pass
        shutil.rmtree(tmp, ignore_errors=True)


def _cli(argv):
    def arg(name, default=None):
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default
    db_path, out, lock = arg("--db"), arg("--out", SNAP), arg("--lock")
    errf = out + ".err"
    try:
        if not db_path:
            raise SystemExit("usage: owner_console.py --build --db <finance.db> [--out <snapshot.json>] [--lock <file>]")
        try:
            import signal                                              # noqa: PLC0415

            def _late(*_a):
                raise TimeoutError("the reading took longer than %d seconds and was stopped" % BUILD_LIMIT)

            def _asked(*_a):
                raise SystemExit(143)                                  # the service is restarting: leave no lock and no copy
            signal.signal(signal.SIGALRM, _late)
            signal.signal(signal.SIGTERM, _asked)
            signal.signal(signal.SIGHUP, _asked)
            signal.alarm(BUILD_LIMIT)                                  # a build that hangs ends itself, and says so
        except Exception:                                              # noqa: BLE001
            pass
        snap = build(db_path, out)
        try:
            os.unlink(errf)
        except OSError:
            pass
        print("console reading written: %s · %s s · sections not read: %s" % (snap["as_of"], snap["took_s"], ", ".join(snap["failed"]) or "none"))
        return 0
    except Exception as e:                                             # noqa: BLE001
        import traceback                                               # noqa: PLC0415
        traceback.print_exc()
        try:
            with open(errf, "w", encoding="utf-8") as fh:
                fh.write("%d|failed|%s -- %s: %s" % (int(time.time()), time.strftime("%H:%M"), type(e).__name__, str(e)[:200]))
            os.chmod(errf, 0o600)
        except OSError:
            pass
        return 1
    finally:
        if lock:
            try:
                os.unlink(lock)
            except OSError:
                pass

# ---- S1043 (01-Dec-2026, Sanjeevni session 585, kit S1043_BILLS_DONE_LINE; the owner 14:05 IST: "add it for everyone to see -- myself") ---
#  ONE line at the head of the Sanjeevni section's pages: where the month's bill-wise staff paper check stands (purchase_statement.s1043_owner,
#  read on the copy). Nothing worth saying: no line. A fault: one grey line; the section never goes down for it.
#  (written inside _sanj_pages since S1424)
# ---- S1043 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S1076 (kit S1076_CONSOLE_ORDERS · the Sanjeevni chat S600 · 02-Dec-2026 · his 'GO' 12:06 · KC-1 / C1, C11 of S594_CONSOLE_FEED_ANALYSIS) -------
#  THE PARENT'S FILE, under a PLANNED line on board/_numbers (D646). The Sanjeevni section, one number per line:
#   * 'Purchase orders · ...' (the phone line) drops its orthotic count when the Needs-you list carries the purchase-flow line
#     ('Purchase orders: ...' from order_flow.groups()) -- the shortages are counted there, once; its figure = the messages waiting.
#   * 'Review queue · ...' drops ' · N days awaiting approval' (the list's own 'N day(s) to approve' line says it); its figure = the exceptions.
#   * the purchase-flow line opens /finance/porders/flow (his grouped page), here and in Needs you.
#   * the section's word counts the same lines as its chip: 'N to act on · M for your information' (was the count of every line).
#  Words and figures only; nothing read differently, nothing written. Fail-soft: the section as before.


def s1076_dress(r, n_open):
    lines = list(r.get("lines") or [])
    flow = any(str(l.get("text") or "").lstrip().startswith("Purchase orders:") for l in lines)
    out = []
    for l in lines:
        t = str(l.get("text") or "")
        if flow and t.startswith("Purchase orders · "):
            nt = re.sub(r" · \d+ orthotic items? short(?: · an order is out| · order not sent)?", "", t).replace(" · orthotic shortages not read", "")
            if nt != t:
                fig = sum(int(x) for x in re.findall(r"(\d+) (?:order|payment) messages?", nt))
                m = re.search(r"asked the server (\d+) min ago", nt)
                late = bool(re.search(r"asked the server \d+ h ago|never asked|wrong key", nt)) or bool(m and int(m.group(1)) > 30)
                l = dict(l, text=nt, fig=str(fig), dot=("w" if (fig or late) else "g"))
        elif t.lstrip().startswith("Purchase orders:"):
            l = dict(l, href="/finance/porders/flow")             # his grouped page, where the line's counts come from
        elif t.startswith("Review queue · ") and "awaiting approval" in t:
            nt = re.sub(r" · \d+ days? awaiting approval", "", t)
            m = re.search(r"(\d+) exceptions? open", nt)
            l = dict(l, text=nt, fig=(m.group(1) if m else "0"))
        out.append(l)
    r = dict(r, lines=out)
    m = re.fullmatch(r"(\d+) lines?", str(r.get("word") or ""))
    if m and isinstance(n_open, int):
        info = max(int(m.group(1)) - n_open, 0)
        r["word"] = "%d to act on" % n_open + ((" · %d for your information" % info) if info else "")
    return r

# ---- S1076 end ---------------------------------------------------------------------------------------------------------------------------



# ---- S1079 (kit S1079_RM_CONSOLE_LINE · the parent S601 · 02-Dec-2026 · his 'GO' 12:40; the Scan App's S597 asked, K4 of S595_RM_FINAL_PLAN) -
#  ONE line at the foot of the 'Scans & papers' section: the Scan App's own words for Repair & maintenance -- rm.console_line(db) in
#  /root/assetapp/rm.py ('R&M: N open · Rs X unpaid · next upkeep ...'), opening /scanapp/rm. The file is the Scan App's and is only READ:
#  loaded under a private name (never 'rm', never left in sys.modules, no .pyc written), the asset database opened read-only.
#  Information only -- the section's chip and word are not changed. '' from the Scan App (nothing, or its own fault): no line.
#  Fail-soft: a load fault gives one grey line; the section never goes down for it.
RM_PY = _env("CONSOLE_RM_PY", "/root/assetapp/rm.py")


def s1079_rm_line():
    import importlib.util                                            # noqa: PLC0415
    spec = importlib.util.spec_from_file_location("s1079_scanapp_rm", RM_PY)
    if spec is None or spec.loader is None or not os.path.isfile(RM_PY):
        raise FileNotFoundError(RM_PY)
    mod = importlib.util.module_from_spec(spec)
    was = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = was
    ac = sqlite3.connect("file:%s?mode=ro" % ASSETS_DB, uri=True, timeout=5)
    ac.row_factory = sqlite3.Row
    try:
        return str(mod.console_line(ac) or "").strip()
    finally:
        ac.close()

# ---- S1079 end ---------------------------------------------------------------------------------------------------------------------------

# ---- S1245 (kit S1245_STAFF_JOBS_LINES . the Scan App S683 . 12-Dec-2026, under PLANNED planned_S683_staffjobs; his OK 15:30 IST 11-Dec on
#  the mock-up XA5FWDLgtbYxWQ7YHMdMJK, board Flow '3 . it comes to you') -----------------------------------------------------------------
#  ONE line in 'Needs you' when one of Sukhveer's jobs is late (no Monday diesel by noon; the count or battery care not done by the 5th) or he
#  marked a battery 'problem' you have not seen: the Scan App's own words, staff_jobs.console_line(db) in /root/assetapp/staff_jobs.py,
#  opening /scanapp/staff-jobs. Loaded as S1079 loads rm.py: a private name, never left in sys.modules, no .pyc written; the asset database
#  read-only. '' (the switch OFF, nothing late or open) = no line. Red when a job is late, amber for a problem; the chip counts it.
#  Fail-soft: a fault gives no line (said on stderr); the section never goes down for it.
SJ_PY = _env("CONSOLE_SJ_PY", "/root/assetapp/staff_jobs.py")


def s1245_sj_line():
    import importlib.util                                            # noqa: PLC0415
    if not os.path.isfile(SJ_PY):
        return ""
    spec = importlib.util.spec_from_file_location("s1245_scanapp_sj", SJ_PY)
    if spec is None or spec.loader is None:
        return ""
    mod = importlib.util.module_from_spec(spec)
    was = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = was
    ac = sqlite3.connect("file:%s?mode=ro" % ASSETS_DB, uri=True, timeout=5)
    try:
        return str(mod.console_line(ac) or "").strip()
    finally:
        ac.close()


def s1455_lines(now=None):
    """S1455 (the owner, 18-Dec 10:32): the call list's patients who stand with Shavez, and those he settled today in his words. Both need nothing of the owner."""
    if os.path.exists(CALL_LIST_OFF) or not os.path.exists(CALL_RULES_STORE):
        return []
    c = sqlite3.connect("file:%s?mode=ro" % CALL_RULES_STORE, uri=True, timeout=2)
    try:
        row = c.execute("SELECT v, at FROM summary WHERE k=1").fetchone()
    finally:
        c.close()
    now = now or dt.datetime.now()
    if not row or (now - dt.datetime.strptime(row[1], "%Y-%m-%d %H:%M")).total_seconds() > 86400:
        return []
    v, out = json.loads(row[0]), []
    by = {}
    for g in v.get("given") or []:
        by.setdefault(g[2], []).append(g)
    way = lambda g: "/portal/console#fu-given/g%d" % int(g)              # noqa: E731 -- S1457: the tap opens that patient
    W = {"ask": "call not clear", "reading": "call being read", "tried": "no answer yet", "later": "asked to be called later"}
    for who, gs in sorted(by.items()):
        out.append(L("n", " %d patient%s with %s -- %s" % (len(gs), "" if len(gs) == 1 else "s", who.title(), ", ".join("%s (%s%s)" % (
            g[1], str(g[3]).lower(), (", " + W[g[5]]) if len(g) > 5 and g[5] in W else "") for g in gs[:6])), b="Call list:", href=way(gs[0][0]) if len(gs) == 1 else "/portal/console#fu-given", link="Call Console"))
    if row[1][:10] == now.strftime("%Y-%m-%d"):
        for s in v.get("settled") or []:
            out.append(L("g", " settled at %s: %s" % (s[3], s[2]), b="%s:" % s[0], href=way(s[4]) if len(s) > 4 else "/portal/console#fu-given", link="Call Console"))
    return out


def s1453_calls(r, cx):
    """S1453 (the owner, 18-Dec 09:58): the patients of the call list who need him stand here too -- first, with their names -- as on the Call Console."""
    if os.path.exists(CALL_LIST_OFF) or not os.path.exists(CALL_RULES_STORE):
        return r
    c = sqlite3.connect("file:%s?mode=ro" % CALL_RULES_STORE, uri=True, timeout=2)
    try:
        row = c.execute("SELECT v, at FROM summary WHERE k=1").fetchone()
    finally:
        c.close()
    who = (json.loads(row[0]).get("who") or []) if row else []
    if not who or (dt.datetime.now() - dt.datetime.strptime(row[1], "%Y-%m-%d %H:%M")).total_seconds() > 86400:
        return r
    n, words = len(who), {}
    for w in who:
        words[w[3]] = words.get(w[3], 0) + 1
    ln = L("w", " %d patient%s need%s you -- %s" % (n, "" if n == 1 else "s", "s" if n == 1 else "", ", ".join("%s %d" % x for x in sorted(words.items(), key=lambda x: -x[1]))),
           b="Call list:", href="/portal/console#fu-needs" + ("/g%d" % int(who[0][5]) if n == 1 and len(who[0]) > 5 and who[0][5] else ""), link="Call Console",
           table=dict(head=["Patient", "ID", "Mobile", "What", "Said on"], rows=[[w[0], w[1], w[2], w[3], dmy(w[4]) if w[4] else ""] for w in who]), tlabel="see the %d" % n)
    lines = [l for l in (r.get("lines") or []) if not (l.get("dot") == "g" and l.get("text") == "Nothing is waiting for you.")]
    k = int(r.get("chip") or 0) + 1
    if isinstance(cx.get("tile"), dict):
        cx["tile"]["needs_n"] = k
    return dict(r, lines=[ln] + lines, chip=str(k), cls="b" if r.get("cls") == "b" else "w", word=r.get("word") if re.match(r"\d+ late$", str(r.get("word") or "")) else "waiting", open=True)


def s1245_add(r, cx):
    """the section 'r' with the staff-jobs line added; 'r' itself when there is none"""
    try:
        t = s1245_sj_line()
    except Exception as e:                               # noqa: BLE001
        print("S1245 staff jobs line: %r" % (e,), file=sys.stderr)
        t = ""
    if not t:
        return r
    try:
        late = " late (" in t
        lines = [l for l in (r.get("lines") or []) if not (l.get("dot") == "g" and l.get("text") == "Nothing is waiting for you.")]
        lines.append(L("b" if late else "w", t, href="/scanapp/staff-jobs", link="Staff jobs"))
        n = int(r.get("chip") or 0) + 1
        m = re.match(r"(\d+) late$", str(r.get("word") or ""))
        word = ("%d late" % ((int(m.group(1)) if m else 0) + 1)) if late else (r.get("word") if m else "waiting")
        tl = cx.get("tile")
        if isinstance(tl, dict):
            tl["needs_n"] = n
            if late:
                tl["needs_late"] = int(tl.get("needs_late") or 0) + 1
        return dict(r, lines=lines, chip=str(n), cls=("b" if (late or r.get("cls") == "b") else "w"), word=word, open=True)
    except Exception as e:                               # noqa: BLE001
        print("S1245 staff jobs line not added: %r" % (e,), file=sys.stderr)
        return r
# ---- S1245 end ---------------------------------------------------------------------------------------------------------------------------

# ---- S1264 (kit S1264_WAITING_ON_STAFF . the parent S688 . 13-Dec-2026 . his FINAL 15:32 on mock-up Gf3dwM8bLqctqmjaw7ZrU5, his word 15:42) ---
#  K1 of the console build. ONE new section, 'Waiting on staff', right under 'Needs you': every line on a staff list that is late by its
#  class (escalate.py: A/C open from an earlier day; D/W/M past their own allowance), flagged 1 hour after that person's actual punch
#  (no punch: the stand-in's; nobody by noon: 12:00; Bhati 10:30; Amir's 'AnyDesk se kaam'), with his five buttons; 'Coming up'
#  shows what will reach him and when; 'On time' folds the rest. The section is escalate.section on the copy (nothing new is read
#  live). And the act door (POST /finance/console/api/act, his login alone) is mounted beside the console's own doors.
#  Fail-soft: escalate.py missing or faulty = one grey line in the section; the console and its doors stand as before.
try:
    import escalate as _s1264_esc                                    # noqa: PLC0415 -- beside this file
except Exception as _ex_s1264:                                       # noqa: BLE001
    _s1264_esc = None
    print("S1264 escalate.py not loaded: %r" % (_ex_s1264,), file=sys.stderr)
def sec_waiting(con, cx):
    try:
        if _s1264_esc is None:
            raise RuntimeError("escalate.py is not loaded")
        r = _s1264_esc.section(con, cx, L)
    except Exception as e:                                           # noqa: BLE001 -- never takes the reading down
        r = dict(ok=False, name="Waiting on staff", chip="not read", cls="n", word="", lines=[unread("Waiting on staff", e)])
    try:
        mine = s1455_lines()
        r = dict(r, lines=mine + list(r.get("lines") or []))
    except Exception as e:                                           # noqa: BLE001
        print("S1455 with staff: %r" % (e,), file=sys.stderr)
    try:                                                             # was S1272 (7): a door still holding '{since}'
        out = []
        for l in r.get("lines") or []:
            h = str(l.get("href") or "")
            if "{since}" in h:
                s = str(((l.get("act") or {}).get("since")) or "")[:10]
                l = dict(l, href=h.replace("{since}", s) if _re1272.match(r"\d{4}-\d{2}-\d{2}$", s) else h.split("?")[0])
            out.append(l)
        return dict(r, lines=out)
    except Exception as e:                                           # noqa: BLE001
        s1272_say("waiting", e)
        return r
# ---- S1264 end ---------------------------------------------------------------------------------------------------------------------------
# ---- S1269 (kit S1269_CONSOLE_K2A . the parent S688 . 13-Dec-2026 . K2 part a, on his FINAL mock-up Gf3dwM8bLqctqmjaw7ZrU5) ------------
#  (1) NEEDS YOU, NEW AND OLDER (the mock-up: 'New' and 'Old backlog'; his 16:11 'why keep old backlog?'): his own lines waiting more
#      than 7 days go under one grey head 'Older -- N', each still with its own Open; the chip, the word and the home tile count
#      only the new ones. A line that is not from his list (a booking, the X-ray photos, Sukhveer's jobs) is new.
#  (2) The reception PC's X-ray folder line opens the X-ray photos page (it had no link).
#  The fresh reading every 4 minutes is the installer's cron line (# S1269_CONSOLE_FRESH): the home tile and the page then read the
#  same reading, never more than a few minutes old (F-2138). Fail-soft: a fault leaves the section as it was.
S1269_DAYS = 7


def s1269_split(r, cx):
    mine = [i for i in ((cx.get("aaj") or {}).get("items") or []) if i.get("person") == "manoj" and i.get("kind") == "sql"
            and int(i.get("n") or 0) > 0 and not i.get("err") and i.get("en")]

    def age(ln):
        t = str(ln.get("text") or "").strip()
        for i in mine:
            if t in (i["en"], tidy(i["en"])):                             # the whole line, never a part of one
                return i.get("days")
        return None
    new, old = [], []
    for ln in list(r.get("lines") or []):
        d = age(ln) if ln.get("dot") in ("b", "w") else None
        (old if (d is not None and d > S1269_DAYS) else new).append(ln)
    if not old:
        return r
    real = [l for l in new if l.get("dot") in ("b", "w")]
    late = [l for l in real if l.get("dot") == "b"]
    if not real:
        new = [l for l in new if not (l.get("dot") == "g" and l.get("text") == "Nothing is waiting for you.")]
        new.insert(0, L("g", "Nothing new is waiting for you."))
    new.append(L("n", "", b="Older — %d" % len(old), who="waiting more than %d days; each still opens its page" % S1269_DAYS))
    new.extend(dict(l, dot="n", sub=True) for l in old)
    tl = cx.get("tile")
    if isinstance(tl, dict):
        tl["needs_n"], tl["needs_late"], tl["needs_old"] = len(real), len(late), len(old)
    return dict(r, lines=new, chip=str(len(real)), cls=("b" if late else ("w" if real else "g")),
                word=("%d new" % len(real)) + (" · %d late" % len(late) if late else "") + " · %d older" % len(old), open=True)

# ---- S1269 end ---------------------------------------------------------------------------------------------------------------------------
# ---- S1272 (kit S1272_CONSOLE_K2B . the parent S690 . 13-Dec-2026 . K2 part b, on his FINAL mock-up Gf3dwM8bLqctqmjaw7ZrU5) ------------
#  The layout of his FINAL (boards Console and ConsoleFold; claude/S682_CONSOLE_REVIEW.md):
#  (1) SUMMARY CARDS -- one more piece of the reading, 'cards', drawn above the columns and never as a section: Clinic and Sanjeevni with
#      the bank's settlement SMS and the MPR email (bank_sms.sms_total_p and bank_mpr_status.mpr_state, their own readers), Physio, and
#      Staff -- N of M in, who punched in and when, who is not in yet, Amir remote (his 'AnyDesk se kaam' tap), Bhati no biometric. No
#      'December so far' card (his word). The header's chips: System, and 'N need you . M staff jobs late'.
#  (2) TWO COLUMNS on the laptop: Needs you and Waiting on staff left; Clinic day, Yesterday at a glance, Sanjeevni, The month, Scans &
#      papers, Today's entries, Attendance, System right. One column on the fold phone. Open on arrival: Needs you, Waiting on staff,
#      Clinic day, Yesterday at a glance; the rest folded.
#  (3) NEEDS YOU: 'Sanjeevni days to approve' and 'Darpan cash not marked received' at the bottom (his word); the older lines fold under
#      one grey line with its Show button; the chip, the word and the home tile count what is shown.
#  (4) CLINIC DAY (was Money): the day's Docterz report lines move in from Today's work; cash keyed as UPI (or the other way) is 'same
#      total, not a gap', never a flag (his 27-Nov ruling); the month-so-far line is the month view's own figures, the three parts
#      summing to the total (F-2139).
#  (5) YESTERDAY AT A GLANCE (new): patients seen / new / returning, X-rays, procedures, physio sessions, and the calls & WhatsApp line
#      with two buttons -- the tracked call list and the WhatsApp inbox.
#  (6) SANJEEVNI: no line Needs you already carries; to act first; his pages and the for-your-information lines folded.
#  (7) WAITING ON STAFF: a door still holding '{since}' opens on that line's own date.
#  Fail-soft throughout: a fault in a part leaves that section as it was (said on stderr); the two new pieces never raise.
import re as _re1272

S1272_LEFT = ("needs", "waiting")
S1272_RIGHT = ("money", "glance", "sanj", "month", "papers", "work", "att", "system")
S1272_OPEN = ("needs", "waiting", "money", "glance")
S1272_TOPIC = (("approve", _re1272.compile(r"\bdays? to approve\b", _re1272.I)),
               ("dcash", _re1272.compile(r"Darpan'?s cash not marked received", _re1272.I)),
               ("palert", _re1272.compile(r"\bpharmacy alerts?\b", _re1272.I)),
               ("scanamt", _re1272.compile(r"\bscan amounts? to settle\b", _re1272.I)))
S1272_BOTTOM = {"approve", "dcash"}
S1272_MOVE = _re1272.compile(r"^(Docterz (Consultation report|Follow-up log) of |No consultations on |Not sitting today|Any Docterz CSV|Call list:)")
S1272_INFO = _re1272.compile(r"above its 90-day pace|^This week:|review \(\d|nothing for you", _re1272.I)
S1272_VISITS = ("SELECT COUNT(*), COALESCE(SUM(CASE WHEN EXISTS (SELECT 1 FROM patient_visit p2 WHERE p2.visit_date < v.visit_date AND "
                "((COALESCE(v.patient_uid,'') <> '' AND p2.patient_uid = v.patient_uid) OR (COALESCE(v.clinic_id,'') <> '' AND "
                "p2.clinic_id = v.clinic_id))) THEN 1 ELSE 0 END), 0) FROM patient_visit v WHERE v.visit_date = ?")


def s1272_topics(ln):
    t = "%s %s" % (ln.get("b") or "", ln.get("text") or "")
    return {k for k, rx in S1272_TOPIC if rx.search(t)}


S1272_PAGES = {"corrections": "Corrections", "approvals": "Approvals", "physiotherapy": "Physiotherapy", "packs": "Packs",
               "bill check": "Bill check", "purchase orders": "Purchase orders", "review queue": "Review queue", "expiry watch": "Expiry watch",
               "stock check": "Stock check", "petty book": "Petty book", "daily collection": "Docterz daily collection"}


def s1272_named(lines):
    return [dict(l, link=S1272_PAGES[str(l.get("link"))]) if str(l.get("link") or "") in S1272_PAGES else l for l in lines]


def s1272_say(what, e):
    print("S1272 %s: %r" % (what, e), file=sys.stderr)


# ------------------------------------------------------------------------------------------- (3) Needs you
def s1272_needs(r, cx):
    lines = list(r.get("lines") or [])
    hi = next((i for i, l in enumerate(lines) if str(l.get("b") or "").startswith("Older — ")), None)
    new = lines if hi is None else lines[:hi]
    head = None if hi is None else lines[hi]
    old = [] if hi is None else lines[hi + 1:]
    tops = set()
    for l in lines:
        tops |= s1272_topics(l)
    cx["s1272_topics"] = tops
    bottom = [l for l in new if l.get("dot") in ("b", "w") and (s1272_topics(l) & S1272_BOTTOM)]
    lifted = [dict(l, dot="w", sub=False) for l in old if (s1272_topics(l) & S1272_BOTTOM)]
    if not bottom and not lifted and head is None:
        return r
    new = [l for l in new if not any(l is b for b in bottom)]
    old = [l for l in old if not (s1272_topics(l) & S1272_BOTTOM)]
    bottom = sorted(bottom + lifted, key=lambda l: 0 if "approve" in s1272_topics(l) else 1)
    out = list(new)
    if old:
        out.append(dict(head or L("n", ""), b="Older — %d" % len(old), who="waiting more than %d days; each still opens its page" % S1269_DAYS,
                        grp="needs-old", gshow="Show %d" % len(old)))
        out.extend(dict(l, ingrp="needs-old") for l in old)
    out.extend(bottom)
    real = [l for l in out if l.get("dot") in ("b", "w") and not l.get("ingrp")]
    if real:
        out = [l for l in out if not (l.get("dot") == "g" and str(l.get("text") or "").startswith("Nothing"))]
    elif not any(l.get("dot") == "g" for l in out):
        out.insert(0, L("g", "Nothing new is waiting for you."))
    late = [l for l in real if l.get("dot") == "b"]
    tl = cx.get("tile")
    if isinstance(tl, dict):
        tl["needs_n"], tl["needs_late"], tl["needs_old"] = len(real), len(late), len(old)
    word = ("%d to act" % len(real)) + (" · %d late" % len(late) if late else "") + (" · %d older" % len(old) if old else "")
    return dict(r, lines=out, chip=str(len(real)), cls=("b" if late else ("w" if real else "g")), word=word, open=True)


# ------------------------------------------------------------------------------------------- (4) Clinic day
def s1272_month_line(l, cx):
    if not _re1272.match(r"^[A-Z][a-z]{2} so far: clinic ", str(l.get("text") or "")):
        return l
    run = next((x for x in ((cx.get("month") or {}).get("months") or []) if x.get("state") == "running"), None)
    rv = (run or {}).get("revenue") or {}
    heads = {h.get("key"): int(((h.get("sub") or {}).get("total")) or 0) for h in (rv.get("heads") or [])}
    if not run or not heads or not rv.get("total"):
        return l
    tot = int(rv["total"].get("total") or 0)
    parts = sum(v for k, v in heads.items() if k != "physio")                         # S1741 (F-2527): the month view's total is without Bhati's physiotherapy
    t = "%s so far: clinic %s · Sanjeevni %s (net of home and procedure medicines, returns)%s · kept apart: physiotherapy %s" % (
        MON[int(str(run["ym"])[5:7]) - 1], inr(heads.get("clinic", 0)), inr(heads.get("sanj", 0)),
        (" · NK Pathology %s" % inr(heads["nk"])) if "nk" in heads else "", inr(heads.get("physio", 0)))
    if parts != tot:
        t += " — the parts make %s, the month view says %s" % (inr(parts), inr(tot))
    return L("n" if parts == tot else "w", t, href="/finance/console/month#%s" % run["ym"], link="The month", fig=inr(tot))


def s1272_money(r, con, cx):
    D = cx["clinic_day"]
    lines = list(r.get("lines") or [])
    try:
        import clinic_money as CM                                    # noqa: PLC0415
        m = CM.match_day(con, D)
        sw = [e for e in (m.get("explained") or []) if e.get("code") in ("tender_swap", "tender_mix")]
        if sw and lines and str(lines[0].get("b") or "").startswith("Clinic "):
            words = "; ".join(str(e.get("text") or "").rstrip(". ") for e in sw) + " — same total, not a gap"
            lines[0] = dict(lines[0], who=((lines[0].get("who") + " · ") if lines[0].get("who") else "") + tidy(words))
    except Exception as e:                                           # noqa: BLE001
        s1272_say("money swap words", e)
    mv = cx.get("s1272_moved") or []
    if mv:
        i = 1
        while i < len(lines) and lines[i].get("sub"):
            i += 1
        lines[i:i] = mv
    lines = s1272_named([s1272_month_line(l, cx) for l in lines])
    T = cx.get("tile") or {}
    word = str(T.get("clinic_word") or "").split(" · ")[-1]
    chip = word or r.get("chip")
    cls = T.get("clinic_cls") or r.get("cls")
    if (chip == "matched" and r.get("cls") == "b") or any(l.get("dot") == "b" for l in mv):
        cls = "b"                                                    # a red line moved in (a Docterz report not in) turns the bar red
    return dict(r, lines=lines, name="Clinic day · %s" % dmy(D), chip=chip, cls=cls, open=True)


# ------------------------------------------------------------------------------------------- (5) Yesterday at a glance
def sec_glance(con, cx):
    try:
        D = cx["clinic_day"]
        lines = []

        def patients():
            r = con.execute("SELECT cons_count, free_revisits, morning, evening FROM clinic_day_revenue WHERE business_date=?", (D,)).fetchone()
            v = con.execute(S1272_VISITS, (D,)).fetchone()
            n, back = int(v[0] or 0), int(v[1] or 0)
            who = []
            if r is not None:
                who.append("%d paid consultation%s · %d free revisit%s" % (int(r[0] or 0), "" if int(r[0] or 0) == 1 else "s",
                                                                        int(r[1] or 0), "" if int(r[1] or 0) == 1 else "s"))
                if r[2] is not None or r[3] is not None:
                    who.append("morning %d · evening %d" % (int(r[2] or 0), int(r[3] or 0)))
            if not n and r is None:
                return L("w", "Patients of %s: Docterz's report is not in yet" % dmy(D), href="/finance/console/patients", link="Patients")
            who.append("new = no earlier visit on record")
            return L("g", "Patients: %d seen · %d new · %d returning" % (n, n - back, back), who=" · ".join(who),
                     href="/finance/console/patients", link="Patients")

        def rooms():
            r = con.execute("SELECT xray_count, proc_count FROM clinic_day_revenue WHERE business_date=?", (D,)).fetchone()
            ps = 0
            try:
                ps = int(con.execute("SELECT COUNT(*) FROM physio_session WHERE day=? AND COALESCE(voided_at,'')=''", (D,)).fetchone()[0] or 0)
            except Exception:                                          # noqa: BLE001 -- no physio tables yet
                pass
            if r is None:
                return L("n", "X-rays and procedures of %s: Docterz's report is not in yet · physiotherapy %d session%s" % (dmy(D), ps, "" if ps == 1 else "s"),
                         href="/finance/slips/lists", link="X-ray & procedure lists")
            return L("g", "X-rays %d · procedures %d · physiotherapy %d session%s" % (int(r[0] or 0), int(r[1] or 0), ps, "" if ps == 1 else "s"),
                     href="/finance/slips/lists", link="X-ray & procedure lists")

        piece(lines, "Yesterday's patients", patients)
        piece(lines, "Yesterday's X-rays and procedures", rooms)
        lines.append(dict(L("n", "Calls & WhatsApp of %s" % dmy(D), who="the tracked call list and the WhatsApp inbox", href="/portal/console",
                            link="Call list"), href2="/portal/inbox", link2="WhatsApp inbox"))
        return dict(ok=True, name="Yesterday at a glance", chip=dmy(D), cls="n", word="patients, X-rays, procedures, calls", open=True, lines=lines)
    except Exception as e:                                           # noqa: BLE001 -- never raises: build() has no name for this key
        s1272_say("glance", e)
        return dict(ok=False, name="Yesterday at a glance", chip="not read", cls="n", word="", lines=[unread("Yesterday at a glance", e)])


# ------------------------------------------------------------------------------------------- (6) Sanjeevni
def s1272_sanj(r, cx, con=None):
    seen = cx.get("s1272_topics") or set()
    allx = list(r.get("lines") or [])
    lines = [l for l in allx if not (s1272_topics(l) & seen)]
    dropped = len(allx) - len(lines)
    act, pages, info = [], [], []
    for l in lines:
        lk = str(l.get("link") or "")
        if lk and lk != "open":
            pages.append(l)
        elif l.get("dot") in ("n", "g") or S1272_INFO.search(str(l.get("text") or "")):
            info.append(l)
        else:
            act.append(l)
    act.sort(key=lambda l: 0 if l.get("dot") == "b" else 1)
    out = list(act) if act else [L("g", "Nothing here to act on.")]
    if pages:
        out.append(dict(L("n", "", b="Your Sanjeevni pages — %d" % len(pages), who="each with its own count"), grp="sanj-pages",
                        gshow="Show %d" % len(pages)))
        out.extend(dict(l, ingrp="sanj-pages") for l in s1272_named(pages))
    if info:
        out.append(dict(L("n", "", b="For your information — %d" % len(info), who="nothing to act on"), grp="sanj-info",
                        gshow="Show %d" % len(info)))
        out.extend(dict(l, ingrp="sanj-info") for l in info)
    m = _re1272.search(r"(\d+) reports? due", str(r.get("chip") or ""))
    chip = "%d to act" % len(act) + ((" · %s" % m.group(0)) if m else "")
    word = "%d to act · %d page%s · %d for information" % (len(act), len(pages), "" if len(pages) == 1 else "s", len(info))
    if dropped:
        word += " · %d already in Needs you" % dropped
    tl = cx.get("tile")
    if isinstance(tl, dict):
        tl["sanj_open"] = len(act)
    cls = "b" if any(l.get("dot") == "b" for l in act) else ("w" if (act or m) else "g")
    r = dict(r, lines=[s1437_bare(l) for l in out], chip=chip, cls=cls, word=word, open=False)
    if con is not None and not cx.get("needs_you"):                    # S1437: unread is said first, never 'nothing to act on' in green
        r["lines"][0] = L("n", "The approvals page's list could not be read just now.", href="/finance/approvals", link="Approvals", why=cx.get("needs_you_err") or "not read")
        r.update(chip="not read", cls="n", word="the approvals list could not be read")
    if con is not None and cx.get("needs_you"):                        # S1437: the same lines as coloured bars; unread, the section as it was
        try:
            r = s1437_section(r, con, cx, act, pages, info)
        except Exception as e:                                         # noqa: BLE001
            s1272_say("sanj bars", e)
            r["lines"].insert(0, unread("The Marg reports and the grouped view", e))
    return r


# ---- S1437 (kit S1437_CONSOLE_SANJ_BARS . the Sanjeevni chat S718 . 17-Dec-2026; his 13:14, 13:38, 14:17 and 'go' 15:06) ---------------------------
#  The Sanjeevni section as coloured, collapsed bars: Marg reports first-class (every report, when it came, when it is due), then stock, money,
#  orders, Amir's Marg entries, and his pages with the information. Red = wrong, or stops work; amber = waiting on someone; green = in order;
#  grey = information. The bar with the worst colour stands first; each bar says its most urgent things in one line. Every line opens the page
#  (and the card on it) that owns it. section['bars'] is drawn by owner_console.html; section['lines'] stays as before S1437 for a page without
#  bars. Reads only. Any fault: the section as before S1437, and one grey line says so.
S1437_FOLD = {"reports": "In order", "pages": "Notes"}
S1437_BARS = (("reports", "Marg reports"), ("stock", "Stock and counting"), ("money", "Money and approvals"), ("orders", "Orders, dealers and bills"),
              ("amir", "Marg entries by Amir"))
S1437_AAJ, S1437_FLOWS = "/finance/reports/aaj", "/finance/flows/"
S1437_LOOK, S1437_WAIT = "/finance/stockcheck/#s1073h3", "/finance/stockcheck/#s1073h2"
#  (the line's words, the bar, what it is about, the page, the page's name, red?, the banner's words). The first that fits wins.
S1437_RULES = tuple((re.compile(x[0], re.I),) + x[1:] for x in (
    (r"^(\d+) unrecognised files? refused since (\S+) (\d\d:\d\d)", "reports", "unknown", S1437_AAJ, "Aaj ki reports", True, r"\1 unrecognised refused \3"),
    (r"^Report refused (\S+) (\d\d:\d\d): (\S+)", "reports", "refused", S1437_AAJ, "Aaj ki reports", True, r"\3 refused \1 \2"),
    (r"^Report needed: Marg (.+?)(?: — |$)", "reports", "needed", S1437_WAIT, "Stock check", False, r"\1 needed"),
    (r"^Marg's Stock Register", "reports", "register", None, "Marg watch", False, "Stock Register needed"),
    (r"^Sale report missing for (\d+)", "reports", "salemiss", S1437_AAJ, "Aaj ki reports", True, r"sale report missing for \1"),
    (r"^Closing stock missing for (\d+)", "reports", "stockmiss", S1437_AAJ, "Aaj ki reports", True, r"closing stock missing for \1"),
    (r"^Month-end Stock valuation missing", "reports", "valuation", S1437_FLOWS + "valuation", "Stock valuation", False, "stock valuation not in"),
    (r"^Bill chain", "reports", "chain", S1437_AAJ, "Aaj ki reports", True, "bill numbers missing"),
    (r"^(?:Your )?salt list ", "reports", "salt", S1437_FLOWS + "salt", "Salt list", False, "salt list overdue"),
    (r"^Your monthly Marg lists", "reports", "monthly", "/finance/reports/flows", "Marg reports", False, "monthly lists overdue"),
    (r"Batch Stock not received", "reports", "batch", S1437_FLOWS + "batch", "Batch stock", False, "batch stock not in"),
    (r"^Amir's purchase exports missing", "reports", "purchase", S1437_FLOWS + "purchase-bill", "Purchase report", False, "Amir's purchase reports missing"),
    (r"^Darpan's order sheet refused", "reports", "sheet", S1437_FLOWS + "order-sheet", "Order sheet", True, "order sheet refused"),
    (r"^A sale report asked for again", "reports", "again", S1437_AAJ, "Aaj ki reports", False, "a sale report asked again"),
    (r"^(\d+) Marg reports? pushed", "reports", "pushed", S1437_AAJ, "Aaj ki reports", False, r"\1 not yet in the books"),
    (r"^Below zero: (\d+) items?", "stock", "below", S1437_LOOK, "Stock check", True, r"\1 items below zero, not ordered until counted"),
    (r"^Leakage", "stock", "leak", "/finance/stockcheck/", "Stock check", False, "leakage over budget"),
    (r"^Darpan's counts: (\d+) differ", "stock", "counts", S1437_LOOK, "Stock check", False, r"Darpan's counts: \1 differ"),
    (r"^Self-check: look at (.+)", "stock", "self", S1437_LOOK, "Stock check", False, r"look at \1"),
    (r"^Full count due", "stock", "full", "/finance/stock/page/hub", "Stock checks", False, "full count due"),
    (r"^Expiry watch: (.+)", "stock", "expiry", "/finance/sanjeevni/expiry", "Expiry watch", False, r"\1"),
    (r"^Amir's one-time Marg jobs not done: (\d+) — since \S+ \((\d+) days?\)", "amir", "jobs", "/finance/amir/step/6", "Amir's Marg jobs", False, r"\1 one-time jobs pending \2 days"),
    (r"^Marg entry differs: (.+?)(?: — |$)", "amir", "entry", S1437_WAIT, "Stock check", False, r"\1 differs"),
    (r"^(?:Count #|Count vouchers|Marg voucher number)", "amir", "voucher", S1437_WAIT, "Stock check", False, None),
    (r"^(?:Rename|Orthotic selling rates|Amir's own correction|Amir's salt sheet)", "amir", "sudhar", "/finance/amir/step/6", "Amir's Marg jobs", False, None),
    (r"^Amir's purchase bills unanswered", "amir", "bills", "/finance/purchase/page/scans", "Purchase bills", False, None),
    (r"^Returns waiting for your OK — (\d+) · (₹[\d,]+)", "money", "returns", "/finance/approvals#returnsCard", "Returns", False, r"\1 returns wait for your OK, \2"),
    (r"^(?:Counter returns|\d+ returns?) ", "money", "returns", "/finance/approvals#returnsCard", "Returns", False, None),
    (r"^Bank details to type for (.+?)(?: — |$)", "money", "bankd", "/finance/purchase/page/book", "Phone book", False, r"bank details for \1"),
    (r"^Amir could not find a bill of (.+?) — ", "money", "bankd", "/finance/purchase/page/book", "Phone book", False, r"bank details for \1"),
    (r"^Darpan: (\d+) items?", "money", "word", "/finance/darpan/kal", "Kal ka hisaab", False, r"\1 of Darpan's entries differ"),
    (r"^₹?([\d,]+) owed back to Darpan", "money", "owed", "/finance/darpan/kal", "Kal ka hisaab", False, r"₹\1 owed to Darpan"),
    (r"^Claim for Darpan", "money", "claim", "/finance/darpan/kal", "Kal ka hisaab", False, None),
    (r"Yes Bank (?:statements need|password)", "money", "bankpw", "/finance/packs#d_pw", "Packs", False, "bank statement password needed"),
    (r"^An order of (\S+) to (.+?) was never placed", "orders", "never", "/finance/porders?old=1", "Purchase orders", False, r"\2: order of \1 never placed"),
    (r"^Purchase orders: (.+?)(?: — |$)", "orders", "flow", "/finance/porders/flow", "Purchase orders", False, r"\1"),
    (r"^Bill scan waiting: (\d+) · the oldest (\d+) days?", "orders", "scanwait", "/finance/purchase/page/scans", "Purchase bills", False, r"\1 bill scans waiting, oldest \2 days"),
    (r"^Scan amount", "orders", "scans", "/finance/purchase/page/scans", "Purchase bills", False, None),
))
S1437_BY_TARGET = {"porders": "orders", "weekly": "orders", "scans": "orders", "stock": "stock", "expiry": "stock", "checks-marg": "amir",
                   "checks-kal": "money", "bank": "money", "days": "money", "returns": "money"}
S1437_MONTH = ((re.compile(r"statements? not on the shelf"), "/finance/packs#d_shelf", "Packs shelf"),
               (re.compile(r"month-end checklist for"), "/finance/packs#d_chk", "Packs checklist"))
S1437_PACE = re.compile(r"^(.+?) this month: .+?, (\d+)% above its 90-day pace")
S1437_TAP = re.compile(r"^Goods tapped as arrived on (\S+) from (.+?): no bill scanned")


#  a line no rule names: its button still says which page opens
S1437_NAMES = (("/finance/approvals", "Approvals"), ("/finance/porders", "Purchase orders"), ("/finance/stockcheck", "Stock check"), ("/finance/stock/", "Stock checks"),
               ("/finance/darpan/kal", "Kal ka hisaab"), ("/finance/sanjeevni/expiry", "Expiry watch"), ("/finance/sanjeevni/marg-watch", "Marg watch"),
               ("/finance/sanjeevni/not-in-marg", "Not in Marg"), ("/finance/purchase/page/pay", "Vendor payments"), ("/finance/packs", "Packs"))


def s1437_plain(t):
    return str(t or "").replace("\u2011", "-").strip()


def s1437_day(iso):
    """'2026-12-16...' -> '16-Dec' (a hyphen that never breaks); '' when it is no date."""
    try:
        d = dt.date.fromisoformat(str(iso or "")[:10])
        return "%d\u2011%s" % (d.day, MON[d.month - 1])
    except ValueError:
        return ""


def s1437_month_lines(cx):
    """The two month-end lines of the approvals list, for The month's section. cx says they were taken, so Sanjeevni leaves them out --
    and only then: a month section that failed loses nothing."""
    out = []
    for x in (cx.get("needs_you") or {}).get("lines") or []:
        for rx, href, link in S1437_MONTH:
            if x.get("cls") in ("bad", "warn") and rx.search(str(x.get("text") or "")):
                out.append(L("b" if x.get("cls") == "bad" else "w", str(x["text"]), href=href, link=link))
                break
    cx["s1437_month"] = True
    return out


def s1437_moved(x, cx):
    return bool(cx.get("s1437_month")) and x.get("cls") in ("bad", "warn") and any(rx.search(str(x.get("text") or "")) for rx, _h, _l in S1437_MONTH)


def s1437_reports(con, cx):
    """Every Marg report as one line: [(line, what it is, the banner's words)]. The states are reports_tile's own; the last file of each kind is
    the door's (mi_file); the late mornings are the alerts the server itself sent."""
    import marg_flows as MF                                            # noqa: PLC0415
    import reports_tile as RT                                          # noqa: PLC0415
    now, today = cx["now"], cx["now"].date()
    st = cx.get("s1437_rt") or RT.status(con, today, now)
    late = s1437_hhmm(con, "reports.late_hhmm", "10:00")
    hhmm, out = now.strftime("%H:%M"), []

    def last(fid):
        r = RT._s714_last(con, MF.TYPES[fid]) or {}
        return r if r.get("verdict") == "VERIFIED" else {}

    def add(dot, text, kind, href, link, short="", **k):
        out.append((L(dot, text, href=href, link=link, **k), kind, short))

    def pair(r, name, unit, kind):
        s, day = str(r.get("state") or ""), s1437_day(st.get("due_day"))
        n = re.match(r"\s*(\d+)", str(r.get("count") or ""))
        came = "in %s%s" % ("the night before " if r.get("night_before") else "", r.get("at") or "")
        why = str((r.get("s500") or {}).get("why_en") or "")[:120]
        if s in ("ok", "arrived"):
            add("g", "%s of %s — %s, %s" % (name, day, came, ("correct" + ((" · %s %s" % (n.group(1), unit)) if n else "")) if s == "ok" else "being checked"),
                kind, S1437_AAJ, "Aaj ki reports")
        elif s == "due":
            over = hhmm >= late
            add("b" if over else "n", "%s of %s — %s" % (name, day, ("not in, due by %s" % late) if over else ("expected by %s" % late)), kind, S1437_AAJ,
                "Aaj ki reports", "%s not in" % name.lower())
        else:
            w = {"bad": "wrong, to be taken again", "held": "could not be read (line %s)" % (r.get("line") or "?"), "refused": "refused, to be taken again"}.get(s, s)
            add("b", "%s of %s — %s%s" % (name, day, w, (": " + why) if why else ""), kind, S1437_AAJ, "Aaj ki reports", "%s %s" % (name.lower(), w.split(",")[0]))

    def daily():
        rows = {r.get("key"): r for r in st.get("rows") or []}
        for key, name, unit, kind in (("SALE_BILLWISE", "Bill-wise sale", "bills", "sale"), ("STOCK_CLOSING", "Closing stock", "items", "stock")):
            if key in rows:
                pair(rows[key], name, unit, kind)
            else:
                add("n", "%s: not on today's list" % name, kind, S1437_AAJ, "Aaj ki reports")

    def sheet():
        at = last("order-sheet").get("at") or ""
        told = con.execute("SELECT 1 FROM order_day_watch WHERE day=? AND state='told'", (today.isoformat(),)).fetchone() if s1437_has(con, "order_day_watch") else None
        if at[:10] == today.isoformat():
            add("g", "Order sheet — in today %s" % hm(at), "sheet", S1437_FLOWS + "order-sheet", "Order sheet")
        else:
            add("w" if told else "n", "Order sheet — %s · last %s · daily, Darpan" % ("no order recorded today" if told else "today's not in yet", ("%s %s" % (s1437_day(at), hm(at))) if at else "never"),
                "sheet", S1437_FLOWS + "order-sheet", "Order sheet", "no order recorded today")

    def purchase():
        a, b = last("purchase-bill").get("at") or "", last("purchase-item").get("at") or ""
        due = [r for r in st.get("rows") or [] if str(r.get("key") or "").startswith("PURCHASE_") and r.get("state") != "ok"]
        words = "bill-wise %s, item-wise %s" % tuple(("%s %s" % ("today" if x[:10] == today.isoformat() else s1437_day(x), hm(x))) if x else "never" for x in (a, b))
        bad = [r for r in due if r.get("state") in ("refused", "bad", "held")]
        dot = "b" if bad else ("w" if due else "g" if (a and b) else "w")
        add(dot, "Purchase reports — %s%s" % ("refused today · last good: " if bad else "not in yet from today's visit · last: " if due else "", words), "purchase",
            S1437_FLOWS + "purchase-bill", "Purchase report", "Amir's purchase reports %s" % ("refused" if bad else "not in"))

    def lists():
        names = {"SALT_WISE_ITEM_LIST": ("salt", "Salt-wise item list", "salt", "Salt list"), "CATEGORY_WISE_ITEM_LIST": ("category", "Category-wise list", "category", "Category list"),
                 "ITEM_MASTER": ("items", "List of items", "items", "List of items")}
        for x in st.get("owner_lists") or []:
            if x.get("key") not in names:
                continue
            kind, name, fid, link = names[x["key"]]
            age, lim = x.get("age_days"), int(x.get("limit") or 0)
            every = "weekly" if lim <= 10 else "monthly"
            if age is None:
                add("w", "%s — never received · %s" % (name, every), kind, S1437_FLOWS + fid, link, "%s never received" % link.lower())
            elif age >= lim:
                o = "due today" if age == lim else "overdue by %d day%s" % (age - lim, "" if age - lim == 1 else "s")
                add("w", "%s — %s · last %s · %s" % (name, o, s1437_day(x.get("last")), every), kind, S1437_FLOWS + fid, link, "%s %s" % (link.lower(), o))
            else:
                add("g", "%s — last %s · next by %s" % (name, s1437_day(x.get("last")), s1437_day((today + dt.timedelta(days=lim - age)).isoformat())), kind, S1437_FLOWS + fid, link)

    def monthly():
        for fid, name, who in (("valuation", "Stock valuation", "1 to 7 of each month"), ("batch", "Batch stock", "Amir's first visit of the month")):
            at = last(fid).get("at") or ""
            if at[:7] == today.strftime("%Y-%m"):
                add("g", "%s — in %s · %s" % (name, s1437_day(at), who), fid, S1437_FLOWS + fid, name)
            else:
                over = today.day > 7
                add("w" if over else "n", "%s — %s's not in · last %s · %s" % (name, MON[today.month - 1], s1437_day(at) or "never", who), fid, S1437_FLOWS + fid, name,
                    "%s not in" % name.lower())

    def mornings():
        if not s1437_has(con, "marg_report_alert"):
            return
        ym = today.strftime("%Y-%m")
        rows, tab, never = con.execute("SELECT day, key FROM marg_report_alert WHERE kind='late' AND substr(day,1,7)=? AND key IN ('SALE_BILLWISE','STOCK_CLOSING') ORDER BY day, key",
                                       (ym,)).fetchall(), [], 0
        for d, key in [(r[0], r[1]) for r in rows]:
            c = con.execute("SELECT MIN(substr(replace(received_at,'T',' '),12,5)) FROM mi_file WHERE type=? AND verdict='VERIFIED' AND substr(received_at,1,10)=? "
                            "AND substr(replace(received_at,'T',' '),12,5)>=?", (key, d, late)).fetchone()[0]
            never += 0 if c else 1
            tab.append([s1437_day(d), "Sale" if key == "SALE_BILLWISE" else "Closing stock", c or "not that day"])
        days, n = len({r[0] for r in rows}), today.day - (0 if hhmm >= late else 1)      # this morning counts once its hour has passed
        if not n:
            return
        t = "%s so far — %s" % (MON[today.month - 1], ("late (after %s) on %d of %d mornings · %s" % (late, days, n, ("%d did not come that day" % never) if never else "none missed"))
                                if days else "both in by %s every morning" % late)
        add("n", t, "mornings", S1437_AAJ, "Aaj ki reports", table=dict(head=["day", "report", "came"], rows=tab) if tab else None, tlabel="Show the late mornings")

    for what, fn in (("The daily Marg reports", daily), ("Amir's purchase reports", purchase), ("The order sheet", sheet), ("The Marg lists", lists),
                     ("The monthly Marg reports", monthly), ("The late mornings", mornings)):
        n0 = len(out)
        try:
            fn()
        except Exception as e:                                         # noqa: BLE001 -- one report unread is said; the others stand
            del out[n0:]
            out.append((unread(what, e), "unread", ""))
    return out


def s1437_has(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def s1437_hhmm(con, key, default):
    try:
        v = str(con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()[0]).strip()
        return v if re.fullmatch(r"[0-2]\d:[0-5]\d", v) else default
    except Exception:                                                  # noqa: BLE001 -- no row: reports_watch's own default
        return default


def s1437_called(l):
    if str(l.get("link") or "open") != "open":
        return l
    return dict(l, link=next((n for p, n in S1437_NAMES if str(l.get("href") or "").startswith(p)), "open"))


def s1437_place(l, today):
    """(bar, what it is, the line with its page, the banner's words) for one line of the approvals list."""
    t, tg = s1437_plain(l.get("text")), str(l.get("tg") or "")
    own = l.get("own")
    for rx, bar, kind, href, link, red, short in S1437_RULES:
        m = rx.search(t)
        if m:
            n = dict(l, href=href or own or l.get("href"), link=link)
            if red and not (kind == "unknown" and m.group(2) != "%02d-%02d" % (today.day, today.month)):      # a refused file is red on its own day
                n["dot"] = "b"
            if kind == "owed" and not t.startswith("₹"):
                n["text"] = "₹" + str(n["text"])
            return bar, kind, n, (tidy(m.expand(short)) if short else s1437_short(t))
    bar = S1437_BY_TARGET.get(tg, "money")
    return bar, "", s1437_called(dict(l)), s1437_short(t)


def s1437_short(t):
    s = re.split(r" — | \(|: (?=[A-Z]{3})", t)[0].strip()
    return tidy(s if len(s) <= 64 else s[:62].rsplit(" ", 1)[0] + "…")


def s1437_info(lines):
    """The information lines, the dealers above their pace as one line and the goods tapped without a bill as one line."""
    pace, tap, out = [], [], []
    for l in lines:
        t = s1437_plain(l.get("text"))
        p, g = S1437_PACE.search(t), S1437_TAP.search(t)
        (pace if p else tap if g else out).append((l, p or g))
    res = []
    if len(pace) > 1:
        pace.sort(key=lambda x: -int(x[1].group(2)))
        res.append(dict(L("n", "%d dealers above their 90-day pace this month: %s" % (len(pace), ", ".join("%s %s%%" % (m.group(1), m.group(2)) for _l, m in pace)),
                          href="/finance/porders?old=1", link="Purchase orders")))
    else:
        res.extend(dict(l, dot="n") for l, _m in pace)
    if len(tap) > 1:
        res.append(L("n", "Goods tapped as arrived, no bill scanned, nothing in Marg: %s" % ", ".join("%s (%s)" % (m.group(2).title(), m.group(1)) for _l, m in tap),
                     href="/finance/porders?old=1", link="Purchase orders"))
    else:
        res.extend(l for l, _m in tap)
    for l, _m in out:
        if "Yes Bank statement" in str(l.get("text") or ""):
            l = dict(l, href="/finance/approvals#bankCard", link="Bank card")
        res.append(s1437_called(dict(l, href=l.get("own") or l.get("href"), dot="g" if l.get("dot") == "g" else "n")))
    return res


S1437_RANK = {"b": 0, "w": 1, "g": 2, "n": 3}


def s1437_bars(con, cx, act, pages, info):
    """-> (bars, red, amber, to act, the top words). act: the lines asking for something; pages: his pages; info: the rest."""
    box = {k: [] for k, _n in S1437_BARS}                              # [(line, kind, short)]
    for l in act:
        bar, kind, n, short = s1437_place(l, cx["now"].date())
        box[bar].append((n, kind, short))
    try:
        rep = s1437_reports(con, cx)
    except Exception as e:                                             # noqa: BLE001
        rep = [(unread("The Marg reports", e), "unread", "")]
    said = {}                                                          # what each report's own line says: red or amber
    for l, kind, _s in rep:
        if l.get("dot") in ("b", "w"):
            for k2 in (kind,) + (("monthly",) if kind in ("items", "category") else ()):
                said[k2] = min(said.get(k2, 9), S1437_RANK[l["dot"]])
    box["reports"] = [x for x in box["reports"] if not (x[1] in said and said[x[1]] <= S1437_RANK.get(x[0].get("dot"), 3))]   # never said twice; the redder stands
    box["reports"] += rep
    bars = []
    for i, (k, name) in enumerate(S1437_BARS):
        got = sorted(box[k], key=lambda x: S1437_RANK.get(x[0].get("dot"), 3))
        top = [x for x in got if x[0].get("dot") in ("b", "w")]
        rest = [x[0] for x in got if x[0].get("dot") not in ("b", "w")]
        words, seen = [], set()
        for l, kind, short in top:
            if kind and kind in seen:
                continue
            seen.add(kind)
            same = sum(1 for x in top if kind and x[1] == kind)
            words.append("bank details for %d dealers" % same if kind == "bankd" and same > 1 else short + (" (and %d more)" % (same - 1) if same > 1 else ""))
        more = len(words) - 3
        words = [w for w in words if w][:3] + (["%d more" % more] if more > 0 else [])
        cls = "b" if any(x[0].get("dot") == "b" for x in top) else ("w" if top else "g")
        if any(x[1] == "unread" for x in got) and not top:
            cls = "n"
        banner = " · ".join(words) if top else ("not read just now" if cls == "n" else ("every report is in order" if k == "reports" else "nothing waiting"))
        b = dict(k=k, name=name, cls=cls, n=len(top), banner=banner[:1].upper() + banner[1:], lines=[s1437_clean(x[0]) for x in top])
        if rest:
            b["more"] = dict(label="%s — %d" % (S1437_FOLD.get(k, "More"), len(rest)), lines=[s1437_clean(l) for l in rest])
        bars.append((S1437_RANK[cls], i, b))
    bars = [b for _r, _i, b in sorted(bars, key=lambda x: (x[0], x[1]))]
    acts = sum(b["n"] for b in bars)
    notes = s1437_info(info)
    pg = [s1437_clean(l) for l in s1272_named(pages)]
    bars.append(dict(k="pages", name="Pages and information", cls="n", n=0, banner="%d page%s · %d note%s, nothing to do" % (len(pg), "" if len(pg) == 1 else "s", len(notes), "" if len(notes) == 1 else "s"),
                     lines=pg, **({"more": dict(label="Notes — %d" % len(notes), lines=[s1437_clean(l) for l in notes])} if notes else {})))
    red, amber = sum(1 for b in bars if b["cls"] == "b"), sum(1 for b in bars if b["cls"] == "w")
    return bars, red, amber, acts


def s1437_bare(l):
    return {k: v for k, v in l.items() if k not in ("tg", "own")}


def s1437_clean(l):
    return {k: v for k, v in l.items() if k not in ("tg", "own", "ingrp", "grp", "gshow")}


def s1437_section(r, con, cx, act, pages, info):
    """The section with its bars, its one line when closed and its count. r: the section as before S1437."""
    pages = [l for l in pages if l.get("link") != "Aaj ki reports"]    # the Marg reports have their own bar
    bars, red, amber, acts = s1437_bars(con, cx, act, pages, info)
    bits = [w for w in (("%d red" % red) if red else "", ("%d amber" % amber) if amber else "") if w]
    heads = [b["banner"].split(" · ")[0] for b in bars if b["cls"] == ("b" if red else "w")][:2]
    word = ((" · ".join(bits) + " — " + " · ".join(heads)) if bits else "everything in order")
    m = re.search(r"\d+ already in Needs you", str(r.get("word") or ""))
    if m:
        word += " · " + m.group(0)
    if isinstance(cx.get("tile"), dict):
        cx["tile"]["sanj_open"] = acts
    return dict(r, bars=bars, word=word, chip=("%d to act" % acts) if acts else "clear", cls="b" if red else ("w" if amber else "g"))
# ---- S1437 end ---------------------------------------------------------------------------------------------------------------------------------


# ------------------------------------------------------------------------------------------- (1) the cards and the header
def s1272_sms(con, unit, day):
    import bank_sms as BS                                            # noqa: PLC0415
    p = BS.sms_total_p(con, unit, day)
    if p is None:
        return dict(t="bank SMS: not yet", c="w")
    at = con.execute("SELECT MAX(received_at) FROM bank_sms_settlement WHERE unit=? AND business_date=?", (unit, day)).fetchone()[0]
    return dict(t="SMS UPI %s%s" % (inr(p), (" · %s" % hm(at)) if hm(at) else ""), c="g")


def s1272_mpr(con, unit, day):
    import bank_mpr_status as BM                                     # noqa: PLC0415
    st = BM.mpr_state(con, day, unit=unit)
    s = str(st.get("state") or "")
    at = hm(st.get("applied_at") or st.get("received_at") or "")
    return {"applied": dict(t="MPR email %s" % (at or "in"), c="g"), "late": dict(t="MPR email late · %s" % (at or "in"), c="w"),
            "rejected": dict(t="MPR email refused", c="b"), "no_rows": dict(t="MPR: no UPI that day", c="n"),
            "waiting": dict(t="MPR email: not yet", c="w"), "not_received": dict(t="MPR email: not received", c="b")
            }.get(s, dict(t="MPR: %s" % (s.replace("_", " ") or "not read"), c="n"))


def s1272_pill(fn, *a):
    try:
        return fn(*a)
    except Exception as e:                                           # noqa: BLE001
        return dict(t="not read", c="n", why="%s: %s" % (type(e).__name__, str(e)[:80]))


def s1272_first(name):
    w = str(name or "?").strip().split(" ")[0]
    return w.title() if w.isupper() or w.islower() else w


def s1272_staff(con, cx):
    T, att = cx.get("tile") or {}, cx.get("att")
    late_jobs = int(T.get("wait_flagged") or 0)
    card = dict(k="Staff", st="%d job%s late" % (late_jobs, "" if late_jobs == 1 else "s"), sc="b" if late_jobs else "g", v="–", pills=[],
                href="#s-waiting", wide=True)
    remote = None
    try:
        import escalate as _e1272                                    # noqa: PLC0415
        remote = _e1272.amir_remote(con, cx["today"])
    except Exception:                                                # noqa: BLE001
        remote = None
    if not att:
        card["pills"].append(dict(t="today's punches not read", c="n"))
    else:
        day, usual = att["day"], att.get("usual") or {}
        nowm = cx["now"].hour * 60 + cx["now"].minute
        card["k"] = "Staff · %d of %d in" % (int(day.get("present_count") or 0), int(day.get("total") or 0))
        card["v"] = "In now" if day.get("present") else "Nobody in yet"
        for p in sorted(day.get("present") or [], key=lambda x: x["first"]):
            card["pills"].append(dict(t="%s %s" % (s1272_first(p.get("name")), p["first"].strftime("%H:%M")), c="w" if p.get("late") else "g"))
        for p in day.get("absent") or []:
            nm = s1272_first(p.get("name"))
            if remote is not None and nm.lower() == "amir":
                continue
            u = usual.get(p.get("uid"))
            if u is None or nowm > u[0] + 30:
                card["pills"].append(dict(t="%s — not yet" % nm, c="w"))
    if remote is not None:
        card["pills"].append(dict(t="Amir — remote %s" % remote.strftime("%H:%M"), c="g"))
    names = " ".join(str(p.get("name") or "") for p in (((att or {}).get("day") or {}).get("present") or []) + (((att or {}).get("day") or {}).get("absent") or []))
    if "bhati" not in names.lower():
        card["pills"].append(dict(t="Bhati — no biometric", c="n"))
    return card


def sec_cards(con, cx):
    try:
        T, D, S = cx.get("tile") or {}, cx["clinic_day"], cx["sanj_day"]
        cards = []
        cl = str(T.get("clinic_word") or "").split(" · ")[-1] or "not read"
        cards.append(dict(k="Clinic · %s" % dmy(D), st=cl, sc=T.get("clinic_cls") or "n", v=T.get("clinic") or "–",
                          pills=[s1272_pill(s1272_sms, con, "clinic", D), s1272_pill(s1272_mpr, con, "clinic", D)], href="/finance/clinic/match"))
        sw = str(T.get("sanj_word") or "").split(" · ")[-1] or "not read"
        sv = T.get("sanj") if T.get("sanj") not in (None, "", "–") else "–"
        cards.append(dict(k="Sanjeevni · %s" % dmy(S), st=sw, sc=T.get("sanj_cls") or "n", v=sv,
                          pills=[s1272_pill(s1272_sms, con, "medical", S), s1272_pill(s1272_mpr, con, "medical", S)], href="/finance/approvals"))
        try:
            import clinic_register as CR                             # noqa: PLC0415
            p = CR.physio_row(con, D)
            ps = int(con.execute("SELECT COUNT(*) FROM physio_session WHERE day=? AND COALESCE(voided_at,'')=''", (D,)).fetchone()[0] or 0)
            tot = (int(p["cash_p"] or 0) + int(p["upi_p"] or 0)) if p else 0
            st, sc = (("received", "g") if p["received_at"] else (("not marked received", "w") if tot else ("nothing taken", "n"))) if p else ("nothing entered", "n")
            cards.append(dict(k="Physio · %s" % dmy(D), st=st, sc=sc, v=inr(tot), pills=[dict(t="%d session%s" % (ps, "" if ps == 1 else "s"), c="n")],
                              href="/finance/physio"))
        except Exception as e:                                       # noqa: BLE001
            cards.append(dict(k="Physio", st="not read", sc="n", v="–", pills=[], href="/finance/physio", why=str(e)[:80]))
        try:
            cards.append(s1272_staff(con, cx))
        except Exception as e:                                       # noqa: BLE001
            cards.append(dict(k="Staff", st="not read", sc="n", v="–", pills=[], href="#s-waiting", wide=True, why=str(e)[:80]))
        nn, nl, wf = int(T.get("needs_n") or 0), int(T.get("needs_late") or 0), int(T.get("wait_flagged") or 0)
        head = dict(chips=[dict(t="System: %s" % (T.get("sys_word") or "not read"), c=T.get("sys_cls") or "n", href="#s-system"),
                           dict(t="%d need%s you · %d staff job%s late" % (nn, "s" if nn == 1 else "", wf, "" if wf == 1 else "s"),
                                c="b" if (nl or wf) else ("w" if nn else "g"), href="#s-needs")],
                    refresh="refreshes every 2 min")
        layout = dict(left=list(S1272_LEFT), right=list(S1272_RIGHT), open=list(S1272_OPEN), hide=["cards"])
        lines = [L(c["sc"] if c["sc"] in ("b", "w", "g") else "n", " %s · %s" % (c["v"], c["st"]), b=c["k"],
                   who=" · ".join(p["t"] for p in c["pills"])) for c in cards]
        r = dict(ok=True, name="Summary", chip="", cls="n", word="", open=False, lines=lines, cards=cards, head=head, layout=layout)
    except Exception as e:                                           # noqa: BLE001 -- never raises: build() has no name for this key
        s1272_say("cards", e)
        r = dict(ok=False, name="Summary", chip="not read", cls="n", word="", lines=[unread("The summary cards", e)])
    try:                                                             # was S1277: 'Sources: N of M connected', and Due soon in its place
        if not r.get("head"):
            return r
        up, n, down = cx.get("s1277_sources") or (0, 4, ["the Scan App's due list"])
        total = n + len(S1277_LATER)
        chip = dict(t="Sources: %d of %d connected" % (up, total), c="g" if up == total else "w", href="#s-due",
                    why=("not yet: " + ", ".join(list(down) + list(S1277_LATER))) if (list(down) + list(S1277_LATER)) else "")
        head = dict(r["head"], chips=list(r["head"].get("chips") or [])[:1] + [chip] + list(r["head"].get("chips") or [])[1:])
        lay = dict(r.get("layout") or {})
        right = [k for k in (lay.get("right") or []) if k != "due"]
        right.insert(right.index("glance") + 1 if "glance" in right else len(right), "due")
        lay["right"] = right
        lay["open"] = list(lay.get("open") or []) + (["due"] if "due" not in (lay.get("open") or []) else [])
        return dict(r, head=head, layout=lay)
    except Exception as e:                                           # noqa: BLE001
        print("S1277 cards: %r" % (e,), file=sys.stderr)
        return r


# ---- S1272 end ---------------------------------------------------------------------------------------------------------------------------
# ---- S1273 (kit S1273_REVENUE_TILE_LINE . the parent S690 . 13-Dec-2026 . his FINAL mock-up Gf3dwM8bLqctqmjaw7ZrU5, board PortalTiles; 'Go' 17:23)
#  THE DOCTERZ REVENUE TILE'S LINE: one door, /finance/console/api/revenue-tile (his login alone, the console's own gate), answering for
#  today from 21:45, before that for yesterday -- every day of the week (his 13-Dec word: every day is a working day; a day with no slip
#  and no report reads 'no clinic day'). The alert words follow /root/portal/docterz_missing_alert.py, which says nothing on a Sunday:
#    the consultation report in        -> 'Sat 12-Dec ₹25,400 · report in 20:58'                     (green)
#    his not-sitting mark              -> 'Sat 12-Dec · you were not sitting'                         (grey)
#    no report, and slips were logged  -> 'Mon 14-Dec report not in — 21:45 alert sent'               (red; after 08:15 the next
#                                          morning: '— 08:15 reminder sent'; a Sunday's: 'report not in', no alert named)
#    no report and no slip             -> 'Sun 13-Dec · no clinic day'                                (grey; the alert says nothing either)
#  Read-only: three plain SELECTs on the live database (docterz_export, clinic_day_revenue, slip, clinic_off_day). The portal's own
#  block (S1273 in portal.py) draws it on the tile. Fail-soft: a fault answers ok:false and the tile keeps its own words.
S1273_EVE = (21, 45)
S1273_MORN = (8, 15)


def s1273_now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None)


def s1273_day(now):
    """(the day the tile speaks about, 'evening' | 'morning') -- today from 21:45, else yesterday; Sundays included."""
    today = now.date()
    if (now.hour, now.minute) >= S1273_EVE:
        return today, "evening"
    return today - dt.timedelta(days=1), "morning"


def s1273_line(con, now):
    day, slot = s1273_day(now)
    iso = day.isoformat()
    ex = con.execute("SELECT taken_at, rows, drive_id FROM docterz_export WHERE kind='consultation' AND business_date=? AND status='current' "
                     "ORDER BY id DESC LIMIT 1", (iso,)).fetchone()
    if ex is not None and str(ex[2] or "").startswith("offday:"):
        return dict(line="%s · you were not sitting" % dmy(iso), tone="n", day=iso)
    if ex is not None:
        try:
            rev = con.execute("SELECT total_amount_p FROM clinic_day_revenue WHERE business_date=?", (iso,)).fetchone()
        except sqlite3.Error:
            rev = None
        amt = (" %s" % inr(rev[0])) if (rev is not None and rev[0] is not None) else ""
        return dict(line="%s%s · report in %s" % (dmy(iso), amt, hm(ex[0]) or "?"), tone="g", day=iso)
    try:
        if con.execute("SELECT 1 FROM clinic_off_day WHERE day=?", (iso,)).fetchone():
            return dict(line="%s · you were not sitting" % dmy(iso), tone="n", day=iso)
    except sqlite3.Error:
        pass
    try:
        slips = int(con.execute("SELECT COUNT(*) FROM slip WHERE day=? AND state='ok'", (iso,)).fetchone()[0] or 0)
    except sqlite3.Error:
        slips = None
    if slips == 0:
        return dict(line="%s · no clinic day" % dmy(iso), tone="n", day=iso)
    if day.weekday() == 6:
        told = ""                                                    # the alert says nothing about a Sunday: none is named
    elif slot == "morning" and (now.hour, now.minute) >= S1273_MORN and now.date().weekday() != 6:
        told = " — 08:15 reminder sent"
    else:
        told = " — 21:45 alert sent"
    return dict(line="%s report not in%s" % (dmy(iso), told), tone="b", day=iso)

# ---- S1273 end ---------------------------------------------------------------------------------------------------------------------------
# ---- S1277 (kit S1277_CONSOLE_K3_DUE . the parent S690 . 13-Dec-2026 . K3 of the console build, his FINAL Gf3dwM8bLqctqmjaw7ZrU5) ---------
#  'DUE SOON -- renewals, licences, machines': one more section, under Yesterday at a glance, read from the Scan App's own door
#  /root/assetapp/due_door.py (S1270, d00f29cf) -- loaded by path under a private name the S1079 way (no .pyc, never left in sys.modules),
#  its read() opening assets.db READ-ONLY. Its own rules decide every line (licences, renewals, R&M upkeep, Sukhveer's jobs); this block
#  only draws them: red (past, or a licence inside 30 days) first, then amber (inside its reminder time), then the to-do lines (a
#  follow-up, papers to upload). Each line opens its own Scan App page. A line handed to staff (Sukhveer's jobs) is one grey count line
#  here -- his late ones already reach Needs you (S1245). The top bar gains 'Sources: N of 6 connected' -- the door's four, then GST
#  (packs.py) and NK's lab lines, not yet connected. Fail-soft: the door missing or faulty = one grey line; never an exception.
DUE_PY = _env("CONSOLE_DUE_PY", "/root/assetapp/due_door.py")
S1277_LATER = ()                                                     # the sources still to be connected: none since S1389
S1277_PAGE = (("/finance/lab/activity", "Lab activity"), ("/finance/packs", "GST"),
              ("/scanapp/rm/vehicles", "Vehicles"), ("/scanapp/staff-jobs", "Staff jobs"), ("/scanapp/licences", "Licences"),
              ("/scanapp/renewals", "Renewals"), ("/scanapp/rm", "Repair & maintenance"))
S1277_SRC = {"licences": "Licences", "renewals": "Renewals", "rm": "Repair & maintenance", "staff_jobs": "Staff jobs", "gst": "GST",
             "lab": "The lab's list"}
S1277_KIND = {"licence": "Licence", "renewal": "Renewal", "upkeep": "Upkeep", "followup": "Follow-up", "papers": "Papers",
              "battery_problem": "Battery", "staff_job": "Staff job", "gst": "GST", "lab": "Lab"}


def s1277_door():
    import importlib.util                                            # noqa: PLC0415
    if not os.path.isfile(DUE_PY):
        raise FileNotFoundError(DUE_PY)
    spec = importlib.util.spec_from_file_location("s1277_scanapp_due", DUE_PY)
    if spec is None or spec.loader is None:
        raise ImportError(DUE_PY)
    mod = importlib.util.module_from_spec(spec)
    was = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
        return mod.read(ASSETS_DB, role="owner")
    finally:
        sys.dont_write_bytecode = was


def s1277_link(url):
    u = str(url or "")
    for p, name in S1277_PAGE:
        if u.startswith(p):
            return name
    return "Scan App"


def s1277_when(it):
    d, n = str(it.get("due") or ""), it.get("days")
    if not d or n is None:
        return ""
    n = int(n)
    w = "overdue %d day%s" % (-n, "" if n == -1 else "s") if n < 0 else ("due today" if n == 0 else "%d day%s left" % (n, "" if n == 1 else "s"))
    return "%s · %s" % (dm(d), w)


def s1277_section(out, cx):
    src, more = s1389_lab()                                          # was S1389: + the lab, in the list's own order (red, amber, to do; then by date)
    rank = {"red": 0, "amber": 1, "todo": 2}
    allx = sorted(list(out.get("items") or []) + more, key=lambda x: (rank.get(x.get("state"), 3), x.get("due") or "9999-99-99"))
    out = dict(out, sources=list(out.get("sources") or []) + [src], items=allx)
    srcs = list(out.get("sources") or [])
    up = sum(1 for s in srcs if s.get("ok"))
    cx["s1277_sources"] = (up, len(srcs), [str(s.get("key")) for s in srcs if not s.get("ok")])
    items = [i for i in (out.get("items") or []) if isinstance(i, dict)]
    mine = [i for i in items if not i.get("staff")]
    staff = [i for i in items if i.get("staff")]
    lines = []
    for i in mine:
        st = str(i.get("state") or "")
        bits = [b for b in (s1277_when(i), str(i.get("group") or ""), str(i.get("note") or "")) if b]
        lines.append(L("b" if st == "red" else ("w" if st == "amber" else "n"), str(i.get("what") or ""),
                       b="%s · " % S1277_KIND.get(str(i.get("kind") or ""), str(i.get("kind") or "").title()), who=" · ".join(bits),
                       href=i.get("url") or None, link=s1277_link(i.get("url"))))
    if staff:
        lines.append(L("n", "Handed to staff: %d (%s) — a late one also reaches Needs you" % (len(staff), ", ".join(sorted({
            ", ".join(str(w).title() for w in i.get("who") or []) if isinstance(i.get("who"), list) else str(i.get("who") or "").title()
            for i in staff}))),
            href="/scanapp/staff-jobs", link="Staff jobs"))
    whole = bool(srcs) and up == len(srcs)                         # a source not read is never 'nothing due'
    if not mine:
        lines.insert(0, L("g", "Nothing due in its reminder time.") if whole else
                     L("w", "Only %d of %d sources could be read -- what the others hold is not shown" % (up, len(srcs))))
    for s in srcs:
        if not s.get("ok"):
            lines.append(L("w", "%s could not be read just now." % S1277_SRC.get(str(s.get("key")), str(s.get("key") or "?").replace("_", " ").capitalize()),
                           why=str(s.get("error") or "")[:200]))
    red = sum(1 for i in mine if i.get("state") == "red")
    amb = sum(1 for i in mine if i.get("state") == "amber")
    todo = len(mine) - red - amb
    chip = ("%d due" % (red + amb)) if (red + amb) else ("%d to do" % todo if todo else ("clear" if whole else "%d of %d read" % (up, len(srcs))))
    word = " · ".join(x for x in (("%d red" % red) if red else "", ("%d coming up" % amb) if amb else "", ("%d to do" % todo) if todo else "",
                                  "sources %d of %d" % (up, len(srcs))) if x)
    return dict(ok=True, name="Due soon — renewals, licences, machines", chip=chip, cls="b" if red else ("w" if (amb or not whole) else "g"),
                word=word, open=True, lines=lines)


# ---- S1277 end ---------------------------------------------------------------------------------------------------------------------------
# ---- S1278 (kit S1278_CONSOLE_GST_DUE . the parent S690 . 13-Dec-2026 . his 'gst first' 18:57 IST; K3 of the console build) ------------------
#  GST JOINS 'DUE SOON' as a fifth source: Sanjeevni's CMP-08 (each quarter, due the 18th) and GSTR-4 (each year, due 30 June), exactly as the
#  packs page's own GST box reads them (packs._s1103_view on the copy -- its states, its 'Done', its Hemant line; packs.py is not changed).
#  Shown: a line not marked done that is overdue (red), due from the 7th of its month or open (amber), or not yet open but due within
#  45 days (amber, with the box's own Hemant line). Each opens the GST box on the packs page. When Hemant's number is not set there, the line says so.
#  The top bar's chip now counts GST: 'Sources: 5 of 6' (NK's lab lines still to come). Fail-soft: GST unread = one amber line,
#  the Scan App's lines still shown; never an exception.
S1278_DAYS = 45


def s1278_gst(con, today):
    """(source dict, items) in the due door's own shape, from packs' own GST view."""
    import packs as PK                                               # noqa: PLC0415
    PK._s1103_ensure(con)                                            # on the reading's copy: the GST box's own tables, as its page does
    rows = PK._s1103_view(con, today)
    try:
        hemant = bool(re.sub(r"\D", "", PK._setting(con, "gst.hemant_wa") or ""))
    except Exception:                                                # noqa: BLE001
        hemant = True
    items = []
    for r in rows:
        if r.get("state") in ("done", "done_prov") or r.get("status") in ("done", "prov", "sms"):
            continue
        d = (dt.date.fromisoformat(r["due"]) - dt.date.fromisoformat(today)).days
        st = r.get("status")
        if st == "notdue" and d > S1278_DAYS:
            continue
        note = str(r.get("hemant_words") or "")
        if not hemant:
            note = "Hemant's number is not set on the packs page -- he is not being reminded"
        items.append(dict(source="gst", ref=r.get("key"), kind="gst", what=str(r.get("title") or ""), group="Sanjeevni", due=r["due"], days=d,
                          state="red" if (st == "over" or d < 0) else "amber", who=["manoj"], staff=False, since="",
                          url="/finance/packs#d_gst", note=note))
    return dict(key="gst", ok=True, n=len(items), note="", error=""), items


def sec_due(con, cx):                                    # the Scan App's four sources + GST (the lab joins in s1277_section)
    try:
        try:
            out = s1277_door()
            if not out.get("ok"):
                raise RuntimeError(str(out.get("error") or "the door answered not ok"))
        except Exception as e:                                       # noqa: BLE001 -- the Scan App down: GST still shown, said
            print("S1278 due door: %r" % (e,), file=sys.stderr)
            out = dict(ok=True, sources=[dict(key=k, ok=False, n=0, note="", error="%s: %s" % (type(e).__name__, str(e)[:160]))
                                         for k in ("licences", "renewals", "rm", "staff_jobs")], items=[])
        try:
            src, items = s1278_gst(con, cx["today"])
        except Exception as e:                                       # noqa: BLE001
            src, items = dict(key="gst", ok=False, n=0, note="", error="%s: %s" % (type(e).__name__, str(e)[:160])), []
        rank = {"red": 0, "amber": 1, "todo": 2}
        allx = sorted(list(out.get("items") or []) + items, key=lambda x: (rank.get(x.get("state"), 3), x.get("due") or "9999-99-99", str(x.get("what") or "")))
        r = s1277_section(dict(out, sources=list(out.get("sources") or []) + [src], items=allx), cx)
        return dict(r, name="Due soon — renewals, licences, tax, machines")
    except Exception as e:                                           # noqa: BLE001 -- never raises: build() has no name for this key
        try:
            cx["s1277_sources"] = (0, 5, ["the due list"])
        except Exception:                                            # noqa: BLE001
            pass
        print("S1278 due: %r" % (e,), file=sys.stderr)
        return dict(ok=False, name="Due soon — renewals, licences, tax, machines", chip="not read", cls="n", word="", open=True,
                    lines=[unread("The due list", e)])

# ---- S1278 end ---------------------------------------------------------------------------------------------------------------------------
# ---- S1361 (the parent, S712, 15-Dec-2026; his 11:12): a morning entry answered "nothing happened" after its own day is said here, by name
#      (written inside sec_work since S1424)
# ---- S1361 end ---------------------------------------------------------------------------------------------------------------------------
# ---- S1389 (kit S1389_CONSOLE_LAB_LINE . the parent S716 . 15-Dec-2026 . his words 18:49 and 18:55) -------------------------------------------
#  THE NK LAB JOINS 'DUE SOON' as the sixth and last source, from NK Pathology's own /root/finance/lab_due.py (S1387): read() -> at most ONE
#  line, 'Labmate changes to check today -- N', when today's Labmate changes still wait for his or Dr Bhawna's OK; opening the lab's activity
#  page, which goes back about three months. Earlier days are never counted here; Saran Hospital's bill is not here (his 18:55). A count
#  only: an item naming anything else than its count is NK's to keep out. The top bar then says 'Sources: 6 of 6'. Fail-soft: the lab's list
#  missing or faulty = one amber line, the other five still shown; never an exception.


def s1389_lab():
    """(source dict, items) from NK's own door; a fault = the source ok False, no item."""
    try:
        import lab_due                                               # noqa: PLC0415 -- NK Pathology's file, beside this one
        out = lab_due.read() or {}
        src = next((s for s in (out.get("sources") or []) if isinstance(s, dict) and s.get("key") == "lab"), None)
        if not out.get("ok") or src is None or not src.get("ok"):
            raise RuntimeError(str((src or {}).get("error") or "the lab's door answered not ok"))
        items = [dict(i, source="lab", kind="lab", staff=False) for i in (out.get("items") or []) if isinstance(i, dict) and i.get("what")]
        return dict(key="lab", ok=True, n=len(items), note="", error=""), items
    except Exception as e:                                           # noqa: BLE001
        print("S1389 lab line: %r" % (e,), file=sys.stderr)
        return dict(key="lab", ok=False, n=0, note="", error="%s: %s" % (type(e).__name__, str(e)[:160])), []

# ---- S1389 end ---------------------------------------------------------------------------------------------------------------------------

# ---- S1424 (kit S1424_CONSOLE_FOLD . the parent S727 . 16-Dec-2026 . clean-up step 6) ----------------------------------------------------------
#  Every section above is written ONCE, where its kits had laid 35 re-writes on 16 names; nothing read or shown differs. THE ORDER THE
#  SECTIONS ARE READ IN, once: Today's work before Clinic day (it gives its Docterz lines up), Due soon before the cards (they read its
#  sources), the cards last (they read the figures every section set). build() is the only user. A new section joins HERE.
ORDER = (("needs", sec_needs), ("waiting", sec_waiting), ("month", sec_month), ("work", sec_work), ("money", sec_money), ("glance", sec_glance),
         ("att", sec_att), ("sanj", sec_sanj), ("papers", sec_papers), ("system", sec_system), ("due", sec_due), ("cards", sec_cards))

# ---- S1512_REPORTS_LINK_SHARE (20-Dec-2026, the Sanjeevni chat S742; the owner 11:58 IST: "the link for generating all reports ... a place for
#  it so that I can share it easily") -- one fixed green line first in the Marg reports bar: every report's steps, each page opening without a
#  login, with WhatsApp buttons (the in-app list, /finance/reports/flows). Any fault: the bar as before.
_s1512_reports_before = s1437_reports


def s1437_reports(con, cx):                                                # noqa: F811 -- S1512
    out = _s1512_reports_before(con, cx)
    try:
        out.insert(0, (L("g", "All Marg reports — how to make each one, with Marg's screens · opens without a login · share on WhatsApp",
                         href="/finance/reports/flows", link="All Marg reports"), "flows", ""))
    except Exception:                                                      # noqa: BLE001
        pass
    return out


_s1512_bars_before = s1437_bars


def s1437_bars(con, cx, act, pages, info):                                 # noqa: F811 -- S1512: the line stays in sight when the bar has lines to act on
    bars, red, amber, acts = _s1512_bars_before(con, cx, act, pages, info)
    try:
        for b in bars:
            m = b.get("more") or {}
            hit = [l for l in (m.get("lines") or []) if l.get("href") == "/finance/reports/flows" and l.get("link") == "All Marg reports"]
            if b.get("k") != "reports" or not b.get("lines") or not hit:
                continue
            m["lines"] = [l for l in m["lines"] if l not in hit]
            if m["lines"]:
                m["label"] = re.sub(r"\d+$", str(len(m["lines"])), str(m.get("label") or ""))
            else:
                b.pop("more", None)
            b["lines"] = hit + list(b["lines"])
    except Exception:                                                      # noqa: BLE001
        pass
    return bars, red, amber, acts
# ---- S1512 end ---------------------------------------------------------------------------------------------------------------------------------

if __name__ == "__main__":
    if "--build" in sys.argv:
        sys.exit(_cli(sys.argv))
    raise SystemExit("owner_console.py is mounted by finance_app.py; by hand only: --build --db <finance.db> --out <file>")
