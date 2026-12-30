#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stay_ask.py -- S1747_LEAVING_OR_STAYING (the parent, S828, 30-Dec-2026; the owner's 'Shivani forgets to punch out when she leaves' 18:25, 'Build' 18:29).
SHE IS ASKED, AND THE WORK DOES NOT WAIT FOR HER PUNCH.

  16:15   Shivani is in and has not punched out: her phone (and the reception phone, while it is hers) asks "leaving or staying?". Her home carries the same two buttons
          from 15:45. A Sunday: the times follow the end of her Sunday duty (asked 15 minutes after it, passed on 30 minutes after it, asked again three hours after it).
  LEAVING, or NO ANSWER BY 16:30 -> she is taken as gone: the reception phone passes to the next person in (phone_desk.segments), calls and messages for the people at the
          clinic no longer go to her (presence.today), and work she had for someone absent goes on by the owner's list (cover.assign). The next person and the owner are told once.
  STAYING -> nothing moves; asked again at 19:00, passed on at 19:15 when there is no answer.
  BACK    "Main yahin hoon" on her home, signing in on the reception phone, or a new punch-in: she is in again from that minute.
  NOBODY ELSE IS IN -> with no answer nothing passes: the phone stays with her, and the owner is told once.
  Not on a closed day; not while the attendance machine cannot be relied on; not within two hours of her punch-in.

NEVER A PUNCH. punches.csv, the attendance pages, the staff register and the salary are not read from here and not written: only who has the phone and the work.
Store: the table `stay` in phone_desk.db (day, minute, what was asked or answered) -- the past is worked out from it the same way whoever asks, and when.
Switches: his page Reception phone, "Ask Shivani" (tell_eve) . the file /root/finance/_off/S1747 there = as before S1747. No name of a patient, no number in this file."""
import datetime as dt
import os
import sqlite3
import sys

KIT = "S1747_LEAVING_OR_STAYING"
OFF = os.environ.get("S1747_OFF", "/root/finance/_off/S1747")
LOGIN, NAME = "shivani", "Shivani"
END = dt.time(16, 0)                                 # a weekday's end of her duty (phone_desk.leaving's 15:45 is a quarter of an hour before it)
M = dt.timedelta(minutes=1)
SHOW, ASK, DUE, AGAIN, AGAIN_DUE = -15 * M, 15 * M, 30 * M, 180 * M, 195 * M
LAST = dt.time(21, 0)
FMT = "%Y-%m-%d %H:%M:%S"
DDL = ("CREATE TABLE IF NOT EXISTS stay (id INTEGER PRIMARY KEY, day TEXT NOT NULL, login TEXT NOT NULL, at TEXT NOT NULL, k TEXT NOT NULL, how TEXT NOT NULL DEFAULT '', "
       "told TEXT NOT NULL DEFAULT '')", "CREATE INDEX IF NOT EXISTS stay_day ON stay(day, login)")
# k: ask1, ask2 (asked) . stay, left (her answer) . none (no answer: passed on) . alone1, alone2 (no answer, nobody else in: the owner told, nothing passed)


def _D():
    import phone_desk                                # noqa: PLC0415
    return phone_desk


def on():
    return not os.path.exists(OFF)


def _warn(m):
    print("stay_ask S1747: %s" % m, file=sys.stderr)


def init():
    c = _D().con()
    try:
        for q in DDL:
            c.execute(q)
    finally:
        c.close()


def rows(day, upto=None):
    """[(id, time, k, told)] of that day, oldest first; [] when switched off, not there or not readable."""
    D = _D()
    if not on() or not os.path.exists(D.DB):
        return []
    try:
        c = sqlite3.connect("file:%s?mode=ro" % D.DB, uri=True, timeout=5)
        try:
            out = [(r[0], dt.datetime.strptime(r[1], FMT), r[2], r[3]) for r in c.execute("SELECT id, at, k, told FROM stay WHERE day=? AND login=? ORDER BY at, id", (day, LOGIN))]
        finally:
            c.close()
        return [r for r in out if upto is None or r[1] <= upto]
    except sqlite3.Error:
        return []


def turns(login, base, day, upto=None):
    """phone_desk.turns' [(time, 'in'|'out')] of one person with her answers laid over it: [(time, 'in'|'out', why)]; why: 'punch', 'said' (leaving), 'none' (no answer), 'back'."""
    ev = [(t, 0, k, "punch") for t, k in base]
    if login == LOGIN and base:
        ev += [(t, 1, {"stay": "in", "left": "out", "none": "out"}[k], {"stay": "back", "left": "said", "none": "none"}[k]) for _i, t, k, _s in rows(day, upto) if k in ("stay", "left", "none")]
    out, inside, punched = [], False, False
    for t, _n, k, why in sorted(ev):
        if why == "punch":
            punched = k == "in"
        elif not punched:                            # not in by the machine: an answer brings nobody in and takes nobody out
            continue
        if (k == "in") != inside:
            inside = k == "in"
            out.append((t, k, why))
    return out


