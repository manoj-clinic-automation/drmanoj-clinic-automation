"""selftest_spine.py -- S272 / kit S331. Every reader and the gate are MADE TO FAIL on purpose (the F-536 rule).

    python selftest_spine.py            -> 'SELFTEST OK  n checks' or 'SELFTEST FAILED' with the first failure

Fixtures are synthetic rows (no real export ships in a kit: F-185, PHI). Each reader is shown a correct
report and then a corrupted one, and must pass the first and refuse the second. The builder is given a
tiny evidence store and must swap a good build in, refuse a bad one, and leave the last good spine alone.
"""
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import marg_read as M          # noqa: E402
import spine_build as B        # noqa: E402
import spine_evidence as E     # noqa: E402
from spine_read import Spine   # noqa: E402

N = 0


def check(name, ok):
    global N
    N += 1
    if not ok:
        print("SELFTEST FAILED at check %d: %s" % (N, name))
        sys.exit(1)


MOB = "9" + "0" * 8 + "1"          # a synthetic 10-digit string, built here so no number sits in the file (F-185)
HEAD = [["SANJEEVNI MEDICOS"], ["35G/15B , RAMPUR BAGH BAREILLY"], ["Phone : 0000000000"]]


def closing(items, total, day="31-03-2026"):
    rows = HEAD + [["WHOLE STORES CLOSING STOCK AS ON " + day], ["S.No.", "Description", "Total Stock", "Unit"]]
    for n, (name, pack, qty, unit) in enumerate(items, 1):
        rows.append(["%d.0" % n, "%-30s%s" % (name, pack), qty, unit])
    rows.append(["TOTAL", "", str(total), ""])
    rows.append(["MARG ERP NANO Rs.5550 | Manage Stock | Call 0000000000"])
    return rows


def salt_list(groups):
    rows = HEAD + [["SALT WISE ITEM LIST"], ["S.No.  DESCRIPTION", "PACKING", "P.RATE", "S.RATE", "M.R.P."]]
    for g, items in groups:
        rows.append([g, "", "0.0", "0.0", "0.0"])
        for n, (name, pack, p, s, m) in enumerate(items, 1):
            rows.append(["%d   %s" % (n, name), pack, p, s, m])
    return rows


def sale(bills, day="01-04-2026"):
    rows = HEAD + [["BILL WISE SALES STATEMENT"], ["BILL NO.", "DESCRIPTION", "D.R.", "GROSS AMT.", "DISCOUNT", "TAX", "DR/CR", "NET AMT.", "CASH"], [day]]
    tot = 0.0
    for no, gross, lines in bills:
        rows.append([no, "SOME PERSON", MOB, str(gross), "0", "0", "0", str(gross), str(gross)])   # the patient columns
        tot += gross
        for i, (name, qty, rate) in enumerate(lines, 1):
            rows.append(["", "%d   0 %-20s1*10" % (i, name), qty, "%.2f  1/28" % rate, "B1"])
    rows.append(["", "", "DAY TOTAL :", "%.2f" % tot, "0", "0", "0", "%.2f" % tot, "%.2f" % tot])
    rows.append(["Total No. of", "Bills: %d" % len(bills), "GRAND TOTAL :", "%.2f" % tot, "0", "0", "0", "%.2f" % tot, "%.2f" % tot])
    return rows


def pbill(bills, d1="01-04-2026", d2="30-04-2026"):
    rows = HEAD + [["BILL WISE PURCHASE STATEMENT FROM %s TO %s" % (d1, d2)], ["BILL NO.", "PARTY NAME", "CASH", "CREDIT"]]
    tot = 0.0
    day = None
    for d, no, party, amt in bills:
        if d != day:
            rows.append([d]); day = d
        rows.append([no, party, "-", str(amt)]); tot += amt
    rows.append(["TOTAL", str(tot), "-", str(tot)])
    return rows


def plines(sups, d1="01-04-2026", d2="30-04-2026"):
    rows = HEAD + [["SUPPLIER/ITEM WISE PURCHASE STATEMENT FROM %s TO %s" % (d1, d2)],
                   ["BILL", "ITEM DESCRIPTION", "PACKING BATCH", "EXP.", "TAX", "QTY.", "FREE", "RATE", "DIS.", "AMOUNT NET RATE", "LOOS PURC. ?", "AMOUNT"]]
    gt = [0.0, 0.0]
    for sup, lines in sups:
        rows.append([sup]); st = [0.0, 0.0]
        for bill, name, pack, qty, rate in lines:
            amt = qty * rate
            rows.append([bill, name, pack, "1/28", "5.0", str(qty), "", str(rate), "0.0", "%.2f  %.2f" % (amt, rate / 10), "%d  %.2f" % (qty * 10, rate), str(amt)])
            st[0] += amt; st[1] += amt
        rows.append(["", "", "", "", "", "", "", "TOTAL", "", "%.2f" % st[0], "", "%.2f" % st[1]])
        gt[0] += st[0]; gt[1] += st[1]
    rows.append(["GRAND", "TOTAL", "", "", "", "", "", "", "", "%.2f" % gt[0], "", "%.2f" % gt[1]])
    return rows


