#!/usr/bin/env python3
"""walk_s1548.py NEW_DIR FINANCE_DIR WA_DIR DB_COPY -- S1548's walk: a made-up consultation report taken by the real docterz_pickup.take() on a COPY of the database, twice
in a day; the console's own top-up on a made-up console; the evening lines before and after. Nobody real in it. Prints WALK n/m; exit 1 on any red."""
import datetime as dt, json, os, shutil, sqlite3, sys, tempfile   # noqa: E401
new, fin, wa, db = [os.path.abspath(x) for x in sys.argv[1:5]]
T = tempfile.mkdtemp(prefix="w1548_")
os.environ.update(FINANCE_DB=db, EVCHK_SPAWN="0", NEW_NAMES_SPAWN="0", AAJ_DUTIES_JSON=new + "/aaj_duties.json", S1548_OFF=T + "/off", DOCTERZ_EXPORT_STORE=T + "/store")
sys.path[:0] = [new, fin]
import docterz_pickup as DP   # noqa: E402
import new_names as NN   # noqa: E402
DP.STORE = T + "/store"
n = bad = 0
def ok(name, c, got=""):
    global n, bad
    n += 1
    if not c:
        bad += 1; print("  RED %s %s" % (name, got))   # noqa: E702
con = sqlite3.connect(db); con.row_factory = sqlite3.Row   # noqa: E702
D = "2031-03-05"                                   # a Wednesday nobody has data on
A, B, C, OLD, NOID = "990001", "990002", "990003", "990004", "990005"
def csvf(rows):
    h = "Sr No,Consultation Date,Patient UID,Clinic Specific Id,Patient Name,Mobile,Mode Of Payment,Amount collected\n"
    return ("Made-up clinic\n" * 0 + h + "".join("%d,05-03-2031,%s,%s,%s,%s,Cash,500\n" % (i + 1, u, c, nm, m) for i, (u, c, nm, m) in enumerate(rows))).encode()
def slip(c, at, isnew=1, no=[80000]):
    no[0] += 1
    con.execute("INSERT INTO slip (series,slip_no,day,clinic_id,no_id_name,is_new,name_seen,state,logged_by,logged_at,updated_by,updated_at) VALUES ('opd',?,?,?,'',?,'','ok','w',?,'w',?)", (no[0], D, c, isnew, D + " " + at, D + " " + at))
    con.commit()
def take(raw, at, fid):
    DP.now = lambda: dt.datetime.fromisoformat(D + "T" + at)
    u = dt.datetime.fromisoformat(D + "T" + at) - dt.timedelta(hours=5, minutes=30)
    r = DP.take(con, dict(id=fid, name="x.csv", modifiedTime=u.strftime("%Y-%m-%dT%H:%M:%S.000Z")), raw)
    return con.execute("SELECT id FROM docterz_export WHERE drive_id=?", (fid,)).fetchone()[0], r[3]
def ref(c):
    return con.execute("SELECT * FROM patient_ref WHERE clinic_id=?", (c,)).fetchone()
