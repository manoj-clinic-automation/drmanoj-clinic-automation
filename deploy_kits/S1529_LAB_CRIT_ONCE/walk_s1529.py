#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1529.py -- S1529_LAB_CRIT_ONCE (NK Pathology, session 750, 21-Dec-2026). lab_critical.py on MADE-UP lab.db files built
from lab_reader's own schema; every name and number made up. The old file is the control: it must go red where the new one
is green (a re-numbered line opened twice), and the two must agree everywhere this kit changes nothing.
  N1 a line re-numbered by a re-save, same value: one open alert, the same row, the phones not told again
  N2 the double the old file already made: the new file closes the left-behind row, one stays
  N3 approved, then re-numbered with the same value: stays approved
  N4 re-numbered with another critical value: one open alert, the new value
  N5 two lines of one test both re-numbered (not sure which is which): as before
  N6 a line gone with no new one: as before
  N7 corrected to a normal value, saved and printed: closed as before
  N8 the other bills' alerts: the same on both files, in every case
  python3 -B walk_s1529.py <folder with the new lab_critical.py> <folder with the live lab_*.py, lab_reader.py and the OLD lab_critical.py>
  -> 'WALK n/m' then 'CONTROL k/k red' last."""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

if len(sys.argv) > 1 and sys.argv[1] == "--child":
    code, live, db, steps = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5].split(",")
    tmp = os.path.dirname(db)
    os.environ.update(LAB_HOME=tmp, LAB_DB=db, LAB_DTH_DB=os.path.join(tmp, "dth.db"), FIN_DB=os.path.join(tmp, "finance.db"),
                      LAB_KEYS=os.path.join(tmp, "none"), LAB_CRIT_EVERY="0", LAB_PUSH_STUB=os.path.join(tmp, "p.jsonl"))
    sys.path[:0] = [code, live]
    import lab_critical as CR                                              # noqa: E402
    import lab_journey as J                                                # noqa: E402
    assert os.path.dirname(os.path.abspath(CR.__file__)) == os.path.abspath(code), CR.__file__
    c = sqlite3.connect(db)
    B1, B2, B3 = "2612990001", "2612990002", "2612990003"
    TLC, K = "G00S01T05", "G02S01T20"

    def put(ref, rows):
        c.execute("DELETE FROM lm_results WHERE refno=?", (ref,))
        for rid, cd, val, unit, a, z in rows:
            c.execute("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto, login) VALUES ('labpc',?,?,?,?,?,?,?,'X')",
                      (ref, rid, cd, val, unit, a, z))
        c.commit()

    def act(ref, a, at):
        n = c.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM lm_activity").fetchone()[0]
        c.execute("INSERT INTO lm_activity (source, id, at, act, refno) VALUES ('labpc',?,?,?,?)", (n, at, a, ref))
        c.commit()

    def mark_sent():                                                       # what lab_alerts' push does after sending
        for k, u, *_x in CR.pushes(c):
            c.execute("INSERT OR IGNORE INTO lab_push_sent (pkey, who, at, sent, failed) VALUES (?,?,'x',1,0)", (k, u))
        c.commit()

    for s in steps:
        if s == "init":
            put(B1, [("101", TLC, "1630", "/cu mm", "4000", "11000")])
            put(B2, [("201", TLC, "1500", "/cu mm", "4000", "11000"), ("202", TLC, "1600", "/cu mm", "4000", "11000")])
            put(B3, [("301", K, "2.5", "mmol/L", "3.8", "5.4"), ("302", "G02S01T21", "13.1", "g/dl", "13", "17")])
            act(B1, "SR", J.today() + " 09:00:00")
        elif s == "renum":
            put(B1, [("102", TLC, "1630", "/cu mm", "4000", "11000")])
        elif s == "renum_val":
            put(B1, [("103", TLC, "1500", "/cu mm", "4000", "11000")])
        elif s == "approve":
            CR.approve(c, "bhawna", "labpc|" + B1, "101"); c.commit()
        elif s == "twin":
            put(B2, [("203", TLC, "1500", "/cu mm", "4000", "11000"), ("204", TLC, "1600", "/cu mm", "4000", "11000")])
        elif s == "gone":
            put(B1, [])
            c.execute("INSERT INTO lm_results (source, refno, rid, code, value, unit, nfrom, nto) VALUES ('labpc',?, '199', 'G02S01T21', '14', 'g/dl', '13', '17')", (B1,))
            c.commit()
        elif s == "fix":
            put(B1, [("104", TLC, "6000", "/cu mm", "4000", "11000")])
            act(B1, "SR", J.today() + " 23:58:00"); act(B1, "P", J.today() + " 23:59:00")
        elif s == "sweep":
            CR.sweep(c, force=True)
        elif s == "sent":
            mark_sent()
    ol = CR.open_list(c, force=True)
    told = set(r[0] for r in c.execute("SELECT pkey FROM lab_push_sent"))
    out = {"open": sorted([x["bkey"].split("|")[1], x["rid"], x["test"], x["value"], x["row"]] for x in ol),
           "new_push": sorted(k for k, *_x in CR.pushes(c) if k not in told),
           "rows": [list(r) for r in c.execute("SELECT id, bkey, rid, value, approved_at IS NOT NULL, closed_at IS NOT NULL, close_value, first_at FROM lab_critical ORDER BY id")]}
    print("STATE " + json.dumps(out))
    sys.exit(0)

NEW, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OLD = LIVE
ME = os.path.abspath(__file__)
TMP = tempfile.mkdtemp(prefix="w1529_")
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
BASE = os.path.join(TMP, "base")
os.makedirs(BASE)
L = sqlite3.connect(os.path.join(BASE, "lab.db"))
L.executescript(SCHEMA)
for col in ("req_no", "clinic_id"):
    if col not in [r[1] for r in L.execute("PRAGMA table_info(bills)")]:
        L.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
L.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);"
                "CREATE TABLE IF NOT EXISTS lab_push_sent (pkey TEXT PRIMARY KEY, who TEXT, at TEXT, sent INTEGER, failed INTEGER);")
J9 = lambda c, nm: json.dumps({"Group": c[:3], "subgroup": c[3:6], "Tgrpcod": c[6:], "Desc": nm, "Charge": "100", "Reptday": "0"})  # noqa: E731
for i, (cd, nm) in enumerate((("G00S01T05", "TOTAL LEUCOCYTIC COUNT"), ("G02S01T20", "POTASSIUM"), ("G02S01T21", "HAEMOGLOBIN"))):
    L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, J9(cd, nm)))
import datetime as dt                                                      # noqa: E402
D0 = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()
for n, (ref, srl, nm) in enumerate((("2612990001", "3", "MADE UP ONE"), ("2612990002", "4", "MADE UP TWO"), ("2612990003", "5", "MADE UP THREE"))):
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, refby, net, cancelled, raw, asof) VALUES ('labpc',?,?,"
              "'2026-27',?,?,'DR MADE UP',500,0,'{}',?)", (ref, D0 + " 1%d:00:00" % n, srl, nm, D0 + " 15:00:00"))
L.commit(); L.close()
f = sqlite3.connect(os.path.join(BASE, "finance.db"))
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [("lab.desk.logins", "bhawna"), ("lab.urgent.logins", "sukhveer,ranjit")])
f.commit(); f.close()


def run(runs):
    """runs: [(code folder, 'step,step')] on one fresh copy of the made-up databases, one process each; the last STATE."""
    d = tempfile.mkdtemp(dir=TMP)
    LASTD[0] = d
    for x in os.listdir(BASE):
        shutil.copy(os.path.join(BASE, x), d)
    st = None
    for code, steps in runs:
        live = os.path.join(TMP, "liveonly")
        p = subprocess.run([sys.executable, "-B", "-W", "ignore", ME, "--child", code, live, os.path.join(d, "lab.db"), steps],
                           capture_output=True, text=True, timeout=120, env=dict(os.environ, TZ="Asia/Kolkata"))
        line = [x for x in p.stdout.splitlines() if x.startswith("STATE ")]
        if p.returncode or not line:
            raise RuntimeError("child %s %s: %s" % (os.path.basename(code), steps, (p.stderr or p.stdout)[-600:]))
        st = json.loads(line[-1][6:])
    return st


LO = os.path.join(TMP, "liveonly")                                         # the live folder without lab_critical.py
shutil.copytree(LIVE, LO, ignore=shutil.ignore_patterns("lab_critical.py", "__pycache__", "*.pyc"))
OLDC = os.path.join(TMP, "oldc"); os.makedirs(OLDC); shutil.copy(os.path.join(OLD, "lab_critical.py"), OLDC)
NEWC = os.path.join(TMP, "newc"); os.makedirs(NEWC); shutil.copy(os.path.join(NEW, "lab_critical.py"), NEWC)
RES, CTL, LASTD = [], [], [None]


def b1(st):
    return [x for x in st["open"] if x[0] == "2612990001"]


def others(st):
    return [x[:4] for x in st["open"] if x[0] != "2612990001"]


def check(name, steps, want, first=None):
    """want(st) -> (ok, why) on the new file; the old file is run too: the control is red where the kit changes something."""
    for code, tag in ((NEWC, "new"), (OLDC, "old")):
        try:
            st = run([(first, s) for s in steps[:-1]] + [(code, steps[-1])] if first else [(code, s) for s in steps])
            ok, why = want(st)
        except Exception as ex:                                            # noqa: BLE001
            ok, why = False, "%s: %s" % (type(ex).__name__, ex)
        if tag == "new":
            RES.append(bool(ok)); print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:600]))
            NST = st
        else:
            return NST, st, ok


base_other = None


def same_others(n, o):
    return others(n) == others(o)


n, o, ook = check("N1", ["init,sweep,sent", "renum,sweep"], lambda s: (len(b1(s)) == 1 and b1(s)[0][1] == "102" and not [k for k in s["new_push"] if "2612990001" in k], s))
CTL.append(not ook); RES.append(same_others(n, o)); print("%s N8a %s" % ("GREEN" if RES[-1] else "RED  ", "" if RES[-1] else (others(n), others(o))))
r0 = [r for r in n["rows"] if r[1].endswith("2612990001")]
RES.append(len(r0) == 1 and r0[0][2] == "102"); print("%s N1b %s" % ("GREEN" if RES[-1] else "RED  ", "" if RES[-1] else r0))
n, o, ook = check("N2", ["init,sweep,sent", "renum,sweep", "sweep"], lambda s: (len(b1(s)) == 1 and b1(s)[0][1] == "102" and
                  [r[6] for r in s["rows"] if r[2] == "101"] == ["re-numbered by Labmate (the same line under its new number)"], s), first=OLDC)
CTL.append(not ook)
if os.environ.get("W1529_KEEP"):                                         # the old file's double, kept for crit_look's own proof
    for x in ("lab.db", "finance.db"):
        shutil.copy(os.path.join(LASTD[0], x), os.environ["W1529_KEEP"])
n, o, ook = check("N3", ["init,sweep,sent", "approve,renum,sweep"], lambda s: (len(b1(s)) == 0, s))
CTL.append(not ook); RES.append(same_others(n, o)); print("%s N8b %s" % ("GREEN" if RES[-1] else "RED  ", "" if RES[-1] else (others(n), others(o))))
n, o, ook = check("N4", ["init,sweep,sent", "renum_val,sweep"], lambda s: (len(b1(s)) == 1 and b1(s)[0][3] == "1500" and b1(s)[0][1] == "103", s))
CTL.append(not ook)
n, o, _ok = check("N5", ["init,sweep,sent", "twin,sweep"], lambda s: (True, s))
RES.append(n["open"] == o["open"]); print("%s N5  %s" % ("GREEN" if RES[-1] else "RED  ", "" if RES[-1] else (n["open"], o["open"])))
n, o, _ok = check("N6", ["init,sweep,sent", "gone,sweep"], lambda s: (len(b1(s)) == 1 and b1(s)[0][1] == "101", s))
RES.append(n["open"] == o["open"]); print("%s N6b %s" % ("GREEN" if RES[-1] else "RED  ", "" if RES[-1] else (n["open"], o["open"])))
n, o, _ok = check("N7", ["init,sweep,sent", "fix,sweep"], lambda s: (len(b1(s)) == 0, s))
RES.append(n["open"] == o["open"]); print("%s N7b %s" % ("GREEN" if RES[-1] else "RED  ", "" if RES[-1] else (n["open"], o["open"])))
n, o, _ok = check("N8", ["init,sweep"], lambda s: (len(s["open"]) == 4, s))
RES.append(n["open"] == o["open"]); print("%s N8c %s" % ("GREEN" if RES[-1] else "RED  ", "" if RES[-1] else (n["open"], o["open"])))
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
print("CONTROL %d/%d red" % (sum(CTL), len(CTL)))
