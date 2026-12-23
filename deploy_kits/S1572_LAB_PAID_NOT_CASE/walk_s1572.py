#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1572.py <folder with the new lab_register.py, lab_correct.py> <folder with the live lab_*.py and lab_reader.py> <home_frame.py>
S1572_LAB_PAID_NOT_CASE (NK Pathology, session 761, 23-Dec-2026) through the real Flask mount (lab_door.init), on MADE-UP databases of lab_reader's and lab_k2's
own schema; every name and number made up. A bill Labmate holds under a PAID company (DTH OPD, DTH IPD paid, 1 NKP) under an Ayushman / TPA patient:
P = it is not in the case's Labmate figure, its IPD or the agreement of two records; Q = the card shows it, not ticked, "Paid sample", and how Labmate billed
every line; S = a case saved from the slips with it ticked keeps it; T = a statement line never pairs with it; M = the figure reaches DTH payments.
The old lab_register.py is the control. Last lines: CONTROL . MUTANTS . WALK."""
import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

MUT = {"mA": ('    return LS.klass(co) in ("dth_paid", "nkp")', "    return False"),
       "mB": ("                if b and paid_bill(b[4]):                                     # S1572: the patient paid for it\n                    continue\n", ""),
       "mC": ("if k not in taken and not paid_bill(x[6]):", "if k not in taken:"),
       "mD": ("if k not in taken and not paid_bill(co):", "if k not in taken:"),
       "mE": ('            sure, note = False, "paid"\n', "            pass\n"),
       "mF": ('e["src"] == "lab" and not e.get("paid") and e["d"] == x["d"] and e["st"] is None and eq(', 'e["src"] == "lab" and e["d"] == x["d"] and e["st"] is None and eq('),
       "mG": ('    if e["note"] == "paid":\n', "    if False:\n"),
       "mH": ('        if e.get("co") and e["co"] not in ("none", "other"):', "        if False:")}
K2 = """
CREATE TABLE IF NOT EXISTS admissions (id INTEGER PRIMARY KEY AUTOINCREMENT, fy TEXT, scheme TEXT, sheet TEXT, sno INTEGER,
  month TEXT, name TEXT, name_key TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT,
  bill_dates TEXT, remarks TEXT, source TEXT, loaded_from TEXT, loaded_at TEXT);
CREATE TABLE IF NOT EXISTS admission_bill (admission_id INTEGER, kind TEXT, ref TEXT, date TEXT, amount REAL, tests TEXT,
  match TEXT, PRIMARY KEY (kind, ref));
