#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""escalate.py -- kit S1264_WAITING_ON_STAFF (the parent, S688, 13-Dec-2026). NEW. K1 of the console build.

THE OWNER, 13-Dec-2026 (S682): an unanswered staff card must not sit for days (F-1957: the Rs 600 money-match card sat 5 days);
every line handed to staff, across the projects, in ONE section of his console, with a cadence and resolution from there.
His FINAL on mock-up Gf3dwM8bLqctqmjaw7ZrU5 (15:32 IST) and his word of 15:42 IST: "the staff punch up to 1 hour means that if
they do it before, then it gets added then only, and does not get added at the end of the time" -- the hour runs from each
person's ACTUAL punch; what they finish inside it never reaches him; what is still open at punch + 1 h is flagged then.

WHAT IT READS. The staff's own lists, exactly as the console reads them (aaj_kaam.build_all on a copy: DUTY_MAP.json + the
duties file, the floor, the taps); today's punches (owner_console.read_attendance -- att_core, read only); Amir's 'AnyDesk se
kaam' start (amir_step_log step 1, note 'remote' -- Sanjeevni's table, read only); clinic_off_day. It writes ONLY its own two
tables in finance.db: esc_action (his taps, with his name and time) and esc_push (one row per person per day it pushed).

THE CADENCE (S682_ESCALATIONS_PLAN s5, his OK):
  class A / C  (same-day essentials; questions waiting for a staff answer): anything open from an EARLIER day
  class D / W / M (queues; weekly; monthly): once the line's own allowance has passed (the list's own 'late')
  WHEN: 1 hour after that person's first punch today. No punch: the stand-in's punch + 1 h; nobody by noon: 12:00.
        No biometric (Bhati): 10:30. Amir with no punch: his 'AnyDesk se kaam' tap + 1 h.
  EVERY day is a working day, Sundays included (his word 16:02 IST 13-Dec, S1267: "practically all days are working except very
  occasional holidays"): a day counts once anyone has punched; a day on which nobody punches (a holiday) stays quiet.
  ONE push to him per person per day, at that person's time: one job -> the tap opens the job's own page; two or more ->
  the console opens on that person's lines. Lines another script already pushes (the Docterz export alert, the X-ray photo
  nudge, export_watch, owner_notice) are shown but never pushed twice.

