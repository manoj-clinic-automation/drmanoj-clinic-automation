#!/usr/bin/env python3
"""walk_s1202.py -- the page walk of kit S1202_LAB_TEST_NAMES_MASTERS (S1197's walk, carried, + Labmate's own lists):
on MADE-UP data (never the real lab.db).

  python3 walk_s1202.py <to-dir> [mutant]
Builds a made-up lab.db (lab_k2's schema, the reader's tables, lm_master in Labmate's PROVEN shape -- test = group +
subgroup + Tgrpcod, a sub-test / group billed whole carries its own Charge, a package = a G00 TEST row with profile
members, BookingTestCode = the billed package, blank = a single test) and a made-up finance db; mounts lab_door.py on
a real Flask app exactly as finance_app does, and checks the register, the Excel file, the owner gate, the read-only
connection, lab_k2's report and the masters page's Rs 0 rule. A mutant applies one known fault to a temp copy of the
kit: the walk must then go red (the control). Prints one line per check and last 'WALK passed/total'.
"""
import hashlib
import io
import json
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
LIVE_SAME = {"lab_door.py": "fcd4d5e636ac437f7f76d86ad95462b2", "lab_k2.py": "6c0037df4dff65b9b5bac866c45bd45e",
             "lab_staff.py": "3bc49ce044dd871634d3cc8b54e34c81"}          # unchanged by S1202: the live files
MUTANTS = {
    "noowner": ("lab_discharge.py", "return bool(u) and u in _owners()", "return True"),
    "billno": ("lab_discharge.py", 'SELECT admission_id, kind, ref, date, amount, tests, match FROM admission_bill"',
               'SELECT admission_id, kind, ref, date, amount, ref, match FROM admission_bill"'),
    "paid": ("lab_discharge.py", '"unpaid": [a for a in adm if not a["paid"]]', '"unpaid": [a for a in adm if not a["amount"]]'),
    "lmonly": ("lab_discharge.py", '"NOT EXISTS (SELECT 1 FROM admissions a WHERE a.source=\'excel\' AND a.ipd=l.ipd_no AND a.fy=l.fy)"]',
               '"1=1"]'),
    "rw": ("lab_discharge.py", 'c = sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)\n    c.execute("PRAGMA query_only=1")',
           'c = sqlite3.connect("file:%s?mode=rwc" % p, uri=True, timeout=10)'),
    "nopkg": ("lab_discharge.py", "            if b:\n                if b not in pk:", "            if False:\n                if b not in pk:"),
    "nonest": ("lab_discharge.py", '        if x.startswith("G00") and x not in seen and x in m["members"]:', "        if False:"),
    "nosub": ("lab_discharge.py", '    if m["charge"].get(sub, 0) > 0 and sub in m["name"]:', "    if False:"),
    "nogroup": ("lab_discharge.py", '    if m["charge"].get(grp, 0) > 0 and grp in m["name"]:\n        return grp, m["name"][grp]',
                '    if False:\n        return grp, m["name"][grp]'),
    "nohead": ("lab_discharge.py", '    return bool(re.match(r"^G\\d\\d$", code)) or code.startswith("G99")', "    return False"),
    "nullread": ("lab_discharge.py", "        if any(bk is None for _c, bk in ls):", "        if False:"),
    "nobilled": ("lab_discharge.py", "            elif billed.get(ref):", "            elif False:"),
    "zero": ("lab_masters_page.py", '"rate": num(r.get("charge")) or None,', '"rate": num(r.get("charge")),'),
}
TMP = tempfile.mkdtemp(prefix="w1202_")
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
    # S1202: Labmate's result lines are PARAMETERS; BookingTestCode = the billed PACKAGE ("" = a single test, None =
    # never read). RF90001 a package + a single + a group heading + a comment; RF90002 a package inside a package;
    # RF90003 a sub-test billed whole, urine's physical, a group billed whole; RF90005 a code in no list; RF90004 /
    # RF90006 / RF90007 not (wholly) read -> S1196's reading kept.
    lines = {"RF90001": [("G01", "G00S01T09"), ("G01S01T02", "G00S01T09"), ("G01S01T03", "G00S01T09"), ("G01S05T01", "G00S01T09"),
                         ("G01S05T02", "G00S01T09"), ("G01S01T13", ""), ("G99S01T01", "")],
             "RF90002": [("G01S01T02", "G00S05T01"), ("G02S01T11", "G00S05T01")],
             "RF90003": [("G01S05T01", ""), ("G01S05T02", ""), ("G03S01T01", ""), ("G05S01T01", "")],
             "RF90004": [("999", None)],
             "RF90005": [("G01S01T02", ""), ("G07S01T01", "")],
             "RF90006": [("G01S01T02", ""), ("101", None)],
             "RF90007": [("101", None)]}.get(ref, [(x, None) for x in codes.split(", ")])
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
# S1202: lm_master as lab_masters.py (S1201) writes it -- one JSON row per master row, Labmate's own column names
c.execute("CREATE TABLE IF NOT EXISTS lm_master (tbl TEXT NOT NULL, i INTEGER NOT NULL, row TEXT, PRIMARY KEY (tbl, i))")
c.execute("CREATE TABLE IF NOT EXISTS lm_master_meta (k TEXT PRIMARY KEY, v TEXT)")
LM = [("TEST", g, sg, t, d, ch) for g, sg, t, d, ch in (
    ("G01", "S01", "T02", "HAEMOGLOBIN", "120"), ("G01", "S01", "T03", "TOTAL LEUCOCYTE COUNT", "0"),
    ("G01", "S01", "T13", "ESR (WINTROBE)", "100"), ("G01", "S05", "T01", "NEUTROPHILS", "0"),
    ("G01", "S05", "T02", "LYMPHOCYTES", "0"), ("G03", "S01", "T01", "COLOUR", "0"),
    ("G02", "S01", "T11", "SERUM CREATININE", "200"), ("G05", "S01", "T01", "WIDAL TEST", "0"),
    ("G00", "S01", "T09", "COMPLETE BLOOD COUNT (CBC)", "350"), ("G00", "S05", "T01", "NK HEALTH CHECK", "1500"),
    ("G00", "S01", "T99", "PACKAGE ONLY ITEM", "0"))]
