#!/usr/bin/env python3
"""walk_reader_s1210.py -- kit S1210_LAB_CLINIC_ID: lab_reader.py's clinic ID (the last bracketed number in a Labmate
name -> bills.clinic_id) and the 'today' counts, walked on MADE-UP Labmate copies (no real patient, no real number).
python3 walk_reader_s1210.py <dir with lab_reader.py> [mutant] -> ok/RED lines, 'WALK p/t'.
Mutants: notrack (clinic_id not a tracked field), nofill (no fill from names when the column is added), first (the
first bracketed number taken, not the last)."""
import contextlib, hashlib, importlib.util, io, json, os, shutil, sqlite3, sys, tempfile, zipfile
TO = sys.argv[1]; MUT = sys.argv[2] if len(sys.argv) > 2 else ""
HERE = os.path.dirname(os.path.abspath(__file__)); RES = []; N = [0]
NEW = os.path.join(TO, "lab_reader.py"); WAS = os.path.join(HERE, "was", "lab_reader.py")
def ok(n, c, why=""):
    RES.append(bool(c)); print("%s %s%s" % ("ok " if c else "RED", n, "" if c else " -- " + str(why)[:240]))
def sub(src, a, b):
    assert src.count(a) == 1, a[:70]; return src.replace(a, b)
def fake_read(p, want):
    d = json.load(open(p)); wl = {w.lower() for w in want}
    out = {k.lower(): {c.lower(): v for c, v in t.items()} for k, t in d.items() if k.lower() in wl}
    out["__schema__"] = {k: (max((len(v) for v in t.values()), default=0), list(t)) for k, t in d.items()}
    return out
def load(root, path):
    os.environ["LAB_HOME"] = root; os.environ.pop("LAB_DB", None)
    src = open(path, encoding="utf-8").read()
    if path == NEW and MUT == "notrack":
        src = sub(src, '"req_no", "clinic_id")   # S1207 . S1210', '"req_no")')
    if path == NEW and MUT == "nofill":
        src = sub(src, '                c.executemany("UPDATE bills SET clinic_id=? WHERE source=? AND refno=?", [f for f in fill if f[0]])\n', "")
    if path == NEW and MUT == "first":
        src = sub(src, "    return got[-1] if got else None", "    return got[0] if got else None")
    N[0] += 1; w = os.path.join(root, "_rw_%d.py" % N[0]); open(w, "w", encoding="utf-8").write(src)
    spec = importlib.util.spec_from_file_location("lr_w%d" % N[0], w); R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R); R.read_mdb = fake_read; return R
def mdb(bills):
    cols = ["refno", "date", "srlno", "name", "age", "sex", "company", "refby", "p_charge", "disc", "net", "receipt", "bal",
            "Oth_refno", "Cancel_patient", "type", "printed", "User_Id", "Machine_name", "Req_no"]
    pt = {k: [] for k in cols}
    for ref, date, nm, req in bills:
        for k, v in (("refno", float(ref)), ("date", date), ("srlno", ref[-1]), ("name", nm), ("age", "40 Y"), ("sex", "M"),
                     ("company", "LAB CASH"), ("refby", "DR MADEUP"), ("p_charge", "500"), ("disc", "0"), ("net", "500"),
                     ("receipt", "500"), ("bal", "0"), ("Oth_refno", ""), ("Cancel_patient", "False"), ("type", "OPD"),
                     ("printed", "No"), ("User_Id", "AAR"), ("Machine_name", "LABPC"), ("Req_no", req)):
            pt[k].append(v)
    return {"patient": pt, "resultvalue1": {"ID": [], "refno": [], "code": []}, "receipt": {"receiptno": []},
            "TEST": {"group": [], "subgroup": [], "Tgrpcod": [], "meas": []}}
def put(root, name, data):
    inc = os.path.join(root, "incoming"); os.makedirs(inc, exist_ok=True); p = os.path.join(inc, name); m = name.split("_")
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("lab.mdb", json.dumps(data))
        z.writestr("SNAPSHOT.txt", json.dumps({"files": [{"name": "lab.mdb", "modified": "%s-%s-%sT%s:%s:00" % (
            m[1][:4], m[1][4:6], m[1][6:8], m[2][:2], m[2][2:4])}]}))
    ip = os.path.join(inc, "snapshots.json"); idx = json.load(open(ip)) if os.path.exists(ip) else {}
    idx[name] = {"bytes": os.path.getsize(p), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()}; json.dump(idx, open(ip, "w"))
def quiet(f, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = f(*a, **k)
    return rc, buf.getvalue()
def q(db, sql, *a):
    c = sqlite3.connect(db); r = c.execute(sql, a).fetchall(); c.close(); return r
import datetime as dt
T = (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30))
D = T.strftime("%Y-%m-%d") + " 00:00:00"; NM = T.strftime("%Y%m%d")
# ---- 1. fresh
A = tempfile.mkdtemp(prefix="w1210a_"); DB = os.path.join(A, "lab.db")
B1 = [("101", D, "MADE UP ONE ( 1234)", 8201.0), ("102", D, "MADE UP TWO (0567)", None), ("103", D, "MADE UP THREE", None),
      ("104", D, "MADE UP (12) FOUR (3456)", None), ("105", D, "MADE UP CHILD (2 YRS)", None)]
