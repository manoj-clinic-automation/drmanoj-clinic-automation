#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_fast.py -- S1351_LAB_FAST_BACK (NK Pathology, session 708, 15-Dec-2026). The old-balances page's cold first load
(about 4-5 s for each finance worker after every restart): S1341 keeps each past day's list in one worker's memory only.
Now each day's list is also kept on disk (/root/labdata/cache/bk/<day>.pkl, root only), shared by every worker and kept
across restarts. A day's list is rebuilt only when something of that day changes (S1341's own signature: its bills,
Labmate's prints, its samples, matches, events) or after 6 hours; the page's answer is unchanged. Any fault: S1341's
behaviour exactly. Writes only its own cache files. Labmate is never written."""
import os
import pickle
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402

KIT = "S1351_LAB_FAST_BACK"
TTL = 6 * 3600


def cache_dir():
    return os.environ.get("LAB_BK_CACHE", os.path.join(J.LAB_HOME, "cache", "bk"))


def _path(day):
    return os.path.join(cache_dir(), "%s.pkl" % day)


def load(day):
    try:
        with open(_path(day), "rb") as fh:
            sig, at, its = pickle.load(fh)
        return sig, at, its
    except Exception:                                                      # noqa: BLE001
        return None


def save(day, sig, at, its):
    try:
        d = cache_dir()
        os.makedirs(d, mode=0o700, exist_ok=True)
        tmp = _path(day) + ".%d.tmp" % os.getpid()
        with open(tmp, "wb") as fh:
            pickle.dump((sig, at, its), fh, protocol=pickle.HIGHEST_PROTOCOL)
        os.chmod(tmp, 0o600)
        os.replace(tmp, _path(day))
    except Exception:                                                      # noqa: BLE001
        pass


def _wrap(fn):
    def bk_day_items(c, day):
        try:
            sig = J.bk_day_sig(c, day)
            now = time.time()
            hit = J._BK_DAYS.get(day)
            if hit and hit[0] == sig and now - hit[1] < TTL:
                return hit[2]
            disk = load(day)
            if disk and disk[0] == sig and now - disk[1] < TTL:
                J._BK_DAYS[day] = (sig, disk[1], disk[2])
                return disk[2]
            its = J.items(c, day)
            sig2, at = J.bk_day_sig(c, day), time.time()          # read again: items() may have written lab_match
            J._BK_DAYS[day] = (sig2, at, its)
            save(day, sig2, at, its)
            return its
        except Exception:                                                  # noqa: BLE001 -- S1341 exactly
            return fn(c, day)
    bk_day_items._s1351 = True
    return bk_day_items


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time."""
    if not getattr(J.bk_day_items, "_s1351", False):
        J.bk_day_items = _wrap(J.bk_day_items)
    return bp
