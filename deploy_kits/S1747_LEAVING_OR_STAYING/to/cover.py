#!/usr/bin/env python3
"""cover.py -- S1546_ABSENCE_COVER (the parent, S755, 22-Dec-2026; the owner's list of 10:25, D1602, and his BUILD 13:54 on the four screens of canvas
XGpwJsuyyVWEJPmMAigoeM). WORK PASSES ON WHEN SOMEONE IS ABSENT.

  ABSENT   leave marked in the staff register for today: at once. Else no punch by that person's hour: Alisha 12:00, Shivani 9:00, Shavez 10:30, the others one
           hour after their duty starts (a Sunday: one hour after the Sunday duty, for everyone). Never when no punch of the day has reached the server, never on a
           closed day, never for a name the machine does not hold once. While the machine is silent nobody NEW is counted absent. A punch-in ends it at once.
  COVER    Alisha -> Shivani while she stays, then Shavez . Shivani -> Shavez . Shavez -> Shivani . Shivani and Shavez -> Alisha, and he is told . Sukhveer -> Ranjit .
           Awdhesh -> Shavez, then Bhati . Amir, Darpan, Bhati -> nobody: it waits, and he is told.
  WORK     the same day's alone, read through the readers that already count it (aaj_kaam.Reader, morning_entry.Morning, slip_log, reception_home.phase, day_check
           .staff_lines) -- no count of its own. Missed calls and follow-ups are the portal's: the page asks its doors. Overdue and old calls wait.
  SCREENS  a box "Alisha ka kaam" at the top of the cover's own home: /finance/cover/api/box.js, put on every staff home by home_foot.foot(). His page /finance/cover:
           absent today, the list with a switch for each line, "Give to someone else today". A line on his Tasks page leads there (/finance/cover/api/line.js).
  SWITCH   setting cover.on ('1' = on; OFF AT INSTALL): off, no staff screen changes and nothing is sent; his page works and says what would happen.
  TABLES   its own (F-303): cover_item (a line first seen open, when it was done, who had the work then) . cover_give (his "today" choice) . cover_told (a notice, claimed
           before it is sent) . cover_abs (first counted absent). A tick of Alisha's evening goes into her own home_tick, and cover_item says who tapped.
Every part alone: a line that cannot be read says so and is never a tick. No patient name or number in this file (F-185).

    /root/wa/venv/bin/python3 -B /root/finance/cover.py --sweep [--db PATH]     (cron # S1546_COVER, every 5 minutes, 07:00 to 21:55)
    /root/wa/venv/bin/python3 -B /root/finance/cover.py --status [--db PATH]    (read only)
"""
import argparse
import datetime as dt
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = "S1546_ABSENCE_COVER"
VERSION = "S1546 1.0"
DB_DEFAULT = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
LIVE_DB = os.environ.get("MORNING_LIVE_DB", "/root/finance/finance.db")
SR_DB = os.environ.get("FINANCE_ATTENDANCE_DB", "/root/staff_register/staff_register.db")
ATT_DIR = os.environ.get("CONSOLE_ATT_DIR", "/root")
PORTAL_DIR = os.environ.get("COVER_PORTAL_DIR", "/root/portal")
PAGE = "/finance/cover"
OWNER = "manoj"
STAFF_PATHS = (PAGE + "/api/box", PAGE + "/api/box.js", PAGE + "/api/tick")
PUSH = None                                 # the walk: (title, body, tag) -> (sent, why)
SILENT = None                               # the walk: () -> bool
NOW = None                                  # the walk: () -> datetime

# login: name, the machine's first names, a woman, the hour counted absent from (None = one hour after duty start)
PEOPLE = {
    "alisha": dict(name="Alisha", keys=("alisha",), f=True, at="12:00"),
    "shivani": dict(name="Shivani", keys=("shivani",), f=True, at="09:00"),
    "shavez": dict(name="Shavez", keys=("shavez",), f=False, at="10:30"),
    "sukhveer": dict(name="Sukhveer", keys=("sukhveer",), f=False, at=None),
    "awdhesh": dict(name="Awdhesh", keys=("awdhesh", "avdesh"), f=False, at=None),
    "amir": dict(name="Amir", keys=("amir",), f=False, at=None),
    "darpan": dict(name="Darpan", keys=("darpan",), f=False, at=None),
    "bhati": dict(name="Bhati", keys=(), f=False, at=None),
    "ranjit": dict(name="Ranjit", keys=("ranjit", "ranjeet"), f=False, at=None),
}
CHAIN = {"alisha": ("shivani", "shavez"), "shivani": ("shavez", "alisha"), "shavez": ("shivani", "alisha"), "sukhveer": ("ranjit",), "awdhesh": ("shavez", "bhati"),
         "amir": (), "darpan": (), "bhati": ()}
GIVE_TO = {"alisha": ("shivani", "shavez"), "shivani": ("shavez", "alisha"), "shavez": ("shivani", "alisha"), "sukhveer": ("ranjit", "shavez"),
           "awdhesh": ("shavez", "shivani", "alisha")}
NOBODY = ("amir", "darpan", "bhati")
# his list, line by line: key, who, to whom, absent from
RULES = (("alisha", "Alisha", "Shivani while she stays, then Shavez", "12:00"), ("shivani", "Shivani", "Shavez", "9:00"),
         ("shivani_alisha", "Shivani and Alisha", "Shavez", "9:00, 12:00"), ("shavez", "Shavez", "Shivani, with the Marg sale report and closing stock", "10:30"),
         ("shivani_shavez", "Shivani and Shavez", "Alisha; you are told", "9:00, 10:30"), ("sukhveer", "Sukhveer", "Ranjit", "1 hour late"),
         ("awdhesh", "Awdhesh (X-ray room)", "Shavez, then Bhati", "1 hour late"), ("nobody", "Amir, Darpan, Bhati", "Nobody. It waits; you are told", "1 hour late"))
TICK_WORDS = {"tubes": ("Tubes aur syringe poore karna", "Tubes and syringes filled"), "charge": ("Mobile charge par lagana", "Mobiles on charge"),
              "stmt": ("Lab statement print karna", "Lab statement printed")}