put(A, "labpc_%s_1000.zip" % NM, mdb(B1)); R = load(A, NEW); quiet(R.run, now_flag=True)
got = q(DB, "SELECT refno, clinic_id, name FROM bills ORDER BY refno")
ok("C1 the clinic ID read from the name as typed: ( 1234) -> 1234, (0567) -> 0567 (zeros kept), none -> nothing, two -> the "
   "last, (2 YRS) -> nothing; the name kept exactly", [r[1] for r in got] == ["1234", "0567", None, "3456", None]
   and [r[2] for r in got] == [b[2] for b in B1], got)
# ---- 2. staff add the clinic ID to a name later
B2 = [list(b) for b in B1]; B2[2][2] = "MADE UP THREE ( 7777)"
put(A, "labpc_%s_1015.zip" % NM, mdb([tuple(b) for b in B2])); quiet(R.run, now_flag=True)
ch = q(DB, "SELECT refno, field, old, new, applied FROM bill_changes WHERE refno='103' ORDER BY field")
ok("C2 a clinic ID added to a name after the first copy is caught: 103 now 7777; the change logged (name and clinic_id)",
   q(DB, "SELECT clinic_id FROM bills WHERE refno='103'") == [("7777",)] and ("103", "clinic_id", None, "7777", 1) in ch, ch)
# ---- 3. the S1207 database: column added, filled once from names, nothing else touched
Bd = tempfile.mkdtemp(prefix="w1210b_"); DBB = os.path.join(Bd, "lab.db")
put(Bd, "labpc_%s_1000.zip" % NM, mdb([("201", D, "MADE UP A ( 4321)", None), ("202", D, "MADE UP B", 8202.0)]))
OLD = load(Bd, WAS); quiet(OLD.run, now_flag=True)
cols0 = [r[1] for r in q(DBB, "PRAGMA table_info(bills)")]
snap = q(DBB, "SELECT source, refno, name, req_no, raw, asof, copy FROM bills ORDER BY refno")
R = load(Bd, NEW); quiet(R.report, DBB)
ok("C3 the S1207 database gains clinic_id, filled from the names it already holds",
   "clinic_id" not in cols0 and q(DBB, "SELECT refno, clinic_id FROM bills ORDER BY refno") == [("201", "4321"), ("202", None)],
   (cols0, q(DBB, "SELECT refno, clinic_id FROM bills")))
ok("C4 the fill changes nothing else and logs no change",
   q(DBB, "SELECT source, refno, name, req_no, raw, asof, copy FROM bills ORDER BY refno") == snap
   and q(DBB, "SELECT COUNT(*) FROM bill_changes") == [(0,)], q(DBB, "SELECT * FROM bill_changes"))
put(Bd, "labpc_%s_1030.zip" % NM, mdb([("201", D, "MADE UP A ( 4321)", None), ("202", D, "MADE UP B", 8202.0)]))
quiet(R.run, now_flag=True)
ok("C5 the next copy after the fill: no false change", q(DBB, "SELECT COUNT(*) FROM bill_changes") == [(0,)], q(DBB, "SELECT * FROM bill_changes"))
# ---- 4. today's counts + the report
R = load(A, NEW); quiet(R.run, now_flag=True)
h = json.load(open(os.path.join(A, "reader_health.json"))).get("today", {})
ok("C6 reader_health.json 'today': copies read, the newest copy and its age, patients / slip no. / clinic IDs -- counts only",
   h.get("copies_read") == 2 and h.get("newest_copy") == "labpc_%s_1015.zip" % NM and isinstance(h.get("newest_copy_minutes"), int)
   and (h.get("patients"), h.get("slip_no"), h.get("clinic_id")) == (5, 1, 4), h)
rc, out = quiet(R.report, DB)
ln = [x for x in out.splitlines() if "(S1210)" in x]
ok("C7 the report: clinic IDs and today's counts, never an ID or a name",
   len(ln) == 2 and "clinic IDs in names (S1210): 4 of 5 bills" in ln[0] and "patients 5 . slip no. 1 . clinic ID 4" in ln[1]
   and not any(x in out for x in ("1234", "0567", "7777", "MADE UP")), ln or out[-300:])
# ---- 5. the undo: the S1207 reader reads a new copy with the column present
put(A, "labpc_%s_1100.zip" % NM, mdb([tuple(b) for b in B2] + [("106", D, "MADE UP SIX ( 9999)", None)]))
OLD = load(A, WAS); quiet(OLD.run, now_flag=True)
r = (q(DB, "SELECT status FROM copies WHERE name=?", "labpc_%s_1100.zip" % NM) or [(None,)])[0][0], q(DB, "SELECT COUNT(*) FROM bills WHERE refno='106'")[0][0]
ok("C8 the undo needs no database step: the S1207 reader reads a new copy with the column present", r == ("read", 1), r)
for d in (A, Bd):
    shutil.rmtree(d, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
