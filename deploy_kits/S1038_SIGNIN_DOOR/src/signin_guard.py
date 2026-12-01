#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""signin_guard.py -- kit S1038_SIGNIN_DOOR (the parent, S587, 01-Dec-2026; AF-43 of the weekly audit 23-Nov).

The clinic's sign-in doors (the portal's /portal/login; the staff register's /register/login) count wrong passwords here and
pause a door that is being guessed. Standard library only; one small SQLite file beside the user store.

  record(user, ip, outcome, door)   outcome 'ok' | 'fail' | 'blocked' (a try refused during a pause; never counted as a fail) |
                                    'norole' (the right password, but no place in that app; never counted)
  wait_minutes(user, ip)            0, or the whole minutes left of a pause:
      - the same name from the same address: PAIR_MAX wrong passwords in WINDOW s (since its last success) -> paused LOCK s
        after the last wrong one;
      - one address, any names: IP_MAX wrong passwords in WINDOW s -> paused;
      - one real name, any addresses: USER_MAX wrong passwords in USER_WINDOW s -> paused.
      An address this name has signed in from (last KEEP_DAYS days) is held only to the first rule -- so nobody on the internet
      can keep a person, or the clinic's shared address, out by guessing.
  summary(hours)                    counts for the daily health mail: wrong tries, refused tries, pauses, the most-tried name.
  client_ip(request)                the LAST X-Forwarded-For entry (the one the proxy itself adds), else X-Real-IP, else the socket.

