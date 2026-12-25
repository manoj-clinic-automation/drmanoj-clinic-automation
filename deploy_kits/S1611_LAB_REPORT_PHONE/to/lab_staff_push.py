#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_staff_push.py -- S1376_LAB_STAFF_PUSH (NK Pathology, session 709, 15-Dec-2026). His word 17:16: "Notification
currently for the urgent samples and for the home collections needed" -- the lab staff's phones (the parent's S1373
puts the 'allow alerts' bar on their homes).

Two alerts, each sent ONCE to each person, in Hindi (staff), opening the exact page on tap:
  * A HOME COLLECTION given to a collector (lab_collect kind 'home', state 'allotted' -- not yet 'seen') -> that
    collector:  "होम कलेक्शन आपको दिया गया" · day, time, patient's name · opens /finance/lab/c (his own jobs).
    Given to someone else later -> the new person is told too.
  * An URGENT SAMPLE entered today (lab_sample.urgent, not cancelled) and not yet printed -> the NK lab staff
    (finance setting lab.urgent.logins, default sukhveer,ranjit):  "अर्जेंट सैंपल आया" · lab no., kind, time,
    patient's name · opens /finance/lab/pending; and Dr Bhawna (lab.desk.logins, default bhawna -- his word 17:34),
    in English: "Urgent sample in" · the same line · opens her desk /finance/lab/desk.
