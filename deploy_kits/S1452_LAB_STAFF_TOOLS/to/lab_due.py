#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_due.py -- S1387_LAB_DUE_LINE (NK Pathology, session 709, 15-Dec-2026). His word 18:55 and the parent's
parent_S716_nk_due_source: the NK lab's one line on his Command console.

  read() -> {ok, sources: [{key: 'lab', ok, n, note, error}], items: [...]}
  ONE item, only when today's Labmate changes still wait for an OK (lab_activity's red lines of TODAY with no mark from
  him or Dr Bhawna): "Labmate changes to check today -- N", url /finance/lab/activity. A count only -- no patient name or
  number. Earlier days are never counted here (they wait on the page, which goes back about three months). Saran
  Hospital is not on the console (his word).
  + S1452 (18-Dec-2026): a second item only while a home collection outside the area waits for a yes: "Home collection to confirm -- N".
  lab.db opened read-only (mode=ro); nothing written; no Flask context; never raises -- a fault is the source ok:false
  with its error, and no item. The answer is kept in memory until the log, the marks or the day change.
  python3 lab_due.py   -> the answer as JSON (counts only)
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

KIT = "S1387_LAB_DUE_LINE"
URL = "/finance/lab/activity"
_kept = {"sig": None, "ans": None}


def _source(ok, n, note, error=None):
    return {"key": "lab", "ok": ok, "n": n, "note": note, "error": error}


def _item(n):
    return {"source": "lab", "ref": "activity", "kind": "lab", "what": "Labmate changes to check today — %d" % n,
            "group": "NK Pathology", "due": "", "days": None, "state": "amber", "who": ["manoj"], "staff": False,
            "since": "", "url": URL, "note": ""}


def _homes(c):
    """S1452: the home collections outside the area that wait for his or Dr Bhawna's word -> one line more. A count only."""
    try:
        import lab_home_rule as H                                          # noqa: PLC0415
        n = len(H.waiting(c))
    except Exception:                                                      # noqa: BLE001
        return []
    return [dict(_item(n), ref="home", what="Home collection to confirm — %d" % n, url=H.ASK)] if n else []


def read():
    t0 = time.time()
    try:
        import lab_activity as A                                           # noqa: PLC0415
        J = A.J
        c = A.ro()
        try:
            today = J.today()
            has = J.has(c, "lm_activity")
            sig = (today,
                   c.execute("SELECT COUNT(*), MAX(id) FROM lm_activity").fetchone() if has else None,
                   c.execute("SELECT COUNT(*), MAX(at) FROM lab_act_mark").fetchone() if J.has(c, "lab_act_mark")
                   else None)
            homes = _homes(c)
            sig += (len(homes) and homes[0]["what"],)
            if _kept["sig"] == sig and _kept["ans"] is not None:
                return _kept["ans"]
            keys = A.today_open(c, today) if has else []
        finally:
            c.close()
        n = len(keys)
        ans = {"ok": True, "sources": [_source(True, n, "Labmate changes of today waiting for an OK (%.2f s)" % (
            time.time() - t0))], "items": ([_item(n)] if n else []) + homes}
        _kept.update(sig=sig, ans=ans)
        return ans
    except Exception as ex:                                                # noqa: BLE001
        return {"ok": False, "sources": [_source(False, 0, "", "%s: %s" % (type(ex).__name__, str(ex)[:160]))],
                "items": []}


if __name__ == "__main__":
    print(json.dumps(read(), ensure_ascii=False, indent=1))