A name is kept only when it is a real login in the user store; anything else is kept as '(unknown)' -- so a password typed into
the name box is never written down. Rows older than KEEP_DAYS are pruned. Every function FAILS OPEN (a broken guard never stops
anybody signing in) and says so on stderr (the service's journal). No patient data. No secret is ever written."""
import json
import math
import os
import sqlite3
import sys
import time

VERSION = "S1038 1"
DB = os.environ.get("SIGNIN_LOG_DB", "/root/portal/signin_log.db")
WINDOW = 15 * 60
LOCK = 15 * 60
PAIR_MAX = 5
IP_MAX = 20
USER_MAX = 20
USER_WINDOW = 60 * 60
KEEP_DAYS = 30
UNKNOWN = "(unknown)"


def _users_file():
    return os.environ.get("CLINIC_USERS_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "clinic_users.json"))


def _warn(msg):
    try:
        sys.stderr.write("signin_guard S1038: %s\n" % msg)
    except Exception:                                    # noqa: BLE001
        pass


def _name(user):
    """The store's own name when it is a real login, else '(unknown)'."""
    n = (user or "").strip().lower()
    if not n:
        return UNKNOWN
    try:
        with open(_users_file(), "r", encoding="utf-8") as f:
            users = (json.load(f) or {}).get("users") or {}
        return n if n in users else UNKNOWN
    except Exception:                                    # noqa: BLE001
        return UNKNOWN


def client_ip(req):
    try:
        xff = [p.strip() for p in (req.headers.get("X-Forwarded-For") or "").split(",") if p.strip()]
        if xff:
            return xff[-1][:64]
        return ((req.headers.get("X-Real-IP") or "").strip() or (req.remote_addr or ""))[:64]
    except Exception:                                    # noqa: BLE001
        return ""


def _con(path=None):
    con = sqlite3.connect(path or DB, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS signin_try (id INTEGER PRIMARY KEY, at INTEGER NOT NULL, name TEXT NOT NULL, "
                "ip TEXT NOT NULL, outcome TEXT NOT NULL, door TEXT NOT NULL)")
    con.execute("CREATE INDEX IF NOT EXISTS signin_try_at ON signin_try(at)")
    try:
        os.chmod(path or DB, 0o600)
    except OSError:
        pass
    return con


def record(user, ip, outcome, door="portal", now=None, path=None):
    try:
        now = int(now if now is not None else time.time())
        con = _con(path)
        try:
            con.execute("INSERT INTO signin_try(at, name, ip, outcome, door) VALUES (?,?,?,?,?)",
                        (now, _name(user), (ip or "")[:64], outcome if outcome in ("ok", "fail", "blocked", "norole") else "fail",
                         (door or "")[:20]))
            con.execute("DELETE FROM signin_try WHERE at < ?", (now - KEEP_DAYS * 86400,))
            con.commit()
        finally:
            con.close()
    except Exception as ex:                              # noqa: BLE001
        _warn("record failed: %s" % ex)


def _left(last, now):
    return max(0, int(math.ceil((last + LOCK - now) / 60.0)))


def wait_minutes(user, ip, now=None, path=None):
    """0 = the door is open for this name and address; else the whole minutes left of a pause."""
    try:
        now = int(now if now is not None else time.time())
        name, ip = _name(user), (ip or "")[:64]
        con = _con(path)
        try:
            waits = [0]
            last_ok = con.execute("SELECT MAX(at) FROM signin_try WHERE name=? AND ip=? AND outcome='ok'", (name, ip)).fetchone()[0] or 0
            n, last = con.execute("SELECT COUNT(*), MAX(at) FROM signin_try WHERE name=? AND ip=? AND outcome='fail' AND at>? AND at>?",
                                  (name, ip, now - WINDOW, last_ok)).fetchone()
            if n >= PAIR_MAX:
                waits.append(_left(last, now))
            known = name != UNKNOWN and ip and con.execute(
                "SELECT 1 FROM signin_try WHERE name=? AND ip=? AND outcome='ok' AND at>? LIMIT 1",
                (name, ip, now - KEEP_DAYS * 86400)).fetchone() is not None
            if known:                                    # cold review: a name's own known address is never shut out by
                return max(waits)                        # others' guessing (the name cap, the address cap) -- only its own five
            n, last = con.execute("SELECT COUNT(*), MAX(at) FROM signin_try WHERE ip=? AND outcome='fail' AND at>?",
                                  (ip, now - WINDOW)).fetchone()
            if ip and n >= IP_MAX:
                waits.append(_left(last, now))
            if name != UNKNOWN:
                n, last = con.execute("SELECT COUNT(*), MAX(at) FROM signin_try WHERE name=? AND outcome='fail' AND at>?",
                                      (name, now - USER_WINDOW)).fetchone()
                if n >= USER_MAX:
                    waits.append(_left(last, now))
            return max(waits)
        finally:
            con.close()
    except Exception as ex:                              # noqa: BLE001
        _warn("wait_minutes failed (door left open): %s" % ex)
        return 0


def summary(hours=24, now=None, path=None):
    """{'fail', 'blocked', 'paused', 'top', 'top_n', 'ok'} for the last `hours`; None when there is no record file;
    raises when the file cannot be read (the health mail says so)."""
    p = path or DB
    if not os.path.exists(p):
        return None
    now = int(now if now is not None else time.time())
    con = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
    try:
        since = now - int(hours) * 3600
        c = dict(con.execute("SELECT outcome, COUNT(*) FROM signin_try WHERE at>? GROUP BY outcome", (since,)).fetchall())
        top = con.execute("SELECT name, COUNT(*) FROM signin_try WHERE at>? AND outcome='fail' GROUP BY name "
                          "ORDER BY 2 DESC, 1 LIMIT 1", (since,)).fetchone()
        paused = con.execute("SELECT COUNT(DISTINCT name || '|' || ip) FROM signin_try WHERE at>? AND outcome='blocked'",
                             (since,)).fetchone()[0]
        return {"ok": int(c.get("ok", 0)), "fail": int(c.get("fail", 0)), "blocked": int(c.get("blocked", 0)),
                "paused": int(paused or 0), "top": top[0] if top else "", "top_n": int(top[1]) if top else 0}
    finally:
        con.close()


def message(minutes):
    return "Too many wrong tries. Please wait %d minute%s and try again." % (minutes, "" if minutes == 1 else "s")