HIS FIVE BUTTONS (each recorded with his name and time): Open (the job's page) . Remind now (a loud notification to that staff
member, in Hindi) . Tomorrow (hidden until the next working day) . I've handled it (hidden until the count rises) . Give to
<stand-in> (a notification to the stand-in, in Hindi, for today).

    python3 escalate.py --run [--dry]        cron, every 5 min 08:00-20:55, every day (# S1264_ESCALATE, S1267)
    python3 escalate.py --deliver <id>       sends one Remind / Give-to (started by the act door; the venv's python)
Off: /root/finance/_off/S1264_OFF or ALL_OFF -- no push, no notification; the section still shows.
S1519 (S743, 20-Dec-2026): a job he gave (task_desk.py) that is past its day is a line here too, flagged at the same hour; at that hour its holder's own phone
rings once a day, and this run also rings his own 'Remind' lines from 08:00.
No patient detail: the lines are the duty map's own counts and words.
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

KIT = "S1264_WAITING_ON_STAFF"
VERSION = "S1519 1.4"
BASE_BY = "S1268 baseline"                                            # the one-time baseline's name in esc_action.by
FIN = os.path.dirname(os.path.abspath(__file__))
FDB = os.environ.get("ESC_FINANCE_DB") or os.path.join(FIN, "finance.db")
PORTAL_DIR = os.environ.get("ESC_PORTAL_DIR") or "/root/portal"
VPY = os.environ.get("ESC_VPY") or "/root/wa/venv/bin/python3"
OFF_DIR = os.path.join(FIN, "_off")

# --------------------------------------------------------------------------------------------- the classes (S682 plan s8)
CLASS = {}
for _c, _ids in (
        ("A", "darpan.cash_handover alisha.counter_sheet reception.docterz_consultation reception.docterz_followup reception.night_exports "
              "reception.night_counter_sheet reception.day_check shavez.day_check reception.xray_film_count shavez.xray_film_count"),
        ("C", "amir.bills_answer amir.scan_files amir.pharm_alerts bhati.availability darpan.amir_claims darpan.spot_count darpan.count_claims "
              "darpan.desk_shelf_counts darpan.desk_identity darpan.mw_ask darpan.pharm_alerts reception.scan_questions alisha.match_flags "
              "alisha.check_blood alisha.check_xray_files reception.pharm_alerts shavez.mw_report shavez.check_karein"),
        ("W", "shavez.week_cheque_register shavez.week_purchase_orders shavez.week_slip_audit reception.week_float reception.week_pathology_register"),
        ("M", "amir.full_count_sunday amir.marg_jobs amir.salt_tasks amir.batch_stock_export amir.expiry_writeoff amir.batch_fix amir.bws_status "
              "darpan.sell_first darpan.bws_check darpan.home_meds darpan.vehicle_check darpan.expiry_clear darpan.paper_renewal darpan.gaadiyan "
              "shavez.month_reports shavez.mahine_ka_kaam shavez.attcorr_check reception.month_new_register reception.attcorr_print "
              "reception.bws_print reception.attcorr_enter reception.bws_mark reception.bws_status")):
    for _i in _ids.split():
        CLASS[_i] = _c
# lines another script already pushes to him: shown here, never pushed twice (plan G5)
PUSHED_ELSEWHERE = {"reception.docterz_consultation": "the Docterz export alert", "reception.docterz_followup": "the Docterz export alert",
                    "reception.night_exports": "the Docterz export alert", "alisha.xray_photo": "the X-ray photo reminder",
                    "amir.purchase_exports": "the Marg export check", "amir.pharm_alerts": "the pharmacy alerts",
                    "darpan.pharm_alerts": "the pharmacy alerts", "reception.pharm_alerts": "the pharmacy alerts"}
NO_BIOMETRIC = {"bhati": (10, 30)}                        # no biometric punch: a fixed time
NOON = (12, 0)
STANDIN = {"alisha": "shivani", "shivani": "alisha", "reception": "shivani", "shavez": "shivani", "darpan": "shavez",
           "amir": "darpan", "bhati": "shavez", "sukhveer": "shavez"}
DESK = {"reception", "manoj"}                             # logins that are not one person's punch
DDL = ("CREATE TABLE IF NOT EXISTS esc_action (id INTEGER PRIMARY KEY, day TEXT NOT NULL, line_id TEXT NOT NULL, person TEXT NOT NULL, "
       "act TEXT NOT NULL, n INTEGER, until TEXT, to_login TEXT, by TEXT NOT NULL, at TEXT NOT NULL, sent INTEGER, note TEXT)",
       "CREATE TABLE IF NOT EXISTS esc_push (day TEXT NOT NULL, person TEXT NOT NULL, at TEXT NOT NULL, n INTEGER, lines TEXT, "
       "url TEXT, sent INTEGER, failed INTEGER, PRIMARY KEY(day, person))")
MON = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DOW = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
ID_RE = re.compile(r"^[a-z0-9_.]{3,80}$")
LOGIN_RE = re.compile(r"^[a-z_]{2,30}$")


def is_off():
    return any(os.path.exists(os.path.join(OFF_DIR, f)) for f in ("ALL_OFF", "S1264_OFF"))


def ist_now():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).replace(microsecond=0)


def dmy(d):
    try:
        d = dt.date.fromisoformat(str(d)[:10])
        return "%s %02d‑%s" % (DOW[d.weekday()], d.day, MON[d.month - 1])
    except (TypeError, ValueError):
        return str(d or "")[:10]


def hm(t):
    return t.strftime("%H:%M") if t else ""


def ensure(con):
    for s in DDL:
        con.execute(s)


def off_day(con, day_iso):
    try:
        return bool(con.execute("SELECT 1 FROM clinic_off_day WHERE day=?", (day_iso,)).fetchone())
    except sqlite3.Error:
        return False


def working_day(att):
    """S1267: every day works; a day on which nobody has punched (a holiday, or before anyone is in) flags nothing.
    Punches that could not be read at all: the day counts (stand-ins and noon decide)."""
    if not att:
        return True
    return bool(att.get("day", {}).get("present"))


def next_working_day(con, d):
    return d + dt.timedelta(days=1)                                      # S1267: every day is a working day


# --------------------------------------------------------------------------------------------- who is the person behind a list
def humans_of(queue, names, works):
    """The logins that work this list: those whose list holds it, and the list's own login when it is a person."""
    out = [lg for lg, qs in (works or {}).items() if queue in (qs or []) and lg not in DESK]
    if queue in (names or {}) and queue not in DESK and queue not in out:
        out.insert(0, queue)
    return out


def punch_times(att, logins):
    """login -> today's first punch (datetime), ONLY where exactly one staff name carries the login as a word (as the console)."""
    out = {}
    if not att:
        return out
    rows = list(att["day"].get("present") or [])
    for lg in logins:
        hit = [r for r in rows if lg.lower() in re.findall(r"[a-z]+", str(r.get("name") or "").lower())]
        if len(hit) == 1 and hit[0].get("first"):
            out[lg] = hit[0]["first"]
    return out


def amir_remote(con, day_iso):
    try:
        r = con.execute("SELECT done_at FROM amir_step_log WHERE day=? AND step=1 AND note='remote' ORDER BY id LIMIT 1", (day_iso,)).fetchone()
    except sqlite3.Error:
        return None
    if not r or not r[0]:
        return None
    m = re.search(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}):(\d{2})", str(r[0]))
    if not m:
        return None
    return dt.datetime(int(m.group(1)[:4]), int(m.group(1)[5:7]), int(m.group(1)[8:10]), int(m.group(2)), int(m.group(3)))