DDL = ("CREATE TABLE IF NOT EXISTS cover_item (day TEXT NOT NULL, who TEXT NOT NULL, k TEXT NOT NULL, seen_at TEXT NOT NULL, done_at TEXT NOT NULL DEFAULT '', "
       "by_whom TEXT NOT NULL DEFAULT '', PRIMARY KEY (day, who, k))",
       "CREATE TABLE IF NOT EXISTS cover_give (day TEXT NOT NULL, who TEXT NOT NULL, to_login TEXT NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (day, who))",
       "CREATE TABLE IF NOT EXISTS cover_told (day TEXT NOT NULL, k TEXT NOT NULL, at TEXT NOT NULL, result TEXT NOT NULL DEFAULT '', PRIMARY KEY (day, k))",
       "CREATE TABLE IF NOT EXISTS cover_abs (day TEXT NOT NULL, who TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (day, who))")


def now_ist():
    if NOW is not None:
        return NOW()
    v = os.environ.get("COVER_NOW", "")
    if v:
        return dt.datetime.fromisoformat(v)
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None, microsecond=0)


def _q(con, sql, args=()):
    """Rows, or [] while a table of this file has not been made yet."""
    try:
        return con.execute(sql, args).fetchall()
    except sqlite3.OperationalError:
        return []


def setting(con, key, default=""):
    r = con.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    return str(r[0]).strip() if r else default


def is_on(con):
    return setting(con, "cover.on") == "1"


def rule_on(con, key):
    return setting(con, "cover.rule." + key, "1") != "0"


def ensure(con):
    for s in DDL:
        con.execute(s)
    con.commit()


# ============================================================================================ who is here
def _att():
    if ATT_DIR not in sys.path:
        sys.path.append(ATT_DIR)
    import att_core                                                 # noqa: PLC0415 -- the attendance engine: names, duty hours, punches
    return att_core


def _portal(name):
    if PORTAL_DIR not in sys.path:
        sys.path.append(PORTAL_DIR)
    return __import__(name)


def _silent(now):
    if SILENT is not None:
        return SILENT()
    try:
        return bool(_portal("presence").machine_silent(None, now))
    except Exception:                                               # noqa: BLE001 -- not known is not silent, as presence itself says
        return False


def _left(ts, lg="", now=None):
    """He has punched out: the reception phone's own rule (phone_desk.turns). S1747: or Shivani said she was leaving, or did not answer (stay_ask.py)."""
    try:
        D = _portal("phone_desk")
        t = D.turns_of(lg, ts, now.date().isoformat(), now) if now is not None and hasattr(D, "turns_of") else D.turns(ts)
        return bool(t) and t[-1][1] == "out"
    except Exception:                                               # noqa: BLE001
        return False


def closed(day):
    """The clinic is closed that day, by the staff register."""
    c = None
    try:
        c = sqlite3.connect("file:%s?mode=ro" % SR_DB, uri=True, timeout=5)
        return bool(_q(c, "SELECT 1 FROM festival_day WHERE fest_date=? AND clinic_closed=1", (day,)) or _q(c, "SELECT 1 FROM clinic_holiday WHERE reg_date=?", (day,)))
    except sqlite3.Error:
        return False
    finally:
        if c is not None:
            c.close()


def on_leave(day):
    """{machine id} marked on leave or absent in the staff register for that day."""
    c = None
    try:
        c = sqlite3.connect("file:%s?mode=ro" % SR_DB, uri=True, timeout=5)
        out = {int(r[0]) for r in _q(c, "SELECT staff_id FROM daily_register WHERE reg_date=? AND (COALESCE(leave_kind,'')<>'' OR COALESCE(absence_type,'')<>'')", (day,))}
        return out | {int(r[0]) for r in _q(c, "SELECT staff_id FROM leave_sanction WHERE status='approved' AND from_date<=? AND to_date>=?", (day, day))}
    except sqlite3.Error:
        return set()
    finally:
        if c is not None:
            c.close()


def _usual(uid, day, days_with):
    """Someone who does not come every day (Amir): expected today only if he came on this weekday in at least three of the last four weeks."""
    return sum(1 for w in range(1, 5) if (uid, day - dt.timedelta(days=7 * w)) in days_with) >= 3


def people(con, now):
    """{login: dict(known, inn, at, left, absent, why, frm)}. why: 'leave' or 'punch'."""
    ac, day = _att(), now.date()
    staff, by, days_with, feed = ac.load_staff(), {}, set(), False
    for uid, t in ac.load_punches():
        days_with.add((uid, t.date()))
        if t.date() == day and t <= now:
            by.setdefault(uid, []).append(t)
            feed = True
    iso, shut = day.isoformat(), closed(day.isoformat())
    leave, silent = on_leave(iso), _silent(now)
    was = {r[0] for r in _q(con, "SELECT who FROM cover_abs WHERE day=?", (iso,))}
    out = {}
    for lg, p in PEOPLE.items():
        e = dict(known=False, inn=False, at="", left=False, absent=False, why="", frm="")
        out[lg] = e
        if lg == "bhati":                                           # not on the machine: his own answer on the petty book
            r = _q(con, "SELECT status FROM petty_available WHERE day=?", (iso,))
            e.update(known=bool(r), inn=bool(r) and r[0][0] == "yes", absent=bool(r) and r[0][0] == "no" and not shut, why="said")
            continue
        hit = [(u, s) for u, s in staff.items() if s["active"] and (s["name"].split() or [""])[0].lower() in p["keys"]]
        if len(hit) != 1:                                           # not there, or two of that name: never a guess
            continue
        uid, s = hit[0]
        ts = sorted(by.get(uid, []))
        e.update(known=True, inn=bool(ts), at=ts[0].strftime("%H:%M") if ts else "", left=_left(ts, lg, now) if ts else False)
        sun = day.weekday() == 6
        start = s["sun_start"] if sun else s["wd_start"]
        frm = dt.datetime.strptime(p["at"], "%H:%M").time() if (p["at"] and not sun) else \
            ((dt.datetime.combine(day, start) + dt.timedelta(hours=1)).time() if start else None)
        e["frm"] = frm.strftime("%H:%M") if frm else ""
        if ts or shut:
            continue
        if uid in leave:
            e.update(absent=True, why="leave")
        elif frm and now.time() >= frm and feed and (not silent or lg in was) and (lg != "amir" or _usual(uid, day, days_with)):
            e.update(absent=True, why="punch")
    return out


