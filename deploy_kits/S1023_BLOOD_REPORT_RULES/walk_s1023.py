#!/usr/bin/env python3
"""walk_s1023.py -- S1023_BLOOD_REPORT_RULES' walk on a COPY of the database, with made-up IDs (9999xxxx) added to the copy only.
    python3 walk_s1023.py <dir: /root/finance's *.py with the kit's three files in it> <finance.db copy> [--control]
Nothing real is written: the dir and the database are copied to a temp folder first. --control: run on the FROM files (expect RED)."""
import os
import shutil
import sqlite3
import sys
import tempfile

SRC = os.path.abspath(sys.argv[1]); DB0 = os.path.abspath(sys.argv[2]); CONTROL = "--control" in sys.argv
T = tempfile.mkdtemp(prefix="w1023.")
CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*", "*.gz"))
DB = os.path.join(T, "finance.db"); shutil.copy(DB0, DB)
os.environ["SLIP_NOW"] = "2026-11-30T12:00:00"
os.environ["FINANCE_DB"] = DB
sys.path.insert(0, CODE)
P = F = 0
OUT = []


def chk(name, ok, why=""):
    global P, F
    if ok:
        P += 1; OUT.append("PASS  " + name)
    else:
        F += 1; OUT.append("FAIL  " + name + (("  -- " + str(why)[:200]) if why else ""))


def done():
    print("\n".join(OUT))
    print("S1023 walk %d/%d" % (P, P + F))
    shutil.rmtree(T, ignore_errors=True)
    sys.exit(0 if F == 0 else 1)


def _hook(_t, v, _tb):
    chk("W99 the walk ran to its end", False, repr(v)); done()


sys.excepthook = _hook
import slip_log as SL                                       # noqa: E402
import records as R                                         # noqa: E402
import check_screens as CS                                  # noqa: E402
con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
SL.ensure(con); SL.blood_ensure(con); SL.pend_ensure(con); R.ensure(con)
STAFF = {"user": "reception", "roles": ["maker"]}; LAB = {"user": "shavez", "roles": ["maker"]}; DOC = {"user": "manoj", "roles": ["checker"]}


def ck_keys(u=None):
    it = R.check_items(con)
    if u is not None:
        it = R._floor_items(con, u, it)
    return {i["key"] for i in it if i.get("kind") == "blood"}


def rb_ids():
    pend, _got, _orph = SL.blood_pending(con)
    return {(o["day"], o["clinic_id"]) for o in pend}


# A · the real copy as it stands (before any made-up row)
real_ck = ck_keys(); real_rb = rb_ids()
late = {(o["day"], o["clinic_id"]) for o in SL.blood_pending(con)[0] if o["st"] == "late" and not o["outcome"]}
ans0 = {r["key"] for r in con.execute("SELECT key FROM record_check")}
young = {(k.split(":")[1], k.split(":")[2]) for k in real_ck if R._age(k.split(":")[1]) <= 30}
chk("A1 the real copy: every Check karein blood order under 30 days is on Report baaki", young <= real_rb, len(young - real_rb))
chk("A2 the real copy: every late, unanswered order on Report baaki is on Check karein (one start)",
    all(("bo:%s:%s" % e) in real_ck for e in late if ("bo:%s:%s" % e) not in ans0), len(late))
ckp = young
mis = con.execute("SELECT COUNT(*) FROM record_file f JOIN lab_report r ON r.msg_id = substr(f.source_ref, 1, instr(f.source_ref||'#','#')-1) "
                  "WHERE f.kind='blood' AND f.source='lab_mail' AND f.state='ok' AND f.clinic_id<>r.clinic_id "
                  "AND (f.note LIKE '%moved from %' OR f.note LIKE '%ID corrected from %')").fetchone()[0]
