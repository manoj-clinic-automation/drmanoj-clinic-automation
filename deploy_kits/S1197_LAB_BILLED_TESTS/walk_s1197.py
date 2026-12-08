#!/usr/bin/env python3
"""walk_s1197.py -- the page walk of kit S1197_LAB_BILLED_TESTS (S1194-S1196's walk + billed tests) (S1194's walk + Labmate's own test_master shape) on MADE-UP
data (never the real lab.db).

  python3 walk_s1194.py <to-dir> [mutant]
Builds a made-up lab.db (lab_k2's own schema + the reader's tables) and a made-up finance db in a temp folder,
mounts the kit's lab_door.py on a real Flask app exactly as finance_app does (import lab_door; lab_door.init(app, db)),
and checks the page, the Excel file, the owner gate, the read-only connection and lab_k2.py's report.
A mutant name applies one known fault to a temp copy of the kit: the walk must then go red (the control).
Prints one line per check and last 'WALK passed/total'.
"""
import hashlib
import io
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import types
import zipfile
import xml.etree.ElementTree as ET

TO = os.path.abspath(sys.argv[1])
MUT = sys.argv[2] if len(sys.argv) > 2 else ""
FROM_DOOR = ("1410793e4f50b645ed183d8898ef5147", 34611)            # lab_door.py as live (S655), bytes it starts with
MUTANTS = {
    "noowner": ("lab_discharge.py", "return bool(u) and u in _owners()", "return True"),
    "billno": ("lab_discharge.py", "SELECT admission_id, kind, ref, date, amount, tests, match FROM admission_bill",
               "SELECT admission_id, kind, ref, date, amount, ref, match FROM admission_bill"),
    "nobilled": ("lab_discharge.py", 'if not (refs and _has(c, "bill_tests") and _has_col(c, "bill_tests", "booked")):',
                 "if True:"),
    "paid": ("lab_discharge.py", '"unpaid": [a for a in adm if not a["paid"]]', '"unpaid": [a for a in adm if not a["amount"]]'),
    "k2count": ("lab_k2.py", "COUNT(DISTINCT a.id), COUNT(DISTINCT b.admission_id)", "COUNT(*), COUNT(DISTINCT b.admission_id)"),
    "lmonly": ("lab_discharge.py", '"NOT EXISTS (SELECT 1 FROM admissions a WHERE a.source=\'excel\' AND a.ipd=l.ipd_no AND a.fy=l.fy)"]',
               '"1=1"]'),
    "codecol": ("lab_discharge.py", "        if n > cnt:\n", "        if False:\n"),
    "namefirst": ("lab_discharge.py", 'NAME_KEYS = ("desc", ', 'NAME_KEYS = ("name", "desc", '),
    "rw": ("lab_discharge.py", 'c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)\n    c.execute("PRAGMA query_only=1")',
           'c = sqlite3.connect("file:%s?mode=rwc" % p, uri=True, timeout=10)'),
}
TMP = tempfile.mkdtemp(prefix="w1194_")
RES = []


def ok(name, cond, why=""):
    RES.append(bool(cond))
    print("%s %s%s" % ("ok " if cond else "RED", name, "" if cond else " -- " + str(why)[:220]))


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


# ------------------------------------------------------------------ the kit, mutated if asked
KIT = os.path.join(TMP, "to")
shutil.copytree(TO, KIT, ignore=shutil.ignore_patterns("__pycache__"))
if MUT:
    f, a, b = MUTANTS[MUT]
    s = open(os.path.join(KIT, f), encoding="utf-8").read()
    assert s.count(a) == 1, "mutant %s does not apply" % MUT
    open(os.path.join(KIT, f), "w", encoding="utf-8").write(s.replace(a, b))

