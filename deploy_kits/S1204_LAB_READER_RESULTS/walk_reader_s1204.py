#!/usr/bin/env python3
"""walk_reader_s1204.py -- kit S1204_LAB_READER_RESULTS: lab_reader.py (part 3) walked on MADE-UP Labmate copies (no real
patient, no real file), in the column shapes PROVEN on the live copy by j_prove_S665 (09-Dec 08:43).
python3 walk_reader_s1204.py <dir with lab_reader.py + lab_state_export.py> [mutant] -> ok/RED lines, 'WALK p/t'.
Mutants (the control): nogone (a row gone from Labmate deleted here), older (an older file overwrites newer results),
nounit (no unit), archlog (an archive file's activity log read), noonce (the fill every pass), pairkey (results keyed
bill + test: a test twice on one bill loses a line), noexport (lm_activity not in the nightly)."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

TO = sys.argv[1]
MUT = sys.argv[2] if len(sys.argv) > 2 else ""
RES = []
READS = []


def ok(name, cond, why=""):
    RES.append(bool(cond))
    print("%s %s%s" % ("ok " if cond else "RED", name, "" if cond else " -- " + str(why)[:240]))


def sub(src, a, b):
    assert src.count(a) == 1, a[:70]
    return src.replace(a, b)


def load_reader(root):
    os.environ["LAB_HOME"] = root
    os.environ.pop("LAB_DB", None)
    src = open(os.path.join(TO, "lab_reader.py"), encoding="utf-8").read()
    if MUT == "nogone":
        src = sub(src, 'c.execute("UPDATE lm_activity SET gone_at=? WHERE source=? AND id=?", (at, source, aid))',
                  'c.execute("DELETE FROM lm_activity WHERE source=? AND id=?", (source, aid))')
    if MUT == "older":
        src = sub(src, "            if held is not None and asof < held[1]:\n                continue",
                  "            if False:\n                continue")
    if MUT == "nounit":
        src = sub(src, "        if code and u:\n            out[code] = u", "        pass")
    if MUT == "archlog":
        src = sub(src, "    if lm is not None and live:", "    if lm is not None:")
        src = sub(src, "                data = read_mdb(dest, WANT if live else WANT[:4])\n                os.remove(dest)",
                  "                data = read_mdb(dest, WANT)\n                os.remove(dest)")
    if MUT == "noonce":
        src = sub(src, "    if held == PART3_RULE:\n        return None\n    todo = []", "    todo = []")
    if MUT == "pairkey":
        src = sub(src, "PRIMARY KEY (source, refno, rid));\nCREATE INDEX IF NOT EXISTS lm_results_code",
                  "rid2 TEXT, PRIMARY KEY (source, refno, code));\nCREATE INDEX IF NOT EXISTS lm_results_code")
    path = os.path.join(root, "_lab_reader_walk.py")
    open(path, "w", encoding="utf-8").write(src)
    spec = importlib.util.spec_from_file_location("lab_reader_%d" % len(READS), path)
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)

    def fake_read(p, want):
        READS.append(tuple(want))
        d = json.load(open(p))
        wl = {w.lower() for w in want}
        out = {k.lower(): {c.lower(): v for c, v in t.items()} for k, t in d.items() if k.lower() in wl}
        out["__schema__"] = {k: (max((len(v) for v in t.values()), default=0), list(t)) for k, t in d.items()}
        return out
    R.read_mdb = fake_read
    return R


def mdb(bills, results, acts, receipts=()):
    pt = {k: [] for k in ("refno", "date", "srlno", "name", "age", "sex", "company", "refby", "p_charge", "disc", "net",
                          "receipt", "bal", "Oth_refno", "Cancel_patient", "type", "printed", "ReportPrintDatetime",
                          "ReportRePrintDatetime", "ReportingDateTime", "DeliveryDateTime", "User_Id", "Machine_name")}
    for ref, date, pr, rp in bills:
        for k, v in (("refno", float(ref)), ("date", date), ("srlno", "1"), ("name", "MADE UP %s" % ref), ("age", "40 Y"),
                     ("sex", "M"), ("company", "LAB CASH"), ("refby", "DR MADEUP"), ("p_charge", "500"), ("disc", "0"),
                     ("net", "500"), ("receipt", "500"), ("bal", "0"), ("Oth_refno", ""), ("Cancel_patient", "False"),
                     ("type", "OPD"), ("printed", "Yes" if pr else "No"), ("ReportPrintDatetime", pr),
                     ("ReportRePrintDatetime", rp), ("ReportingDateTime", "2026-12-01 11:00:00"),
                     ("DeliveryDateTime", "2026-12-01 18:00:00"), ("User_Id", "AAR"), ("Machine_name", "LABPC")):
            pt[k].append(v)
    rv = {k: [] for k in ("ID", "refno", "code", "value1", "NormalValFrom", "NormalValTo", "REP_DATE_TIME", "User_Id",
                          "Print_rep", "BookingTestCode")}
    for rid, ref, code, val, rep in results:
        for k, v in (("ID", rid), ("refno", float(ref)), ("code", code), ("value1", val), ("NormalValFrom", "12"),
                     ("NormalValTo", "16"), ("REP_DATE_TIME", rep), ("User_Id", "AAR"), ("Print_rep", "Y"),
                     ("BookingTestCode", "")):
            rv[k].append(v)
    lm = {k: [] for k in ("ID", "date", "srlno", "refno", "p_charge", "disc", "net", "receipt", "bal", "M_time", "M_Date",
                          "Title", "name", "sex", "refby", "re_ported", "printed", "Use_Id", "Machine_name", "Act_flag",
                          "booked_test")}
    for aid, ref, act, net in acts:
        for k, v in (("ID", aid), ("date", "2026-12-01 00:00:00"), ("srlno", 1), ("refno", float(ref)), ("p_charge", "1,500.0"),
                     ("disc", "0"), ("net", net), ("receipt", "0"), ("bal", net), ("M_time", "1899-12-30 10:%02d:00" % aid),
                     ("M_Date", "2026-12-01 00:00:00"), ("Title", "MR."), ("name", "MADE UP"), ("sex", "M"),
                     ("refby", "DR MADEUP"), ("re_ported", "No"), ("printed", "No"), ("Use_Id", "AAR"),
                     ("Machine_name", "LABPC"), ("Act_flag", act), ("booked_test", "HB")):
            lm[k].append(v)
    rc = {k: [] for k in ("ID", "receiptno", "receiptdate", "refno", "receipt1", "mode", "Cancelflag", "User_Id")}
    for i, (no, ref, amt, who, canc) in enumerate(receipts):
        for k, v in (("ID", i + 1), ("receiptno", float(no)), ("receiptdate", "2026-12-01 10:00:00"), ("refno", float(ref)),
                     ("receipt1", amt), ("mode", "8"), ("Cancelflag", "Y" if canc else ""), ("User_Id", who)):
            rc[k].append(v)
    test = {"group": ["G01", "G01"], "subgroup": ["S01", "S01"], "Tgrpcod": ["T01", "T02"], "meas": ["gm/dl", ""],
            "Desc": ["HAEMOGLOBIN", "ESR"], "Shortname": ["HB", "ESR"]}
    return {"patient": pt, "resultvalue1": rv, "Lab_moniter": lm, "receipt": rc, "TEST": test}


def put(root, name, data):
    inc = os.path.join(root, "incoming")
    os.makedirs(inc, exist_ok=True)
    p = os.path.join(inc, name)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("lab.mdb", json.dumps(data))
        m = name.split("_")                                   # the .mdb's own time, as the lab PC's SNAPSHOT.txt gives it
        z.writestr("SNAPSHOT.txt", json.dumps({"files": [{"name": "lab.mdb", "modified": "%s-%s-%sT%s:%s:00" % (
            m[1][:4], m[1][4:6], m[1][6:8], m[2][:2], m[2][2:4])}]}))
    ip = os.path.join(inc, "snapshots.json")
    idx = json.load(open(ip)) if os.path.exists(ip) else {}
    idx[name] = {"bytes": os.path.getsize(p), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()}
    json.dump(idx, open(ip, "w"))


def quiet(f, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = f(*a, **k)
    return rc, buf.getvalue()


def q(db, sql, *a):
    c = sqlite3.connect(db)
    r = c.execute(sql, a).fetchall()
    c.close()
    return r


def bills_md5(db):
    return hashlib.md5(json.dumps(q(db, "SELECT source, refno, net, asof, copy FROM bills ORDER BY refno")).encode()).hexdigest()


LIVE1 = mdb([("101", "2026-12-01 00:00:00", "2026-12-01 12:00:00", None), ("102", "2026-12-01 00:00:00", None, None)],
            [(1, "101", "G01S01T01", "13.5", "2026-12-01 11:30:00"), (2, "101", "G01S01T02", "22", "(Not Reported)"),
             (3, "101", "G01S01T01", "13.9", "2026-12-01 11:40:00"), (4, "102", "G01S01T01", "", None)],
            [(1, "101", "A", "1,500.0"), (2, "101", "P", "1,500.0"), (3, "102", "A", "500")],
            [(5001, "101", "1,500.0", "AAR", False), (5002, "102", "500.0", "BHA", True)])
LIVE2 = mdb([("101", "2026-12-01 00:00:00", "2026-12-01 12:00:00", "2026-12-02 09:00:00"),
             ("102", "2026-12-01 00:00:00", None, None), ("103", "2026-12-02 00:00:00", None, None)],
            [(1, "101", "G01S01T01", "13.5", "2026-12-01 11:30:00"), (2, "101", "G01S01T02", "25", "2026-12-02 08:00:00"),
             (3, "101", "G01S01T01", "13.9", "2026-12-01 11:40:00"), (4, "102", "G01S01T01", "", None),
             (9, "103", "G01S01T01", "11", None)],
            [(1, "101", "A", "1,200.0"), (3, "102", "A", "500"), (4, "103", "A", "300")],
            [(5001, "101", "1,500.0", "AAR", False), (5002, "102", "500.0", "BHA", True)])
ARCH = mdb([("101", "2024-03-04 00:00:00", None, None)],
           [(1, "101", "G01S01T01", "9.9", "2024-03-04 10:00:00")], [(77, "101", "X", "1")])

# ---- 1. a fresh read of a live copy + an archive copy whose bill number repeats
A = tempfile.mkdtemp(prefix="w1204a_")
put(A, "labpc_20261201_1300.zip", LIVE1)
put(A, "labpc_20240304_2026.zip", ARCH)
R = load_reader(A)
quiet(R.run, now_flag=True)
DB = os.path.join(A, "lab.db")
res = q(DB, "SELECT refno, rid, code, value, unit, reported, rep_note, login FROM lm_results ORDER BY refno, rid")
ok("W1 every result line kept by Labmate's own line ID -- the same test twice on one bill keeps both lines",
   [r[:4] for r in res] == [("101", "1", "G01S01T01", "13.5"), ("101", "2", "G01S01T02", "22"),
                           ("101", "3", "G01S01T01", "13.9"), ("102", "4", "G01S01T01", None)], res)
ok("W2 the unit from TEST (group+subgroup+Tgrpcod -> meas); a test with no unit in Labmate stays blank",
   [r[4] for r in res] == ["gm/dl", None, "gm/dl", "gm/dl"], [r[4] for r in res])
ok("W3 a reported time kept as a time; Labmate's note '(Not Reported)' kept as a note, never as a time; the login kept",
   res[0][5:] == ("2026-12-01 11:30:00", None, "AAR") and res[1][5:7] == (None, "(Not Reported)"), res[:2])
ok("W4 an older ARCHIVE file never overwrites the newer file's results for the same bill number (101 = 2026's lines)",
   q(DB, "SELECT COUNT(*) FROM lm_results WHERE value='9.9'") == [(0,)], q(DB, "SELECT * FROM lm_results WHERE value='9.9'"))
rep = q(DB, "SELECT refno, printed, first_print, last_reprint, reporting, promised, login, pc FROM lm_report ORDER BY refno")
ok("W5 per bill: printed, first print, last reprint, reporting, promised, login, PC",
   rep == [("101", "Yes", "2026-12-01 12:00:00", None, "2026-12-01 11:00:00", "2026-12-01 18:00:00", "AAR", "LABPC"),
           ("102", "No", None, None, "2026-12-01 11:00:00", "2026-12-01 18:00:00", "AAR", "LABPC")], rep)
act = q(DB, "SELECT id, at, login, pc, act, refno, net FROM lm_activity ORDER BY id")
ok("W6 the activity log: every row by Labmate's ID, its time (date + time of day), login, PC, action, bill, money as numbers",
   act == [(1, "2026-12-01 10:01:00", "AAR", "LABPC", "A", "101", 1500.0), (2, "2026-12-01 10:02:00", "AAR", "LABPC", "P", "101", 1500.0),
           (3, "2026-12-01 10:03:00", "AAR", "LABPC", "A", "102", 500.0)], act)
ok("W7 an ARCHIVE file's activity log is never read (its IDs are another file's)",
   q(DB, "SELECT COUNT(*) FROM lm_activity WHERE act='X'") == [(0,)], q(DB, "SELECT * FROM lm_activity WHERE act='X'"))
ru = q(DB, "SELECT receiptno, refno, amount, login, cancelled FROM lm_receipt_user ORDER BY receiptno")
ok("W8 each receipt with its login and whether it was cancelled",
   ru == [("5001", "101", 1500.0, "AAR", 0), ("5002", "102", 500.0, "BHA", 1)], ru)

# ---- 2. a newer live copy: one bill's results change, a log row is gone, another altered, new rows arrive
before_102 = q(DB, "SELECT * FROM lm_results WHERE refno='102'")
put(A, "labpc_20261202_1000.zip", LIVE2)
quiet(R.run, now_flag=True)
res = q(DB, "SELECT refno, rid, value, reported FROM lm_results ORDER BY refno, rid")
ok("W9 a newer copy: bill 101's changed line replaced with the bill's lines; bill 102 unchanged; bill 103 added",
   ("101", "2", "25", "2026-12-02 08:00:00") in res and ("103", "9", "11", None) in res and len(res) == 5
   and [r[:13] for r in q(DB, "SELECT * FROM lm_results WHERE refno='102'")] == [r[:13] for r in before_102], res)
ok("W10 the last reprint taken from the newer copy",
   q(DB, "SELECT last_reprint FROM lm_report WHERE refno='101'") == [("2026-12-02 09:00:00",)], q(DB, "SELECT * FROM lm_report"))
g = q(DB, "SELECT id, act, net, gone_at IS NOT NULL, altered_at IS NOT NULL FROM lm_activity ORDER BY id")
ok("W11 a log row gone from Labmate is KEPT here and marked gone; an altered row keeps its first values, marked altered; "
   "a new row added", g == [(1, "A", 1500.0, 0, 1), (2, "P", 1500.0, 1, 0), (3, "A", 500.0, 0, 0), (4, "A", 300.0, 0, 0)], g)

# ---- 3. an older database (before S1204): the one-time fill, once, no bill touched
B = tempfile.mkdtemp(prefix="w1204b_")
put(B, "labpc_20261201_1300.zip", LIVE1)
put(B, "labpc_20240304_2026.zip", ARCH)
R = load_reader(B)
quiet(R.run, now_flag=True)
DBB = os.path.join(B, "lab.db")
c = sqlite3.connect(DBB)
for t in ("lm_results", "lm_results_ref", "lm_report", "lm_activity", "lm_receipt_user"):
    c.execute("DROP TABLE %s" % t)
c.execute("DELETE FROM settings WHERE k='part3_rule'")
c.commit()
c.close()
b0 = bills_md5(DBB)
R = load_reader(B)
n0 = len(READS)
rc, out = quiet(R.run, now_flag=True)
ok("W12 an older database: the one-time fill reads the newest live copy and the archive copy; the tables filled",
   "filled from 2 copy(ies)" in out and q(DBB, "SELECT COUNT(*) FROM lm_results") == [(4,)]
   and q(DBB, "SELECT COUNT(*) FROM lm_activity") == [(3,)] and q(DBB, "SELECT COUNT(*) FROM lm_report") == [(2,)]
   and q(DBB, "SELECT COUNT(*) FROM lm_receipt_user") == [(2,)], (out[-200:], q(DBB, "SELECT COUNT(*) FROM lm_results")))
ok("W13 the fill changes no bill, and reads no activity log from the archive copy",
   bills_md5(DBB) == b0 and all("lab_moniter" not in w for w in READS[n0:] if "patient" in w and len(w) == 4),
   (READS[n0:], bills_md5(DBB), b0))
n1 = len(READS)
rc, out = quiet(R.run, now_flag=True)
ok("W14 the fill runs once", len(READS) == n1 and "filled from" not in out, (len(READS) - n1, out[-120:]))

# ---- 4. counts-only report, the nightly, the undo
rc, out = quiet(R.report, DB)
ok("W15 the report counts results, reports, activity (gone / altered) and receipts by login -- no name",
   "results (S1204): lines 5 . bills 3" in out and "activity (S1204): rows 4 . gone from Labmate 1 . altered 1" in out
   and "receipts by login (S1204): AAR 1 . BHA 1" in out and "MADE UP" not in out, out[out.find("results (S1204)"):])
exp = os.path.join(TO, "lab_state_export.py")
xsrc = open(exp, encoding="utf-8").read()
if MUT == "noexport":
    xsrc = sub(xsrc, '        "lm_activity")', '        )')
xp = os.path.join(A, "_export_walk.py")
open(xp, "w", encoding="utf-8").write(xsrc)
c = sqlite3.connect(DB)
c.execute("CREATE TABLE IF NOT EXISTS admissions (id INTEGER)")
c.commit()
c.close()
env = dict(os.environ, LAB_HOME=A, LAB_DB=DB)
e1 = subprocess.run([sys.executable, "-B", xp, "run"], capture_output=True, text=True, env=env)
st = os.path.join(A, "state", "lab_state.db")
kept = q(st, "SELECT COUNT(*) FROM lm_activity") if os.path.exists(st) and \
    q(st, "SELECT COUNT(*) FROM sqlite_master WHERE name='lm_activity'") == [(1,)] else None
nores = os.path.exists(st) and q(st, "SELECT COUNT(*) FROM sqlite_master WHERE name IN ('lm_results','lm_report','bills')") == [(0,)]
e2 = subprocess.run([sys.executable, "-B", xp, "check", st], capture_output=True, text=True, env=env)
ok("W16 the nightly carries the activity log (all 4 rows, gone and altered marks kept); results and bills stay out "
   "(rebuilt from Labmate's copies); its check passes", e1.returncode == 0 and kept == [(4,)] and nores and e2.returncode == 0,
   (e1.stdout[-160:], e1.stderr[-160:], kept, nores, e2.stdout[-120:]))
WAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "was")
r2 = None
if os.path.isfile(os.path.join(WAS, "lab_reader.py")):
    put(A, "labpc_20261203_0900.zip", mdb([("101", "2026-12-01 00:00:00", None, None), ("102", "2026-12-01 00:00:00", None, None),
                                           ("103", "2026-12-02 00:00:00", None, None), ("104", "2026-12-03 00:00:00", None, None)],
                                          [(11, "104", "G01S01T01", "12", None)], []))
    spec = importlib.util.spec_from_file_location("lab_reader_was", os.path.join(WAS, "lab_reader.py"))
    OLD = importlib.util.module_from_spec(spec)
    os.environ["LAB_HOME"] = A
    spec.loader.exec_module(OLD)
    OLD.read_mdb = R.read_mdb
    quiet(OLD.run, now_flag=True)
    r2 = (q(DB, "SELECT status FROM copies WHERE name='labpc_20261203_0900.zip'") or [(None,)])[0][0], \
        q(DB, "SELECT COUNT(*) FROM bills WHERE refno='104'")[0][0], q(DB, "SELECT COUNT(*) FROM lm_activity")[0][0]
ok("W17 the undo needs no database step: the S1202 reader (was/) reads a new copy with the new tables present, which "
   "it leaves as they are", r2 == ("read", 1, 4), r2)
for d in (A, B):
    shutil.rmtree(d, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
