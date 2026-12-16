#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1416.py -- S1416_LAB_CRIT_SCALE (NK Pathology, session 721, 16-Dec-2026) on MADE-UP databases, through the real
reader (read_delta of a real small-update zip), the real list, the real push. No server file, no real data.
  python3 -B walk_s1416.py <folder with lab_critical.py . lab_bhawna.py . lab_reader.py> <the other live lab_*.py> -> 'WALK n/m'
  (W1416_OLD=1: the list is opened by the old rules first, as it stood on 16-Dec 15:00; needs the kit's was/)"""
import datetime as dt
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

TO, LIVE, ME = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), os.path.abspath(__file__)
WAS = os.path.join(os.path.dirname(ME), "was")
PART = os.environ.get("W1416_PART")
TMP = os.environ.get("W1416_TMP") or tempfile.mkdtemp(prefix="w1416_")
STUB = os.path.join(TMP, "pushes")
os.environ.update(LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), FIN_DB=os.path.join(TMP, "fin.db"), LAB_PUSH_STUB=STUB,
                  LAB_CRIT_EVERY="0", LAB_KEYS=os.path.join(TMP, "n"), LAB_MASTERS_SRC=os.path.join(TMP, "m"),
                  LAB_BEAT=os.path.join(TMP, "beat"))
sys.path.insert(0, LIVE)
sys.path.insert(0, WAS if PART else TO)
import lab_critical as CR                                                  # noqa: E402
import lab_journey as J                                                    # noqa: E402

if PART == "old_list":                                     # 15:00 16-Dec: the list as the old rules opened it
    import lab_alerts as AL0
    AL0.tick()
    c = J.con()
    print(len(CR.open_list(c, force=True)))
    sys.exit(0)
import lab_alerts as AL                                                    # noqa: E402
import lab_reader as R                                                     # noqa: E402

RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:420]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
T = dt.datetime.now(IST).date()
D = lambda k: (T - dt.timedelta(days=k)).isoformat()                       # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"])
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.execute("INSERT INTO setting VALUES ('lab.journey.on','1',NULL)")
f.commit()
NAMES = {"01": ("PLATELET COUNT", "Lacs/cu.mm"), "02": ("TOTAL LEUCOCYTIC COUNT", "/cu.mm"), "03": ("HAEMOGLOBIN", "g/dL"),
         "04": ("Serum Ionic Calcium", "mg/dL"), "05": ("SERUM SODIUM", "mmol/L")}
code = lambda k: "G01S01T" + k                                             # noqa: E731
TESTT = {"group": [], "subgroup": [], "tgrpcod": [], "meas": []}
for k_, (_n, u_) in NAMES.items():
    for a_, b_ in (("group", "G01"), ("subgroup", "S01"), ("tgrpcod", "T" + k_), ("meas", u_)):
        TESTT[a_].append(b_)
# (bill, day, test, value, from, to, truly critical)
ROWS = (("B1", 0, "01", "1.52", "1.50", "4.00", 0), ("B2", 3, "01", "2.11", "1.50", "4.00", 0), ("B3", 0, "02", "3660", "4000", "11000", 0),
        ("B4", 0, "02", "24290", "4000", "11000", 0), ("B5", 0, "02", "7800", "4000", "11000", 0), ("B6", 3, "03", "6.3", "12", "16", 1),
        ("B7", 1, "02", "156", "Words", "", 1), ("B8", 0, "01", "0.14", "1.50", "4.00", 1), ("B9", 0, "04", "4.35", "4.4", "5.4", 0),
        ("B10", 0, "02", "1500", "4000", "11000", 1), ("B11", 0, "05", "112", "135", "145", 1))


def tables(test=True, rows=ROWS):
    pt = {"refno": [r[0] for r in rows], "date": [D(r[1]) for r in rows], "srlno": [str(10 + i) for i in range(len(rows))],
          "name": ["MADE UP %s" % r[0] for r in rows]}
    rv = {"refno": [r[0] for r in rows], "code": [code(r[2]) for r in rows], "id": [str(100 + i) for i in range(len(rows))],
          "value1": [r[3] for r in rows], "normalvalfrom": [r[4] for r in rows], "normalvalto": [r[5] for r in rows]}
    t = {"patient": pt, "resultvalue1": rv}
    if test:
        t["test"] = TESTT
    return t