def rule_of(who, gone):
    """The line of his list that decides this person today."""
    if who in NOBODY:
        return "nobody"
    if who in ("shivani", "shavez") and {"shivani", "shavez"} <= gone:
        return "shivani_shavez"
    if who in ("shivani", "alisha") and {"shivani", "alisha"} <= gone:
        return "shivani_alisha"
    return who


def assign(con, now, ppl=None):
    """[dict(who, why, to, given, rule_on, tell)] for everyone absent today, in the order of PEOPLE."""
    ppl = ppl or people(con, now)
    gone = {lg for lg, e in ppl.items() if e["absent"]}
    give = {r[0]: r[1] for r in _q(con, "SELECT who, to_login FROM cover_give WHERE day=?", (now.date().isoformat(),))}
    out = []
    for who in CHAIN:
        if who not in gone:
            continue
        rk = rule_of(who, gone)
        free = lambda x: x not in gone and not ppl[x]["left"]       # noqa: E731 -- not in yet, but not absent either: it is his when he comes
        to, given, on = None, False, rule_on(con, rk)
        if on:
            to = next((x for x in CHAIN[who] if free(x)), None)
        if give.get(who) and free(give[who]):                       # his own word for today stands before the list
            to, given, on = give[who], True, True
        tell = on and not given and (to is None or (rk == "shivani_shavez" and to == "alisha") or to == "bhati")
        out.append(dict(who=who, why=ppl[who]["why"], to=to, given=given, rule=rk, rule_on=on, tell=tell))
    return out


# ============================================================================================ the work of the day
class Work:
    """One request's reading. Each count comes from the reader that already owns it; one that fails says 'err'."""

    def __init__(self, con, now):
        self.con, self.now, self.day, self._memo = con, now, now.date().isoformat(), {}

    def once(self, key, fn):
        if key not in self._memo:
            try:
                self._memo[key] = fn()
            except Exception as ex:                                 # noqa: BLE001 -- this line alone says it was not read
                print("%s %s: %s" % (KIT, key, type(ex).__name__), file=sys.stderr)
                self._memo[key] = None
        return self._memo[key]

    def duty(self, lid):
        def rd():
            import aaj_kaam as A                                    # noqa: PLC0415
            r = A.Reader(self.con.execute("PRAGMA database_list").fetchone()[2], self.now)
            try:
                return {k: r.item(k) for k in DUTIES}
            finally:
                r.close()
        got = self.once("duties", rd)
        it = (got or {}).get(lid)
        return None if it is None or it.get("err") else int(it["n"])

    def morning(self, key):
        """0 done, 1 open, None not read; '' when this line is not asked today."""
        def rd():
            import morning_entry as me                              # noqa: PLC0415
            m = me.Morning(self.con.execute("PRAGMA database_list").fetchone()[2], self.con, now=self.now)
            try:
                return m.live_today()
            finally:
                m.close()
        got = self.once("morning", rd)
        if got is None:
            return None
        s = got.get(key)
        return "" if s is None else (None if s.get("err") else (0 if s["done"] else 1))

    def xray(self):
        def rd():
            import slip_log                                         # noqa: PLC0415
            x = [r for r in slip_log.xray_pending(self.con) if r["st"] != "mailed"]
            return sum(1 for r in x if str(r["day"]) == self.day), sum(1 for r in x if str(r["day"]) < self.day)
        return self.once("xray", rd)

    def blood(self):
        def rd():
            import slip_log                                         # noqa: PLC0415
            return sum(1 for r in slip_log.blood_pending(self.con)[0] if r["st"] != "later")
        return self.once("blood", rd)

    def slips(self):
        def rd():
            import day_check                                        # noqa: PLC0415
            s = day_check.staff_lines(self.con, {"user": "shavez"})
            return int(s["open"]), (s["days"] or [""])[-1]
        return self.once("slips", rd)

    def orders(self):
        a = [self.duty(k) for k in ("reception.medicine_orders", "reception.bill_scan", "reception.order_arrival")]
        return None if any(x is None for x in a) else sum(a)

    def docterz(self):
        def rd():
            import reception_home                                   # noqa: PLC0415 -- S1548: her own page's rule
            return sum(1 for done in reception_home.night_reports(self.con, self.day).values() if not done)
        return self.once("docterz", rd)


DUTIES = ("reception.medicine_orders", "reception.bill_scan", "reception.order_arrival", "shavez.sale_report", "shavez.closing_stock")


def L(k, hi, en, n, go="", say=None, **x):
    return dict(dict(k=k, hi=hi, en=en, n=n, go=go, say=say or ""), **x)


def lines(W, who, skip=()):
    """The same-day work of one absent person. n: how many wait (None: not read). kind 'calls' / 'missed': the page asks the portal. A line not asked today is left out."""
    now, out = W.now, []
    missed = L("missed", "Missed call wapas karna", "Missed calls", None, "/portal/console/staff?tab=missed", kind="missed")
    orders = L("orders", "Sanjeevni order aur bill scan", "Medicine orders and bill scans", W.orders(), "/finance/porders") if who in ("shivani", "alisha") else None
    if who == "shivani":
        out += [missed, L("calls", "Aaj ke follow-up call", "Today's follow-up calls", None, "/portal/console/staff?tab=calls", kind="calls")]
        for key, hi, en, go in (("film", "X-ray film ginti", "Film count", "/finance/slips/film/subah"), ("register", "Docterz collection (kal ka)", "Docterz collection", "/finance/clinic/register"),
                                ("docterz", "Kal raat ki Docterz report", "Last night's Docterz reports", "")):
            n = W.morning(key)
            if n != "":
                out.append(L(key, hi, en, n, go))
        x = W.xray()
        out += [L("xray_old", "Kal shaam ke X-ray ki photo", "X-ray photos of yesterday", None if x is None else x[1], "/finance/slips/pending?t=xray"), orders]
    elif who == "alisha":
        import reception_home as RH                                 # noqa: PLC0415
        ph, x = RH.phase(now), W.xray()
        out += [missed, L("xray_today", "Subah ke X-ray ki photo", "X-ray photos of today", None if x is None else x[0], "/finance/slips/pending?t=xray"),
                L("blood", "Blood report jo lab ne nahi bheji", "Blood reports the lab has not sent", W.blood(), "/finance/slips/pending?t=blood"), orders]
        tk = RH.ticks(W.con, "alisha", W.day)
        for k in (("tubes", "charge") if ph != "day" else ()) + (("stmt",) if ph == "night" else ()):
            out.append(L(k, TICK_WORDS[k][0], TICK_WORDS[k][1], 0 if k in tk else 1, "/finance/lab/statement" if k == "stmt" else "", tick=1, at=tk.get(k, "")))
        if ph == "night" and now.weekday() != 6:
            out.append(L("night_docterz", "Aaj ki Docterz ki dono report", "Tonight's two Docterz reports", W.docterz(), ""))
    elif who == "shavez":
        s = W.slips()
        out += [L("sale", "Marg sale report", "Marg sale report", W.duty("shavez.sale_report"), "/finance/reports/aaj", "dopahar tak"),
                L("stock", "Closing stock", "Closing stock", W.duty("shavez.closing_stock"), "/finance/reports/aaj", "dopahar tak"),
                L("slips", "Slip milaan (parchi aur Docterz)", "Slip corrections", None if s is None else s[0], "/finance/clinic/check/%s#check" % s[1] if s and s[1] else "/finance/clinic/check/mine")]
    elif who == "sukhveer":
        out.append(L("blood", "Blood report lab se mail karna", "Blood reports to mail", W.blood(), "/finance/slips/pending"))
    elif who == "awdhesh":
        n = W.once("room", lambda: int(W.con.execute("SELECT COUNT(*) FROM slip WHERE day=? AND series='xp' AND state='ok'", (W.day,)).fetchone()[0]))
        out.append(L("room", "X-ray room sambhalna", "X-ray room", n, "/finance/slips?s=room", "aaj %s parchi" % n if n is not None else "", info=1))
    return [x for x in out if x is not None and x["k"] not in skip]