# ------------------------------------------------------------------ made-up data
LAB = os.path.join(TMP, "labdata")
os.makedirs(LAB)
DB = os.path.join(LAB, "lab.db")
os.environ["LAB_HOME"] = LAB
os.environ["LAB_DB"] = DB
sys.path.insert(0, KIT)
import lab_k2                                                          # noqa: E402
c = lab_k2.connect()
c.executescript("""
CREATE TABLE IF NOT EXISTS bills (source TEXT, refno TEXT, bill_date TEXT, fy TEXT, srlno TEXT, name TEXT, age TEXT,
  sex TEXT, company TEXT, refby TEXT, p_charge REAL, disc REAL, net REAL, receipt REAL, bal REAL, oth_refno TEXT,
  ipd_no TEXT, cancelled INTEGER, type TEXT, raw TEXT, asof TEXT, copy TEXT, first_copy TEXT, PRIMARY KEY (source, refno));
CREATE TABLE IF NOT EXISTS bill_tests (source TEXT, refno TEXT, code TEXT, reported TEXT, asof TEXT, booked TEXT,
  PRIMARY KEY (source, refno, code));
CREATE TABLE IF NOT EXISTS test_master (source TEXT, key TEXT, row TEXT, asof TEXT, PRIMARY KEY (source, key));
CREATE TABLE IF NOT EXISTS admissions_labmate (ipd_no TEXT, fy TEXT, class TEXT, companies TEXT, first_bill TEXT,
  last_bill TEXT, bills INTEGER, net_total REAL, PRIMARY KEY (ipd_no, fy));
""")
ADM = [  # fy, scheme, sno, month, name, doctor, doa, dod, ipd, uhid, amount, paid
    ("2025-26", "ayushman", 1, "Nov-25", "Asha Walkone", "Dr Made Up", "2025-11-14", "2025-11-19", "4471", None, 2350, None),
    ("2025-26", "tpa", 1, "46023", "Sunita Walktwo", "Dr Made Up", "2026-01-02", "2026-01-05", "5012", "UH-1", 4100, "46082"),
    ("2025-26", "ayushman", 2, "Feb-26", "Arif <b>Walkthree</b>", "Dr Other", "2026-02-21", "2026-02-24", None, None, 1250, None),
    ("2025-26", "tpa", 2, "Mar-26", "Kamla Walkfour", "Dr Other", "2026-03-09", "2026-03-12", "5521", "UH-9", 3300, "May-26"),
    ("2025-26", "ayushman", 3, "Jun-25", "Nobody Walkfive", "Dr Other", "2025-06-10", "2025-06-12", "5600", None, 900, ""),
    ("2024-25", "ayushman", 1, "Aug-24", "Old Walksix", "Dr Made Up", "2024-08-01", "2024-08-03", "300", None, 500, "Sep-24"),
]
for r in ADM:
    c.execute("INSERT INTO admissions (fy, scheme, sheet, sno, month, name, name_key, doctor, doa, dod, ipd, uhid, amount,"
              " paid_month, source, loaded_from, loaded_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,'excel','walk','walk')",
              (r[0], r[1], "%s %s" % (r[1].title(), r[0]), r[2], r[3], r[4], lab_k2.name_key(r[4]), r[5], r[6], r[7], r[8],
               r[9], r[10], r[11]))