The DTH off-time alerts (lab_alerts.py, S1348) are not touched: they go at any hour, to Sukhveer and Dr Bhawna.
Sent between 07:00 and 21:59 (lab.push.hours, default 7-22); one that arose outside the hours goes at the next opening
only if it is still open (home job still not seen; urgent report still not printed). The very first run only marks
what is already there. No mobile number in any alert.
S1510 (session 746, 20-Dec, D1568 step 2): reception's SAME-DAY reminder -- from 7 pm, once a day, while any of TODAY's bills has money in
Labmate that reception has not entered (lab_disc.unentered, the line reception's card already shows): to the reception logins
(lab.reception.logins, default shivani,alisha,shavez), in Hindi, opening reception's page /finance/lab/r.
Cron every 2 minutes (python3 lab_staff_push.py push, /root/wa/venv): the parent's ring_common.push_user through
lab_alerts._push (read only, not changed). Switches /root/labdata/_off/PUSH_OFF (all lab pushes) and
_off/STAFF_PUSH_OFF (these). Writes ONLY its own table lab_staff_sent in lab.db. Labmate is never written.
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402

KIT = "S1376_LAB_STAFF_PUSH"
OFF_ALL = os.path.join(J.LAB_HOME, "_off", "PUSH_OFF")
OFF_OWN = os.path.join(J.LAB_HOME, "_off", "STAFF_PUSH_OFF")
APP = "/finance/lab/c"
PENDING = "/finance/lab/pending"
DESK = "/finance/lab/desk"
SCHEMA = ("CREATE TABLE IF NOT EXISTS lab_staff_sent (pkey TEXT PRIMARY KEY, who TEXT, at TEXT, sent INTEGER,"
          " failed INTEGER)",)


def ensure(c):
    for s in SCHEMA:
        c.execute(s)
    c.commit()


def _words(v):
    out = []
    for w in str(v or "").split(","):
        w = w.strip().lower()
        if w and w not in out:
            out.append(w)
    return out


def urgent_logins():
    return _words(J.setting_fin("lab.urgent.logins", "") or "sukhveer,ranjit")


def desk_logins():
    return _words(J.setting_fin("lab.desk.logins", "") or "bhawna")


def hours():
    try:
        a, b = str(J.setting_fin("lab.push.hours", "") or "7-22").split("-", 1)
        return int(a), int(b)
    except (TypeError, ValueError):
        return 7, 22


def in_hours(now):
    a, b = hours()
    return a <= now.hour < b


def _payload(title, body, url, tag):
    return {"kind": "lab", "title": title, "body": body, "url": url, "tag": tag, "ttl": 3600, "renotify": True,
            "requireInteraction": True, "ts": int(dt.datetime.now().timestamp() * 1000)}


def _push(user, payload):
    import lab_alerts as LA                                                # noqa: PLC0415 (its _push: the stub, ring_common)
    return LA._push(user, payload)


def _has(c, t):
    return J.has(c, t)


def home_jobs(c, now):
    """[(pkey, login, payload)] -- each home job allotted and not yet seen, to its collector."""
    if not (_has(c, "lab_collect") and _has(c, "lab_booking")):
        return []
    lo = (now.date() - dt.timedelta(days=1)).isoformat()
    out = []
    for rid, bid, staff, day in c.execute(
            "SELECT id, booking_id, staff, day FROM lab_collect WHERE kind='home' AND state='allotted' AND day>=?"
            " AND staff IS NOT NULL AND staff<>''", (lo,)).fetchall():
        b = c.execute("SELECT day, time_text, name FROM lab_booking WHERE id=?", (bid,)).fetchone()
        if not b:
            continue
        when = "%s %s" % ("आज" if b[0] == now.date().isoformat() else J.dm(b[0]), (b[1] or "").strip()[:20])
        body = "%s · %s · पता और फ़ोन ऐप में" % (when.strip(), (b[2] or "—").strip()[:40])
        u = str(staff).strip().lower()
        out.append(("home|%d|%s" % (rid, u), u, _payload("होम कलेक्शन आपको दिया गया", body, APP, "lab-home-%d" % rid)))
    return out


def urgent_samples(c, now):
    """[(pkey, login, payload)] -- each urgent sample of today not yet printed, to the NK lab staff."""
    if not _has(c, "lab_sample"):
        return []
    t = now.date().isoformat()
    if not c.execute("SELECT 1 FROM lab_sample WHERE day=? AND urgent=1 AND cancelled_at IS NULL LIMIT 1", (t,)).fetchone():
        return []
    out = []
    users = urgent_logins()
    for d in J.items(c, t):
        if not (d.get("sid") and d.get("urgent")) or d.get("printed"):
            continue
        s = d.get("sample") or {}
        kind = J.KIND_EN.get(s.get("kind"), "") if isinstance(s, dict) else ""
        body = "लैब नं. %s · %s%s · आया %s" % (d.get("lab_no") or "—", (d.get("name") or "—")[:40],
                                              (" · " + kind) if kind else "", J.hm(d.get("received")))
        for u in users:
            out.append(("urg|%s|%s" % (d["sid"], u), u, _payload("अर्जेंट सैंपल आया", body, PENDING,
                                                                  "lab-urg-%s" % d["sid"])))
        en = "Lab no. %s · %s%s · in at %s" % (d.get("lab_no") or "—", (d.get("name") or "—")[:40],
                                               (" · " + kind) if kind else "", J.hm(d.get("received")))
        for u in desk_logins():
            if u not in users:
                out.append(("urg|%s|%s" % (d["sid"], u), u, _payload("Urgent sample in", en, DESK,
                                                                      "lab-urg-%s" % d["sid"])))
    return out


def corrections(c, now):
    """S1485 (D1549): one reminder of the day, from 8 pm, while Labmate still differs from reception: to the NK lab staff."""
    try:
        import lab_correct                                                 # noqa: PLC0415
        n = lab_correct.reminder(c, now)
    except Exception:                                                      # noqa: BLE001
        n = None
    if not n:
        return []
    body = " · ".join(x for x in ("%d from today" % n[0] if n[0] else "", "%d left from before" % n[1] if n[1] else "") if x)
    return [("fix|%s|%s" % (now.date().isoformat(), u), u, _payload("Correct in Labmate", body, PENDING, "lab-fix")) for u in urgent_logins()]


REC_REMIND = 19                                                            # S1510: reception's one reminder of the day, from 7 pm
RECEPTION = "/finance/lab/r"


def rec_logins():
    return _words(J.setting_fin("lab.reception.logins", "") or "shivani,alisha,shavez")


def unentered(c, now):
    """S1510 (D1568 step 2): one reminder of the day, from 7 pm, while any of today's bills has money in Labmate that reception has not entered."""
    if now.hour < REC_REMIND:
        return []
    t = now.date().isoformat()
    if _has(c, "lab_staff_sent") and c.execute("SELECT 1 FROM lab_staff_sent WHERE pkey LIKE ? LIMIT 1", ("recpay|%s|%%" % t,)).fetchone():
        return []                                                          # told already today
    try:
        import sqlite3                                                     # noqa: PLC0415
        try:
            import flask                                                   # noqa: F401, PLC0415
        except ImportError:                                                # a cron run with -I hides the user's packages: put back, after the rest (as lab_correct.tick)
            import site                                                    # noqa: PLC0415
            sys.path.append(site.getusersitepackages())
        import lab_staff as LS                                             # noqa: PLC0415
        if LS._fin_db is None and os.path.isfile(J.FIN_DB):                # the cron has no app: its settings read-only from finance.db
            f = sqlite3.connect("file:%s?mode=ro" % J.FIN_DB, uri=True, timeout=10, check_same_thread=False)
            LS._fin_db = lambda: f
        import lab_disc as LD                                              # noqa: PLC0415
        got = [LD.unentered(c, d) for d in J.items(c, t)]
    except Exception:                                                      # noqa: BLE001 -- no reminder rather than a wrong one
        return []
    got = [x for x in got if x > 0.5]
    if not got:
        return []
    body = "आज %d मरीज़ का पैसा Labmate में है, आपकी एंट्री बाकी है · ₹%s" % (len(got), J.inr(sum(got)).replace("₹", ""))
    return [("recpay|%s|%s" % (t, u), u, _payload("पैसा लिखना बाकी", body, RECEPTION, "lab-recpay")) for u in rec_logins()]


def messages(c, now):
    """S1554: printed and not said to be at reception; the lab mobile silent; Monday's one line to the owner."""
    try:
        import lab_msg_watch                                               # noqa: PLC0415
        return lab_msg_watch.alerts(c, now, _payload)
    except Exception:                                                      # noqa: BLE001 -- the other alerts never wait for these
        return []


def day_report(c, now):
    """S1611: the reminders his or Dr Bhawna's 'Send' put in lab_day_send (the day's report), each rung once."""
    try:
        import lab_day_report                                              # noqa: PLC0415
        return lab_day_report.pushes(c, now, _payload)
    except Exception:                                                      # noqa: BLE001 -- the other alerts never wait for these
        return []


def wanted(c, now=None):
    now = now or J.now()
    seen, out = set(), []
    for w in home_jobs(c, now) + urgent_samples(c, now) + corrections(c, now) + unentered(c, now) + messages(c, now) + day_report(c, now):
        if w[0] not in seen:
            seen.add(w[0])
            out.append(w)
    return out


def tick(lab_path=None, now=None):
    if os.path.exists(OFF_ALL) or os.path.exists(OFF_OWN):
        print("%s staff push: OFF" % J.stamp())
        return {"ok": True, "off": True}
    now = now or J.now()
    c = J.con(lab_path)
    try:
        ensure(c)
        first = c.execute("SELECT COUNT(*) FROM lab_staff_sent").fetchone()[0] == 0
        if not first and not in_hours(now):
            return {"ok": True, "sent": 0, "marked": 0, "first": False, "hours": False}
        sent = marked = 0
        for k, u, p in wanted(c, now):
            if c.execute("SELECT 1 FROM lab_staff_sent WHERE pkey=?", (k,)).fetchone():
                continue
            if first:
                c.execute("INSERT INTO lab_staff_sent (pkey, who, at, sent, failed) VALUES (?,?,?,0,0)", (k, u, J.stamp()))
                marked += 1
                continue
            try:
                a, b = _push(u, p)
            except Exception as ex:                                        # noqa: BLE001
                print("%s staff push to %s failed: %s" % (J.stamp(), u, type(ex).__name__))
                continue
            c.execute("INSERT INTO lab_staff_sent (pkey, who, at, sent, failed) VALUES (?,?,?,?,?)",
                      (k, u, J.stamp(), int(a or 0), int(b or 0)))
            c.commit()                                     # S1408: never hold the database while the next phone is rung
            sent += 1
        if first:
            c.execute("INSERT OR IGNORE INTO lab_staff_sent (pkey, who, at, sent, failed) VALUES ('seed','cron',?,0,0)",
                      (J.stamp(),))
        c.commit()
        if sent or marked or first:
            print("%s staff push: sent %d, marked %d (first run %s)" % (J.stamp(), sent, marked, first))
        return {"ok": True, "sent": sent, "marked": marked, "first": first}
    finally:
        c.close()


def main(argv):
    if len(argv) > 1 and argv[1] == "push":
        r = tick()
        return 0 if r.get("ok") else 1
    print("usage: lab_staff_push.py push")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
