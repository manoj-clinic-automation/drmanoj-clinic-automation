#!/usr/bin/env python3
# walk_s1257.py <layout dir> <finance.db COPY> -- S1257's walk on a COPY (changed). Made-up scans; no number is printed. "WALK n/m", "FAILS k".
import datetime as dt
import os
import sqlite3
import sys

LAY, DB = sys.argv[1], sys.argv[2]
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]
sys.path.insert(0, LAY)
for extra in ["/root/shared", "/root/marg_ingest"] + os.environ.get("WALK_EXTRA_PATH", "").split(":"):
    if extra and os.path.isdir(extra):
        sys.path.insert(1, extra)
RES = []


def case(name, ok, why=""):
    RES.append(bool(ok))
    print(("OK %s" % name) if ok else ("FAIL %s: %s" % (name, why)))


STUB = os.path.join(os.path.dirname(os.path.abspath(DB)), "w1257_push.jsonl")
if os.path.exists(STUB):
    os.remove(STUB)
os.environ["ORDER_PUSH_STUB"] = STUB
import json                                                     # noqa: E402
import amir_visit as V                                          # noqa: E402
import purchase_app as PA                                       # noqa: E402

con = sqlite3.connect(DB)
FAKE = []
PA.scans_for_amir = lambda c: dict(list=[dict(x) for x in FAKE], held=[], ok=True)
con.execute("INSERT INTO setting (key, value) VALUES ('amir_visit.amir_to', '910000000000') ON CONFLICT(key) DO UPDATE SET value=excluded.value") \
    if not (con.execute("SELECT value FROM setting WHERE key='amir_visit.amir_to'").fetchone() or [""])[0] else None
con.execute("INSERT INTO setting (key, value) VALUES ('amir_visit.bill_each_from', '2026-12-13 10:00:00') ON CONFLICT(key) DO UPDATE SET value=excluded.value")
con.execute("DELETE FROM supplier_msg WHERE vendor_norm='AMIRBILL1'")
con.execute("DROP TABLE IF EXISTS s1257_told")
con.commit()
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = dt.datetime(2026, 12, 13, 11, 0, tzinfo=IST)
f = getattr(V, "s1257_each", None)


def run(now):
    con.execute("DELETE FROM setting WHERE key='amir_visit.bill_each_checked_at'")
    if f:
        return f(con, now)
    return None                                                  # the old file has no per-bill notice: nothing is told


def sent():
    return con.execute("SELECT ref, body FROM supplier_msg WHERE vendor_norm='AMIRBILL1' AND kind='amir_visit' ORDER BY ref").fetchall()


FAKE[:] = [dict(id=770001, supplier="WALK PHARMA DISTRIBUTORS", bill_no="W101", created_at="2026-12-13 10:20:00"),
           dict(id=770002, supplier="WALK MEDICOS", bill_no="W202", created_at="2026-12-13 10:40:00"),
           dict(id=770003, supplier="OLD DEALER", bill_no="W303", created_at="2026-12-12 18:00:00")]
# G1 -- each new waiting bill: one message to Amir, naming the dealer and the bill
run(NOW)
s = sent()
P1 = [json.loads(l) for l in open(STUB, encoding="utf-8")] if os.path.exists(STUB) else []   # the first pass's pushes
refs = [r[0] for r in s]
case("G1_each_bill", 770001 in refs and 770002 in refs and all("Marg entry kijiye" in r[1] for r in s) and any("W101" in r[1] for r in s),
     "messages for %s" % refs)