WAITS = {"alisha": ("overdue", "Waiting for tomorrow: her overdue calls"), "shavez": ("lapsed", "Waiting for him: his old calls, the procedure kit, repairs (these open on his login alone)")}


def build(con, now):
    """The whole day: [dict(who, ..., items)] -- each item with done / open; a line seen open and now at nothing is done, with its time once a sweep has seen it."""
    W, out, day = Work(con, now), [], now.date().isoformat()
    ppl = people(con, now)
    seen = {}
    for r in _q(con, "SELECT who, k, done_at, by_whom FROM cover_item WHERE day=?", (day,)):
        seen[(r[0], r[1])] = (r[2], r[3])
    used = {}                                                       # two absent with one cover: a shared line is said once
    for a in assign(con, now, ppl):
        its = [] if a["who"] in NOBODY else lines(W, a["who"], used.get(a["to"], ()))
        keep = []
        for x in its:
            was = seen.get((a["who"], x["k"]))
            x["state"] = "ask" if x.get("kind") else ("info" if x.get("info") else ("err" if x["n"] is None else ("open" if x["n"] else "done")))
            if x["state"] == "done" and was is None and not x.get("at"):
                continue                                            # nothing was ever there today: not a line, not a tick
            if x["state"] == "done":
                x["at"] = x.get("at") or (was[0][11:16] if was and was[0] else "")
                x["by"] = was[1] if was else ""
            keep.append(x)
        used.setdefault(a["to"], set()).update(x["k"] for x in its if x["k"] in ("missed", "orders", "blood"))
        out.append(dict(a, name=PEOPLE[a["who"]]["name"], items=keep))
    return out, ppl


# ============================================================================================ the sweep
def _live(con):
    try:
        p = con.execute("PRAGMA database_list").fetchone()[2]
        return bool(p) and os.path.realpath(p) == os.path.realpath(LIVE_DB)
    except sqlite3.Error:
        return False


def _push(con, title, body, tag):
    if PUSH is not None:
        return PUSH(title, body, tag)
    if not _live(con):
        return 0, "not the live database"
    import day_check                                                # noqa: PLC0415 -- his own devices only (S962)
    return day_check._s962_push(con, (OWNER,), title, body, PAGE, tag)


def notice(a):
    n, to = a["name"], PEOPLE[a["to"]]["name"] if a["to"] else ""
    if a["rule"] == "shivani_shavez" and a["to"]:
        return "both", "Shivani and Shavez are absent", "Alisha has their work today. Tap to see it or to give it to someone else."
    if a["to"] == "bhati":
        return a["who"], "%s and Shavez are absent" % n, "The X-ray room is Bhati's today. His page does not show it: please tell him."
    if a["who"] in NOBODY:
        return a["who"], "%s is absent" % n, "Nobody takes %s work: it waits." % ("his" if not PEOPLE[a["who"]]["f"] else "her")
    return a["who"], "%s is absent, and so is the cover" % n, "The work waits. Tap to give it to someone."


def sweep(con, now=None):
    now = now or now_ist()
    if not is_on(con):
        return "off (cover.on)"
    ensure(con)
    day, at = now.date().isoformat(), now.strftime("%Y-%m-%d %H:%M:%S")
    rows, _p = build(con, now)
    told = 0
    for a in rows:
        con.execute("INSERT OR IGNORE INTO cover_abs (day, who, at) VALUES (?,?,?)", (day, a["who"], at))
        for x in a["items"]:
            if x["state"] == "open":
                con.execute("INSERT OR IGNORE INTO cover_item (day, who, k, seen_at) VALUES (?,?,?,?)", (day, a["who"], x["k"], at))
                con.execute("UPDATE cover_item SET done_at='', by_whom='' WHERE day=? AND who=? AND k=? AND done_at<>''", (day, a["who"], x["k"]))
            elif x["state"] == "done":
                con.execute("UPDATE cover_item SET done_at=?, by_whom=? WHERE day=? AND who=? AND k=? AND done_at=''", (at, a["to"] or "", day, a["who"], x["k"]))
        con.commit()
        if a["tell"] and 8 <= now.hour < 21:
            k, title, body = notice(a)
            if con.execute("INSERT OR IGNORE INTO cover_told (day, k, at, result) VALUES (?,?,?,'sending')", (day, k, at)).rowcount == 1:
                con.commit()                                        # claimed first: a crash after the send never sends it again
                try:
                    s, why = _push(con, title, body, "cover-%s-%s" % (k, day))
                except Exception as ex:                             # noqa: BLE001
                    s, why = 0, type(ex).__name__
                con.execute("UPDATE cover_told SET result=? WHERE day=? AND k=?", ("sent %s" % s if s else "not sent: %s" % why, day, k))
                con.commit()
                told += 1
    return "%s: absent %s, told %d" % (day, ", ".join("%s>%s" % (a["who"], a["to"] or "-") for a in rows) or "nobody", told)


