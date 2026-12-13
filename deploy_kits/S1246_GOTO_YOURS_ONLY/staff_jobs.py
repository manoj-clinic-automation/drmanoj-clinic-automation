#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""staff_jobs.py -- S1244_STAFF_JOBS (K3 of the stationery build; Scan App S683, 12-Dec-2026).

The owner's OK 15:30 IST 11-Dec on the mock-up https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK, boards Jobs, Count and Flow
(FINAL: the specification, line by line); his 'Start' 22:08 IST 12-Dec.

WHAT IT IS
    A part of the asset app, mounted from scanapp_home.py's init (one guarded block): if this file is absent or cannot load, the
    app runs exactly as before. It edits no other file. Its own tables (additive, idempotent):
        sj_job       the jobs of a staff login: the three seeded (Monday diesel . the monthly stationery count . battery care)
                     and any the owner adds (a 'tap' job: done with one tap) -- daily, weekly on a day, or monthly by a date
        sj_done      a job done for its period (a day, a week's Monday, or a month)
        sj_diesel    the Monday reading: the genset tank in %
        sj_battery   battery care of a battery place for a month: water, terminals, OK or a problem with his line
    It WRITES into the existing tables exactly as their own pages do, never anything new in them:
        stationery_count   a printed item's monthly count (as stationery.count() writes it: stock before, difference, opening)
        stk_shelf_count    the Lab shelf's count (as S1214's shelf does)
        battery_upkeep     'water' done on a place whose upkeep is inverter water -- the Batteries page's reminder is answered
    Pages (the /scanapp prefix is added by the app's middleware):
        GET  /staff-jobs                 the owner's 'Staff jobs' page (English): due now . late . next; every job with its cadence;
                                         Monday diesel by week; battery care by month; battery problems with 'Seen'; + Add a job;
                                         the switch 'Switch on for Sukhveer'
        GET  /staff-jobs/mine            Sukhveer's 'महीने के काम' (Devanagari, the phone): रोज़ . हर हफ़्ते . हर महीने (1 से 5 तारीख)
        GET  /staff-jobs/ginti           his 'Mahine ki ginti' (the counted items + the Lab shelf); POST saves
        POST /staff-jobs/diesel . /battery . /done        his saves (no confirmation tap; the server checks)
        POST /staff-jobs/switch . /seen . /add . /remove  the owner's
        GET  /staff-jobs/api/line        the morning-list door for the signed-in login: {ok, n, text}. Sukhveer: the jobs due or late
                                         (n 0 while the switch is OFF); the owner: late jobs + open battery problems. Signed out or
                                         not his: no n (the list reads a missing n as 'the door did not answer').
        GET  /staff-jobs/api/tile        the owner's portal tile line: {ok, line, n}
    Who: the owner always. The staff login(s) named in the setting sj.staff (absent = 'sukhveer') only while sj.on is ON (absent =
    OFF); a staff login arrives through the portal as the app's 'reception' user with its own username -- this file's own gate,
    never the reception list. Anyone else: refused, server-side.
    Also: the owner's Batteries page and a place's page carry a box with Sukhveer's open problems (his screen says so); Go to's
    group 4 carries 'Sukhveer's jobs' for the owner.
"""
import datetime
import functools
import json
import re
import sqlite3
import sys
import time

from flask import abort, g, jsonify, redirect, render_template_string, request, url_for
from markupsafe import Markup

VERSION = "S1244"
SWITCH = "sj.on"
SINCE_KEY = "sj.since"                                                # written when the owner switches it on: nothing before it is late
STAFF_KEY = "sj.staff"
STAFF_DEFAULT = "sukhveer"
STAFF_NAME = {"sukhveer": "Sukhveer"}
AR = None
MOUNTED = False
TODAY = None                                                          # the walk sets a made-up day here ('YYYY-MM-DD')
NOW = None                                                            # ... and a made-up clock ('YYYY-MM-DD HH:MM:SS')
OLD = {}
_IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DIESEL_BY = (12, 0)                                                   # the Flow board: 'no Monday diesel by noon' = late
WDAY_HI = ("सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार")
WDAY_EN = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
PLACE_HI = {"gen_inv.generator": "जनरेटर (जेनसेट)", "gen_inv.clinic_inverter": "क्लिनिक का इन्वर्टर", "gen_inv.home_inverter": "घर का इन्वर्टर"}
SHORT_HI = {"diesel": "डीज़ल", "count": "गिनती", "battery": "बैटरी"}

DDL = (
    "CREATE TABLE IF NOT EXISTS sj_job(id INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL, who TEXT NOT NULL DEFAULT 'sukhveer', "
    "title_hi TEXT NOT NULL DEFAULT '', title_en TEXT NOT NULL DEFAULT '', cadence TEXT NOT NULL DEFAULT 'month', wday INTEGER, "
    "by_day INTEGER, kind TEXT NOT NULL DEFAULT 'tap', active INTEGER NOT NULL DEFAULT 1, sort INTEGER NOT NULL DEFAULT 50, "
    "made_by TEXT, made_at TEXT)",
    "CREATE TABLE IF NOT EXISTS sj_done(id INTEGER PRIMARY KEY, job_key TEXT NOT NULL, period TEXT NOT NULL, day TEXT NOT NULL, "
    "by_whom TEXT, at TEXT, note TEXT NOT NULL DEFAULT '')",
    "CREATE INDEX IF NOT EXISTS sj_done_job ON sj_done(job_key, period)",
    "CREATE TABLE IF NOT EXISTS sj_diesel(id INTEGER PRIMARY KEY, day TEXT NOT NULL, pct INTEGER NOT NULL, by_whom TEXT, at TEXT, "
    "voided_at TEXT NOT NULL DEFAULT '', voided_by TEXT NOT NULL DEFAULT '')",
    "CREATE TABLE IF NOT EXISTS sj_battery(id INTEGER PRIMARY KEY, place_id INTEGER NOT NULL, ym TEXT NOT NULL, day TEXT NOT NULL, "
    "water INTEGER NOT NULL DEFAULT 0, terminal INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', "
    "by_whom TEXT, at TEXT, seen_at TEXT NOT NULL DEFAULT '', seen_by TEXT NOT NULL DEFAULT '')",
)
TABLES = ("sj_job", "sj_done", "sj_diesel", "sj_battery")
# (key, cadence, wday, by_day, title_hi, title_en, kind, sort) -- the mock-up's three
SEED = (("diesel", "week", 0, None, "सोमवार सुबह · जनरेटर का डीज़ल", "Monday morning: the genset's diesel (%)", "diesel", 1),
        ("count", "month", None, 5, "स्टेशनरी की गिनती", "The monthly stationery count", "count", 2),
        ("battery", "month", None, 5, "बैटरी की देखभाल", "Battery care: water, terminals, OK or a problem", "battery", 3))
CADENCE_EN = {"day": "every day", "week": "every week", "month": "every month"}
STATE_EN = {"done": "done", "due": "due now", "late": "late", "next": "next"}


# ---------------------------------------------------------------- time (IST; the box runs in UTC)
def now():
    if NOW:
        return datetime.datetime.fromisoformat(NOW)
    if TODAY:
        return datetime.datetime.fromisoformat(TODAY + " 09:00:00")
    return datetime.datetime.now(_IST).replace(tzinfo=None)


def today():
    return now().date()


def now_s():
    return now().strftime("%Y-%m-%d %H:%M:%S")


def dm(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%d-%m")
    except (TypeError, ValueError):
        return str(iso or "")


def dmy(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%d-%m-%Y")
    except (TypeError, ValueError):
        return str(iso or "")


def _last_day(y, m):
    nxt = datetime.date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    return (nxt - datetime.timedelta(days=1)).day


def _ym_add(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]) + k
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return "%04d-%02d" % (y, m)


# ---------------------------------------------------------------- the database's part
def ensure(db):
    for s in DDL:
        try:
            db.execute(s)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    for key, cad, wd, bd, hi, en, kind, sort in SEED:
        db.execute("INSERT OR IGNORE INTO sj_job(key, who, title_hi, title_en, cadence, wday, by_day, kind, active, sort, made_by, made_at) "
                   "VALUES(?,?,?,?,?,?,?,?,1,?,?,?)", (key, STAFF_DEFAULT, hi, en, cad, wd, bd, kind, sort, VERSION, now_s()))
    db.commit()


def ensure_path(path, tries=3):
    for i in range(tries):
        c = None
        try:
            c = sqlite3.connect(path, timeout=10)
            ensure(c)
            return True
        except sqlite3.OperationalError as ex:
            if "locked" not in str(ex).lower() or i == tries - 1:
                raise
            time.sleep(1.0)
        finally:
            if c is not None:
                c.close()
    return False


def _rows(db, sql, args=()):
    try:
        cur = db.execute(sql, args)
        names = [d[0] for d in cur.description]
        return [dict(zip(names, r)) for r in cur.fetchall()]
    except sqlite3.Error:
        return []


def _setting(db, key):
    try:
        r = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if r else None
    except sqlite3.Error:
        return None


def switch_on(db):
    return (_setting(db, SWITCH) or "").strip().lower() in ("1", "on", "yes", "true")


def staff_names(db):
    v = _setting(db, STAFF_KEY)
    names = [x.strip().lower() for x in re.split(r"[,\s]+", v or "") if x.strip()]
    return names or [STAFF_DEFAULT]


def _uname(u):
    try:
        return (u["username"] or "").strip().lower()
    except (IndexError, KeyError, TypeError):
        return ""


def _urole(u):
    try:
        return (u["role"] or "") if u else ""
    except (IndexError, KeyError, TypeError):
        return ""


def _who():
    try:
        u = g.user
        n = _uname(u)
        if n in STAFF_NAME:
            return STAFF_NAME[n]
        return u["display_name"] or u["username"]
    except Exception:                                                # noqa: BLE001
        return ""


def _audit(db, action, detail):
    try:
        db.execute("INSERT INTO desk_audit(at, who, action, detail) VALUES(?,?,?,?)",
                   (now_s(), _who(), action, json.dumps(detail or {}, ensure_ascii=False)[:500]))
    except sqlite3.Error:
        pass


# ---------------------------------------------------------------- the jobs and their state
def jobs(db, who=None):
    return _rows(db, "SELECT * FROM sj_job WHERE active=1" + (" AND who=?" if who else "") + " ORDER BY sort, id", (who,) if who else ())


def period(job, n=None):
    """(key, start datetime, deadline datetime) of the job's period that holds `n`."""
    n = n or now()
    t = n.date()
    cad = job.get("cadence") or "month"
    if cad == "day":
        return t.isoformat(), datetime.datetime.combine(t, datetime.time(0, 0)), datetime.datetime.combine(t, datetime.time(23, 59, 59))
    if cad == "week":
        mon = t - datetime.timedelta(days=t.weekday())
        d = mon + datetime.timedelta(days=int(job.get("wday") or 0) % 7)
        dl = datetime.datetime.combine(d, datetime.time(*DIESEL_BY)) if job.get("kind") == "diesel" else \
            datetime.datetime.combine(d, datetime.time(23, 59, 59))
        return mon.isoformat(), datetime.datetime.combine(d, datetime.time(0, 0)), dl
    ym = t.strftime("%Y-%m")
    bd = min(max(int(job.get("by_day") or 5), 1), _last_day(t.year, t.month))
    return ym, datetime.datetime(t.year, t.month, 1), datetime.datetime(t.year, t.month, bd, 23, 59, 59)


def care_places(db):
    """The battery places Sukhveer looks after: the generator and the inverters (group gen_inv), in the Batteries page's order."""
    return _rows(db, "SELECT * FROM battery_place WHERE grp='gen_inv' AND active=1 ORDER BY sort, id")


def place_hi(p):
    return PLACE_HI.get(p.get("seed_key") or "", p.get("name") or "?")


def care_month(db, ym):
    """{place id: the latest sj_battery row of that month}."""
    out = {}
    for r in _rows(db, "SELECT * FROM sj_battery WHERE ym=? ORDER BY id", (ym,)):
        out[r["place_id"]] = r
    return out


def diesel_week(db, mon):
    end = (datetime.date.fromisoformat(mon) + datetime.timedelta(days=6)).isoformat()
    r = _rows(db, "SELECT * FROM sj_diesel WHERE voided_at='' AND day>=? AND day<=? ORDER BY id DESC LIMIT 1", (mon, end))
    return r[0] if r else None


def done_row(db, key, per):
    r = _rows(db, "SELECT * FROM sj_done WHERE job_key=? AND period=? ORDER BY id DESC LIMIT 1", (key, per))
    return r[0] if r else None


def is_done(db, job, per):
    """(done?, a short word of what was done) for the job's period."""
    kind = job.get("kind")
    if kind == "diesel":
        r = diesel_week(db, per)
        return (True, "%d%% · %s %s" % (r["pct"], WDAY_HI[datetime.date.fromisoformat(r["day"]).weekday()], dm(r["day"]))) if r else (False, "")
    if kind == "battery":
        ps = care_places(db)
        got = care_month(db, per)
        if ps and all(p["id"] in got for p in ps):
            return True, dm(max(got[p["id"]]["day"] for p in ps))
        return False, ""
    r = done_row(db, job["key"], per)
    return (True, dm(r["day"])) if r else (False, "")


def since(db):
    """The moment the owner last switched it on (sj.since): a period that ended before it was never asked of him -- never late."""
    v = _setting(db, SINCE_KEY)
    try:
        return datetime.datetime.fromisoformat(v) if v else None
    except ValueError:
        return None


def _next_start(job, start):
    cad = job.get("cadence") or "month"
    if cad == "day":
        return start + datetime.timedelta(days=1)
    if cad == "week":
        return start + datetime.timedelta(days=7)
    return datetime.datetime(start.year + (start.month == 12), 1 if start.month == 12 else start.month + 1, 1)


def state(db, job, n=None):
    n = n or now()
    per, start, dl = period(job, n)
    done, word = is_done(db, job, per)
    fl = since(db)
    if done:
        st = "done"
    elif fl is not None and dl < fl:                                 # before the switch-on: not asked of him -- the next one
        st, start = "next", _next_start(job, start)
    elif n < start:
        st = "next"
    elif n <= dl:
        st = "due"
    else:
        st = "late"
    return {"job": job, "period": per, "start": start, "deadline": dl, "state": st, "word": word}


def open_problems(db):
    """Battery places whose latest care row says 'problem' and the owner has not marked it seen."""
    out = []
    names = {p["id"]: p for p in _rows(db, "SELECT * FROM battery_place")}
    last = {}
    for r in _rows(db, "SELECT * FROM sj_battery ORDER BY id"):
        last[r["place_id"]] = r
    for pid, r in last.items():
        if r["state"] == "problem" and not r["seen_at"]:
            p = names.get(pid) or {}
            out.append({"id": r["id"], "place_id": pid, "place": p.get("name") or "?", "note": r["note"], "day": dm(r["day"]),
                        "by": r["by_whom"] or "", "owner_only": bool(p.get("owner_only"))})
    return out


def console_line(db):
    """The owner's console 'Needs you' line (read by owner_console.py the S1079 way: this file loaded read-only, the asset database
    opened read-only, no Flask request). '' while the switch is OFF or nothing is late or open."""
    if not switch_on(db):
        return ""
    sm = summary(db)
    parts = []
    if sm["late"]:
        parts.append("%d late (%s)" % (len(sm["late"]), ", ".join(s["job"]["title_en"].split(":")[0] for s in sm["late"])))
    if sm["problems"]:
        parts.append("%d battery problem%s (%s)" % (len(sm["problems"]), "" if len(sm["problems"]) == 1 else "s",
                                                     ", ".join(p["place"] for p in sm["problems"])))
    return ("Sukhveer's jobs: " + " · ".join(parts)) if parts else ""


def summary(db, who=STAFF_DEFAULT):
    sts = [state(db, j) for j in jobs(db, who)]
    return {"states": sts, "late": [s for s in sts if s["state"] == "late"], "due": [s for s in sts if s["state"] == "due"],
            "problems": open_problems(db)}


# ---------------------------------------------------------------- the gates
def _user():
    u = AR.current_user()
    if u:
        g.user = u
    return u


def _is_staff(db, u):
    return _urole(u) != "owner" and _uname(u) in staff_names(db)


OFF_PAGE = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<div style=\"font-family:system-ui,'Noto Sans Devanagari',sans-serif;padding:24px;font-size:17px;color:#1E1E1C\">"
            "यह पेज अभी चालू नहीं है।</div>")