# ======================================================================= readers
def test_readers():
    items = [("ALPHA TAB", "1*10", "3:5", "STRI"), ("BETA BELT L", "1*1", "2.0", "ITEM"), ("GAMMA SYP", "1*1", "-", "BTL")]
    r = M.read_closing(closing(items, 37))
    check("closing: a correct report passes", r.ok and r.data["as_on"] == "2026-03-31" and len(r.data["items"]) == 3)
    check("closing: 3:5 of a 1*10 is 35 units, a plain figure is itself", r.data["items"][0]["units"] == 35 and r.data["items"][1]["units"] == 2)
    check("closing: a wrong printed TOTAL is refused", not M.read_closing(closing(items, 36)).ok)
    rows = closing(items, 37); rows[6][0] = "3.0"
    check("closing: a broken serial is refused", not M.read_closing(rows).ok)
    rows = closing(items, 37); rows.insert(7, ["some stray text"])
    check("closing: an unclassified row is refused", not M.read_closing(rows).ok)
    check("closing: a category-filtered print is NOT this reader's report", M.identify(HEAD + [["ORTHOTICS CLOSING STOCK AS ON 01-01-2026"], ["S.No.", "Description", "Total Stock", "Unit"]]) is None)

    groups = [("PARACETAMOL", [("ALPHA TAB", "1*10", "8.0", "9.0", "10.0")]), ("BELTS", [("BETA BELT L", "1*1", "100.0", "110.0", "120.0")])]
    r = M.read_grouped_list(salt_list(groups), "SALT_WISE_ITEM_LIST", r'SALT\s+WISE\s+ITEM\s+LIST')
    check("salt list: a correct report passes and carries the MRP", r.ok and r.data["items"][0]["mrp"] == 10.0 and r.data["items"][1]["group"] == "BELTS")
    rows = salt_list(groups); rows.insert(6, ["SANJEEVNI MEDICOS"]); rows.insert(7, ["Page No..2"])
    r = M.read_grouped_list(rows, "SALT_WISE_ITEM_LIST", r'SALT\s+WISE\s+ITEM\s+LIST')
    check("salt list: a page header inside a group is furniture, not a salt (F-536)", r.ok and all(d["group"] != "SANJEEVNI MEDICOS" for d in r.data["items"]))
    rows = salt_list(groups); rows[6][0] = "2   ALPHA TAB"
    check("salt list: a serial that does not restart at 1 under a heading is refused", not M.read_grouped_list(rows, "SALT_WISE_ITEM_LIST", r'SALT\s+WISE').ok)

    bills = [("A000001", 100.0, [("ALPHA TAB", "1:0", 100.0)]), ("CN000001", -50.0, [("ALPHA TAB", "0:5", 100.0)])]
    r = M.read_sale_detail(sale(bills))
    check("sale: a correct report passes; a CN bill is a credit note", r.ok and len(r.data["bills"]) == 2 and r.data["bills"][1]["credit_note"])
    js = json.dumps(r.data)
    check("sale: the reading carries NO patient cell (name or mobile)", "SOME PERSON" not in js and MOB not in js)
    check("sale: bill money is in paise", r.data["bills"][0]["gross_p"] == 10000)
    rows = sale(bills); rows[-1][1] = "Bills: 3"
    check("sale: a footer bill count that disagrees is refused", not M.read_sale_detail(rows).ok)
    rows = sale(bills); rows[-1][3] = "60.00"
    check("sale: a GRAND TOTAL that does not equal the bills is refused", not M.read_sale_detail(rows).ok)
    rows = sale(bills); rows[7][1] = "2   0 ALPHA TAB           1*10"
    check("sale: line numbers that do not run 1..n are refused", not M.read_sale_detail(rows).ok)

    pb = [("02-04-2026", "0160.0", "DRUG DEAL BAREILLY", 500.0), ("02-04-2026", "7.0", "OTHER PHARMA", -120.0)]
    r = M.read_purchase_billwise(pbill(pb))
    check("purchase bill-wise: passes; a minus bill is a RETURN; bill number is text with its zeros", r.ok and r.data["bills"][1]["direction"] == "RETURN"
          and r.data["bills"][0]["bill"] == "0160" and r.data["bills"][0]["date"] == "2026-04-02")
    rows = pbill(pb); rows[-1][1] = "381.0"; rows[-1][3] = "381.0"
    check("purchase bill-wise: a TOTAL that does not equal the bills is refused", not M.read_purchase_billwise(rows).ok)

    pl = [("DRUG DEAL BAREILLY", [("160.0", "ALPHA TAB", "1*10", 10, 50.0)]), ("OTHER PHARMA", [("7.0", "BETA BELT L", "1*1", 1, 120.0)])]
    r = M.read_purchase_lines(plines(pl))
    check("purchase lines: passes, grouping and period read from the title, bill number text", r.ok and r.data["grouping"] == "SUPPLIER" and r.data["lines"][0]["bill"] == "160" and r.data["lines"][0]["supplier"] == "DRUG DEAL BAREILLY")
    rows = plines(pl); rows[-1][11] = "999.00"
    check("purchase lines: a GRAND TOTAL off by a rupee is refused", not M.read_purchase_lines(rows).ok)
    rows = plines(pl); rows[7][11] = "501.0"
    check("purchase lines: a supplier TOTAL that does not re-add its lines is refused", not M.read_purchase_lines(rows).ok)

    check("identify: a report is known by its title, not its file name", M.identify(sale(bills)) == "SALE_BILLWISE" and M.identify(pbill(pb)) == "PURCHASE_BILLWISE")
    check("identify: a summary sale layout is refused", M.identify(HEAD + [["BILL WISE SALES STATEMENT"], ["BILL NO.", "PARTY", "AMOUNT"]]) is None)
    check("furniture: Marg's footer is furniture in any capitals", M.furniture(["Marg ERP nano | Call 0000000000"]) == "ADVERT")


