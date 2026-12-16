#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_staff_fast.py -- S1368_LAB_STAFF_FAST (NK Pathology, session 709, 15-Dec-2026). His "start" 16:37 on the parent's
message parent_S710_nk_slow_staff_home: /finance/lab/api/staff_home took ~10.8 s, so the lab card on the lab staff's
homes (Sukhveer, Ranjit; Sandeep, Surendra, Vikky next) stayed empty at load.

Why it was slow: lab_bhawna.staff_data built Dr Bhawna's WHOLE home (home_data: the balance ledger, money, criticals,
SRL, pre-signed sheets, her alerts) to use four of its keys, and counted the morning list (lab_staff.items) on every call.
Now:
  * staff_data reads a LEAN core -- today's samples and the carried ones (the same J.items / carried_items / _row and the
    same order as home_data), nothing else -- and the morning list's count;
  * that core is kept ready on disk, /root/labdata/cache/staff/core.json (folder 700, file 600), by a cron every 2 minutes (07:00-22:59)
    (python3 lab_staff_fast.py build, # S1368_LAB_STAFF_FAST) and by the door itself when the copy is older than
    FRESH seconds or of another day; the door then answers in milliseconds;
  * the off-time box (Sukhveer's DTH rows) is still read live on every call -- it is small and changes by the minute.
The answer's shape and keys are exactly staff_data's (S1338): ok, kit, asof, day, login, counts, carried, urgent, pending,
pending_more, desk_url, subah{n, url}, offtime{on, rows}. Any fault in the fast road -> the S1338 road exactly.
Switch: /root/labdata/_off/STAFF_FAST_OFF (the door goes back to S1338; the cron does nothing).
Writes ONLY its cache file. Labmate's tables are only read (J.items keeps lab_match as it always does).
"""
import datetime as dt
import json
import os
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402

KIT = "S1368_LAB_STAFF_FAST"
KIT_S1376 = "S1376_LAB_STAFF_PUSH"     # + counts.to_ok / to_ok_url: printed reports waiting for the lab's OK tap
TO_OK_URL = "/finance/lab/pending"
FRESH = int(os.environ.get("LAB_STAFF_FRESH", "240"))          # seconds; the cron rebuilds every 2 minutes, 07-22
CACHE_DIR = os.path.join(J.LAB_HOME, "cache", "staff")
CACHE = os.path.join(CACHE_DIR, "core.json")
OFF = os.path.join(J.LAB_HOME, "_off", "STAFF_FAST_OFF")
STATS = {"hit": 0, "miss": 0, "fallback": 0}


def _lb():
    import lab_bhawna as LB                                                # noqa: PLC0415
    return LB


def core(c):
    """Today's samples and the carried ones, exactly as home_data (S1330) lists them -- and nothing else."""
    LB = _lb()
    t = J.today()
    its = [d for d in J.items(c, t) if d["sid"] or d["bill"]]
    old = LB.carried_items(c, t)
    pend = old + [d for d in its if LB._open(d)]
    urg = [d for d in pend if d["urgent"]]
    rest = [d for d in pend if not d["urgent"]]
    far = dt.datetime.max.replace(tzinfo=J.IST)

    def key(d):
        old_ = (d["day"] or t) < t
        waiting = LB.is_variable(d) or (LB.is_long(d) and not d["late_min"])
        grp = 2 if waiting else (0 if old_ else 1)
        return (grp, 0 if d["late_min"] else 1, (d["received"] or far) if old_ else (d["due"] or far))
    urg.sort(key=key)
    rest.sort(key=key)
    return {"asof": J.now().strftime("%Y-%m-%d %H:%M"), "day": t,
            "counts": {"samples": len(its), "reported": len([d for d in its if d["printed"]]), "pending": len(pend),
                       "urgent": len(urg), "carried": len(old), "to_ok": to_ok(c, its)},
            "urgent": [LB._row(c, d, t) for d in urg], "pending_all": [LB._row(c, d, t) for d in rest]}


def to_ok(c, today_items=None):
    """S1376: reports PRINTED but still waiting for the lab's OK tap -- the lab pending page's own rule (yesterday and
    today from lab.journey.since; not lab_ok, not handed over, not over) -- so the home and that page agree."""
    t = J.today()
    y = (dt.date.fromisoformat(t) - dt.timedelta(days=1)).isoformat()
    since = _lb().LS.setting("lab.journey.since", "") or y
    its = list(today_items) if today_items is not None else J.items(c, t)
    if y >= since:
        its = J.items(c, y) + its
    return len([d for d in its if d["printed"] and not d["lab_ok"] and not d["handed"] and not d["over"]])


def _write(data):
    os.makedirs(CACHE_DIR, exist_ok=True)
    try:
        os.chmod(CACHE_DIR, 0o700)
    except OSError:
        pass
    tmp = "%s.%d.tmp" % (CACHE, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, default=str)
    os.chmod(tmp, 0o600)
    os.replace(tmp, CACHE)


def build(c=None):
    """The core + the morning list's count, written to the cache. Returns the data."""
    LB = _lb()
    own = c is None
    if own:
        c = J.con()
    try:
        d = core(c)
    finally:
        if own:
            c.close()
    d["subah_n"] = LB._subah_n()
    d["built"] = time.time()
    d["kit"] = KIT
    _write(d)
    return d


def cached():
    """The cache when it is today's and fresh, else None."""
    try:
        with open(CACHE, "r", encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or d.get("day") != J.today() or time.time() - float(d.get("built") or 0) > FRESH:
        return None
    return d


def _offtime_on(login):
    LB = _lb()
    return login in ("sukhveer",) or (login or "") in [x.strip() for x in str(
        LB.LS.setting("lab.offtime.logins", "sukhveer") or "sukhveer").split(",")]


def assemble(base, c, login):
    LB = _lb()
    allp = base.get("pending_all") or []
    urg = base.get("urgent") or []
    carried = [r for r in urg + allp if r.get("carried")]
    urg_now = [r for r in urg if not r.get("carried")]
    pend = [r for r in allp if not r.get("carried")]
    off = _offtime_on(login)
    return {"ok": True, "kit": LB.KIT_S1338, "asof": base.get("asof"), "day": base.get("day"), "login": login,
            "counts": {k: (base.get("counts") or {}).get(k, 0) for k in ("samples", "reported", "pending", "urgent",
                                                                            "carried", "to_ok")},
            "carried": carried, "urgent": urg_now, "pending": pend[:2], "pending_more": max(0, len(pend) - 2),
            "critical": LB.CR.open_list(c, staff=True), "desk_url": LB.W.LAB, "to_ok_url": TO_OK_URL, "subah": {"n": base.get("subah_n"), "url": "/finance/lab/subah"},
            "offtime": {"on": bool(off), "rows": LB.offtime_rows(c) if off else []}}


_S1338 = {"fn": None}


def staff_data(c, login):
    """S1338's staff_data, fast: the cached core, else built now (and kept); any fault -> S1338's own."""
    if os.path.exists(OFF) or _S1338["fn"] is None:
        return _S1338["fn"](c, login)
    try:
        base = cached()
        if base is None:
            STATS["miss"] += 1
            base = build(c)
        else:
            STATS["hit"] += 1
        return assemble(base, c, login)
    except Exception as ex:                                                # noqa: BLE001
        STATS["fallback"] += 1
        print("lab_staff_fast: fell back to S1338 (%s)" % type(ex).__name__, file=sys.stderr)
        return _S1338["fn"](c, login)


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time, after lab_bhawna (S1338) and lab_alerts (S1348) have attached."""
    LB = _lb()
    if LB.LS._fin_db is None and fin_db_getter is not None:
        LB.LS._fin_db = fin_db_getter
    if not getattr(LB.staff_data, "_s1368", False):
        _S1338["fn"] = LB.staff_data
        LB.staff_data = staff_data
        LB.staff_data._s1368 = True
    return bp


def _fin_ro():
    p = J.FIN_DB
    return sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10, check_same_thread=False)


def main(argv):
    if len(argv) > 1 and argv[1] == "build":
        if os.path.exists(OFF):
            return 0
        import lab_door                                                    # noqa: F401,PLC0415 -- every module's wraps, as in the service
        LB = _lb()
        f = _fin_ro()                       # lab_door's mounts left a getter that answers None outside the service
        LB.LS._fin_db = lambda: f
        t0 = time.time()
        d = build()
        took = time.time() - t0
        if took > 20 or (len(argv) > 2 and argv[2] == "-v"):
            print("%s staff core built in %.1f s: %s" % (J.stamp(), took, json.dumps(d["counts"], sort_keys=True)))
        return 0
    print("usage: lab_staff_fast.py build [-v]   (counts only)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