def out_at(login, base, day, upto=None):
    """When she was taken as gone, or None while she is in (or was never in)."""
    t = turns(login, base, day, upto)
    return t[-1][0] if t and t[-1][1] == "out" else None


def _end(day, got):
    """The end of her duty that day; None on a Sunday she is not on."""
    d = dt.date.fromisoformat(day)
    if d.weekday() != 6:
        return dt.datetime.combine(d, END)
    import calls_console as CC                       # noqa: PLC0415
    w = CC.roster_window(got[2][LOGIN], day) if LOGIN in got[2] else None
    return w[1].replace(tzinfo=None) if w else None


def _in(login, got, day, at):
    D = _D()
    t = turns(login, D.turns([x for x in got[0].get(login, []) if x <= at]), day, at)
    return bool(t) and t[-1][1] == "in"


def next_in(got, day, at):
    """Who gets the phone when she goes: the next person in, by phone_desk's own order; None when nobody else is in."""
    D = _D()
    c = D.con()
    try:
        off = D._people_off(c)
    finally:
        c.close()
    return next((x for x in D.ORDER if x != LOGIN and not off.get(x) and _in(x, got, day, at)), None)


def _put(day, at, k, how=""):
    c = _D().con()
    try:
        c.execute("INSERT INTO stay (day, login, at, k, how) VALUES (?,?,?,?,?)", (day, LOGIN, at.strftime(FMT), k, how))
    finally:
        c.close()


def picture(at):
    """dict(st, to, end) for her home and the page: st '' (nothing to ask now) . 'ask' . 'stay' . 'gone'. to: who has the phone when it is not hers."""
    D, day = _D(), at.date().isoformat()
    got = D.punches(day) if on() else None
    out = dict(st="", to="", end=None)
    if not got:
        return out
    base = D.turns([x for x in got[0].get(LOGIN, []) if x <= at])
    end = _end(day, got)
    if not base or base[-1][1] == "out" or not end or at < end + SHOW:
        return out
    said = [k for _i, t, k, _s in rows(day, at) if k in ("stay", "left", "none")]
    h = D.holder_at(at)
    out.update(st={"stay": "stay", "left": "gone", "none": "gone"}.get(said[-1] if said else "", "ask"), end=end, to=D.PEOPLE[h]["name"] if h and h != LOGIN else "")
    return out


def answer(a, how, at=None):
    """Her tap. -> True when it was taken (the hour is right and the machine says she is in)."""
    at = at or _D().now()
    p = picture(at)
    if a not in ("stay", "left") or not p["st"]:
        return False
    if {"stay": "stay", "left": "gone"}[a] != p["st"] or a == "stay":        # 'staying' again counts afresh: it answers the later question too
        _put(at.date().isoformat(), at, a, how)
    return True


def back(login, at=None):
    """She has signed in on the reception phone after she was taken as gone: she is here."""
    at = at or _D().now()
    if login == LOGIN and picture(at)["st"] == "gone":
        _put(at.date().isoformat(), at, "stay", "phone")


def _hm(t):
    return "%d:%02d" % ((t.hour - 1) % 12 + 1, t.minute)


