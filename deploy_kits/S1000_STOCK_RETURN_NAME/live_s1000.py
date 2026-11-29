#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""live_s1000.py -- S1000_STOCK_RETURN_NAME on a COPY of the live database (never the live one).
  python3 live_s1000.py figures FINDIR DBCOPY OUT.json   every pharmacy day of the month (default 2026-11): the Hub's day (cash received,
                                                          returns, the STOCK line), Darpan's expected cash and stored handover, the
                                                          returns check's counter returns, Bhati's sale check; the month tables
  python3 live_s1000.py compare OLD.json NEW.json        -> every changed figure by day; LIVE-SHAPE same=True when only a day with a
                                                          name-field STOCK bill moved
Prints dates, bill counts and rupees only -- never a name, a mobile or a clinic ID."""
import json
import os
import sqlite3
import sys

MONTH = os.environ.get("S1000_MONTH", "2026-11")


def figures(fin, db, outp):
    me = os.path.dirname(os.path.abspath(__file__))
    sys.path[:] = [os.path.abspath(fin)] + [p for p in sys.path if os.path.abspath(p or ".") not in (me, os.path.abspath(fin))]
    os.environ["FINANCE_DB"] = db
    con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    con.row_factory = sqlite3.Row
    days = [r[0] for r in con.execute("SELECT business_date FROM day_entry WHERE unit='medical' AND business_date LIKE ? "
                                      "ORDER BY business_date", (MONTH + "-%",))]
    out = {}
    import sanjeevni_day as sd
    import darpan_kal as dk
    import returns_kinds as rk
    import sale_check as sc
    nts = rk.month_notes(con, "medical", MONTH)
    s = rk.enrich(con, "medical", MONTH, nts, False, False)            # the section's summary; every note enriched in place
    for d in days:
        v = sd.day_view(con, d)
        st = v.get("stock") or {}
        out["hub:" + d] = dict(cash_received_p=v.get("cash_received_p"), returns_n=(v.get("returns") or {}).get("count"),
                               returns=(v.get("returns") or {}).get("total"), stock_sale=st.get("sale"), stock_back=st.get("back"),
                               stock_net_p=st.get("net_p"), stock_bills=len(st.get("list") or []),
                               stock_items=sum(len(x.get("items") or []) for x in (st.get("list") or [])))
        c = dk.compute_day(con, d)
        out["kal:" + d] = dict(expected_p=c.get("expected_p"), stock_p=c.get("stock_p"), stock_back_p=c.get("stock_back_p"),
                               adjust_p=c.get("adjust_p"))
        r = con.execute("SELECT expected_p, diff_p, state FROM darpan_kal_day WHERE unit='medical' AND business_date=?", (d,)).fetchone()
        o = con.execute("SELECT amount_p FROM darpan_kal_owed WHERE unit='medical' AND business_date=? AND status='open'", (d,)).fetchone()
        out["kalrow:" + d] = dict(stored_expected_p=r[0] if r else None, diff_p=r[1] if r else None, state=r[2] if r else None,
                                  owed_open_p=o[0] if o else None)
        cn = [n for n in nts if n.get("date") == d and not n.get("stock") and n.get("kind") == "counter"]
        stk = [n for n in nts if n.get("date") == d and n.get("stock")]
        out["ret:" + d] = dict(counter_n=len(cn), counter_p=sum(int(n.get("amount_p") or 0) for n in cn), stock_n=len(stk))
        try:
            p = sc.day_payload(con, d, "bhati") or {}
            out["sale:" + d] = dict(cash_received_p=p.get("cash_received_p"), stock_net_p=(p.get("stock") or {}).get("net_p"))
        except Exception as ex:                                  # noqa: BLE001
            out["sale:" + d] = "error %s" % type(ex).__name__
    out["retm:" + MONTH] = [s["counter"]["n"], s["counter"]["p"], s["noncash"]["n"], s["noncash"]["p"], s.get("stock", {}).get("n")]
    import sanjeevni_cash as scash
    for m in scash.month_rows(con, "medical"):
        if m["ym"] == MONTH:
            out["cashm:" + MONTH] = [m.get(k) for k in ("sale_p", "cash_p", "other_p", "cash_income_p", "income_p", "stock_p", "stock_back_p")]
    import sanjeevni_approvals as sap
    for m in sap.month_view(con).get("months", []):
        if m["ym"] == MONTH:
            out["hubm:" + MONTH] = [m.get(k) for k in ("cash_income", "counter_returns_n", "counter_returns_p", "stock", "stock_back")]
    for x in dk._month_days_s359(con, MONTH):
        out["kald:" + x["date"]] = [x.get(k) for k in ("net_cash_p", "stock_p", "other_p")]
    try:
        import stock_adj as sa
        if hasattr(sa, "KIT_S1000"):
            out["_loose"] = sorted({d for d in days if sa.stock_bills(con, "medical", d, d, True) != sa.stock_bills(con, "medical", d, d, False)})
    except Exception:                                            # noqa: BLE001
        pass
    json.dump(out, open(outp, "w"), sort_keys=True, default=str)
    print("FIGURES ok=1 days=%d figures=%d" % (len(days), len(out)))


def compare(a, b):
    A, B = json.load(open(a)), json.load(open(b))
    loose = set(A.pop("_loose", []) + B.pop("_loose", []))
    diff = [k for k in sorted(set(A) | set(B)) if A.get(k) != B.get(k)]
    bad = [k for k in diff if k.split(":", 1)[1] not in loose and k.split(":", 1)[1] not in {d[:7] for d in loose}]
    for k in diff:
        print("  CHANGED %-18s old %s" % (k, json.dumps(A.get(k), sort_keys=True)))
        print("  %-26s new %s" % ("", json.dumps(B.get(k), sort_keys=True)))
    print("LIVE-SHAPE same=%s figures=%d changed=%d loose_days=%s unexplained=%d %s" % (
        not bad, len(A), len(diff), ",".join(sorted(loose)) or "-", len(bad), " ".join(bad[:6])))


if __name__ == "__main__":
    if sys.argv[1] == "figures":
        figures(*sys.argv[2:5])
    else:
        compare(*sys.argv[2:4])