def staff_gate(fn):
    @functools.wraps(fn)
    def w(*a, **k):
        u = _user()
        if not u:
            return redirect(url_for("login", next=request.path))
        db = AR.get_db()
        if _urole(u) == "owner":
            return fn(*a, **k)
        if _is_staff(db, u):
            if not switch_on(db):
                return OFF_PAGE, 403
            return fn(*a, **k)
        abort(403)
    return w


def owner_gate(fn):
    @functools.wraps(fn)
    def w(*a, **k):
        u = _user()
        if not u:
            return redirect(url_for("login", next=request.path))
        if _urole(u) != "owner":
            abort(403)
        return fn(*a, **k)
    return w


# ---------------------------------------------------------------- Sukhveer's page (Devanagari, the phone)
MSG_HI = {"diesel": "डीज़ल सेव हो गया।", "count": "गिनती सेव हो गई।", "battery": "बैटरी सेव हो गई।", "done": "हो गया — सेव हो गया।",
          "e_pct": "डीज़ल 0 से 100 के बीच लिखो। कुछ सेव नहीं हुआ।", "e_note": "\"समस्या\" के लिए एक लाइन लिखो। कुछ सेव नहीं हुआ।",
          "e_place": "यह बैटरी लिस्ट में नहीं है। कुछ सेव नहीं हुआ।", "e_job": "यह काम लिस्ट में नहीं है।"}

