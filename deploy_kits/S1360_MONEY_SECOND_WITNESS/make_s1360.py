#!/usr/bin/env python3
"""make_s1360.py <from clinic_money.py> <to> -- S1360: each edit an exact, once-only replacement."""
import sys
s = open(sys.argv[1], encoding="utf-8").read()
def r(a, b):
    global s
    if s.count(a) != 1:
        sys.exit("!! %d hits for %r" % (s.count(a), a[:80]))
    s = s.replace(a, b)
i = s.index("def _s1358_pharmacy("); j = s.index("def _s1358_name(o):")
s = s[:i] + '''S1360_LAB_DB = os.environ.get("LAB_DB", "/root/labdata/lab.db")
S1360_SLACK_P = 10000                                        # a day's small change: Rs 100


def _s1360_pharmacy(con, d, amount_p):
    """S1360 (the owner, 15-Dec-2026 10:46: "same date pharmacy filing would be a better check"): the pharmacy's UPI comes from its own
    bank, its sale from Marg, its cash from Darpan. A pharmacy customer who paid HERE leaves that day's handed cash short by the
    same money -- so the pharmacy is named only when one bill has exactly this amount AND Darpan's cash was short by it."""
    if not (_table(con, "sale_bill") and _table(con, "darpan_kal_day")):
        return ""
    k = con.execute("SELECT expected_p, handed_p FROM darpan_kal_day WHERE unit='medical' AND business_date=? AND handed_p IS NOT NULL "
                    "AND expected_p IS NOT NULL", (d,)).fetchone()
    if k is None or int(k[0]) - int(k[1]) < amount_p - S1360_SLACK_P:
        return ""
    r = con.execute("SELECT bill_no FROM sale_bill WHERE unit='medical' AND business_date=? AND net_p=? AND is_credit_note=0 LIMIT 2", (d, amount_p)).fetchall()
    return str(r[0][0]) if len(r) == 1 else ""


def _s1360_lab(con, d, amount_p):
    """The lab's day the same way: its bills and their UPI from Labmate (lab.db, read only), its UPI in the bank from its own statement.
    Named only when one lab bill of the day was received by UPI for exactly this amount AND the lab's bank is short by it."""
    import sqlite3                                           # noqa: PLC0415
    bank = con.execute("SELECT COUNT(*), COALESCE(SUM(amount_p),0) FROM upi_txn WHERE unit='lab' AND txn_date=?", (d,)).fetchone()
    if not bank[0] or not os.path.isfile(S1360_LAB_DB):      # no statement of the lab's that day: nothing to lay it beside
        return ""
    lab = sqlite3.connect("file:%s?mode=ro" % S1360_LAB_DB, uri=True, timeout=5)
    try:
        per = {}
        for ref, amt in lab.execute("SELECT refno, amount FROM lm_receipt_user WHERE source='labpc' AND rdate LIKE ? AND IFNULL(cancelled,0)=0 "
                                    "AND UPPER(TRIM(IFNULL(mode,''))) NOT IN ('CASH','')", (d + "%",)):
            per[ref] = per.get(ref, 0) + int(round(float(amt or 0) * 100))
        if sum(per.values()) - int(bank[1]) < amount_p - S1360_SLACK_P:
            return ""
        hit = [ref for ref, p in per.items() if p == amount_p]
        if len(hit) != 1:
            return ""
        b = lab.execute("SELECT srlno FROM bills WHERE source='labpc' AND refno=? AND bill_date LIKE ? AND cancelled=0", (hit[0], d + "%")).fetchone()
        return str(b[0]) if b else ""
    finally:
        lab.close()


def _s1360_whose(con, d, amount_p):
    """Whose is a payment in the clinic's bank that no clinic bill explains? ('told'|'lab'|'pharmacy'|'', the bill)."""
    try:
        if _table(con, "owner_day_entry") and con.execute(
                "SELECT 1 FROM owner_day_entry WHERE unit='medical' AND business_date=? AND kind='other_account' AND amount_p=? AND removed_at IS NULL",
                (d, amount_p)).fetchone():
            return "told", ""
    except Exception:                                        # noqa: BLE001
        pass
    for who, fn in (("lab", _s1360_lab), ("pharmacy", _s1360_pharmacy)):
        try:
            no = fn(con, d, amount_p)
            if no:
                return who, no
        except Exception:                                    # noqa: BLE001 -- the flag stands without the name
            pass
    return "", ""


S1360_WORDS = {"lab": " It is NK Pathology's: lab bill %s of that day is exactly this amount, written UPI, and the lab's own bank is short by it — the "
                      "patient paid into the clinic's UPI.",
               "pharmacy": " It is the pharmacy's: bill %s of that day is exactly this amount and Darpan's cash that day was short by it — the customer "
                           "paid into the clinic's UPI."}
S1360_TAP = {"lab": "settled — lab bill %s, paid into the clinic UPI", "pharmacy": "settled — pharmacy bill %s, paid into the clinic UPI"}


''' + s[j:]
r('ph, ph_no = _s1358_pharmacy(con, d, b["amount_p"])', 'ph, ph_no = _s1360_whose(con, d, b["amount_p"])')
r('res["p4"]["bank_open"].append(dict(b, pharmacy=ph_no))', 'res["p4"]["bank_open"].append(dict(b, whose=ph, whose_no=ph_no))')
r('''                                             (" The pharmacy has one bill of exactly this amount that day (%s, written cash) — most likely that customer "
                                              "paid into the clinic's UPI." % ph_no) if ph_no else ""),''',
  '''                                             (S1360_WORDS[ph] % ph_no) if ph_no else ""),''')
r('''ph = next((b["pharmacy"] for b in p4.get("bank_open", []) if r["code"] == "bank_extra" and b.get("pharmacy")
                   and''', '''ph = next((S1360_TAP[b["whose"]] % b["whose_no"] for b in p4.get("bank_open", []) if r["code"] == "bank_extra" and b.get("whose_no")
                   and''')
r('''opts.insert(0, "settled — pharmacy bill %s, paid into the clinic UPI" % ph)''', '''opts.insert(0, ph)''')
open(sys.argv[2], "w", encoding="utf-8").write(s)
