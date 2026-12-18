#!/usr/bin/env python3
"""morning_push.py -- S1149_MORNING_ALERTS (the parent, S641, 07-Dec-2026; the S638 plan s1, mock-up v6 FINAL, his 'Okay' 19:03 06-Dec).

THE MORNING CARD'S ALERTS AND HIS 11:30 MESSAGE. Every 10 minutes, Monday to Saturday 08:00-20:50 (cron # S1149_MORNING_ALERTS), it
reads the morning lines through morning_entry.py's own readers (S1145 -- never a second sum), and:
  * writes each line's first-seen-done mark (so his 7-morning strip says on time / late / missed truly, card opened or not);
  * at a line's time, if it is still open, pushes the person once per stage (the portal's Web Push; ntfy for a login with no device,
    the call-back clock's own road):
        Docterz 09:00 reception -> 10:00 Shavez . Register, film count 09:30 reception -> 10:30 Shavez
        Scooty, bike, genset 09:30 both . X-ray photos, blood reports 11:00 reception -> 12:00 Shavez . Repairs 11:00 Shavez
    (Kal ke procedures has no server reader -- the Scan App's own door answers only in a person's browser, A-D229 -- so it is
    never pushed; his message says what the card saw.)
  * ABSENT (the morning punch, export_watch's own reader, at push time): Shivani's lines go to Shavez, Shavez's to reception; both
    absent -> Alisha and him. A login whose phone took nothing (no device took the push, no ntfy) -> the stand-in at once, and named
    in his message.
  * at 11:30 (once a day) HIS message, English, to his own devices only: "Morning entries Mon 07-Dec -- N of M done", what was
    entered (film counts, petrol rupees, diesel litres / Rs / tank before -> after, meter) by whom and when, the missing lines with
    the person, a line missed 3 card days running first. A tap opens his strip.
  * S1463 (S735, 18-Dec-2026; D1526, D1527): GENSET DIESEL below 25 % and not filled since: every staff login and him, once each morning until a fill is entered
    or a newer reading is 25 % or more. SCOOTY PETROL: the tracker's km since the last fill have passed what it runs: Shavez and reception, once for that fill.
    Both read morning_entry's own line; the genset's old 09:30 question is gone with it.
No card on a Sunday or a clinic holiday, before morning.from, or while morning.on is not 'on'. Pushes only from the live database
(MORNING_LIVE_DB): a walk or a copy records its answers and pushes nothing. The setting morning.push = off (or MORNING_PUSH_ON=0
in the environment) stops pushing; the marks go on. No push either when the clinic's holiday list cannot be read (a holiday is never
risked), and his pushes go out ONE per sweep, never one per line. Each push is CLAIMED in morning_push before it is sent: a crash after
a send can never send it again.
ONE TABLE OF ITS OWN (F-303): morning_push (day, line, stage, at, who, result) -- one row per line per stage per day; line '_owner'
for his message. No patient name or number in this file (F-185).

    /root/wa/venv/bin/python3 -B /root/finance/morning_push.py --sweep [--db PATH] [--no-push]    (cron, every 10 min)
    /root/wa/venv/bin/python3 -B /root/finance/morning_push.py --status [--db PATH]               (today's state, read only)
"""
import argparse
import datetime as dt
import fcntl
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
VERSION = "S1463 1.1"
DB_DEFAULT = os.environ.get("FINANCE_DB", os.path.join(HERE, "finance.db"))
LIVE_DB = os.environ.get("MORNING_LIVE_DB", "/root/finance/finance.db")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
OWNER = "manoj"
CARD_URL = "/finance/subah"
STRIP_URL = "/finance/subah/strip"
OWNER_AT = "11:30"
PUSH_UNTIL = "13:00"                      # no staff push after this: the morning is over; the line stays on the card
PUSHER = None                              # the walk: (login, payload) -> (ok, failed)
OWNER_PUSH = None                          # the walk: (who, title, body, url, tag) -> (sent, why)
PRESENT = None                             # the walk: name -> True / False / None
CC_MOD = None                              # the walk may hand in a callback_clock module
# line -> [(time, to)]; to: 'rec' reception's card, 'shavez', 'both'
STAGES = {
    "docterz": (("09:00", "rec"), ("10:00", "shavez")),
    "register": (("09:30", "rec"), ("10:30", "shavez")),
    "film": (("09:30", "rec"), ("10:30", "shavez")),
    "scooty": (("09:30", "both"),),
    "bike": (("09:30", "both"),),
    "genset": (("09:30", "both"),),
    "xray": (("11:00", "rec"), ("12:00", "shavez")),
    "blood": (("11:00", "rec"), ("12:00", "shavez")),
    "repair": (("11:00", "shavez"),),
}
WHO_WORD = {"rec": "Reception", "shavez": "Shavez", "both": "Reception / Shavez"}
EVERYONE = ("reception", "shivani", "alisha", "shavez", "sukhveer", "ranjit", "surendra", "sandeep", "vikky", "darpan")    # S1463: his "everybody"
ROMAN = ("reception", "shivani", "alisha")                  # S1463: the rest read Devanagari
DDL = ("CREATE TABLE IF NOT EXISTS morning_push (id INTEGER PRIMARY KEY, day TEXT NOT NULL, line TEXT NOT NULL, stage INTEGER NOT NULL, "
       "at TEXT NOT NULL, who TEXT NOT NULL DEFAULT '', result TEXT NOT NULL DEFAULT '')")
