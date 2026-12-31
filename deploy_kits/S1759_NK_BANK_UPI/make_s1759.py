#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1759.py <folder of the live files> <to> -- anchored edits; each anchor exactly once, each FROM pin checked."""
import hashlib
import os
import sys

SRC, TO = sys.argv[1], sys.argv[2]
OLD_BANK = '''        got = dict((d, round((p or 0) / 100.0, 2)) for d, p in con.execute("SELECT txn_date, SUM(amount_p) FROM upi_txn WHERE unit='lab' AND txn_date>=? AND txn_date<=? GROUP BY txn_date", (a, b)))
        lo, hi = con.execute("SELECT MIN(txn_date), MAX(txn_date) FROM upi_txn WHERE unit='lab'").fetchone()
        return got, lo or "9999", hi or ""
'''
NEW_BANK = '''        got = dict((d, x[0]) for d, x in BU.read(con, a, b).items())         # S1759: the daily report, and the account statement where there is none
        return (got,) + BU.reach(con)
'''
SAY = '''

def upi_say(M):
    """S1759: whose figure the month's UPI is, in a few words."""
    w = M["upi_wait"]
    if not M["upi_bk"]:
        return "as entered, the bank's figure is not in yet"
    return "by the bank; entered %s" % inr(M["upi_in"]) + ((", %s as entered" % (J.dm(w[0]) if len(w) == 1 else "%d days" % len(w))) if M["upi_open"] else "")


def from_statement(a, b):
    """S1759: how many days of a..b have the account statement's figure, no daily report."""
    try:
        return sum(1 for x in BU.read(LS._fin(), a, b).values() if x[1] == "statement")
    except Exception:                                                      # noqa: BLE001 -- only a note
        return 0


def pay():
    """lab_dthpay'''
MARK = '''    if J.has(c, "lab_bal"):
        paid = "IFNULL(paid_on'''