def flag_time(queue, today, names, works, punches, con):
    """(when this list's late lines reach him, the reason in his words). Never None."""
    """(time, the reason in his words, the short form for the punch strip)."""
    nm = lambda lg: str((names or {}).get(lg, lg)).split(" ")[0]          # noqa: E731
    if queue in NO_BIOMETRIC:
        h, m = NO_BIOMETRIC[queue]
        return dt.datetime.combine(today, dt.time(h, m)), "no biometric for %s" % nm(queue), "no biometric"
    hs = humans_of(queue, names, works)
    got = sorted((punches[lg], lg) for lg in hs if lg in punches)
    if got:
        t, lg = got[0]
        return t + dt.timedelta(hours=1), "%s punched %s" % (nm(lg), hm(t)), ("in %s" % hm(t)) if lg == queue else ("%s in %s" % (nm(lg), hm(t)))
    if queue == "amir":
        t = amir_remote(con, today.isoformat())
        if t:
            return t + dt.timedelta(hours=1), "%s started in his app %s" % (nm("amir"), hm(t)), "remote %s" % hm(t)
    sb = STANDIN.get(queue)
    if sb and sb in punches:
        t = punches[sb]
        return (t + dt.timedelta(hours=1), "no punch from %s; stand-in %s punched %s" % (nm(queue), nm(sb), hm(t)),
                "no punch; %s in %s" % (nm(sb), hm(t)))
    return dt.datetime.combine(today, dt.time(*NOON)), "no punch by noon", "no punch"


# --------------------------------------------------------------------------------------------- the reading
def eligible(it, today_iso):
    """Late enough to be flagged (before the person's hour is considered)."""
    c = CLASS.get(it["id"], "D")
    if it["kind"] == "tick":
        return bool(it.get("late"))
    if c in ("A", "C"):
        s = it.get("since")
        return (str(s)[:10] < today_iso) if s else bool(it.get("late"))
    return bool(it.get("late"))


def acts_of(con, today_iso):
    """line_id -> the newest of his taps that still counts."""
    out = {}
    try:
        rows = con.execute("SELECT id, day, line_id, person, act, n, until, to_login, by, at, sent FROM esc_action "
                           "WHERE day >= ? ORDER BY id", ((dt.date.fromisoformat(today_iso) - dt.timedelta(days=60)).isoformat(),)).fetchall()
    except sqlite3.Error:
        return out
    for r in rows:
        a = dict(id=r[0], day=r[1], line_id=r[2], person=r[3], act=r[4], n=r[5], until=r[6], to_login=r[7], by=r[8], at=r[9], sent=r[10])
        if a["act"] == "baseline":
            continue                                                     # the backlog's own reading (base_of), never a tap
        if a["act"] in ("remind", "standin") and a["day"] != today_iso:
            continue                                                     # a reminder speaks for its own day only
        if a["act"] == "tomorrow" and str(a["until"] or "") <= today_iso:
            continue
        out[(a["line_id"], a["person"])] = a
    return out


def base_of(con):
    """S1268 (his word 16:11 IST 13-Dec: 'why keep old backlog?'): (line, person) -> the count and oldest day each staff line
    stood at when Waiting on staff began. Such a line stays off his flags and pushes until it grows or its oldest day moves."""
    try:
        return {(r[0], r[1]): dict(n=r[2], since=r[3]) for r in con.execute(
            "SELECT line_id, person, n, until FROM esc_action WHERE act='baseline' AND id IN "
            "(SELECT MAX(id) FROM esc_action WHERE act='baseline' GROUP BY line_id, person)")}
    except sqlite3.Error:
        return {}