# ============================================================================================ the screens
def box_of(con, login, now, rows=None):
    """What one login has of someone else's today."""
    out = []
    if rows is None and not any(a["to"] == login for a in assign(con, now)):
        return out                                                  # nothing is his today: the day's work is not read for a home that shows nothing
    for a in (rows if rows is not None else build(con, now)[0]):
        if a["to"] != login:
            continue
        p = PEOPLE[a["who"]]
        why = "Aaj %s %s." % (p["name"], ("chhutti par hain" if a["why"] == "leave" else "nahi aay%s hain" % ("i" if p["f"] else "e")))
        if a["given"]:
            why += " Yeh kaam Dr Manoj ne aapko diya hai."
        elif a["who"] == "alisha" and login == "shivani":
            why += " Aap jab tak hain, yeh aapke paas hai."
        else:
            why += " Unke punch karte hi jo bacha hai, wapas unke paas jayega."
        its = [dict(k=x["k"], t=x["hi"], n=x["n"], go=x["go"], say=x["say"], state=x["state"], kind=x.get("kind", ""), tick=x.get("tick", 0), at=x.get("at", "")) for x in a["items"]]
        out.append(dict(who=a["who"], title="%s ka kaam" % p["name"], why=why, items=its,
                        foot="Jaate samay punch out kijiye. Jo bacha hai, woh Shavez ko chala jayega." if a["who"] == "alisha" and login == "shivani" and not a["given"] else ""))
    return out


