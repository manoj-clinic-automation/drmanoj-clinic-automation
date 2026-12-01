#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
#  walk_s1048.py · kit S1048_AMIR_VISIT_REPORT (01-Dec-2026, Sanjeevni session 585)
#  THE WALK on a COPY:  python3 walk_s1048.py <finance dir> <finance.db copy>
#  A made-up visit on the copy's newest Amir day + 1; the five-minute pass driven by hand; the page through the real route on a test app.
#  Nothing is sent: owner_notice's deliver is never called; the WhatsApp row is only queued in the COPY.
#  One PASS / FAIL line per check; last line "WALK <passed>/<total>".
# =============================================================================
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile

RES = []
sys.path[:] = [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]


def ck(n, ok, i=""):
    RES.append(bool(ok))
    print("%s %s %s" % ("PASS" if ok else "FAIL", n, str(i)[:240].replace("\n", " | ")))


FIN, DB0 = [os.path.abspath(a) for a in sys.argv[1:3]]
TMP = tempfile.mkdtemp(prefix="w1048_")
DB = os.path.join(TMP, "finance.db")
shutil.copyfile(DB0, DB)
os.environ.update(FINANCE_DB=DB, ORDER_PUSH_NONE="1")
sys.path.insert(0, FIN)
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def con():
    x = sqlite3.connect(DB, timeout=30, check_same_thread=False)
    x.row_factory = sqlite3.Row
    return x


c = con()
last = c.execute("SELECT MAX(day) FROM amir_step_log").fetchone()[0] or "2026-11-30"
D1 = (dt.date.fromisoformat(last) + dt.timedelta(days=1)).isoformat()
D2 = (dt.date.fromisoformat(last) + dt.timedelta(days=3)).isoformat()
c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('supplier_msg.test_to', '910000000001')")
c.execute("DELETE FROM setting WHERE key LIKE 'amir_visit.%'")
c.commit()


def at(day, hm):
    return dt.datetime.strptime("%s %s" % (day, hm), "%Y-%m-%d %H:%M").replace(tzinfo=IST)


def step(day, n, hm, note=None):
    c.execute("INSERT INTO amir_step_log (day, step, done_at, by_user, note) VALUES (?,?,?,?,?)", (day, n, "%s %s:00" % (day, hm), "amir", note))
    c.commit()


def wa(day):
    return [dict(r) for r in c.execute("SELECT id, status, to_number, body, handed_at FROM supplier_msg WHERE kind='amir_visit' AND month=?", (day,))]


try:
    import amir_visit as V
    import owner_notice as ON
    HAVE = True
except Exception as e:                                         # noqa: BLE001 -- the control: the old files have no amir_visit
    HAVE = False
    print("no amir_visit: %r" % (e,))

