#!/usr/bin/env python3
"""walk_reader_s1211.py -- kit S1211_LAB_CLINIC_ID_FORMS: lab_reader.py's clinic ID in every form staff type it (any bracket,
closed or not, or a bare number at the end of the name), the one re-fill of an S1210 database, and the undo, walked on MADE-UP Labmate copies (no real patient, no real number).
python3 walk_reader_s1211.py <dir with lab_reader.py> [mutant] -> ok/RED lines, 'WALK p/t'.
Mutants: nobare (a bare number at the end not taken), closedonly (an unclosed bracket not taken), norefill (an S1210
database not re-filled under the new rule)."""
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
    if path == NEW and MUT == "nobare":
        src = sub(src, "    if m:\n        got.append((m.start(1), m.group(1)))\n", "")
    if path == NEW and MUT == "closedonly":
        src = sub(src, "(?=[\\)\\]\\}>]|$)", "(?=[\\)\\]\\}>])")
    if path == NEW and MUT == "norefill":
        src = sub(src, "                c.executemany(\"UPDATE bills SET clinic_id=? WHERE source=? AND refno=?\", fill)\n", "")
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
FORMS = [("MADE UP ( 1234)", "1234"), ("MADE UP [2345]", "2345"), ("MADE UP { 3456}", "3456"), ("MADE UP < 4567>", "4567"),
         ("MADE UP ( 5678}", "5678"), ("MADE UP ( 6789", "6789"), ("MADE UP (98765", "98765"), ("MADE UP B 78901", "78901"), ("MADE UP (2 YRS)", None),
         ("MADE UP 5M", None), ("MADE UP", None), ("MADE UP (0567)", "0567"), ("MADE UP (12) B (3456)", "3456"), ("MADE UP 12", None)]
# ---- 1. the forms
A = tempfile.mkdtemp(prefix="w1211a_"); R = load(A, NEW)
got = [R.clinic_id_of(n) for n, _ in FORMS]
ok("D1 every form staff type: ( ) [ ] { } < > mixed, unclosed, bare at the end; never an age or a short bare number",
   got == [w for _, w in FORMS], list(zip([n for n, _ in FORMS], got)))
# ---- 2. an S1210 database: re-filled once under the new rule, nothing else touched
B = tempfile.mkdtemp(prefix="w1211b_"); DBB = os.path.join(B, "lab.db")
bl = [("%d" % (300 + i), D, n, None) for i, (n, _) in enumerate(FORMS)]
put(B, "labpc_%s_1000.zip" % NM, mdb(bl)); OLD = load(B, WAS); quiet(OLD.run, now_flag=True)
before = dict(q(DBB, "SELECT refno, clinic_id FROM bills"))
snap = q(DBB, "SELECT source, refno, name, req_no, raw, asof, copy FROM bills ORDER BY refno")
R = load(B, NEW); quiet(R.report, DBB)
after = dict(q(DBB, "SELECT refno, clinic_id FROM bills"))
ok("D2 the S1210 database (only ( ) taken) is re-filled under the new rule: every form now carries its ID",
   [after["%d" % (300 + i)] for i in range(len(FORMS))] == [w for _, w in FORMS] and before["301"] is None, (before, after))
ok("D3 the re-fill changes nothing else, logs no change, and records the rule",
   q(DBB, "SELECT source, refno, name, req_no, raw, asof, copy FROM bills ORDER BY refno") == snap
   and q(DBB, "SELECT COUNT(*) FROM bill_changes") == [(0,)] and q(DBB, "SELECT v FROM settings WHERE k='cid_rule'") == [("S1211",)],
   (q(DBB, "SELECT * FROM bill_changes"), q(DBB, "SELECT v FROM settings WHERE k='cid_rule'")))
c = sqlite3.connect(DBB); c.execute("UPDATE bills SET clinic_id='X' WHERE refno='301'"); c.commit(); c.close()
R = load(B, NEW); quiet(R.report, DBB)
ok("D4 the re-fill runs once (the rule already recorded)", q(DBB, "SELECT clinic_id FROM bills WHERE refno='301'") == [("X",)], q(DBB, "SELECT clinic_id FROM bills WHERE refno='301'"))
c = sqlite3.connect(DBB); c.execute("UPDATE bills SET clinic_id='2345' WHERE refno='301'"); c.commit(); c.close()
put(B, "labpc_%s_1030.zip" % NM, mdb(bl)); quiet(R.run, now_flag=True)
ok("D5 the next copy after the re-fill: no false change", q(DBB, "SELECT COUNT(*) FROM bill_changes") == [(0,)], q(DBB, "SELECT * FROM bill_changes"))
h = json.load(open(os.path.join(B, "reader_health.json"))).get("today", {})
ok("D6 today's counts still in the health file (patients 14, clinic IDs 10)", (h.get("patients"), h.get("clinic_id")) == (14, 10), h)
# ---- 3. the undo: the S1210 reader on this database; the undo clears cid_rule so a re-install re-fills
U = os.path.join(os.path.dirname(os.path.abspath(__file__)), "undo_s1211.sh")
ok("D7 the undo clears the rule setting (a later install re-fills)", os.path.isfile(U) and "DELETE FROM settings WHERE k='cid_rule'" in open(U).read(), U)
for d in (A, B):
    shutil.rmtree(d, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
