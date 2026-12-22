#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""msg_look.py -- S1554: the messages on COPIES of the live lab.db and finance.db (SQLite's backup; the live files are never written, nothing is sent).
Prints counts only -- no patient, no number.   python3 -B msg_look.py <new files> <the live lab_*.py> <lab dir> <live finance.db> <scratch>  -> 'LOOK ok; ...' last."""
import datetime as dt
import os
import re
import sqlite3
import sys
import time

NEW, LIVE, LAB, FDB, SCR = [os.path.abspath(x) for x in sys.argv[1:6]]
os.makedirs(SCR, exist_ok=True)
try:
    for a, b in ((os.path.join(LAB, "lab.db"), "lab.db"), (FDB, "finance.db")):
        s = sqlite3.connect("file:%s?mode=ro" % a, uri=True, timeout=30)
        d = sqlite3.connect(os.path.join(SCR, b))
        s.backup(d); d.close(); s.close()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD the copy: %s" % type(ex).__name__); sys.exit(1)
os.environ.update(LAB_HOME=SCR, LAB_DB=os.path.join(SCR, "lab.db"), LAB_DTH_DB=os.path.join(SCR, "none.db"), FIN_DB=os.path.join(SCR, "finance.db"), LAB_PUSH_STUB=os.path.join(SCR, "push.jsonl"), LAB_KEYS=os.path.join(SCR, "none"))
sys.path[:0] = [NEW, LIVE, os.path.dirname(FDB)]
WHO = {"u": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["u"]} if WHO["u"] else {}
sys.modules["finance_app"] = fa
try:
    from flask import Flask
    f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
    import lab_door
    import lab_journey as J
    import lab_msg as M
    import lab_msg_watch as V
    assert os.path.dirname(os.path.abspath(M.__file__)) == NEW and lab_door.S1554_FAILED is None, "lab_msg is not mounted"
    app = Flask("look")
    lab_door.init(app, lambda: f)
    cl = app.test_client()
    n0 = J.now()
    noon = n0.replace(hour=20, minute=0, second=0, microsecond=0)
    noon = noon if noon <= n0 else noon - dt.timedelta(days=1)             # the last evening at 8: a whole day behind it
    J.now = lambda: noon
    import lab_staff as LS
    LS.now = lambda: noon
    for k, v in ((V.ON, "1"), (V.SINCE, J.stamp(noon - dt.timedelta(hours=36))), (M.K_ME, "9" * 10)):
        M.put(k, v)
    c = J.con()
    V.ensure(c)
    M.KEEP["got"] = 24 * 60
    t0 = time.time(); M.scan(c, True); t1 = time.time() - t0
    t0 = time.time(); M.scan(c, True); t2 = time.time() - t0
    q = c.execute("SELECT kind, text, mobile FROM lab_msgq").fetchall()
    by = dict((k, sum(1 for x in q if x[0] == k)) for k in ("got", "ready", "result"))
    bad = sum(1 for k, t, _m in q if k != "result" and (re.search(r"\d{5,}", t) or "Lab No" in t or "{" in t or "None" in t))
    bad += sum(1 for k, t, _m in q if k == "result" and ("None" in t or len(t) > 3500))
    day = [d for d in J.items(c, noon.date().isoformat()) if V.counter(d)]
    ask, miss = len(V.not_said(c, noon)), len(M.missing(c))
    pages = []
    for u, p in (("manoj", V.OWN), ("manoj", M.LINES), ("shivani", V.PAGE), ("shivani", M.W.R)):
        WHO["u"] = u
        t0 = time.time(); r = cl.get(p)
        pages.append((r.status_code, round(time.time() - t0, 1)))
        h = r.get_data(as_text=True)
        if p in (V.OWN, V.PAGE) and re.search(r"(?<!\d)[6-9]\d{9}(?!\d)", h):
            raise ValueError("a full number is on %s" % p)
        if p == M.LINES and "not in your list now" in h:
            raise ValueError("a package of the lines is not in the list")
        if p == M.W.R and h.count("id='mob'") != 1:
            raise ValueError("the box is %d times in reception's form" % h.count("id='mob'"))
    c.close()
except Exception as ex:                                                    # noqa: BLE001
    print("LOOK BAD %s: %s" % (type(ex).__name__, re.sub(r"\d{4,}", "#", str(ex))[:300])); sys.exit(1)
if bad or any(p[0] != 200 for p in pages):
    print("LOOK BAD %d messages with something that must not be there; pages %s" % (bad, pages)); sys.exit(1)
if t2 > 6 or max(p[1] for p in pages) > 8:
    print("LOOK BAD too slow: %.1f s, pages %s" % (t2, pages)); sys.exit(1)
print("LOOK ok; a day and a half would give: received %d, ready %d, his results %d; counter patients of the last day %d, printed and not said %d, no number %d; the look takes %.1f then %.1f s; pages %s" % (
    by["got"], by["ready"], by["result"], len(day), ask, miss, t1, t2, " ".join("%.1f" % p[1] for p in pages)))