chk("A3 the one past move is settled at the first read (report record follows its PDF)", mis == 0, mis)
chk("A4 settling again moves nothing, and leaves no transaction open", getattr(R, "s1023_settle", lambda c: -1)(con) == 0
    and (R.check_items(con) is not None) and not con.in_transaction)
chk("A6 the move is noted (record_check s1023:...)", con.execute("SELECT COUNT(*) FROM record_check WHERE key LIKE 's1023:%'").fetchone()[0] >= 1)


def order(day, cid, logged_at=None, outcome=""):
    con.execute("INSERT INTO blood_order(day, clinic_id, name_seen, logged_by, logged_at, outcome) VALUES (?,?,?,?,?,?)",
                (day, cid, "Walk Test", "walk", logged_at or day + " 10:00:00", outcome))


def report(mid, cid, at):
    con.execute("INSERT INTO lab_report(msg_id, clinic_id, received_at) VALUES (?,?,?)", (mid, cid, at))


# B · the window: the day before to 14 days after
order("2026-11-10", "99990001"); report("w-b1", "99990001", "2026-11-09 18:00:00")
order("2026-11-10", "99990002"); report("w-b2", "99990002", "2026-11-24 20:00:00")
order("2026-11-10", "99990003"); report("w-b3", "99990003", "2026-11-25 09:00:00")
order("2026-11-10", "99990004"); report("w-b4", "99990004", "2026-11-13 09:00:00")
order("2026-11-10", "99990005"); report("w-b5", "99990005", "2026-11-08 09:00:00")
con.commit()
ck = ck_keys(); rb = rb_ids()
chk("B1 a report the day before the order does not settle it (both screens)", "bo:2026-11-10:99990001" in ck and ("2026-11-10", "99990001") in rb)
chk("B2 a report 14 days after settles it", "bo:2026-11-10:99990002" not in ck and ("2026-11-10", "99990002") not in rb)
chk("B3 a report 15 days after does not", "bo:2026-11-10:99990003" in ck and ("2026-11-10", "99990003") in rb)
chk("B4 a report 3 days after settles it (as before)", "bo:2026-11-10:99990004" not in ck and ("2026-11-10", "99990004") not in rb)
chk("B5 a report 2 days before does not", "bo:2026-11-10:99990005" in ck)
chk("B6 Report baaki's own reader (_report_for) uses the same window", SL._report_for(con, "99990002", "2026-11-10") is not None
    and SL._report_for(con, "99990003", "2026-11-10") is None and SL._report_for(con, "99990001", "2026-11-10") is None)

# C · one start: when Report baaki says "der ho gayi" (blood_due), Check karein shows it
order("2026-11-30", "99990011", "2026-11-30 10:00:00")         # due today 23:59 -- not late at 12:00
order("2026-11-29", "99990012", "2026-11-29 18:30:00")         # after 5 pm: due today 11:00 -- late at 12:00
order("2026-11-29", "99990013", "2026-11-29 11:00:00")         # due yesterday 23:59 -- late
con.commit()
ck = ck_keys(); pend = {(o["day"], o["clinic_id"]): o["st"] for o in SL.blood_pending(con)[0]}
chk("C1 today's order, not late: Report baaki 'wait', not on Check karein", pend.get(("2026-11-30", "99990011")) == "wait" and "bo:2026-11-30:99990011" not in ck)
chk("C2 yesterday 6:30 pm, late since 11:00 today: on both", pend.get(("2026-11-29", "99990012")) == "late" and "bo:2026-11-29:99990012" in ck)
chk("C3 yesterday morning, late: on both", pend.get(("2026-11-29", "99990013")) == "late" and "bo:2026-11-29:99990013" in ck)
os.environ["SLIP_NOW"] = "2026-11-30T10:30:00"
chk("C4 the same 6:30 pm order at 10:30 next morning: not yet on Check karein", "bo:2026-11-29:99990012" not in ck_keys())
os.environ["SLIP_NOW"] = "2026-11-30T12:00:00"