ID = {r[0]: r[1] for r in c.execute("SELECT name, id FROM admissions")}
BILLS = [  # ref, date, fy, name, company, net, ipd, adm name, match, codes
    ("RF90001", "2025-11-14", "2025-26", "ASHA WALKONE", "DTH AYUSHMAN", 1050, "4471", "Asha Walkone", "ipd", "101, 102"),
    ("RF90002", "2025-11-16", "2025-26", "ASHA WALKONE", "DTH AYUSHMAN", 1300, "4471", "Asha Walkone", "ipd", "101"),
    ("RF90003", "2026-01-02", "2025-26", "SUNITA WALKTWO", "DTH CASHLESS", 2600, "5012", "Sunita Walktwo", "ipd", "102"),
    ("RF90004", "2026-01-04", "2025-26", "SUNITA WALKTWO", "DTH CASHLESS", 1500, "5012", "Sunita Walktwo", "ipd", "999"),
    ("RF90005", "2026-02-21", "2025-26", "ARIF WALKTHREE", "DTH AYUSHMAN", 650, None, "Arif <b>Walkthree</b>", "name", "101"),
    ("RF90006", "2026-02-23", "2025-26", "ARIF WALKTHREE", "DTH AYUSHMAN", 600, None, "Arif <b>Walkthree</b>", "name", "102"),
    ("RF90007", "2024-08-01", "2024-25", "OLD WALKSIX", "DTH AYUSHMAN", 500, "300", "Old Walksix", "ipd", "101"),
    ("RF97777", "2025-12-01", "2025-26", "LM ONLYWALK", "DTH AYUSHMAN", 777, "7777", None, None, "101"),
    ("RF98888", "2025-12-02", "2025-26", "DTH IPDWALK", "DTH IPD", 888, "8888", None, None, "101"),
]
for ref, d, fy, nm, comp, net, ipd, adm, match, codes in BILLS:
    c.execute("INSERT INTO bills (source, refno, bill_date, fy, name, company, net, ipd_no, cancelled) VALUES ('labpc',?,?,?,?,?,?,?,0)",
              (ref, d, fy, nm, comp, net, ipd))
    # S1197: Labmate's result lines are PARAMETERS (G00S01T08 ...) carrying the billed test (BookingTestCode); a bill
    # with no billed code (RF90004) keeps the old reading from admission_bill.tests
    lines = {"RF90001": [("G00S01T08", "101"), ("G00S01T09", "101"), ("102", "102")],
             "RF90004": [("999", None)]}.get(ref, [(x, x) for x in codes.split(", ")])
    for code, booked in lines:
        c.execute("INSERT INTO bill_tests VALUES ('labpc',?,?,NULL,'w',?)", (ref, code, booked))
    codes = ", ".join(code for code, _ in lines)          # admission_bill.tests = the result lines' codes, as lab_k2 joins them
    if adm:
        c.execute("INSERT INTO admission_bill VALUES (?,?,?,?,?,?,?)", (ID[adm], "labmate", "labpc:" + ref, d, net, codes, match))
c.execute("INSERT INTO admission_bill VALUES (?,?,?,?,?,?,?)", (ID["Kamla Walkfour"], "statement", "stmt:7", "2026-03-10", 3300, "CREDIT", "statement"))
# S1195: Labmate's own shape -- no 'code' column, so the reader keys each row by a hash; the codes on the visits sit in
# another column (here booked_code), a decoy 'id' column meets none of them, the name is in 'desc'.
for h, row in (("9f1c0a", '{"id": "1", "name": "Arial", "booked_code": "101", "desc": "Complete Blood Count", "group": "HAEM"}'),
               ("77ab3e", '{"id": "2", "name": "Bookman Old Style", "booked_code": "102.0", "desc": "Kidney Function Test", "group": "BIO"}'),
               ("c0ffee", '{"id": "3", "booked_code": "555", "desc": "Not On Any Visit", "group": "BIO"}')):
    c.execute("INSERT INTO test_master VALUES ('labpc',?,?,'w')", (h, row))
for ipd, fy, cl, f1, f2, n, net in (("4471", "2025-26", "ayushman", "2025-11-14", "2025-11-16", 2, 2350),
                                    ("5012", "2025-26", "tpa", "2026-01-02", "2026-01-04", 2, 4100),
                                    ("300", "2024-25", "ayushman", "2024-08-01", "2024-08-01", 1, 500),
                                    ("7777", "2025-26", "ayushman", "2025-12-01", "2025-12-01", 1, 777),
                                    ("8888", "2025-26", "dth_ipd", "2025-12-02", "2025-12-02", 1, 888)):
    c.execute("INSERT INTO admissions_labmate VALUES (?,?,?,'{}',?,?,?,?)", (ipd, fy, cl, f1, f2, n, net))
c.execute("INSERT OR REPLACE INTO k2_state VALUES ('joined','2026-12-08 17:22:05')")
c.commit()
c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
c.close()
for x in ("-wal", "-shm"):
    try:
        os.remove(DB + x)
    except OSError:
        pass
K2COPY = os.path.join(TMP, "k2copy.db")
shutil.copy(DB, K2COPY)
DB_MD5 = md5(DB)

FIN = os.path.join(TMP, "finance.db")
fc = sqlite3.connect(FIN, check_same_thread=False)
fc.execute("CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)")
fc.commit()

