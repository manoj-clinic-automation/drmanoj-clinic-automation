#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1558.py -- S1558_LAB_REPEAT_LIST (NK Pathology, session 759, 23-Dec-2026): who is due a repeat test, through the real Flask mounts on MADE-UP databases.
   python3 -B walk_s1558.py <to/> <the other live lab files> <home_frame.py>  -> CONTROL, MUTANTS, WALK n/m last. Every name and number here is made up."""
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile

KDIR = os.path.dirname(os.path.abspath(__file__))
MUT = (                                                                    # (file, was, broken): each must turn a check red
    ("lab_repeat.py", "return 90 if v >= 6.5 or", "return 90 if v >= 7.5 or"),
    ("lab_repeat.py", "if booked.get(pk) and booked[pk] > r[\"d\"]:", "if False:"),
    ("lab_repeat.py", "    co = (\"%s\" % (company or \"\")).upper()\n", "    return False\n"),
    ("lab_repeat.py", "(\"yes\" if got[1] else \"no\")", "\"yes\""),
    ("lab_repeat.py", "    if not W.may_desk(u):\n", "    if False:\n"),
    ("lab_repeat.py", "got[0][-4:]", "got[0]"),
    ("lab_repeat.py", "\"late\" if LATE <= late <= DROP", "\"late\" if LATE <= late"),
    ("lab_repeat.py", "(x.get(\"name\") or \"\").upper() == \"TSH\") or not x.get(\"name\")", "(x.get(\"name\") or \"\").upper() == \"TSH\") or (key != \"tsh\" and not x.get(\"name\"))"),
    ("lab_repeat.py", "if p is None or (d, ref) >= (p[\"d\"], p[\"ref\"]):", "if p is None or (d, ref) <= (p[\"d\"], p[\"ref\"]):"),
    ("lab_repeat.py", "return 90 if v < 30 or", "return 90 if v < 20 or"),
    ("lab_repeat.py", "if p and p[1] and M.same_first(p[0], r[\"name\"]):", "if p and p[1]:"),
    ("lab_repeat.py", "return 90 if w == \"low\" else None", "return 90 if w in (\"low\", \"high\") else None"),
    ("lab_repeat.py", "\"soon\" if 0 < -late <= SOON", "\"soon\" if 0 < -late"),
)


def runs():
    import shutil
    import subprocess
    new, live, frame, top = [os.path.abspath(x) for x in sys.argv[1:4]] + [tempfile.mkdtemp(prefix="w1558m_")]
    say = lambda d: subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), d, live, frame, "--one"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")      # noqa: E731
    last = lambda t: ([z for z in t.splitlines() if z.startswith("ONE ")] or ["ONE none"])[-1][4:]      # noqa: E731
    r = say(new)
    print(r)
    d = os.path.join(top, "old"); shutil.copytree(new, d)
    shutil.copy(os.path.join(KDIR, "was", "lab_door.py"), d)
    c = last(say(d))
    red = 0
    for i, (fn, a, b) in enumerate(MUT):
        d = os.path.join(top, "m%d" % i); shutil.copytree(new, d)
        s = open(os.path.join(d, fn), encoding="utf-8").read()
        if s.count(a) != 1:
            print("MUTANT %d not found (%d)" % (i, s.count(a))); continue
        open(os.path.join(d, fn), "w", encoding="utf-8").write(s.replace(a, b))
        z = last(say(d))
        if "/" in z and z.split("/")[0] != z.split("/")[1]:                # a crash is no proof
            red += 1
        else:
            print("MUTANT %d is %s: %s" % (i, z, a[:80]))
    shutil.rmtree(top, ignore_errors=True)
    print("CONTROL %s" % ("red" if "/" in c and c.split("/")[0] != c.split("/")[1] else "GREEN (proves nothing) %s" % c))
    print("MUTANTS %d/%d red" % (red, len(MUT)))
    print("WALK %s" % last(r))


if "--one" not in sys.argv:                                                # the walk, its control and its mutants, each in a process of its own
    runs()
    raise SystemExit(0)
TO, LIVE = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
TMP = tempfile.mkdtemp(prefix="w1558_")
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
    print("%s %-4s %s" % ("GREEN" if ok else "RED  ", name, "" if ok else str(why)[:1500]))


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
D0 = dt.datetime.now(IST).date()
FIX = dt.datetime(D0.year, D0.month, D0.day, 16, 5, tzinfo=IST)
iso = lambda k: (D0 - dt.timedelta(days=k)).isoformat()                    # noqa: E731
fy = lambda d: "%d-%02d" % ((int(d[:4]), int(d[2:4]) + 1) if int(d[5:7]) >= 4 else (int(d[:4]) - 1, int(d[2:4])))      # noqa: E731
MOB = lambda n: "9" + "%09d" % (100000000 + n)                             # made up  # noqa: E731
f = sqlite3.connect(os.environ["FIN_DB"], check_same_thread=False)
f.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
f.executemany("INSERT INTO setting VALUES (?,?,NULL)", [
    ("darpan.owners", "manoj"), ("lab.staff.on", "1"), ("lab.staff.logins", "ranjit,sukhveer"), ("lab.journey.on", "1"), ("lab.collect.on", "1"), ("lab.journey.since", iso(25)), ("lab.journey.lead", "labmate"),
    ("lab.backlog.cut", iso(25)), ("lab.backlog.until", iso(-5)), ("lab.staff.since", iso(12)), ("lab.desk.logins", "bhawna"), ("lab.reception.logins", "shivani,alisha,shavez")])
f.execute("CREATE TABLE patient_ref (id INTEGER PRIMARY KEY, clinic_id TEXT NOT NULL UNIQUE, name TEXT, mobile TEXT, merged_into INTEGER)")
f.executemany("INSERT INTO patient_ref (clinic_id, name, mobile) VALUES (?,?,?)", [("601", "KAMLA GUPTA", MOB(61)), ("602", "SOMEBODY OTHER", MOB(62))])
f.commit()
WHO = {"user": "manoj"}
fa = type(sys)("finance_app")
fa.current_user = lambda: {"user": WHO["user"]} if WHO["user"] else {}
sys.modules["finance_app"] = fa
with open(os.path.join(LIVE, "lab_reader.py"), encoding="utf-8") as fh:
    SCHEMA = re.search(r'SCHEMA = """(.*?)"""', fh.read(), re.S).group(1)
L = sqlite3.connect(os.environ["LAB_DB"])
DL = sqlite3.connect(os.environ["LAB_DTH_DB"])
for x in (L, DL):
    x.executescript(SCHEMA)
    have = [r[1] for r in x.execute("PRAGMA table_info(bills)")]
    for col in ("req_no", "clinic_id"):
        if col not in have:
            x.execute("ALTER TABLE bills ADD COLUMN %s TEXT" % col)
    x.executescript("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i));CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT);")
L.execute("CREATE TABLE admissions (id INTEGER PRIMARY KEY, fy TEXT, scheme TEXT, sno INTEGER, month TEXT, name TEXT, doctor TEXT, doa TEXT, dod TEXT, ipd TEXT, uhid TEXT, amount REAL, paid_month TEXT, source TEXT)")
ROWS = json.load(open(KDIR + "/made/lm_rows.json", encoding="utf-8"))
J9 = lambda c, nm, ch: json.dumps({"Group": c[:3], "subgroup": c[3:6], "Tgrpcod": c[6:], "Desc": nm, "Charge": str(ch), "Reptday": "0", "booked_code": "", "TestNotInUse": "False"})      # noqa: E731
for i, (cd, nm, ch, _u) in enumerate(ROWS):
    if len(cd) == 9:
        L.execute("INSERT INTO lm_master VALUES ('TEST',?,?)", (i, J9(cd, nm, ch)))
L.executemany("INSERT INTO lm_master_meta VALUES (?,?)", [("asof", iso(0) + " 05:00:00"), ("copy", "x"), ("loaded_at", iso(0))])
HB, TSH, TP, VD, B12 = "G01S03T18", "G06S02T03", "G06S02T10", "G06S01T35", "G07S01T01"
LET = {HB: "GLYCOSYLATED HAEMOGLOBIN\nPatient's Value = %s\nNormal - 4.0 - 5.6 %%\nGood control 5.7 - 6.4",
       TSH: "THYROID STIMULATING HORMONE\nPatient's Value = %s\nNormal range = 0.4 - 4.5",
       TP: "T3 = 1.2 ng/mL 0.8 - 2.0\nT4 = 8.1 ug/dL 5.1 - 14.1\nTSH = %s uIU/mL 0.4 - 4.5",
       VD: "25 Hydroxy Vitamin D : %s ng/mL\nNormal value 30 - 100",
       B12: "VIT B12\nB12 TOTAL %s 211 - 911 pg/mL"}
N, LN = [0], [0]


def bill(k, name, tests, vals=None, sex="M", co="1 NKP", ref="DR ARORA, M.D.", req=None, cid=None, age="50 Yr."):
    """A bill k days ago; vals {code: value} are typed letters; a test with no value is booked only."""
    N[0] += 1
    r, d = "2620%04d" % N[0], iso(k)
    L.execute("INSERT INTO bills (source, refno, bill_date, fy, srlno, name, age, sex, refby, company, p_charge, disc, net, receipt, bal, cancelled, raw, asof, req_no, clinic_id) VALUES "
              "('labpc',?,?,?,?,?,?,?,?,?,600,0,600,600,0,0,'{}',?,?,?)", (r, d, fy(d), str(N[0]), name, age, sex, ref, co, iso(0) + " 15:07:00", req, cid))
    for t in tests:
        L.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,'',?)", (r, t, d))
    for t, v in (vals or {}).items():
        LN[0] += 1
        L.execute("INSERT INTO lm_letter (source, id, refno, code, text, digest, asof) VALUES ('labpc',?,?,?,?,'x',?)", ("L%d" % LN[0], r, t, LET[t] % v, iso(0)))
    return "labpc|" + r


for i in range(11):                                                       # enough letters read for every test (lab_typed.good): normal results, nobody due
    bill(40 + i, "NORMAL PERSON %s" % "ABCDEFGHIJK"[i], (HB, TSH, TP, VD, B12), {HB: "5.1", TSH: "2.1", TP: "1.9", VD: "45", B12: "420"})
P = {}
P["hb_now"] = bill(100, "RAMESH KUMAR SAXENA", (HB,), {HB: "8.2"})                       # due 10 days ago: now
P["hb_soon"] = bill(160, "LATA SINHA", (HB,), {HB: "6.0"}, sex="F")                      # 6 months: due in 20 days
P["hb_late"] = bill(200, "USHA TIWARI", (HB,), {HB: "7.0"}, sex="F")                     # due 110 days ago: late
P["hb_drop"] = bill(500, "OLD ONE", (HB,), {HB: "8.0"})                                  # due 410 days ago: dropped
P["hb_redo"] = bill(100, "BOOKED AGAIN", (HB,), {HB: "9.0"})
bill(5, "BOOKED AGAIN", (HB,))                                                           # booked again 5 days ago, no result yet
P["hb_old_hi"] = bill(150, "NOW FINE", (HB,), {HB: "8.8"}, sex="F")
bill(95, "Mrs. Now Fine", (HB,), {HB: "5.2"}, sex="F")                                   # the same patient, latest normal
bill(300, "LATER HIGH", (HB,), {HB: "5.2"})                                              # older normal ...
P["hb_later"] = bill(100, "LATER HIGH", (HB,), {HB: "8.1"})                              # ... the latest high: listed
P["hb_far"] = bill(60, "FAR FUTURE", (HB,), {HB: "6.1"}, sex="F")                        # due in 120 days: not yet
P["hb_dth"] = bill(100, "DTH PATIENT", (HB,), {HB: "8.5"}, co="DTH IPD")
P["hb_ctr"] = bill(100, "CENTRE PATIENT", (HB,), {HB: "8.6"}, req="7501")
P["hb_ref"] = bill(100, "BHATIA REFERRED", (HB,), {HB: "8.7"}, ref="DR BHATIA")
P["hb_clin"] = bill(100, "KAMLA GUPTA (601)", (HB,), {HB: "7.4"}, sex="F", cid="601", ref="Dr Manoj Agarwal")
P["hb_wrong"] = bill(100, "POOJA RANI", (HB,), {HB: "7.5"}, sex="F", cid="602")          # a clinic ID of somebody else
P["hb_yes"] = bill(100, "SUNITA DEVI", (HB,), {HB: "7.1"}, sex="F")
P["hb_yes2"] = bill(1, "SUNITA DEVI", (), sex="F")                                                # yesterday's visit: the number, 'may be reminded'
P["hb_no"] = bill(100, "ANIL VERMA", (HB,), {HB: "7.6"})
P["hb_no2"] = bill(1, "ANIL VERMA", ())                                                  # the number, no yes
P["tsh_now"] = bill(100, "NEHA SHARMA", (TSH,), {TSH: "7.8"}, sex="F")
P["tsh_low"] = bill(100, "GEETA PANDEY", (TSH,), {TSH: "0.21"}, sex="F")
P["tp_now"] = bill(100, "REKHA SINGH", (TP,), {TP: "11.2"}, sex="F")
P["vd_now"] = bill(100, "PRIYA AGARWAL", (VD,), {VD: "11.4"}, sex="F")
P["vd_25"] = bill(100, "VINOD YADAV", (VD,), {VD: "25"})
P["b12_now"] = bill(100, "RAJENDRA PRASAD", (B12,), {B12: "142"})
P["b12_hi"] = bill(100, "HIGH B TWELVE", (B12,), {B12: "1500"})
L.execute("CREATE TABLE IF NOT EXISTS lab_mob (id INTEGER PRIMARY KEY AUTOINCREMENT, sample_id INTEGER, bkey TEXT, mobile TEXT, src TEXT NOT NULL, clinic_id TEXT, remind INTEGER, who TEXT, at TEXT NOT NULL)")
L.executemany("INSERT INTO lab_mob (sample_id, bkey, mobile, src, clinic_id, remind, who, at) VALUES (NULL,?,?,'typed',NULL,?,'shivani',?)",
              [(P["hb_yes2"], MOB(81), 1, iso(1) + " 10:00:00"), (P["hb_no2"], MOB(82), 0, iso(1) + " 10:05:00")])
L.commit()
L.close()
DL.commit()
DL.close()


def q(sql, *a):
    c = sqlite3.connect(os.environ["LAB_DB"])
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def md5_all():
    return hashlib.md5("".join(repr(q("SELECT * FROM %s ORDER BY 1, 2" % t)) for t in ("bills", "bill_tests", "lm_letter", "lab_mob", "lm_master")).encode()).hexdigest() + \
        hashlib.md5(repr(f.execute("SELECT * FROM patient_ref ORDER BY 1").fetchall() + f.execute("SELECT * FROM setting ORDER BY 1").fetchall()).encode()).hexdigest()


MD0 = md5_all()
from flask import Flask                                                   # noqa: E402

import lab_door                                                           # noqa: E402
import lab_journey as J                                                   # noqa: E402
import lab_staff as LS                                                    # noqa: E402

CLK = [FIX]
J.now = lambda: CLK[0]
LS.now = lambda: CLK[0]
app = Flask("w1558")
lab_door.init(app, lambda: f)
cl = app.test_client()


def get(u, p):
    WHO["user"] = u
    r = cl.get(p)
    return r.status_code, r.get_data(as_text=True)


def names(t, w):
    s, h = get("manoj", "/finance/lab/repeat?t=%s&w=%s" % (t, w))
    if s != 200:
        raise AssertionError("status %s" % s)
    tb = h.split("<tbody>", 1)[1].split("</tbody>", 1)[0] if "<tbody>" in h else ""
    return [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<tr><td[^>]*>(.*?)</td>", tb)], h


def row_of(h, name):
    m = re.search(r"<tr><td[^>]*>%s</td>(.*?)</tr>" % re.escape(name), h)
    return re.sub(r"<[^>]+>", "|", m.group(1)) if m else ""


def c01():
    s, h = get("manoj", "/finance/lab/repeat")
    return s == 200 and "Repeat tests due" in h and "Nothing is sent" in h, (s, h[:300])


def c02():
    n, _h = names("hba1c", "now")
    want = {"RAMESH KUMAR SAXENA", "KAMLA GUPTA (601)", "POOJA RANI", "SUNITA DEVI", "ANIL VERMA", "LATER HIGH"}
    return set(n) == want, sorted(n)


def c03():
    a, _ = names("hba1c", "soon")
    b, _ = names("hba1c", "late")
    return a == ["LATA SINHA"] and b == ["USHA TIWARI"], (a, b)


def c04():
    n = names("hba1c", "now")[0] + names("hba1c", "soon")[0] + names("hba1c", "late")[0]
    bad = [x for x in ("FAR FUTURE", "BOOKED AGAIN", "NOW FINE", "Mrs. Now Fine", "DTH PATIENT", "CENTRE PATIENT", "BHATIA REFERRED", "OLD ONE") if x in n]
    return not bad, bad


def c05():
    _n, h = names("hba1c", "now")
    return ("Yes, said at reception \u00b7\u00b7%s" % MOB(81)[-4:] in row_of(h, "SUNITA DEVI") and "Number given, no yes to reminders \u00b7\u00b7%s" % MOB(82)[-4:] in row_of(h, "ANIL VERMA")
            and "Your patient, clinic number \u00b7\u00b7%s" % MOB(61)[-4:] in row_of(h, "KAMLA GUPTA (601)") and "No number yet" in row_of(h, "POOJA RANI")
            and "No number yet" in row_of(h, "RAMESH KUMAR SAXENA")), [row_of(h, x) for x in ("SUNITA DEVI", "ANIL VERMA", "KAMLA GUPTA (601)", "POOJA RANI")]


def c06():
    hs = "".join(names(t, w)[1] for t in ("hba1c", "tsh", "vitd", "b12") for w in ("now", "soon", "late"))
    full = [m for m in (MOB(81), MOB(82), MOB(61), MOB(62)) if m in hs or m[-5:] in hs]
    return not full, full


def c07():
    a, _ = names("tsh", "now")
    return set(a) == {"NEHA SHARMA", "GEETA PANDEY", "REKHA SINGH"}, a


def c08():
    a, _ = names("vitd", "now")
    b, _ = names("b12", "now")
    return set(a) == {"PRIYA AGARWAL", "VINOD YADAV"} and b == ["RAJENDRA PRASAD"], (a, b)


def c09():
    _n, h = names("hba1c", "now")
    r = row_of(h, "RAMESH KUMAR SAXENA")
    d = (D0 - dt.timedelta(days=100)); e = d + dt.timedelta(days=90)
    return "8.2 %" in r and "%02d " % d.day in r and "%02d " % e.day in r and "Dr Manoj Agarwal (you)" in row_of(h, "KAMLA GUPTA (601)"), r


def c10():
    out = []
    for u, want in (("bhawna", 200), ("shivani", 403), ("ranjit", 403), ("", 403), ("manoj", 200)):
        s, _h = get(u, "/finance/lab/repeat")
        out.append((u, s))
        if s != want:
            return False, out
    return True, out


def c11():
    s, h = get("manoj", "/finance/lab/me")
    return s == 200 and "/finance/lab/repeat" in h, (s, re.findall(r"href=.{0,40}repeat.{0,20}", h)[:2])


def c12():
    s, h = get("manoj", "/finance/lab/repeat")
    m = re.findall(r"<b style='font-size:30px;line-height:1.1'>([^<]*)</b>", h)
    return m == ["6", "3", "2", "1"], m


def c13():
    return md5_all() == MD0, "a table changed"


for nm, fn in (("C01", c01), ("C02", c02), ("C03", c03), ("C04", c04), ("C05", c05), ("C06", c06), ("C07", c07), ("C08", c08), ("C09", c09), ("C10", c10), ("C11", c11), ("C12", c12), ("C13", c13)):
    safe(nm, fn)
print("ONE %d/%d" % (sum(RES), len(RES)))