IDX = "CREATE UNIQUE INDEX IF NOT EXISTS morning_push_one ON morning_push(day, line, stage)"


def now_ist():
    v = os.environ.get("MORNING_NOW", "")
    if v:
        try:
            return dt.datetime.fromisoformat(v)
        except ValueError:
            pass
    return dt.datetime.now(IST).replace(tzinfo=None, microsecond=0)


def is_on(con=None):
    v = os.environ.get("MORNING_PUSH_ON", "").strip().lower()
    if v in ("0", "off", "no", "false"):
        return False
    if con is not None:
        try:
            r = con.execute("SELECT value FROM setting WHERE key='morning.push'").fetchone()
            if r and str(r[0]).strip().lower() in ("0", "off", "no", "false"):
                return False
        except sqlite3.Error:
            pass
    return True


def holidays_readable():
    """The clinic's holiday list (the attendance database) can be opened -- else no push today (never risk a holiday)."""
    p = os.environ.get("FINANCE_ATTENDANCE_DB", "/root/staff_register/staff_register.db")
    try:
        if not os.path.exists(p):
            return False
        c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=5)
        try:
            c.execute("SELECT COUNT(*) FROM clinic_holiday").fetchone()
        finally:
            c.close()
        return True
    except sqlite3.Error:
        return False


def _live(con):
    try:
        path = con.execute("PRAGMA database_list").fetchone()[2]
        return bool(path) and os.path.realpath(path) == os.path.realpath(LIVE_DB)
    except Exception:                                     # noqa: BLE001
        return False


def _cc():
    if CC_MOD is not None:
        return CC_MOD
    try:
        import evening_check as ev                         # noqa: PLC0415 -- its call-back clock finder (the portal's road)
        return ev._cc()
    except Exception:                                     # noqa: BLE001
        return None


def _any_punch_today(day):
    """Has ANY punch of this day reached the server? If none has, the punch feed is late, not everyone absent."""
    try:
        import export_watch as ew                          # noqa: PLC0415
        d = day.isoformat()
        with open(ew.DEF_PUNCHES, encoding="utf-8-sig", errors="replace") as fh:
            for line in fh:
                parts = line.split(",")
                if len(parts) >= 2 and parts[1].strip()[:10] == d:
                    return True
    except Exception:                                     # noqa: BLE001
        return None
    return False


_PUNCH_FRESH = {}