# ------------------------------------------------------------------ the mount, as finance_app does it
from flask import Flask                                                # noqa: E402
CUR = {"user": "manoj", "role": "checker"}
fa = types.ModuleType("finance_app")
fa.current_user = lambda: dict(CUR)
sys.modules["finance_app"] = fa
app = Flask("walk1194")
import lab_door                                                        # noqa: E402
lab_door.init(app, lambda: fc)
cl = app.test_client()
rules = set(r.rule for r in app.url_map.iter_rules())


def get(path, user="manoj"):
    CUR["user"] = user
    return cl.get(path)


ok("W1 mounted: both routes on lab_door's blueprint, the old doors still there, no mount fault",
   {"/finance/lab/discharge", "/finance/lab/discharge.xlsx", "/finance/api/lab/heartbeat", "/finance/api/lab/jobs/next"} <= rules
   and lab_door.S1194_FAILED is None, (sorted(rules), getattr(lab_door, "S1194_FAILED", "?")))
door = open(os.path.join(TO, "lab_door.py"), "rb").read()
ok("W2 lab_door.py = the live S655 file byte for byte + one appended S1194 block",
   hashlib.md5(door[:FROM_DOOR[1]]).hexdigest() == FROM_DOOR[0] and door[FROM_DOOR[1]:].count(b"S1194") >= 2,
   hashlib.md5(door[:FROM_DOOR[1]]).hexdigest())

r = get("/finance/lab/discharge")
H = r.get_data(as_text=True)
ok("W3 the owner: 200, English heading, default year 2025-26", r.status_code == 200 and "Ayushman &amp; TPA discharge register" in H
   and "value='2025-26' selected" in H, r.status_code)
codes = [get(p, u).status_code for p in ("/finance/lab/discharge", "/finance/lab/discharge.xlsx") for u in ("shivani", "")]
ok("W4 any other login, or none: 403 on the page and the Excel", codes == [403, 403, 403, 403], codes)
fc.execute("INSERT INTO setting VALUES ('darpan.owners','manoj, bhawna','walk')")
fc.commit()
b1 = get("/finance/lab/discharge", "bhawna").status_code
fc.execute("DELETE FROM setting")
fc.commit()
dp = types.ModuleType("darpan_app")
dp._owners = lambda con: {"manoj"}
sys.modules["darpan_app"] = dp
b2, b3 = get("/finance/lab/discharge", "bhawna").status_code, get("/finance/lab/discharge", "manoj").status_code
del sys.modules["darpan_app"]
ok("W5 the owners are the setting darpan.owners (darpan_app._owners when loaded)", (b1, b2, b3) == (200, 403, 200), (b1, b2, b3))

o = sqlite3.connect(DB)
n, amt = o.execute("SELECT COUNT(*), SUM(amount) FROM admissions WHERE fy='2025-26'").fetchone()
un, unamt = o.execute("SELECT COUNT(*), SUM(amount) FROM admissions WHERE fy='2025-26' AND COALESCE(paid_month,'')=''").fetchone()
tile = re.findall(r"<div class='v[^']*'>([^<]+)</div>", H)
want = [str(n), "Rs 11,900" if amt == 11900 else "?", "%d · Rs 4,500" % un if unamt == 4500 else "?", "1"]
ok("W6 tiles = the database: admissions . lab amount . not yet paid . to check", tile[:4] == want, (tile[:4], want))
refs = [b[0] for b in BILLS]
allpages = H + get("/finance/lab/discharge?tab=join").get_data(as_text=True) + get("/finance/lab/discharge?tab=pend").get_data(as_text=True)
X = get("/finance/lab/discharge.xlsx")
xl = zipfile.ZipFile(io.BytesIO(X.data))
xltext = "".join(xl.read(m).decode("utf-8") for m in xl.namelist())
ok("W7 no bill number anywhere (page, three tabs, Excel)", not any(ref in allpages or ref in xltext for ref in refs),
   [ref for ref in refs if ref in allpages or ref in xltext])
