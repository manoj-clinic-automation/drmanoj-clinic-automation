#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""console_tile.py -- S1509_HOME_TILE + S1511_CONSOLE_BOARD (the parent, S743, 20-Dec-2026; his 'final' 11:32 on the mock-ups QEcJBpk9LrawxivhJ6Dfp3). What the
Command console tile on his portal home, and the top of the console itself, show beside the money of the day: who is in, the counts, the lab's day.

  GET /finance/console/api/live    {ok, at, punches: [[name, in, out, remote]], clinic: {day, patients, xrays, procs}, physio: {day, sessions},
                                      sanj: {day, bills}, lab: {day, money, patients, n_lab, n_dth, bal}, lab_due}   (the Ayushman sugar tests are in none)

  punches   owner_console.read_attendance (the attendance system's own engine). ONLY those who have punched today: name, first punch; the last punch beside it
            once the person has punched out (an even number of punches, half an hour or more apart). Working from home (escalate.amir_remote) = remote.
  clinic    owner_console's own 'patients seen' of the clinic day the console shows . sanj = the bills of the Sanjeevni day it shows (credit notes apart)
  lab       NK Pathology's own day statement of yesterday (lab_journey_web.statement_data, as mounted in this app): cash + UPI received and the patients on it.
            One sum, theirs; bal = what is still due on that day's bills; lab.db is opened read-only. lab_due = the lab's lines in the console's Due soon. No file of NK's is changed.
Behind the console's own gate (his login alone). Each part on its own: one that cannot be read is null, and the tile shows a dash. First names of staff only;
no patient. Punches and counts are kept 60 seconds, the lab's day five minutes. Nothing is written."""
import datetime as dt
import sqlite3
import sys
import threading
import time

KIT = "S1509_HOME_TILE"
KEEP_S, LAB_KEEP_S = 60, 300
_kept = {}
_lock = threading.Lock()


def _keep(key, secs, fn):
    """fn()'s answer, kept; a fault is null for this one reading and is asked again the next time."""
    at, sig, v = _kept.get(key, (0.0, None, None))
    now_sig = dt.date.today().isoformat()
    if v is not None and sig == now_sig and time.time() - at < secs:
        return v
    try:
        v = fn()
    except Exception as ex:                                          # noqa: BLE001
        print("%s %s: %s %s" % (KIT, key[0] if isinstance(key, tuple) else key, type(ex).__name__, str(ex)[:120]), file=sys.stderr)
        return None
    _kept[key] = (time.time(), now_sig, v)
    return v


def names(people, first):
    """First names; two people with the same one get the next letter too."""
    fs = [first(p) for p in people]
    out = []
    for p, f in zip(people, fs):
        rest = str(p or "").strip().split()[1:]
        out.append("%s %s" % (f, rest[0][0].upper()) if fs.count(f) > 1 and rest else f)
    return out


def punches(OC, con, now):
    day = OC.read_attendance(now)["day"]
    here = sorted(day.get("present") or [], key=lambda r: r["first"])
    out = []
    for r, n in zip(here, names([r["name"] for r in here], OC.s1272_first)):
        left = r["n"] >= 2 and not r.get("likely_in") and (r["last"] - r["first"]).total_seconds() >= 1800
        out.append([n, r["first"].strftime("%H:%M"), r["last"].strftime("%H:%M") if left else "", 0])
    try:
        import escalate                                              # noqa: PLC0415
        at = escalate.amir_remote(con, now.date().isoformat())
    except Exception:                                                # noqa: BLE001
        at = None
    if at is not None and not any(x[0].lower().split(" ")[0] == "amir" for x in out):
        out.append(["Amir", at.strftime("%H:%M"), "", 1])
        out.sort(key=lambda x: x[1])
    return out


def clinic(OC, con, day):
    n = int(con.execute(OC.S1272_VISITS, (day,)).fetchone()[0] or 0)
    r = con.execute("SELECT xray_count, proc_count FROM clinic_day_revenue WHERE business_date=?", (day,)).fetchone()
    return {"day": day, "patients": n if n else None,                # none = Docterz's report is not in yet: a dash, never 0
            "xrays": int(r[0] or 0) if r else None, "procs": int(r[1] or 0) if r else None}


def physio(con, day):
    return {"day": day, "sessions": int(con.execute("SELECT COUNT(*) FROM physio_session WHERE day=? AND COALESCE(voided_at,'')=''", (day,)).fetchone()[0] or 0)}


def sanj(con, day):
    n = int(con.execute("SELECT COUNT(*) FROM sale_bill WHERE unit='medical' AND business_date=? AND COALESCE(is_credit_note,0)=0", (day,)).fetchone()[0] or 0)
    return {"day": day, "bills": n if n else None}


def lab():
    W = sys.modules.get("lab_journey_web")                           # as NK's doors mounted it: its later layers are in it
    if W is None:
        raise RuntimeError("the lab's pages are not mounted here")
    c = sqlite3.connect("file:%s?mode=ro" % W.J.LAB_DB, uri=True, timeout=5)
    try:
        y = (dt.date.fromisoformat(W.J.today()) - dt.timedelta(days=1)).isoformat()
        S = W.statement_data(c, y)
    finally:
        c.close()
    return {"day": y, "money": int(round(S["cash"] + S["upi"])), "patients": len(S["rows"]),
            "n_lab": sum(1 for x in S["rows"] if not x["tag"]), "n_dth": sum(1 for x in S["rows"] if x["tag"]),   # S1516: NK's own tag: DTH OPD / IPD, TPA, Ayushman
            "bal": int(round(sum(x["bal"] for x in S["rows"])))}


def lab_due(snap):
    """How many lines of the console's Due soon are the lab's own (they stand in 'For you' now, under NK Pathology)."""
    ls = (((snap.get("sections") or {}).get("due") or {}).get("lines")) or []
    return sum(1 for x in ls if str(x.get("href") or "").startswith("/finance/lab/"))


def live(OC, con, days, now=None):
    now = now or dt.datetime.now()
    yday = (now.date() - dt.timedelta(days=1)).isoformat()
    cd, sd = days.get("clinic_day") or yday, days.get("sanj_day") or yday
    return {"ok": True, "kit": KIT, "at": now.strftime("%H:%M"), "yday": yday,
            "punches": _keep("punches", KEEP_S, lambda: punches(OC, con, now)),
            "clinic": _keep(("clinic", cd), KEEP_S, lambda: clinic(OC, con, cd)),
            "physio": _keep(("physio", cd), KEEP_S, lambda: physio(con, cd)),
            "sanj": _keep(("sanj", sd), KEEP_S, lambda: sanj(con, sd)),
            "lab": _keep("lab", LAB_KEEP_S, lab), "lab_due": lab_due(days)}


def init(app, gate, db, read_snapshot, OC):
    """Called from owner_console.init: its gate, its database door, its snapshot reader and the module itself."""
    from flask import jsonify                                        # noqa: PLC0415

    def s1509_live():
        _u, err = gate()
        if err:
            return err
        snap, _age = read_snapshot()
        with _lock:
            r = jsonify(live(OC, db(), snap or {}))
        r.headers["Cache-Control"] = "no-store"
        return r
    app.add_url_rule("/finance/console/api/live", "s1509_live", s1509_live)
