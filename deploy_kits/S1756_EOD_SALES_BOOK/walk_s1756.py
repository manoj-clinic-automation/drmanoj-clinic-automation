#!/usr/bin/env python3
"""walk_s1756.py -- S1756_EOD_SALES_BOOK, end to end on made-up books. usage: walk_s1756.py --ming <marg_ingest> --fin <finance> --db <a COPY of
finance.db> --kit <this kit>.  The medical PC's reader makes the sheet, the door takes it into the copy, the evening sheet reads it. The control: the
same walk on the live files goes red. No name, no number is made or printed. Last line RESULT n/n."""
import datetime as dt, importlib.util, os, sqlite3, sys, tempfile, types
A = dict(zip(sys.argv[1::2], sys.argv[2::2])); sys.dont_write_bytecode = True
sys.path = [A["--ming"], A["--fin"]] + [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
DB, TMP = A["--db"], tempfile.mkdtemp(prefix="walk_s1756_")
ok = n = 0
def T(name, f):
    global ok, n
    n += 1
    try: v, why = f(), ""
    except Exception as e: v, why = False, "  [%s: %s]" % (type(e).__name__, str(e)[:110])       # noqa: BLE001
    ok += bool(v); print(("ok    " if v else "FAIL  ") + name + why)
sp = importlib.util.spec_from_file_location("mt1756", os.path.join(A["--kit"], "pc", "marg_txt.py")); MT = importlib.util.module_from_spec(sp); sp.loader.exec_module(MT)
import marg_take as TK
TK._Lock.__init__.__defaults__ = (os.path.join(TMP, "lock"), 5)
RULE = "-" * 130
def book(rows, d1, d2=None, total=None, page=0):
    """rows: [(iso day, bill, party cell, rupees)] -> Marg's own page (one day line a day, the Total)."""
    d2 = d2 or d1; dm = lambda i: "%s-%s-%s" % (i[8:], i[5:7], i[:4])
    H = ["", " " * 31 + "SANJEEVNI MEDICOS", " " * 28 + "CONSOLIDATED SALES BOOK", " " * 28 + "%s - %s" % (dm(d1), dm(d2)), RULE,
         "DATE       BILL NO.    PARTY NAME                                  BILL AMT.     TAXABLE       TAX    TAX FREE    EXEMPT   OTHER", RULE]
    f = lambda a: "%17.2f %12.2f %10.2f %11.2f %11.2f %7.2f" % (a, 0, 0, a, 0, 0)
    L, k = list(H), 0
    for day in sorted({r[0] for r in rows}):
        rs = [r for r in rows if r[0] == day]
        for r in rs:
            L.append("%s %-12s %-35s%s" % (dm(day), r[1], r[2], f(r[3]))); k += 1
            if page and k % page == 0: L += [RULE, "Continued..%d" % (k // page + 1)] + H
        L += [RULE, "%-6d%s%s" % (len(rs), dm(day), " " * 43 + f(sum(r[3] for r in rs))), RULE]
    t = sum(r[3] for r in rows) if total is None else total
    return ("\r\n".join(L + ["", RULE, "Total : %d%s" % (len(rows), " " * 50 + f(t)), RULE, "*** End of Report ***", ""])).encode("latin-1")
def take(raw, stamp): return TK.take(MT.convert(raw)[0], "PC__%s__report_TXT.XLS" % stamp, source="test", db=DB, archive=os.path.join(TMP, "arch"))
con = sqlite3.connect(DB, timeout=60); con.row_factory = sqlite3.Row
import darpan_kal as K
import darpan_eod as E
K._unit = E._unit = "medical"; E._kal = K; E._db = lambda: con; E.ensure_schema(con)
last = con.execute("SELECT MAX(business_date) FROM day_entry WHERE unit='medical'").fetchone()[0]
D = (dt.date.fromisoformat(last) + dt.timedelta(days=9)).isoformat(); P = D.replace("-", "")
pl = E._prev_last(con, D)[0]; B = lambda i: "A%06d" % (pl + i)
W = ("owner", None)
R1 = [(D, B(1), "           NAME ONE", 80.0), (D, B(2), "           NAME TWO 6452", 759.0), (D, B(3), "           PROSIJER NAME THREE", 98.0),
      (D, B(4), "           HOME MEDICINE", 187.0), (D, B(5), "1 STOK     STOCK", 60.0), (D, B(6), "           PRASAD NAME", 1640.0), (D, B(7), "           NAME STOCK 8638", 100.0),
      (D, "CN90001", "           NAME TWO 6452", -59.0), (D, "CN90002", "           PROSIJER NAME", -20.0), (D, "CN90003", "           STOCK", -60.0)]
T("P1 the PC's reader: ten rows, the labels alone, no name", lambda: [r[2] for r in MT.sale_book_rows(book(R1, D))[2:-1]] == ["", "", "PROSIJER", "HOME MEDICINE", "STOCK", "", "", "", "PROSIJER", "STOCK"])
T("P2 a book over two pages reads the same", lambda: MT.sale_book_rows(book(R1, D, page=4)) == MT.sale_book_rows(book(R1, D)))
def refused(raw):
    try: MT.convert(raw)
    except MT.Refused: return True
    return False
T("P3 a wrong Total, a bill twice, a strange line: each refused", lambda: refused(book(R1, D, total=5.0)) and refused(book(R1 + [R1[0]], D)) and refused(book(R1, D).replace(b"NAME TWO 6452", b"\r\nXX", 1)))
def d1():
    r = take(book(R1, D), P + "-204500")
    left = b"".join(open(os.path.join(a, f), "rb").read() for a, _s, fs in os.walk(TMP) for f in fs)
    return (r["status"], r["type"], r["verdict"], r["lines"]) == ("TAKEN", "SALE_BOOK", "VERIFIED", 10) and b"NAME" not in left.replace(b"BILL NO.", b"")
T("D1 the door takes it: SALE_BOOK, VERIFIED, 10 lines; no name anywhere", d1)
T("D2 it files no day: no day_entry, no sale line", lambda: con.execute("SELECT COUNT(*) FROM mi_sale_book").fetchone()[0] >= 1 and not con.execute("SELECT 1 FROM day_entry WHERE unit='medical' AND business_date=?", (D,)).fetchone())
T("E1 the evening sheet: the report is in, 20:45", lambda: (E.export_state(con, D)["came"], E.export_state(con, D)["hhmm"]) == (True, "20:45"))
def e2():
    f = E.evening_figures(con, D, 50000)
    # 2924 billed less 139 returned; home 187, procedure 98; the procedure return moved no cash (+20); STOCK 60 out, 60 back
    return (f["sale_p"], f["home_p"], f["proc_p"], f["adjust_p"], f["stock_p"], f["net_p"], f["cash_p"]) == (278500, 18700, 9800, 2000, 0, 250000, 202000)
T("E2 sale, home, procedure, returns, STOCK and the cash, by hand", e2)
T("E3 the bill numbers: first, last, seven bills, no gap from the day before", lambda: (lambda c: (c["first"], c["last"], c["count"], c["ok"]) == (B(1), B(7), 7, True))(E.day_payload(con, D, W)["check"]))
def e4():
    con.execute("INSERT INTO darpan_eod_upi (unit, business_date, amount_p, typed_by, typed_at) VALUES ('medical',?,50000,'walk',?)", (D, D + "T20:50:00"))
    a, r = E.write_sheet(con, D, dict(user="walk"), W); s = E.final_sheet(con, D); h = E.sheet_html(con, s)
    return a and s["seq"] == 1 and s["cash_p"] == 202000 and h.count("<tr") >= 11 and ">Cash<" not in h and E.day_payload(con, D, W)["sheet_current"]
T("E4 Save writes sheet 1; the A4 view lists the bills", e4)
def e5():
    take(book(R1 + [(D, B(9), "           NAME NEW", 300.0)], D), P + "-211000")
    p = E.day_payload(con, D, W); E.write_sheet(con, D, dict(user="walk"), W)
    return p["export"]["hhmm"] == "21:10" and not p["sheet_current"] and p["check"]["missing"] == [B(8)] and E.final_sheet(con, D)["seq"] == 2 and E.final_sheet(con, D)["cash_p"] == 232000
T("E5 a later book is the final one: sheet 2, and the missing number named", e5)
N = (dt.date.fromisoformat(D) + dt.timedelta(days=1)).isoformat()
def e6():
    a = E.export_state(con, N); take(book(R1[:2], D, D), N.replace("-", "") + "-204100"); b = E.export_state(con, N)
    return not a["came"] and not a.get("wrong_day") and not b["came"] and b["wrong_day"]["day"] == D
T("E6 the next evening, a book with yesterday's date: not in, and it says whose it is", e6)
T("E7 the day after: the last number comes from the evening's book when the morning report has not come", lambda: E._prev_last(con, N)[1] == D)
def f1():
    """Every day of the last 40 with bills: a book made of the day's own bills gives compute_day's figures to the paisa."""
    bad, k = [], 0
    days = [r[0] for r in con.execute("SELECT DISTINCT e.business_date FROM day_entry e JOIN sale_item s ON s.day_entry_id=e.id WHERE e.unit='medical' AND e.business_date<=? ORDER BY 1 DESC LIMIT 40", (last,))]
    from marg_sale_book import ensure
    ensure(con)
    for d in days:
        c = K.compute_day(con, d); e = con.execute("SELECT id FROM day_entry WHERE unit='medical' AND business_date=?", (d,)).fetchone()["id"]
        if c["review_p"] or c["adjust_p"] or c["stock_back_p"]: continue
        lab = {x["bill"].upper(): w for w, xs in (("HOME MEDICINE", c["home_bills"]), ("PROSIJER", c["proc_bills"]), ("STOCK", c["stock_bills"])) for x in xs}
        con.execute("DELETE FROM mi_sale_book_line WHERE md5='walk'")
        con.executemany("INSERT INTO mi_sale_book_line VALUES ('walk',?,?,?,?,?,?)", [(i, d, b["bill"], int(b["cn"]), "" if b["cn"] else lab.get(b["bill"], ""), b["amount_p"]) for i, b in enumerate(E.day_bills(con, e), 1)])
        x = E.book_calc(con, "walk", d); k += 1
        if [x[z] for z in ("net_sale_p", "home_p", "proc_p", "stock_net_p")] != [c[z] for z in ("net_sale_p", "home_p", "proc_p", "stock_net_p")]: bad.append(d)
    con.execute("DELETE FROM mi_sale_book_line WHERE md5='walk'"); print("      %d real days compared, %d differ %s" % (k, len(bad), bad[:4]))
    return k >= 10 and not bad
T("F1 the book's figures = Kal ka hisaab's own, on real days", f1)
T("F2 a past day stands on its bill-wise report as before", lambda: E.export_state(con, last)["came"] == E._detail_state(con, last)["came"] and E.evening_figures(con, last)["sale_p"] == K.compute_day(con, last)["net_sale_p"])
print("RESULT %d/%d" % (ok, n)); sys.exit(0 if ok == n else 1)
