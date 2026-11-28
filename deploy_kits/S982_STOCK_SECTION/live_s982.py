#!/usr/bin/env python3
"""live_s982.py -- S982 on a COPY of the live database: every figure the eleven files make, read with one set of files.
  python3 live_s982.py run FINDIR DBCOPY OUT.json     (FINDIR first on the path; the copy is read; day_resync runs DRY)
  python3 live_s982.py compare A.json B.json          -> LIVE-SHAPE same=True|False n=<figures> [the first differences]
Prints counts and sums only -- never a name, a number or a bill."""
import hashlib
import json
import os
import sqlite3
import sys


def run(fin, db, outp):
    me = os.path.dirname(os.path.abspath(__file__))
    sys.path[:] = [os.path.abspath(fin)] + [p for p in sys.path if os.path.abspath(p or ".") not in (me, os.path.abspath(fin))]
    os.environ["FINANCE_DB"] = db
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    con.row_factory = sqlite3.Row
    out = {}
    days = [r[0] for r in con.execute("SELECT business_date FROM day_entry WHERE unit='medical' ORDER BY business_date DESC LIMIT 45")]
    import darpan_kal as dk
    for d in days:
        c = dk.compute_day(con, d)
        out["kal:" + d] = [c.get(k) for k in ("net_sale_p", "home_p", "proc_p", "online_p", "adjust_p", "owner_p", "expected_p")]
    import inspect
    fn = [n for n, f in inspect.getmembers(dk, inspect.isfunction) if "home_p=0, proc_p=0, other_p=0" in inspect.getsource(f)][0]
    for m in getattr(dk, fn)(con):
        out["kalm:" + m["ym"]] = [m.get(k) for k in ("cash_p", "home_p", "proc_p", "other_p", "adjust_p", "net_cash_p")]
    for ym in sorted({d[:7] for d in days}):
        for x in dk._month_days_s359(con, ym):
            out["kald:" + x["date"]] = [x.get(k) for k in ("home_p", "proc_p", "other_p", "net_cash_p")]
    import sanjeevni_cash as sc
    for m in sc.month_rows(con, "medical"):
        out["cash:" + m["ym"]] = [m.get(k) for k in ("sale_p", "cash_p", "home_p", "proc_p", "other_p", "cash_income_p", "income_p")]
    import sanjeevni_approvals as sap
    for m in sap.month_view(con).get("months", []):
        out["hub:" + m["ym"]] = [m.get(k) for k in ("without_cash", "home", "procedure", "other", "cash_income", "counter_returns_n",
                                                    "counter_returns_p", "counter_returns_pct")]
    import returns_kinds as rk
    for ym in sorted({d[:7] for d in days}):
        s = rk.enrich(con, "medical", ym, rk.month_notes(con, "medical", ym), False, False)
        out["ret:" + ym] = [s["counter"]["n"], s["counter"]["p"], s["noncash"]["n"], s["noncash"]["p"], s["pending_ok"]]
    import sanjeevni_day as sd
    for d in days[:20]:
        v = sd.day_view(con, d)
        w = (v.get("without_cash") or {}).get("list") or []
        out["sday:" + d] = hashlib.md5(json.dumps([(x.get("head"), x.get("note"), x.get("amount")) for x in w]).encode()).hexdigest()[:10]
        out["sdayc:" + d] = v.get("cash_received_p")
        out["sdayb:" + d] = hashlib.md5(json.dumps([(x.get("name"), x.get("amount")) for x in (v.get("bills") or [])], default=str).encode()).hexdigest()[:10]
    import bank_match as bm
    for d in days[:20]:
        b, _i = bm.bills_for(con, "medical", d)
        b2 = getattr(bm, "_s982_drop", lambda c, u, i, x: x)(con, "medical", d, b)
        out["bank:" + d] = [len(b2), sum(x["amount_p"] for x in b2)]
    import day_resync as dr
    hw, pw = dr.words(con, "noncash.home_words", dr.HOME_DEFAULT), dr.words(con, "noncash.proc_words", dr.PROC_DEFAULT)
    for e in con.execute("SELECT id, business_date, status FROM day_entry WHERE unit='medical' ORDER BY business_date DESC LIMIT 45").fetchall():
        bills = dr.label_bills(con, e, hw, pw)
        out["label:" + e["business_date"]] = sorted([[h, a] for _b, _d, h, a, _w in bills])
    try:                                                         # the days that hold a STOCK bill (their figures may move, by design)
        import stock_adj
        out["_stockdays"] = sorted({d for (d, _b) in stock_adj.stock_bills(con, "medical", None, None)})
    except Exception:                                            # noqa: BLE001 -- the old files have no stock_adj
        out["_stockdays"] = []
    json.dump(out, open(outp, "w"), sort_keys=True)
    print("RUN ok=1 figures=%d days=%d" % (len(out), len(days)))


def compare(a, b):
    A, B = json.load(open(a)), json.load(open(b))
    sd = set(A.pop("_stockdays", []) + B.pop("_stockdays", []))
    sm = {d[:7] for d in sd}
    diff = [k for k in sorted(set(A) | set(B)) if A.get(k) != B.get(k)]
    other = [k for k in diff if k.split(":", 1)[1] not in sd and k.split(":", 1)[1] not in sm]
    print("LIVE-SHAPE same=%s n=%d diff=%d stock_days=%d unexplained=%d %s" % (not other, len(A), len(diff), len(sd), len(other), " ".join(other[:6])))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(*sys.argv[2:5])
    else:
        compare(*sys.argv[2:4])