# ======================================================================= evidence store
def test_evidence():
    check("evidence: an md5 is not a mobile number", E.phi_free(dict(md5="9" * 32, name="x")))
    check("evidence: a 10-digit mobile anywhere is refused", not E.phi_free(dict(data=dict(note="call " + "9" * 10))))
    check("evidence: a key naming a person is refused", not E.phi_free(dict(data={"patient": "x"})))
    tmp = tempfile.mkdtemp()
    try:
        arch = os.path.join(tmp, "MargArchive", "STOCK_CLOSING", "2026-03")
        os.makedirs(arch)
        import xlwt_free  # noqa: F401  (never present; the .xls writer is not a dependency) -- pragma: no cover
    except ImportError:
        pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ======================================================================= the builder and its gate
def rec(name, family, data, ok=True, checks=None, stamp="20260401-000000"):
    import hashlib
    return dict(md5=hashlib.md5(name.encode()).hexdigest(), name=name, stamp=stamp, reader="test", family=family, ok=ok,
                checks=checks or [("test", ok, "")], failed=[] if ok else ["test"], data=data)


def store(tmp, opening_units=35, recon=True, break_closing=False, bad_file=False):
    d = os.path.join(tmp, "store"); os.makedirs(d, exist_ok=True)
    it = lambda q, name="ALPHA TAB", plain=False: dict(serial=1, name=name, packing="1*10", qty_raw=q, units=M.qty_units(q, "1*10"), unit="STRI", plain=plain)
    recs = [
        rec("open.XLS", "STOCK_CLOSING", dict(as_on="2026-03-31", items=[it("3:5" if opening_units == 35 else "3:6")] + [dict(serial=2, name="X%d" % i, packing="1*1", qty_raw="-", units=0.0, unit="ITEM", plain=False) for i in range(300)], printed_total=35, lines_total=35)),
        rec("close.XLS", "STOCK_CLOSING", dict(as_on="2026-04-05", items=[it("2:0" if not break_closing else "2:1")] + [dict(serial=2, name="X%d" % i, packing="1*1", qty_raw="-", units=0.0, unit="ITEM", plain=False) for i in range(300)], printed_total=20, lines_total=20), stamp="20260405-230000"),
        rec("salt.XLS", "SALT_WISE_ITEM_LIST", dict(as_on="2026-04-01", items=[dict(group="PARACETAMOL", name="ALPHA TAB", packing="1*10", p_rate=8.0, s_rate=9.0, mrp=10.0)])),
        rec("pb.XLS", "PURCHASE_BILLWISE", dict(date_from="2026-04-01", date_to="2026-04-05", bills=[dict(date="2026-04-02", bill="160", supplier="DRUG DEAL", cash_p=0, credit_p=5000, amount_p=5000, direction="PURCHASE")])),
        rec("pl.XLS", "PURCHASE_ITEMWISE", dict(grouping="SUPPLIER", date_from="2026-04-01", date_to="2026-04-05", lines=[dict(seq=1, bill="160", supplier="DRUG DEAL", date="", name="ALPHA TAB", packing="1*10", batch="", qty=1, free=0, loose=10, rate=50.0, purc=50.0, net_amount_p=5000, amount_p=5000, glued=False)])),
    ]
    # sales: 5 days, every day 01..05 Apr, each selling 1 strip; 35 + 10 - 25 = 20 with the reconciliation of -0 ... make it need a recon of -... :
    # opening 35, purchase 10, sales 5x5 = 25 -> 20 = closing 2:0. With recon=False and opening 36 -> 21 != 20.
    for i in range(1, 6):
        d0 = "2026-04-%02d" % i
        recs.append(rec("sale%d.XLS" % i, "SALE_BILLWISE", dict(date_from=d0, date_to=d0, days=[d0], bills=[dict(
            date=d0, bill="A%06d" % i, gross_p=5000, disc_p=0, tax_p=0, drcr_p=0, net_p=5000, cash_p=5000, credit_note=False,
            lines=[dict(seq=1, name="ALPHA TAB", pack="1*10", qty="0:5", rate_p=10000, expiry="", batch="")])]), stamp="202604%02d-230000" % i))
    if bad_file:
        recs.append(rec("bad.XLS", "STOCK_CLOSING", dict(as_on="2026-04-05", items=[it("9:9")] + [dict(serial=2, name="X%d" % i, packing="1*1", qty_raw="-", units=0.0, unit="ITEM", plain=False) for i in range(300)], printed_total=1, lines_total=99), ok=False, checks=[("TOTAL units = sum of every line", False, "printed 1, lines 99")], stamp="20260405-235900"))
    for r in recs:
        json.dump(r, open(os.path.join(d, r["md5"] + ".json"), "w"))
    rules = dict(version="test", opening=dict(as_on="2026-03-31", file_md5_prefix=recs[0]["md5"][:8]), exceptions=[], aliases={}, families={},
                 reconciliation=[dict(k20="ALPHA TAB", units=-1, reason="test", source="test")] if recon else [], min_full_closing_items=250)
    rp = os.path.join(tmp, "rules.json"); json.dump(rules, open(rp, "w"))
    return d, rp


