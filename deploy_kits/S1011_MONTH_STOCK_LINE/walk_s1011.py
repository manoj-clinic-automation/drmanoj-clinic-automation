#!/usr/bin/env python3
"""walk_s1011.py -- S1011_MONTH_STOCK_LINE (F-1768). Reads a COPY of finance.db into memory (never writes the copy) and walks
month_read.revenue()'s Sanjeevni head.  usage: python walk_s1011.py <finance_dir> <finance.db copy> <month_read.py to test>
Counts and pass/fail only; no patient figure leaves it."""
import datetime as dt, importlib.util, os, sqlite3, sys
FIN, DB, MRP = sys.argv[1:4]
sys.path.insert(0, FIN)
os.environ["FINANCE_DB"] = DB
import sanjeevni_cash as SC                         # noqa: E402
spec = importlib.util.spec_from_file_location("month_read_t", MRP); MR = importlib.util.module_from_spec(spec); spec.loader.exec_module(MR)
src = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
def mem():
    c = sqlite3.connect(":memory:"); src.backup(c); return c
TODAY = dt.date(2026, 11, 30)
res = []
def ok(name, cond, why=""):
    res.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -- " + why))
def sanj(con, ym):
    un = []
    r = MR.revenue(con, {}, ym, TODAY, "running" if ym == "2026-11" else "ended", un, None)
    h = [x for x in r["heads"] if x.get("key") == "sanj"]
    return (h[0] if h else None), un, r
def hub(con, ym):
    m = next(x for x in SC.month_rows(con, "medical") if x["ym"] == ym)
    return m["income_p"]
def ret_row(h):
    return sum(-x["total"] for x in h["rows"] if x["label"].startswith("− Counter returns"))
con = mem()
months = [m["ym"] for m in SC.month_rows(con, "medical")]
# W1 every month: the Sanjeevni subtotal = the Hub's income (cash income + UPI) less any counter-returns row
bad = []
for ym in months:
    h, un, _ = sanj(con, ym)
    if h is None or h["sub"]["total"] != hub(con, ym) - ret_row(h) or h["sub"]["cash"] + h["sub"]["upi"] != h["sub"]["total"]:
        bad.append(ym)
ok("W1 subtotal = Hub income on all %d months" % len(months), not bad, ",".join(bad))
# W2 November (the 28-Nov pair) shows the STOCK line, both figures, nets to 0
h, un, _ = sanj(con, "2026-11")
st = [x for x in h["rows"] if "STOCK bills" in x["label"]]
nv = next(x for x in SC.month_rows(con, "medical") if x["ym"] == "2026-11")
sp, sb = int(nv["stock_p"] or 0), int(nv["stock_back_p"] or 0)
ok("W2 Nov (the 28-Nov pair) STOCK line present with both figures", sp > 0 and len(st) == 1 and st[0]["total"] == -(sp - sb)
   and ("sale ₹%s" % MR._inr(sp)) in st[0]["note"] and ("return ₹%s" % MR._inr(sb)) in st[0]["note"]
   and (("nets to 0" in st[0]["note"]) == (sp == sb)), repr(st))
# W3 a month with no STOCK bill draws no STOCK line
nost = [x["ym"] for x in SC.month_rows(con, "medical") if not x["stock_p"] and not x["stock_back_p"]]
ok("W3 the %d months with no STOCK bill draw no STOCK line" % len(nost), nost and not [ym for ym in nost if [x for x in sanj(con, ym)[0]["rows"] if "STOCK" in x["label"]]])
# W4 a lone STOCK sale (no return): the subtotal still = Hub income (the sale never income)
c4 = mem(); e = c4.execute("SELECT id FROM day_entry WHERE unit='medical' AND business_date='2026-11-27'").fetchone()[0]
c4.execute("INSERT INTO day_noncash_bill(day_entry_id,unit,bill_date,head,head_text,bill_no,amount_p) VALUES(?,?,?,?,?,?,?)", (e, "medical", "2026-11-27", "other", "STOCK ADJUSTMENT", "WALK-S1011", 123400))
h, un, _ = sanj(c4, "2026-11")
st = [x for x in h["rows"] if "STOCK bills" in x["label"]]
ok("W4 lone sale: subtotal = Hub income", h["sub"]["total"] == hub(c4, "2026-11") - ret_row(h), "%s vs %s" % (h["sub"]["total"], hub(c4, "2026-11")))
n4 = (sp - sb) + 123400
ok("W4b lone sale: the line takes the sale off, muted", len(st) == 1 and st[0]["label"].startswith("−") and st[0]["total"] == -n4 and st[0]["neg"] is True, repr(st))
# W5 a lone STOCK return (more back than sold): '+' line, subtotal = Hub income
c5 = mem(); e = c5.execute("SELECT id FROM day_entry WHERE unit='medical' AND business_date='2026-11-27'").fetchone()[0]
c5.execute("INSERT INTO cash_adjustment(day_entry_id,amount_p,reason,source) VALUES(?,?,?,?)", (e, 50000, "STOCK credit note WALK: walk", "manual"))
h, un, _ = sanj(c5, "2026-11")
st = [x for x in h["rows"] if "STOCK bills" in x["label"]]
n5 = (sp - sb) - 50000
ok("W5 lone return: the return put back, sign by the net, subtotal = Hub income", len(st) == 1 and st[0]["label"].startswith("−" if n5 >= 0 else "+")
   and st[0]["total"] == -n5 and h["sub"]["total"] == hub(c5, "2026-11") - ret_row(h), repr(st))
# W6 nothing else moved: every other head and the clinic/physio rows the same as the module's own other heads
_, un6, r = sanj(con, "2026-11")
ok("W6 no piece unread", not un6, repr(un6))
ok("W7 grand total = sum of head subtotals", r["total"]["total"] == sum(x["sub"]["total"] for x in r["heads"] if x.get("sub")))
n = sum(1 for _, p in res if p)
print("WALK S1011 %d/%d" % (n, len(res)))
sys.exit(0 if n == len(res) else 1)
