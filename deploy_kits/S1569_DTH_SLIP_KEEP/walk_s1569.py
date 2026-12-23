#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1569.py -- S1569_DTH_SLIP_KEEP (NK Pathology, session 759, 23-Dec-2026): a DTH patient's slip photo kept until DTH has paid, through the real Flask mounts on
MADE-UP databases.   python3 -B walk_s1569.py <to/> <the other live lab files> <home_frame.py>  -> CONTROL, MUTANTS, WALK n/m last. Every name and number is made up."""
import base64
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import tempfile

KDIR = os.path.dirname(os.path.abspath(__file__))
MUT = (
    ("lab_slip.py", "if r and r.get(\"keep\") else h", "if False else h"),
    ("lab_slip.py", "            if st is None or st in closed:\n", "            if True:\n"),
    ("lab_slip.py", "        elif any(m > str(day or \"\")[:7] for m in cash):", "        elif any(m >= str(day or \"\")[:7] for m in cash):"),
    ("lab_slip.py", "        if not x or x[4]:\n            return None\n", "        if not x:\n            return None\n"),
    ("lab_slip.py", "            k = (s[0], s[1] or (k[1] if k else None), s[2])", "            k = k or (s[0], s[1], s[2])"),
    ("lab_slip.py", "    try:\n        kept(c, n)\n    except", "    try:\n        pass\n    except"),
    ("lab_slip.py", "if _num(ipd) and (_num(ipd),", "if ((_num(ipd),"),
    ("lab_slip.py", "            if (ca or 0) > 0:\n", "            if True:\n"),
)



def runs():
    import shutil
    import subprocess
    new, live, frame, top = [os.path.abspath(x) for x in sys.argv[1:4]] + [tempfile.mkdtemp(prefix="w1569m_")]
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, frame, "--one"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")      # noqa: E731
    last = lambda t: ([z for z in t.splitlines() if z.startswith("ONE ")] or ["ONE none"])[-1][4:]      # noqa: E731
    r = say(new)
    print(r)
    d = os.path.join(top, "old"); shutil.copytree(new, d)
    shutil.copy(os.path.join(KDIR, "was", "lab_slip.py"), d)
    c = last(say(d))
    red = 0
    for i, (fn, a, b) in enumerate(MUT):
        d = os.path.join(top, "m%d" % i); shutil.copytree(new, d)
        s = open(os.path.join(d, fn), encoding="utf-8").read()
        if s.count(a) != 1:
            print("MUTANT %d not found (%d)" % (i, s.count(a))); continue
        open(os.path.join(d, fn), "w", encoding="utf-8").write(s.replace(a, b))
        z = last(say(d))
        if "/" in z and z.split("/")[0] != z.split("/")[1]:
            red += 1
        else:
            print("MUTANT %d is %s: %s" % (i, z, a[:80]))
    shutil.rmtree(top, ignore_errors=True)
    print("CONTROL %s" % ("red" if "/" in c and c.split("/")[0] != c.split("/")[1] else "GREEN (proves nothing) %s" % c))
    print("MUTANTS %d/%d red" % (red, len(MUT)))
    print("WALK %s" % last(r))


if "--one" not in sys.argv:
    runs()
    raise SystemExit(0)
TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1569_")
os.makedirs(os.path.join(TMP, "dth"))
os.environ.update(HOME_FRAME=os.path.abspath(sys.argv[3]), CONSOLE_ATT_DIR=TMP, S1321_OFF=os.path.join(TMP, "no1321"), LAB_HOME=TMP, LAB_DB=os.path.join(TMP, "lab.db"), LAB_DTH_DB=os.path.join(TMP, "dth", "lab.db"),
                  LAB_KEYS=os.path.join(TMP, "none"), FIN_DB=os.path.join(TMP, "finance.db"), LAB_MASTERS_SRC=KDIR + "/made/masters_sources.json", LAB_PUSH_STUB=os.path.join(TMP, "p.jsonl"),
                  LAB_BEAT=os.path.join(TMP, "beat.json"), TILE_GRANTS_FILE=os.path.join(TMP, "grants.json"), LAB_STAFF_FRESH="0", LAB_CRIT_EVERY="0")
sys.path.insert(0, LIVE)
sys.path.insert(0, TO)
RES = []


def safe(name, fn):
    try:
        ok, why = fn()
    except Exception as ex:                                                # noqa: BLE001
        ok, why = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(ok))
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:1200]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
SET = [("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer,sandeep,surendra"), ("lab.journey.on", "1"), ("lab.collect.on", "1"), ("lab.journey.since", iso(25)),
       ("lab.journey.lead", "labmate"), ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)), ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez"),
       ("lab.dth.logins", "sandeep,surendra"), ("lab.collect.logins", "vikky,ranjit"), ("lab.centre.logins", "vikky,ranjit")]
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", SET)
f.execute("CREATE TABLE patient_ref (id INTEGER PRIMARY KEY, clinic_id TEXT NOT NULL UNIQUE, name TEXT, mobile TEXT, merged_into INTEGER)")
f.commit()
WHO = {"user": "sandeep"}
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
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
    x.commit()
    x.close()
with open(os.environ["LAB_BEAT"], "w", encoding="utf-8") as fh:
    json.dump({"received_ts": 0}, fh)
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402

app = Flask("w1569")
lab_door.init(app, lambda: f)
cl = app.test_client()
JPG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0" + b"made-up photo " * 200).decode()


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def as_(u):
    WHO["user"] = u


def post(u, path, body):
    as_(u)
    r = cl.post(path, data=json.dumps(body), content_type="application/json")
    return r.status_code, (r.get_json(silent=True) or {})



SLIPS = os.path.join(os.environ["LAB_HOME"], "slips")
FY = lambda d: ("%d-%02d" % ((int(d[:4]) if int(d[5:7]) >= 4 else int(d[:4]) - 1), ((int(d[:4]) if int(d[5:7]) >= 4 else int(d[:4]) - 1) + 1) % 100))      # noqa: E731
PH = {}


def con():
    import lab_slip as SL
    import lab_collect as LC
    LC.con().close()
    c = J.con()
    SL.ensure(c)
    import lab_dthpay as DP
    DP.ensure(c)
    c.commit()
    return c


def mk(name, kind, ipd, day, ago, sid=None, cancelled=None):
    """A collector's entry + its photo (its file too), the photo taken `ago` days back."""
    c = con()
    try:
        cid = c.execute("INSERT INTO lab_collect (kind, staff, place, day, ipd_no, urgent, state, who, at, sample_id, cancelled_at) VALUES (?,?,'DTH',?,?,0,'here','sandeep',?,?,?)",
                        (kind, "sandeep", day, ipd, day + " 10:00:00", sid, cancelled)).lastrowid
        os.makedirs(SLIPS, exist_ok=True)
        fn = "%032x.jpg" % (len(PH) + 1)
        open(os.path.join(SLIPS, fn), "wb").write(b"\xff\xd8\xff" + b"x" * 2000)
        i = c.execute("INSERT INTO lab_slip (fname, who, at, collect_id) VALUES (?,?,?,?)", (fn, "sandeep", iso(ago) + " 10:00:00", cid)).lastrowid
        c.commit()
    finally:
        c.close()
    PH[name] = (i, fn)
    return i


