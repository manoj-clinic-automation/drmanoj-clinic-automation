#!/usr/bin/env python3
"""live_s1335.py NEWDIR -- kit S1335 on the box, READ ONLY, before anything is placed. Counts only: no name, no figure.
  V1 every person with an open advance: the new page draws, no fault;  V2 each page carries 'Owed:' and the salary line;
  V3 a person with an interest loan shows 'Loan A' and its year strip;  V4 the ledger and the users file are unchanged.
Prints 'LIVE S1335: n/m' last."""
import hashlib, importlib.util, os, sys
NEW = os.path.abspath(sys.argv[1])
LDIR = os.environ.get("LEDGER_DIR", "/root/staff_ledger")
W = [os.path.join(LDIR, x) for x in ("ledger.jsonl", "users.json")]
def md5(p):
    try: return hashlib.md5(open(p, "rb").read()).hexdigest()
    except OSError: return "ABSENT"
H0 = {p: md5(p) for p in W}
ok = [0]; n = [0]
def t(name, c):
    n[0] += 1
    if c: ok[0] += 1
    print(("PASS " if c else "FAIL ") + name)
sys.path.insert(0, NEW)
spec = importlib.util.spec_from_file_location("staff_ledger_live", os.path.join(NEW, "staff_ledger.py"))
SL = importlib.util.module_from_spec(spec); spec.loader.exec_module(SL)
spec = importlib.util.spec_from_file_location("ledger_advances", os.path.join(NEW, "ledger_advances.py"))
LA = importlib.util.module_from_spec(spec); spec.loader.exec_module(LA)
ns = vars(SL)
rows = SL.load_ledger()
view = SL.loans_view(rows, SL.next_close_month(rows))
people = [d["staff"] for d in view["staff"] if any(x["open"] for x in d["tranches"])]
faults, owed, loana, withloan = 0, 0, 0, 0
for p in people:
    try:
        h = LA.render(ns, p)
    except Exception as ex:                              # noqa: BLE001
        faults += 1; print("  fault: %s" % type(ex).__name__); continue
    owed += ("Owed:" in h and "salary" in h)
    d = next(x for x in view["staff"] if x["staff"] == p)
    if any(x["open"] and x["interest"] for x in d["tranches"]):
        withloan += 1
        loana += ("Loan A" in h and "THIS YEAR" in h)
t("V1 the page draws for every person with an open advance (%d)" % len(people), people and not faults)
t("V2 'Owed:' and the salary line on each", owed == len(people))
t("V3 each person with an interest loan shows Loan A and the year (%d)" % withloan, loana == withloan)
t("V4 the ledger and the users file are unchanged", all(md5(p) == H0[p] for p in W))
print("LIVE S1335: %d/%d" % (ok[0], n[0]))