ok("W8 visits: the BILLED tests by name (no parameter code), names from test_master, a code with no name kept, match words, statement visits",
   "Complete Blood Count, Kidney Function Test" in H and ">999<" in H and "name only — check" in H
   and "DTH statement (credit)" in H and H.count("class='tg'") == n and "G00S01T08" not in H and "G00S01T09" not in H,
   [x for x in ("G00S01T08", "G00S01T09") if x in H])
ok("W9 a name is escaped, never markup", "Arif &lt;b&gt;Walkthree&lt;/b&gt;" in H and "<b>Walkthree</b>" not in H, None)
P = get("/finance/lab/discharge?tab=pend").get_data(as_text=True)
pend_names = re.findall(r"<tr><td class='nm'>([^<]+)</td>", P)
ok("W10 Not yet paid tab: exactly the unpaid admissions of the year", len(pend_names) == un and "Asha Walkone" in pend_names
   and "Sunita Walktwo" not in pend_names, pend_names)
R = get("/finance/lab/discharge?notpaid=1").get_data(as_text=True)
ok("W11 'Not yet paid only' filter", R.count("class='tg'") == un and "Kamla Walkfour" not in R, R.count("class='tg'"))
q1 = get("/finance/lab/discharge?q=walkfour").get_data(as_text=True)
q2 = get("/finance/lab/discharge?q=4471").get_data(as_text=True)
ok("W12 find by name and by IPD", q1.count("class='tg'") == 1 and "Kamla Walkfour" in q1 and q2.count("class='tg'") == 1
   and "Asha Walkone" in q2, (q1.count("class='tg'"), q2.count("class='tg'")))
A = get("/finance/lab/discharge?fy=all&from=2024-01-01&to=2025-12-31").get_data(as_text=True)
nall = o.execute("SELECT COUNT(*) FROM admissions WHERE doa BETWEEN '2024-01-01' AND '2025-12-31'").fetchone()[0]
ok("W13 any period: from/to on the admission date, across years", A.count("class='tg'") == nall and "Old Walksix" in A, (A.count("class='tg'"), nall))
J = get("/finance/lab/discharge?tab=join").get_data(as_text=True)
jv = re.findall(r"<div class='v'>([^<]+)</div><div class='k'>", J.split("<div class='jn'>", 1)[-1])
both = o.execute("SELECT COUNT(DISTINCT a.id) FROM admissions a JOIN admission_bill b ON b.admission_id=a.id WHERE a.fy='2025-26' AND b.match='ipd'").fetchone()[0]
nm_ = o.execute("SELECT COUNT(DISTINCT a.id) FROM admissions a JOIN admission_bill b ON b.admission_id=a.id WHERE a.fy='2025-26' AND b.match='name'"
                " AND NOT EXISTS (SELECT 1 FROM admission_bill x WHERE x.admission_id=a.id AND x.match='ipd')").fetchone()[0]
none_ = o.execute("SELECT COUNT(*) FROM admissions a WHERE a.fy='2025-26' AND NOT EXISTS (SELECT 1 FROM admission_bill b WHERE b.admission_id=a.id)").fetchone()[0]
lmo = o.execute("SELECT COUNT(*) FROM admissions_labmate l WHERE l.fy='2025-26' AND l.class IN ('ayushman','tpa') AND NOT EXISTS"
                " (SELECT 1 FROM admissions a WHERE a.ipd=l.ipd_no AND a.fy=l.fy)").fetchone()[0]
ok("W14 matching report = the database: both . name-only . no visit . Labmate only; the Labmate-only line named from its bill",
   jv == [str(both), str(nm_), str(none_), str(lmo)] and "LM ONLYWALK" in J and "DTH IPDWALK" not in J, (jv, [both, nm_, none_, lmo]))
