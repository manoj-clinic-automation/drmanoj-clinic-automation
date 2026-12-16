#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_same.py <folder with lab_activity.py> <the live finance folder> -- S1398's live-shape gate. Reads the LIVE lab.db
read-only (mode=ro) with that folder's lab_activity.py and prints ONE line: counts, seconds and a fingerprint of every
waiting line, its card, and each of the last 8 days' lines. The installer runs it with the old file and the new one: the
fingerprints must be equal. Never prints a name, a number or a line. Writes nothing."""
import datetime as dt
import hashlib
import json
import sys
import time

sys.path.insert(0, sys.argv[2])
sys.path.insert(0, sys.argv[1])
import lab_activity as A                                                   # noqa: E402

KEYS = ("name", "id", "lab", "date", "doctor", "head", "change", "same", "stage", "day", "now")
LINE = ("key", "red", "who", "what", "login", "pc", "at", "act", "refno", "eve")
c = A.ro()
c.execute("BEGIN")                                                         # one snapshot for the whole reading
today = dt.date.fromisoformat(A.J.today())
t0 = time.time()
w = A.waiting(c)
lg = A.Log(c) if hasattr(A, "Log") else None
cards = []
for x in w:
    if lg:
        v = A.view(lg, x)
    else:
        A.enrich(c, x)
        v = x["v"]
    cards.append([v[k] for k in KEYS] if x["refno"] and v else None)
t1 = time.time() - t0
days = [A.analyse(c, (today - dt.timedelta(days=i)).isoformat()) for i in range(8)]
logs = sorted((x["key"], x["red"], x["who"]) for x in A.log_changes(c, (today - dt.timedelta(days=3)).isoformat()))
c.close()
lines = [[x[k] for k in LINE] for x in w] + [[x[k] for k in LINE] for d in days for x in d["lines"]]
fp = hashlib.md5(json.dumps([lines, cards, logs, [d["counts"] for d in days]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
print("LIVE %s %d waiting, %d lines of 8 days, %d log changes; the waiting cards in %.2f s" % (fp[:12], len(w), len(lines) - len(w), len(logs), t1))