k = 0
for tbl, g, sg, t, d, ch in LM:
    k += 1
    c.execute("INSERT INTO lm_master VALUES (?,?,?)", (tbl, k, '{"group": "%s", "subgroup": "%s", "Tgrpcod": "%s", "Desc": "%s",'
              ' "Charge": "%s", "Name": "Verdana", "booked_code": "%d", "TestNotInUse": "False"}' % (g, sg, t, d, ch, k)))
for g, t, d, ch in (("G01", "S01", "HAEMATOLOGY GENERAL", "0"), ("G01", "S05", "DIFFERENTIAL LEUCOCYTE COUNT", "100"),
                    ("G03", "S01", "PHYSICAL EXAMINATION", "150"), ("G00", "S01", "HAEMATOLOGY PROFILE", "0")):
    k += 1
    c.execute("INSERT INTO lm_master VALUES ('subgroup',?,?)", (k, '{"group": "%s", "Tgrpcod": "%s", "Desc": "%s", "Charge": "%s"}' % (g, t, d, ch)))
for g, d, ch in (("G01", "HAEMATOLOGY", "0"), ("G02", "BIOCHEMISTRY", "0"), ("G03", "URINE", "0"), ("G05", "SEROLOGY", "250")):
    k += 1
    c.execute("INSERT INTO lm_master VALUES ('Group',?,?)", (k, '{"Gcode": "%s", "Desc": "%s", "Charge": "%s"}' % (g, d, ch)))
for sc, ms in (("G00S01T09", ["G01S01T02", "G01S01T03", "G01S05", "G01S01T13"]), ("G00S05T01", ["G00S01T09", "G02S01T11"])):
    k += 1
    c.execute("INSERT INTO lm_master VALUES ('profile',?,?)", (k, json.dumps(dict([("sub_code", sc)] + [("Test%d" % (n + 1), x) for n, x in enumerate(ms)]))))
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
os.environ["LAB_MASTERS_SRC"] = os.path.join(TMP, "none.json")      # no sources file in the kit (.json is not published)
app = Flask("walk1202")
import lab_door                                                        # noqa: E402
lab_door.init(app, lambda: fc)
cl = app.test_client()
rules = set(r.rule for r in app.url_map.iter_rules())


def get(path, user="manoj"):
    CUR["user"] = user
    return cl.get(path)


ok("W1 mounted: the register, the masters page and the old doors on lab_door's blueprint, no mount fault",
   {"/finance/lab/discharge", "/finance/lab/discharge.xlsx", "/finance/lab/masters", "/finance/api/lab/heartbeat"} <= rules
   and lab_door.S1194_FAILED is None and lab_door.S1201_FAILED is None,
   (getattr(lab_door, "S1194_FAILED", "?"), getattr(lab_door, "S1201_FAILED", "?")))