ok("W15 the Excel answer: attachment, no-store, an .xlsx name",
   X.status_code == 200 and "attachment; filename=NK_discharge_register_2025-26_both_" in X.headers.get("Content-Disposition", "")
   and X.headers.get("Cache-Control") == "no-store", (X.status_code, dict(X.headers)))
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
good = True
why = []
try:
    wb = ET.fromstring(xl.read("xl/workbook.xml"))
    names = [s.get("name") for s in wb.find("m:sheets", NS)]
    for m in xl.namelist():
        if m.endswith(".xml") or m.endswith(".rels"):
            ET.fromstring(xl.read(m))
    s1 = ET.fromstring(xl.read("xl/worksheets/sheet1.xml"))
    rows = s1.find("m:sheetData", NS).findall("m:row", NS)
    outl = [r_ for r_ in rows if r_.get("outlineLevel") == "1"]
    vis_ay = o.execute("SELECT COUNT(*) FROM admission_bill b JOIN admissions a ON a.id=b.admission_id WHERE a.fy='2025-26' AND a.scheme='ayushman'").fetchone()[0]
    adm_ay = o.execute("SELECT COUNT(*), SUM(amount) FROM admissions WHERE fy='2025-26' AND scheme='ayushman'").fetchone()
    last = rows[-1].findall("m:c", NS)
    tot = [x.find("m:v", NS).text for x in last if x.get("r", "").startswith("I")]
    date_cell = [x for x in rows[1].findall("m:c", NS) if x.get("r") == "E2"]
    good = (names == ["Ayushman 2025-26", "TPA 2025-26", "Pending 2025-26"] and len(outl) == vis_ay
            and len(rows) == 1 + adm_ay[0] + vis_ay + 1 and tot == [str(int(adm_ay[1]))]
            and date_cell and date_cell[0].get("s") == "2" and date_cell[0].find("m:v", NS).text.isdigit())
    why = [names, len(outl), vis_ay, len(rows), tot, adm_ay]
except Exception as ex:                                                # noqa: BLE001
    good, why = False, repr(ex)
ok("W16 the Excel file: valid XML parts; sheets Ayushman/TPA/Pending; each admission one line, its visits grouped under it; total; real dates", good, why)
o.close()
try:
    sys.path.insert(0, KIT)
    import lab_discharge as LD
    cw = LD.lab_con(DB)
    try:
        cw.execute("CREATE TABLE walk_write (a)")
        wrote = True
    except sqlite3.Error:
        wrote = False
    cw.close()
except Exception as ex:                                                # noqa: BLE001
    wrote = repr(ex)
for x in ("-wal", "-shm"):
    try:
        os.remove(DB + x)
    except OSError:
        pass
ok("W17 lab.db read-only: a write through the page's connection refused; the file unchanged by the whole walk",
   wrote is False and md5(DB) == DB_MD5, (wrote, md5(DB), DB_MD5))
os.rename(DB, DB + ".away")
m1 = get("/finance/lab/discharge")
os.rename(DB + ".away", DB)
ok("W18 no lab.db: 503 with a plain message, not a crash", m1.status_code == 503 and "cannot be read" in m1.get_data(as_text=True), m1.status_code)
rep = subprocess.run([sys.executable, "-B", os.path.join(KIT, "lab_k2.py"), "report"], capture_output=True, text=True,
                     env=dict(os.environ, LAB_DB=K2COPY, LAB_HOME=LAB, PYTHONDONTWRITEBYTECODE="1"))
line = [x for x in rep.stdout.splitlines() if x.startswith("admissions per FY/scheme")]
o = sqlite3.connect(K2COPY)
want = " . ".join("%s %s %d (%d)" % r_ for r_ in o.execute(
    "SELECT a.fy, a.scheme, COUNT(*), (SELECT COUNT(DISTINCT b.admission_id) FROM admission_bill b JOIN admissions x ON x.id=b.admission_id"
    " WHERE x.fy=a.fy AND x.scheme=a.scheme) FROM admissions a WHERE a.source='excel' GROUP BY a.fy, a.scheme ORDER BY a.fy, a.scheme"))
o.close()
ok("W19 lab_k2.py report: admissions per year/scheme counted once each (not once per visit)",
   line and line[0] == "admissions per FY/scheme (with visits): " + want, (line, want, rep.stderr[-200:]))
if os.environ.get("WALK_KEEP"):                                      # the rehearsal's made-up lab.db (never real data)
    shutil.copy(K2COPY, os.environ["WALK_KEEP"])
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