def fake_finance(tmp, n=373):
    p = os.path.join(tmp, "f%d.db" % n)
    if os.path.exists(p):
        return p
    c = sqlite3.connect(p)
    c.execute("CREATE TABLE stock_count_item (id INTEGER)"); c.executemany("INSERT INTO stock_count_item VALUES (?)", [(i,) for i in range(n)]); c.commit(); c.close()
    return p


def test_builder():
    tmp = tempfile.mkdtemp()
    import io, contextlib
    real_main = B.main

    def quiet(argv):
        with contextlib.redirect_stdout(io.StringIO()):
            return real_main(argv)
    B.main = quiet
    try:
        d, rp = store(tmp, opening_units=36, recon=True)             # 36 + 10 - 25 - 1 = 20 = Marg
        out = os.path.join(tmp, "spine.db")
        rc = B.main(["--readings", d, "--rules", rp, "--out", out, "--finance-db", fake_finance(tmp), "--acceptance"])
        check("builder: a consistent store builds and swaps", rc == 0 and os.path.exists(out))
        sp = Spine(out)
        check("read door: stock equals Marg at the closing", sp.stock("ALPHA TAB", "2026-04-05")["spine_units"] == 20 and sp.stock("ALPHA TAB", "2026-04-05")["marg_units"] == 20)
        check("read door: MRP comes from the salt list", sp.fact("ALPHA TAB", "mrp")[0]["value"] == "10.0")
        check("read door: a return-less purchase is a PURCHASE", sp.purchases("2026-04")[0]["direction"] == "PURCHASE")
        good_md5 = open(out, "rb").read()
        d2, rp2 = store(os.path.join(tmp, "b"), opening_units=36, recon=False)     # 36 + 10 - 25 = 21 != 20
        rc = B.main(["--readings", d2, "--rules", rp2, "--out", out, "--finance-db", fake_finance(os.path.join(tmp, "b")), "--acceptance"])
        check("gate: a stock difference at the latest closing FAILS acceptance and swaps nothing", rc == 3 and open(out, "rb").read() == good_md5 and os.path.exists(out + ".failed"))
        c = sqlite3.connect(out + ".failed")
        check("gate: the failed build records the difference as an open finding", c.execute("SELECT COUNT(*) FROM sp_finding WHERE note LIKE 'OPEN%'").fetchone()[0] == 1)
        rc = B.main(["--readings", d2, "--rules", rp2, "--out", os.path.join(tmp, "b", "s.db"), "--finance-db", fake_finance(os.path.join(tmp, "b"))])
        check("gate: without --acceptance the same difference is a dated finding and the build swaps", rc == 0 and Spine(os.path.join(tmp, "b", "s.db")).findings()[0]["k20"] == "ALPHA TAB")
        d3, rp3 = store(os.path.join(tmp, "c"), opening_units=36, recon=True, bad_file=True)
        rc = B.main(["--readings", d3, "--rules", rp3, "--out", os.path.join(tmp, "c", "s.db"), "--finance-db", fake_finance(os.path.join(tmp, "c")), "--acceptance"])
        check("gate: a closing that failed its witness is refused, and the build with it", rc == 3)
        d4, rp4 = store(os.path.join(tmp, "d"), opening_units=36, recon=True)
        rc = B.main(["--readings", d4, "--rules", rp4, "--out", os.path.join(tmp, "d", "s.db"), "--finance-db", fake_finance(os.path.join(tmp, "d"), n=372), "--acceptance"])
        check("gate: a count baseline that is not 373 rows blocks the build", rc == 3)
        rules = json.load(open(rp4)); rules["opening"]["file_md5_prefix"] = "00000000"; json.dump(rules, open(rp4, "w"))
        rc = B.main(["--readings", d4, "--rules", rp4, "--out", os.path.join(tmp, "d", "s.db"), "--finance-db", fake_finance(os.path.join(tmp, "d")), "--acceptance"])
        check("gate: an opening that is not in the store blocks the build", rc == 3)
        c = sqlite3.connect(out)
        check("spine: every movement carries its source reference", c.execute("SELECT COUNT(*) FROM sp_move WHERE ref='' OR ref IS NULL").fetchone()[0] == 0)
        check("spine: the reconciliation entry is booked, dated and sourced", c.execute("SELECT date, source FROM sp_recon").fetchone() == ("2026-04-05", "test"))
        d5, rp5 = store(os.path.join(tmp, "e"), opening_units=36, recon=True)
        for fn in os.listdir(d5):
            if "sale3" in json.load(open(os.path.join(d5, fn))).get("name", ""):
                os.remove(os.path.join(d5, fn))
        rc = B.main(["--readings", d5, "--rules", rp5, "--out", os.path.join(tmp, "e", "s.db"), "--finance-db", fake_finance(os.path.join(tmp, "e"))])
        check("gate: a missing sale day before the closing means NO closing is checkable, and that blocks even without --acceptance", rc == 3)
    finally:
        B.main = real_main
        shutil.rmtree(tmp, ignore_errors=True)


