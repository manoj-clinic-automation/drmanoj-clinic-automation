#!/usr/bin/env python3
"""walk_s1650.py -- S1650_DOCTOR_LAB_LOCK on MADE-UP data only.
    walk_s1650.py <dir with doctor_core.py + code_bundle.py> <dir with NK's lab_collect.py (its CREATE TABLE is read from it)>
(1) 'lab-lock': a made-up lab.db in lab_reader.py's own copies shape; (2) 'lab-centre': lab_collect in NK's own shape (read from its
file); (3) the lab PC's morning (D1690, F-2460) through health_items; (4) code_bundle.py's gather() on a made-up root.
Last line: RESULT S1650 n/m."""
import importlib, os, re, shutil, sqlite3, sys, tempfile
D, NK = (os.path.abspath(x) for x in sys.argv[1:3])
W = tempfile.mkdtemp(prefix="w1650_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT S1650 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)

COPIES = ("CREATE TABLE IF NOT EXISTS copies (name TEXT PRIMARY KEY, source TEXT, bytes INTEGER, sha256 TEXT, first_seen TEXT,"
          " kind TEXT, status TEXT, read_at TEXT, seconds REAL, note TEXT)")          # lab_reader.py's own (S1487 copy, line 101)
src = open(os.path.join(NK, "lab_collect.py"), encoding="utf-8").read()
m = re.search(r'"(CREATE TABLE IF NOT EXISTS lab_collect .*?)",\s*\n\s*"CREATE UNIQUE INDEX', src, re.S)
LC = "".join(re.findall(r'"([^"]*)"', m.group(0).rsplit('"CREATE UNIQUE INDEX', 1)[0])) if m else None
ok("W00 NK's own CREATE TABLE lab_collect read from its file", bool(LC) and "cancelled_at" in LC, (LC or "")[:120])

LAB = os.path.join(W, "lab.db"); os.environ["DOCTOR_LAB_DB"] = LAB; os.environ["DOCTOR_NOW"] = "2026-12-27 13:50:00"
sys.path.insert(0, D); DC = importlib.import_module("doctor_core")
if not (hasattr(DC, "check_lab_lock") and hasattr(DC, "check_lab_centre") and hasattr(DC, "labpc_morning")):
    ok("the doctor carries 'lab-lock', 'lab-centre' and the lab PC's morning", False, "not in this file"); fin()
t = DC.now()
DC._busy_today = lambda t: 0
def blind(fn):
    try:
        fn(t); return "read"
    except DC.Blind as b:
        return "Blind: %s" % b
ok("L01 no lab.db -> blind, said", blind(DC.check_lab_lock).startswith("Blind") and "not there" in blind(DC.check_lab_lock))
c = sqlite3.connect(LAB); c.execute("PRAGMA journal_mode=WAL"); c.execute(COPIES); c.execute(LC); c.commit()
n = [0]
def cp(read_at, secs, status="read", kind="live"):
    n[0] += 1
    c.execute("INSERT INTO copies (name, kind, status, read_at, seconds) VALUES (?,?,?,?,?)", ("c%d" % n[0], kind, status, read_at, secs)); c.commit()
def lock():
    items, _ = DC.check_lab_lock(t); return {i["key"]: i for i in items}
ok("L02 no copy read today -> nothing", lock() == {}, lock())
cp("2026-12-27 08:01:00", 4.2); cp("2026-12-27 08:03:00", 0.6, "delta", "delta"); cp("2026-12-26 13:31:00", 41.0)
ok("L03 today's reads short, yesterday's long -> nothing", lock() == {}, lock())
cp("2026-12-27 13:32:10", 32.4)
k = lock()
ok("L04 a full read of 32.4 s today -> S2 'long lock' for NK with its time", k.get("long lock", {}).get("severity") == "S2" and k["long lock"]["project"] == "nk"
   and "32.4 s at 13:32" in k["long lock"]["evidence"] and "2 full copies read" in k["long lock"]["evidence"], k)
cp("2026-12-27 13:40:00", 18.0, "delta", "delta")
ok("L05 a delta over 15 s counts too", "2 read(s) today" in lock()["long lock"]["evidence"], lock())
cp("2026-12-27 13:45:00", 99.0, "error")
ok("L06 a failed read is not counted", "99.0" not in lock()["long lock"]["evidence"], lock())
DC._busy_today = lambda t: 3
ok("L07 three 'BUSY lab.db' answers today -> S3 'busy answers'", lock().get("busy answers", {}).get("severity") == "S3"
   and "3 'BUSY lab.db'" in lock()["busy answers"]["evidence"], lock())
DC._busy_today = lambda t: None
ok("L08 the journal not readable -> no busy finding, the rest read", "busy answers" not in lock() and "long lock" in lock(), lock())
real = DC.os.path.getsize
DC.os.path.getsize = lambda p: 70 * 1048576 if p.endswith("-wal") else real(p)
ok("L09 a 70 MB -wal -> S3 'wal large'", lock().get("wal large", {}).get("severity") == "S3", lock())
DC.os.path.getsize = real
ok("L10 no name, IPD or slip in any evidence (counts, seconds, times)", not re.search(r"IP\d|slip|name", str(lock())), lock())
st = os.stat(LAB).st_mtime; lock()
ok("L11 lab.db opened read-only: the file is not touched", os.stat(LAB).st_mtime == st)

def coll(day, kind="centre", state="here", cancelled=None):
    c.execute("INSERT INTO lab_collect (kind, day, state, cancelled_at, slip_no) VALUES (?,?,?,?,?)", (kind, day, state, cancelled, "8022")); c.commit()
    return c.execute("SELECT MAX(id) FROM lab_collect").fetchone()[0]
def cen():
    items, _ = DC.check_lab_centre(t); return {i["key"]: i for i in items}
ok("C01 no centre rows -> nothing", cen() == {}, cen())
coll("2026-12-27"); coll("2026-12-25"); coll("2026-12-20", cancelled="2026-12-21 10:00:00"); coll("2026-12-20", kind="home")
coll("2026-12-20", state="arrived")
ok("C02 today's, two days old, cancelled, a home row, an arrived row -> nothing", cen() == {}, cen())
r = coll("2026-12-24")
k = cen()
ok("C03 a centre slip 'on its way' for 3 days -> S2 'centre waiting' for NK naming the row", k.get("centre waiting", {}).get("severity") == "S2"
   and "#%d" % r in k["centre waiting"]["evidence"] and k["centre waiting"]["project"] == "nk", k)
ok("C04 no slip number in the evidence", "8022" not in str(cen()), cen())
c.execute("DROP TABLE lab_collect"); c.commit()
ok("C05 no lab_collect table -> blind, said", "lab_collect is not in lab.db" in blind(DC.check_lab_centre), blind(DC.check_lab_centre))
c.close()

row = dict(key="labpc", state="warn", label="Lab PC", detail="silent since 26-Dec 21:06 while the lab is open")
def H(heard, at):
    tt = DC.parse(at); d = {"health": {"checks": []}, "labpc": dict(row)}
    if heard is not None:
        d["labpc_heard"] = heard
    return [i["key"] for i in DC.health_items(d, DC.stamp(tt), tt)]
ok("H01 heard last night 21:06, now 08:15 -> no finding (D1690: not started yet)", H("2026-12-26 21:06:00", "2026-12-27 08:15:00") == [], H("2026-12-26 21:06:00", "2026-12-27 08:15:00"))
ok("H02 still not heard today at 10:45 -> the finding stands", H("2026-12-26 21:06:00", "2026-12-27 10:45:00") == ["labpc"])
ok("H03 heard today 07:50 then silent, now 09:30 -> the finding stands", H("2026-12-27 07:50:00", "2026-12-27 09:30:00") == ["labpc"])
ok("H04 no heartbeat time given -> judged as before", H(None, "2026-12-27 08:15:00") == ["labpc"])
ok("H05 health_items still takes two arguments (the old call shape)", [i["key"] for i in DC.health_items({"health": {"checks": []}, "labpc": dict(row)}, "x")] == ["labpc"])
DS = open(os.path.join(D, "doctor_core.py"), encoding="utf-8").read()
ok("H06 the rows door gives the heartbeat's own time", 'd["labpc_heard"]' in DS and "received_ist" in DS)
ok("K01 the card names both checks", "'lab-lock':'NK lab.db held long'" in DS and "'lab-centre':'NK centre samples on the way'" in DS)
ok("K02 both checks are in CHECKS", ("lab-lock", DC.check_lab_lock) in DC.CHECKS and ("lab-centre", DC.check_lab_centre) in DC.CHECKS)

R = os.path.join(W, "root_"); L = os.path.join(R, "root", "labdata")
for f, body in (("lab_reader.py", "print(1)\n"), ("drill_s1199.sh", "echo ok\n"), ("lab.db", "x"), ("lab.db-wal", "x"), ("state.json", "{}"),
                ("notes.txt", "x"), ("lab_config.py", "A=1\n"), ("incoming/a.py", "x=1\n"), ("keep/b.py", "x=1\n"), ("lab_reader.py.bak_S1", "x")):
    p = os.path.join(L, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(body)
os.makedirs(os.path.join(R, "root", "finance"), exist_ok=True); open(os.path.join(R, "root", "finance", "finance_app.py"), "w").write("x=1\n")
os.environ["ROOT"] = R
CB = importlib.import_module("code_bundle")
got = [rel for rel, _ in CB.gather()[0] if rel.startswith("root/labdata/")]
ok("B01 the bundle gathers /root/labdata/*.py and *.sh", sorted(got) == ["root/labdata/drill_s1199.sh", "root/labdata/lab_reader.py"], got)
ok("B02 never lab.db, its -wal, json/txt, a config, a .bak, or a sub-folder", not [g for g in got if re.search(r"\.db|json|txt|config|bak|incoming|keep", g)], got)
last = CB.SOURCES[-1]
ok("B03 one new entry at the end, top level only", last[0] == "root/labdata" and last[2] is False and len(CB.SOURCES) == 30, (last, len(CB.SOURCES)))
fin()