P1, P2, P3, P4 = ("9" + "%09d" % i for i in (11, 22, 33, 44))   # made up at run time: no number is written in this file
con.execute("INSERT INTO patient_ref (clinic_id,name,mobile,phone_last4,first_seen,last_seen) VALUES (?,?,?,?,?,?)", (OLD, "Old Name", P4, P4[-4:], "2030-01-01", "2030-01-01"))
con.execute("INSERT INTO patient_ref (clinic_id,name,first_seen) VALUES (?,'',?)", (C, D)); con.commit()   # noqa: E702
slip(A, "10:00:00"); slip(C, "10:10:00"); slip(OLD, "10:20:00", 0)   # noqa: E702
row1 = [("UIDAAAAA1", A + ".0", "Asha  Made", "91" + P1), ("UIDCCCCC3", C, "Chand Made", P3), ("UIDOLDDD4", OLD, "Changed Name", P1), ("", NOID, "No Uid", P2)]
i1, st = take(csvf(row1), "13:00:00", "w1")
ok("the afternoon report is taken", st == "current", st)
ok("run by its number", NN.main(["--export", str(i1), "--db", db]) == 0)
a = ref(A)
ok("a new patient is on the list: name, mobile, day", a and a["name"] == "Asha Made" and a["mobile"] == P1 and a["phone_last4"] == P1[-4:] and a["last_seen"] == D, dict(a) if a else a)
ok("an ID known without a name or number gets both", ref(C)["name"] == "Chand Made" and ref(C)["mobile"] == P3)
ok("an old patient's name and number are not touched", ref(OLD)["name"] == "Old Name" and ref(OLD)["mobile"] == P4)
ok("a row that is not a patient's is left out", ref(NOID) is None)
s = {r["clinic_id"]: r["name_seen"] for r in con.execute("SELECT clinic_id,name_seen FROM slip WHERE day=?", (D,))}
ok("the new patients' slips carry the names", s[A] == "Asha Made" and s[C] == "Chand Made" and s[OLD] == "", s)
b4 = con.total_changes; NN.main(["--export", str(i1), "--db", db])   # noqa: E702
ok("run again: nothing twice", con.execute("SELECT COUNT(*) FROM patient_ref WHERE clinic_id=?", (A,)).fetchone()[0] == 1)
slip(B, "15:00:00")
i2, st = take(csvf(row1 + [("UIDBBBBB2", B, "Bela Made", P2)]), "15:30:00", "w2")
NN.main(["--export", str(i2), "--db", db])
ok("a second report the same day brings the later patient", st == "current" and ref(B)["name"] == "Bela Made")
ok("two people under one ID: neither", NN.read(csvf([("UIDAAAAA1", "990009", "One", P1), ("UIDBBBBB2", "990009", "Two", P2)]), DP.parse_date) == [])
try:
    NN.read(b"Consultation Date,Mode Of Payment\n05-03-2031,Cash\n", DP.parse_date); ok("a report without the name columns is refused", False)   # noqa: E702
except ValueError:
    ok("a report without the name columns is refused", True)