def owner_state(con, now):
    rows, ppl = build(con, now)
    out = []
    for a in rows:
        to = PEOPLE[a["to"]]["name"] if a["to"] else ""
        p = PEOPLE[a["who"]]
        had = [r[0] for r in _q(con, "SELECT at FROM cover_abs WHERE day=? AND who=?", (now.date().isoformat(), a["who"]))]
        out.append(dict(who=a["who"], name=a["name"], why={"leave": "on leave", "said": "said he is not coming", "punch": "no punch by %s" % ppl[a["who"]]["frm"]}[a["why"]],
                        to=a["to"] or "", have=("%s has %s work%s" % (to, "her" if p["f"] else "his", " (your choice)" if a["given"] else "")) if to else
                        ("Nobody has %s work. It waits." % ("her" if p["f"] else "his") if a["rule_on"] else "This line is switched off. The work waits."),
                        given=a["given"], since=had[0][11:16] if had else "",
                        items=[dict(k=x["k"], t=x["en"], n=x["n"], state=x["state"], kind=x.get("kind", ""), at=x.get("at", ""), by=PEOPLE.get(x.get("by") or "", {}).get("name", "")) for x in a["items"]],
                        waits=WAITS.get(a["who"], ("", ""))[1], may=[[x, PEOPLE[x]["name"]] for x in GIVE_TO.get(a["who"], ()) if x != a["to"] and not ppl[x]["absent"] and not ppl[x]["left"]]))
    off = [PEOPLE[k]["name"] for k in PEOPLE if k not in ("bhati", "ranjit") and not ppl[k]["known"]]
    return dict(ok=True, on=is_on(con), now=now.strftime("%H:%M"), day="%s %s" % (("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[now.weekday()], now.strftime("%d-%b")), absent=out,
                rules=[dict(k=k, a=a, b=b, t=t, on=rule_on(con, k)) for k, a, b, t in RULES], unknown=off)


BOX_JS = r"""/* S1546 */(function(){
if(window.__s1546)return;window.__s1546=1;
var AS='';try{AS=new URLSearchParams(location.search).get('as')||'';}catch(e){}
var Q=AS?('?as='+encodeURIComponent(AS)):'';
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function j(u,o){return fetch(u,Object.assign({credentials:'same-origin',cache:'no-store'},o||{})).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;});}
var st=el('style');st.textContent='.cv{background:#FFF6E3;border:1px solid #E6C688;border-radius:12px;overflow:hidden;color:#161C1A;width:100%}.cv .h{display:flex;align-items:center;justify-content:space-between;gap:10px;background:#8A5A00;color:#fff;padding:8px 12px}.cv h2{margin:0;font-size:15px;font-weight:800}.cv .h span span{font-size:12px;display:block}.cv .h>b{font-size:14px;white-space:nowrap}.cv .b{padding:0 12px 4px}.cv .r{display:flex;align-items:center;justify-content:space-between;gap:10px;min-height:44px;border-top:1px solid #F0D9A8;font-size:13.5px;color:inherit;text-decoration:none}.cv .r:first-child{border-top:0}.cv .r>span{min-width:0;flex:1}.cv .r>b{font-size:12.5px;white-space:nowrap}.cv button{font:800 12px inherit;font-family:inherit;min-height:44px;padding:0 12px;border:1px solid #0E6E5C;border-radius:8px;background:#fff;color:#0E6E5C;cursor:pointer}.cv button.on{background:#0E6E5C;color:#fff}.cv .f{font-size:13px;padding:8px 12px;border-top:1px solid #E6C688;background:#fff}#s1546box{display:flex;flex-direction:column;gap:9px}@media(min-width:900px){.cv .b{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:32px}.cv .r,.cv .r:first-child{border-top:0;border-bottom:1px solid #F0D9A8}}';
document.head.appendChild(st);
var H=el('div');H.id='s1546box';H.hidden=true;H.style.display='none';
function place(){if(H.parentNode)return true;var m=document.querySelector('main'),h=m&&m.querySelector('.hd');if(!m)return false;if(h&&h.parentNode===m)m.insertBefore(H,h.nextSibling);else m.insertBefore(H,m.firstChild);return true;}
var RED='#B23A2E',AMB='#8A5A00',GRN='#0E6E5C',busy=false;
function sh(u){return (typeof u==='string'&&/^\/(?!\/)/.test(u))?u:'';}
function link(u){u=sh(u);if(u&&AS&&/^\/portal\/console\/staff/.test(u))u+='&as='+encodeURIComponent(AS);return u;}
function row(x,done){var u=x.tick?'':link(x.go),r=el(u?'a':'div','r');if(u)r.href=u;r.appendChild(el('span',null,x.t));var b=el('b');r.appendChild(b);
 function set(t,c,d){b.textContent=t;b.style.color=c;x.d=d;done();}
 if(x.state==='info'){b.textContent=x.say;b.style.color=AMB;x.d=2;return r;}
 if(x.state==='err'){b.textContent='abhi nahi khula';b.style.color=AMB;x.d=0;return r;}
 if(x.state==='done'){b.textContent='✓'+(x.at?' '+x.at:'');b.style.color=GRN;x.d=1;return r;}
 if(x.kind){b.textContent='…';x.d=2;j('/portal/console/staff/api/'+(x.kind==='missed'?'lists':'line')+Q).then(function(d){
   if(!d||!d.ok||(x.kind==='missed'&&(!d.tabs||d.carry_ok===false))||(x.kind==='calls'&&!d.today)){set('abhi nahi khula',AMB,0);return;}
   if(x.kind==='missed'){var n=(d.tabs.missed||[]).length;set(n?(n+' baaki'):'✓',n?RED:GRN,n?0:1);return;}
   var a=Number(d.today.called||0),t=Number(d.today.due||0);set(t?(a+' / '+t):'✓',a<t?RED:GRN,a<t?0:1);});return r;}
 x.d=0;b.style.color=AMB;b.textContent=x.say||(Number(x.n)>1?(x.n+' baaki'):'baaki');
 if(x.tick){var W0=x.go?'Print →':'Tick karein',B=el('button',null,W0),z=0,h;B.type='button';r.appendChild(B);B.onclick=function(){
   if(AS){B.textContent='Preview only';setTimeout(function(){B.textContent=W0;},2000);return;}
   if(!x.go&&!z){z=1;B.textContent='Pakka?';B.classList.add('on');h=setTimeout(function(){z=0;B.textContent=W0;B.classList.remove('on');},5000);return;}
   clearTimeout(h);B.disabled=true;B.textContent='…';j('/finance/cover/api/tick',{method:'POST',keepalive:true,headers:{'Content-Type':'application/json'},body:JSON.stringify({who:x.who,k:x.k})}).then(function(d){
    if(x.go){location.href=sh(x.go);return;}if(d&&d.ok){load();return;}z=0;B.disabled=false;B.classList.remove('on');B.textContent='Nahi hua, dobara';});};}
 return r;}
function load(){if(busy)return;busy=true;j('/finance/cover/api/box'+Q).then(function(d){busy=false;if(!d||!d.ok)return;if(!place())return;
 var N=[];(d.boxes||[]).forEach(function(k){var s=el('section','cv'),h=el('div','h'),w=el('span'),n=el('b'),b=el('div','b');w.appendChild(el('h2',null,k.title));w.appendChild(el('span',null,k.why));h.appendChild(w);h.appendChild(n);s.appendChild(h);
  function cnt(){var o=k.items.filter(function(x){return x.d===0;}).length,w2=k.items.some(function(x){return x.kind&&x.d===2;}),i=k.items.length&&k.items.every(function(x){return x.state==='info';});n.textContent=i?'':(o?(o+' baaki'):(w2?'…':'✓'));}
  k.items.forEach(function(x){x.who=k.who;b.appendChild(row(x,cnt));});if(!k.items.length)b.appendChild(el('div','r','Abhi kuch baaki nahi ✓'));cnt();s.appendChild(b);if(k.foot)s.appendChild(el('div','f',k.foot));N.push(s);});
 if(d.note&&N.length)N.unshift(el('div','cv f',d.note));
 H.textContent='';N.forEach(function(x){H.appendChild(x);});H.hidden=!N.length;H.style.display=N.length?'':'none';});}
load();setInterval(function(){if(!document.hidden&&!H.querySelector('button.on'))load();},90000);document.addEventListener('visibilitychange',function(){if(!document.hidden)load();});
})();"""

LINE_JS = r"""/* S1546 */(function(){if(document.getElementById('s1546ln'))return;fetch('/finance/cover/api/state',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;}).then(function(d){
var T=document.getElementById('tabs');if(!d||!d.ok||!T)return;var a=document.createElement('a');a.id='s1546ln';a.href='/finance/cover';a.style.cssText='display:flex;align-items:center;justify-content:space-between;min-height:44px;padding:0 4px;font-size:14px;color:inherit;text-decoration:none';
var s=document.createElement('span');s.textContent='Absent today: '+(d.absent.length?d.absent.map(function(x){return x.name;}).join(', '):'nobody')+(d.on?'':' (off for the staff)');var b=document.createElement('b');b.textContent='open ›';a.appendChild(s);a.appendChild(b);T.parentNode.insertBefore(a,T.nextSibling);});})();"""

OWNER_HTML = r"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Absent today</title><style>
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:#E9EDF1;color:#12181F;font:14px/1.35 Inter,"Segoe UI",system-ui,sans-serif;-webkit-text-size-adjust:100%}
header{background:#14456E;color:#fff;padding:14px}header .in{display:flex;justify-content:space-between;align-items:baseline;gap:10px}header a{color:#fff;text-decoration:none;display:inline-block;padding:12px 12px 12px 0;margin:-12px 0}h1{margin:0;font-size:16px;flex:1}header span{font-size:13px}.in{max-width:760px;margin:0 auto}
main{max-width:760px;margin:0 auto;padding:10px 10px 30px;display:flex;flex-direction:column;gap:10px}
section{background:#fff;border:1px solid #D3DAE0;border-radius:10px;overflow:hidden}.p{padding:10px 12px;display:flex;flex-direction:column;gap:6px}.p+.p{border-top:1px solid #E6EAEE}.t{display:flex;justify-content:space-between;gap:10px}.t b{font-size:15px}.g{font-size:13px;color:#4A5560}.o{font-size:13px;color:#8A3B12}
button{font:700 13px inherit;font-family:inherit;cursor:pointer}.bt{align-self:flex-start;min-height:44px;padding:0 14px;border:1px solid #14456E;border-radius:8px;background:#fff;color:#14456E}.ch{display:flex;flex-wrap:wrap;gap:8px}
h2{margin:0;font-size:14px;color:#14456E}.sh{display:flex;justify-content:space-between;align-items:baseline;padding:10px 12px 8px}
.ru{border-top:1px solid #E6EAEE;padding:6px 12px;display:flex;align-items:center;gap:10px;min-height:52px}.ru>span:first-child{flex:1;min-width:0}.ru b{font-size:13.5px;display:block}.ru .f{font-size:12px;color:#4A5560;white-space:nowrap}
.sw{width:44px;height:44px;padding:9px 0;border:0;background:transparent;flex:none}.sw i{display:flex;width:44px;height:26px;padding:3px;border-radius:13px;background:#8B96A0}.sw i:before{content:"";width:20px;height:20px;border-radius:50%;background:#fff}.sw[aria-checked=true] i{background:#1E7A45;justify-content:flex-end}
.all{border:0;background:#fff}.all b{font-size:14px}.say{color:#A3261C;font-weight:700;font-size:13px}
</style></head><body><header><div class=in><a href="/portal" aria-label="Home">&lsaquo; Home</a><h1>Absent today</h1><span id=when></span></div></header><main>
<section><div class="ru all"><span><b>Staff see this</b><span class=g id=onw></span></span><button class=sw type=button role=switch id=on aria-label="Staff see this"><i></i></button></div></section>
<div class=say id=say role=status hidden></div><section id=abs></section>
<section><div class=sh><h2>Who covers whom</h2><span class=g>absent from</span></div><div id=ru></div></section><div class=g id=unk></div></main>
<script>(function(){function $(i){return document.getElementById(i);}function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function j(u,b){return fetch(u,Object.assign({credentials:'same-origin',cache:'no-store'},b?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}:{})).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;});}
var S=null,OPEN='';
function act(b){$('say').hidden=true;j('/finance/cover/api/set',b).then(function(d){if(!d||!d.ok){$('say').hidden=false;$('say').textContent='Not saved. Try again.';return;}OPEN='';S=d;draw();});}
function sw(b,on){b.setAttribute('aria-checked',on?'true':'false');}
function person(a){var p=el('div','p'),t=el('div','t');t.appendChild(el('b',null,a.name));t.appendChild(el('span','g',a.why));p.appendChild(t);
 var h=el('div'),o=el('div','o');h.appendChild(document.createTextNode(a.have));var c=el('b');h.appendChild(c);p.appendChild(h);p.appendChild(o);
 function sum(){var L=a.items.filter(function(x){return x.state!=='info'&&x.state!=='ask';}),dn=L.filter(function(x){return x.state==='done';}),op=L.filter(function(x){return x.state==='open';}),er=a.items.filter(function(x){return x.state==='err';});
  c.textContent=L.length?(': '+dn.length+' of '+L.length+' done'):'';o.textContent=(op.length?('Still open: '+op.map(function(x){return (x.n>1?x.n+' ':'')+(/^[MB]/.test(x.t)?x.t.charAt(0).toLowerCase()+x.t.slice(1):x.t);}).join(', ')+'.'):(L.length&&!er.length?'Nothing open.':''))+(er.length?(' Could not be read: '+er.map(function(x){return x.t;}).join(', ')+'.'):'');}
 sum();if(a.to)a.items.forEach(function(x){if(x.state!=='ask')return;j('/portal/console/staff/api/'+(x.kind==='missed'?'lists?as='+a.to:'line')).then(function(d){
  if(!d||!d.ok||(x.kind==='missed'?!d.tabs:!d.today)){x.state='err';sum();return;}x.n=x.kind==='missed'?(d.tabs.missed||[]).length:Math.max(0,Number(d.today.due||0)-Number(d.today.called||0));x.state=x.n?'open':'done';sum();});});
 a.items.filter(function(x){return x.state==='done'&&x.at;}).forEach(function(x){p.appendChild(el('div','g','✓ '+x.t+', '+x.at+(x.by?', '+x.by:'')));});
 if(a.waits)p.appendChild(el('div','g',a.waits));
 var b=el('div','ch');if(OPEN===a.who){a.may.forEach(function(m){var q=el('button','bt',m[1]);q.type='button';q.onclick=function(){act({give:a.who,to:m[0]});};b.appendChild(q);});var z=el('button','bt','Cancel');z.type='button';z.onclick=function(){OPEN='';draw();};b.appendChild(z);}
 else{if(a.may.length){var g=el('button','bt','Give to someone else today');g.type='button';g.onclick=function(){OPEN=a.who;draw();};b.appendChild(g);}if(a.given){var k=el('button','bt','Back to the list');k.type='button';k.onclick=function(){act({give:a.who,to:''});};b.appendChild(k);}}
 if(b.firstChild)p.appendChild(b);
 if(a.to&&/^(shivani|alisha|shavez|ranjit)$/.test(a.to)){var l=el('a','g','See the screen it shows on ›');l.href='/finance/mine?as='+a.to;l.style.cssText='color:#14456E;padding:8px 0';p.appendChild(l);}return p;}
function draw(){$('when').textContent=S.day+' · '+S.now;sw($('on'),S.on);$('onw').textContent=S.on?'On. The work moves by itself.':'Off. Below is what would happen; the staff see nothing.';
 var A=$('abs');A.textContent='';if(!S.absent.length)A.appendChild(el('div','p','Nobody is absent now.'));S.absent.forEach(function(a){A.appendChild(person(a));});
 var R=$('ru');R.textContent='';S.rules.forEach(function(r){var w=el('div','ru'),s=el('span');s.appendChild(el('b',null,r.a));s.appendChild(el('span',null,r.b));w.appendChild(s);w.appendChild(el('span','f',r.t));var b=el('button','sw');b.type='button';b.setAttribute('role','switch');b.setAttribute('aria-label',r.a);b.appendChild(el('i'));sw(b,r.on);b.onclick=function(){act({rule:r.k,on:!r.on});};w.appendChild(b);R.appendChild(w);});
 $('unk').textContent=S.unknown.length?('Not found once on the attendance machine, so never counted absent: '+S.unknown.join(', ')+'.'):'';}
$('on').onclick=function(){if(S)act({on:!S.on});};
function load(){j('/finance/cover/api/state').then(function(d){if(!d||!d.ok){$('say').hidden=false;$('say').textContent='Could not be read now. It tries again in a minute.';return;}$('say').hidden=true;S=d;if(!OPEN)draw();});}
load();setInterval(function(){if(!document.hidden&&!OPEN)load();},60000);})();</script></body></html>"""


def init(app, db_getter, require_fn, current_user_fn):
    """Mount only; touches no database (F-303)."""
    from flask import Response, jsonify, redirect, request          # noqa: PLC0415
    mod = sys.modules.get(getattr(require_fn, "__module__", "") or "")
    have = getattr(mod, "IDENTITY_ONLY_PATHS", None)
    if isinstance(have, tuple):                                     # Ranjit has no role in this app: a signed-in login reaches these three; who() decides what is there
        mod.IDENTITY_ONLY_PATHS = have + tuple(p for p in STAFF_PATHS if p not in have)

    def who():
        login = str((current_user_fn() or {}).get("user") or "").strip().lower()
        if login in PEOPLE:                                         # a staff login is a staff login, whatever else it holds
            return login, False
        o, _e = require_fn("checker", unit="packs")
        return login, bool(o)

    def send(d, code=200):
        r = jsonify(d)
        r.status_code = code
        r.headers["Cache-Control"] = "no-store"
        return r

    def text(s, mime):
        r = Response(s, mimetype=mime)
        r.headers["Cache-Control"] = "no-store"
        return r

    def s1546_box():
        login, owner = who()
        as_ = str(request.args.get("as") or "").strip().lower()
        if owner and as_ in PEOPLE:
            con = db_getter()
            return send(dict(ok=True, boxes=box_of(con, as_, now_ist()), note="" if is_on(con) else "Only you see this box: it is switched off for the staff."))
        if login not in PEOPLE or not is_on(db_getter()):
            return send(dict(ok=True, boxes=[]))
        return send(dict(ok=True, boxes=box_of(db_getter(), login, now_ist())))

    def s1546_tick():
        login, _o = who()
        b = request.get_json(silent=True)
        b = b if isinstance(b, dict) else {}
        w, k, now, con = str(b.get("who") or ""), str(b.get("k") or ""), now_ist(), db_getter()
        if login not in PEOPLE or not is_on(con) or k not in TICK_WORDS or w != "alisha" or not any(
                a["who"] == w and a["to"] == login for a in assign(con, now)):
            return send(dict(ok=False, error="not_yours"), 403)
        import reception_home as RH                                 # noqa: PLC0415
        if not RH.tick(w, {"tick": k}, now).get("ok"):              # her own line, in her own store: her page shows it done if she comes
            return send(dict(ok=False, error="not_now"), 409)
        ensure(con)
        at = now.strftime("%Y-%m-%d %H:%M:%S")
        con.execute("INSERT OR IGNORE INTO cover_item (day, who, k, seen_at) VALUES (?,?,?,?)", (at[:10], w, k, at))
        con.execute("UPDATE cover_item SET done_at=?, by_whom=? WHERE day=? AND who=? AND k=? AND done_at=''", (at, login, at[:10], w, k))
        con.commit()
        return send(dict(ok=True))

    def s1546_state():
        _l, owner = who()
        return send(owner_state(db_getter(), now_ist())) if owner else send(dict(ok=False), 403)

    def s1546_set():
        login, owner = who()
        if not owner:
            return send(dict(ok=False), 403)
        b = request.get_json(silent=True)
        b = b if isinstance(b, dict) else {}
        con, now = db_getter(), now_ist()
        ensure(con)

        def put(key, v, note):
            con.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, note=excluded.note",
                        (key, v, "%s, %s %s" % (note, login, now.strftime("%d-%b-%Y %H:%M"))))
        if "give" in b:
            w, to = str(b.get("give") or ""), str(b.get("to") or "")
            if w not in GIVE_TO or (to and to not in GIVE_TO[w]):
                return send(dict(ok=False), 400)
            con.execute("DELETE FROM cover_give WHERE day=? AND who=?", (now.date().isoformat(), w))
            if to:
                con.execute("INSERT INTO cover_give (day, who, to_login, by_whom, at) VALUES (?,?,?,?,?)", (now.date().isoformat(), w, to, login, now.strftime("%Y-%m-%d %H:%M:%S")))
        elif "rule" in b and isinstance(b.get("on"), bool) and b["rule"] in [r[0] for r in RULES]:
            put("cover.rule." + b["rule"], "1" if b["on"] else "0", "S1546 a line of who covers whom")
        elif isinstance(b.get("on"), bool) and "rule" not in b:
            put("cover.on", "1" if b["on"] else "0", "S1546 work passes on when someone is absent")
        else:
            return send(dict(ok=False), 400)
        con.commit()
        return send(owner_state(con, now))

    def s1546_page():
        _l, owner = who()
        return text(OWNER_HTML, "text/html") if owner else redirect("/portal", code=302)

    def s1546_boxjs():
        return text(BOX_JS, "application/javascript")

    def s1546_linejs():
        return text(LINE_JS, "application/javascript")

    for rule, fn, m in ((PAGE, s1546_page, "GET"), (PAGE + "/api/state", s1546_state, "GET"), (PAGE + "/api/set", s1546_set, "POST"), (PAGE + "/api/box", s1546_box, "GET"),
                        (PAGE + "/api/tick", s1546_tick, "POST"), (PAGE + "/api/box.js", s1546_boxjs, "GET"), (PAGE + "/api/line.js", s1546_linejs, "GET")):
        app.add_url_rule(rule, fn.__name__, fn, methods=[m])


def main(argv=None):
    ap = argparse.ArgumentParser(description="S1546 absence cover")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--db", default=DB_DEFAULT)
    a = ap.parse_args(argv)
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    con = sqlite3.connect(a.db if a.sweep else "file:%s?mode=ro" % a.db, uri=not a.sweep, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        now = now_ist()
        if a.sweep:
            print("%s %s" % (now.strftime("%Y-%m-%d %H:%M"), sweep(con, now)))
        else:
            ppl = people(con, now)
            for lg, e in ppl.items():
                print("   %-9s %s" % (lg, "not on the machine" if not e["known"] else ("ABSENT (%s)" % e["why"] if e["absent"] else ("in %s%s" % (e["at"], ", left" if e["left"] else "") if e["inn"] else "not in, counted from %s" % (e["frm"] or "-")))))
            print("COVER %s: %s" % ("on" if is_on(con) else "off", ", ".join("%s > %s" % (x["who"], x["to"] or "waits") for x in assign(con, now, ppl)) or "nobody absent"))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
