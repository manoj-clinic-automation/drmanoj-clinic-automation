#!/usr/bin/env python3
"""walk_s1360.py <dir holding the finance modules> <a database with the live schema> -- made-up rows. 'RESULT S1360 n/9'. CONTROL: S1358's file red."""
import datetime as dt, os, shutil, sqlite3, sys, tempfile
D, SCHEMA = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); T = tempfile.mkdtemp(prefix="w1360_"); DB, LAB = os.path.join(T, "f.db"), os.path.join(T, "lab.db")
os.environ.update(FINANCE_DB=DB, LAB_DB=LAB, SLIP_NOW="2027-03-20T12:00:00", TZ="Asia/Kolkata")
sys.path = [D] + [x for x in sys.path if os.path.abspath(x or ".") != os.path.dirname(os.path.abspath(__file__))]; sys.dont_write_bytecode = True
RES = []
def t(n, f):
    try:
        r = f(); c, w = (r if isinstance(r, tuple) else (r, ""))
    except Exception as ex:                              # noqa: BLE001
        c, w = False, "%s: %s" % (type(ex).__name__, ex)
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(w)[:220]))
s = sqlite3.connect("file:%s?mode=ro" % SCHEMA, uri=True); c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
for (q,) in s.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' ORDER BY type='table' DESC"):
    try:
        c.execute(q)
    except sqlite3.Error:
        pass
lab = sqlite3.connect(LAB)
lab.execute("CREATE TABLE lm_receipt_user (source TEXT, refno INTEGER, rdate TEXT, amount REAL, mode TEXT, cancelled INTEGER)")
lab.execute("CREATE TABLE bills (source TEXT, refno INTEGER, srlno TEXT, bill_date TEXT, cancelled INTEGER)")
import clinic_money as CM
CM._now = lambda: dt.datetime(2027, 3, 20, 12, 0); CM._ensure(c)
BANK = {}
CM._bank = lambda con, d, now=None: ({"state": "applied"}, [dict(txn_time="1%d:05:00" % i, amount_p=a * 100, rrn="W13600%d" % i, mode="UPI") for i, a in enumerate(BANK[d])])
def ins(table, **kw):
    for r in c.execute("PRAGMA table_info(%s)" % table).fetchall():
        if r[3] and r[4] is None and not r[5] and r[1] not in kw:
            kw[r[1]] = 0 if "INT" in (r[2] or "").upper() else ""
    c.execute("INSERT INTO %s (%s) VALUES (%s)" % (table, ",".join(kw), ",".join("?" * len(kw))), list(kw.values()))
N = [0]
def day(d, pharm=None, kal=None, labs=(), labbank=()):
    BANK[d] = [600, 3210]
    ins("clinic_day_line", business_date=d, section="consult", sn=1, patient="Walk", clinic_id=str(700001), amount_p=60000, mode="Online Payment")
    ins("clinic_register_day", business_date=d, cons_cash_p=0, cons_upi_p=60000)
    if pharm:
        ins("sale_bill", unit="medical", business_date=d, bill_no=pharm, net_p=321000, cash_p=321000, is_credit_note=0)
    if kal:
        ins("darpan_kal_day", unit="medical", business_date=d, expected_p=kal[0] * 100, handed_p=kal[1] * 100)
    for no, amt, mode in labs:
        N[0] += 1
        lab.execute("INSERT INTO lm_receipt_user VALUES ('labpc',?,?,?,?,0)", (N[0], d + " 13:00", amt, mode)); lab.execute("INSERT INTO bills VALUES ('labpc',?,?,?,0)", (N[0], no, d + " 12:00"))
    for a in labbank:
        N[0] += 1; ins("upi_txn", unit="lab", txn_date=d, txn_time="10:00:00", amount_p=a * 100, rrn="L%d" % N[0], mode="UPI")
    c.commit(); lab.commit()
fl = lambda d: [f for f in CM.match_day(c, d)["flags"] if f["code"] == "bank_extra"]
def is_(d, want, no=""):
    f = fl(d); x = f[0]["text"] if f else ""
    who = "lab" if "NK Pathology" in x else ("pharmacy" if "pharmacy" in x.lower() else "")
    return len(f) == 1 and f[0]["owner"] and who == want and (no in x), x
day("2027-03-01", pharm="W01", kal=(9000, 5790))
t("P1 a pharmacy bill of that amount AND Darpan's cash short by it: the pharmacy is named", lambda: is_("2027-03-01", "pharmacy", "W01"))
day("2027-03-02", pharm="W02", kal=(9000, 9000))
t("P2 the same bill, but Darpan handed the full cash: the pharmacy is not blamed; the flag stands", lambda: is_("2027-03-02", ""))
day("2027-03-03", pharm="W03")
t("P3 no filing for that day yet: nobody is named", lambda: is_("2027-03-03", ""))
day("2027-03-04", pharm="W04", kal=(9000, 9000), labs=(("4", 700, "UPI"), ("7", 3210, "UPI"), ("8", 500, "CASH")), labbank=(700,))
t("L1 a lab bill of that amount by UPI, and the lab's bank short by it: the lab is named, not the pharmacy", lambda: is_("2027-03-04", "lab", "bill 7"))
day("2027-03-05", labs=(("7", 3210, "UPI"),), labbank=(3210,))
t("L2 the lab's own bank has the money: the lab is not named", lambda: is_("2027-03-05", ""))
day("2027-03-06", labs=(("7", 3210, "UPI"),))
t("L3 the lab's statement is not in: not named", lambda: is_("2027-03-06", ""))
day("2027-03-08", labs=(("7", 3210, "UPI"), ("9", 3210, "UPI")), labbank=(3210,))
t("L4 two lab bills of the same amount: not guessed", lambda: is_("2027-03-08", ""))
def tap():
    from flask import Flask
    q = [dict(id=1, code="bank_extra", business_date="2027-03-04", key=fl("2027-03-04")[0]["key"])]
    with Flask("w").app_context():
        h = CM._s1358_taps(c, q[0])
    return "Settled — lab bill 7, paid into the clinic UPI" in h and "pharmacy bill" not in h, h
t("T1 his first button names the lab bill", tap)
def gone():
    lab.close(); os.remove(LAB); return is_("2027-03-04", "")
t("T2 the lab's book not readable: the flag stands without a name", gone)
print("RESULT S1360 %d/%d" % (sum(RES), len(RES))); shutil.rmtree(T, ignore_errors=True)