def pushed_today(con, today_iso):
    """person -> when told today. A push that reached no phone is tried again on later runs, up to 3 times (then it stands)."""
    try:
        return {r[0]: r[1] for r in con.execute("SELECT person, at FROM esc_push WHERE day=? AND (COALESCE(sent,0) > 0 OR COALESCE(failed,0) >= 3)",
                                                (today_iso,))}
    except sqlite3.Error:
        return {}


def _s1352_name(q, names, works):
    """S1352 (his 04:48 report): the shared desk list is shown with the people who work it -- 'Reception (Shivani · Alisha)' --
    so his console never shows a list as nobody's or as one person's only. Every other list keeps its own name."""
    nm = str((names or {}).get(q, q))
    if q in DESK:
        hs = [str((names or {}).get(h, h)).split(" ")[0] for h in humans_of(q, names, works)]
        if hs:
            nm = "%s (%s)" % (nm, " · ".join(hs))
    return nm


def _s1519():
    """The owner's tasks, or None (missing or faulty: this page as it was before them)."""
    try:
        if FIN not in sys.path:
            sys.path.insert(0, FIN)
        import task_desk                                                 # noqa: PLC0415
        return task_desk
    except Exception as e:                                               # noqa: BLE001
        print("S1519 task_desk not read: %r" % (e,), file=sys.stderr)
        return None


def evaluate(aaj, att, con, now):
    """Every open staff line, sorted into flagged / coming / fine / hidden, with each person's time. Nothing written."""
    today = now.date()
    tiso = today.isoformat()
    names, works = dict(aaj.get("names") or {}), aaj.get("works") or {}
    work = working_day(att)
    items, TD = [], _s1519()
    jobs = TD.late_items(con, tiso) if TD else []
    for it in jobs:
        names.setdefault(it["person"], TD.nm(it["person"]))
    for it in list(aaj.get("items") or []) + jobs:
        if it.get("person") in (None, "", "manoj") or it.get("err") or it.get("soft") or it.get("fact"):
            continue
        if it.get("kind") == "sql" and int(it.get("n") or 0) > 0:
            items.append(it)
        elif it.get("kind") == "tick" and aaj.get("on") and it.get("live") and not it.get("done"):
            items.append(it)
    allh = sorted({lg for q in {i["person"] for i in items} for lg in humans_of(q, names, works)} | set(STANDIN.values()))
    punches = punch_times(att, allh)
    acts = acts_of(con, tiso)
    base = base_of(con)
    pushed = pushed_today(con, tiso)
    people, rows = {}, []
    for it in items:
        q = it["person"]
        if q not in people:
            fa, basis, short = flag_time(q, today, names, works, punches, con)
            people[q] = dict(queue=q, name=_s1352_name(q, names, works), flag_at=fa, basis=basis, short=short, pushed=pushed.get(q),
                             humans=humans_of(q, names, works), standin=STANDIN.get(q))
        p = people[q]
        a = acts.get((it["id"], q))
        n = int(it.get("n") or 0)
        raw = eligible(it, tiso)
        el = work and raw
        state = ("flagged" if now >= p["flag_at"] else "coming") if el else "fine"
        note = ""
        b = base.get((it["id"], q))
        if el and b and n <= int(b["n"] or 0) and str(it.get("since") or "") >= str(b["since"] or ""):
            state = "backlog"                                            # S1268: late before this began; comes back only if it grows
        if a:
            if a["act"] == "tomorrow":
                state, note = "hidden", "hidden until %s, 1 hour after the punch — %s %s" % (dmy(a["until"]), a["by"], str(a["at"])[11:16])
            elif a["act"] == "handled" and n <= int(a["n"] or 0) and str(a["until"] or "") == str(it.get("since") or ""):
                state, note = "hidden", "marked handled by %s %s — comes back only if something new appears" % (a["by"], str(a["at"])[11:16])
            elif a["act"] == "remind":
                note = "reminded %s%s" % (str(a["at"])[11:16], "" if a["sent"] is None else (" — reached %d phone%s" % (a["sent"], "" if a["sent"] == 1 else "s")
                                                                                       if a["sent"] else " — no phone of theirs takes the clinic app's notifications"))
            elif a["act"] == "standin":
                note = "given to %s %s%s" % (str(names.get(a["to_login"], a["to_login"])), str(a["at"])[11:16],
                                             "" if a["sent"] is None else (" — reached %d phone%s" % (a["sent"], "" if a["sent"] == 1 else "s")
                                                                           if a["sent"] else " — no phone of theirs takes the clinic app's notifications"))
        rows.append(dict(id=it["id"], person=q, kind=it.get("kind"), cls=CLASS.get(it["id"], "D"), en=str(it.get("en") or it["id"]),
                         hi=str(it.get("hi") or ""), door=it.get("door"), tile=it.get("tile"), n=n, since=it.get("since"), late=bool(it.get("late")),
                         state=state, note=note, elsewhere=PUSHED_ELSEWHERE.get(it["id"]), eligible=bool(raw)))
    return dict(today=tiso, now=now, working=work, people=people, rows=rows, punches=punches, names=names)