if HAVE:
    step(D1, 1, "11:05", "punched")
    r1 = V.tick(c, at(D1, "11:09"))
    row = c.execute("SELECT start_at, snap_at, start_json, due_at, sent_at FROM amir_visit WHERE day=?", (D1,)).fetchone()
    ck("W01 the first tick after his punch takes the list he starts with; nothing sent yet", r1 == [] and row and row["start_at"] == D1 + " 11:05:00"
       and json.loads(row["start_json"]) and not row["sent_at"] and not wa(D1), row and (row["start_at"], row["due_at"]))
    st = json.loads(row["start_json"])
    st.append(dict(key="card:walk", text="Walk item that he cleared", since="", n=1))
    c.execute("UPDATE amir_visit SET start_json=? WHERE day=?", (json.dumps(st), D1))
    c.commit()
    step(D1, 2, "11:20")
    step(D1, 7, "13:40", "close")
    r2 = V.tick(c, at(D1, "13:50"))
    ck("W02 Band at 13:40: nothing at 13:50 (15 minutes after Band)", r2 == [] and not wa(D1)
       and c.execute("SELECT due_at FROM amir_visit WHERE day=?", (D1,)).fetchone()[0] == D1 + " 13:55:00")
    r3 = V.tick(c, at(D1, "13:56"))
    w = wa(D1)
    b = w[0]["body"] if w else ""
    ck("W03 at 13:56: one WhatsApp queued to the owner's own number, and one notification", len(w) == 1 and w[0]["status"] == "queued"
       and w[0]["to_number"] == "910000000001" and len(r3) == 1 and r3[0]["key"] == "amir_visit:" + D1, (len(w), r3 and r3[0]["title"]))
    ck("W04 the message: head with Band, Done, Left numbered, the last visits, the link", b.startswith("Amir — ") and "11:05 to 13:40 (Band tapped)" in b
       and "\nDone\n" in b and "Marked all purchase bills entered in Marg at 11:20" in b and ("\nLeft (" in b and "\n1. " in b or "Left: nothing" in b)
       and "\nLast " in b and "/finance/amir/visit?d=" + D1 in b, b[:400])
    ck("W05 an item on his list at the start and gone at the end is said as done", "Cleared: Walk item that he cleared" in b, "")
    ck("W06 the notification names the count and opens the visit page", r3 and r3[0]["title"].startswith("Amir's visit ") and "Tap for the full report" in r3[0]["body"]
       and ON._payload(r3[0]["key"], r3[0]["title"], r3[0]["body"])["url"] == "/finance/amir/visit?d=" + D1, r3 and r3[0]["title"])
    r4 = V.tick(c, at(D1, "14:01"))
    ck("W07 the next tick sends nothing new (the same notification key; still one WhatsApp)", len(wa(D1)) == 1 and r4 and r4[0]["key"] == "amir_visit:" + D1)
    step(D2, 1, "09:00", "punched")
    V.tick(c, at(D2, "09:04"))
    r5 = V.tick(c, at(D2, "11:59"))
    r6 = V.tick(c, at(D2, "12:01"))
    b2 = (wa(D2) or [{}])[0].get("body", "")
    ck("W08 no Band: nothing at 2 h 59, sent at 3 hours after the punch, said 'Band not tapped'", r5 == [] and len(r6) == 1 and "(Band not tapped)" in b2
       and "Band not tapped" in r6[0]["title"], r6 and r6[0]["title"])
    ck("W09 the last visits carry the earlier visit with its count", ("%s, 11:05–13:40 — " % V.dowdd(D1)) in b2, b2[b2.find("Last "):][:200])
    out, errs = ON.collect(c, at(D2, "12:06"))
    ck("W10 owner_notice's five-minute pass carries the visit's notification", any(m["key"] == "amir_visit:" + D2 for m in out) and not [e for e in errs if "amir_visit" in e], errs)
    c.execute("UPDATE supplier_msg SET handed_at=? WHERE kind='amir_visit'", ((dt.datetime.now() - dt.timedelta(hours=2)).isoformat(),))
    c.commit()
    import supplier_msg as SM
    ck("W11 the staff's stuck-message list never shows the owner's report", not [r for r in SM.s898_stuck(c, 0) if r.get("kind") == "amir_visit"])
    D3 = (dt.date.fromisoformat(D2) + dt.timedelta(days=2)).isoformat()
    c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('amir_visit.on', 'off')")
    c.commit()
    step(D3, 1, "09:00", "punched")
    ck("W12 the switch off: nothing kept, nothing sent", V.tick(c, at(D3, "12:30")) == [] and not c.execute("SELECT 1 FROM amir_visit WHERE day=?", (D3,)).fetchone())
    c.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('amir_visit.on', 'on')")
    c.commit()
    D4 = (dt.date.fromisoformat(D3) + dt.timedelta(days=1)).isoformat()
    ck("W13 a day that passed with the pass off is never sent late", V.tick(c, at(D4, "00:10")) == [] and not wa(D3))
else:
    for n in range(1, 14):
        ck("W%02d amir_visit" % n, False, "no amir_visit")

from flask import Flask                                        # noqa: E402
import amir_day as AD                                          # noqa: E402
WHO = {"u": {"user": "manoj"}}
app = Flask("w1048")
AD.init(app, con, lambda *a, **k: (WHO["u"], None))
cl = app.test_client()
rv = cl.get("/finance/amir/visit?d=%s" % D1)
h = rv.get_data(as_text=True)
ck("W14 the owner opens the visit page: the report as sent", rv.status_code == 200 and "Amir — " in h and "Sent " in h and ("Left (" in h or "Left: nothing" in h), rv.status_code)
WHO["u"] = {"user": "amir"}
h2 = cl.get("/finance/amir/visit?d=%s" % D1).get_data(as_text=True)
ck("W15 Amir's login gets the refusal, not the report", "Amir — " not in h2 and "Left (" not in h2)
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