# ======================================================================= S470: the read door's methods for the order engine
def test_s470():
    tmp = tempfile.mkdtemp()
    try:
        p = os.path.join(tmp, "s470.db")
        c = sqlite3.connect(p)
        c.executescript(B.SCHEMA)
        c.executemany("INSERT INTO sp_item VALUES (?,?,?,?,?,?)", [
            ("ALPHA TAB", "ALPHA TAB", "1*10", "LOOSE", "2026-04-01", "2026-04-10"),
            ("GAMMA BELT UNISON XX", "GAMMA BELT UNISON XXL", "1*1", "WHOLE", "2026-04-01", "2026-04-10"),
            ("GAMMA BELT UNISON XX", "GAMMA BELT UNISON XXXL", "1*1", "WHOLE", "2026-04-01", "2026-04-10"),
            ("OLD SYP", "OLD SYP", "1*1", "LOOSE", "2026-04-01", "2026-04-10"),
            ("GONE CAP", "GONE CAP", "1*10", "LOOSE", "2026-04-01", "2026-04-05")])
        c.executemany("INSERT INTO sp_sale_bill VALUES (?,?,?,?,?,?,?,?,?,?)", [
            ("2026-04-02", "A000001", 0, 0, 0, 0, 0, 0, 0, "t"), ("2026-04-02", "A000002", 0, 0, 0, 0, 0, 0, 0, "t"),
            ("2026-04-04", "CN000001", 0, 0, 0, 0, 0, 0, 1, "t"), ("2026-02-01", "A000000", 0, 0, 0, 0, 0, 0, 0, "t")])
        c.executemany("INSERT INTO sp_sale_line VALUES (?,?,?,?,?,?,?,?,?,?,?)", [
            ("2026-04-02", "A000001", 1, "ALPHA TAB", "ALPHA TAB", "1*10", "1:0", 10.0, 1000, "", ""),
            ("2026-04-02", "A000002", 1, "ALPHA TAB", "ALPHA TAB", "1*10", "0:5", 5.0, 1000, "", ""),
            ("2026-04-04", "CN000001", 1, "ALPHA TAB", "ALPHA TAB", "1*10", "0:3", 3.0, 1000, "", ""),
            ("2026-02-01", "A000000", 1, "OLD SYP", "OLD SYP", "1*1", "1", 1.0, 1000, "", "")])
        c.executemany("INSERT INTO sp_move VALUES (?,?,?,?,?)", [
            ("ALPHA TAB", "2026-03-31", "OPENING", 40.0, "t"), ("ALPHA TAB", "2026-04-02", "SALE", -15.0, "A000001"),
            ("ALPHA TAB", "2026-04-04", "SALE_RETURN", 3.0, "CN000001")])
        c.executemany("INSERT INTO sp_purchase_bill VALUES (?,?,?,?,?,?,?)", [
            ("SUPPLIER ONE BAREILLY", "SUPPLIER", "11", "2026-04-03", 5000, "PURCHASE", "t"),
            ("SUPPLIER ONE BAREILLY", "SUPPLIER", "12", "2026-04-06", -1000, "RETURN", "t")])
        c.executemany("INSERT INTO sp_purchase_line VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [
            ("SUPPLIER", "11", "2026-04-03", 1, "ALPHA TAB", "ALPHA TAB", "1*10", 5.0, 1.0, 60.0, 5000, 5250, "PURCHASE", "t"),
            ("SUPPLIER", "12", "2026-04-06", 1, "ALPHA TAB", "ALPHA TAB", "1*10", 1.0, 0.0, 10.0, 1000, 1050, "RETURN", "t")])
        c.executemany("INSERT INTO sp_close VALUES (?,?,?,?)", [
            ("2026-04-05", "ALPHA TAB", 28.0, "t"), ("2026-04-10", "ALPHA TAB", 27.0, "t"), ("2026-04-10", "GAMMA BELT UNISON XX", 5.0, "t"),
            ("2026-04-10", "OLD SYP", 2.0, "t"), ("2026-04-05", "GONE CAP", 4.0, "t")])
        c.commit()
        c.close()
        sp = Spine(p)
        d = sp.sales_daily("ALPHA TAB", "2026-04-01", "2026-04-10")
        check("S470 sales_daily: a credit-note line counts negative; one row per day with a sale",
              [(r["date"], r["units"], r["bills"]) for r in d] == [("2026-04-02", 15.0, 2), ("2026-04-04", -3.0, 1)])
        s = sp.stock_series("ALPHA TAB", "2026-04-01", "2026-04-05")
        check("S470 stock_series: the figure at the end of every day; a day with no movement repeats the day before",
              [r["units"] for r in s] == [40.0, 25.0, 25.0, 28.0, 28.0] and s[2]["date"] == "2026-04-03")
        pl = sp.purchase_lines("ALPHA TAB")
        check("S470 purchase_lines: a RETURN line is kept as RETURN; the supplier's printed name comes from its bill",
              [l["direction"] for l in pl] == ["PURCHASE", "RETURN"] and pl[0]["supplier"] == "SUPPLIER ONE BAREILLY" and pl[0]["qty"] == 5.0
              and len(sp.purchase_lines("ALPHA TAB", supplier="SUPPLIER ONE", date_from="2026-04-04")) == 1
              and sp.purchase_lines("ALPHA TAB", supplier="ANOTHER FIRM") == [])
        f = sp.family("GAMMA BELT UNISON XXL")
        check("S470 family: two rows under one 20-letter key are a family of two", f["n"] == 2 and f["key"] == "GAMMA BELT UNISON XX"
              and [m["name"] for m in f["members"]] == ["GAMMA BELT UNISON XXL", "GAMMA BELT UNISON XXXL"] and sp.family("ALPHA TAB")["n"] == 1)
        check("S470 last_sale: an item with one old sale answers that day; an item never sold answers None",
              sp.last_sale("OLD SYP") == {"date": "2026-02-01"} and sp.last_sale("GAMMA BELT UNISON XXL") is None)
        check("S470 closing: equal to stock().marg_units, and at or before a date", sp.closing("ALPHA TAB")["units"] == sp.stock("ALPHA TAB")["marg_units"] == 27.0
              and sp.closing("ALPHA TAB", "2026-04-07") == {"as_on": "2026-04-05", "units": 28.0} and sp.closing("NEVER LISTED") is None
              and sp.closing("GONE CAP") == {"as_on": "2026-04-05", "units": 4.0})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ======================================================================= S577: every capture by name (sp_close_name)