STAFF_HEAD = """<!doctype html><html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{title}}</title><style>
body{margin:0;background:#F4F5F7;font-family:Inter,'Noto Sans Devanagari',system-ui,sans-serif;color:#1E1E1C;font-size:16px}
.w{max-width:430px;margin:0 auto;box-sizing:border-box;padding:18px 16px 28px}
h1{margin:0 0 2px;font-size:22px;color:#1F3A68}.sub{margin:0 0 14px;font-size:14px;color:#5A5A55}
.sec{font-size:13px;font-weight:700;color:#5A5A55;letter-spacing:.03em;margin:14px 0 6px}
.card{background:#FFFFFF;border-radius:10px;padding:14px;margin-bottom:12px}.card.ok{background:#E6F2EE}
.big{font-weight:700;font-size:17px;color:#1F3A68}.m{font-size:14px;color:#5A5A55}
.late{font-size:13px;color:#8F2D0E;font-weight:600}.done{font-size:14px;color:#1f6b3a;font-weight:600}
.btn{width:100%;height:48px;margin-top:10px;background:#1F3A68;color:#FFFFFF;border:0;border-radius:8px;font-weight:700;font-size:16px}
.msg{border-radius:8px;padding:10px 12px;font-size:15px;margin-bottom:10px}.msg.g{background:#E6F2EE;color:#1f6b3a}.msg.r{background:#FBE9E4;color:#8F2D0E}
input[type=number],input[inputmode=numeric]{height:48px;font-size:20px;text-align:center;border:1px solid #B8BEC8;border-radius:8px}
</style></head><body><div class=w>"""

