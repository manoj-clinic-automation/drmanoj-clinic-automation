#!/usr/bin/env python3
"""walk_reader_s1207.py -- kit S1207_LAB_REQ_NO: lab_reader.py's slip number (Labmate patient.Req_no -> bills.req_no)
walked on MADE-UP Labmate copies (no real patient, no real file).
python3 walk_reader_s1207.py <dir with lab_reader.py> [mutant] -> ok/RED lines, 'WALK p/t'.
Mutants (the control): notrack (req_no not a tracked bill field: a number typed later is missed), nofill (no fill from
bills.raw when the column is added), nonorm (8250.0 kept as '8250.0')."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import zipfile

TO = sys.argv[1]
MUT = sys.argv[2] if len(sys.argv) > 2 else ""
HERE = os.path.dirname(os.path.abspath(__file__))
RES = []
N = [0]


def ok(name, cond, why=""):
    RES.append(bool(cond))
    print("%s %s%s" % ("ok " if cond else "RED", name, "" if cond else " -- " + str(why)[:240]))


def sub(src, a, b):
    assert src.count(a) == 1, a[:70]
    return src.replace(a, b)


def fake_read(p, want):
    d = json.load(open(p))
    wl = {w.lower() for w in want}
    out = {k.lower(): {c.lower(): v for c, v in t.items()} for k, t in d.items() if k.lower() in wl}
    out["__schema__"] = {k: (max((len(v) for v in t.values()), default=0), list(t)) for k, t in d.items()}
    return out


def load(root, path):
    os.environ["LAB_HOME"] = root
    os.environ.pop("LAB_DB", None)
    src = open(path, encoding="utf-8").read()
    if path == NEW and MUT == "notrack":
        src = sub(src, '"cancelled", "type", "req_no")', '"cancelled", "type")')
    if path == NEW and MUT == "nofill":
        src = sub(src, "                c.executemany(\"UPDATE bills SET req_no=? WHERE source=? AND refno=?\", fill)\n", "")
    if path == NEW and MUT == "nonorm":
        src = sub(src, '"nan"):\n        return None\n    if re.fullmatch(r"\\d+\\.0+", s):\n        s = s.split(".")[0]\n    return s',
                  '"nan"):\n        return None\n    return s')
    N[0] += 1
    w = os.path.join(root, "_reader_walk_%d.py" % N[0])
    open(w, "w", encoding="utf-8").write(src)
    spec = importlib.util.spec_from_file_location("lab_reader_w%d" % N[0], w)
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    R.read_mdb = fake_read
    return R


def mdb(bills, reqcol=True):
    cols = ["refno", "date", "srlno", "name", "age", "sex", "company", "refby", "p_charge", "disc", "net", "receipt", "bal",
            "Oth_refno", "Cancel_patient", "type", "printed", "User_Id", "Machine_name"] + (["Req_no"] if reqcol else [])
    pt = {k: [] for k in cols}
    for ref, date, req in bills:
        for k, v in (("refno", float(ref)), ("date", date), ("srlno", ref[-1]), ("name", "MADE UP %s" % ref), ("age", "40 Y"),
                     ("sex", "M"), ("company", "LAB CASH"), ("refby", "DR MADEUP"), ("p_charge", "500"), ("disc", "0"),
                     ("net", "500"), ("receipt", "500"), ("bal", "0"), ("Oth_refno", ""), ("Cancel_patient", "False"),
                     ("type", "OPD"), ("printed", "No"), ("User_Id", "AAR"), ("Machine_name", "LABPC"), ("Req_no", req)):
            if k in pt:
                pt[k].append(v)
    return {"patient": pt, "resultvalue1": {"ID": [], "refno": [], "code": []}, "receipt": {"receiptno": []},
            "TEST": {"group": [], "subgroup": [], "Tgrpcod": [], "meas": []}}


def put(root, name, data):
    inc = os.path.join(root, "incoming")
    os.makedirs(inc, exist_ok=True)
    p = os.path.join(inc, name)
    m = name.split("_")
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("lab.mdb", json.dumps(data))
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


D1 = "2026-12-08 00:00:00"
NEW = os.path.join(TO, "lab_reader.py")
WAS = os.path.join(HERE, "was", "lab_reader.py")

# ---- 1. a fresh database: three ways Labmate gives Req. No
A = tempfile.mkdtemp(prefix="w1207a_")
put(A, "labpc_20261208_1000.zip", mdb([("101", D1, 8250.0), ("102", D1, None), ("103", D1, " 8251 "), ("104", D1, "")]))
R = load(A, NEW)
quiet(R.run, now_flag=True)
DB = os.path.join(A, "lab.db")
got = q(DB, "SELECT refno, req_no FROM bills ORDER BY refno")
ok("W1 the slip number kept as typed: 8250.0 (a number) -> '8250', ' 8251 ' -> '8251', empty and missing -> nothing",
   got == [("101", "8250"), ("102", None), ("103", "8251"), ("104", None)], got)

# ---- 2. a newer copy: the staff typed the slip number on bill 102 AFTER it first reached the server
put(A, "labpc_20261208_1015.zip", mdb([("101", D1, 8250.0), ("102", D1, 8252.0), ("103", D1, " 8251 "), ("104", D1, "")]))
quiet(R.run, now_flag=True)
got = q(DB, "SELECT req_no, json_extract(raw, '$.req_no') FROM bills WHERE refno='102'")
ch = q(DB, "SELECT refno, field, old, new, applied FROM bill_changes WHERE field='req_no'")
ok("W2 a slip number typed later is caught: bill 102 now carries 8252 and its raw copy is refreshed",
   got == [("8252", "8252.0")], got)
ok("W3 the late entry is logged as a change (field req_no, nothing -> 8252, applied) -- and only that one",
   ch == [("102", "req_no", None, "8252", 1)], ch)

# ---- 3. an older copy saying another number never overwrites the newer one
put(A, "labpc_20261208_0900.zip", mdb([("101", D1, 8299.0), ("102", D1, None), ("103", D1, " 8251 "), ("104", D1, "")]))
quiet(R.run, now_flag=True)
got = q(DB, "SELECT refno, req_no FROM bills WHERE refno IN ('101','102') ORDER BY refno")
ok("W4 an older live copy saying another number never overwrites: 101 stays 8250, 102 stays 8252 (the copy skipped)",
   got == [("101", "8250"), ("102", "8252")] and q(DB, "SELECT status FROM copies WHERE name='labpc_20261208_0900.zip'") == [("skipped",)],
   (got, q(DB, "SELECT name, status FROM copies")))

# ---- 4. the live database as it is today (made by the S1204 reader, no req_no column): the fill from raw, once
B = tempfile.mkdtemp(prefix="w1207b_")
put(B, "labpc_20261208_1000.zip", mdb([("201", D1, 8260.0), ("202", D1, None), ("203", D1, "8261")]))
OLD = load(B, WAS)
quiet(OLD.run, now_flag=True)
DBB = os.path.join(B, "lab.db")
cols0 = [r[1] for r in q(DBB, "PRAGMA table_info(bills)")]
snap = q(DBB, "SELECT source, refno, bill_date, name, net, raw, asof, copy FROM bills ORDER BY refno")
R = load(B, NEW)
quiet(R.report, DBB)
got = q(DBB, "SELECT refno, req_no FROM bills ORDER BY refno")
ok("W5 the S1204 database gains the column and is filled from what each bill's raw copy already holds",
   "req_no" not in cols0 and got == [("201", "8260"), ("202", None), ("203", "8261")], (cols0, got))
ok("W6 the fill changes nothing else on any bill and logs no change",
   q(DBB, "SELECT source, refno, bill_date, name, net, raw, asof, copy FROM bills ORDER BY refno") == snap
   and q(DBB, "SELECT COUNT(*) FROM bill_changes") == [(0,)], q(DBB, "SELECT COUNT(*) FROM bill_changes"))
c = sqlite3.connect(DBB)
c.execute("UPDATE bills SET raw=json_set(raw, '$.req_no', '9999') WHERE refno='202'")
c.commit()
c.close()
R = load(B, NEW)
quiet(R.report, DBB)
ok("W7 the fill runs once (the column already there: nothing re-filled)",
   q(DBB, "SELECT req_no FROM bills WHERE refno='202'") == [(None,)], q(DBB, "SELECT req_no FROM bills WHERE refno='202'"))
put(B, "labpc_20261208_1030.zip", mdb([("201", D1, 8260.0), ("202", D1, None), ("203", D1, "8261")]))
quiet(R.run, now_flag=True)
ok("W8 the next copy after the fill: no false change on bills whose number was filled from raw",
   q(DBB, "SELECT COUNT(*) FROM bill_changes WHERE field='req_no'") == [(0,)], q(DBB, "SELECT * FROM bill_changes"))

# ---- 5. a Labmate copy with no Req_no column at all (an old file)
put(A, "labpc_20240304_2026.zip", mdb([("901", "2024-03-04 00:00:00", None)], reqcol=False))
R = load(A, NEW)
rc, out = quiet(R.run, now_flag=True)
ok("W9 an old Labmate file with no Req_no column reads as before (no number, no error)",
   q(DB, "SELECT req_no FROM bills WHERE refno='901'") == [(None,)] and q(DB, "SELECT COUNT(*) FROM copies WHERE status='error'") == [(0,)],
   (q(DB, "SELECT name, status, note FROM copies"), out[-200:]))

# ---- 6. the report: counts only
rc, out = quiet(R.report, DB)
line = [x for x in out.splitlines() if "(S1207)" in x]
ok("W10 the report counts the slip numbers (filled, in a slip-book range, typed late) and never prints a number or a name",
   len(line) == 1 and "filled 3 of 5 bills" in line[0] and "in a slip-book range 3" in line[0]
   and "typed after the bill reached the server 1" in line[0] and "8250" not in out and "MADE UP" not in out, line or out[-300:])

# ---- 7. the undo: the S1204 reader reads a new copy with the column present
put(A, "labpc_20261208_1100.zip", mdb([("101", D1, 8250.0), ("102", D1, 8252.0), ("103", D1, " 8251 "), ("104", D1, ""),
                                       ("105", D1, 8253.0)]))
OLD = load(A, WAS)
quiet(OLD.run, now_flag=True)
r = (q(DB, "SELECT status FROM copies WHERE name='labpc_20261208_1100.zip'") or [(None,)])[0][0], \
    q(DB, "SELECT COUNT(*) FROM bills WHERE refno='105'")[0][0], q(DB, "SELECT req_no FROM bills WHERE refno='102'")[0][0]
ok("W11 the undo needs no database step: the S1204 reader (was/) reads a new copy with the column present and leaves it",
   r == ("read", 1, "8252"), r)
for d in (A, B):
    shutil.rmtree(d, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
