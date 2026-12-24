#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_masters_now.py -- S1574_LABMATE_READ_NOW (NK Pathology, session 761, 23-Dec-2026). NK PATHOLOGY'S FILE.

His 21:07: "add a button on this page to refresh list from server". Reads Labmate's masters NOW, through lab_masters.load() (S1201, not changed), from
the newest lab PC copy that HOLDS lab.mdb. Since S1420 the lab PC also sends small change files (DELTA.json) under the same labpc_*.zip name; when one of
them was the newest file, lab_masters.py's own 'load' found no lab.mdb and read nothing that round (seen 23-Dec). Used by the button on the For Labmate
page (lab_labmate.py) and by the cron line '# S1201_LAB_MASTERS' (every 2 hours from S1574).

  /root/labdata/rvenv/bin/python3 -B lab_masters_now.py [--by <login>]
Writes /root/labdata/masters/now.json: {state: running | done | failed, started, finished, by, copy, asof, why}. Counts only, never a value.
One at a time: lab_masters.py's own lock (.masters.lock). Its switch /root/labdata/_off/MASTERS_OFF is obeyed."""
import datetime as dt
import fcntl
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_masters as M                                                    # noqa: E402

KIT = "S1587_LAB_CODES"                                                   # on S1574_LABMATE_READ_NOW
STATUS = os.path.join(M.LAB_HOME, "masters", "now.json")
LOOK_BACK = 400                                                            # copies looked into at most, newest first


def now():
    return dt.datetime.now(M.IST).strftime("%Y-%m-%d %H:%M:%S")


def newest_full(folder=None):
    """The newest labpc_YYYYMMDD_HHMM.zip that holds lab.mdb, or None."""
    folder = folder or M.INCOMING
    try:
        names = os.listdir(folder)
    except OSError:
        return None
    xs = sorted(((m.group(1) + m.group(2), n) for n in names for m in [M.NAME_RE.match(n)] if m), reverse=True)
    for _k, n in xs[:LOOK_BACK]:
        p = os.path.join(folder, n)
        try:
            with zipfile.ZipFile(p) as z:
                if any(os.path.basename(x).lower() == "lab.mdb" for x in z.namelist()):
                    return p
        except (OSError, zipfile.BadZipFile):
            continue
    return None


def put(**kw):
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    t = STATUS + ".tmp"
    with open(t, "w", encoding="utf-8") as fh:
        json.dump(kw, fh)
    os.replace(t, STATUS)


def codes_after(db=None):
    """S1587: Labmate's codes made into tables (lab_codes.py) from what was just read; a failure here never fails the read itself"""
    try:
        import lab_codes as C                                              # noqa: PLC0415
        r = C.build(db=db or M.DB)
    except Exception as ex:                                                # noqa: BLE001
        return {"ok": False, "why": type(ex).__name__}
    return r if r.get("ok") else {"ok": False, "why": str(r.get("why") or "")[:160]}


def run(by="", reader=None, folder=None, db=None):
    """-> (exit code, the line to print)"""
    t0 = now()
    if os.path.exists(M.OFF):
        put(state="failed", started=t0, finished=now(), by=by, why="switched off (%s)" % M.OFF)
        return 0, "%s lab_masters_now: OFF (%s)" % (now(), M.OFF)
    lk = open(M.LOCKF, "a")
    try:
        fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lk.close()
        return 0, "%s lab_masters_now: another load is running" % now()
    try:
        put(state="running", started=t0, by=by)
        p = newest_full(folder)
        if not p:
            put(state="failed", started=t0, finished=now(), by=by, why="no lab PC copy holding lab.mdb")
            return 1, "%s lab_masters_now: NOT loaded -- no lab PC copy holding lab.mdb" % now()
        try:
            r = M.load(copy=p, db=db, reader=reader)
        except Exception as ex:                                            # noqa: BLE001
            put(state="failed", started=t0, finished=now(), by=by, copy=os.path.basename(p), why=type(ex).__name__)
            return 1, "%s lab_masters_now: NOT loaded -- %s from %s" % (now(), type(ex).__name__, os.path.basename(p))
        if not r.get("ok"):
            put(state="failed", started=t0, finished=now(), by=by, copy=os.path.basename(p), why=str(r.get("why") or "")[:160])
            return 1, "%s lab_masters_now: NOT loaded -- %s" % (now(), r.get("why"))
        cb = codes_after(db)                                               # S1587
        put(state="done", started=t0, finished=now(), by=by, copy=r["copy"], asof=r["asof"], tables=len(r["tables"]), codes=cb.get("codes"), dups=cb.get("dups"),
            codes_why=cb.get("why") or "")
        return 0, "%s lab_masters_now: %s (as of %s): %s%s%s" % (now(), r["copy"], r["asof"], " . ".join("%s %d" % (t, v["rows"]) for t, v in sorted(r["tables"].items())),
                                                               ("; refused " + ", ".join(sorted(r["refused"]))) if r["refused"] else "",
                                                               ("; codes %d, same test twice %d" % (cb["codes"], cb["dups"])) if cb.get("ok") else "; codes NOT made (%s)" % cb.get("why"))
    finally:
        lk.close()


if __name__ == "__main__":
    a = sys.argv[1:]
    code, line = run(by=a[a.index("--by") + 1][:20] if "--by" in a and a.index("--by") + 1 < len(a) else "cron")
    print(line)
    sys.exit(code)