MINE_TPL = STAFF_HEAD + """<h1>महीने के काम</h1>
<p class=sub>{{name}} · आज: {{wday}} {{today}}</p>
{% if msg %}<div class="msg {{'r' if bad else 'g'}}">{{msg}}</div>{% endif %}
<div style="background:#E8EEF7;border-radius:8px;padding:8px 12px;font-size:13px;color:#1F3A68;margin-bottom:4px">याद: जिस दिन काम है, उस सुबह आपकी लिस्ट में सबसे ऊपर आएगा — हो जाने तक।</div>
<div class=sec>रोज़</div>
{% for s in daily %}{{tapcard(s)}}{% else %}<div style="font-size:14px;color:#5A5A55;padding:4px 2px">अभी कोई रोज़ का काम नहीं</div>{% endfor %}
<div class=sec>हर हफ़्ते</div>
{% for s in weekly %}{% if s.job.kind == 'diesel' %}
<div class="card{{' ok' if s.state == 'done'}}" id=diesel>
<div class=big>{{s.job.title_hi}}</div>
<div class=m style="margin:4px 0 10px">टंकी में कितने percent डीज़ल है, लिखो</div>
{% if s.state == 'done' %}<div class=done>✓ इस हफ़्ते: {{s.word}}</div>{% elif s.state == 'late' %}<div class=late>देर हो गई — आज ही लिखो</div>{% endif %}
<form method=post action="{{url_for('s1244_diesel')}}"><label style="display:flex;align-items:center;gap:8px;font-size:16px;margin-top:6px"><input name=pct inputmode=numeric pattern="[0-9]*" aria-label="डीज़ल percent" style="width:90px" required> %</label>
<button class=btn>सेव करो</button></form></div>
{% else %}{{tapcard(s)}}{% endif %}{% else %}<div style="font-size:14px;color:#5A5A55;padding:4px 2px">अभी कोई हफ़्ते का काम नहीं</div>{% endfor %}
<div class=sec>हर महीने (1 से 5 तारीख)</div>
{% for s in monthly %}{% if s.job.kind == 'count' %}
<a href="{{url_for('s1244_ginti')}}" style="display:block;text-decoration:none;background:{{'#E6F2EE' if s.state == 'done' else '#FFF4E5'}};border-radius:10px;padding:14px;margin-bottom:12px;font-weight:700;font-size:17px;color:{{'#1f6b3a' if s.state == 'done' else '#6B4A12'}}">{{s.job.title_hi}} ›{% if s.state == 'done' %}<span style="display:block;font-size:14px;font-weight:600">✓ इस महीने हो गई ({{s.word}})</span>{% elif s.state == 'late' %}<span class=late style="display:block">देर हो गई</span>{% endif %}</a>
{% elif s.job.kind == 'battery' %}
<div style="background:{{'#E6F2EE' if s.state == 'done' else '#FFFFFF'}};border-radius:10px;overflow:hidden;margin-bottom:12px" id=battery>
<div style="background:#1F3A68;color:#FFFFFF;padding:10px 14px;font-weight:700;font-size:17px">{{s.job.title_hi}}</div>
<div style="padding:4px 14px 10px"><div style="font-size:13px;color:#5A5A55;padding:6px 0 2px">पानी भरो · टर्मिनल साफ़ करो · फिर ठीक या समस्या</div>
{% if s.state == 'late' %}<div class=late>देर हो गई</div>{% endif %}
{% for p in places %}<form method=post action="{{url_for('s1244_battery')}}" style="padding:8px 0;border-bottom:1px solid #ECEEF1" class=bt><input type=hidden name=place value="{{p.id}}">
<div style="font-weight:600;font-size:15px;margin-bottom:4px">{{p.hi}}{% if p.mark %} <span style="font-weight:600;font-size:13px;color:{{'#1f6b3a' if p.mark.state == 'ok' else '#8F2D0E'}}">· {{'✓ ठीक' if p.mark.state == 'ok' else 'समस्या'}} {{p.mark_day}}</span>{% endif %}</div>
{% if p.mark and p.mark.state == 'problem' %}<div style="font-size:13px;color:#8F2D0E;margin-bottom:4px">{{p.mark.note}}</div>{% endif %}
<div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;font-size:13px">
<label style="display:flex;align-items:center;justify-content:center;gap:3px;height:40px;border:1px solid #B8BEC8;border-radius:6px"><input type=checkbox name=water value=1>पानी</label>
<label style="display:flex;align-items:center;justify-content:center;gap:3px;height:40px;border:1px solid #B8BEC8;border-radius:6px"><input type=checkbox name=terminal value=1>टर्मिनल</label>
<button name=state value=ok style="height:40px;border:2px solid #1f6b3a;background:#FFFFFF;color:#1f6b3a;border-radius:6px;font-weight:600;font-size:13px">ठीक</button>
<button name=state value=problem class=pb style="height:40px;border:2px solid #8F2D0E;background:#FFFFFF;color:#8F2D0E;border-radius:6px;font-weight:600;font-size:13px">समस्या</button></div>
<div class=note style="display:none;margin-top:6px"><input name=note maxlength=200 placeholder="समस्या एक लाइन में" style="width:100%;box-sizing:border-box;height:44px;font-size:15px;border:1px solid #B8BEC8;border-radius:8px;padding:0 10px">
<button name=state value=problem style="width:100%;height:44px;margin-top:6px;background:#8F2D0E;color:#FFFFFF;border:0;border-radius:8px;font-weight:700;font-size:15px">समस्या सेव करो</button></div>
</form>{% else %}<div style="font-size:14px;color:#5A5A55;padding:6px 0">कोई बैटरी लिस्ट में नहीं।</div>{% endfor %}
<div style="font-size:12px;color:#5A5A55;margin-top:8px">"समस्या" पर एक लाइन लिखो — डॉक्टर साहब के बैटरी पेज पर दिखेगी।</div></div></div>
{% else %}{{tapcard(s)}}{% endif %}{% endfor %}
<div style="font-size:13px;color:#5A5A55">काम हो जाने पर कार्ड हरा हो जाता है।</div>
</div>
<script>
document.querySelectorAll('form.bt').forEach(function(f){var b=f.querySelector('button.pb'),n=f.querySelector('.note');
b.addEventListener('click',function(e){var t=n.querySelector('input');if(n.style.display==='none'||!t.value.trim()){e.preventDefault();n.style.display='block';t.focus();}});});
</script></body></html>"""

TAP_TPL = """<div class="card{{' ok' if s.state == 'done'}}"><div class=big>{{s.job.title_hi}}</div>
{% if s.state == 'done' %}<div class=done style="margin-top:6px">✓ हो गया ({{s.word}})</div>{% else %}{% if s.state == 'late' %}<div class=late style="margin-top:4px">देर हो गई</div>{% endif %}
<form method=post action="{{url_for('s1244_done')}}"><input type=hidden name=job value="{{s.job.key}}"><button class=btn>हो गया</button></form>{% endif %}</div>"""

GINTI_TPL = STAFF_HEAD.replace('<html lang="hi">', '<html lang="hi-Latn">') + """<p style="margin:0 0 8px;font-size:14px"><a href="{{url_for('s1244_mine')}}" style="color:#1F3A68">‹ महीने के काम</a></p>
<h1>Mahine ki ginti</h1>
<p class=sub style="margin-bottom:10px">{{month}} — stock लिखिए</p>
{% if msg %}<div class="msg r">{{msg}}</div>{% endif %}
<form method=post action="{{url_for('s1244_ginti')}}">
<div style="background:#FFFFFF;border-radius:10px;padding:6px 12px;margin-bottom:12px">
{% for r in rows %}<label style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:5px 0;border-bottom:1px solid #ECEEF1"><span style="font-size:15px;line-height:1.25">{{r.name}}<span style="display:block;font-size:12px;color:#5A5A55">{{r.hint}}</span></span><input name="{{r.field}}" value="{{r.val}}" inputmode=numeric style="width:76px;height:40px;font-size:17px"></label>
{% else %}<div style="padding:8px 0;color:#5A5A55">Ginti ke liye koi item nahi.</div>{% endfor %}
</div>
<button style="width:100%;height:54px;font-size:18px;font-weight:700;color:#FFFFFF;background:#1F3A68;border:0;border-radius:10px">Ginti save karo</button>
</form>
<p style="margin:10px 0 0;font-size:13px;color:#5A5A55">जो चीज़ नहीं गिनी, उसका बॉक्स खाली छोड़ो।</p>
</div></body></html>"""


def _st():
    return sys.modules.get("stationery")


def _bt():
    return sys.modules.get("batteries")


def _place_view(db, ym):
    got = care_month(db, ym)
    out = []
    for p in care_places(db):
        m = got.get(p["id"])
        out.append({"id": p["id"], "hi": place_hi(p), "mark": m, "mark_day": dm(m["day"]) if m else ""})
    return out


