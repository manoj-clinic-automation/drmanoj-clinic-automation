#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_look.py <folder with the new lab_*.py> <the live finance folder> <the live lab folder> <scratch folder>
S1408's live-shape gate: a COPY of the live lab.db (and of the DTH laptop's) is made in the scratch folder, and every lab
page is opened on that copy, as each login, with the new files. The live databases are only read (mode=ro); no phone is
rung (the pushes go to a file in the scratch folder). Prints counts and seconds only -- never a name or a number."""
import json
import os
import re
import shutil
import sqlite3
import sys
import time

NEW, FIN, LAB, TMP = (os.path.abspath(x) for x in sys.argv[1:5])
os.makedirs(os.path.join(TMP, "dth"), exist_ok=True)
for p in ("lab.db", "dth/lab.db"):
    if os.path.isfile(os.path.join(LAB, p)):
        a = sqlite3.connect("file:%s?mode=ro" % os.path.join(LAB, p), uri=True, timeout=30)
        b = sqlite3.connect(os.path.join(TMP, p))
        a.backup(b)
        a.close()
        b.close()
for p in ("lab_heartbeat.json", "lab_heartbeat_dth.json"):
    if os.path.isfile(os.path.join(LAB, p)):
        shutil.copy(os.path.join(LAB, p), TMP)
FDB = os.environ.get("FIN_DB", os.path.join(FIN, "finance.db"))
STUB = os.path.join(TMP, "pushes.jsonl")
os.environ.update(LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), FIN_DB=FDB,
                  LAB_BEAT=os.path.join(TMP, "lab_heartbeat.json"), LAB_BEAT_DTH=os.path.join(TMP, "lab_heartbeat_dth.json"),
                  LAB_MASTERS_SRC=os.environ.get("LAB_MASTERS_SRC", os.path.join(LAB, "masters", "masters_sources.json")), LAB_PUSH_STUB=STUB)
sys.path.insert(0, FIN)
sys.path.insert(0, NEW)
f = sqlite3.connect("file:%s?mode=ro" % FDB, uri=True, timeout=10, check_same_thread=False)
WHO = {"user": ""}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_alerts as AL                                                   # noqa: E402
import lab_critical as CR                                                 # noqa: E402

app = Flask("live_look")
lab_door.init(app, lambda: f)
cl = app.test_client()
bad, slow, seen = [], [], {}
bad += ["%s not mounted" % k for k in vars(lab_door) if k.endswith("_FAILED") and vars(lab_door)[k]]
c = J.con()
had = c.execute("SELECT COUNT(*) FROM lab_alert WHERE seen_at IS NULL").fetchone()[0] if J.has(c, "lab_alert") else 0
c.close()
c = J.con()
was = c.execute("SELECT id, code FROM lab_critical WHERE approved_at IS NULL AND closed_at IS NULL").fetchall() if J.has(c, "lab_critical") else []
left = CR.open_list(c, force=True)
nm = J.test_master(c)[0]
ids = set(x["row"] for x in left)


def tally(xs):
    d = {}
    for x in xs:
        d[x] = d.get(x, 0) + 1
    return ", ".join("%s %d" % z for z in sorted(d.items())) or "none"


crit_said = "critical open %d -> %d; withdrawn: %s; left: %s" % (len(was), len(left), tally(
    nm.get(k) or k for i, k in was if i not in ids), tally(x["test"] for x in left))
blank = c.execute("SELECT COUNT(*) FROM lm_results WHERE unit IS NULL").fetchone()[0]
c.close()
import datetime as _dt                                                     # noqa: E402
YDAY = (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=1)).isoformat()
T0 = time.time()
said = J.tick()
tick_s = time.time() - T0
for u, p in (("sukhveer", "subah"), ("ranjit", "subah"), ("sukhveer", "subah?batch=ipd"), ("sukhveer", "subah?batch=receipt"),
             ("ranjit", "pending"), ("ranjit", "pending?tab=rep"), ("ranjit", "subah/discharge"), ("bhawna", "desk"),
             ("bhawna", "desk/ps"), ("bhawna", "alerts"), ("manoj", "alerts"), ("bhawna", "balances"), ("bhawna", "payments"),
             ("bhawna", "api/bhawna_home"), ("ranjit", "api/staff_home"), ("shivani", "r"), ("shivani", "r?k=dth"),
             ("shivani", "r/reports"), ("shivani", "r?din=kal"), ("shivani", "statement"), ("bhawna", "statement?d=" + YDAY), ("shivani", "api/reception_card"), ("vikky", "c?t=h"), ("ranjit", "c?t=h"), ("shivani", "r/books"), ("shivani", "r/balance"), ("shivani", "r/estimate"),
             ("manoj", "backlog"), ("manoj", "check"), ("manoj", "activity"), ("manoj", "activity/table"), ("manoj", "masters"),
             ("manoj", "fix")):
    WHO["user"] = u
    t = time.time()
    r = cl.get("/finance/lab/" + p)
    t = time.time() - t
    h = r.get_data(as_text=True)
    seen[(u, p)] = h
    slow.append((t, p))
    if r.status_code != 200 or "Traceback" in h:
        bad.append("%s as %s: %s" % (p, u, r.status_code))
text = lambda h: re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h))      # noqa: E731
m = [x for x in re.findall(r"Lab No\. (\d+)", text(seen[("sukhveer", "subah")] + seen[("sukhveer", "subah?batch=ipd")])) if int(x) >= 7000]
if m:
    bad.append("%d sugar patients still on the morning list" % len(m))
if "चालू नहीं" in seen[("ranjit", "pending")]:
    bad.append("pending closed to ranjit")
home = json.loads(seen[("bhawna", "api/bhawna_home")])
staff = json.loads(seen[("ranjit", "api/staff_home")])
if len(home.get("critical") or []) != len(staff.get("critical") or []) or any("strip_line" not in r for r in home["pending_all"]):
    bad.append("the two homes do not carry the same critical values, or a row has no strip line")
c = J.con()                                                                # S1425: what Labmate holds no result for, this month, by test
slow_n, left_names, unsure = 0, [], 0
for k in range(0, 31):
    for b in [b for bl in J.day_bills(c, (_dt.date.fromisoformat(J.today()) - _dt.timedelta(days=k)).isoformat()).values() for b in bl]:
        d = J.item_of(c, None, b["key"])
        if d and d["printed"] and any(J.is_slow(t) for t in d["tests"]):
            slow_n += 1
            x, sure = J.still_to_come(c, dict(d, over=None, part=None, outs={}, left=[], came=[], back=None, made=None))
            unsure += 0 if sure else 1
            left_names += [n for _c, n in x]
still_said = "printed bills of 31 days with a slow or outside test %d, of these no result yet for: %s (not known %d); " % (slow_n, tally(left_names), unsure)
c.close()
c = J.con()
now = c.execute("SELECT COUNT(*) FROM lab_alert WHERE seen_at IS NULL").fetchone()[0]
c.close()
WHO["user"] = ""
AL.tick()
rang = sum(1 for _x in open(STUB, encoding="utf-8")) if os.path.isfile(STUB) else 0
slow.sort(reverse=True)


def stmt(h):
    g = dict(re.findall(r"id='(cash|upi|all)'>([\d,.]+)<", h))
    if "CHECK" not in h and len(g) < 3:
        bad.append("the statement has no totals")
    return "cash %s UPI %s to check %d not in Labmate %d" % (g.get("cash"), g.get("upi"), h.count(">CHECK<"), h.count("NOT IN LABMATE YET<"))


card = json.loads(seen[("shivani", "api/reception_card")])
shown = len(re.findall(r"class='kr'", (seen[("shivani", "r")].split("id='pichhle'", 1) + [""])[1].split("<section><h2>")[0]))
if shown != card["earlier_open"]:
    bad.append("earlier reports: the page shows %d, the card says %s" % (shown, card["earlier_open"]))
new_said = "EARLIER REPORTS with us %d (ready %d today included); STATEMENT today %s; yesterday %s" % (
    card["earlier_open"], card["reports_waiting"], stmt(seen[("shivani", "statement")]), stmt(seen[("bhawna", "statement?d=" + YDAY)]))
s = home.get("sugar") or {}
if slow[0][0] > 20:
    bad.append("slow: %s %.0f s" % (slow[0][1], slow[0][0]))
print("LOOK %s; " % ("ok" if not bad else "BAD " + " | ".join(bad)[:300]) + still_said + new_said + "; %d pages open, the slowest %s %.1f s, the tick %.1f s; alerts open %d -> %d; %s; phones that "
      "would ring now %d; result lines with no unit %d; sugar today %s" % (len(slow), slow[0][1], slow[0][0],
                                              tick_s, had, now, crit_said, rang, blank, json.dumps(s.get("today"))))