# --------------------------------------------------------------------------------------------- the console's section
def section(con, cx, L):
    """'Waiting on staff' for the console reading. `L` is the console's own line maker. Raises only on a fault the caller catches."""
    aaj = cx.get("aaj")
    if not aaj:
        return dict(ok=True, name="Waiting on staff", chip="not read", cls="n", word="", lines=[
            L("n", "The staff's lists could not be read just now, so nothing is shown here.", why=cx.get("aaj_err") or "no lists")])
    ev = evaluate(aaj, cx.get("att"), con, cx["now"])
    people, rows, names = ev["people"], ev["rows"], ev["names"]
    order = sorted(people.values(), key=lambda p: (p["flag_at"], p["name"]))
    rank = {p["queue"]: i for i, p in enumerate(order)}
    lines = []
    strip = []
    for p in order:
        strip.append("%s %s → %s" % (p["name"].split(" ")[0], p["short"], hm(p["flag_at"])))
    if strip:
        lines.append(L("n", "", b="When late jobs reach you (1 hour after the punch)", who=" · ".join(strip)))
    if not ev["working"]:
        lines.append(L("n", "Nobody has punched in yet today — nothing is flagged until someone does (a holiday stays quiet)."))
    fl = sorted([r for r in rows if r["state"] == "flagged"], key=lambda r: (rank.get(r["person"], 99), r["id"]))
    co = sorted([r for r in rows if r["state"] == "coming"], key=lambda r: (rank.get(r["person"], 99), r["id"]))
    fi = [r for r in rows if r["state"] in ("fine", "hidden")]
    bk = sorted([r for r in rows if r["state"] == "backlog"], key=lambda r: (rank.get(r["person"], 99), r["id"]))
    seen = set()

    def one(r, dot):
        p = people[r["person"]]
        bits = []
        if r["since"]:
            bits.append("since %s" % dmy(r["since"]))
        if r["state"] == "flagged":
            bits.append("reached you %s (%s)" % (hm(p["flag_at"]), p["basis"]))
        else:
            bits.append("reaches you %s if still open (%s)" % (hm(p["flag_at"]), p["basis"]))
        if r["elsewhere"]:
            bits.append("%s already tells you" % r["elsewhere"])
        if r["note"]:
            bits.append(r["note"])
        ln = L("w" if (r["note"] and dot == "b") else dot, r["en"], b="%s · " % p["name"], who=" · ".join(bits),
               href=r["door"] or "/finance/aaj?as=%s" % ((p["humans"] or [r["person"]])[0]), link=r["tile"] or "open", sub=True)
        acts = [["remind", "Remind now"], ["tomorrow", "Tomorrow"], ["handled", "I've handled it"]]
        sb = p.get("standin")
        if sb:
            acts.append(["standin", "Give to %s" % str(names.get(sb, sb)).split(" ")[0]])
        ln["acts"] = acts
        ln["act"] = dict(id=r["id"], person=r["person"], n=r["n"], en=r["en"][:200], hi=r["hi"][:200], door=r["door"] or "",
                         since=str(r["since"] or "")[:10])
        if r["person"] not in seen:
            ln["aid"] = "w-%s" % r["person"]
            seen.add(r["person"])
        return ln

    if fl:
        lines.append(L("b", "", b="Flagged to you — %d" % len(fl)))
        lines.extend(one(r, "b") for r in fl)
    if co:
        lines.append(L("w", "", b="Coming up — %d" % len(co), who="not late yet; shown so nothing surprises you"))
        lines.extend(one(r, "w") for r in co)
    if not fl and not co and ev["working"]:
        lines.append(L("g", "Nothing on any staff list is late."))
    if fi:
        trs = [[people[r["person"]]["name"], r["en"] + ((" — " + r["note"]) if r["note"] else "")] for r in
               sorted(fi, key=lambda r: (rank.get(r["person"], 99), r["id"]))]
        lab = ("On time — %d open within their allowance%s" % (len(fi), "" if not any(r["state"] == "hidden" for r in fi)
                                                                 else " (or set aside by you)")) if ev["working"] else \
            "Open on the staff lists — %d (nothing is flagged until someone punches)" % len(fi)
        lines.append(L("g", lab,
                       table=dict(head=["Who", "What"], rows=trs[:60]), tlabel="see the %d" % len(fi)))
    if bk:
        lines.append(L("n", "Older backlog — %d line%s late before Waiting on staff began; not flagged, back here only if it grows"
                       % (len(bk), "" if len(bk) == 1 else "s"),
                       table=dict(head=["Who", "What"], rows=[[people[r["person"]]["name"], r["en"]] for r in bk][:60]),
                       tlabel="see the %d" % len(bk)))
    T = cx.get("tile")
    if isinstance(T, dict):
        T["wait_flagged"], T["wait_coming"] = len(fl), len(co)
    word = ("%d flagged · %d coming up · %d on time" % (len(fl), len(co), len(fi)) if ev["working"] else
            "%d open · nobody has punched yet" % len(fi))                 # S1352: before anyone is in, nothing is 'on time' or late yet
    return dict(ok=True, name="Waiting on staff", chip=str(len(fl)), cls=("b" if fl else ("w" if co else "g")),
                word=word + (" · %d older backlog" % len(bk) if bk else ""),
                open=bool(fl), lines=lines)


