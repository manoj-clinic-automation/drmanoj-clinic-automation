#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1685.py <to> <live> [--one] -- S1685_LAB_NEXT_NK_SLIP (NK Pathology, session 798, 26-Dec-2026). Made-up data only (no patient of the lab):
a lab.db in Labmate's own shape (lab_reader.py's SCHEMA from <live>), the real lab pages mounted by the real lab_door.py from <to> then <live>,
every Save through the real route. NK's counter book 8401-8500 registered 2 days ago, used 8405-8412 in order (the 25/26-Dec shape).
N01-N12. Without --one: the walk on <to>, the CONTROL (was/lab_door.py: no mount, must go red), the MUTANTS (each must go red), 'WALK n/m' last."""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

KDIR = os.path.dirname(os.path.abspath(__file__))
MUT = (
    ("lab_slipnext.py", "if off() or request.args or not", "if off() or not"),
    ("lab_slipnext.py", "n = first if hi is None else hi + 1", "n = first if hi is None else hi"),
    ("lab_slipnext.py", "        nums += [int(x) for x in b[\"cancel_list\"]]\n", ""),
    ("lab_slipnext.py", "            nums += [int(J.norm_num(r[0])) for r in c.execute(q2, a2) if (J.norm_num(r[0]) or \"\").isdigit()]\n", ""),
    ("lab_slipnext.py", "return (n if n <= last else None), (first, last)", "return n, (first, last)"),
    ("lab_slipnext.py", "    return os.path.exists(OFF)", "    return False"),
    ("lab_slipnext.py", "    if m is None or m.group(1) != J.today():", "    if m is None:"),
    ("lab_slipnext.py", "        if b[\"family\"] != FAMILY:", "        if False:"),
)


def runs():
    new, live = [os.path.abspath(x) for x in sys.argv[1:3]]
    top = tempfile.mkdtemp(prefix="w1685m_")
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, "--one"], stdout=subprocess.PIPE,      # noqa: E731
                                   stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")
    last = lambda t: ([z for z in t.splitlines() if z.startswith("ONE ")] or ["ONE none"])[-1][4:]      # noqa: E731
    red = lambda z: "/" in z and z.split("/")[0] != z.split("/")[1]      # noqa: E731
    r = say(new)
    print(r)
    d = os.path.join(top, "old")
    os.makedirs(d)
    shutil.copy(os.path.join(KDIR, "was", "lab_door.py"), d)
    c = last(say(d))
    n = 0
    for i, (fn, a, b) in enumerate(MUT):
        d = os.path.join(top, "m%d" % i)
        shutil.copytree(new, d)
        s = open(os.path.join(d, fn), encoding="utf-8").read()
        if s.count(a) != 1:
            print("MUTANT %d not found (%d)" % (i, s.count(a)))
            continue
        open(os.path.join(d, fn), "w", encoding="utf-8").write(s.replace(a, b))
        z = last(say(d))
        if red(z):
            n += 1
        else:
            print("MUTANT %d is %s: %s" % (i, z, a[:80]))
    shutil.rmtree(top, ignore_errors=True)
    print("CONTROL %s" % ("red" if red(c) else "GREEN (proves nothing) %s" % c))
    print("MUTANTS %d/%d red" % (n, len(MUT)))
    print("WALK %s" % last(r))


if "--one" not in sys.argv:
    runs()
    raise SystemExit(0)

TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1685_")
os.makedirs(os.path.join(TMP, "dth"))
os.makedirs(os.path.join(TMP, "_off"))
os.environ.update(CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"),
                  LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"), LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"),
                  LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"), LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"),
                  LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0", LAB_RPY=sys.executable)
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:700]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 0, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
T = iso(0)
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"), ("lab.collect.on", "1"),
    ("lab.journey.since", iso(25)), ("lab.journey.lead", "labmate"), ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)),
    ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez"),
    ("lab.dth.logins", "sandeep,surendra"), ("lab.urine.since", iso(20)), ("lab.report.logins", "shavez")])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
for p in (os.environ["LAB_DB"], os.environ["LAB_DTH_DB"]):
    x = sqlite3.connect(p)
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));"
                    "CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
    x.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", T + " 05:00:00"), ("copy", "x"), ("loaded_at", T)])
    x.commit()
    x.close()
with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": 0}, fh)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402

J.now = lambda: FIX
LS.now = lambda: FIX
app = Flask("w1685")
lab_door.init(app, lambda: f)
cl = app.test_client()
OFF = os.path.join(TMP, "_off", "SLIPNEXT_OFF")


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        out = c.execute(sql, a).fetchall()
        c.commit()
        return out
    finally:
        c.close()


def lm_md5():
    return hashlib.md5("".join(repr(q("SELECT * FROM %s ORDER BY 1, 2" % t)) for t in ("bills", "bill_tests", "lm_master")).encode()).hexdigest()


def get(u, p):
    WHO["user"] = u
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def post(u, p, body):
    WHO["user"] = u
    r = cl.post(p, data=json.dumps(body), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})


def box(h):
    m = re.search(r"<input class='in' id='slip'[^>]*>", h)
    return m.group(0) if m else ""


def val(h):
    m = re.search(r"value='(\d+)'", box(h))
    return m.group(1) if m else None


get("shivani", "/finance/lab/r")
q("INSERT INTO lab_book (first_no, last_no, family, since, who, at) VALUES (8401, 8500, 'Lab counter', ?, 'shivani', ?)", iso(2), iso(2) + " 10:00:00")
SAVED = []
for i, s in enumerate(range(8405, 8413)):
    _s, j = post("shivani", "/finance/lab/j/api", {"a": "save", "kind": "lab", "day": T if i >= 3 else iso(1), "lab": str(i + 1), "slip": str(s),
                                                   "cash": "100", "confirm": 1})
    SAVED.append(bool(j.get("ok")))
LM0 = lm_md5()


def n01():                                                                 # the plain form: 8413 filled, the line, the script
    s, h = get("shivani", "/finance/lab/r")
    return (all(SAVED) and s == 200 and val(h) == "8413" and "data-next='8413'" in box(h) and "NK की अगली स्लिप · बदल सकते हैं" in h
            and "/*s1685*/" in h), (SAVED, s, box(h))


def n02():                                                                 # Labmate's Req. No. counts as used
    q("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, cancelled, raw, asof, req_no) VALUES ('labpc','16859001',?,'2026-27','9','MADE UP',0,'{}',?,'8414')",
      T + " 15:00:00", T + " 15:00:00")
    s, h = get("shivani", "/finance/lab/r")
    return val(h) == "8415", box(h)


def n03():                                                                 # a slip written cancelled counts as used
    q("INSERT INTO lab_slip_cancel (slip_no, who, at) VALUES ('8416','shivani',?)", T + " 15:10:00")
    s, h = get("shivani", "/finance/lab/r")
    return val(h) == "8417", box(h)


def n04():                                                                 # the filled number saves, and the next form says 8418
    s, j = post("shivani", "/finance/lab/j/api", {"a": "save", "kind": "lab", "day": T, "lab": "20", "slip": "8417", "cash": "100", "confirm": 1})
    s2, h = get("shivani", "/finance/lab/r")
    return j.get("ok") and val(h) == "8418", (j, box(h))


def n05():                                                                 # any link that fills the form itself, the DTH tab, yesterday: as before
    outs = {p: val(get("shivani", p)[1]) for p in ("/finance/lab/r?k=dth", "/finance/lab/r?din=kal", "/finance/lab/r?held=1", "/finance/lab/r?pe=1")}
    return all(v is None for v in outs.values()), outs


def n06():                                                                 # the switch: the form exactly as without this kit
    open(OFF, "w").close()
    try:
        s, h = get("shivani", "/finance/lab/r")
    finally:
        os.remove(OFF)
    return val(h) is None and "/*s1685*/" not in h and "NK की अगली" not in h, box(h)


def n07():                                                                 # S1679's own script and the Save still on the page
    s, h = get("shivani", "/finance/lab/r")
    return "/*s1679*/" in h and "/*s1679b*/" in h and h.count("{a:'save',kind:'lab'") == 1, (h.count("/*s1679"),)


def n08():                                                                 # a centre's slip typed over: saved as that centre's (on its way), the NK next unchanged
    s, j = post("shivani", "/finance/lab/j/api", {"a": "save", "kind": "lab", "day": T, "lab": "21", "slip": "7950", "bal": "500"})
    s2, h = get("shivani", "/finance/lab/r?x=1")
    s3, h3 = get("shivani", "/finance/lab/r")
    return j.get("ok") and j.get("held") and val(h3) == "8418", (j, box(h3))


def n09():                                                                 # a new book registered: its own numbers, and full = nothing filled
    q("INSERT INTO lab_book (first_no, last_no, family, since, who, at) VALUES (8501, 8502, 'Lab counter', ?, 'shivani', ?)", T, T + " 15:30:00")
    s, h = get("shivani", "/finance/lab/r")
    a = val(h)
    for i, sl in enumerate(("8501", "8502")):
        post("shivani", "/finance/lab/j/api", {"a": "save", "kind": "lab", "day": T, "lab": str(30 + i), "slip": sl, "cash": "100", "confirm": 1})
    s, h2 = get("shivani", "/finance/lab/r")
    return a == "8501" and val(h2) is None and "NK की बुक 8501–8502 पूरी" in h2, (a, box(h2))


def n10():                                                                 # reception's page only: a collector and nobody are not given it
    s, h = get("sandeep", "/finance/lab/r")
    s2, h2 = get("", "/finance/lab/r")
    return "/*s1685*/" not in h and "/*s1685*/" not in h2, (s, s2)


def n11():                                                                 # Labmate's tables never written by the page
    a = lm_md5()
    get("shivani", "/finance/lab/r")
    return lm_md5() == a, "Labmate's tables changed"


def n12():                                                                 # a form of another day (if ever plain): not filled
    import lab_slipnext as SN
    s, h = get("shivani", "/finance/lab/r")
    old = h.replace("{a:'save',kind:'lab',day:'%s'" % T, "{a:'save',kind:'lab',day:'%s'" % iso(1))
    raw = re.sub(r" value='\d+' data-next='\d+'", "", old).replace(" <span class='hint'>NK की अगली स्लिप · बदल सकते हैं</span>", "")
    c = J.con()
    try:
        out = SN.fill(raw, c)
    finally:
        c.close()
    return SN.BOX in raw and out == raw, box(out)


for nm, fn in (("N01", n01), ("N02", n02), ("N03", n03), ("N04", n04), ("N05", n05), ("N06", n06), ("N07", n07), ("N08", n08), ("N12", n12), ("N09", n09), ("N10", n10), ("N11", n11)):
    safe(nm, fn)
print("ONE %d/%d" % (sum(RES), len(RES)))