def test_s577():
    tmp = tempfile.mkdtemp()
    try:
        d, rp = store(tmp, opening_units=36, recon=True)             # 36 + 10 - 25 - 1 = 20 = Marg (as test_builder)
        it = lambda q, name="ALPHA TAB": dict(serial=1, name=name, packing="1*10", qty_raw=q, units=M.qty_units(q, "1*10"), unit="STRI", plain=False)   # noqa: E731
        pad = [dict(serial=2, name="X%d" % i, packing="1*1", qty_raw="-", units=0.0, unit="ITEM", plain=False) for i in range(300)]
        r2 = rec("close2.XLS", "STOCK_CLOSING", dict(as_on="2026-04-05", items=[it("1:0"), it("1:0")] + pad, printed_total=20, lines_total=20), stamp="20260405-233000")
        json.dump(r2, open(os.path.join(d, r2["md5"] + ".json"), "w"))
        rules = json.load(open(rp))
        Bd = B.build(B.load_readings(d), rules, acceptance=True, finance_db=fake_finance(tmp))
        out = os.path.join(tmp, "s577.db")
        B.write(out, Bd, rules, d)
        c = sqlite3.connect(out)
        md5s = [r[0] for r in c.execute("SELECT DISTINCT n.md5 FROM sp_close_name n JOIN sp_export e ON e.md5=n.md5 WHERE e.as_on='2026-04-05'")]
        check("S577 sp_close_name: two captures of one printed day give two md5s", len(md5s) == 2)
        check("S577 sp_close keeps the later capture of the day (the gate's own rule, unchanged)",
              c.execute("SELECT source_md5 FROM sp_close WHERE as_on='2026-04-05' AND k20='ALPHA TAB'").fetchone()[0] == r2["md5"])
        check("S577 a name printed twice in one capture is summed into one row",
              c.execute("SELECT COUNT(*), SUM(units) FROM sp_close_name WHERE md5=? AND name='ALPHA TAB'", (r2["md5"],)).fetchone() == (1, 20.0))
        check("S577 the earlier capture of the day keeps its own figure by name",
              c.execute("SELECT units FROM sp_close_name WHERE md5<>? AND name='ALPHA TAB' AND md5 IN (%s)" % ",".join("?" * len(md5s)), [r2["md5"]] + md5s).fetchone()[0] == 20.0)
        check("S577 the gate is unchanged by the new table", Bd["G"].passed)
        c.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_s644():
    """S644 (B.0a): the pure arithmetic of the levels model, made to fail on purpose; and the rehearsal's B.8 rules."""
    import datetime as dt
    sys.path.insert(0, os.path.dirname(HERE))
    import order_rules as OR                                 # noqa: E402  (the venv has flask; the service's python too)
    import order_rehearsal as RH                             # noqa: E402
    end = dt.date(2026, 10, 20)
    flat = {end - dt.timedelta(days=n): 2.0 for n in range(28)}                       # 2 a day for 28 days
    r, rl, rs, sl, ss, pk = OR.model_rate(flat, end, 28, 7, 3, 200)
    check("S644 rate: a flat 2 a day reads 2.0 long and short", abs(rl - 2.0) < 1e-9 and abs(rs - 2.0) < 1e-9 and abs(r - 2.0) < 1e-9 and sl == 28 and ss == 7)
    spike = dict(flat)
    for n in range(7):
        spike[end - dt.timedelta(days=n)] = 10.0                                      # 5x last week on 7 selling days
    r, rl, rs, _, ss, _ = OR.model_rate(spike, end, 28, 7, 3, 200)
    check("S644 rate: 5x last week is bounded at 2x the long rate", abs(rs - 10.0) < 1e-9 and abs(r - 2 * rl) < 1e-9 and r < rs)
    one = {end - dt.timedelta(days=3): 6.0}
    r, rl, rs, _, ss, _ = OR.model_rate(one, end, 28, 7, 3, 200)
    check("S644 rate: one sale in the week keeps the long rate", ss == 1 and abs(r - rl) < 1e-9)
    check("S644 rate: a day after the window end is not counted", OR.model_rate({end + dt.timedelta(days=1): 99.0}, end, 28, 7, 3, 200)[0] == 0.0)
    bd, on = OR.model_big_day(spike, end, 28)
    check("S644 big day: the largest day and its date", bd == 10.0 and on == end)
    check("S644 big day: 0 days = off", OR.model_big_day(spike, end, 0) == (0.0, None))
    check("S644 big day: 90 days reaches past 28", OR.model_big_day({end - dt.timedelta(days=60): 50.0}, end, 90)[0] == 50.0 and OR.model_big_day({end - dt.timedelta(days=60): 50.0}, end, 28)[0] == 0.0)
    pl = [(end - dt.timedelta(days=10), 100.0), (end - dt.timedelta(days=40), 100.0), (end - dt.timedelta(days=70), 50.0), (end - dt.timedelta(days=400), 1000.0)]
    check("S644 lot: the median of the window's lots, the old one left out", OR.model_lot(pl, end, 180) == 100.0 and OR.model_lot(pl, end, 20) == 100.0 and OR.model_lot([], end, 180) is None)
    ds = [end - dt.timedelta(days=n) for n in (1, 4, 7, 10, 13, 16)]
    iv, med, nb = OR.model_interval(ds, end, 3, 7, 2, 30)
    check("S644 interval: six bill days 3 apart -> 3", iv == 3 and med == 3 and nb == 6)
    check("S644 interval: two bill days -> the default", OR.model_interval(ds[:2], end, 3, 7, 2, 30)[0] == 7)
    check("S644 interval: clamped both ways", OR.model_interval([end - dt.timedelta(days=n) for n in (0, 1, 2, 3)], end, 3, 7, 2, 30)[0] == 2
          and OR.model_interval([end - dt.timedelta(days=n) for n in (0, 40, 80)], end, 3, 7, 2, 30)[0] == 30)
    check("S644 interval: a day after as_of is not a bill day", OR.model_interval(ds + [end + dt.timedelta(days=5)], end, 3, 7, 2, 30)[2] == 6)
    check("S644 cap: by the interval", OR.model_cap_days(3, 14, 21, 45) == 14 and OR.model_cap_days(10, 14, 21, 45) == 21 and OR.model_cap_days(20, 14, 21, 45) == 45)
    check("S644 level: never below the big day", OR.model_level(2.0, 10, 30.0) == 30.0 and OR.model_level(2.0, 10, 5.0) == 20.0)
    q, notes = OR.model_qty(140.0, 100.0, 10.0, 2.0, 200, False)
    check("S644 qty: need 140 with a lot of 100 -> 200", q == 200.0 and not notes)
    q, notes = OR.model_qty(140.0, 100.0, 10.0, 2.0, 60, False)
    check("S644 qty: the cap stops the second lot", q == 100.0 and "cut to the cover cap" in notes)
    q, notes = OR.model_qty(5.0, 100.0, 0.0, 1.0, 30, False)
    check("S644 qty: one lot above the cap is still one lot, and says so", q == 100.0 and "one lot is more than the cover cap" in notes)
    check("S644 qty: a new item is one lot", OR.model_qty(900.0, 100.0, 0.0, 2.0, 200, True)[0] == 100.0)
    check("S644 interim: fires only when the stock will not last to the next review + lead + margin",
          OR.model_interim_due(10.0, 2.0, 5, 1, 1) is True and OR.model_interim_due(14.0, 2.0, 5, 1, 1) is False and OR.model_interim_due(0.0, 0.0, 5, 1, 1) is False)
    rec = dict(lines=[dict(key="A", order_units=10, value_p=100, pack_size=10, model="levels"),
                      dict(key="B", order_units=20, value_p=200, pack_size=10, model="levels", added=True),
                      dict(key="C", order_units=30, value_p=300, pack_size=10, model="fixed", qty_engine=5),
                      dict(key="D", order_units=40, value_p=400, pack_size=10, model="levels", held=True)])
    P = RH.proposed(rec)
    check("S644 B.8: an added line is not scored, a held one is, qty_engine is the units scored", set(P) == {"A", "C", "D"} and P["C"]["units"] == 50 and P["D"]["units"] == 40)
    check("S644 B.8: per model", set(RH.proposed(rec, "levels")) == {"A", "D"} and set(RH.proposed(rec, "fixed")) == {"C"})