def send(c, n, test):
    p = os.path.join(TMP, "labpc_u%d.zip" % n)
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("DELTA.json", json.dumps({"format": 1, "source": "labpc", "asof": "%s 15:%02d:00" % (D(0), n),
                                             "tables": tables(test)}))
    c.execute("BEGIN IMMEDIATE")
    R.read_delta(c, os.path.basename(p), p, "labpc")
    c.execute("COMMIT")


def q(sql):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql).fetchall()
    finally:
        c.close()


rc = R.connect(os.environ["LAB_DB"])
for s_ in ("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i))",
           "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT)"):
    rc.execute(s_)
for i_, (k_, (n_, _u)) in enumerate(NAMES.items()):
    rc.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i_, json.dumps({"Group": "G01", "subgroup": "S01", "Tgrpcod": "T" + k_,
                                                                             "Desc": n_, "Reptday": "0"})))
rc.execute("CREATE TABLE lab_push_sent (pkey TEXT PRIMARY KEY, who TEXT, at TEXT, sent INTEGER, failed INTEGER)")
rc.execute("INSERT INTO lab_push_sent VALUES ('seed','cron','',0,0)")        # phones have rung before: this is no first run
open(STUB, "a", encoding="utf-8").close()
TRUE = sorted(r[0] for r in ROWS if r[6])


def opened():
    c = J.con()
    try:
        return sorted(x["bkey"].split("|")[1] for x in CR.open_list(c, force=True))
    finally:
        c.close()


def R1():
    """the reader: a small update, which has no test list, keeps the units; before, it blanked them"""
    send(rc, 1, True)
    a = q("SELECT COUNT(*) FROM lm_results WHERE unit IS NULL")[0][0]
    send(rc, 2, False)
    rc.execute("UPDATE lm_results_ref SET digest='x'")
    send(rc, 3, False)
    b = q("SELECT COUNT(*) FROM lm_results WHERE unit IS NULL")[0][0]
    return a == 0 and b == 0, (a, b)


def R2():
    """units already blanked are put back once, from what is held"""
    rc.execute("DELETE FROM lm_units")
    rc.execute("DELETE FROM settings WHERE k='units_rule'")
    rc.execute("INSERT INTO lm_results (source, refno, rid, code, value, unit, asof) SELECT 'labpc','OLD'||code,'1',code,'5',unit,'2026-01-01'"
               " FROM lm_results GROUP BY code")
    rc.execute("UPDATE lm_results SET unit=NULL WHERE refno NOT LIKE 'OLD%'")
    x = R.reunit(rc)
    n = q("SELECT COUNT(*) FROM lm_results WHERE unit IS NULL")[0][0]
    return x == (5, len(ROWS)) and n == 0 and R.reunit(rc) is None, (x, n)


def C1():
    """15:00 again: every unit blank. The old rules open the false ones and ring; the new file withdraws exactly those,
    without anyone's approval, rings nobody for them, and keeps every true one"""
    rc.execute("UPDATE lm_results SET unit=NULL")
    n_old = subprocess.run([sys.executable, "-W", "ignore", "-B", ME, TO, LIVE], capture_output=True, text=True,
                           env=dict(os.environ, W1416_PART="old_list", W1416_TMP=TMP)).stdout.strip().splitlines()[-1]
    n0 = len(open(STUB).readlines()) if os.path.isfile(STUB) else 0
    now = opened()
    AL.tick()
    rang = [json.loads(x)["payload"]["body"] for x in (open(STUB).readlines()[n0:] if os.path.isfile(STUB) else [])]
    gone = q("SELECT COUNT(*) FROM lab_critical WHERE close_value LIKE 'not critical%' AND approved_by IS NULL")[0][0]
    false_rang = [b for b in rang if not any("MADE UP %s " % t in b + " " for t in TRUE)]
    return int(n_old) > len(TRUE) and now == TRUE and gone >= 4 and not false_rang, (n_old, now, TRUE, gone, false_rang)