# D · one age: 30 days for staff, then the doctors' and Shavez's only
order("2026-10-25", "99990021"); order("2026-11-05", "99990022"); con.commit()
chk("D1 36 days old: gone from a staff login's Check karein", "bo:2026-10-25:99990021" not in ck_keys(STAFF))
chk("D2 36 days old: still on Shavez's", "bo:2026-10-25:99990021" in ck_keys(LAB))
chk("D3 36 days old: still on a doctor's", "bo:2026-10-25:99990021" in ck_keys(DOC))
chk("D4 25 days old: on a staff login's Check karein", "bo:2026-11-05:99990022" in ck_keys(STAFF))
order("2026-11-05", "99990023", outcome="lab_missed"); con.commit()
rb = rb_ids()
chk("D6 an order the lab missed, 25 days old: off Report baaki (14 days, as before)", ("2026-11-05", "99990023") not in rb)
chk("D5 Report baaki keeps 25 days (was 14), drops 36", ("2026-11-05", "99990022") in rb and ("2026-10-25", "99990021") not in rb)

# E · a moved report carries its record
order("2026-11-20", "99990031")
report("w-e1", "99990032", "2026-11-21 10:00:00")
con.execute("INSERT INTO record_file(clinic_id, kind, day, drive_id, file_name, source, source_ref, note) VALUES (?,?,?,?,?,?,?,?)",
            ("99990031", "blood", "2026-11-21", "d1", "x.pdf", "lab_mail", "w-e1#d1", "moved from 99990032 to 99990031 by walk at 2026-11-22"))
report("w-e2", "99990036", "2026-11-21 10:00:00")              # two PDFs of one mail on two IDs: never moved
con.execute("INSERT INTO record_file(clinic_id, kind, day, drive_id, file_name, source, source_ref, note) VALUES (?,?,?,?,?,?,?,?)",
            ("99990031", "blood", "2026-11-21", "d2", "y.pdf", "lab_mail", "w-e2#d2", "moved from 99990033 to 99990031 by walk"))
con.execute("INSERT INTO record_file(clinic_id, kind, day, drive_id, file_name, source, source_ref, note) VALUES (?,?,?,?,?,?,?,?)",
            ("99990033", "blood", "2026-11-21", "d3", "z.pdf", "lab_mail", "w-e2#d3", ""))
report("w-e3", "99990034", "2026-11-21 10:00:00")              # a PDF never moved by a person
con.execute("INSERT INTO record_file(clinic_id, kind, day, drive_id, file_name, source, source_ref, note) VALUES (?,?,?,?,?,?,?,?)",
            ("99990035", "blood", "2026-11-21", "d4", "q.pdf", "lab_mail", "w-e3#d4", ""))
con.commit()
ck = ck_keys()
lr = {r["msg_id"]: r["clinic_id"] for r in con.execute("SELECT msg_id, clinic_id FROM lab_report WHERE msg_id LIKE 'w-e%'")}
chk("E1 the moved PDF's lab report now on the right patient", lr.get("w-e1") == "99990031")
chk("E2 that patient's order is no longer open (Check karein)", "bo:2026-11-20:99990031" not in ck)
chk("E3 a mail whose PDFs sit on two IDs is never moved", lr.get("w-e2") == "99990036")
chk("E4 a PDF nobody moved never moves its record", lr.get("w-e3") == "99990034")
chk("E5 Report baaki agrees", ("2026-11-20", "99990031") not in rb_ids())

# F · the other readers
chk("F1 no-ID name match looks back 14 days; the orphan list keeps 7", SL.LAB_WINDOW_DAYS == 14 and SL.ORPHAN_DAYS == 7)
chk("F2 a lab report with no slip: looked for 14 days back", CS.LAB_WEEK == 14)
o = R.check_line(con)
chk("F3 the doctors' console line counts the same list", isinstance(o, tuple) and o[1] >= 1)
done()
