#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_msg_watch.py -- S1554_LAB_MESSAGES (NK Pathology, session 756, 22-Dec-2026). What the lab mobile's messages stand on, without Flask, so that the 2-minute cron
(lab_staff_push.py) reads it too: who is a patient of our own counter, which printed reports nobody has said are at reception, whether the mobile is silent.

  alerts(c, now)  [(once-key, login, payload)] in the shape of lab_staff_push.wanted():
     * a printed report 30 minutes old that neither the lab ('given') nor reception ('received') has tapped -> reception, in Hindi, at most once an hour;
     * the lab mobile silent for 30 minutes in the lab's hours -> reception; for an hour -> the owner too;
     * Monday from 9 am -> the owner: for how many patients the mobile was taken last week, and by whom.
Everything is off while lab.msg.on is not 1. No number and no name of a patient is in any alert."""
import datetime as dt

import lab_journey as J

ON, SINCE = "lab.msg.on", "lab.msg.since"
PAGE, OWN = "/finance/lab/r/msgs", "/finance/lab/messages"
OPEN, SHUT = (8, 30), (20, 30)
ASK_AFTER, SILENT, SILENT_OWNER = 30, 30, 60                               # minutes
COUNTER = ("Lab counter", "Lab")
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_mob (id INTEGER PRIMARY KEY AUTOINCREMENT, sample_id INTEGER, bkey TEXT, mobile TEXT, src TEXT NOT NULL, clinic_id TEXT, remind INTEGER, who TEXT, at TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS lab_mob_s ON lab_mob (sample_id)",
    "CREATE INDEX IF NOT EXISTS lab_mob_b ON lab_mob (bkey)",
    "CREATE INDEX IF NOT EXISTS lab_mob_m ON lab_mob (mobile)",
    "CREATE TABLE IF NOT EXISTS lab_msgq (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, sample_id INTEGER, bkey TEXT, slip TEXT, mobile TEXT, last4 TEXT, text TEXT,"
    " state TEXT NOT NULL, why TEXT, at TEXT NOT NULL, out_at TEXT, sent_at TEXT, who TEXT)",
    "CREATE INDEX IF NOT EXISTS lab_msgq_st ON lab_msgq (state, id)",
    "CREATE TABLE IF NOT EXISTS lab_msg_kv (k TEXT PRIMARY KEY, v TEXT)")


def ensure(c):
    for s in SCHEMA:
        c.execute(s)
    c.commit()


def kv(c, k, d=""):
    r = c.execute("SELECT v FROM lab_msg_kv WHERE k=?", (k,)).fetchone() if J.has(c, "lab_msg_kv") else None
    return r[0] if r and r[0] is not None else d


def put_kv(c, k, v):
    c.execute("INSERT INTO lab_msg_kv (k, v) VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))


def is_dth(d):
    s, b = d.get("sample"), d.get("bill")
    if s and s["kind"] != "lab":
        return True
    co = ("%s" % ((b or {}).get("company") or "")).upper()
    return any(w in co for w in ("DTH", "AYUSH", "CASHLESS", "TPA"))


def counter(d):
    """A patient of our own counter: not DTH's, not a collection centre's (their reports go back to the centre)."""
    return not is_dth(d) and d.get("origin") in COUNTER


def slip(d):
    return (d["sample"] or {}).get("slip_no") or (d["bill"] or {}).get("req") or ""


def whole(d):
    """Nothing of this patient's report is still to come."""
    return not (d["part"] or d["left"] or (d["proc"] and d["proc"]["new"]))


def not_said(c, now):
    """The printed reports of our counter that nobody has said are at reception, today's and yesterday's, the oldest first."""
    out = []
    since = J.setting_fin(SINCE, "") or "9999"
    for k in (1, 0):
        for d in J.items(c, (now.date() - dt.timedelta(days=k)).isoformat()):
            if counter(d) and d["printed"] and d["first_print"] and J.stamp(d["first_print"]) >= since and whole(d) and not (d["handed"] or d["rec"] or d["over"]):
                out.append(d)
    return out