def present(name, day):
    """Did this person punch in this morning? True / False; None when it cannot be read or no punch of the day has reached the
    server yet (then they are taken as present)."""
    if PRESENT is not None:
        return PRESENT(name)
    if day not in _PUNCH_FRESH:
        _PUNCH_FRESH[day] = _any_punch_today(day)
    if not _PUNCH_FRESH[day]:
        return None
    try:
        import export_watch as ew                          # noqa: PLC0415 -- the one punch reader (punched_on takes a date)
        sid, _w = ew.staff_id_for(name)
        if not sid:
            return None
        return ew.punched_on(sid, day)
    except Exception:                                     # noqa: BLE001
        return None


def route(to, day):
    """(logins, owner_too, why) for a stage's target, with the stand-ins of the plan."""
    shivani = present("Shivani", day) is not False
    shavez = present("Shavez", day) is not False
    if to == "rec":
        if shivani:
            return ["reception"], False, ""
        if shavez:
            return ["shavez"], False, "Shivani absent"
        return ["alisha"], True, "Shivani and Shavez absent"
    if to == "shavez":
        if shavez:
            return ["shavez"], False, ""
        if shivani:
            return ["reception"], False, "Shavez absent"
        return ["alisha"], True, "Shavez and Shivani absent"
    out = (["reception"] if shivani else []) + (["shavez"] if shavez else [])
    if out:
        return out, False, "" if len(out) == 2 else ("Shivani absent" if not shivani else "Shavez absent")
    return ["alisha"], True, "Shivani and Shavez absent"


STANDIN = {"reception": ("shavez", "Shavez"), "shavez": ("reception", "Shivani"), "alisha": (None, None)}


def send_staff(who, title, body, tag):
    """{login: (sent, failed, ntfy)} through the call-back clock's own road; None per login when it could not be tried."""
    cc = _cc()
    out = {}
    for w in who:
        try:
            pusher = cc.get_pusher(PUSHER) if cc is not None else None
            out[w] = cc.send(pusher, [w], title, body, CARD_URL, tag) if cc is not None else None
        except Exception:                                 # noqa: BLE001
            out[w] = None
    return out


def send_owner(con, title, body, url, tag):
    if OWNER_PUSH is not None:
        return OWNER_PUSH((OWNER,), title, body, url, tag)
    try:
        import day_check as dc                             # noqa: PLC0415 -- his own devices only (the S962 road)
        return dc._s962_push(con, (OWNER,), title, body, url, tag)
    except Exception as ex:                               # noqa: BLE001
        return 0, "send: %s" % str(ex)[:80]


def ensure(con):
    con.execute(DDL)
    con.execute(IDX)
    con.commit()


def _lock(con):
    try:
        path = con.execute("PRAGMA database_list").fetchone()[2]
    except Exception:                                     # noqa: BLE001
        path = ""
    fh = open(os.path.join(os.path.dirname(path) if path else HERE, ".morning_push.lock"), "a")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None                                        # another sweep still runs: this one steps aside
    return fh


def done_stages(con, day):
    return {(r[0], r[1]) for r in con.execute("SELECT line, stage FROM morning_push WHERE day=?", (day,))}


def record(con, day, line, stage, at, who, result):
    """CLAIM a line's stage: True only for the run that wrote the row (that run alone may send)."""
    n = con.execute("INSERT OR IGNORE INTO morning_push (day, line, stage, at, who, result) VALUES (?,?,?,?,?,?)",
                    (day, line, stage, at, ",".join(who), result[:400])).rowcount
    con.commit()
    return n == 1


def settle(con, day, line, stage, result):
    try:
        con.execute("UPDATE morning_push SET result=? WHERE day=? AND line=? AND stage=?", (result[:400], day, line, stage))
        con.commit()
    except sqlite3.Error:
        pass                                               # the claim stands ('sending'); nothing is sent twice


