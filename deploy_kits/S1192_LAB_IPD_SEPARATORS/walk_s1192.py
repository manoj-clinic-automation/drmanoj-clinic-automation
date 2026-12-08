#!/usr/bin/env python3
"""walk_s1192.py -- kits S1190 part 1 + S1191 + S1192: the reader walked on MADE-UP Labmate copies (no real patient, no real file).
python3 walk_s1190.py <dir with lab_reader.py> [mutant]   prints ok/RED lines and 'WALK passed/total'.
Mutants (the control): noprec (an older file overwrites), ipd (the IPD pattern lost), fy (the year starts in January),
noindex (the door's index not checked), oldipd (the S1190 IPD pattern), noreipd (old bills not re-read), s1191 (the S1191 pattern)."""
import datetime as dt
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile

TO = sys.argv[1]
MUT = sys.argv[2] if len(sys.argv) > 2 else ""
ROOT = tempfile.mkdtemp(prefix="w1190_")
os.environ["LAB_HOME"] = ROOT
os.environ.pop("LAB_DB", None)
spec = importlib.util.spec_from_file_location("lab_reader", os.path.join(TO, "lab_reader.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
INC = os.path.join(ROOT, "incoming")
os.makedirs(INC)


def fake_read(path, want):
    d = json.load(open(path))
    out = {k.lower(): {c.lower(): v for c, v in t.items()} for k, t in d.items() if k.lower() in {w.lower() for w in want}}
    out["__schema__"] = {k: (max((len(v) for v in t.values()), default=0), list(t)) for k, t in d.items()}
    return out


R.read_mdb = fake_read
if MUT == "ipd":
    R.IPD_RE = __import__("re").compile(r"NEVER(\d+)")
if MUT == "fy":
    R.fy_of = lambda iso: None if not iso else "%s-%02d" % (iso[:4], (int(iso[:4]) + 1) % 100)
if MUT == "noindex":
    R.index_read = lambda: {n: {"bytes": os.path.getsize(os.path.join(INC, n)), "sha256": R.sha256(os.path.join(INC, n))}
                            for n in os.listdir(INC) if n.endswith(".zip")}
if MUT == "oldipd":
    R.IPD_RE = __import__("re").compile(r"\bI\.?\s*P\.?\s*D\.?\s*(?:NO\.?)?\s*[-:/#.]?\s*0*(\d{1,7})\b", __import__("re").I)
if MUT == "s1191":
    R.IPD_RE = __import__("re").compile(r"\bI\.?\s*P\.?\s*D\.?\s*(?:N[O0]\.?\s*)?[-:/#.=]?\s*0*(\d{1,7})\b", __import__("re").I)
if MUT == "noreipd":
    R.reipd = lambda c: None
if MUT == "noprec":
    _lf = R.load_file

    def lf(c, copy, source, fname, asof, data):
        return _lf(c, copy, source, fname, "2999-12-31 23:59:59", data)
    R.load_file = lf

IDX = {}


def bill(ref, date, name, comp, net, oth="", cancel="0"):
    return dict(refno=ref, date=date, srlno="1", name=name, age="40 Y", sex="M", company=comp, refby="DR MADEUP",
                p_charge=str(net), disc="0", net=str(net), receipt="0", bal=str(net), Oth_refno=oth,
                Cancel_patient=cancel, type="")


def make(name, files, index=True, mdbname="lab.mdb", bad=False):
    """files: list of (member, modified, [bills])"""
    p = os.path.join(INC, name)
    with zipfile.ZipFile(p, "w") as z:
        snap = []
        for member, mod, bills in files:
            cols = list(bills[0].keys()) if bills else ["refno", "date"]
            t = {"patient": {c: [b[c] for b in bills] for c in cols},
                 "resultvalue1": {"refno": [b["refno"] for b in bills], "code": ["CBC"] * len(bills),
                                  "value1": ["SECRET-VALUE"] * len(bills), "REP_DATE_TIME": ["2026-01-01 10:00"] * len(bills)},
                 "TEST": {"code": ["CBC", "LFT"], "tname": ["Blood count", "Liver"]},
                 "receipt": {"refno": [b["refno"] for b in bills[:1]], "amt": ["100"]}}
            z.writestr(member, "not json" if bad else json.dumps(t))
            snap.append({"name": member, "bytes": 1, "modified": mod})
        z.writestr("SNAPSHOT.txt", json.dumps({"files": snap}))
    if index:
        IDX[name] = {"sha256": R.sha256(p), "bytes": os.path.getsize(p)}
    with open(os.path.join(INC, "snapshots.json"), "w") as fh:
        json.dump(IDX, fh)


res = []


def check(code, cond, what):
    res.append(bool(cond))
    print("%s %s %s" % ("ok  " if cond else "RED ", code, what))


def q(sql, *a):
    c = R.connect()
    r = c.execute(sql, a).fetchall()
    c.close()
    return r


def runp(now=True):
    buf = io.StringIO()
    old, sys.stdout = sys.stdout, buf
    try:
        R.run(now_flag=now)
    finally:
        sys.stdout = old
    return buf.getvalue()


today = dt.datetime.now(R.IST)
d0 = (today - dt.timedelta(days=1)).strftime("%Y%m%d")
d1 = today.strftime("%Y%m%d")
live1 = [bill("2312010001.0", "01/12/2023", "MADEUP ONE", "1 NKP", 500),
         bill("2603310001", "31/03/2026", "MADEUP TWO", "DTH AYUSHMAN", 800, "IPD-123"),
         bill("2604010001", "2026-04-01", "MADEUP TWO", "DTH AYUSHMAN", 700, "IPD-123"),
         bill("2604020001", "02-04-2026", "MADEUP THREE", "DTH CASHLESS", 1200, "ipd no 45"),
         bill("2604030001", "03.04.2026", "MADEUP FOUR", "DTH OPD", 300, "R-77"),
         bill("2604040001", "04/04/2026", "MADEUP FIVE", "DTH IPD", 900, "IPD/0098"),
         bill("2604050001", "05/04/2026", "MADEUP SIX", "DTH AYUSHMAN", 400, "IPD-555", cancel="1")]
# W1/W7: a fresh live copy is not read before it settles, then read
make("labpc_%s_0900.zip" % d1, [("lab.mdb", "%s 08:59:00" % today.strftime("%Y-%m-%d"), live1)])
o = runp(now=False)
check("W7", q("SELECT COUNT(*) FROM bills")[0][0] == 0 and q("SELECT status FROM copies")[0][0] == "seen",
      "a copy first seen this pass waits to settle")
o = runp()
check("W1", q("SELECT COUNT(*) FROM bills")[0][0] == 7 and q("SELECT status FROM copies WHERE name LIKE ?", "%%%s_0900%%" % d1)[0][0] == "read",
      "the newest live copy read: 7 bills")
check("W1b", q("SELECT bill_date FROM bills WHERE refno='2312010001'")[0][0] == "2023-12-01"
      and q("SELECT COUNT(*) FROM bills WHERE refno LIKE '%.0'")[0][0] == 0, "dates of four shapes, refno '.0' cut")
# W8: IPD + FY
adm = dict(((a, b), (n, k)) for a, b, n, k in q("SELECT ipd_no, fy, bills, class FROM admissions_labmate"))
check("W8", adm.get(("123", "2025-26")) == (1, "ayushman") and adm.get(("123", "2026-27")) == (1, "ayushman")
      and adm.get(("45", "2026-27")) == (1, "tpa") and adm.get(("98", "2026-27")) == (1, "dth_ipd") and len(adm) == 4,
      "IPD-9 / ipd no 9 / IPD/09 taken, R-9 not, one IPD across 1 April = two admissions: %s" % sorted(adm))
check("W9", ("555", "2026-27") not in adm, "a cancelled bill makes no admission")
# W2: an older live copy is skipped
make("labpc_%s_0900.zip" % d0, [("lab.mdb", "%s 08:00:00" % d0, live1[:3])])
runp()
check("W2", q("SELECT status FROM copies WHERE name=?", "labpc_%s_0900.zip" % d0)[0][0] == "skipped", "an older live copy skipped")
# W3: an archive copy fills 2024/2025; an overlapping bill that differs is logged, not applied
old = [bill("2405010001", "01/05/2024", "MADEUP OLD", "1 NKP", 250),
       bill("2511010001", "01/11/2025", "MADEUP OLDER", "DTH IPD", 650, "IPD-777"),
       bill("2312010001", "01/12/2023", "MADEUP ONE", "1 NKP", 450)]
make("labpc_20250422_1149.zip", [("Lab22042025.MDB", "2025-04-22 11:49:00", old[:1] + old[2:]),
                                 ("lab-OLD2024.mdb", "2025-12-31 10:00:00", old[1:2])])
_b, sys.stdout = sys.stdout, io.StringIO()
R.run(now_flag=True, live_only=True)
sys.stdout = _b
check("W15", q("SELECT COUNT(*) FROM bills")[0][0] == 7, "the install's live-only pass leaves the archive copy for cron")
runp()
check("W3", q("SELECT COUNT(*) FROM bills")[0][0] == 9 and q("SELECT net FROM bills WHERE refno='2312010001'")[0][0] == 500,
      "the archive copy adds its 2 bills; the overlapping bill keeps the newer value")
check("W3b", q("SELECT applied FROM bill_changes WHERE refno='2312010001' AND field='net'") == [(0,)],
      "the difference logged, not applied")
check("W3c", os.path.isfile(os.path.join(ROOT, "keep", "labpc_20250422_1149.zip"))
      and q("SELECT kind FROM copies WHERE name='labpc_20250422_1149.zip'")[0][0] == "archive", "kept in keep/ as an archive copy")
# W4: a newer live copy changes a bill (applied)
live2 = [dict(b) for b in live1] + [bill("2612080001", "08/12/2026", "MADEUP SEVEN", "1 NKP", 100)]
live2[0]["net"] = "550"
make("labpc_%s_1200.zip" % d1, [("lab.mdb", "%s 11:59:00" % today.strftime("%Y-%m-%d"), live2)])
runp()
check("W4", q("SELECT net FROM bills WHERE refno='2312010001'")[0][0] == 550
      and q("SELECT COUNT(*) FROM bill_changes WHERE refno='2312010001' AND applied=1")[0][0] == 1, "a newer copy's change applied and logged")
# W5: a newer live copy with fewer bills is refused
make("labpc_%s_1500.zip" % d1, [("lab.mdb", "%s 14:59:00" % today.strftime("%Y-%m-%d"), live2[:3])])
runp()
check("W5", q("SELECT status FROM copies WHERE name=?", "labpc_%s_1500.zip" % d1)[0][0] == "shrunk"
      and q("SELECT COUNT(*) FROM bills")[0][0] == 10, "a newer copy with fewer bills refused; nothing changed")
# W6: not in the door's index -> never read; a broken copy -> error, others still read
make("labpc_%s_1600.zip" % d1, [("lab.mdb", "%s 15:59:00" % today.strftime("%Y-%m-%d"), live2 + [bill("2612080002", "08/12/2026", "MADEUP X", "1 NKP", 1)])], index=False)
make("labpc_20250101_1000.zip", [("lab.mdb", "2025-01-01 10:00:00", old)], bad=True)
make("labpc_20240601_1000.zip", [("lab.mdb", "2024-06-01 10:00:00", [bill("2406010009", "01/06/2024", "MADEUP Y", "1 NKP", 77)])])
runp()
check("W6", not q("SELECT 1 FROM bills WHERE refno='2612080002'") and not q("SELECT 1 FROM copies WHERE name=?", "labpc_%s_1600.zip" % d1),
      "a copy not in the door's index is not read")
check("W12", q("SELECT status FROM copies WHERE name='labpc_20250101_1000.zip'")[0][0] == "error"
      and q("SELECT COUNT(*) FROM bills WHERE refno='2406010009'")[0][0] == 1, "a broken copy is an error; the next one is still read")
# W10: the report carries no name and no result value
buf = io.StringIO()
o_, sys.stdout = sys.stdout, buf
R.report()
sys.stdout = o_
rep = buf.getvalue()
check("W10", "MADEUP" not in rep and "SECRET" not in rep and "2024: bills 2" in rep and "2025: bills 1" in rep,
      "the report: counts only; 2024 2 bills, 2025 1 bill")
check("W13", not q("SELECT 1 FROM bill_tests WHERE code LIKE '%SECRET%'") and "SECRET" not in str(q("SELECT * FROM bill_tests"))
      and q("SELECT COUNT(*) FROM test_master")[0][0] == 2, "tests on bills kept without result values; the test master keyed by code")
# W11: a second pass changes nothing
n0 = q("SELECT COUNT(*), (SELECT COUNT(*) FROM bill_changes) FROM bills")[0]
runp()
check("W11", q("SELECT COUNT(*), (SELECT COUNT(*) FROM bill_changes) FROM bills")[0] == n0, "a second pass changes nothing")
# W16: the S1191 shapes
for oth, want in (("IPD NO=77", "77"), ("IPDNO=078", "78"), ("IPD N0=79", "79"), ("ipd no.80", "80"), ("IPD-", None),
                  ("R NO=81", None), ("IPD :- 143", "143"), ("IPD : - 44", "44"), ("R NO :- 9", None), ("R.NO-86", None), ("IPD-123", "123"), ("IPD NO-9", "9"), ("TPA", None)):
    check("W16", R.ipd_of(oth) == want, "Oth_refno %r -> %r" % (oth, R.ipd_of(oth)))
# W17: bills read under the old rule take the new reading once, and the admissions follow
c = R.connect()
c.execute("UPDATE bills SET oth_refno='IPD NO=91', ipd_no=NULL WHERE refno='2612080001'")
c.execute("DELETE FROM settings WHERE k='ipd_rule'")
c.close()
runp()
check("W17", q("SELECT ipd_no FROM bills WHERE refno='2612080001'") == [("91",)] and q("SELECT COUNT(*) FROM admissions_labmate WHERE ipd_no='91'")[0][0] == 1
      and q("SELECT v FROM settings WHERE k='ipd_rule'") == [("S1192",)], "an old bill re-read by the new rule once; its admission made")
check("W14", oct(os.stat(R.DB).st_mode & 0o777) == "0o600", "lab.db readable by root only")
shutil.rmtree(ROOT, ignore_errors=True)
print("WALK %d/%d" % (sum(res), len(res)))