def open_now(now):
    return OPEN <= (now.hour, now.minute) < SHUT


def silent_for(c, now):
    """Minutes since the mobile last asked, counted inside the lab's hours only; None before it has ever asked."""
    t = J.parse_t(kv(c, "seen"))
    if not t:
        return None
    start = now.replace(hour=OPEN[0], minute=OPEN[1], second=0, microsecond=0)
    return max(0, int((now - max(t, start)).total_seconds() // 60))


def taken(c, a, b):
    """({login: [asked, with a number]}, patients of our counter that reception never entered) from day a to day b, both in."""
    who, none = {}, 0
    d = dt.date.fromisoformat(a)
    while d.isoformat() <= b:
        for x in J.items(c, d.isoformat()):
            if not counter(x):
                continue
            if not x["sid"]:
                none += 1
                continue
            r = c.execute("SELECT mobile FROM lab_mob WHERE sample_id=? ORDER BY id DESC LIMIT 1", (x["sid"],)).fetchone()
            w = who.setdefault((x["sample"]["who"] or "").lower(), [0, 0])
            w[0] += 1
            w[1] += 1 if r and r[0] else 0
        d += dt.timedelta(days=1)
    return who, none


def _words(v):
    return [w.strip().lower() for w in str(v or "").split(",") if w.strip()]


def alerts(c, now, payload):
    if J.setting_fin(ON, "0") != "1" or not J.has(c, "lab_msg_kv") or not open_now(now):
        return []
    rec = _words(J.setting_fin("lab.reception.logins", "") or "shivani,alisha,shavez")
    own = _words(J.setting_fin("darpan.owners", "") or "manoj")
    t, h, out = now.date().isoformat(), now.hour, []
    told = lambda k: J.has(c, "lab_staff_sent") and c.execute("SELECT 1 FROM lab_staff_sent WHERE pkey LIKE ? LIMIT 1", (k + "|%",)).fetchone()      # noqa: E731
    k = "msgask|%s|%02d" % (t, h)
    if not told(k):
        n = sum(1 for d in not_said(c, now) if J.mins(now, d["first_print"]) >= ASK_AFTER)
        if n:
            out += [("%s|%s" % (k, u), u, payload("%d रिपोर्ट छप गई, रिसेप्शन पर आई?" % n, "एक बार दबाकर बताएँ, तभी मरीज़ को मैसेज जाएगा", PAGE, "lab-msgask")) for u in rec]
    m = silent_for(c, now)
    k = "msgdead|%s|%02d" % (t, h)
    if m is not None and m >= SILENT and not told(k):
        out += [("%s|%s" % (k, u), u, payload("NK का मोबाइल बंद है", "%d मिनट से मैसेज नहीं जा रहे। चार्ज और इंटरनेट देखें" % m, PAGE, "lab-msgdead")) for u in rec]
    k = "msgdeado|%s" % t
    if m is not None and m >= SILENT_OWNER and not told(k):
        out += [("%s|%s" % (k, u), u, payload("The lab mobile is silent", "No message has gone for %d minutes" % m, OWN, "lab-msgdead")) for u in own]
    k = "msgweek|%s" % t
    if now.weekday() == 0 and h >= 9 and not told(k):
        who, none = taken(c, (now.date() - dt.timedelta(days=7)).isoformat(), (now.date() - dt.timedelta(days=1)).isoformat())
        a, b = sum(v[0] for v in who.values()) + none, sum(v[1] for v in who.values())
        if a:
            body = "Mobile taken for %d of %d. %s%s" % (b, a, ", ".join("%s %d of %d" % (u.capitalize(), v[1], v[0]) for u, v in sorted(who.items())), " . Not entered at all: %d" % none if none else "")
            out += [("%s|%s" % (k, u), u, payload("Lab messages, last week", body, OWN, "lab-msgweek")) for u in own]
    return out