def C2():
    """the platelets of 0.14 lakh, the count of 1500, the sodium of 112 are found with no unit at all (the old thousands
    rule MISSED a low platelet count per cu mm)"""
    miss = [x for x in ("B8", "B10", "B11", "B6", "B7") if x not in opened()]
    return not miss and CR.is_critical("PLATELET COUNT", None, "15000", "150000", "400000") == "low", miss


def C3():
    """the scale: by the report's own range first, then the unit as labs write it; and when nothing says it, shown"""
    P, W = "PLATELET COUNT", "TOTAL LEUCOCYTIC COUNT"
    cases = ((P, "", "1.52", "1.50", "4.00", None), (P, "Lacs", "0.18", "", "", "low"), (P, "Lacs/cu.mm", "1.1", "", "", None),
             (P, "cu.mm", "152000", "", "", None), (P, "/cu.mm", "12000", "", "", "low"), (P, "10^3/uL", "152", "150", "450", None),
             (P, "10^3/µL", "12", "", "", "low"), (P, None, "15000", "", "", "low"), (P, None, "180", "", "", None),
             (P, "x10^3", "1.6", "1.5", "4.0", None), (W, "", "24290", "4000", "11000", None), (W, "", "31000", "4000", "11000", "high"),
             (W, "", "1900", "4000", "11000", "low"), (W, "cu.mm", "3660", "", "", None), (W, "10^3/uL", "7.8", "", "", None),
             (W, "10^3/uL", "45", "4", "11", "high"), (W, "thou/cumm", "1.2", "", "", "low"), (W, None, "156", "Words", "", "high"),
             (W, None, "7800", "", "", None), (W, "", "11,530", "4,000", "11,000", None), (W, "", "40,000", "4,000", "11,000", "high"),
             ("Serum Ionic Calcium", "", "4.35", "4.4", "5.4", None), ("Serum Ionic Calcium", "", "2.9", "4.4", "5.4", "low"),
             ("Ionised Calcium", "", "0.7", "1.1", "1.35", "low"), ("SERUM CALCIUM", "", "6.0", "8.5", "10.5", "low"),
             ("SERUM CALCIUM", "", "9.0", "8.5", "10.5", None), ("HAEMOGLOBIN", "", "6.3", "12", "16", "low"),
             ("HAEMOGLOBIN", "g/dL", "6.3", "", "", "low"), ("GLYCOSYLATED HAEMOGLOBIN", "%", "6.3", "4", "6", None),
             ("MEAN CORPUSCULAR HAEMOGLOBIN", "pg", "26", "27", "33", None), ("SERUM POTASSIUM", "", "6.8", "3.5", "5.1", "high"),
             ("SERUM SODIUM", "", "112", "135", "145", "low"))
    bad = [(n, u, v, a, b, want, CR.is_critical(n, u, v, a, b)) for n, u, v, a, b, want in cases
           if CR.is_critical(n, u, v, a, b) != want]
    return not bad, bad


def C4():
    """units back -> the same list; blank again -> the same list: nothing flaps, nobody is rung twice"""
    n0 = len(open(STUB).readlines())
    a = opened()
    for k, (_n, u) in NAMES.items():
        rc.execute("UPDATE lm_results SET unit=? WHERE code=?", (u, code(k)))
    b = opened()
    AL.tick()
    rc.execute("UPDATE lm_results SET unit=NULL")
    d = opened()
    AL.tick()
    return a == b == d == TRUE and len(open(STUB).readlines()) == n0, (a, b, d, n0, len(open(STUB).readlines()))


for nm, fn in (("R1", R1), ("R2", R2), ("C3", C3), ("C1", C1), ("C2", C2), ("C4", C4)):
    safe(nm, fn)
rc.close()
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