# --------------------------------------------------------------------------------------------- the push (cron)
def _pusher():
    if PORTAL_DIR not in sys.path:
        sys.path.insert(0, PORTAL_DIR)
    import ring_common as rc                                             # noqa: PLC0415
    return rc.push_user


def _push(pusher, login, title, body, url):
    try:
        return pusher(login, {"title": title, "body": body, "url": url, "tag": "s1264-%s" % login, "ttl": 3600,
                              "requireInteraction": True, "renotify": True})
    except Exception:                                                    # noqa: BLE001
        return 0, 1


def read_lists(db_path, now):
    """(aaj, att) on a private copy -- the console builder's own way: FINANCE_DB points at the copy before the app is imported."""
    tmp = tempfile.mkdtemp(prefix="esc_s1264_")
    copy = os.path.join(tmp, "copy.db")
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
        os.environ["FINANCE_DB"] = copy
        if FIN not in sys.path:
            sys.path.insert(0, FIN)
        import aaj_kaam                                                  # noqa: PLC0415
        import owner_console                                             # noqa: PLC0415 -- its read_attendance only
        aaj = aaj_kaam.build_all(copy, now)
        if aaj.get("map_err") or aaj.get("extra_err"):
            raise RuntimeError("the lists: %s" % (aaj.get("map_err") or aaj.get("extra_err")))
        try:
            att = owner_console.read_attendance(now)
        except Exception as e:                                           # noqa: BLE001 -- no punches: stand-ins and noon decide
            print("attendance not read: %r" % (e,))
            att = None
        return aaj, att
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run(db_path=FDB, now=None, dry=False, pusher=None, lists=None):
    """Push one notification per person whose time has come and who has flagged lines not told today. Returns the list of pushes."""
    now = now or ist_now()
    aaj, att = lists if lists is not None else read_lists(db_path, now)
    con = sqlite3.connect(db_path, timeout=30)
    try:
        ensure(con)
        con.commit()
        ev = evaluate(aaj, att, con, now)
        out = []
        if not dry:
            try:                                                         # S1519: his own reminders, and a late job's holder at the hour it reaches him
                TD = _s1519()
                if TD and TD.tick(con, now, [r["id"] for r in ev["rows"] if r["state"] == "flagged" and r["id"].startswith("task.")]) >= 0:
                    TD.send_waiting(db_path, pusher or _pusher(), now)
            except Exception as e:                                       # noqa: BLE001 -- the staff lines' own run goes on
                print("S1519 tick: %r" % (e,))
        if not ev["working"]:
            print("%s nobody has punched yet -- nothing pushed" % ev["today"])
            return out
        for q, p in sorted(ev["people"].items(), key=lambda kv: kv[1]["flag_at"]):
            if p["pushed"] or now < p["flag_at"]:
                continue
            mine = [r for r in ev["rows"] if r["person"] == q and r["state"] == "flagged" and not r["elsewhere"]]
            if not mine:
                continue
            first = p["name"].split(" ")[0]
            title = "%s — %d job%s late" % (first, len(mine), "" if len(mine) == 1 else "s")
            body = " · ".join(r["en"] for r in mine[:3]) + (" · and %d more" % (len(mine) - 3) if len(mine) > 3 else "")
            url = (mine[0]["door"] or "/finance/console#w-%s" % q) if len(mine) == 1 else "/finance/console#w-%s" % q
            s = f = 0
            if not dry:
                # the row FIRST (the cron's flock and this row keep it to one push); a push that reached no phone is retried later
                con.execute("INSERT OR IGNORE INTO esc_push (day, person, at, n, lines, url, sent, failed) VALUES (?,?,?,?,?,?,0,0)",
                            (ev["today"], q, now.strftime("%Y-%m-%d %H:%M:%S"), len(mine), json.dumps([r["id"] for r in mine]), url))
                con.commit()
                if not is_off():
                    pz = pusher or _pusher()
                    s, f = _push(pz, "manoj", title, body[:240], url)
                con.execute("UPDATE esc_push SET sent=COALESCE(sent,0)+?, failed=COALESCE(failed,0)+?, at=? WHERE day=? AND person=?",
                            (s, (f or 1) if not s and not is_off() else 0, now.strftime("%Y-%m-%d %H:%M:%S"), ev["today"], q))
                con.commit()
            out.append(dict(person=q, title=title, body=body, url=url, sent=s, failed=f))
            print("%s %s: %s -> %s (sent %d, failed %d)%s" % (now.strftime("%H:%M"), q, title, url, s, f, " OFF" if is_off() else ""))
        return out
    finally:
        con.close()


