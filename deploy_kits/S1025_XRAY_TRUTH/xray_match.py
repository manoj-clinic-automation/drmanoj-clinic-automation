#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xray_match.py -- kit S1025_XRAY_TRUTH (the parent, session S580, 30-Nov-2026). NEW. D1182 K1 + K2 (S574 plan, his OK).

ONE "FILED" RULE FOR EVERY X-RAY READER. Before this file each reader asked its own question -- "a photo of this patient filed
that day or the two days after" -- so one photo could make two X-ray days filed, a photo uploaded a week late or dated a day
early made none, and a picture someone had already answered stayed "on its way" for ever. Now every reader asks this module:

  X-RAY PATIENT-DAYS  every (day, clinic ID) with an X-ray on a live X-ray slip (series xp, state ok, an X-ray item, an ID) or,
                      with no such slip, on a Docterz X-ray line (clinic_day_line section 'xray') -- records.xray_items' own
                      construction, over the whole history through today (a reader keeps its own first day; the matching does
                      not depend on it, so every reader gets the same answer for the same day).
  PHOTOS              record_file kind 'xray' state 'ok'.
  THE MATCH           every (photo, patient-day) pair of the same clinic ID whose gap (photo's day - X-ray day) is -3 .. +14,
                      nearest first: the smaller gap, then a photo AFTER the day before a photo before it, then the earlier
                      X-ray day, then the photo's id. Greedy: a photo serves ONE X-ray day. A day with a photo is FILED; a day
                      already filed takes a FURTHER photo only when that photo is dated 0 .. +2 days from the X-ray day or on the
                      date of a photo it already has (its other films) -- a follow-up X-ray weeks later is never swallowed by an
                      earlier, filed day (it stays a "no slip" photo for the desk and the owner's list).
  ON ITS WAY          the pictures still in the filing (xray_filing), matched the same nearest-first way to the days still
                      unfiled, one picture to one day: a picture PLANNED for filing (or a parked one a person or a rule has
                      already given its ID) -> 'filing'; a picture PARKED in the check folder with an ID -> 'issue'.
                      Never on its way: a parked picture answered "not an X-ray" / "not in Docterz" (record_check xf:) or
                      explained (pg:); a picture whose own record is already filed; a STUCK plan (below).
  STUCK               a planned filing older than 24 h is re-planned ONCE by records (S1025 block; xray_replan keeps when);
                      still planned 24 h after that re-plan, it is stuck: no longer on its way (the missing day surfaces) and
                      records shows the owner and Shavez a red 'xray_stuck' item. Nothing is ever deleted.

Stdlib + sqlite3 only: the finance app imports it (records, check_screens, slip_log, clinic_lists, xray_noslip) and so does the
stand-alone xray_photo_nudge.py (by sys.path, read only). Computed per call from the tables (about 400 days, 600 photos);
never cached across requests.

DUTY_MAP alisha.xray_photo cannot call python: `xray_match.py --refresh` (cron, every 10 minutes 07:00-22:50 IST, tag
S1025_XRAY_MATCH) writes the whole answer into xray_day_state(day, clinic_id, state, photo_id, at) in one transaction; the duty
reads it while it is fresh (30 minutes), and when it is older it still trusts its 'filed' rows and adds the old two-day rule.
Each --refresh also writes STATE (/root/finance/xray_match.state.json): last_ok_iso / last_fail_iso, and watch_from_iso -- the
run's own time from 07:00 to 22:00 IST, else the next 07:00 -- which the health page's leg "x-ray match table" watches for 30
minutes: it can go red only between 07:30 and 22:30 (silent at night by the schedule, never by a guess).
CLI:  xray_match.py --refresh   write xray_day_state (FINANCE_DB, default /root/finance/finance.db)
      xray_match.py --dry       counts only, nothing written
No patient name, number or ID in this file (F-185).
"""
import datetime as dt
import json
import os
import re
import sqlite3
import sys

VERSION = "S1025 1"
DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
STATE = os.environ.get("XM_STATE", "/root/finance/xray_match.state.json")
WATCH_DAY = ("07:00:00", "22:00:00")  # a run in these hours is watched for 30 minutes (so red only by 22:30); a later one from 07:00
BEFORE_DAYS = 3                       # a photo up to 3 days BEFORE the X-ray day (a film dated early, an X-ray typed late)
AFTER_DAYS = 14                       # ... and up to 14 days after it (a photo put in the folder late)
STUCK_HOURS = 24                      # a plan this old is re-planned once; this long after the re-plan, it is stuck
FRESH_MINUTES = 30                    # the duty map trusts xray_day_state alone while it is this fresh
FILM_DAYS = 2                         # a filed day's further photo: 0 .. +2 days from the X-ray day, or the date of one it has
REPLAN_MARK = " · S1025 re-plan"
GONE_ANSWERS = ("not_xray", "no_docterz")      # a parked picture answered so is never on its way (K2 b)
STATES = ("filed", "filing", "issue", "open")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
STATE_DDL = ("CREATE TABLE IF NOT EXISTS xray_day_state (day TEXT NOT NULL, clinic_id TEXT NOT NULL, state TEXT NOT NULL, "
             "photo_id INTEGER, at TEXT NOT NULL, PRIMARY KEY (day, clinic_id))")
REPLAN_DDL = ("CREATE TABLE IF NOT EXISTS xray_replan (src_id TEXT PRIMARY KEY, replanned_at TEXT NOT NULL, "
              "planned_before TEXT NOT NULL DEFAULT '')")


def _ok_day(s):
    s = str(s or "")
    if not _DAY.fullmatch(s):
        return False
    try:
        dt.date.fromisoformat(s)
    except ValueError:
        return False
    return True


def _gap(a, b):
    return (dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days


def now_str(now=None):
    """'YYYY-MM-DD HH:MM:SS' -- the given clock, else the walk's pin (RECORDS_NOW / SLIP_NOW / XN_NOW), else the box's (IST)."""
    v = str(now or "") or os.environ.get("RECORDS_NOW", "") or os.environ.get("SLIP_NOW", "") or os.environ.get("XN_NOW", "")
    if v:
        try:
            return dt.datetime.fromisoformat(v.replace("T", " ")[:19]).strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _has(con, table):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


def _q(con, sql, args=()):
    cur = con.execute(sql, args)
    names = [c[0] for c in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def patient_days(con, today):
    """{(day, clinic ID): 'slip' | 'docterz'} through `today` -- records.xray_items' construction, the whole history."""
    out = {}
    for r in _q(con, "SELECT DISTINCT s.day AS day, s.clinic_id AS cid FROM slip s JOIN slip_item i ON i.slip_id=s.id "
                     "WHERE s.series='xp' AND s.state='ok' AND i.kind='xray' AND s.clinic_id<>'' AND s.day<=?", (today,)):
        if _ok_day(r["day"]):
            out[(r["day"], r["cid"])] = "slip"
    if _has(con, "clinic_day_line"):
        for r in _q(con, "SELECT DISTINCT business_date AS day, clinic_id AS cid FROM clinic_day_line WHERE section='xray' "
                         "AND clinic_id<>'' AND business_date<=?", (today,)):
            if _ok_day(r["day"]):
                out.setdefault((r["day"], r["cid"]), "docterz")
    return out


def _pairs(items, days_by_cid):
    """[(abs gap, before?, X-ray day, item order, item)] for every item x patient-day of its ID inside the window."""
    out = []
    for it in items:
        for d in days_by_cid.get(it["cid"], ()):
            g = _gap(it["day"], d)
            if -BEFORE_DAYS <= g <= AFTER_DAYS:
                out.append((abs(g), 0 if g >= 0 else 1, d, it["order"], it))
    out.sort(key=lambda p: p[:4])
    return out


def replan_rows(con):
    """{src_id: replanned_at} -- records' one re-plan of an old planned filing (empty when the table is not there yet)."""
    if not _has(con, "xray_replan"):
        return {}
    return {r["src_id"]: str(r["replanned_at"] or "") for r in _q(con, "SELECT src_id, replanned_at FROM xray_replan")}


def is_stuck(row, replan, now):
    """A planned filing re-planned once (xray_replan) at least STUCK_HOURS ago and not planned afresh since."""
    at = replan.get(row.get("src_id"))
    if not at:
        return False
    cut = (dt.datetime.fromisoformat(now) - dt.timedelta(hours=STUCK_HOURS)).strftime("%Y-%m-%d %H:%M:%S")
    return at <= cut and str(row.get("planned_at") or "") <= at


def filing_rows(con, now):
    """(filing, issue, stuck): the pictures still in the filing, by what they are. Each a dict src_id, cid, day, planned_at,
    orig_name, order."""
    if not _has(con, "xray_filing"):
        return [], [], []
    answers = {}
    if _has(con, "record_check"):
        for r in _q(con, "SELECT key, answer, note FROM record_check WHERE key LIKE 'xf:%' OR key LIKE 'pg:%'"):
            answers[r["key"]] = (str(r["answer"] or ""), str(r["note"] or ""))
    filed_src = set()
    if _has(con, "record_file"):
        filed_src = {str(r["source_ref"]) for r in _q(con, "SELECT source_ref FROM record_file WHERE kind='xray' AND state='ok' "
                                                         "AND source='xray_inbox' AND source_ref<>''")}
    replan = replan_rows(con)
    filing, issue, stuck = [], [], []
    for r in _q(con, "SELECT src_id, clinic_id, day, state, action, planned_at, orig_name FROM xray_filing "
                     "WHERE state IN ('planned','check') ORDER BY src_id"):
        sid = str(r["src_id"] or "")
        if not sid or sid in filed_src or not _ok_day(r["day"]):
            continue                                     # its own record is filed (the photo counts) / no day of its own
        x = {"src_id": sid, "cid": str(r["clinic_id"] or ""), "day": r["day"], "planned_at": str(r["planned_at"] or ""),
             "orig_name": str(r["orig_name"] or ""), "order": sid}
        a = answers.get("xf:" + sid)
        if ("pg:" + sid) in answers or (a and a[0] in GONE_ANSWERS):
            continue                                     # K2 b: answered or explained -- never on its way, planned or parked
        if r["state"] == "planned" and r["action"] == "file":
            if not x["cid"]:
                continue
            if is_stuck(x, replan, now):
                stuck.append(x)
            else:
                filing.append(x)
        elif r["state"] == "check" or (r["state"] == "planned" and r["action"] == "check"):
            if a and a[0] == "id_fixed" and re.fullmatch(r"\d{1,12}", a[1]):
                filing.append(dict(x, cid=a[1]))         # its ID given: the next filing run files it under that ID
            elif x["cid"]:
                issue.append(x)
    return filing, issue, stuck


class Match(object):
    """The answer for every X-ray patient-day."""

    def __init__(self, now, pdays):
        self.now = now
        self.today = now[:10]
        self.src = pdays                     # {(day, cid): 'slip' | 'docterz'}
        self.filed = {}                      # {(day, cid): [photo ids, nearest first]}
        self.filed_dates = {}                # {(day, cid): {the dates of its photos}}
        self.photo_day = {}                  # {photo id: (day, cid)}
        self.filing = set()                  # {(day, cid)}
        self.issue = set()                   # {(day, cid)}
        self.row_day = {}                    # {src_id: (day, cid)}
        self.stuck = []                      # [row dicts]
        self._days = {}
        for (d, c) in pdays:
            self._days.setdefault(c, []).append(d)
        for c in self._days:
            self._days[c].sort()

    def is_filed(self, day, cid):
        return (day, cid) in self.filed

    def photo_for(self, day, cid):
        p = self.filed.get((day, cid))
        return p[0] if p else None

    def state(self, day, cid):
        """'filed' | 'filing' | 'issue' | 'open', or None when (day, cid) is no X-ray patient-day."""
        k = (day, cid)
        if k in self.filed:
            return "filed"
        if k in self.filing:
            return "filing"
        if k in self.issue:
            return "issue"
        return "open" if k in self.src else None

    def takes(self, d, cid, pday):
        """May X-ray day (d, cid) take a photo dated pday? Inside -3 .. +14; once filed, only 0 .. +2 or one of its photos' dates."""
        g = _gap(pday, d)
        if not -BEFORE_DAYS <= g <= AFTER_DAYS:
            return False
        if (d, cid) not in self.filed:
            return True
        return 0 <= g <= FILM_DAYS or pday in self.filed_dates.get((d, cid), ())

    def near(self, cid, day, srcs=("slip", "docterz")):
        """Is there an X-ray patient-day of this ID (of these sources) that a photo of `day` could serve -- by the same rule as the
        match (takes)?"""
        if not _ok_day(day):
            return False
        return any(self.src.get((d, cid)) in srcs and self.takes(d, cid, day) for d in self._days.get(cid, ()))


def compute(con, now=None):
    """The match on this connection (read only). `now` 'YYYY-MM-DD HH:MM:SS' (default now_str())."""
    now = now_str(now)
    m = Match(now, patient_days(con, now[:10]))
    photos = []
    if _has(con, "record_file"):
        for r in _q(con, "SELECT id, clinic_id, day FROM record_file WHERE kind='xray' AND state='ok' ORDER BY id"):
            if _ok_day(r["day"]) and r["clinic_id"]:
                photos.append({"id": int(r["id"]), "cid": str(r["clinic_id"]), "day": r["day"], "order": int(r["id"])})
    used = set()
    for _a, _b, d, _o, p in _pairs(photos, m._days):
        if p["id"] in used or not m.takes(d, p["cid"], p["day"]):
            continue                                     # used; or a filed day and not one of its films (a follow-up X-ray)
        used.add(p["id"])
        m.filed.setdefault((d, p["cid"]), []).append(p["id"])
        m.filed_dates.setdefault((d, p["cid"]), set()).add(p["day"])
        m.photo_day[p["id"]] = (d, p["cid"])
    filing, issue, m.stuck = filing_rows(con, now)
    for rows, into, skip in ((filing, m.filing, ()), (issue, m.issue, (m.filing,))):
        open_days = {}
        for (d, c) in m.src:
            if (d, c) not in m.filed and not any((d, c) in s for s in skip):
                open_days.setdefault(c, []).append(d)
        used = set()
        for _a, _b, d, _o, x in _pairs(rows, open_days):
            if x["src_id"] in used:
                continue
            used.add(x["src_id"])
            into.add((d, x["cid"]))
            m.row_day[x["src_id"]] = (d, x["cid"])
    return m


def ensure_state(con):
    con.execute(STATE_DDL)


def ensure_replan(con):
    con.execute(REPLAN_DDL)


def refresh(con, now=None):
    """xray_day_state replaced whole, in one transaction: one row per X-ray patient-day. Returns {state: count}."""
    now = now_str(now)
    m = compute(con, now)
    rows = [(d, c, m.state(d, c), m.photo_for(d, c), now) for (d, c) in sorted(m.src)]
    con.execute("BEGIN IMMEDIATE")
    try:
        ensure_state(con)
        con.execute("DELETE FROM xray_day_state")
        con.executemany("INSERT INTO xray_day_state(day, clinic_id, state, photo_id, at) VALUES (?,?,?,?,?)", rows)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    n = {s: 0 for s in STATES}
    for r in rows:
        n[r[2]] = n.get(r[2], 0) + 1
    return n


def watch_from(now):
    """The time the health leg counts its 30 minutes from: the run itself inside WATCH_DAY (07:00-22:00, so its 30 minutes end by
    22:30), else the next 07:00 (silent at night)."""
    t = dt.datetime.fromisoformat(now)
    hm = t.strftime("%H:%M:%S")
    if WATCH_DAY[0] <= hm < WATCH_DAY[1]:
        return t.strftime("%Y-%m-%dT%H:%M:%S")
    day = t.date() if hm < WATCH_DAY[0] else t.date() + dt.timedelta(days=1)
    return "%sT%s" % (day.isoformat(), WATCH_DAY[0])


def write_state(ok, now, path=None):
    """STATE for the health page: a good run moves last_ok_iso and watch_from_iso, a failed one last_fail_iso. Never raises."""
    path = path or STATE
    try:
        try:
            with open(path, encoding="utf-8") as fh:
                st = json.load(fh)
            if not isinstance(st, dict):
                st = {}
        except (OSError, ValueError):
            st = {}
        iso = now.replace(" ", "T")
        st.setdefault("last_ok_iso", "")
        st.setdefault("last_fail_iso", "")
        st.setdefault("watch_from_iso", "")
        if ok:
            st["last_ok_iso"] = iso
            st["watch_from_iso"] = watch_from(now)
        else:
            st["last_fail_iso"] = iso
        st["version"] = VERSION
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(st, fh, indent=1)
        os.replace(tmp, path)
    except Exception:                                    # noqa: BLE001
        pass


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--refresh" in argv:
        now = now_str()
        try:
            con = sqlite3.connect(DB, timeout=30, isolation_level=None)
            try:
                n = refresh(con, now)
            finally:
                con.close()
        except Exception as ex:                          # noqa: BLE001 -- said in STATE (the leg goes red) and here
            write_state(False, now)
            print("%s S1025 xray_day_state NOT written: %s" % (now, type(ex).__name__))
            return 1
        write_state(True, now)
        print("%s S1025 xray_day_state: %s" % (now_str(), " ".join("%s %d" % (k, v) for k, v in sorted(n.items()))))
        return 0
    if "--dry" in argv:
        con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=10)
        try:
            m = compute(con)
        finally:
            con.close()
        n = {}
        for k in m.src:
            s = m.state(*k)
            n[s] = n.get(s, 0) + 1
        print("DRY %s: patient-days %d (%s), photos used %d, stuck %d; nothing written" % (
            m.now, len(m.src), " ".join("%s %d" % (k, v) for k, v in sorted(n.items())), len(m.photo_day), len(m.stuck)))
        return 0
    print("usage: xray_match.py --refresh | --dry")
    return 2


if __name__ == "__main__":
    sys.exit(main())