def _work_waits(day):
    """True when the owner's cover list is on: an absent person's work moves with her going."""
    try:
        c = sqlite3.connect("file:%s?mode=ro" % os.environ.get("FINANCE_DB", "/root/finance/finance.db"), uri=True, timeout=5)
        try:
            r = c.execute("SELECT value FROM setting WHERE key='cover.on'").fetchone()
        finally:
            c.close()
        return bool(r) and str(r[0]).strip() == "1"
    except sqlite3.Error:
        return False


def sweep(push, at):
    """From phone_alert.tell, every three minutes, after its own checks (the phone set up, the clinic open, the machine working). -> notices sent."""
    D, day = _D(), at.date().isoformat()
    if not on():
        return 0
    got = D.punches(day)
    if not got or not got[0].get(LOGIN):
        return 0
    n = 0

    def send(who, title, body, url, tag, stay=False):
        try:
            return 1 if (push(who, {"title": title, "body": body, "url": url, "tag": "s1747-" + tag, "ttl": 900 if stay else 7200, "requireInteraction": stay, "renotify": True}) or (0, 0))[0] > 0 else 0
        except Exception as ex:                      # noqa: BLE001
            _warn("push: %s" % type(ex).__name__)
            return 0
    base = D.turns([x for x in got[0][LOGIN] if x <= at])
    end, R = _end(day, got), rows(day, at)
    if end and base and _in(LOGIN, got, day, at) and at.time() <= LAST:
        rnd = 2 if at >= end + AGAIN else 1 if at >= end + ASK else 0
        ask_t, due_t = (end + ASK, end + DUE) if rnd == 1 else (end + AGAIN, end + AGAIN_DUE)
        asked = next((t for _i, t, k, _s in R if k == "ask%d" % rnd), None)
        said = any(k == "stay" and t >= ask_t - 30 * M for _i, t, k, _s in R)
        if rnd and not said and at - base[-1][0] >= 120 * M:
            if asked is None:
                _put(day, at, "ask%d" % rnd)
                till = max(due_t, at + 14 * M)
                t, b = "Shivani, ja rahi hain ya rukengi?", "Yahan dabaiye. Jawab nahi aaya to %s par phone aur baaki kaam aage chala jayega." % _hm(till)
                n += send(LOGIN, t, b, "/portal/phone/stay", "ask", True)
                if D.state(at)["holder"] == LOGIN:
                    n += send("reception", t, b, "/portal/phone/stay", "ask", True)
            elif at >= due_t and at - asked >= 13 * M:
                if next_in(got, day, at):
                    _put(day, at, "none")
                elif not any(k == "alone%d" % rnd for _i, _t, k, _s in R):
                    _put(day, at, "alone%d" % rnd)
                    n += send("manoj", "Shivani has not punched out", "She did not answer, and nobody else on the list is in. The reception phone stays in her name.", "/portal/phone/owner", "alone")
    # her going is told once, whether she tapped or not
    new = [r for r in rows(day, at) if r[2] in ("left", "none") and not r[3]]
    if new:
        i, t, k, _s = new[-1]
        c = D.con()
        try:
            c.execute("UPDATE stay SET told=? WHERE day=? AND login=? AND k IN ('left','none') AND told=''", (at.strftime(FMT), day, LOGIN))      # claimed first: never sent twice
        finally:
            c.close()
        if not _in(LOGIN, got, day, at):             # she may have said "I am here" since
            h0, h1 = D.holder_at(t - dt.timedelta(seconds=1)), D.state(at)["holder"]
            absent = not got[0].get("alisha") and _work_waits(day)
            sh = _in("shavez", got, day, at)
            body = ("She did not answer at %s. " % _hm(next((x for _i, x, q, _s in reversed(R) if q.startswith("ask")), t))) if k == "none" else "She said so on her phone; no punch yet. "
            body += ("Reception phone: %s." % (D.PEOPLE[h1]["name"] if h1 else "nobody")) if h0 == LOGIN else ""
            body += (" Alisha's work: %s." % ("Shavez" if sh else "it waits")) if absent else ""
            n += send("manoj", "Shivani has not punched out" if k == "none" else "Shivani is leaving", body.strip() + " Attendance is not changed.", "/portal/phone/owner", "gone")
            if h0 == LOGIN and h1 and h1 != LOGIN:
                n += send(h1, "Reception phone ab aapke paas hai", "Shivani ja chuki hain." + (" Alisha ka baaki kaam bhi aapke paas hai." if absent and h1 == "shavez" else ""), "/portal", "next")
            elif absent and sh:
                n += send("shavez", "Alisha ka kaam ab aapke paas hai", "Shivani ja chuki hain.", "/portal", "next")
    return n


