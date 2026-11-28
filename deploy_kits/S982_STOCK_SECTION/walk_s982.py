#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s982.py -- S982_STOCK_SECTION: the walk.  python3 walk_s982.py FINDIR SRC_DB
FINDIR holds the files judged (stock_adj.py and the eleven it touches, with their neighbours).  SRC_DB is a COPY of the live database
(the real schema; never written -- the walk works on its own copy in a temp folder and adds MADE-UP days in 2099 only: no real bill,
patient or day is read into an answer).  On the FROM files (no stock_adj.py) the checks go red at A1.  Last line: WALK passed/total."""
import importlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile

FIN = os.path.abspath(sys.argv[1])
SRC = os.path.abspath(sys.argv[2])
_ME = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [FIN] + [p for p in sys.path if os.path.abspath(p or ".") not in (_ME, FIN)]   # the files judged, never the kit's copies
TMP = tempfile.mkdtemp(prefix="walk_s982_")
DB = os.path.join(TMP, "w.db")
os.environ["FINANCE_DB"] = DB
os.environ["ORDER_PUSH_STUB"] = os.path.join(TMP, "push.jsonl")
P, F = [], []
X = 30000                                  # one STOCK bill, Rs 300
MARK = "STOCK ADJUSTMENT"
WHY = "a STOCK bill -- the batch swap, not a customer's return"
LABEL = "Stock adjustment (STOCK bill, the batch swap)"


def check(name, cond, detail=""):
    (P if cond else F).append(name)
    print(("PASS  " if cond else "FAIL  ") + name + (("  -- " + str(detail)[:240]) if (detail and not cond) else ""))


def safe(name, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as ex:                                    # noqa: BLE001
        check(name + " (ran)", False, "%s: %s" % (type(ex).__name__, ex))
        return None


s = sqlite3.connect("file:%s?mode=ro" % SRC, uri=True)
d = sqlite3.connect(DB)
s.backup(d)
s.close()
d.close()
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row


def day(iso, cash_p, upi_p=0):
    con.execute("INSERT INTO day_entry (unit, business_date, status, source, entered_by, entered_at) "
                "VALUES ('medical', ?, 'submitted', 'app', 'walk', ?)", (iso, iso + "T09:00:00"))
    eid = con.execute("SELECT id FROM day_entry WHERE unit='medical' AND business_date=?", (iso,)).fetchone()[0]
    con.execute("INSERT INTO day_line (day_entry_id, service, mode, amount_p) VALUES (?, 'pharmacy_sale', 'cash', ?)", (eid, cash_p))
    if upi_p:
        con.execute("INSERT INTO day_line (day_entry_id, service, mode, amount_p) VALUES (?, 'pharmacy_sale', 'upi', ?)", (eid, upi_p))
    return eid


def parked(eid, iso, bill, name, amount_p):
    raw = dict(bill_no=bill, bill_date=iso, patient_name=name, description=name, clinic_id="", phone_last4="",
               amount="%.2f" % (amount_p / 100.0), mode="cash", gross="", disc="")
    con.execute("INSERT INTO sale_item_review (day_entry_id, raw_text, guess_name, amount_p, confidence, status, reason) "
                "VALUES (?,?,?,?,0.5,'open','walk')", (eid, json.dumps(raw), None, amount_p))


BASE = 200000
for ym in ("2099-01", "2099-02"):                      # January carries the STOCK bills, February is its twin without them
    stock = ym == "2099-01"
    e5 = day(ym + "-05", BASE)                         # the pair: +X -X in Marg's net, so the autofile's cash is the base
    e6 = day(ym + "-06", BASE + (X if stock else 0))   # a lone STOCK sale: Marg's net (and so the autofile's cash) carries +X
    e8 = day(ym + "-08", BASE)
    for eid, iso in ((e5, ym + "-05"), (e6, ym + "-06"), (e8, ym + "-08")):
        parked(eid, iso, "A9%s%s1" % (ym[-1], iso[-1]), "STOCKIST RAM", 5000)     # a customer whose name holds the word
        parked(eid, iso, "A9%s%s2" % (ym[-1], iso[-1]), "HOME MEDICINE", 7000)    # home medicine, as before
    if stock:
        parked(e5, ym + "-05", "A999901", "STOCK", X)
        parked(e5, ym + "-05", "CN99901", "Stock", -X)
        parked(e6, ym + "-06", "A999905", " stock. ", X)
con.commit()

# ------------------------------------------------------------------ A: the name, the books
sa = safe("A1 stock_adj.py present", importlib.import_module, "stock_adj")
check("A1 stock_adj.py present", sa is not None)
if sa is not None:
    check("A1b the name rule (selftest)", safe("A1b", sa.selftest) == 13)
dr = importlib.import_module("day_resync")
hw, pw = dr.words(con, "noncash.home_words", dr.HOME_DEFAULT), dr.words(con, "noncash.proc_words", dr.PROC_DEFAULT)
for ym in ("2099-01", "2099-02"):
    for dd in ("05", "06", "08"):
        e = con.execute("SELECT id, business_date, status FROM day_entry WHERE unit='medical' AND business_date=?", (ym + "-" + dd,)).fetchone()
        safe("A2 day_resync", dr.noncash_day, con, e, hw, pw, True)


def nc(bill):
    r = con.execute("SELECT head, head_text, amount_p FROM day_noncash_bill WHERE unit='medical' AND bill_no=?", (bill,)).fetchone()
    return tuple(r) if r else None


check("A2 the STOCK sale is ONE row, head other, marked", nc("A999901") == ("other", MARK, X), nc("A999901"))
check("A2b a lone STOCK sale (' stock. ') the same", nc("A999905") == ("other", MARK, X), nc("A999905"))
adj = con.execute("SELECT amount_p, reason FROM cash_adjustment WHERE reason LIKE '%CN99901:%'").fetchall()
check("A3 the STOCK return is ONE +X adjustment, 'STOCK credit note'", len(adj) == 1 and adj[0][0] == X and adj[0][1].startswith("STOCK credit note CN99901:"),
      [tuple(a) for a in adj])
check("A4 'STOCKIST RAM' is a customer: no row", nc("A9151") is None, nc("A9151"))
check("A4b home medicine as before", nc("A9152") == ("home_medicine", None, 7000), nc("A9152"))
before = con.execute("SELECT (SELECT COUNT(*) FROM day_noncash_bill), (SELECT COUNT(*) FROM cash_adjustment)").fetchone()
e = con.execute("SELECT id, business_date, status FROM day_entry WHERE unit='medical' AND business_date='2099-01-05'").fetchone()
v = safe("A5", dr.noncash_day, con, e, hw, pw, True)
after = con.execute("SELECT (SELECT COUNT(*) FROM day_noncash_bill), (SELECT COUNT(*) FROM cash_adjustment)").fetchone()
check("A5 a second run adds nothing", tuple(before) == tuple(after) and v and v[0] == "PRESENT", (tuple(before), tuple(after), v))
vc = con.execute("SELECT noncash_p, adjust_p FROM v_day_cash WHERE unit='medical' AND business_date='2099-01-05'").fetchone()
check("A6 the books: without-cash X + home, +X back", tuple(vc) == (X + 7000, X), tuple(vc))
check("A7 the setting is seeded with the others", any(k == "noncash.stock_names" for k, *_ in dr.WORD_SETTINGS), dr.WORD_SETTINGS)
con.commit()

# ------------------------------------------------------------------ B: Darpan's day and month (darpan_kal)
dk = importlib.import_module("darpan_kal")
c5, c6, c8 = (safe("B", dk.compute_day, con, "2099-01-" + x) for x in ("05", "06", "08"))
t5, t6, t8 = (safe("B", dk.compute_day, con, "2099-02-" + x) for x in ("05", "06", "08"))
if c5 and t5:
    check("B1 the pair's own line: sale X, return X, net 0", (c5.get("stock_p"), c5.get("stock_back_p"), c5.get("stock_net_p")) == (X, X, 0),
          (c5.get("stock_p"), c5.get("stock_back_p"), c5.get("stock_net_p")))
    check("B1b the +/- line keeps home / procedure only", c5.get("adjust_p") == 0 and c5.get("home_p") == 7000, (c5.get("adjust_p"), c5.get("home_p")))
    check("B2 the pair never moves Darpan's expected cash", c5["expected_p"] == t5["expected_p"], (c5["expected_p"], t5["expected_p"]))
if c6 and t6:
    check("B3 a lone STOCK sale never in the cash he hands over", c6["expected_p"] == t6["expected_p"], (c6["expected_p"], t6["expected_p"]))
    check("B3b its line: net X", c6.get("stock_net_p") == X, c6.get("stock_net_p"))
if c8 and t8:
    check("B4 a day with no STOCK bill: the same as its twin", c8["expected_p"] == t8["expected_p"] and c8.get("stock_p") == 0, (c8["expected_p"], t8["expected_p"]))
mr = {m["ym"]: m for m in (safe("B5", dk._month_rows, con) if hasattr(dk, "_month_rows") else [])} if False else {}
try:
    import inspect
    fnm = [n for n, f in inspect.getmembers(dk, inspect.isfunction) if "home_p=0, proc_p=0, other_p=0" in inspect.getsource(f)]
    mr = {m["ym"]: m for m in getattr(dk, fnm[0])(con)} if fnm else {}
except Exception as ex:                                          # noqa: BLE001
    check("B5 the month list (ran)", False, ex)
if mr:
    j, f = mr.get("2099-01"), mr.get("2099-02")
    check("B5 the month list: stock adj. = its net X, other and +/- as the twin", j and j.get("stock_p") == X and j.get("other_p") == f.get("other_p")
          and j.get("adjust_p") == f.get("adjust_p"), j and (j.get("stock_p"), j.get("other_p"), f.get("other_p"), j.get("adjust_p"), f.get("adjust_p")))
    check("B6 the month's net cash = its twin's", j and j["net_cash_p"] == f["net_cash_p"], j and (j["net_cash_p"], f["net_cash_p"]))
else:
    check("B5 the month list found", False)
ds = safe("B7", dk._month_days_s359, con, "2099-01")
if ds:
    x6 = [x for x in ds if x["date"] == "2099-01-06"]
    check("B7 the day list: its own stock column, other 0", x6 and x6[0].get("stock_p") == X and x6[0].get("other_p") == 0, x6)
    x5 = [x for x in ds if x["date"] == "2099-01-05"]
    check("B8 the day list, the pair: stock 0, +/- 0 (the return is not 'home / procedure')", x5 and x5[0].get("stock_p") == 0 and x5[0].get("adjust_p") == 0, x5)

# ------------------------------------------------------------------ C: the owner's month table
sc = importlib.import_module("sanjeevni_cash")
rows = {m["ym"]: m for m in (safe("C1", sc.month_rows, con, "medical") or [])}
j, f = rows.get("2099-01") or {}, rows.get("2099-02") or {}
check("C1 month: stock 2X, its returns X, other as its twin", (j.get("stock_p"), j.get("stock_back_p"), j.get("other_p")) == (2 * X, X, f.get("other_p")),
      (j.get("stock_p"), j.get("stock_back_p"), j.get("other_p"), f.get("other_p")))
check("C2 cash income = its twin's (never a STOCK rupee)", j.get("cash_income_p") == f.get("cash_income_p") and j.get("income_p") == f.get("income_p"),
      (j.get("cash_income_p"), f.get("cash_income_p")))
sap = importlib.import_module("sanjeevni_approvals")
mv = {m["ym"]: m for m in ((safe("C3", sap.month_view, con) or {}).get("months") or [])}
mj = mv.get("2099-01") or {}
check("C3 the Hub's month: stock adjustment Rs 600, its returns Rs 300", (mj.get("stock_p"), mj.get("stock"), mj.get("stock_back")) == (2 * X, sap.rs(2 * X), sap.rs(X)),
      (mj.get("stock_p"), mj.get("stock"), mj.get("stock_back")))
html = open(os.path.join(FIN, "finance_ui", "finance_approvals.html") if os.path.exists(os.path.join(FIN, "finance_ui", "finance_approvals.html"))
            else os.path.join(FIN, "finance_approvals.html"), encoding="utf-8").read()
check("C4 the Hub page draws it", "(m.stock_p?' · stock adjustment ₹'+esc(m.stock)" in html)
mh = open(os.path.join(FIN, "darpan_month.html"), encoding="utf-8").read()
check("C5 the month page: a Stock adj. column, header + row + total", mh.count("stock_p") >= 3 and "− Stock adj." in mh)

# ------------------------------------------------------------------ D: returns
rk = importlib.import_module("returns_kinds")
k = safe("D1", rk.classify, con, "medical", "2099-01-05", "CN99901")
check("D1 a STOCK return: not a customer's", k == ("noncash", WHY), k)
parked(con.execute("SELECT id FROM day_entry WHERE business_date='2099-01-08'").fetchone()[0], "2099-01-08", "CN99902", "STOCKIST RAM", -5000)
k2 = safe("D2", rk.classify, con, "medical", "2099-01-08", "CN99902")
check("D2 'STOCKIST RAM' returning goods stays a counter return", k2 and k2[0] == "counter", k2)
notes = [dict(date="2099-01-05", bill="CN99901", amount_p=X, verdict="ok", name=None), dict(date="2099-01-08", bill="CN99902", amount_p=5000, verdict="ok", name=None)]
sm = safe("D3", rk.enrich, con, "medical", "2099-01", notes, False, False)
if sm:
    check("D3 the STOCK return out of the counter returns, in its own count", sm.get("stock") == dict(n=1, p=X) and sm["counter"]["n"] == 1 and sm["counter"]["p"] == 5000,
          (sm.get("stock"), sm.get("counter")))
    check("D3b never asks his OK", notes[0].get("pending_ok") is False and notes[0].get("stock") is True, notes[0])
    try:
        shp = rk._s760_shape(con, rk.settings(con), notes[0], None, 30, False)
        check("D4 the Hub's returns card: its own 'stock' group, never 'can't be checked'", shp.get("kind") == "stock" and shp.get("status") == "ok", shp.get("kind"))
    except Exception as ex:                                          # noqa: BLE001
        check("D4 the Hub's returns card (ran)", False, ex)

# ------------------------------------------------------------------ E: the bank
bm = importlib.import_module("bank_match")
dropped = safe("E1", getattr(bm, "_s982_drop", None) or (lambda *a: None), con, "medical", "2099-01-05", [dict(bill="A999901", amount_p=X, mode="upi"), dict(bill="A9151", amount_p=5000, mode="upi")])
check("E1 a STOCK bill is never looked for in the bank", dropped == [dict(bill="A9151", amount_p=5000, mode="upi")], dropped)

# ------------------------------------------------------------------ F: the Hub's day
sd = importlib.import_module("sanjeevni_day")
dv = safe("F1", sd.day_view, con, "2099-01-05")
wl = (dv or {}).get("without_cash", {}).get("list", [])
check("F1 the Hub's day: no STOCK row left inside 'Without cash'", not any(x.get("head") == LABEL for x in wl), [(x.get("bill"), x.get("head")) for x in wl])
_cn = [x for x in ((dv or {}).get("returns") or (dv or {}).get("bills") or []) if isinstance(x, dict) and x.get("bill") == "CN99901"]
dv2 = {iso: safe("F2", sd.day_view, con, iso) or {} for iso in ("2099-01-05", "2099-01-06", "2099-02-05", "2099-02-06")}
check("F2 the Hub's 'Cash received' (and so Bhati's sale check) = the twin's, pair and lone sale",
      dv2["2099-01-05"].get("cash_received_p") == dv2["2099-02-05"].get("cash_received_p") and
      dv2["2099-01-06"].get("cash_received_p") == dv2["2099-02-06"].get("cash_received_p"),
      [dv2[k].get("cash_received_p") for k in sorted(dv2)])
check("F3 STOCK is out of 'Without cash' and on its own line", not any(x.get("bill") == "A999901" for x in wl) and
      ((dv or {}).get("stock") or {}).get("net_p") == 0 and len(((dv or {}).get("stock") or {}).get("list") or []) == 2, (dv or {}).get("stock"))
try:
    scm = importlib.import_module("sale_check")
    pl = scm.day_payload(con, "2099-01-06", "bhati") or {}
    check("F4 Bhati's sale check receives the STOCK line (and its Cash mila = the twin's)", (pl.get("stock") or {}).get("net_p") == X and
          pl.get("cash_received_p") == (scm.day_payload(con, "2099-02-06", "bhati") or {}).get("cash_received_p"), (pl.get("stock"), pl.get("cash_received_p")))
except Exception as ex:                                          # noqa: BLE001
    check("F4 Bhati's sale check (ran)", False, "%s: %s" % (type(ex).__name__, ex))
check("F1b home medicine still Home medicine", any(x.get("bill") == "A9152" and x.get("head") == "Home medicine" for x in wl))

# ------------------------------------------------------------------ G: Darpan's card (darpan_app)
try:
    from flask import Flask
    da = importlib.import_module("darpan_app")
    app = Flask("walk_s982")

    def _db():
        c = sqlite3.connect(DB)
        c.row_factory = sqlite3.Row
        return c
    da.init(app, _db, lambda *a, **k: (dict(user="walk", role="checker"), None))
    cl = app.test_client()
    g5 = cl.get("/finance/darpan/api/card?date=2099-01-05").get_json() or {}
    g6 = cl.get("/finance/darpan/api/card?date=2099-01-06").get_json() or {}
    h5 = cl.get("/finance/darpan/api/card?date=2099-02-05").get_json() or {}
    h6 = cl.get("/finance/darpan/api/card?date=2099-02-06").get_json() or {}
    st = (g5.get("categories") or {}).get("stock") or {}
    check("G1 Darpan's card: the STOCK section", (st.get("total_p"), st.get("back_p"), st.get("net_p")) == (X, X, 0), st)
    check("G2 his net cash = the twin's (pair and lone sale)", g5.get("net_cash_p") == h5.get("net_cash_p") and g6.get("net_cash_p") == h6.get("net_cash_p"),
          (g5.get("net_cash_p"), h5.get("net_cash_p"), g6.get("net_cash_p"), h6.get("net_cash_p")))
except Exception as ex:                                          # noqa: BLE001
    check("G1 Darpan's card (ran)", False, "%s: %s" % (type(ex).__name__, ex))

# ------------------------------------------------------------------ H: the batch swap's judge reads the name
bs = importlib.import_module("batch_swap")
bs.ensure(con)
for iso in ("2099-03-05", "2099-03-06", "2099-03-07"):
    day(iso, BASE)
e35 = con.execute("SELECT id FROM day_entry WHERE business_date='2099-03-05'").fetchone()[0]
e36 = con.execute("SELECT id FROM day_entry WHERE business_date='2099-03-06'").fetchone()[0]
parked(e35, "2099-03-05", "A999912", "RAM KUMAR", 1000)        # a customer buying the same 10 on the old batch
parked(e35, "2099-03-05", "A999914", "STK SWAP", 500)           # Darpan's STOCK sale of another item (the day is a STOCK day)
parked(e36, "2099-03-06", "CN99913", "STOCK", -1000)          # a lone STOCK return for the second case


def case(item, old, new):
    con.execute("INSERT INTO expiry_swap_case (k20, item, old_batch, old_key, old_expiry, last_sell, paper_units, pack, new_batch, new_key, "
                "new_units, found_at, answer, answer_n, answer_at, swap_units, state) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?, 'open')",
                (bs.K(item), item, old, bs.bkey(old), "2099-04", "2099-03-31", 10, 1, new, bs.bkey(new), 50, "2099-03-05T08:00:00",
                 "nahi", 0, "2099-03-05T09:00:00", 10))
    return con.execute("SELECT id FROM expiry_swap_case WHERE k20=?", (bs.K(item),)).fetchone()[0]


ca, cb, cc = case("WALKMED ONE 10", "OLD111", "NEW111"), case("WALKMED TWO 10", "OLD222", "NEW222"), case("WALKMED THREE 10", "OLD333", "NEW333")


def line(iso, bill, ret, seq, item, batch):
    con.execute("INSERT INTO mi_sale_line (md5, bill_date, bill_no, is_return, seq, item_name, pack, qty_raw, qty_strips, qty_loose, amount_p, "
                "expiry_ym, batch) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", ("walk", iso, bill, ret, seq, item, "1", "10", 10, 0, 1000, "2099-04", batch))


line("2099-03-05", "A999912", 0, 1, "WALKMED ONE 10", "OLD111")     # the customer's line
con.commit()
r1 = safe("H1", bs.judge, con, {})
c1 = dict(con.execute("SELECT sale_bill, ret_bill, state FROM expiry_swap_case WHERE id=?", (ca,)).fetchone())
check("H1 a customer's line on the old batch is never half of his swap", c1["sale_bill"] is None and c1["state"] == "open", c1)
parked(e35, "2099-03-05", "A999911", "STOCK", 1000)
parked(e35, "2099-03-05", "CN99911", "STOCK", -1000)
line("2099-03-05", "A999911", 0, 1, "WALKMED ONE 10", "OLD111")
line("2099-03-05", "CN99911", 1, 1, "WALKMED ONE 10", "NEW111")
line("2099-03-06", "CN99913", 1, 1, "WALKMED TWO 10", "NEW222")
e37 = con.execute("SELECT id FROM day_entry WHERE business_date='2099-03-07'").fetchone()[0]
parked(e37, "2099-03-07", "A999921", "RAMESH", 1000)          # a pair typed under ANOTHER name, on a day with no STOCK bill
parked(e37, "2099-03-07", "CN99921", "RAMESH", -1000)
line("2099-03-07", "A999921", 0, 1, "WALKMED THREE 10", "OLD333")
line("2099-03-07", "CN99921", 1, 1, "WALKMED THREE 10", "NEW333")
con.commit()
r2 = safe("H2", bs.judge, con, {})
c1 = dict(con.execute("SELECT sale_bill, ret_bill, state FROM expiry_swap_case WHERE id=?", (ca,)).fetchone())
c2 = dict(con.execute("SELECT sale_bill, ret_bill, state FROM expiry_swap_case WHERE id=?", (cb,)).fetchone())
check("H2 his two STOCK bills close it", (c1["sale_bill"], c1["ret_bill"], c1["state"]) == ("A999911", "CN99911", "closed"), c1)
check("H3 a lone return on a bill NAMED STOCK is his half (red, not lost)", (c2["sale_bill"], c2["ret_bill"], c2["state"]) == (None, "CN99913", "open"), c2)
c3 = dict(con.execute("SELECT sale_bill, ret_bill, state FROM expiry_swap_case WHERE id=?", (cc,)).fetchone())
check("H5 a pair under another name on a day with no STOCK bill still closes, as before", (c3["sale_bill"], c3["ret_bill"], c3["state"]) == ("A999921", "CN99921", "closed"), c3)
case("WALKMED TWO 10", "OLD22B", "NEW222")                      # a second case of the same item, the same newer batch
cd2 = con.execute("SELECT id FROM expiry_swap_case WHERE old_key=?", (bs.bkey("OLD22B"),)).fetchone()[0]
con.commit()
r3 = safe("H7", bs.judge, con, {})
c2b = dict(con.execute("SELECT ret_bill FROM expiry_swap_case WHERE id=?", (cb,)).fetchone())
c2c = dict(con.execute("SELECT ret_bill, sale_bill FROM expiry_swap_case WHERE id=?", (cd2,)).fetchone())
check("H7 the lone return held by one case is never taken by another", c2b["ret_bill"] == "CN99913" and c2c["ret_bill"] is None, (c2b, c2c))
check("H6 'stk swap' is a STOCK name (the wider default)", sa is not None and sa.is_stock_name("stk swap", sa.names(con)))
check("H4 the kit marks", getattr(bs, "KIT_S982", "") == "S982_STOCK_SECTION" and getattr(dk, "KIT_S982", "") == "S982_STOCK_SECTION")
con.close()
shutil.rmtree(TMP, ignore_errors=True)
print("WALK %d/%d" % (len(P), len(P) + len(F)))