ok("W2 lab_door.py, lab_k2.py, lab_staff.py in the kit = the live files (S1202 does not touch them)",
   all(md5(os.path.join(TO, f)) == h for f, h in LIVE_SAME.items()), [f for f, h in LIVE_SAME.items() if md5(os.path.join(TO, f)) != h])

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
E1 = "COMPLETE BLOOD COUNT (CBC) (HAEMOGLOBIN, TOTAL LEUCOCYTE COUNT, DIFFERENTIAL LEUCOCYTE COUNT); ESR (WINTROBE)"
E2 = "NK HEALTH CHECK (COMPLETE BLOOD COUNT (CBC), SERUM CREATININE)"
E3 = "HAEMATOLOGY: DIFFERENTIAL LEUCOCYTE COUNT; URINE: PHYSICAL EXAMINATION; SEROLOGY"
cells = re.findall(r"<tr><td>[^<]*</td><td>([^<]*)</td><td class='r'>", H)
ok("W8 a package: its name, its lines folded to its own members (a sub-test once), no group heading, no comment line; "
   "a single test beside it by the item billed", E1 in cells and not any("NEUTROPHILS" in x or "G99" in x or x.startswith("G01;") for x in cells),
   cells)
ok("W8b a package inside a package: the inner one named as the outer's member", E2 in cells, cells)
ok("W8c single tests: a sub-test billed whole (its group in front), urine's physical, a group billed whole", E3 in cells, cells)
ok("W8d a code in no Labmate list shown as itself; a bill not (wholly) read keeps S1196's reading; old bills named "
   "from test_master; match words; statement visits",
   "HAEMOGLOBIN; G07S01T01" in cells and "G01S01T02, Complete Blood Count" in cells and "999" in cells
   and "Complete Blood Count" in re.findall(r"<tr><td>[^<]*</td><td>([^<]*)</td><td class='r'>",
                                            get("/finance/lab/discharge?fy=2024-25").get_data(as_text=True)) and "name only — check" in H and "DTH statement (credit)" in H
   and H.count("class='tg'") == n, cells)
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
ok("W8e the Excel file names the visits as the page does", all(e in xltext for e in (E1, E2, E3)), None)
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
# ---- the masters page (S1202 part b): a Labmate Charge of 0 is no rate -- drawn as a dash, never a difference
try:
    import lab_masters_page as MP
    cm = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    items, _u, _m = MP.labmate(cm)
    by = {x["code"]: x for x in items}
    src = {"card": {"rows": [{"key": "c1", "name": "Total Leucocyte Count", "labmate_code": "", "rate": 80, "rate_text": "80"},
                             {"key": "c2", "name": "ESR (Wintrobe)", "labmate_code": "", "rate": 120, "rate_text": "120"}]}}
    M = MP.model(cm, src)
    cm.close()
    t1 = next(t for t in M["tests"] if t["key"] == "c1")
    t2 = next(t for t in M["tests"] if t["key"] == "c2")
    row1 = MP._rate_row(t1, 1)
    cellsm = re.findall(r"<td>([^<]*)</td>", row1)
    mres = (by["G01S01T03"]["rate"] is None and by["G00S01T99"]["rate"] is None and by["G01S01T13"]["rate"] == 100
            and t1.get("lm") is None and t1["state"] == "same" and t2["state"] == "waiting" and t2.get("lm") == 100
            and MP.DASH in row1 and "₹0" not in row1)
    mwhy = (by["G01S01T03"]["rate"], by["G00S01T99"]["rate"], t1.get("lm"), t1["state"], t2["state"], cellsm)
except Exception as ex:                                                # noqa: BLE001
    mres, mwhy = False, repr(ex)
ok("M1 masters: a Labmate rate of 0 (a test, a package) is no rate -- '—' on the row, not counted as a difference; "
   "a real Labmate rate still compared", mres, mwhy)
mp = get("/finance/lab/masters")
ok("M2 masters page: 200 for the owner, no '₹0' drawn for Labmate", mp.status_code == 200 and "₹0<" not in mp.get_data(as_text=True),
   mp.status_code)
if os.environ.get("WALK_KEEP"):                                      # the rehearsal's made-up lab.db (never real data)
    shutil.copy(K2COPY, os.environ["WALK_KEEP"])
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (sum(RES), len(RES)))
