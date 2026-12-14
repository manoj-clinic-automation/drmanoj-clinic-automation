#!/usr/bin/env python3
"""walk_s1335.py <dir holding staff_ledger.py [ledger_advances.py]> [--out FILE]
S1337's walk on a MADE-UP ledger (Darpan's and Shivani's shape, no live data). 'RESULT S1337 n/14'.
CONTROL: today's staff_ledger.py (no ledger_advances.py) -> red."""
import json, os, sys, tempfile, importlib.util
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [x for x in sys.path if os.path.abspath(x or ".") != _HERE]
D = sys.argv[1]; OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
T = tempfile.mkdtemp(prefix="w1337_"); os.environ["LEDGER_DIR"] = T
os.environ["STAFF_REGISTER_DB"] = os.path.join(T, "none.db")
i = [0]
def row(staff, cat, amount, date, **k):
    i[0] += 1
    r = {"id": "r%04d" % i[0], "ts_entry": "2026-%02d-01T10:00:00" % (1 + i[0] % 12), "maker": "manoj", "staff": staff,
         "category": cat, "date_from": date, "date_to": date, "days": 0, "amount": amount, "instalment": None,
         "narration": k.pop("narration", ""), "self_flag": False, "direct": True, "status": "APPROVED", "checker": "manoj",
         "ts_decision": "x", "contra_of": None, "closed_month": None, "interest": False}
    r.update(k); return r
R = []
L1 = row("Darpan", "ADVANCE_ISSUE", 183000, "2026-08-07", interest=True, instalment=5000); R.append(L1)
L2 = row("Darpan", "ADVANCE_ISSUE", 180000, "2026-08-07", instalment=5000); R.append(L2)
R.append(row("Darpan", "LOAN_SKIP", 0, "2026-04", contra_of=L1["id"]))
for m in ("2026-07", "2026-08", "2026-09", "2026-10"):
    R.append(row("Darpan", "ADVANCE_INSTALMENT", -4000, m, contra_of=L1["id"], closed_month=m))
    R.append(row("Darpan", "LOAN_INTEREST", -1000, m, contra_of=L1["id"], closed_month=m))
R.append(row("Darpan", "LOAN_CAPITALISE", -1000, "2026-04", contra_of=L1["id"]))
R.append(row("Darpan", "CAPACITY_HOLD", 0, "2026-11", contra_of=L1["id"], closed_month="2026-11",
             narration="Rs 5000 — the WHOLE instalment HELD for 2026-11: the salary cannot carry it"))
A5 = row("Darpan", "ADVANCE_ISSUE", 3000, "2026-09-18", against_month="2026-09", instalment=3000); R.append(A5)
R.append(row("Darpan", "ADVANCE_INSTALMENT", -3000, "2026-09", contra_of=A5["id"], closed_month="2026-09"))
A3 = row("Darpan", "ADVANCE_ISSUE", 15000, "2026-12-01", against_month="2026-12", instalment=15000, special=True, narration="ok"); R.append(A3)
A4 = row("Darpan", "ADVANCE_ISSUE", 20000, "2026-12-14", instalment=20000, special=True, narration="ok",
         schedule=[{"month": "2027-%02d" % m, "amount": 4000} for m in range(1, 6)]); R.append(A4)
S1 = row("Shivani", "ADVANCE_ISSUE", 20000, "2026-11-15", instalment=8000, special=True, narration="ok"); R.append(S1)
R.append(row("Shivani", "ADVANCE_INSTALMENT", -8000, "2026-11", contra_of=S1["id"], closed_month="2026-11"))
with open(os.path.join(T, "ledger.jsonl"), "w") as f:
    for r in R: f.write(json.dumps(r) + "\n")
RES = []
def ok(n, c, w=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(w)[:200]))
try:
    sys.path.insert(0, D)
    spec = importlib.util.spec_from_file_location("staff_ledger_w", os.path.join(D, "staff_ledger.py"))
    sl = importlib.util.module_from_spec(spec); spec.loader.exec_module(sl)
    la = importlib.import_module("ledger_advances")
    h = la.render(vars(sl), "Darpan")
    if OUT: open(OUT, "w").write("<!doctype html><meta charset=utf-8><body style='margin:0;background:#222'>" + h)
    t = h
    ok("A1 the strip: Darpan · 4 and Shivani · 1, and All (the old page)", "Darpan · 4" in t and "Shivani · 1" in t and "/advances?view=all" in t)
    ok("A2 owed: Loan A 1.66 + Loan B 1.80", "Loan A 1.66</b> + <b>Loan B 1.80" in t, t[t.find("Owed"):t.find("Owed") + 120])
    ok("A3 December salary (paid in January): Rs 20,000 = Rs 15,000 advance + Rs 5,000 Loan A",
       "December salary (paid in January) will have <b>Rs 20,000</b> cut = Rs 15,000 advance + Rs 5,000 Loan A" in t,
       t[t.find("salary (paid"):t.find("salary (paid") + 160])
    i20, i15 = t.find(">Rs 20,000<"), t.find(">Rs 15,000<")
    ok("A4 recent advances newest first (14 Dec before 1 Dec), above Long-term", 0 < i20 < i15 < t.find("Long-term"))
    ok("A5 the Rs 20,000: Rs 4,000 a month from January to May 2027 salaries", "Rs 4,000 a month · from <b>January to May 2027 salaries</b>" in t)
    ok("A6 the Rs 15,000: all from December 2026 salary", "All from <b>December 2026</b> salary" in t)
    ok("A7 Change repayment + Cancel on both new advances", t.count("Change repayment") == 2 and t.count("Cancel — wrong entry") == 2)
    ok("A8 Loan A: each month 5,000 = 4,000 principal + 1,000 interest", "Loan A · with interest" in t and ">Rs 5,000<" in t and ">Rs 4,000<" in t and ">Rs 1,000<" in t)
    ok("A9 principal left Rs 1,66,000 -> Rs 1,62,000 after December, 42 months", "Principal left <b>Rs 1,66,000</b> → Rs 1,62,000 after December · about 42 months more" in t,
       t[t.find("Principal left"):t.find("Principal left") + 120])
    ok("A10 the year: Apr skipped, May/Jun old book, Jul-Oct paid, Nov held, Dec due",
       "Apr<br>skipped" in t and "May<br>old book" in t and t.count("<br>✓") == 4 and "Nov<br>held" in t and "Dec<br>due" in t)
    ok("A11 the words: Skipped April, Held November", "Skipped: <b>April</b> (old book)." in t and "free skips used" not in t and "Held: <b>November</b>" in t)
    ok("A12 Loan B one line: interest-free, begins after Loan A is cleared (about June 2030)",
       "Loan B · Rs 1,80,000 · interest-free" in t and "begins after Loan A is cleared (about June 2030)" in t, t[t.find("Loan B ·"):t.find("Loan B ·") + 260])
    ok("A13 cleared advances folded: 1", "Cleared advances · 1" in t)
    hs = la.render(vars(sl), "Shivani")
    ok("A14 Shivani: no loans -> 'Owed: Rs 12,000 in advances'; Rs 8,000 a month", "Owed: <b>Rs 12,000</b> in advances" in hs and "Rs 8,000 a month from salary" in hs)
except Exception as ex:                                  # noqa: BLE001
    import traceback; traceback.print_exc(); ok("SETUP", False, ex)
print("RESULT S1337 %d/%d" % (sum(RES), len(RES)))