def gone(name):
    return bool(q("SELECT 1 FROM lab_slip WHERE id=? AND gone_at IS NOT NULL", PH[name][0])) and not os.path.exists(os.path.join(SLIPS, PH[name][1]))


def there(name):
    return bool(q("SELECT 1 FROM lab_slip WHERE id=? AND gone_at IS NULL", PH[name][0])) and os.path.exists(os.path.join(SLIPS, PH[name][1]))


def purge():
    import lab_slip as SL
    c = con()
    try:
        return SL.purge(c, 7)
    finally:
        c.close()


def stmt(paid_on, closed, cash=None):
    c = con()
    try:
        i = c.execute("INSERT INTO dthpay_stmt (paid_on, total, cash, at, closed_at) VALUES (?,?,?,?,?)", (paid_on, 1000, cash, paid_on + " 10:00:00", paid_on + " 11:00:00" if closed else None)).lastrowid
        c.commit()
        return i
    finally:
        c.close()


def line(st, ipd, fy):
    c = con()
    try:
        c.execute("INSERT INTO dthpay_line (stmt, key, state, month, paid, ipd, fy, at) VALUES (?,?,'paid',?,500,?,?,?)", (st, "i%s|%s" % (ipd, fy), iso(0)[:7], ipd, fy, iso(0) + " 10:00:00"))
        c.commit()
    finally:
        c.close()


D9 = iso(9)
D40 = iso(40)