EDITS = {
    "lab_month.py": ("0f05408a", [
        ('KIT = "S1757_NK_FINANCE_DASHBOARD"', 'KIT = "S1759_NK_BANK_UPI"'),
        ('miscellaneous ones he types, the net after them, and DTH\'s payment as a section of its own: work done and payment received are two figures, never added."""',
         'miscellaneous ones he types, the net after them, and DTH\'s payment as a section of its own: work done and payment received are two figures, never added.\n'
         'S1759_NK_BANK_UPI (session 829, 31-Dec-2026; his 09:23): a month\'s UPI is the bank\'s figure (lab_bankupi); what reception entered stands beside it, and for a day the bank has not reported yet."""'),
        ('import lab_discharge as LD                                                 # noqa: E402', 'import lab_bankupi as BU                                                   # noqa: E402\nimport lab_discharge as LD                                                 # noqa: E402'),
        (MARK, '''    if J.has(c, "lm_receipt_user") and J.has(c, "lab_match") and J.has(c, "lab_sample"):      # S1759: a payment Labmate got on a later day, for a bill whose money reception had entered
        put(c.execute("SELECT substr(r.rdate,1,10), 'l', COUNT(*), SUM(IFNULL(s.cash,0)), SUM(IFNULL(s.upi,0)) FROM lm_receipt_user r JOIN bills b ON b.source=r.source AND b.refno=r.refno"
                      " JOIN lab_match m ON m.bkey=b.source||'|'||b.refno JOIN lab_sample s ON s.id=m.sample_id WHERE r.rdate>=? AND r.rdate<? AND substr(b.bill_date,1,10)<substr(r.rdate,1,10)"
                      " AND IFNULL(s.cash,0)+IFNULL(s.upi,0)>0 GROUP BY 1", (a, e)))
''' + MARK),
        ('    share, rate = ours(m), figure(K_SUGAR, m)\n', '    share, rate = ours(m), figure(K_SUGAR, m)\n    U = BU.blend(dict((d, sum(r["u"] for r in D[d]["rows"]) + D[d]["late"][1]) for d in ds), bank(ds[0], ds[-1])[0] if ds else {})             # S1759\n'),
        ('    return {"m": m, "days": ds,', '    return {**U, "m": m, "days": ds,'),
        (' "upi": round(sum(r["u"] for r in rows) + late[1], 2), "net":', ' "net":'),
        (OLD_BANK, NEW_BANK),
        ('    """({day: rupees in the bank\'s UPI report of the lab}, its first day, its last day)."""', '    """({day: rupees the bank received by UPI for the lab}, its first day, its last day)."""'),
        ('\n\ndef pay():\n    """lab_dthpay', SAY),
        ('("", "Money in: UPI", M["upi"], "with balances received")', '("", "Money in: UPI", M["upi"], upi_say(M))'),
        ('">Discount ₹", ">Net ₹", ">Cash ₹", ">UPI ₹", ">Due ₹"], rows)\n    X = M["chg"]', '">Discount ₹", ">Net ₹", ">Cash ₹", ">UPI entered ₹", ">Due ₹"], rows)\n    X = M["chg"]'),
        ('lambda x: x["cash"], lambda x: x["upi"])', 'lambda x: x["cash"], lambda x: x["upi"], lambda x: x["upi_in"])'),
        ('"lab only, DTH\'s payments not in it")))', '"UPI by the bank; lab only, DTH\'s payments not in it")))'),
        ('">Discount given ₹", ">Cash ₹", ">UPI ₹"] + more', '">Discount given ₹", ">Cash ₹", ">UPI by the bank ₹", ">UPI entered ₹"] + more'),
        ('table(["Day", ">Cash ₹", ">UPI ₹", ">Bank UPI report ₹", "UPI beside the bank"], mr + [("to", [esc(name(m)), inr(M["cash"]), inr(M["upi"]), ',
         'table(["Day", ">Cash ₹", ">UPI entered ₹", ">UPI by the bank ₹", "Entered, beside the bank"], mr + [("to", [esc(name(m)), inr(M["cash"]), inr(M["upi_in"]), '),
        ('They are in the figures above.</div></section>" % (inr(M["late"][2]), inr(M["late"][0] + M["late"][1]))',
         'They are in the figures above.%s%s</div></section>" % (inr(M["late"][2]), inr(M["late"][0] + M["late"][1]),\n'
         '        " The month\'s UPI is taken as ₹%s: the bank\'s figure%s." % (inr(M["upi"]), ", and ₹%s as entered for %s" % (inr(M["upi_open"]), J.dm(M["upi_wait"][0]) if len(M["upi_wait"]) == 1 else "%d days the bank has not reported yet" % len(M["upi_wait"])) if M["upi_open"] else "") if M["upi_bk"] else "",\n'
         '        (lambda n: " The bank\'s figure of %d days is from the account statement." % n if n else "")(from_statement(ds[0], ds[-1])))'),
        ('    sh = LD._Sheet("Year %s" % fy, [18] + [14] * 13)', '    sh = LD._Sheet("Year %s" % fy, [18] + [14] * 14)'),
        ('"Of it my patients", "Cash", "UPI")', '"Of it my patients", "Cash", "UPI by the bank", "UPI entered")'),
        ('x["mine"]["net"], x["cash"], x["upi"]] for x in Y]', 'x["mine"]["net"], x["cash"], x["upi"], x["upi_in"]] for x in Y]'),
        ('for r in rows), 2), LD.BAM) for i in range(12)])', 'for r in rows), 2), LD.BAM) for i in range(13)])')]),
    "lab_dashboard.py": ("bea03340", [
        ('KIT = "S1757_NK_FINANCE_DASHBOARD"', 'KIT = "S1759_NK_BANK_UPI"'),
        ('"""[(month, entered, bank, days compared, days that differ)]: only the days the bank\'s reports reach."""', '"""[(month, entered, bank, days compared, days that differ)]: only the days the bank has a figure of."""'),
        ('        ds = [d for d in ds if lo <= d <= hi]\n', '        ds = [d for d in ds if d in bk]\n'),
        ('        bk, lo, hi = LM.bank(ds[0], ds[-1])', '        bk, _lo, hi = LM.bank(ds[0], ds[-1])'),
        ('<h2>UPI entered, beside the bank\'s report</h2>', '<h2>UPI entered, beside the bank\'s figure</h2>'),
        ('Only the days the bank\'s reports reach. Tap a month', 'Only the days the bank has a figure of: its daily report, or the account statement where there is none. The bank\'s figure is the one used on these pages. Tap a month'),
        ('"cash %s, UPI %s" % (inr(M["cash"]), inr(M["upi"]))', '"cash %s, UPI %s %s" % (inr(M["cash"]), inr(M["upi"]), "by the bank" if M["upi_bk"] else "as entered")')]),
    "lab_journey_web.py": ("54da6f2d", [
        ('''def _late_lines(c, day, pays):
    """A balance Labmate itself received that day for an older bill, unless reception entered the same payment."""
''', '''def _own_day(c, bk, b, day, late, was):
    """S1759: (what of `late` the bill's own day already holds, how it was paid there). Reception entered the money on that day and Labmate got it on a later one: it is one payment.
    `was` = what Labmate got between the two days (an earlier line answered for its part)."""
    s = _rec_entry(c, bk)
    if not s or s["kind"] != "lab" or sum(_rec_money(c, s, bk)) <= 0.5:
        return 0.0, []
    d0 = (b[0] or "")[:10]
    r = next((x for x in day_money(c, d0)["rows"] if x["bkey"] == bk), None)
    if not r:
        return 0.0, []
    then = c.execute("SELECT SUM(amount) FROM lm_receipt_user WHERE source=? AND refno=? AND rdate>? AND IFNULL(cancelled,0)=0", (J.MACHINE, r["b"]["refno"], d0 + "~")).fetchone()[0] or 0
    got = r["cash"] + r["upi"]
    extra = got - max(0.0, float(r["b"].get("receipt") or 0) - then)          # on that day in reception's entry, not in Labmate yet
    full = float(r["b"].get("net") or 0) + home_charge(c, s, r["b"])
    over = lambda x: max(0.0, min(x, extra, got + x - full))               # noqa: E731
    return round(max(0.0, over(was + late) - over(was)), 2), [{"cash": r["cash"], "upi": r["upi"]}]


def _late_lines(c, day, pays):
    """A balance Labmate itself received that day for an older bill, unless reception entered the same payment."""
'''),
        ('''        left = 0 if _co_tag(b[4])[0] else float(b[3] or 0)
        out.append({"row": {"day": b[0][:10], "lab_no": J.norm_num(b[1]),''', '''        else:                                                              # S1759: reception had it on the bill's own day
            was = c.execute("SELECT SUM(amount) FROM lm_receipt_user WHERE source=? AND refno=? AND rdate>? AND rdate<? AND IFNULL(cancelled,0)=0",
                            (J.MACHINE, ref, (b[0] or "")[:10] + "~", day)).fetchone()[0] or 0
            over, how = _own_day(c, bk, b, day, cash + upi, was)
            if over > 0.5:
                cash, upi = _less(cash, upi, over, how)
                if cash + upi <= 0.5:
                    continue
        left = 0 if _co_tag(b[4])[0] else float(b[3] or 0)
        out.append({"row": {"day": b[0][:10], "lab_no": J.norm_num(b[1]),''')]),
}
for f, (pin, es) in EDITS.items():
    b = open(os.path.join(SRC, f), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != pin:
        sys.exit("STOP %s is not at %s" % (f, pin))
    s = b.decode("utf-8")
    for a, z in es:
        if s.count(a) != 1:
            sys.exit("STOP %s: anchor %d times: %s" % (f, s.count(a), a[:70]))
        s = s.replace(a, z)
    open(os.path.join(TO, f), "wb").write(s.encode("utf-8"))
    print(f, hashlib.md5(s.encode("utf-8")).hexdigest())