PAGE = """<!doctype html><html lang=hi><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Ja rahi hain?</title><style>
*{box-sizing:border-box}body{margin:0;background:#EEF2F0;color:#1B2622;font:17px/1.45 "Segoe UI",system-ui,sans-serif}main{max-width:460px;margin:0 auto;padding:28px 16px;display:flex;flex-direction:column;gap:14px}
h1{font-size:23px;margin:0}p{margin:0}button,a.b{display:block;width:100%%;min-height:64px;border:0;border-radius:12px;font:700 19px "Segoe UI",system-ui,sans-serif;color:#fff;text-align:center;text-decoration:none;padding:18px 10px;cursor:pointer}
.go{background:#8A3F14}.st{background:#0F6B4A}.b{background:#1D5B8C}.n{background:#FFF3D6;border-radius:10px;padding:10px 12px}</style></head><body><main>%s</main><script>
function s(a,b){b.disabled=true;fetch('/portal/phone/stay',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-Desk':'1'},body:JSON.stringify({a:a})}).then(function(r){if(!r.ok)throw 0;location.reload();}).catch(function(){b.disabled=false;document.getElementById('e').hidden=false;});}
</script></body></html>"""


def page(p, at):
    go, st = "<button class=go type=button onclick=\"s('left',this)\">Ja rahi hoon</button>", "<button class=st type=button onclick=\"s('stay',this)\">%s</button>"
    err = "<p id=e class=n hidden>Save nahi hua. Dobara dabaiye.</p><a class=b href='/portal'>Home</a>"
    punch = "<p class=n>Jaate samay machine par punch zaroor karein.</p>"
    if p["st"] == "gone":
        x = "<h1>Theek hai, Shivani</h1><p>%s</p>%s" % (("Reception phone ab %s ke paas hai." % p["to"]) if p["to"] else "Aapka baaki kaam aage chala gaya hai.", punch) + st % "Main abhi yahin hoon"
    elif p["st"] == "stay":
        x = "<h1>Theek hai, aap ruk rahi hain</h1><p>Kaam aapke paas rahega.%s</p>%s%s" % (" %s baje phir poochhenge." % _hm(p["end"] + AGAIN) if at < p["end"] + AGAIN else "", punch, go)
    elif p["st"] == "ask":
        x = "<h1>Shivani, ja rahi hain ya rukengi?</h1>%s%s%s" % (go, st % "Ruk rahi hoon", punch)
    else:
        x = "<h1>Abhi kuchh nahi poochhna hai</h1>"
    return PAGE % (x + err)


def install(app, on_phone, sso_user):
    from flask import request, redirect, jsonify, make_response          # noqa: PLC0415
    init()

    def hers():
        """'own' (her sign-in) . 'phone' (the reception phone while it is hers) . ''"""
        if str((sso_user(request) or {}).get("user") or "") == LOGIN:
            return "own"
        try:
            return "phone" if on_phone() and _D().holder_at(_D().now()) == LOGIN else ""
        except Exception:                            # noqa: BLE001
            return ""

    @app.route("/portal/phone/stay", methods=["GET", "POST"])
    def s1747_stay():
        w, at = hers(), _D().now()
        if not w:
            return (jsonify(ok=False, error="not_yours"), 403) if request.method == "POST" else redirect("/portal")
        if request.method == "POST":
            if request.headers.get("X-Desk") != "1":
                return jsonify(ok=False, error="bad_request"), 400
            ok = answer(str((request.get_json(silent=True) or {}).get("a") or ""), w, at)
            return jsonify(ok=ok), 200 if ok else 409
        r = make_response(page(picture(at), at))
        r.headers["Content-Type"] = "text/html; charset=utf-8"
        r.headers["Cache-Control"] = "no-store"
        return r