CREATE TABLE IF NOT EXISTS k2_state (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS stmt_lines (id INTEGER PRIMARY KEY AUTOINCREMENT, zip TEXT, file TEXT, sheet TEXT, rown INTEGER,
  date TEXT, name TEXT, name_key TEXT, scheme TEXT, amount REAL, receipt TEXT, ipd TEXT, uhid TEXT, description TEXT, UNIQUE (file, sheet, rown));
"""

if len(sys.argv) > 1 and sys.argv[1] == "--child":
    code, live, frame, tmp = sys.argv[2:6]
    os.environ.update(LAB_HOME=tmp, LAB_DB=os.path.join(tmp, "lab.db"), LAB_DTH_DB=os.path.join(tmp, "dth", "lab.db"), FIN_DB=os.path.join(tmp, "finance.db"),
                      LAB_KEYS=os.path.join(tmp, "none"), LAB_PUSH_STUB=os.path.join(tmp, "p.jsonl"), LAB_DELTA_SPAWN="0", LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0",
                      HOME_FRAME=frame, TILE_GRANTS_FILE=os.path.join(tmp, "grants.json"), LAB_BEAT=os.path.join(tmp, "beat.json"))
    sys.path[:0] = [code, live]
    f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
    who = {"user": "manoj"}
    fa = type(sys)("finance_app")
    fa.current_user = lambda: {"user": who["user"]} if who["user"] else {}
    sys.modules["finance_app"] = fa
    from flask import Flask                                                # noqa: E402
    import lab_door                                                        # noqa: E402
    assert os.path.dirname(os.path.abspath(lab_door.__file__)) == os.path.abspath(code), lab_door.__file__
    app = Flask("w1572")
    lab_door.init(app, lambda: f)
    cl = app.test_client()
    out = {}

    def get(name, u, path):
        who["user"] = u
        r = cl.get(path)
        out[name] = {"s": r.status_code, "h": r.get_data().decode("utf-8", "replace")}

    def post(name, u, body):
        who["user"] = u
        r = cl.post("/finance/lab/register/do", json=body)
        out[name] = {"s": r.status_code, "j": r.get_json(silent=True) or {}}

    def stages(name):
        import lab_register as R
        c = sqlite3.connect(os.environ["LAB_DB"])
        rs = R.load(c)
        out[name] = dict((str(r["id"]), [r["stage"], r["lab"], r["use"][0], r["ipd"]]) for r in rs)
        c.close()

    def money(name):
        import lab_dthpay as P
        c = sqlite3.connect(os.environ["LAB_DB"])
        P.ensure(c)
        out[name] = dict((r["key"], r["ours"]) for r in P.left(c))
        c.close()
    U = "/finance/lab/register"
    stages("s0"); money("m0")
    for i in (1, 2, 4, 5, 6):
        get("en%d" % i, "manoj", U + "?id=%d" % i)
    get("hi2", "sandeep", U + "?id=2")
    post("c3", "sandeep", {"a": "case", "key": "3", "name": "SUNDAR LAL", "ipd": "703", "noipd": 0, "kind": "tpa",
                           "items": [{"k": "labpc:731", "on": 1, "a": "500"}, {"k": "labpc:732", "on": 1, "a": "250"}]})
    post("n5", "sandeep", {"a": "none", "key": "5"})
    stages("s1"); money("m1")
    get("en3", "manoj", U + "?id=3")
    print("PAGE " + json.dumps(out))
    sys.exit(0)

NEW, LIVE, FRAME = [os.path.abspath(x) for x in sys.argv[1:4]]
ME = os.path.abspath(__file__)
TMP = tempfile.mkdtemp(prefix="w1572_")
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
sys.path[:0] = [LIVE]
import lab_staff as LS0                                                    # noqa: E402 -- its own SCHEMA (lab_answer, lab_discharge)
DTHPAY_LINE = ("CREATE TABLE IF NOT EXISTS dthpay_line (id INTEGER PRIMARY KEY AUTOINCREMENT, stmt INTEGER, key TEXT, state TEXT NOT NULL, month TEXT, paid REAL, ours REAL,"
               " ipd TEXT, fy TEXT, scheme TEXT, name TEXT, note TEXT, decided TEXT, who TEXT, at TEXT NOT NULL, gone_at TEXT, gone_by TEXT)")
# (id, scheme, sno, name, doa, dod, ipd, amount)
ADM = [(1, "ayushman", 301, "KAMLESH VERMA", "2026-11-10", "2026-11-14", "701", 1500),   # Ayushman 1500 + a DTH OPD 400 by his name: Excel = Labmate 1500
       (2, "ayushman", 302, "RAMWATI DEVI", "2026-11-20", "2026-11-23", "702", 900),    # Ayushman 600; DTH IPD (paid) 300 by name; 1 NKP 200 under his IPD
       (3, "tpa", 303, "SUNDAR LAL", "2026-11-01", "2026-11-03", "703", 750),              # TPA 500 + DTH OPD 250 of his IPD: the slip ticks both
       (4, "ayushman", 304, "PREMPAL SINGH", "2026-11-05", "2026-11-06", "704", 800),           # the statement's 300 of a day with a paid 300: never one line
       (5, "ayushman", 305, "NARESH CHAND", "2026-11-15", "2026-11-17", "705", 2000),        # Ayushman 700 + DTH OPD 500 of his IPD; no slip found: 700
       (6, "ayushman", 306, "GULSHAN ARA", "2026-11-25", "2026-11-26", "706", 300),         # lab_k2 joined an Ayushman 300 and a DTH OPD 200: Excel = Labmate 300
       (7, "ayushman", 307, "BHOLA NATH", "2026-11-28", "2026-11-30", "707", 600)]           # no IPD in Labmate: Ayushman 600 and a DTH OPD 250 by his name: 600
B = lambda ref, d, srl, net, ipd, nm, co: ("labpc", ref, d, srl, net, ipd, "2026-27", nm, co)                  # noqa: E731
BILLS = [B("711", "2026-11-11", "11", 1500, "701", "KAMLESH VERMA", "DTH AYUSHMAN"), B("712", "2026-11-12", "12", 400, "", "KAMLESH VERMA", "DTH OPD"),
         B("721", "2026-11-21", "21", 600, "702", "RAMWATI DEVI", "DTH AYUSHMAN"), B("722", "2026-11-22", "22", 300, "", "RAMWATI DEVI", "DTH IPD"),
         B("723", "2026-11-22", "23", 200, "702", "RAMWATI DEVI", "1 NKP"),
         B("731", "2026-11-02", "31", 500, "703", "SUNDAR LAL", "DTH CASHLESS"), B("732", "2026-11-02", "32", 250, "703", "SUNDAR LAL", "DTH OPD"),
         B("741", "2026-11-05", "41", 800, "704", "PREMPAL SINGH", "DTH AYUSHMAN"), B("742", "2026-11-06", "42", 300, "", "PREMPAL SINGH", "DTH OPD"),
         B("751", "2026-11-16", "51", 700, "705", "NARESH CHAND", "DTH AYUSHMAN"), B("752", "2026-11-16", "52", 500, "705", "NARESH CHAND", "DTH OPD"),
         B("761", "2026-11-25", "61", 300, "", "GULSHAN ARA", "DTH AYUSHMAN"), B("762", "2026-11-26", "62", 200, "", "GULSHAN ARA", "DTH OPD"),
         B("771", "2026-11-28", "71", 600, "", "BHOLA NATH", "DTH AYUSHMAN"), B("772", "2026-11-29", "72", 250, "", "BHOLA NATH", "DTH OPD")]
ST = [("2026-11-06", "PREMPAL SINGH", "ayushman", 300)]
AB = [(6, "labmate", "labpc:761", "2026-11-25", 300, "", "name"), (6, "labmate", "labpc:762", "2026-11-26", 200, "", "name")]


def base():
    d = tempfile.mkdtemp(dir=TMP)
    os.makedirs(os.path.join(d, "dth"))
    for p in (os.path.join(d, "lab.db"), os.path.join(d, "dth", "lab.db")):
        x = sqlite3.connect(p)
        x.executescript(SCHEMA)
        for col in ("req_no", "clinic_id"):
            if col not in [r[1] for r in x.execute("PRAGMA table_info(bills)")]:
                x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
        x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                        "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
        for s in LS0.SCHEMA:
            x.execute(s)
        x.commit(); x.close()
    L = sqlite3.connect(os.path.join(d, "lab.db"))
    L.executescript(K2)
    L.execute(DTHPAY_LINE)
    for (i, sch, sno, nm, doa, dod, ipd, amt) in ADM:
        L.execute("INSERT INTO admissions (id, fy, scheme, sheet, sno, month, name, doa, dod, ipd, uhid, amount, source) VALUES (?,'2026-27',?,?,?,?,?,?,?,?,?,?,'excel')",
                  (i, sch, sch.upper(), sno, dod[:7], nm, doa, dod, ipd, "U%d" % (900 + i), amt))
    for (src, ref, d_, srl, net, ipd, fy, nm, co) in BILLS:
        L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, company, net, ipd_no, cancelled) VALUES (?,?,?,?,?,?,?,?,?,0)", (src, ref, d_, fy, srl, nm, co, net, ipd or None))
    L.executemany("INSERT INTO stmt_lines (zip, file, sheet, rown, date, name, scheme, amount) VALUES ('z','f','CREDIT',?,?,?,?,?)", [(i + 2,) + x for i, x in enumerate(ST)])
    L.executemany("INSERT INTO admission_bill VALUES (?,?,?,?,?,?,?)", AB)
    L.commit(); L.close()
    f = sqlite3.connect(os.path.join(d, "finance.db"))
    f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
    t = dt.date.today()
    f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra"), ("lab.journey.on", "1"),
                  ("lab.collect.on", "1"), ("lab.journey.since", (t - dt.timedelta(days=25)).isoformat()), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez"),
                  ("lab.staff.register_per_day", "0"), ("lab.staff.since", (t - dt.timedelta(days=13)).isoformat())])
    f.commit(); f.close()
    return d


def run(code):
    d = base()
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", ME, "--child", code, LIVE, FRAME, d], capture_output=True, text=True, timeout=300, env=dict(os.environ, TZ="Asia/Kolkata"))
    line = [x for x in p.stdout.splitlines() if x.startswith("PAGE ")]
    if p.returncode or not line:
        raise RuntimeError((p.stderr or p.stdout)[-900:])
    return json.loads(line[-1][5:])


def its(h, k):
    m = re.search(r"(?s)data-row=%s>(.*?)(?=<div class=cd data-row|</body>)" % k, h)
    return re.findall(r"data-k='([^']+)'><input type=checkbox class=on aria-label='[^']*'( checked)?>", m.group(1)) if m else []


def line_of(h, k):
    m = re.search(r"(?s)data-k='%s'>(.*?)<input class=a" % re.escape(k), h)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1))) if m else ""


def walk(code):
    res, crash = [], []

    def ok(name, cond, why=""):
        res.append(bool(cond)); print("%s %-4s %s" % ("GREEN" if cond else "RED  ", name, "" if cond else str(why)[:500]))
    try:
        o = run(code)
        s0, s1 = o["s0"], o["s1"]
        PAID = "Paid sample, not part of this case"
        ok("P1", s0["1"][:3] == ["auto", 1500, 1500], s0["1"])
        ok("P2", s0["2"][:2] == ["slip", 600] and s0["2"][3] == "702", s0["2"])
        ok("P3", s0["5"][:2] == ["slip", 700], s0["5"])
        ok("P4", s0["6"][:3] == ["auto", 300, 300], s0["6"])
        ok("P5", s0["4"][:2] == ["auto", 800], s0["4"])
        ok("P6", s0["7"][:3] == ["auto", 600, 600], s0["7"])
        e1 = o["en1"]["h"]
        ok("Q1", o["en1"]["s"] == 200 and its(e1, 1) == [("labpc:711", " checked"), ("labpc:712", "")] and PAID in line_of(e1, "labpc:712") and "DTH PAID" in line_of(e1, "labpc:712")
           and "Ayushman" in line_of(e1, "labpc:711") and "Labmate ₹1,500" in e1, (its(e1, 1), line_of(e1, "labpc:712")))
        e2 = o["en2"]["h"]
        ok("Q2", sorted(its(e2, 2)) == [("labpc:721", " checked"), ("labpc:722", ""), ("labpc:723", "")] and "1 NKP (Self)" in line_of(e2, "labpc:723") and PAID in line_of(e2, "labpc:723")
           and PAID in line_of(e2, "labpc:722") and "Labmate ₹600" in e2, (its(e2, 2), line_of(e2, "labpc:723")))
        h2 = o["hi2"]["h"]
        ok("Q3", o["hi2"]["s"] == 200 and "पैसे देकर हुई जाँच, इस केस में नहीं गिनी" in line_of(h2, "labpc:722") and "DTH PAID" in line_of(h2, "labpc:722") and "आयुष्मान" in line_of(h2, "labpc:721"), line_of(h2, "labpc:722"))
        e5 = o["en5"]["h"]
        ok("Q4", its(e5, 5) == [("labpc:751", " checked"), ("labpc:752", "")] and PAID in line_of(e5, "labpc:752"), its(e5, 5))
        e6 = o["en6"]["h"]
        ok("Q5", ("labpc:762", "") in its(e6, 6) and ("labpc:761", " checked") in its(e6, 6), its(e6, 6))
        e4 = o["en4"]["h"]
        st = [x for x in its(e4, 4) if x[0].startswith("st:")]
        ok("T1", st == [("st:1", " checked")] and "only in the DTH statement" in line_of(e4, "st:1") and "not in the DTH statement" in line_of(e4, "labpc:742") and ("labpc:742", "") in its(e4, 4),
           (its(e4, 4), line_of(e4, "labpc:742")))
        ok("S1", o["c3"]["s"] == 200 and s1["3"][0] == "closed" and s1["3"][2] == 750, (o["c3"], s1.get("3")))
        ok("S2", ("labpc:732", " checked") in its(o["en3"]["h"], 3) and PAID in line_of(o["en3"]["h"], "labpc:732"), its(o["en3"]["h"], 3))
        ok("M1", o["n5"]["s"] == 200 and s1["5"][:3] == ["boss", 700, 700] and o["m1"].get("x5") == 700 and o["m0"].get("x5") == 2000, (s1.get("5"), o["m1"].get("x5"), o["m0"].get("x5")))
        ok("M2", o["m1"].get("x3") == 750 and o["m1"].get("x1") == 1500, (o["m1"].get("x3"), o["m1"].get("x1")))
    except Exception as ex:                                                # noqa: BLE001
        crash.append(1)
        ok("RUN", False, "%s: %s" % (type(ex).__name__, ex))
    walk.crashed = bool(crash)
    return res


OLDC = os.path.join(TMP, "oldc"); os.makedirs(OLDC)
for fn in ("lab_door.py", "lab_register.py", "lab_correct.py"):
    shutil.copy(os.path.join(LIVE, fn), OLDC)
NEWC = os.path.join(TMP, "newc"); os.makedirs(NEWC)
shutil.copy(os.path.join(LIVE, "lab_door.py"), NEWC)
shutil.copy(os.path.join(NEW, "lab_register.py"), NEWC); shutil.copy(os.path.join(LIVE, "lab_correct.py"), NEWC)
R = walk(NEWC)
print("-- control: the old lab_register.py")
C = walk(OLDC)
red = 0
src = open(os.path.join(NEW, "lab_register.py"), encoding="utf-8").read()
for k, (a, b) in MUT.items():
    if src.count(a) != 1:
        print("MUTANT %s not found" % k); continue
    mdir = os.path.join(TMP, k); os.makedirs(mdir)
    shutil.copy(os.path.join(LIVE, "lab_door.py"), mdir); shutil.copy(os.path.join(LIVE, "lab_correct.py"), mdir)
    open(os.path.join(mdir, "lab_register.py"), "w", encoding="utf-8").write(src.replace(a, b))
    print("-- mutant %s" % k)
    red += 1 if not all(walk(mdir)) and not walk.crashed else 0
shutil.rmtree(TMP, ignore_errors=True)
print("CONTROL %s" % ("red" if not all(C) else "GREEN (proves nothing)"))
print("MUTANTS %d/%d red" % (red, len(MUT)))
print("WALK %d/%d" % (sum(R), len(R)))