# --------------------------------------------------------------------------------------------- his buttons
HI_REMIND = "डॉ. मनोज ने याद दिलाया"
HI_GIVEN = "आज यह काम आपके लिए"


def baseline(db_path=FDB, now=None, lists=None):
    """S1268, run ONCE by its installer: every staff line late right now is written as the backlog's starting point. Idempotent:
    a line whose baseline already says the same count and day is not written again. Returns the number written."""
    now = now or ist_now()
    aaj, att = lists if lists is not None else read_lists(db_path, now)
    con = sqlite3.connect(db_path, timeout=30)
    try:
        ensure(con)
        con.commit()
        if con.execute("SELECT 1 FROM esc_action WHERE act='baseline' AND by=? LIMIT 1", (BASE_BY,)).fetchone():
            return 0                                                     # set once, at the install: never again by hand
        ev = evaluate(aaj, att, con, now)
        base = base_of(con)
        k = 0
        for r in ev["rows"]:
            if not r["eligible"] or r["state"] == "backlog":
                continue
            b = base.get((r["id"], r["person"]))
            if b and int(b["n"] or 0) == r["n"] and str(b["since"] or "") == str(r["since"] or ""):
                continue
            con.execute("INSERT INTO esc_action (day, line_id, person, act, n, until, by, at, note) VALUES (?,?,?,?,?,?,?,?,?)",
                        (ev["today"], r["id"], r["person"], "baseline", r["n"], str(r["since"] or ""), BASE_BY,
                         now.strftime("%Y-%m-%d %H:%M:%S"), json.dumps(dict(en=r["en"][:200]), ensure_ascii=False)))
            k += 1
        con.commit()
        return k
    finally:
        con.close()


def deliver(act_id, db_path=FDB, pusher=None):
    """Send the Hindi notification of one Remind now / Give to, and record how many phones it reached."""
    con = sqlite3.connect(db_path, timeout=30)
    try:
        r = con.execute("SELECT act, person, to_login, note FROM esc_action WHERE id=?", (int(act_id),)).fetchone()
        if not r or r[0] not in ("remind", "standin"):
            return 0
        info = json.loads(r[3] or "{}")
        text = info.get("hi") or info.get("en") or ""
        url = info.get("door") or "/finance/aaj"
        if r[0] == "remind":
            whos, title, body = info.get("to") or [r[1]], HI_REMIND, "यह काम बाकी है: %s" % text
        else:
            whos, title, body = [r[2]], HI_GIVEN, "%s की जगह: %s" % (info.get("from_name") or r[1], text)
        s = 0
        if not is_off():
            pz = pusher or _pusher()
            for w in whos:
                a, _b = _push(pz, w, title, body[:240], url)
                s += a
        con.execute("UPDATE esc_action SET sent=? WHERE id=?", (s, int(act_id)))
        con.commit()
        return s
    finally:
        con.close()