def staff_push(con, me, m, line, st, stage, to, push, now, told, owner_items):
    """One stage of one line: claimed, then routed and sent; a phone that took nothing falls to the stand-in."""
    day = now.date().isoformat()
    ln = me.BY_KEY[line]
    who, owner_too, why = route(to, now.date())
    title = "Subah ki entry: %s" % ln["hi"]
    late = "%s tak tha" % ln["due"]
    body = "Abhi baaki hai (%s). Subah ki entry kholiye." % late
    if st.get("n"):
        body = "%d baaki (%s). Subah ki entry kholiye." % (st["n"], late)
    if why:
        body += " (%s)" % why
    tag = "subah-%s-%s" % (line, day)
    if not push or not is_on(con):
        record(con, day, line, stage, now.isoformat(sep=" "), who, "not pushed (%s)" % ("off" if push else "not the live database"))
        return
    if not record(con, day, line, stage, now.isoformat(sep=" "), who, "sending"):
        return                                             # another run claimed it
    res = send_staff(who, title, body, tag)
    words = ["%s %s" % (w, ("sent %d" % r[0]) if isinstance(r, tuple) and r else "not tried (no push road)") for w, r in res.items()]
    dead = [w for w, r in res.items() if isinstance(r, tuple) and len(r) >= 3 and r[0] == 0 and r[2] == 0]
    for w in dead:
        sb, sb_name = STANDIN.get(w, (None, None))
        if sb and sb in res and sb not in dead:
            words.append("%s took nothing; %s already had it" % (w, sb))
        elif sb and sb not in res and present(sb_name, now.date()) is not False:
            r2 = send_staff([sb], title, body + " (%s ka phone alert nahi le raha)" % w.title(), tag)
            words.append("%s took nothing -> %s %s" % (w, sb, ("sent %d" % r2[sb][0]) if isinstance(r2.get(sb), tuple) else "not tried"))
        else:
            owner_too = True
            words.append("%s took nothing -> no stand-in here -> him" % w)
        told.append(dead_word(w))
    if owner_too:
        owner_items.append("%s -- %s" % (ln["en"], why or "no phone took the alert"))
    settle(con, day, line, stage, "; ".join(words))


def fuel_push(con, live, push, now):
    """S1463: the two alerts of the fuel lines. Each is CLAIMED before it is sent (a row of morning_push), so never twice. Returns a short account."""
    day, out = now.date().isoformat(), []
    todo = []
    g = live.get("genset") or {}
    if g.get("red"):
        pct, rd = g["pct"], g["read_day"]
        todo.append((day, "genset_low", EVERYONE, "Genset mein diesel kam — %d%%" % pct, "जनरेटर में डीज़ल कम — %d%%" % pct,
                     "Aaj hi diesel bharwaiye. Bharne ke baad entry kijiye.", "आज ही डीज़ल भरवाइए। भरने के बाद एंट्री कीजिए।",
                     ("Genset diesel %d%%" % pct, "The reading of %s. All staff told to get it filled; this comes each morning until it is." % rd)))
    p = (live.get("scooty") or {}).get("petrol_due")
    if p:
        todo.append((p["day"], "scooty_petrol", ("reception", "shavez"), "Scooty mein petrol bharwaiye", "स्कूटी में पेट्रोल भरवाइए",
                     "Pichhle petrol ke baad %d km chal chuki hai." % round(p["km"]), "पिछले पेट्रोल के बाद %d km चल चुकी है।" % round(p["km"]), None))
    for d, line, who, t_r, t_d, b_r, b_d, own in todo:
        if con.execute("SELECT 1 FROM morning_push WHERE day=? AND line=? AND stage=1", (d, line)).fetchone():
            continue
        if not push or not is_on(con):
            record(con, d, line, 1, now.isoformat(sep=" "), who, "not pushed (%s)" % ("off" if push else "not the live database"))
            out.append("%s not pushed" % line)
            continue
        if not record(con, d, line, 1, now.isoformat(sep=" "), who, "sending"):
            continue
        cc, words = _cc(), []
        url = lambda w: CARD_URL if w in ("reception", "shivani", "alisha", "shavez") else "/portal"      # noqa: E731
        for grp, t, b in (([w for w in who if w in ROMAN], t_r, b_r), ([w for w in who if w not in ROMAN], t_d, b_d)):
            for w in grp:
                try:
                    x = cc.send(cc.get_pusher(PUSHER), [w], t, b, url, "%s-%s" % (line, d)) if cc is not None else None
                    words.append("%s %s" % (w, x[0] if x else "not tried"))
                except Exception as ex:                       # noqa: BLE001 -- one phone never stops the others
                    words.append("%s failed %s" % (w, type(ex).__name__))
        if own:
            s, why = send_owner(con, own[0], own[1], STRIP_URL, "%s-%s" % (line, d))
            words.append("him %s" % (s or why))
        settle(con, d, line, 1, "; ".join(words))
        out.append("%s sent" % line)
    return out