# G2 -- never twice for a scan
run(NOW + dt.timedelta(days=1))                               # the next day: a new day key, still never twice
case("G2_once_per_bill", len(sent()) == len(s), "%d -> %d" % (len(s), len(sent())))
# G3 -- a scan from before the install is never sent
case("G3_not_the_backlog", 770003 not in [r[0] for r in sent()], "old scan sent")
# G4 -- outside the hours nothing goes; it goes next morning
FAKE.append(dict(id=770004, supplier="LATE DEALER", bill_no="W404", created_at="2026-12-13 21:30:00"))
run(dt.datetime(2026, 12, 13, 22, 0, tzinfo=IST))
late = 770004 in [r[0] for r in sent()]
run(dt.datetime(2026, 12, 14, 8, 5, tzinfo=IST))
case("G4_hours", (not late) and 770004 in [r[0] for r in sent()], "sent at 22:00 %s; next morning %s" % (late, 770004 in [r[0] for r in sent()]))
# G5 -- Amir's daily '5 bills' copy stops; the owner's copy stays
con.execute("DELETE FROM supplier_msg WHERE vendor_norm='AMIRBILLS'")
V._s1234_queue(con, "2026-12-13", "AMIRBILLS", "Bills awaiting Marg entry", 0, "910000000001", "owner")
V._s1234_queue(con, "2026-12-13", "AMIRBILLS", "Bills awaiting Marg entry (Amir)", 1, "910000000002", "amir")
refs5 = [r[0] for r in con.execute("SELECT ref FROM supplier_msg WHERE vendor_norm='AMIRBILLS'").fetchall()]
case("G5_daily_amir_copy_stops", refs5 == [0], "daily rows %s" % refs5)
# G6 -- switched off: nothing per bill, and Amir's daily copy as before
offd = os.path.join(LAY, "_off")
os.makedirs(offd, exist_ok=True)
open(os.path.join(offd, "S1257_OFF"), "w").write("walk")
FAKE.append(dict(id=770005, supplier="OFF DEALER", bill_no="W505", created_at="2026-12-13 11:30:00"))
run(NOW + dt.timedelta(hours=1))
con.execute("DELETE FROM supplier_msg WHERE vendor_norm='AMIRBILLS'")
V._s1234_queue(con, "2026-12-13", "AMIRBILLS", "Bills awaiting Marg entry (Amir)", 1, "910000000002", "amir")
off_daily = con.execute("SELECT 1 FROM supplier_msg WHERE vendor_norm='AMIRBILLS' AND ref=1").fetchone() is not None
os.remove(os.path.join(offd, "S1257_OFF"))
case("G6_off_is_old", 770005 not in [r[0] for r in sent()] and off_daily and f is not None, "per-bill while off / daily copy %s" % off_daily)
# G7 -- one phone notification per new bill, to Amir's login, opening his Bill entry
pushes = P1
pu = [p for p in pushes if p.get("user") == "amir" and (p.get("payload") or {}).get("url") == "/finance/amir/step/2"]
tags = sorted({p["payload"].get("tag") for p in pu})
case("G7_push_each_bill", len(pu) == len(tags) and "amir-bill-770001" in tags and "amir-bill-770002" in tags,
     "pushes %d, tags %s" % (len(pu), tags))
# G8 -- his app: every step but Bill entry opens with 'Naya purchase bill: N'
try:
    from flask import Flask                                     # noqa: PLC0415
    import amir_day as AD                                       # noqa: PLC0415
    AD._db = lambda: con
    con.row_factory = sqlite3.Row
    FAKE[:] = [dict(id=770101, supplier="WALK PHARMA DISTRIBUTORS", bill_no="W901", created_at="2026-12-13 10:20:00", stamp="B-9901",
                    bill_date="2026-12-13", scan_ddmm="13-12", who="walk", today=True)]
    with Flask("w1257").test_request_context("/"):
        S = AD.state(con, dt.date.today().isoformat(), "amir")
        h6, h2 = AD._step6(S, False), AD._step2(S)
    case("G8_app_line", "s1257bills" in h6 and "Naya purchase bill: 1" in h6 and "s1257bills" not in h2, "step 6 %s, step 2 %s" % ("s1257bills" in h6, "s1257bills" in h2))
except Exception as e:                                          # noqa: BLE001
    case("G8_app_line", False, "raised %s" % str(e)[:120])
con.close()
print("WALK %d/%d" % (sum(RES), len(RES)))
print("FAILS %d" % (len(RES) - sum(RES)))
