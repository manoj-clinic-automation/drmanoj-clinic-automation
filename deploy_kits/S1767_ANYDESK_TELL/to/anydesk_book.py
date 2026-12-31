#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""anydesk_book.py -- S1761_ANYDESK_LOG (Sanjeevni session 830, 31-Dec-2026; D1782): THE LOG OF EVERY ANYDESK SESSION ON THE MEDICAL PC.

His word 09:55: Amir often forgets his AnyDesk tap; the Marg person and the BL Computers engineer also come in -- a log of all of them, from now on.
  THE PC   medical_agent -> marg_watch -> anydesk_log.py reads AnyDesk's own record once a minute and posts the session lines here
           (marg_door, header X-Marg-Note: anydesk, the PC's own key).  AnyDesk writes in UTC; everything here is said in IST.
  THE LOG  /finance/anydesk (the medical unit's checker -- the owner): each visit -- the day, who, from, to, how long connected, how many
           times it was connected again; a computer that asked and was not let in.  Nothing is kept twice: sessions are worked out from the lines.
  WHO      an AnyDesk number is named once by the owner (anydesk_name) and stays named, for the past as well.
  AMIR     a visit from a computer named Amir marks his day as an AnyDesk day by itself (step 1 'remote', by the system) when he has not
           tapped, or tapped "punched" within an hour of the session -- so the register card and his visit report are right without his tap.
  THE MESSAGE  (S1767, D1783, his 12:53) someone let in = one message to the owner's phone, within a minute or two: who, since when.  The same
           computer back within 20 minutes is the same visit and is not said again.  A message that could not go is tried at the next beat.
Tables: anydesk_line, anydesk_name, anydesk_seen, anydesk_told.  Off: /root/finance/_off/ANYDESK_AMIR_OFF (Amir's mark), ANYDESK_TELL_OFF (the
messages), or ALL_OFF (both).  No patient data."""
import datetime as dt
import hashlib
import html
import json
import os
import re
import sqlite3
import sys

from flask import Blueprint, Response, jsonify, redirect, request

KIT = "S1767_ANYDESK_TELL"
HERE = os.path.dirname(os.path.abspath(__file__))
IST = dt.timedelta(hours=5, minutes=30)
JOIN_MIN = 20                                                   # the same computer back within this many minutes: the same visit
QUIET_MIN = 15                                                  # the PC has not been heard for this long: said on the page
NAME_DAYS = 45                                                  # an unnamed computer seen this recently is asked about on top
MAX_LINES, MAX_BODY = 400, 400000
WHO = ("Amir", "Ram Singh (Marg)", "BL Computers", "Dr Manoj")
TELL_HOURS = 6                                                  # a visit older than this when it is first heard of is not said any more
bp = Blueprint("anydesk_book", __name__)
_require = None
_db = None
DDL = ("CREATE TABLE IF NOT EXISTS anydesk_line (h TEXT PRIMARY KEY, at TEXT NOT NULL, kind TEXT NOT NULL, ad_id TEXT, shown TEXT, pid TEXT, came TEXT NOT NULL)",
       "CREATE TABLE IF NOT EXISTS anydesk_name (ad_id TEXT PRIMARY KEY, name TEXT NOT NULL, by_user TEXT, at TEXT NOT NULL)",
       "CREATE TABLE IF NOT EXISTS anydesk_seen (pc TEXT PRIMARY KEY, at TEXT NOT NULL, version TEXT, lines INTEGER)",
       "CREATE TABLE IF NOT EXISTS anydesk_told (k TEXT PRIMARY KEY, at TEXT NOT NULL, how TEXT)")
TS = r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\.\d+\s+back\s+(\d+)\s.*app\.backend_session - "
RX = (("ask", re.compile(TS + r"Incoming session request: (.*?) ?\((\d{5,12})\)\s*$")),
      ("start", re.compile(TS + r"Session started \(ok\)")),
      ("stop", re.compile(TS + r"Session stopped\.")))
CONN = re.compile(r"^Incoming\s+(\d{4}-\d\d-\d\d), (\d\d:\d\d)\s+(\S+)\s+(\S+)\s+(\d{5,12})\s*$")


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def now():
    return dt.datetime.utcnow().replace(microsecond=0) + IST


def _p(s):
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S")


def _ist(s):
    return (_p(s) + IST).strftime("%Y-%m-%d %H:%M:%S")


def ensure(cx):
    for d in DDL:
        cx.execute(d)


# ------------------------------------------------------------------------------------------------ the lines
def read(src, text):
    """(kind, at IST, ad_id, shown, pid) of a line that says something about a session, or None."""
    t = str(text or "").strip()
    if src == "conn":
        m = CONN.match(t)
        return ("conn_" + ("no" if m.group(3).upper() == "REJECTED" else "yes"), _ist("%s %s:00" % (m.group(1), m.group(2))), m.group(5), m.group(4), "") if m else None
    if src != "ad":
        return None
    for kind, rx in RX:
        m = rx.search(t)
        if m:
            return (kind, _ist(m.group(1)), m.group(4) if kind == "ask" else "", m.group(3).strip() if kind == "ask" else "", m.group(2))
    return None


def take(cx, body):
    """The PC's lines: only those about a session are kept, once each.  How many were new."""
    ensure(cx)
    came, new = now().isoformat(sep=" "), 0
    for r in body["lines"]:
        x = read(r.get("src"), r.get("text"))
        if x is None:
            continue
        h = hashlib.sha1(("%s|%s" % (r["src"], " ".join(str(r["text"]).split()))).encode("utf-8", "replace")).hexdigest()
        new += cx.execute("INSERT OR IGNORE INTO anydesk_line (h, at, kind, ad_id, shown, pid, came) VALUES (?,?,?,?,?,?,?)",
                          (h, x[1], x[0], x[2], x[3][:60], x[4], came)).rowcount
    beat(cx, body.get("version"), len(body["lines"]))
    return new


def beat(cx, version="", n=0):
    ensure(cx)
    cx.execute("INSERT INTO anydesk_seen (pc, at, version, lines) VALUES ('MEDICAL',?,?,?) ON CONFLICT(pc) DO UPDATE SET at=excluded.at, "
               "version=CASE WHEN excluded.version='' THEN version ELSE excluded.version END, lines=lines+excluded.lines",
               (now().isoformat(sep=" "), str(version or "")[:20], int(n)))


def heard(cx):
    """When the medical PC was last heard: its session lines, or its five-minute beat to the Marg door (S722)."""
    r = cx.execute("SELECT at FROM anydesk_seen WHERE pc='MEDICAL'").fetchone()
    a, b = str(r[0])[:19] if r else "", ""
    try:
        with open(os.environ.get("S722_SEEN_FILE", "/root/marg_ingest/medical_seen.json"), encoding="utf-8") as fh:
            b = str(json.load(fh).get("at") or "")[:19].replace("T", " ")
    except (OSError, ValueError):
        pass
    return max(a, b) if a else ""


# ------------------------------------------------------------------------------------------------ the sessions, the visits
def names(cx):
    return {r[0]: r[1] for r in cx.execute("SELECT ad_id, name FROM anydesk_name")}


def sessions(cx):
    """[dict(id, shown, ask, start, end, state)] oldest first.  state: in (let in), no (asked, not let in), open (connected now), ? (no end written)."""
    ensure(cx)
    L = [dict(at=r[0], kind=r[1], id=r[2], shown=r[3], pid=r[4]) for r in
         cx.execute("SELECT at, kind, ad_id, shown, pid FROM anydesk_line ORDER BY at, CASE kind WHEN 'ask' THEN 0 WHEN 'start' THEN 1 WHEN 'stop' THEN 2 ELSE 3 END")]
    out, open_ = [], {}
    for l in L:
        if l["kind"] == "ask":
            s = dict(id=l["id"], shown=l["shown"], ask=l["at"], start="", end="", state="")
            out.append(s)
            open_[l["pid"]] = s
        elif l["kind"] in ("start", "stop") and l["pid"] in open_:
            s = open_[l["pid"]]
            s["start" if l["kind"] == "start" else "end"] = l["at"]
            if l["kind"] == "stop":
                del open_[l["pid"]]
    whole = list(out)
    used = set()
    for l in L:                                                 # AnyDesk's connection list goes back further than its detailed record
        if not l["kind"].startswith("conn"):
            continue
        t = _p(l["at"])
        hit = next((s for s in whole if s["id"] == l["id"] and id(s) not in used
                    and any(x and abs((_p(x) - t).total_seconds()) <= 75 for x in (s["start"], s["end"] if not s["start"] else "", s["ask"]))), None)
        if hit is None:
            hit = next((s for s in whole if s["id"] == l["id"] and _p(s["ask"]) <= t + dt.timedelta(seconds=60) and (not s["end"] or t <= _p(s["end"]))), None)
        if hit is not None:
            used.add(id(hit))
            continue
        yes = l["kind"] == "conn_yes"
        out.append(dict(id=l["id"], shown="", ask=l["at"], start=l["at"] if yes else "", end="" if yes else l["at"], state="?" if yes else "no", old=True))
    out.sort(key=lambda s: s["ask"])
    last = {}
    for s in out:
        last[s["id"]] = s
    for s in out:
        if not s["state"]:
            s["state"] = ("in" if s["end"] else "") if s["start"] else ("no" if s["end"] else "")
        if not s["state"]:                                      # no end written: connected now, or the PC was switched off in it
            s["state"] = "open" if s is out[-1] and (now() - _p(s["ask"])).total_seconds() < 12 * 3600 else "?"
    return out


def visits(cx):
    """The same computer back within JOIN_MIN is one visit.  Newest first."""
    N, V = names(cx), []
    at = {}
    for s in sessions(cx):
        v = at.get(s["id"])
        prev = v and (v["parts"][-1]["end"] or v["parts"][-1]["start"] or v["parts"][-1]["ask"])
        if v is None or (_p(s["ask"]) - _p(prev)).total_seconds() > JOIN_MIN * 60:
            v = dict(id=s["id"], name=N.get(s["id"], ""), shown="", parts=[])
            at[s["id"]] = v
            V.append(v)
        v["parts"].append(s)
        v["shown"] = s["shown"] or v["shown"]
    for v in V:
        P = [p for p in v["parts"] if p["start"]]
        v["in"] = bool(P)
        v["n"] = len(P)
        v["from"] = (P or v["parts"])[0]["start"] or v["parts"][0]["ask"]
        v["to"] = max([p["end"] for p in (P or v["parts"])] or [""])
        v["now"] = any(p["state"] == "open" for p in v["parts"])
        v["known"] = bool(P) and all(p["end"] for p in P)
        v["secs"] = sum((_p(p["end"]) - _p(p["start"])).total_seconds() for p in P if p["end"])
        v["day"] = v["from"][:10]
    shown = {}
    for v in V:
        shown[v["id"]] = v["shown"] or shown.get(v["id"], "")
    for v in V:
        v["shown"] = v["shown"] or shown[v["id"]]
    return sorted(V, key=lambda v: v["from"], reverse=True)


# ------------------------------------------------------------------------------------------------ Amir's day
def mark_amir(cx, day=None):
    """Today's AnyDesk visit of a computer named Amir is written as his step-1 answer when he has not said so himself.  True when written."""
    day = day or now().date().isoformat()
    if _off("ANYDESK_AMIR_OFF") or not cx.execute("SELECT 1 FROM sqlite_master WHERE name='amir_step_log'").fetchone():
        return False
    V = [v for v in visits(cx) if v["day"] == day and v["in"] and v["name"].strip().lower() == "amir"]
    if not V:
        return False
    r = cx.execute("SELECT id, done_at, note FROM amir_step_log WHERE day=? AND step=1 ORDER BY id DESC LIMIT 1", (day,)).fetchone()
    if r and r[2] == "remote":
        return False
    if r:                                                       # he said he punched: believed, unless he was on AnyDesk within the hour of saying it
        t = _p(str(r[1])[:19].replace("T", " "))
        if not any(_p(v["parts"][0]["ask"]) - dt.timedelta(hours=1) <= t <= _p(v["to"] or v["from"]) + dt.timedelta(hours=1) for v in V):
            return False
    ts = now().isoformat(sep=" ")
    if cx.execute("SELECT 1 FROM sqlite_master WHERE name='amir_day'").fetchone():
        cx.execute("INSERT OR IGNORE INTO amir_day (day, opened_at) VALUES (?,?)", (day, ts))
    cx.execute("INSERT INTO amir_step_log (day, step, done_at, by_user, note, replaces) VALUES (?,1,?,'system','remote',?)", (day, r[1] if r else ts, r[0] if r else None))
    return True


# ------------------------------------------------------------------------------------------------ the message to the owner
def _off(name):
    return any(os.path.exists(os.path.join(HERE, "_off", f)) for f in ("ALL_OFF", name))


def words(v):
    who = v["name"] or "a computer not named yet (%sending %s)" % ("“%s”, " % v["shown"] if v["shown"] else "", v["id"][-4:])
    if v["now"] or not v["to"]:
        return "AnyDesk: %s is on the medical PC" % who, "Since %s." % hm(v["from"])
    return "AnyDesk: %s was on the medical PC" % who, "%s – %s." % (hm(v["from"]), hm(v["to"]))


def push(cx, title, body, tag):
    """(sent, how) by the owner's one road (owner_notice's logins, order_rules' Web Push, else his ntfy)."""
    import order_rules as OR                                    # noqa: PLC0415
    import owner_notice as ON                                   # noqa: PLC0415
    stub = bool(os.environ.get("ORDER_PUSH_STUB"))
    if not stub and not ON._is_live(cx):
        return False, "not the live database"
    n, pl = 0, dict(kind="owner", title=title, body=body, url="/finance/anydesk", tag="anydesk-" + tag, ttl=6 * 3600, renotify=True)
    for u in [x.strip().lower() for x in str(ON.setting(cx, "owner_notice.to") or "manoj").split(",") if x.strip()]:
        try:
            n += int(OR._push(u, pl)[0] or 0)
        except Exception as e:                                  # noqa: BLE001
            print("anydesk_book: the message to %s: %s" % (u, type(e).__name__), file=sys.stderr)
    if n:
        return True, "app"
    return (False, "stub") if stub else ON._ntfy(title, body)


def tell(cx):
    """Every visit let in and not said yet: one message each.  How many went."""
    if _off("ANYDESK_TELL_OFF"):
        return 0
    ensure(cx)
    done = {r[0] for r in cx.execute("SELECT k FROM anydesk_told")}
    went, t = 0, now()
    for v in reversed(visits(cx)):
        a = v["parts"][0]
        k = "%s|%s" % (v["id"], a["ask"])
        age = (t - _p(v["from"])).total_seconds()
        if not v["in"] or k in done or age > TELL_HOURS * 3600 or (a.get("old") and age < 180):   # old: AnyDesk's short list only; its full lines are on the way
            continue
        if not cx.execute("INSERT OR IGNORE INTO anydesk_told (k, at, how) VALUES (?,?,'going')", (k, t.isoformat(sep=" "))).rowcount:
            continue
        cx.commit()                                             # taken by this process before the message goes: never twice
        try:
            ok, how = push(cx, *words(v), tag=re.sub(r"\D", "", a["ask"]))
        except Exception as e:                                  # noqa: BLE001
            ok, how = False, type(e).__name__
        if ok:
            cx.execute("UPDATE anydesk_told SET how=? WHERE k=?", (str(how)[:40], k))
            went += 1
        else:
            cx.execute("DELETE FROM anydesk_told WHERE k=?", (k,))   # tried again at the next beat
            print("anydesk_book: a message did not go: %s" % str(how)[:120], file=sys.stderr)
        cx.commit()
    return went


def on_beat(connect):
    """marg_door, every five minutes: a message that could not go is tried again."""
    try:
        cx = connect()
        try:
            tell(cx)
        finally:
            cx.close()
    except Exception as e:                                      # noqa: BLE001 -- the beat never fails for it
        print("anydesk_book beat: %s" % str(e)[:160], file=sys.stderr)


def setup(cx):
    """The installer's data step: what has been is not announced; the computer that calls itself rsc is Ram Singh's firm (his word 12:53)."""
    ensure(cx)
    ts, n = now().isoformat(sep=" "), 0
    for v in visits(cx):
        n += cx.execute("INSERT OR IGNORE INTO anydesk_told (k, at, how) VALUES (?,?,'before')", ("%s|%s" % (v["id"], v["parts"][0]["ask"]), ts)).rowcount
    r = 0
    for (i,) in cx.execute("SELECT DISTINCT ad_id FROM anydesk_line WHERE lower(shown)='rsc'").fetchall():
        r += cx.execute("INSERT INTO anydesk_name (ad_id, name, by_user, at) VALUES (?,'Ram Singh (Marg)','manoj 12:53',?) ON CONFLICT(ad_id) DO UPDATE SET "
                        "name=excluded.name, by_user=excluded.by_user, at=excluded.at WHERE name IN ('Amir','Marg')", (i, ts)).rowcount
    cx.commit()
    return n, r


# ------------------------------------------------------------------------------------------------ the PC's door (called by marg_door)
def note(connect):
    """marg_door's hand-over: the key is already proven there."""
    if request.files or (request.content_length or 0) > MAX_BODY:
        return jsonify(ok=False, status="REFUSED", message="too much at once"), 413
    b = request.get_json(silent=True)
    if not isinstance(b, dict) or not isinstance(b.get("lines"), list) or len(b["lines"]) > MAX_LINES or not all(isinstance(x, dict) for x in b["lines"]):
        return jsonify(ok=False, status="REFUSED", message="{pc, version, lines:[{src, text}]} is expected"), 400
    cx = connect()
    try:
        n = take(cx, b)
        cx.commit()
        try:
            if mark_amir(cx):
                cx.commit()
        except Exception as e:                                  # noqa: BLE001 -- the log stands without it
            cx.rollback()
            print("anydesk_book: Amir's day could not be marked: %s" % str(e)[:160], file=sys.stderr)
        try:
            tell(cx)
        except Exception as e:                                  # noqa: BLE001
            cx.rollback()
            print("anydesk_book: the message: %s" % str(e)[:160], file=sys.stderr)
    finally:
        cx.close()
    return jsonify(ok=True, status="NOTED", new=n), 200


# ------------------------------------------------------------------------------------------------ the owner's page
CSS = """*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#14181c;font:16px/1.45 system-ui,sans-serif}
main{max-width:900px;margin:0 auto;padding:14px 12px 48px}.hd{background:#0b5cad;color:#fff;padding:4px 12px;display:flex;align-items:center;gap:10px}
.hd a{color:#fff;text-decoration:none;font-size:26px;min-width:44px;min-height:44px;display:flex;align-items:center}h1{font-size:21px;margin:6px 0 2px}h2{font-size:17px;margin:22px 0 6px}
.m{color:#5b646d;font-size:14px}.c{background:#fff;border:1px solid #dde2e7;border-radius:12px;padding:12px 14px;margin:8px 0}.w{border-left:5px solid #b7791f}
.r{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}.r b{font-size:17px}.t{font-variant-numeric:tabular-nums;white-space:nowrap}
.on{color:#157347;font-weight:700}.no{color:#a50e0e}form{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
button,input[type=text]{font:inherit;min-height:44px;border-radius:10px;border:1px solid #b9c2ca;background:#fff;padding:8px 14px;color:#14181c}.o{display:flex;gap:8px}input[type=text]{width:150px}.c .x:first-child{border-top:0}
summary{cursor:pointer;color:#0b5cad;min-height:36px;padding-top:8px;font-size:15px}.x{font-size:15px;padding:4px 0;border-top:1px solid #eef1f4;display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}
.nav{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}.nav a{border:1px solid #b9c2ca;border-radius:10px;padding:10px 14px;min-height:44px;color:#14181c;text-decoration:none;background:#fff}
@media print{.hd,form,.nav,summary{display:none}body{background:#fff}}"""
WD = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def hm(s):
    return s[11:16] if s else "—"


def day_of(s):
    d = dt.date.fromisoformat(s[:10])
    return "%s, %02d-%02d-%04d" % (WD[d.weekday()], d.day, d.month, d.year)


def long(secs):
    m = int(round(secs / 60.0))
    return "under a minute" if m < 1 else ("%d min" % m if m < 60 else "%d h %02d min" % divmod(m, 60))


def tag(v):
    return v["name"] or ("“%s”" % v["shown"] if v["shown"] else "Not named")


def _hint(cx, ids):
    """{ad_id: how many of its visits had Amir's own taps in them} -- a help to name a computer, never a name by itself."""
    out = {}
    try:
        taps = [str(r[0])[:19].replace("T", " ") for r in cx.execute("SELECT done_at FROM amir_step_log WHERE by_user='amir'")]
        for v in visits(cx):
            if v["id"] in ids and v["in"]:
                a, z = v["parts"][0]["ask"], (_p(v["to"] or v["from"]) + dt.timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
                out.setdefault(v["id"], [0, 0])
                out[v["id"]][1] += 1
                out[v["id"]][0] += any(a <= t <= z for t in taps)
    except (sqlite3.Error, ValueError):
        pass
    return out


def name_form(ad_id, was=""):
    b = "".join("<button name=name value='%s'>%s</button>" % (esc(w), esc(w)) for w in WHO if w != was)
    return ("<form method=post action='/finance/anydesk/name'><input type=hidden name=id value='%s'>%s<span class=o><input type=text name=other maxlength=40 "
            "placeholder='another name'><button name=name value=''>Save</button></span></form>") % (esc(ad_id), b)


def card(v):
    p = v["parts"]
    if v["in"]:
        if v["now"]:
            right = "<span class='t on'>connected now</span>"
        elif v["to"]:
            right = "<span class=t>%s – %s</span>" % (hm(v["from"]), hm(v["to"]))
        else:
            right = "<span class=t>%s</span>" % hm(v["from"])
        sub = ("connected %s" % long(v["secs"]) if v["known"] else ("since %s" % hm(v["from"]) if v["now"] else "end not recorded")) + (", in %d connections" % v["n"] if v["n"] > 1 else "")
    else:
        right, sub = "<span class='t no'>%s</span>" % hm(v["from"]), "asked, was not let in"
    more = ""
    if len(p) > 1:
        more = "<details><summary>Each connection</summary>%s</details>" % "".join(
            "<div class=x><span class=t>%s</span><span>%s</span></div>" % (
                ("%s – %s" % (hm(x["start"]), "now" if x["state"] == "open" else hm(x["end"]))) if x["start"] else "%s" % hm(x["ask"]),
                (long((_p(x["end"]) - _p(x["start"])).total_seconds()) if x["end"] else "end not recorded" if x["state"] != "open" else "connected now")
                if x["start"] else "asked, not let in") for x in p)
    return ("<div class=c><div class=r><b>%s</b>%s</div><div class=m>%s</div>%s</div>" % (esc(tag(v)), right, esc(sub), more))


def page(cx, m=""):
    ensure(cx)
    V = visits(cx)
    months = sorted({v["day"][:7] for v in V} | {now().strftime("%Y-%m")}, reverse=True)
    m = m if m in months else months[0]
    un = []
    for v in V:
        if not v["name"] and v["id"] not in [u["id"] for u in un]:
            un.append(v)
    H = _hint(cx, {u["id"] for u in un})
    h = "<h1>AnyDesk on the medical PC</h1>"
    seen = heard(cx)
    if not seen:
        h += "<div class='c w'>The medical PC has not sent its record yet.</div>"
    elif (now() - _p(seen)).total_seconds() > QUIET_MIN * 60:
        h += "<div class='c w'>The medical PC was last heard at %s, %s. Anything after that appears when it is back.</div>" % (hm(seen), esc(day_of(seen)))
    def ask(u):
        k = [v for v in V if v["id"] == u["id"]]
        a = H.get(u["id"], [0, 0])
        return ("<div class='c w'><div class=r><b>%s</b><span class=m>AnyDesk number ending %s</span></div><div class=m>%d visit%s in all, the last on %s at %s%s</div>%s</div>"
                % (esc(tag(u)), esc(u["id"][-4:]), len(k), "" if len(k) == 1 else "s", esc(day_of(k[0]["from"])), hm(k[0]["from"]),
                   "; Amir's work page was in use during %d of them" % a[0] if a[0] else "", name_form(u["id"])))
    fresh = (now().date() - dt.timedelta(days=NAME_DAYS)).isoformat()
    new, old = [u for u in un if u["day"] >= fresh], [u for u in un if u["day"] < fresh]      # un: each computer's newest visit
    if new:
        h += "<h2>Who is this?</h2><p class=m>Name a computer once; every visit of it, old and new, carries the name. You get a message each time someone is let in.</p>" + "".join(ask(u) for u in new)
    mv = [v for v in V if v["day"][:7] == m]
    title = dt.date.fromisoformat(m + "-01").strftime("%B %Y")
    h += "<h2>%s</h2>" % esc(title)
    tot = {}
    for v in mv:
        if v["in"]:
            t = tot.setdefault(tag(v), [0, 0.0])
            t[0] += 1
            t[1] += v["secs"]
    if tot:
        h += "<div class=c>%s</div>" % "".join("<div class=x><span>%s</span><span class=t>%d visit%s%s</span></div>" % (
            esc(k), n, "" if n == 1 else "s", " · %s" % long(s) if s else "") for k, (n, s) in sorted(tot.items(), key=lambda x: -x[1][1]))
    d0 = ""
    for v in mv:
        if v["day"] != d0:
            d0 = v["day"]
            h += "<p class=m style='margin:16px 0 0;font-weight:600'>%s</p>" % esc(day_of(d0))
        h += card(v)
    if not mv:
        h += "<div class=c>No AnyDesk session this month.</div>"
    h += "" if len(months) < 2 else "<h2>Other months</h2><div class=nav>%s</div>" % "".join("<a href='/finance/anydesk?m=%s'>%s</a>" % (x, esc(dt.date.fromisoformat(x + "-01").strftime("%b %Y"))) for x in months if x != m)
    if old:
        h += "<details><summary>Older computers, not named (%d)</summary>%s</details>" % (len(old), "".join(ask(u) for u in old))
    nm = cx.execute("SELECT ad_id, name FROM anydesk_name ORDER BY name, ad_id").fetchall()
    if nm:
        h += "<details><summary>Change a name</summary>%s</details>" % "".join(
            "<div class=c><div class=r><b>%s</b><span class=m>AnyDesk number ending %s</span></div>%s</div>" % (esc(r[1]), esc(r[0][-4:]), name_form(r[0], r[1])) for r in nm)
    return ("<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>AnyDesk log</title>"
            "<style>%s</style></head><body><div class=hd><a href='/portal' aria-label=Back>‹</a><b>Sanjeevni</b></div><main>%s</main></body></html>" % (CSS, h))


@bp.route("/finance/anydesk")
def view():
    u, err = _require("checker", unit="medical")
    if err:
        return err
    return Response(page(_db(), str(request.args.get("m") or "")), mimetype="text/html", headers={"Cache-Control": "no-store"})


@bp.route("/finance/anydesk/name", methods=["POST"])
def set_name():
    u, err = _require("checker", unit="medical")
    if err:
        return err
    cx = _db()
    ensure(cx)
    i, n = str(request.form.get("id") or ""), " ".join(str(request.form.get("name") or request.form.get("other") or "").split())[:40]
    if n and cx.execute("SELECT 1 FROM anydesk_line WHERE ad_id=?", (i,)).fetchone():
        cx.execute("INSERT INTO anydesk_name (ad_id, name, by_user, at) VALUES (?,?,?,?) ON CONFLICT(ad_id) DO UPDATE SET name=excluded.name, "
                   "by_user=excluded.by_user, at=excluded.at", (i, n, (u or {}).get("user") or (u or {}).get("username") or "", now().isoformat(sep=" ")))
        mark_amir(cx)
        cx.commit()
    return redirect("/finance/anydesk", code=303)


@bp.route("/finance/anydesk/api/healthz")
def healthz():
    u, err = _require("checker", unit="medical")
    if err:
        return err
    cx = _db()
    ensure(cx)
    r = cx.execute("SELECT at, version, lines FROM anydesk_seen WHERE pc='MEDICAL'").fetchone()
    told = cx.execute("SELECT at, how FROM anydesk_told WHERE how<>'before' ORDER BY at DESC LIMIT 1").fetchone()
    return jsonify(ok=True, kit=KIT, told=list(told) if told else None, heard=heard(cx) or None, pc=r[1] if r else None, sessions=len(sessions(cx)))


def mount(app, db_getter, require_fn):
    global _db, _require
    _db, _require = db_getter, require_fn
    app.register_blueprint(bp)


if __name__ == "__main__" and sys.argv[1:] == ["setup"]:
    c = sqlite3.connect(os.environ.get("FINANCE_DB") or os.path.join(HERE, "finance.db"), timeout=60)
    print("setup: %d earlier visits not announced . %d computer named Ram Singh (Marg)" % setup(c))