def dead_word(login):
    return "%s's phone took no alert" % login.title()


def streak(m, me, key, today):
    """Card days running (today back) on which this line was not done by his message time (the strip's own cell for past days)."""
    n, d = 1, m.days.prev(today)
    mk = me.marks(m.con, (today - dt.timedelta(days=14)).isoformat(), today.isoformat())
    for _ in range(10):
        if d.isoformat() < m.floor:
            break
        if m.applies(key, d.isoformat()):
            st, at = m.cell(key, d, {}, mk)
            if st == "ok" or (st == "late" and at and str(at)[:16] <= "%s %s" % (d.isoformat(), OWNER_AT)):
                break
            if st == "na":
                d = m.days.prev(d)
                continue
            n += 1
        d = m.days.prev(d)
    return n


def owner_message(con, me, m, now, told, push):
    day = now.date().isoformat()
    rows = m.day_detail(day)
    errs = {k for k, s in m.live_today().items() if s.get("err") and not s["done"]}
    done = [r for r in rows if r["state"] in ("ok", "late")]
    open_ = [r for r in rows if r["state"] in ("due", "open", "miss")]
    tot = len(done) + len(open_)
    title = "Morning entries %s -- %d of %d done" % (me.dmw(day), len(done), tot) if open_ else "Morning entries %s -- all %d done" % (me.dmw(day), tot)
    parts = []
    for r in done:
        parts.append("%s: %s" % (r["en"], r["what"] or ("done %s" % me.hm(r["at"]))) + (" (late)" if r["state"] == "late" else ""))
    miss = []
    for r in open_:
        if r["key"] in errs:
            miss.append((-1, "%s: could not be read this morning" % r["en"]))
            continue
        if r["key"] == "procroom":
            miss.append((0, "Procedure kit: not seen done on the card"))
            continue
        to = STAGES.get(r["key"], (("", "both"),))[0][1]
        s = streak(m, me, r["key"], now.date())
        miss.append((s, "%s -- %s%s" % (r["en"], WHO_WORD[to], (" (%s day running)" % _nth(s)) if s >= 2 else "")))
    miss.sort(key=lambda x: -x[0])
    body = ""
    if miss:
        body += "Missing: " + "; ".join(x[1] for x in miss) + ". "
    body += " . ".join(parts)
    if told:
        body += " . " + "; ".join(sorted(set(told)))
    if not push or not is_on(con):
        record(con, day, "_owner", 1, now.isoformat(sep=" "), [OWNER], "not pushed: " + title)
        return title, body
    if not record(con, day, "_owner", 1, now.isoformat(sep=" "), [OWNER], "sending"):
        return title, body
    s, why = send_owner(con, title, body[:900], STRIP_URL, "subah-owner-" + day)
    settle(con, day, "_owner", 1, ("sent %d" % s) if s else ("not sent: %s" % why))
    return title, body