def c01():
    mk("ay", "dth_ayushman", "5512", D9, 9)
    mk("tp0", "dth_tpa", "", D9, 9)
    mk("op", "dth_opd", None, D40, 40)
    mk("ip", "dth_ipd", "6601", D40, 40)
    mk("cen", "centre", None, D9, 9)
    mk("can", "dth_tpa", "7001", D9, 9, cancelled=D9 + " 12:00:00")
    mk("new", "centre", None, iso(1), 1)
    d, k, left = purge()
    return there("ay") and there("tp0") and there("op") and there("ip") and gone("cen") and gone("can") and there("new") and not left, (d, k, left, {x: there(x) for x in PH})


def c02():
    import lab_slip as SL
    as_("manoj")
    r = cl.get("/finance/lab/slip/img?id=%d" % PH["ay"][0])
    c = con()
    try:
        x = next((y for y in SL.rows(c) if y["id"] == PH["ay"][0]), None)
        n = next((y for y in SL.rows(c) if y["id"] == PH["new"][0]), None)
    finally:
        c.close()
    b = SL.button(x, {"sid": None, "bkey": "labpc|1"}, False) if x else ""
    b2 = SL.button(n, {"sid": None, "bkey": "labpc|2"}, False) if n else ""
    return r.status_code == 200 and "data-g='the day DTH has paid for it'" in b and "DTH has paid" not in b2 and "data-g='" in b2, (r.status_code, b[:300], b2[:200])


def c03():
    s1 = stmt(iso(0), False)
    line(s1, "5512", FY(D9))
    purge()
    a = there("ay")
    c = con()
    try:
        c.execute("UPDATE dthpay_stmt SET closed_at=? WHERE id=?", (iso(0) + " 12:00:00", s1))
        c.commit()
    finally:
        c.close()
    purge()
    return a and gone("ay"), (a, there("ay"))


def c04():
    line(None, "", FY(D9))
    line(None, "7777", FY(D9))
    purge()
    return there("tp0"), there("tp0")


def c05():
    stmt(D40[:7] + "-28", True, 3000)
    stmt(iso(0), True, None)
    purge()
    a = there("op") and there("ip")
    stmt(iso(0), True, 2500)
    purge()
    return a and gone("op") and gone("ip"), (a, there("op"), there("ip"))


def c06():
    c = con()
    try:
        sid = c.execute("INSERT INTO lab_sample (machine, day, lab_no, kind, ipd_no, who, at) VALUES ('m',?,'41','nkp',NULL,'shivani',?)", (D9, D9 + " 10:00:00")).lastrowid
        c.commit()
    finally:
        c.close()
    mk("re", "dth_ayushman", "8801", D9, 9, sid=sid)
    mk("re2", "dth_ayushman", "8802", D9, 9)
    purge()
    return gone("re") and there("re2"), (there("re"), there("re2"))


def c07():
    import lab_slip as SL
    mk("cen2", "centre", None, D9, 9)
    keep = SL._settled
    SL._settled = lambda c: (_ for _ in ()).throw(sqlite3.OperationalError("made-up"))
    try:
        d, k, left = purge()
    finally:
        SL._settled = keep
    a = there("cen2") and there("re2")
    purge()
    return a and gone("cen2") and there("re2") and d == 0, (a, d, k, left)


def c08():
    as_("manoj")
    h = cl.get("/finance/lab/slip/photos").get_data(as_text=True)
    return "a DTH patient's photo is kept until DTH has paid for it" in h and "Kept now · " in h, h[-600:]


def c09():
    mk("ay2", "dth_ayushman", "9901", D9, 9)
    c = con()
    try:
        c.execute("CREATE TABLE IF NOT EXISTS admissions (id INTEGER PRIMARY KEY, source TEXT, fy TEXT, scheme TEXT, month TEXT, name TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT)")
        c.execute("INSERT INTO admissions (source, scheme, ipd, fy, paid_month) VALUES ('excel','ayushman','9901',?,'Dec-26')", (FY(D9),))
        c.commit()
    finally:
        c.close()
    purge()
    return gone("ay2"), there("ay2")


for nm, fn in (("C01", c01), ("C02", c02), ("C03", c03), ("C04", c04), ("C05", c05), ("C06", c06), ("C07", c07), ("C08", c08), ("C09", c09)):
    safe(nm, fn)
print("ONE %d/%d" % (sum(RES), len(RES)))