def page_mine():
    db = AR.get_db()
    u = g.user
    who = _uname(u) if _is_staff(db, u) else STAFF_DEFAULT
    sts = [state(db, j) for j in jobs(db, who)]
    code = request.args.get("m") or request.args.get("e") or ""
    t = today()

    def tapcard(s):
        return Markup(render_template_string(TAP_TPL, s=s))
    return render_template_string(MINE_TPL, title="महीने के काम", name=STAFF_NAME.get(who, who.title()), wday=WDAY_HI[t.weekday()],
                                  today=t.strftime("%d-%m"), msg=MSG_HI.get(code, ""), bad=bool(request.args.get("e")),
                                  daily=[s for s in sts if s["job"]["cadence"] == "day"],
                                  weekly=[s for s in sts if s["job"]["cadence"] == "week"],
                                  monthly=[s for s in sts if s["job"]["cadence"] == "month"],
                                  places=_place_view(db, t.strftime("%Y-%m")), tapcard=tapcard)


def _back(code, bad=False, anchor=""):
    return redirect(url_for("s1244_mine", **({"e": code} if bad else {"m": code})) + anchor)


def post_diesel():
    db = AR.get_db()
    v = (request.form.get("pct") or "").strip().rstrip("%").strip()
    if not re.fullmatch(r"\d{1,3}", v) or int(v) > 100:
        return _back("e_pct", True, "#diesel")
    t = today()
    db.execute("INSERT INTO sj_diesel(day, pct, by_whom, at) VALUES(?,?,?,?)", (t.isoformat(), int(v), _who(), now_s()))
    mon = (t - datetime.timedelta(days=t.weekday())).isoformat()
    db.execute("INSERT INTO sj_done(job_key, period, day, by_whom, at, note) VALUES('diesel',?,?,?,?,?)", (mon, t.isoformat(), _who(), now_s(), "%s%%" % v))
    _audit(db, "s1244_diesel", {"pct": int(v)})
    db.commit()
    return _back("diesel", anchor="#diesel")


def post_battery():
    db = AR.get_db()
    f = request.form
    try:
        pid = int(f.get("place") or 0)
    except ValueError:
        pid = 0
    p = next((x for x in care_places(db) if x["id"] == pid), None)
    if p is None:
        return _back("e_place", True, "#battery")
    st_ = "problem" if f.get("state") == "problem" else "ok"
    note = re.sub(r"\s+", " ", f.get("note") or "").strip()[:200]
    if st_ == "problem" and len(note) < 2:
        return _back("e_note", True, "#battery")
    t = today()
    water, term = (1 if f.get("water") else 0), (1 if f.get("terminal") else 0)
    db.execute("INSERT INTO sj_battery(place_id, ym, day, water, terminal, state, note, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
               (pid, t.strftime("%Y-%m"), t.isoformat(), water, term, st_, note if st_ == "problem" else "", _who(), now_s()))
    if water and (p.get("upkeep") or "") == "water":                 # the Batteries page's 'Inverter water' reminder is answered
        if not db.execute("SELECT 1 FROM battery_upkeep WHERE place_id=? AND kind='water' AND done_on=?", (pid, t.isoformat())).fetchone():
            db.execute("INSERT INTO battery_upkeep(place_id, kind, done_on, by_whom, at) VALUES(?,?,?,?,?)", (pid, "water", t.isoformat(), _who(), now_s()))
    _audit(db, "s1244_battery", {"place": pid, "state": st_, "water": water, "terminal": term})
    db.commit()
    return _back("battery", anchor="#battery")


def post_done():
    db = AR.get_db()
    key = (request.form.get("job") or "").strip()
    j = next((x for x in jobs(db) if x["key"] == key and x["kind"] == "tap"), None)
    if j is None:
        return _back("e_job", True)
    per = period(j)[0]
    if not done_row(db, key, per):
        db.execute("INSERT INTO sj_done(job_key, period, day, by_whom, at) VALUES(?,?,?,?,?)", (key, per, today().isoformat(), _who(), now_s()))
        _audit(db, "s1244_done", {"job": key, "period": per})
        db.commit()
    return _back("done")


# ---------------------------------------------------------------- the count screen
def ginti_rows(db):
    st = _st()
    if st is None:
        return []
    items = {i["id"]: i for i in st.item_rows(db, active_only=True)}
    meta = st.s1214_meta(db)
    last = {}
    for r in _rows(db, "SELECT item_id, counted FROM stationery_count ORDER BY ts, id"):
        last[r["item_id"]] = r["counted"]
    out = []
    order = {"clinic": 0, "xray": 1, "lab": 2}
    cnt = [i for i in items.values() if st._s1214_kind(meta, i["id"])[0] == "counted"]
    cnt.sort(key=lambda i: (order.get(st._s1214_kind(meta, i["id"])[1], 3), st._s1214_kind(meta, i["id"])[3] or 9999, i["name"].lower()))
    for i in cnt:
        unit = (i.get("unit") or "").strip()
        h = ("pichhla stock %s" % _n(last[i["id"]])) if i["id"] in last else "pehli ginti"
        out.append({"field": "c%d" % i["id"], "name": i["name"], "hint": h + ((" · " + unit) if unit else ""), "val": ""})
    shelf_last = {}
    for r in _rows(db, "SELECT item_id, counted FROM stk_shelf_count WHERE place='lab' ORDER BY ts, id"):
        shelf_last[r["item_id"]] = r["counted"]
    for s in _rows(db, "SELECT * FROM stk_shelf WHERE place='lab' ORDER BY rowid"):
        it = items.get(s["item_id"])
        if it is None:
            continue
        h = ("pichhla stock %s" % _n(shelf_last[it["id"]])) if it["id"] in shelf_last else "pehli ginti"
        out.append({"field": "s%d" % it["id"], "name": (s.get("label") or it["name"]) + " · Lab", "hint": h, "val": ""})
    return out


def _n(x):
    try:
        return str(int(x)) if abs(float(x) - round(float(x))) < 1e-9 else ("%g" % float(x))
    except (TypeError, ValueError):
        return str(x)


def page_ginti():
    db = AR.get_db()
    rows = ginti_rows(db)
    msg = ""
    if request.method == "POST":
        got_c, got_s, bad = {}, {}, ""
        fields = {r["field"] for r in rows}
        for r in rows:
            r["val"] = (request.form.get(r["field"]) or "").strip()
        for k, v in request.form.items():
            v = (v or "").strip()
            if k not in fields or not v:
                continue
            if not re.fullmatch(r"\d{1,6}(\.\d{1,2})?", v):
                bad = bad or v
                continue
            (got_c if k[0] == "c" else got_s)[int(k[1:])] = float(v)
        if bad:
            msg = "“%s” number nahi hai — kuch save nahi hua." % bad[:20]
        elif not got_c and not got_s:
            msg = "Kuch likha nahi — kuch save nahi hua."
        else:
            save_count(db, got_c, got_s)
            return _back("count")
    t = today()
    return render_template_string(GINTI_TPL, title="Mahine ki ginti", month=t.strftime("%B %Y"), rows=rows, msg=msg)