def _nth(n):
    return "%d%s" % (n, "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def sweep(con, push=True, now=None):
    """One sweep: marks, due stages, his 11:30 message. Returns a one-line account."""
    import morning_entry as me                             # noqa: PLC0415 -- S1145, beside this file
    now = now or now_ist()
    ensure(con)
    m = me.Morning(con.execute("PRAGMA database_list").fetchone()[2], con, now=now)
    try:
        today = now.date().isoformat()
        if not m.on:
            return "off (morning.on)"
        if not (m.days.card(now.date()) and today >= m.floor):
            return "no card today"
        push = push and _live(con)
        hol_ok = holidays_readable()
        push = push and hol_ok
        live = m.live_today()                              # the marks are written here
        hm = now.strftime("%H:%M")
        fired = done_stages(con, today)
        told, owner_items, faults = [], [], []
        n = 0
        if hm < PUSH_UNTIL:
            for key, stages in STAGES.items():
                if key == "genset" and m.new(today):
                    continue                                   # S1463: nothing is asked of the genset any more
                try:
                    st = live.get(key)
                    if st is None or st["done"] or st.get("err"):
                        continue
                    due = [(i, s) for i, s in enumerate(stages, 1) if hm >= s[0]]
                    if not due:
                        continue
                    i, (_t, to) = due[-1]                  # only the latest stage reached; an earlier one missed is not sent late
                    if (key, i) in fired:
                        continue
                    for j, _s in due[:-1]:
                        if (key, j) not in fired:
                            record(con, today, key, j, now.isoformat(sep=" "), [], "passed (a later stage reached first)")
                    staff_push(con, me, m, key, st, i, to, push, now, told, owner_items)
                    n += 1
                except Exception as ex:                    # noqa: BLE001 -- one line's fault never stops the others
                    faults.append("%s: %s" % (key, str(ex)[:80]))
            if owner_items and push and is_on(con):         # his push: ONE per sweep, whatever the number of lines
                try:
                    send_owner(con, "Open morning lines (%d) -- no staff phone took them" % len(owner_items), " ; ".join(owner_items)[:600], STRIP_URL,
                               "subah-open-%s-%s" % (today, now.strftime("%H%M")))
                except Exception as ex:                    # noqa: BLE001
                    faults.append("owner: %s" % str(ex)[:80])
        msg = ""
        try:                                                   # S1463: diesel and petrol, any hour of the sweep
            fp = fuel_push(con, live, push, now)
            if fp:
                msg = " . " + ", ".join(fp)
        except Exception as ex:                                # noqa: BLE001
            faults.append("fuel: %s" % str(ex)[:80])
        if hm >= OWNER_AT and ("_owner", 1) not in fired:
            try:
                t, _b = owner_message(con, me, m, now, sorted(set(told) | set(_told_today(con, today))), push)
                msg += " . his message: %s" % t
            except Exception as ex:                        # noqa: BLE001
                faults.append("his message: %s" % str(ex)[:80])
        if faults:
            msg += " . FAULTS: " + " | ".join(faults)
        if not hol_ok:
            msg += " . no push: the holiday list could not be read"
        return "%s: lines %d, done %d, pushed %d%s%s" % (today, len(live), sum(1 for s in live.values() if s["done"]), n, msg,
                                                     "" if push else " (no push: not the live database)")
    finally:
        m.close()


def _told_today(con, day):
    out = []
    for (r,) in con.execute("SELECT result FROM morning_push WHERE day=? AND result LIKE '%took nothing%'", (day,)):
        for part in r.split("; "):
            if "took nothing" in part:
                out.append(dead_word(part.split(" ")[0]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="S1149 morning alerts")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--db", default=DB_DEFAULT)
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db, timeout=30)
    con.row_factory = sqlite3.Row
    try:
        if a.status:
            import morning_entry as me                     # noqa: PLC0415
            m = me.Morning(a.db, con, now=now_ist())
            m.mark = lambda *x, **k: None                   # --status reads only: no mark is written
            try:
                for key, s in m.live_today().items():
                    print("%-9s %s %s" % (key, "done" if s["done"] else "open", s.get("words") or s.get("err") or ""))
            finally:
                m.close()
            return 0
        fh = _lock(con)
        if fh is None:
            print("%s another sweep still runs -- stepped aside" % now_ist().strftime("%Y-%m-%d %H:%M"))
            return 0
        try:
            print("%s %s" % (now_ist().strftime("%Y-%m-%d %H:%M"), sweep(con, push=not a.no_push)))
        finally:
            fh.close()
        return 0
    finally:
        con.close()


if __name__ == "__main__":
    sys.exit(main())
