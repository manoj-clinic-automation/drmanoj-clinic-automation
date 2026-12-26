#!/usr/bin/env python3
"""walk_s1647.py -- S1647_DOCTOR_LAB_URINE: the doctor's 'lab-urine' check on a MADE-UP lab.db (NK's own lab_urine_wait shape) and a
stand-in for NK's reader (bills / names / candidates), so each of the four watches is made to fire alone.
    walk_s1647.py <dir with doctor_core.py> <dir with NK's lab_urine_later.py (its CREATE TABLE is read from it)>
Last line: RESULT S1647 n/m. (On the box the installer also runs the check once on a COPY of the live lab.db with NK's real reader.)"""
import importlib, os, re, shutil, sqlite3, sys, tempfile, types
D, NK = (os.path.abspath(x) for x in sys.argv[1:3])
W = tempfile.mkdtemp(prefix="w1647_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT S1647 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
src = open(os.path.join(NK, "lab_urine_later.py"), encoding="utf-8").read()
create = re.search(r'"(CREATE TABLE IF NOT EXISTS lab_urine_wait .*?)",\s*\n\s*"CREATE INDEX', src, re.S)
sql = "".join(re.findall(r'"([^"]*)"', create.group(0).rsplit('"CREATE INDEX', 1)[0])) if create else None
ok("W00 NK's own CREATE TABLE read from its file", bool(sql) and "lab_urine_wait" in sql, (sql or "")[:120])
LAB = os.path.join(W, "lab.db"); os.environ["DOCTOR_LAB_DB"] = LAB; os.environ["DOCTOR_NOW"] = "2026-12-27 09:00:00"
FAKE = types.ModuleType("lab_urine_later"); FAKE.B = {}; FAKE.CAND = set()
FAKE.bills = lambda c, lo: FAKE.B
FAKE.names = lambda c: {}
FAKE.candidates = lambda r, B, used, nm, honour_no=True: ["x"] if r["id"] in FAKE.CAND else []
sys.modules["lab_urine_later"] = FAKE
sys.path.insert(0, D); DC = importlib.import_module("doctor_core")
if not hasattr(DC, "check_urine"):
    ok("the doctor carries 'lab-urine'", False, "no check_urine"); fin()
t = DC.now()
def blind():
    try:
        DC.check_urine(t); return "read"
    except DC.Blind as b:
        return "Blind: %s" % b
ok("W01 no lab.db -> blind, said", blind().startswith("Blind") and "not there" in blind())
c = sqlite3.connect(LAB); c.execute("CREATE TABLE x (a)"); c.commit()
ok("W02 lab.db without the table -> blind, said", "lab_urine_wait is not in lab.db" in blind(), blind())
c.execute(sql); c.commit()
def row(**k):
    k.setdefault("bk0", "labpc|%d" % (len(c.execute("SELECT id FROM lab_urine_wait").fetchall()) + 1)); k.setdefault("ipd", "IP9")
    k.setdefault("day0", "2026-12-25"); k.setdefault("state", "open"); k.setdefault("at", "2026-12-25 10:00:00")
    c.execute("INSERT INTO lab_urine_wait (%s) VALUES (%s)" % (",".join(k), ",".join("?" * len(k))), tuple(k.values())); c.commit()
    return c.execute("SELECT MAX(id) FROM lab_urine_wait").fetchone()[0]
def run():
    items, _ = DC.check_urine(t); return {i["key"]: i for i in items}
ok("W03 an empty table -> nothing", run() == {}, run())
r1 = row(day0="2026-12-18", lab0="5")
ok("W04 open 9 days (past 7) -> S2 'open past window' naming row and day", run().get("open past window", {}).get("severity") == "S2" and "#%d" % r1 in run()["open past window"]["evidence"], run())
c.execute("UPDATE lab_urine_wait SET state='not_done' WHERE id=?", (r1,)); c.commit()
row(day0="2026-12-24", lab0="7", state="linked", bk1="labpc|b1", lab1="9", day1="2026-12-25", money="twice", link_at="2026-12-25 10:00:00")
ok("W05 money 'twice' -> S2 'twice' with the Lab Nos.", run().get("twice", {}).get("severity") == "S2" and "7→9" in run()["twice"]["evidence"], run())
row(day0="2026-12-20", lab0="11", state="linked", bk1="labpc|b2", lab1="12", day1="2026-12-21", money="check", link_at="2026-12-21 10:00:00")
row(day0="2026-12-26", lab0="13", state="linked", bk1="labpc|b3", lab1="14", day1="2026-12-26", money="check", link_at="2026-12-26 10:00:00")
ok("W06 'check' older than 3 days -> S3; a fresh 'check' is not named", run().get("check", {}).get("severity") == "S3" and "11→12" in run()["check"]["evidence"]
   and "13→14" not in run()["check"]["evidence"], run())
FAKE.B = {"labpc|b1": {"ipd": "IP9", "day": "2026-12-25"}, "labpc|b2": {"ipd": "IP7", "day": "2026-12-21"}, "labpc|b3": {"ipd": "IP9", "day": "2026-12-25"}}
k = run()
ok("W07 a later bill of another IPD, or dated before its booking -> S2 'wrong link' (rows named, no IPD printed)",
   k.get("wrong link", {}).get("severity") == "S2" and "IP7" not in k["wrong link"]["evidence"] and "IP9" not in k["wrong link"]["evidence"], k)
r9 = row(day0="2026-12-25", lab0="21")
FAKE.CAND = {r9}
k = run()
ok("W08 an open row with a later urine bill in its window and no link -> S2 'unlinked' (NK's own candidates())", k.get("unlinked", {}).get("severity") == "S2"
   and "#%d" % r9 in k["unlinked"]["evidence"], k)
FAKE.CAND = set(); r10 = row(day0="2026-12-27", lab0="22"); FAKE.CAND = {r10}
ok("W09 a row booked today is not yet judged unlinked", "unlinked" not in run(), run())
ok("W10 no IPD and no name in any evidence", not any(x in str(run()) for x in ("IP9", "IP7")))
del sys.modules["lab_urine_later"]; sys.modules["lab_urine_later"] = None
k = run()
ok("W11 NK's reader cannot be imported -> S3 'reader'; the SQL watches still read", "reader" in k and k["reader"]["severity"] == "S3" and "twice" in k, list(k))
sys.modules["lab_urine_later"] = FAKE
st = os.stat(LAB).st_mtime; run()
ok("W12 lab.db opened read-only: the file is not touched", os.stat(LAB).st_mtime == st)
ok("W13 the card names it", "'lab-urine':'NK urine done later'" in open(os.path.join(D, "doctor_core.py"), encoding="utf-8").read())
c.close(); fin()