def save_count(db, got_c, got_s):
    """The counted items as stationery.count() writes them (stock before, difference, opening on the first count); the Lab shelf as
    S1214's shelf does; then the month's job done. One commit."""
    st = _st()
    t = today()
    ts = time.time()
    book = st.stock_book(db) if st is not None else {}
    for iid, n in sorted(got_c.items()):
        had = db.execute("SELECT 1 FROM stationery_count WHERE item_id=? LIMIT 1", (iid,)).fetchone() is not None
        before = book.get(iid, {"stock": 0.0})["stock"]
        db.execute("INSERT INTO stationery_count(item_id, counted, stock_before, diff, opening, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?,?,?)",
                   (iid, n, before, n - before, 0 if had else 1, t.isoformat(), ts, _who(), now_s()))
    for iid, n in sorted(got_s.items()):
        db.execute("INSERT INTO stk_shelf_count(item_id, place, counted, day, ts, by_whom, at) VALUES(?,?,?,?,?,?,?)",
                   (iid, "lab", n, t.isoformat(), ts, _who(), now_s()))
    ym = t.strftime("%Y-%m")
    if not done_row(db, "count", ym):
        db.execute("INSERT INTO sj_done(job_key, period, day, by_whom, at, note) VALUES('count',?,?,?,?,?)",
                   (ym, t.isoformat(), _who(), now_s(), "%d items" % (len(got_c) + len(got_s))))
    _audit(db, "s1244_count", {"items": sorted(got_c), "shelf": sorted(got_s)})
    db.commit()


# ---------------------------------------------------------------- the owner's page
OWNER_TPL = """<style>
#s1244{font-size:15px;color:#1E1E1C}#s1244 h2{font-size:18px;color:#1F3A68;margin:18px 0 6px}
#s1244 .box{background:#FFFFFF;border:1px solid #D9DCE1;border-radius:10px;padding:8px 14px 12px;margin-bottom:12px;overflow-x:auto}
#s1244 table{width:100%;border-collapse:collapse;font-size:14px}#s1244 th{text-align:left;font-weight:600;color:#4A4A45;padding:6px 8px;border-bottom:1px solid #D9DCE1;background:none;white-space:nowrap}
#s1244 td{padding:6px 8px;border-bottom:1px solid #ECEEF1;vertical-align:top}#s1244 .chip{padding:2px 9px;border-radius:10px;font-size:13px;font-weight:600}
#s1244 .done{background:#E6F2EE;color:#1f6b3a}#s1244 .due{background:#E8EEF7;color:#1F3A68}#s1244 .late{background:#FBE9E4;color:#8F2D0E}#s1244 .next{background:#F1F2F4;color:#5A5A55}
#s1244 .m{color:#5A5A55;font-size:13px}#s1244 button{cursor:pointer}
</style>
<div id=s1244>
<h1 style="margin:0 0 4px;font-size:26px;color:#1F3A68">Staff jobs — Sukhveer</h1>
<p class=m style="margin:0 0 10px">His monthly count, battery care and the Monday diesel. A job shows at the top of his morning list on its day until it is done; a late job or a battery problem comes to your console.</p>
<div class=box style="display:flex;flex-wrap:wrap;align-items:center;gap:10px;justify-content:space-between">
<div>{% if on %}<b style="color:#1f6b3a">On for Sukhveer</b> <span class=m>— his page and his morning line are live.</span>{% else %}<b style="color:#8a4b00">Off for Sukhveer</b> <span class=m>— nothing reaches him yet; you can open his screen below.</span>{% endif %}</div>
<form method=post action="{{url_for('s1244_switch')}}" style="margin:0"><input type=hidden name=to value="{{'off' if on else 'on'}}"><button style="padding:8px 14px;border-radius:8px;border:1px solid #1F3A68;background:{{'#FFFFFF' if on else '#1F3A68'}};color:{{'#1F3A68' if on else '#FFFFFF'}};font-weight:600">{{'Switch off' if on else 'Switch on for Sukhveer'}}</button></form>
</div>
<p style="margin:0 0 6px;font-size:14px"><a href="{{url_for('s1244_mine')}}">His screen ›</a> · <a href="{{url_for('s1244_ginti')}}">His count screen ›</a>{% if stat_url %} · <a href="{{stat_url}}">Stationery ›</a>{% endif %}{% if bat_url %} · <a href="{{bat_url}}">Batteries ›</a>{% endif %}</p>
{% if problems %}<h2 style="color:#8F2D0E">Battery problems ({{problems|length}})</h2><div class=box>
{% for p in problems %}<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;padding:6px 0;border-bottom:1px solid #ECEEF1"><div><b>{{p.place}}</b> <span class=m>{{p.day}} · {{p.by}}</span><div>{{p.note}}</div></div>
<form method=post action="{{url_for('s1244_seen')}}" style="margin:0"><input type=hidden name=row value="{{p.id}}"><button style="padding:6px 12px;border-radius:8px;border:1px solid #1f6b3a;background:#FFFFFF;color:#1f6b3a;font-weight:600">Seen — being fixed</button></form></div>{% endfor %}</div>{% endif %}
<h2>Due now · late · next</h2><div class=box><table><tr><th>Job</th><th>How often</th><th>Now</th><th>This period</th><th></th></tr>
{% for s in states %}<tr><td>{{s.job.title_en}}<div class=m>{{s.job.title_hi}}</div></td><td>{{often(s.job)}}</td><td><span class="chip {{s.state}}">{{state_en[s.state]}}</span></td>
<td>{% if s.state == 'done' %}{{s.word}}{% elif s.state == 'next' %}from {{s.start.strftime('%d-%m')}}{% else %}by {{s.deadline.strftime('%d-%m %H:%M')}}{% endif %}</td>
<td>{% if s.job.kind == 'tap' %}<form method=post action="{{url_for('s1244_remove')}}" style="margin:0"><input type=hidden name=job value="{{s.job.key}}"><button style="border:0;background:none;color:#8F2D0E;font-size:13px">Remove</button></form>{% endif %}</td></tr>
{% endfor %}</table></div>
<h2>Monday diesel by week</h2><div class=box><table><tr><th>Week of</th><th>Tank</th><th>Saved</th></tr>
{% for w in weeks %}<tr><td>{{w.mon}}</td><td>{% if w.r %}<b>{{w.r.pct}}%</b>{% else %}<span style="color:#8F2D0E">— not saved</span>{% endif %}</td><td class=m>{% if w.r %}{{w.r.day_w}} · {{w.r.by_whom}}{% endif %}</td></tr>{% endfor %}</table>
<p class=m style="margin:6px 0 0">Late when not saved by Monday noon. Refills stay on <a href="{{fuel_url}}">Genset diesel</a>.</p></div>
<h2>Battery care by month</h2><div class=box><table><tr><th>Battery</th>{% for ym in yms %}<th>{{ym.word}}</th>{% endfor %}</tr>
{% for p in care %}<tr><td>{{p.name}}</td>{% for c in p.cells %}<td>{% if not c %}<span class=m>—</span>{% elif c.state == 'ok' %}<span style="color:#1f6b3a">OK</span> <span class=m>{{c.d}}{% if c.water %} · water{% endif %}{% if c.terminal %} · terminals{% endif %}</span>{% else %}<span style="color:#8F2D0E">Problem</span> <span class=m>{{c.d}}</span><div style="font-size:13px">{{c.note}}</div>{% endif %}</td>{% endfor %}</tr>
{% else %}<tr><td colspan=4 class=m>No generator or inverter on the Batteries page.</td></tr>{% endfor %}</table></div>
<h2>Monthly count</h2><div class=box><p style="margin:4px 0">{% if counts %}Last saved: {% for c in counts %}<b>{{c.when}}</b> ({{c.note}}){{', ' if not loop.last}}{% endfor %}{% else %}Not yet saved through his screen.{% endif %}</p>
<p class=m style="margin:4px 0 0">His count goes straight into the Stationery page's monthly counts and the Lab shelf.</p></div>
<h2>+ Add a job</h2><div class=box><form method=post action="{{url_for('s1244_add')}}" style="display:grid;gap:8px;max-width:560px">
<label>What he sees (Hindi) <input name=title_hi required maxlength=80 style="width:100%;box-sizing:border-box;padding:7px"></label>
<label>For you (English) <input name=title_en maxlength=120 style="width:100%;box-sizing:border-box;padding:7px"></label>
<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center"><select name=cadence style="padding:7px"><option value=month>Every month</option><option value=week>Every week</option><option value=day>Every day</option></select>
<label>by date <input name=by_day type=number min=1 max=28 value=5 style="width:64px;padding:6px"></label>
<label>on <select name=wday style="padding:6px">{% for w in wdays %}<option value="{{loop.index0}}">{{w}}</option>{% endfor %}</select></label></div>
<p class=m style="margin:0">Monthly: done between the 1st and the date. Weekly: on the day chosen. He taps 'हो गया' when it is done.</p>
<button style="justify-self:start;padding:8px 16px;border-radius:8px;border:0;background:#1F3A68;color:#FFFFFF;font-weight:600">Add the job</button></form></div>
</div>"""