def record(con, act, line_id, person, n, en, hi, door, by, now, names=None, works=None, since=None):
    """One tap, written. Returns (row id, his note, whether a notification is to be sent)."""
    names = names or {}
    nm = lambda lg: str(names.get(lg, lg)).split(" ")[0]                  # noqa: E731
    ensure(con)
    tiso = now.date().isoformat()
    until = to = None
    info = dict(en=en, hi=hi, door=door)
    if act == "tomorrow":
        until = next_working_day(con, now.date()).isoformat()
        note = "Hidden until %s, 1 hour after their punch" % dmy(until)
    elif act == "handled":
        until = since or ""                                              # the line's oldest day: a new oldest day brings it back
        note = "Marked handled by you — comes back only if something new appears"
    elif act == "remind":
        info["to"] = humans_of(person, names, works) or [person]
        note = "Reminder going now to %s, in Hindi" % ", ".join(nm(x) for x in info["to"])
    elif act == "standin":
        to = STANDIN.get(person)
        if not to:
            raise ValueError("no stand-in for this list")
        info["from_name"] = nm(person)
        note = "Given to %s for today — a notification is going to them, in Hindi" % nm(to)
    else:
        raise ValueError("unknown act")
    cur = con.execute("INSERT INTO esc_action (day, line_id, person, act, n, until, to_login, by, at, note) VALUES (?,?,?,?,?,?,?,?,?,?)",
                      (tiso, line_id, person, act, int(n or 0), until, to, by, now.strftime("%Y-%m-%d %H:%M:%S"),
                       json.dumps(info, ensure_ascii=False)))
    con.commit()
    return cur.lastrowid, note, act in ("remind", "standin")


def init(app, db_getter, require_fn, unit="packs"):
    """The act door: POST /finance/console/api/act -- the owner only (the console's own gate)."""
    from flask import Blueprint, jsonify, request                         # noqa: PLC0415
    bp = Blueprint("escalate_s1264", __name__)

    @bp.route("/finance/console/api/act", methods=["POST"])
    def esc_act():
        u, err = require_fn("checker", unit=unit)
        if err:
            return err
        b = request.get_json(silent=True) or {}
        act, lid, person = str(b.get("act") or ""), str(b.get("id") or ""), str(b.get("person") or "")
        if act not in ("remind", "tomorrow", "handled", "standin") or not ID_RE.match(lid) or not LOGIN_RE.match(person):
            return jsonify(ok=False, error="not a line of the list"), 400
        door = str(b.get("door") or "")
        if not re.match(r"^/(finance|portal|scanapp|register)(/|\?|$)", door):
            door = ""                                                    # only this site's own pages; never '//elsewhere'

        try:
            n = int(b.get("n") or 0)
        except (TypeError, ValueError):
            n = 0
        names = works = {}
        try:
            if FIN not in sys.path:
                sys.path.insert(0, FIN)
            import aaj_kaam                                              # noqa: PLC0415
            m, x = aaj_kaam.load_defs()
            names, works = aaj_kaam.people_of(m, x)
        except Exception:                                                # noqa: BLE001 -- the list's own login stands in
            pass
        by = str((u or {}).get("user") or "manoj")
        try:
            rid, note, send = record(db_getter(), act, lid, person, n, str(b.get("en") or "")[:200], str(b.get("hi") or "")[:200],
                                     door[:200], by, ist_now(), names, works,
                                     since=(str(b.get("since"))[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", str(b.get("since") or "")) else ""))
        except ValueError as e:
            return jsonify(ok=False, error=str(e)), 400
        if send:
            try:
                py = VPY if os.path.exists(VPY) else (sys.executable or "/usr/bin/python3")
                ch = subprocess.Popen([py, "-B", os.path.abspath(__file__), "--deliver", str(rid)], cwd=FIN, stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
                import threading                                         # noqa: PLC0415
                threading.Thread(target=ch.wait, daemon=True).start()   # reaped: no zombie under the worker
            except Exception:                                            # noqa: BLE001
                note += " (the notification could not be started — the tap is recorded)"
        r = jsonify(ok=True, note=note)
        r.headers["Cache-Control"] = "no-store"
        return r

    app.register_blueprint(bp)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--baseline" in a:
        print("S1268 baseline: %d late line(s) set aside as older backlog (0 = already set)" % baseline())
    elif "--deliver" in a:
        print("sent to %d phone(s)" % deliver(a[a.index("--deliver") + 1]))
    elif "--run" in a:
        try:
            run(dry="--dry" in a)
        except Exception as e:                                           # noqa: BLE001
            print("%s S1264 run failed: %r" % (ist_now().strftime("%Y-%m-%d %H:%M"), e))
            sys.exit(1)
    else:
        raise SystemExit("escalate.py --run [--dry] | --deliver <id>")