ok("a copy never starts the console's builder", os.path.realpath(NN.LIVE_DB) != os.path.realpath(db))
open(T + "/off", "w").close(); con.execute("DELETE FROM patient_ref WHERE clinic_id=?", (B,)); con.commit()   # noqa: E702
NN.main(["--export", str(i2), "--db", db]); ok("switched off: nothing", ref(B) is None); os.unlink(T + "/off")   # noqa: E702
NN.main(["--export", str(i2), "--db", db])
at = lambda h, m: dt.datetime(2031, 3, 5, h, m)   # noqa: E731
NN.BUILD_LOCK, NN.BUILD_LOG, NN.CONSOLE_OFF = T + "/lock", T + "/log", T + "/coff"
NN.BUILD = [sys.executable, "-c", "print('BUILT')"]; NN.now = lambda: at(13, 2)   # noqa: E702
ok("the builder is started between its own runs", "exit 0" in NN.build(at(13, 2)) and "BUILT" in open(T + "/log").read())
ok("its own ten-minute run is left alone", "ten-minute" in NN.build(at(13, 8)) and "ten-minute" in NN.build(at(13, 10)) and "ten-minute" in NN.build(at(23, 30)))
import fcntl   # noqa: E402
fh = open(T + "/lock", "a"); fcntl.flock(fh, fcntl.LOCK_EX); ok("a reading that is running is not doubled", "running" in NN.build(at(13, 2), wait=0)); fh.close()   # noqa: E702
# ---- take() starts it, for a consultation report alone
calls = []; DP._s1548_names = lambda c, f: calls.append(f["id"])   # noqa: E702
take(csvf(row1 + [("UIDBBBBB2", B, "Bela Made", P2), ("UIDEEEEE5", "990006", "Esha Made", "")]), "15:40:00", "w3")
take(csvf(row1 + [("UIDBBBBB2", B, "Bela Made", P2), ("UIDEEEEE5", "990006", "Esha Made", "")]), "15:45:00", "w4")
ok("each new report starts it; the same bytes again do not", calls == ["w3"], calls)
# ---- the console's list
import importlib.util   # noqa: E402
def load(p, name):
    sp = importlib.util.spec_from_file_location(name, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m   # noqa: E702
sys.path.insert(0, wa)
PC = load(new + "/portal_console.py", "pc_new")
cc = sqlite3.connect(":memory:"); cc.execute("CREATE TABLE patients (phone10 TEXT, name TEXT, diagnosis TEXT, age TEXT, gender TEXT, last_visit TEXT, patient_uid TEXT, clinic_id TEXT)")   # noqa: E702
cc.execute("INSERT INTO patients VALUES (?,'Family Name','','','','','','1')", (P3,))
m = PC.top_up_patients(cc, db, D)
g = {r[0]: r[1] for r in cc.execute("SELECT phone10,name FROM patients")}
ok("the console gets today's new numbers by name", g.get(P1) == "Asha Made" and g.get(P2) == "Bela Made" and m["added"] == 2, (m, len(g)))
ok("a number it already holds keeps its own", g[P3] == "Family Name" and cc.execute("SELECT COUNT(*) FROM patients WHERE phone10=?", (P3,)).fetchone()[0] == 1)
ok("an old patient is not pulled in", P4 not in g)
ok("no database: the build goes on", PC.top_up_patients(cc, T + "/none.db", D)["found"] is False)
# ---- the evening's lines
import types   # noqa: E402
import reception_home as RH   # noqa: E402
import cover as CV   # noqa: E402
ok("Alisha's evening: the afternoon report is not the evening's, a slip came after 15:45", [slip("990007", "18:00:00"), RH.night_reports(con, D)["consultation"]][1] is False)
W = CV.Work(con, dt.datetime.fromisoformat(D + "T20:10"))
ok("the cover's line says two are waiting", W.docterz() == 2, W.docterz())
J = {d["id"]: d["sql"] for d in json.load(open(new + "/aaj_duties.json"))["extra"] if d.get("kind") == "sql"}
def q(i, now):
    d, h = now.split(" ")
    x = J[i].replace("strftime('%H','now','localtime')", "'%s'" % h).replace("'now','localtime'", "'%s'" % d)
    return con.execute(x).fetchone()[0]
ok("Aaj ka kaam at 20:00: both waiting", q("reception.night_exports", D + " 20") == 2, q("reception.night_exports", D + " 20"))
ok("next morning: the report is still asked for", q("reception.docterz_consultation", "2031-03-06 08") == 1)
last = csvf(row1 + [("UIDBBBBB2", B, "Bela Made", P2), ("UIDEEEEE5", "990006", "Esha Made", ""), ("UIDFFFFF6", "990007", "Faiz Made", "")])
take(last, "20:50:00", "w5")
ok("the evening's report: done on all three", RH.night_reports(con, D)["consultation"] and q("reception.night_exports", D + " 21") == 1 and q("reception.docterz_consultation", "2031-03-06 08") == 0)
con.execute("DELETE FROM docterz_export WHERE drive_id='w5'"); con.execute("UPDATE docterz_export SET status='current' WHERE drive_id='w3'"); con.commit()   # noqa: E702
take(csvf(row1 + [("UIDBBBBB2", B, "Bela Made", P2), ("UIDEEEEE5", "990006", "Esha Made", "")]), "20:55:00", "w6")
ok("the same report exported again in the evening counts", RH.night_reports(con, D)["consultation"] and q("reception.night_exports", D + " 21") == 1 and q("reception.docterz_consultation", "2031-03-06 08") == 0)
con.execute("DELETE FROM docterz_export WHERE drive_id='w6'"); con.execute("DELETE FROM slip WHERE clinic_id='990007'"); con.commit()   # noqa: E702
ok("a half day (no slip after it) keeps its afternoon report", RH.night_reports(con, D)["consultation"] and q("reception.docterz_consultation", "2031-03-06 08") == 0)
import aaj_kaam as AK   # noqa: E402
rd = types.SimpleNamespace(now=dt.datetime.fromisoformat(D + "T20:10"), today=dt.date.fromisoformat(D), raw=con, con=con, names={})
con.execute("INSERT INTO docterz_export (drive_id,drive_mtime,md5,kind,business_date,rows,status,taken_at,due_to) VALUES ('wf','x','x','followup',?,3,'current',?,'2031-04-01')", (D, D + " 20:00:00")); con.commit()   # noqa: E702
half = AK._exports_confirmed(rd); slip("990008", "18:30:00")   # noqa: E702
ok("'dono report aa gayi' is not said on an afternoon report", half and AK._exports_confirmed(rd) is None, half)
print("WALK %d/%d" % (n - bad, n)); con.close(); shutil.rmtree(T, ignore_errors=True)   # noqa: E702
sys.exit(1 if bad else 0)