def _often(j):
    if j["cadence"] == "week":
        return "every %s" % WDAY_EN[int(j.get("wday") or 0) % 7] + (", by noon" if j["kind"] == "diesel" else "")
    if j["cadence"] == "month":
        return "every month, 1st – %s" % _ordinal(int(j.get("by_day") or 5))
    return "every day"


def _ordinal(n):
    return "%d%s" % (n, "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def owner_view(db):
    t = today()
    sm = summary(db)
    mon = t - datetime.timedelta(days=t.weekday())
    weeks = []
    for k in range(8):
        m = mon - datetime.timedelta(days=7 * k)
        r = diesel_week(db, m.isoformat())
        if r:
            r = dict(r)
            r["day_w"] = "%s %s" % (WDAY_EN[datetime.date.fromisoformat(r["day"]).weekday()][:3], dm(r["day"]))
        weeks.append({"mon": m.strftime("%d-%m-%Y"), "r": r})
    ym = t.strftime("%Y-%m")
    yms = [_ym_add(ym, -k) for k in range(3)]
    marks = {y: care_month(db, y) for y in yms}
    care = []
    for p in care_places(db):
        cells = []
        for y in yms:
            c = marks[y].get(p["id"])
            cells.append({"state": c["state"], "d": dm(c["day"]), "water": c["water"], "terminal": c["terminal"], "note": c["note"]} if c else None)
        care.append({"name": p["name"], "cells": cells})
    counts = [{"when": dmy(r["day"]), "note": r["note"]} for r in _rows(db, "SELECT * FROM sj_done WHERE job_key='count' ORDER BY id DESC LIMIT 3")]
    return {"states": sm["states"], "problems": sm["problems"], "weeks": weeks, "care": care, "counts": counts,
            "yms": [{"word": datetime.date.fromisoformat(y + "-01").strftime("%b %Y")} for y in yms]}


def _url(ep):
    try:
        return url_for(ep) if ep in AR.app.view_functions else ""
    except Exception:                                                # noqa: BLE001
        return ""


def page_owner():
    db = AR.get_db()
    v = owner_view(db)
    return AR.page(OWNER_TPL, on=switch_on(db), often=_often, state_en=STATE_EN, wdays=WDAY_EN, stat_url=_url("s568_stock"),
                   bat_url=_url("s571_page"), fuel_url=_url("s1072_fuel") or "#", flow=AR._flow("Staff jobs", url_for("dashboard")), **v)


def post_switch():
    db = AR.get_db()
    switch_on_before = switch_on(db)
    to ="on" if request.form.get("to") == "on" else "off"
    db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (SWITCH, to))
    if to == "on" and not switch_on_before:
        db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (SINCE_KEY, now_s()))
    _audit(db, "s1244_switch", {"to": to})
    db.commit()
    return redirect(url_for("s1217_jobs"))


def post_seen():
    db = AR.get_db()
    try:
        rid = int(request.form.get("row") or 0)
    except ValueError:
        rid = 0
    db.execute("UPDATE sj_battery SET seen_at=?, seen_by=? WHERE id=? AND state='problem' AND seen_at=''", (now_s(), _who(), rid))
    _audit(db, "s1244_seen", {"row": rid})
    db.commit()
    return redirect(url_for("s1217_jobs"))


def post_add():
    db = AR.get_db()
    f = request.form
    hi = re.sub(r"\s+", " ", f.get("title_hi") or "").strip()[:80]
    en = re.sub(r"\s+", " ", f.get("title_en") or "").strip()[:120] or hi
    cad = f.get("cadence") if f.get("cadence") in ("day", "week", "month") else "month"
    try:
        wd = min(max(int(f.get("wday") or 0), 0), 6)
        bd = min(max(int(f.get("by_day") or 5), 1), 28)
    except ValueError:
        wd, bd = 0, 5
    if hi:
        n = (db.execute("SELECT COALESCE(MAX(id),0)+1 FROM sj_job").fetchone() or [1])[0]
        db.execute("INSERT INTO sj_job(key, who, title_hi, title_en, cadence, wday, by_day, kind, active, sort, made_by, made_at) "
                   "VALUES(?,?,?,?,?,?,?,'tap',1,?,?,?)", ("tap%d" % n, STAFF_DEFAULT, hi, en, cad, wd if cad == "week" else None,
                                                           bd if cad == "month" else None, 10 + n, _who(), now_s()))
        _audit(db, "s1244_add", {"key": "tap%d" % n, "cadence": cad})
        db.commit()
    return redirect(url_for("s1217_jobs"))


def post_remove():
    db = AR.get_db()
    key = (request.form.get("job") or "").strip()
    db.execute("UPDATE sj_job SET active=0 WHERE key=? AND kind='tap'", (key,))
    _audit(db, "s1244_remove", {"key": key})
    db.commit()
    return redirect(url_for("s1217_jobs"))


# ---------------------------------------------------------------- the doors (JSON; never a redirect)
def _door_user():
    u = AR.current_user()
    if u:
        g.user = u
    return u