# ======================================================================= S1796: a report of one day, and a build that stops
def test_s1796():
    def one_day(rows):
        return [[re.sub(r"FROM (\S+) TO \S+$", r"AS ON \1", str(r[0]))] + list(r[1:]) if "STATEMENT FROM" in str(r[0]) else r for r in rows]

    pb = [("01-01-2027", "0160.0", "DRUG DEAL BAREILLY", 500.0)]
    pl = [("DRUG DEAL BAREILLY", [("160.0", "ALPHA TAB", "1*10", 10, 50.0)])]
    for rd, rows, by in ((M.read_purchase_billwise, pbill(pb, "01-01-2027", "01-01-2027"), None),
                         (M.read_purchase_lines, plines(pl, "01-01-2027", "01-01-2027"), "SUPPLIER")):
        a, b = rd(one_day(rows)), rd(rows)
        check("S1796: 'AS ON d' is the one day d (%s)" % a.family, a.ok and (a.data["date_from"], a.data["date_to"]) == ("2027-01-01", "2027-01-01"))
        check("S1796: 'AS ON d' and 'FROM d TO d' read the same (%s)" % a.family, a.family == b.family and a.data == b.data and a.data.get("grouping") == by)
    bad = plines(pl); bad[3] = ["SUPPLIER/ITEM WISE PURCHASE STATEMENT OF JANUARY"]
    check("S1796: a title with no period is refused", not M.read_purchase_lines(bad).ok)

    tmp = tempfile.mkdtemp()
    try:
        d, rp = store(tmp, opening_units=36)
        out, db = os.path.join(tmp, "s.db"), fake_finance(tmp)
        args = ["--readings", d, "--rules", rp, "--out", out, "--finance-db", db]
        noper = rec("noperiod.XLS", "PURCHASE_BILLITEMWISE", dict(grouping=None, date_from="", date_to="", lines=[]), ok=False, stamp="20260601-000000")
        with open(os.path.join(d, noper["md5"] + ".json"), "w") as fh:
            json.dump(noper, fh)
        check("S1796: a report with no period is set aside and the build goes on", B.main(args) == 0 and B.read_state(out)["passed"])
        c = sqlite3.connect(out)
        check("S1796: and the gate names it", c.execute("SELECT COUNT(*) FROM sp_gate WHERE detail LIKE '%no period in its title%noperiod.XLS%'").fetchone()[0] == 1)
        c.close()
        was, real = open(out, "rb").read(), B.build

        def stops(*a, **k):
            raise ValueError("made to stop")
        B.build = stops
        try:
            B.main(args)
            raised = False
        except ValueError:
            raised = True
        finally:
            B.build = real
        st = B.read_state(out)
        check("S1796: a build that stops on an error says so in the state file and leaves the last good spine",
              raised and not st["passed"] and st["last_failure_iso"] > "" and st["last_success_iso"] > "" and "made to stop" in st["status"] and open(out, "rb").read() == was)
        good = rec("good.XLS", "PURCHASE_BILLWISE", dict(date_from="2026-04-01", date_to="2026-04-01", bills=[]))
        own = dict(noper, md5="0" * 32, reader=M.READER_VERSION)
        for r in (good, own):
            with open(os.path.join(d, r["md5"] + ".json"), "w") as fh:
                json.dump(r, fh)
        check("S1796: only a refused reading of an older reader is read again", E.refused_by_an_older_reader(d) == {noper["md5"]})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    test_readers()
    test_evidence()
    test_builder()
    test_s470()
    test_s577()
    test_s644()
    test_s1796()
    print("SELFTEST OK  %d checks" % N)