def line_for(db, u):
    """The morning-list line for this login, or None when it is not this door's to answer."""
    if _urole(u) == "owner":
        if not switch_on(db):
            return {"ok": True, "n": 0, "text": ""}
        sm = summary(db)
        return {"ok": True, "n": len(sm["late"]) + len(sm["problems"]), "text": console_line(db)}
    if _is_staff(db, u):
        if not switch_on(db):
            return {"ok": True, "n": 0, "text": ""}
        sm = summary(db, _uname(u))
        left = sm["late"] + sm["due"]
        words = [SHORT_HI.get(s["job"]["kind"], s["job"]["title_hi"]) for s in left]
        return {"ok": True, "n": len(left), "text": ("महीने के काम: %d बाकी (%s)" % (len(left), " · ".join(words))) if left else ""}
    return None


def api_line():
    u = _door_user()
    if not u:
        return jsonify({"ok": False}), 401
    try:
        v = line_for(AR.get_db(), u)
    except Exception as ex:                                          # noqa: BLE001
        print("S1244 line: %s" % ex, file=sys.stderr)
        return jsonify({"ok": False}), 500
    if v is None:
        return jsonify({"ok": False}), 403
    return jsonify(v)


def api_tile():
    u = _door_user()
    if not u:
        return jsonify({"ok": False, "line": ""}), 401
    if _urole(u) != "owner":
        return jsonify({"ok": True, "line": "", "n": 0})
    try:
        db = AR.get_db()
        sm = summary(db)
        n = len(sm["late"]) + len(sm["problems"])
        if not switch_on(db):
            line = "off for Sukhveer"
        elif n:
            bits = []
            if sm["late"]:
                bits.append("%d late" % len(sm["late"]))
            if sm["problems"]:
                bits.append("%d battery problem%s" % (len(sm["problems"]), "" if len(sm["problems"]) == 1 else "s"))
            line = " · ".join(bits)
        else:
            line = ("%d due" % len(sm["due"])) if sm["due"] else "all done"
        return jsonify({"ok": True, "line": line, "n": n if switch_on(db) else 0})
    except Exception as ex:                                          # noqa: BLE001
        print("S1244 tile: %s" % ex, file=sys.stderr)
        return jsonify({"ok": False, "line": ""}), 500


# ---------------------------------------------------------------- the Batteries page's box; Go to
BOX_TPL = """<div id=s1244box style="background:#FBE9E4;border:1px solid #E7B9AA;border-radius:10px;padding:10px 14px;margin:0 0 14px;color:#8F2D0E">
<b>Sukhveer reported a problem</b>{% for p in problems %}<div style="margin-top:4px;color:#1E1E1C"><b>{{p.place}}</b> <span style="color:#5A5A55">{{p.day}}</span> — {{p.note}}</div>{% endfor %}
<div style="margin-top:6px;font-size:13px"><a href="{{url}}">Staff jobs — mark it seen ›</a></div></div>"""
ANCHOR = "<div id=s571>"


def _wrap_battery_view(ep, only_place=False):
    fn = AR.app.view_functions.get(ep)
    if fn is None or ep in OLD:
        return False
    OLD[ep] = fn

    @functools.wraps(fn)
    def w(*a, **k):
        out = fn(*a, **k)
        try:
            if not isinstance(out, str) or out.count(ANCHOR) != 1:
                return out
            u = getattr(g, "user", None)
            if _urole(u) != "owner":
                return out
            db = AR.get_db()
            ps = open_problems(db)
            if only_place:
                ps = [p for p in ps if p["place_id"] == k.get("pid")]
            if not ps:
                return out
            box = render_template_string(BOX_TPL, problems=ps, url=url_for("s1217_jobs"))
            return out.replace(ANCHOR, ANCHOR + box, 1)
        except Exception as ex:                                      # noqa: BLE001
            print("S1244 battery box: %s" % ex, file=sys.stderr)
            return out
    AR.app.view_functions[ep] = w
    return True


def parts(u):
    pin, tail, groups = OLD["parts"](u)
    try:
        if _urole(u) == "owner":
            item = ("s1217_jobs", "Sukhveer's jobs", url_for("s1217_jobs"), "", "")
            out, put = [], False
            for title, rs in groups:
                if not put and title.strip()[:1] == "5":                         # S1246: 5 . Yours only (his word 07:54 13-Dec)
                    rs, put = list(rs) + [item], True
                out.append((title, rs))
            if not put:
                out.append(("Other pages", [item]))
            groups = out
    except Exception as ex:                                          # noqa: BLE001
        print("S1244 Go to: %s" % ex, file=sys.stderr)
    return pin, tail, groups


def _late_mounts():
    """Batteries mounts at the app's foot; if its views are not there yet at our init, the first request does this once."""
    if "late_done" in OLD:
        return None
    OLD["late_done"] = True
    try:
        _wrap_battery_view("s571_page")
        _wrap_battery_view("s571_place", only_place=True)
    except Exception as ex:                                          # noqa: BLE001
        print("S1244 battery box NOT mounted: %s" % ex, file=sys.stderr)
    return None


# ---------------------------------------------------------------- the mount
def init(ar, home_mod=None):
    """Called from scanapp_home.py's init (S1244): the tables, the pages, the doors, then Go to and the Batteries box."""
    global AR, MOUNTED
    AR = ar
    try:
        ensure_path(ar.DB_PATH if hasattr(ar, "DB_PATH") else ar.app.config.get("DATABASE"))
    except Exception as ex:                                          # noqa: BLE001
        print("S1244 ensure at mount: %s" % ex, file=sys.stderr)
    add = ar.app.add_url_rule
    add("/staff-jobs", "s1217_jobs", owner_gate(page_owner))
    add("/staff-jobs/mine", "s1244_mine", staff_gate(page_mine))
    add("/staff-jobs/ginti", "s1244_ginti", staff_gate(page_ginti), methods=["GET", "POST"])
    add("/staff-jobs/diesel", "s1244_diesel", staff_gate(post_diesel), methods=["POST"])
    add("/staff-jobs/battery", "s1244_battery", staff_gate(post_battery), methods=["POST"])
    add("/staff-jobs/done", "s1244_done", staff_gate(post_done), methods=["POST"])
    add("/staff-jobs/switch", "s1244_switch", owner_gate(post_switch), methods=["POST"])
    add("/staff-jobs/seen", "s1244_seen", owner_gate(post_seen), methods=["POST"])
    add("/staff-jobs/add", "s1244_add", owner_gate(post_add), methods=["POST"])
    add("/staff-jobs/remove", "s1244_remove", owner_gate(post_remove), methods=["POST"])
    add("/staff-jobs/api/line", "s1244_line", api_line)
    add("/staff-jobs/api/tile", "s1244_tile", api_tile)
    sd = sys.modules.get("sorting_desk")
    if sd is not None and callable(getattr(sd, "_s838_parts", None)) and "parts" not in OLD:
        OLD["parts"] = sd._s838_parts
        sd._s838_parts = parts
    if "s571_page" in ar.app.view_functions:
        _late_mounts()
    else:
        ar.app.before_request(_late_mounts)
    MOUNTED = "parts" in OLD
    return VERSION
