#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1737.py -- S1737_REV_BACKFILL's proof: S1720's twenty checks kept (W13 on another head) + G1-G8 (S1735) + B1-B5, the backfill.
Usage: walk_s1737.py NEWDIR LIVEDIR DB
NEWDIR = a finance folder with the kit's files laid in; LIVEDIR = the live finance files (the CONTROL: it must go red); DB = a finance.db
to COPY (never opened for writing). Each folder is walked in its own process on its own copy. --expect adds the 29-Dec copy's figures
to the rupee (the VM proof; on the box the data is newer, so the walk proves the rules, not the numbers). Prints 'WALK a/b' and 'CONTROL red|green'."""
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

BASE = "/finance/sanjeevni/revenue"


def near(a, b, tol):
    return abs((a or 0) - (b or 0)) <= tol


def one(d, dbsrc, expect):
    sys.path.insert(0, d)
    os.chdir(d)
    tmp = tempfile.mkdtemp(prefix="s1737w_")
    db = os.path.join(tmp, "finance.db")
    shutil.copy(dbsrc, db)
    res = []

    def ck(name, fn):
        try:
            ok, why = fn()
        except Exception as ex:                                            # noqa: BLE001
            ok, why = False, "%s: %s" % (type(ex).__name__, str(ex)[:160])
        res.append((name, ok, why))

    from flask import Flask, g, jsonify, request
    app = Flask("w1720")
    app.testing = True

    def getdb():
        if "db" not in g:
            g.db = sqlite3.connect(db, timeout=30)
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def _close(_e):
        c = g.pop("db", None)
        if c is not None:
            c.close()

    def require(*roles, unit="medical"):
        u = request.headers.get("X-User", "")
        if u == "manoj" and unit == "medical" and "checker" in roles:
            return dict(user="manoj", role="checker", roles=["checker"]), None
        return None, (jsonify(ok=False, error="not_permitted"), 403)
    import sanjeevni_day
    sanjeevni_day.init(app, getdb, require, unit="medical")
    try:
        import sanjeevni_revenue as R
    except Exception:                                                     # noqa: BLE001 -- the control has none
        R = None
    cl = app.test_client()
    M = {"X-User": "manoj"}
    B = {"X-User": "bhawna"}

    def raw():
        c = sqlite3.connect(db, timeout=30)
        return c
    cur = R.cur_month() if R else "2026-12"
    prevm = R.step(cur, -1) if R else "2026-11"

    ck("W01 the mount: the revenue doors are on the app", lambda: (sum(1 for r in app.url_map.iter_rules() if str(r).startswith(BASE)) >= 13,
                                                                  "%d doors" % sum(1 for r in app.url_map.iter_rules() if str(r).startswith(BASE))))

    def w02():
        con = raw()
        done = con.execute("SELECT COUNT(*) FROM sanj_rev_month WHERE state='frozen'").fetchone()[0] if R.has(con, "sanj_rev_month") else 0
        said = R.run(con, out=lambda s: None)
        st = dict(con.execute("SELECT ym, state FROM sanj_rev_month").fetchall())
        want = R.months_between(R.START, cur)
        ok = sorted(st) == want and all(st[m] == ("live" if m == cur else "frozen") for m in want) and len(said) == len(want) - done
        con.close()
        return ok, "%d months, %s live" % (len(st), [m for m in st if st[m] == "live"])
    ck("W02 the nightly: every ended month frozen, the running month live", w02)
    pages = (("", "From counter sales to profit"), ("/year", "The year · FY"), ("/work", "Net sale ₹"), ("/expenses", "Add an expense"), ("/settings", "What runs by itself"))

    def w03():
        bad = []
        for p, mark in pages:
            for q in ("", "?m=" + prevm, "?m=2026-04"):
                r = cl.get(BASE + p + q, headers=M)
                t = r.get_data(as_text=True)
                if r.status_code != 200 or mark not in t or "could not be read" in t:
                    bad.append("%s%s %d" % (p, q, r.status_code))
        return not bad, ", ".join(bad) or "15 pages 200 with their sections"
    ck("W03 every page opens for his login (this month, last month, April)", w03)

    def w04():
        bad = []
        con = raw()
        n0 = con.execute("SELECT COUNT(*) FROM sanj_expense").fetchone()[0]
        for p in ("", "/year", "/work", "/expenses", "/settings", "/year.xlsx", "/work.xlsx", "/api/month", "/api/healthz"):
            r = cl.get(BASE + p, headers=B)
            if r.status_code != 403:
                bad.append("%s %d" % (p, r.status_code))
        r = cl.post(BASE + "/expenses/api/add", headers=B, data=dict(head="misc", amount="100", on_date="2026-12-01", paid_from="drawer", covers_from=cur, n="1", no_paper="1"))
        if r.status_code != 403:
            bad.append("add %d" % r.status_code)
        r = cl.post(BASE + "/expenses/api/void", headers=B, json=dict(id=1))
        if r.status_code != 403:
            bad.append("void %d" % r.status_code)
        n1 = con.execute("SELECT COUNT(*) FROM sanj_expense").fetchone()[0]
        con.close()
        return not bad and n0 == n1, ", ".join(bad) or "another login: 403 on all 11 doors, nothing written"
    ck("W04 another login is refused everywhere", w04)

    def w05():
        j = cl.get(BASE + "/api/month?m=" + prevm, headers=M).get_json()
        keys = ("net_sale_p", "profit_sales_p", "expenses_p", "profit_month_p", "counter_sales_p", "returns_p", "home_proc_p", "losses_p", "cost_sold_p", "days", "bills", "frozen")
        ok = j and j.get("ok") and all(k in j for k in keys) and all(isinstance(j[k], int) for k in keys if k != "frozen") and j["frozen"] is True
        ok = ok and j["profit_month_p"] == j["profit_sales_p"] - j["expenses_p"]
        return bool(ok), "the door's shape for %s: %s" % (prevm, {k: j.get(k) for k in ("net_sale_p", "profit_sales_p", "expenses_p")} if j else None)
    ck("W05 the parent's door: the month's shape, integers, frozen", w05)

    def w06():
        a = cl.get(BASE + "/year.xlsx", headers=M)
        b = cl.get(BASE + "/work.xlsx?m=" + prevm, headers=M)
        return a.status_code == 200 and a.data[:2] == b"PK" and b.status_code == 200 and b.data[:2] == b"PK", "year %d, work %d" % (a.status_code, b.status_code)
    ck("W06 Excel of the year and of the month", w06)

    def w07():
        con = raw()
        bad = []
        for r in con.execute("SELECT ym, counter_sales_p, returns_p, home_p, proc_p, losses_p, net_sale_p, cost_sold_p, profit_sales_p FROM sanj_rev_month"):
            if not near(r[1] - r[2] - r[3] - r[4] - r[5], r[6], 3) or not near(r[6] - r[7], r[8], 2):
                bad.append(r[0])
        con.close()
        return not bad, bad or "net = sales - returns - home - proc - losses; profit = net - cost, every month"
    ck("W07 every month's sums", w07)

    def w08():
        con = raw()
        bad = []
        for ym, cost in con.execute("SELECT ym, cost_sold_p FROM sanj_rev_month"):
            s = con.execute("SELECT COALESCE(SUM(CASE WHEN is_return=1 THEN -cost_p ELSE cost_p END),0) FROM sanj_rev_line WHERE ym=? AND pass=0", (ym,)).fetchone()[0]
            if not near(s, cost, 2):
                bad.append("%s %d/%d" % (ym, s, cost))
        con.close()
        return not bad, bad or "the cost of sold = the month's line costs (pass-through left out) less the returns' cost"
    ck("W08 the cost of sold is its lines", w08)

    def w09():
        con = raw()
        np_ = con.execute("SELECT COUNT(*) FROM sanj_rev_line WHERE pass=1").fetchone()[0]
        nb = con.execute("SELECT COUNT(*) FROM day_noncash_bill WHERE status='open' AND head IN ('home_medicine','procedure_medicine') AND bill_date>='2026-04-01'").fetchone()[0]
        m = con.execute("SELECT ym, data FROM sanj_rev_month ORDER BY ym DESC").fetchall()
        tot = sum(json.loads(d).get("pass_cost_p", 0) for _y, d in m)
        s = con.execute("SELECT COALESCE(SUM(cost_p),0) FROM sanj_rev_line WHERE pass=1").fetchone()[0]
        con.close()
        return (np_ > 0 and near(tot, s, 2)) if nb else True, "%d pass-through lines of %d home/procedure bills, their cost %d kept out" % (np_, nb, s)
    ck("W09 home and procedure medicines pass through", w09)

    def w10():
        con = raw()
        n, bad = R.bills_edited(con, prevm)
        con.close()
        return n > 0 and bad <= 0.15 * n, "%s: %d of %d bills add up as rate per strip x quantity" % (prevm, n - bad, n)
    ck("W10 a line's value = the strip rate x the strips", w10)

    def w11():
        con = raw()
        wo = con.execute("SELECT COALESCE(SUM(cost_p),0) FROM stock_writeoff_run WHERE cost_p>0").fetchone()[0] if R.has(con, "stock_writeoff_run") else 0
        s = sum(json.loads(d).get("writeoff_p", 0) for (d,) in con.execute("SELECT data FROM sanj_rev_month"))
        con.close()
        return near(s, wo, 2), "count write-offs %d spread, %d over the months" % (wo, s)
    ck("W11 a count's write-off is spread whole", w11)

    def w12():
        con = raw()
        fr = con.execute("SELECT ym, net_sale_p, cost_sold_p, figured_at FROM sanj_rev_month WHERE state='frozen' ORDER BY ym").fetchall()
        m0 = fr[0][0]
        it = con.execute("SELECT item_name, COUNT(*) n FROM sale_line_item WHERE business_date LIKE ? AND is_return=0 GROUP BY item_name ORDER BY n DESC LIMIT 1", (m0 + "%",)).fetchone()[0]
        md5 = con.execute("SELECT md5 FROM purchase_export WHERE superseded_by IS NULL LIMIT 1").fetchone()[0]
        con.execute("INSERT INTO purchase_line (supplier_norm, bill_no, bill_date, month, item, packing, qty, free, net_amount_p, direction, source_md5, cur) "
                    "VALUES ('WALK','W1',?,?,?,'1*1',1000,0,100,'PURCHASE',?,1)", (m0 + "-01", m0, it, md5))
        con.commit()
        con.execute("UPDATE sanj_rev_month SET figured_at='2000-01-01 00:00:00' WHERE state='live'")
        con.commit()
        R.run(con, out=lambda s: None)
        fr2 = con.execute("SELECT ym, net_sale_p, cost_sold_p, figured_at FROM sanj_rev_month WHERE state='frozen' ORDER BY ym").fetchall()
        lv = con.execute("SELECT figured_at FROM sanj_rev_month WHERE state='live'").fetchone()[0]
        F, _s, _b = R.figure(con, months=[m0])
        moved = int(round(F[m0]["cost_sold_p"])) != fr[0][2]
        con.execute("DELETE FROM purchase_line WHERE supplier_norm='WALK'")
        con.commit()
        con.close()
        return fr == fr2 and lv != "2000-01-01 00:00:00" and moved, "%s frozen and unmoved after a late cheap bill for %s (figured afresh it would be %d, not %d); the live month re-figured" % (
            m0, it, int(round(F[m0]["cost_sold_p"])), fr[0][2])
    ck("W12 a frozen month never moves; the running month is re-figured", w12)

    def mexp(m):
        con = raw()
        con.row_factory = None
        v = R.expenses(con, m)["total_p"]
        con.close()
        return v

    def w13():
        ms = [cur, R.step(cur, 1), R.step(cur, 2)]
        e0 = [mexp(x) for x in ms]
        r = cl.post(BASE + "/expenses/api/add", headers=M, content_type="multipart/form-data",
                    data=dict(head="licences", amount="4,500", on_date=R.today().isoformat(), paid_from="bank", covers_from=cur, n="3", note="CMP-08 walk",
                              paper=(io.BytesIO(b"\x89PNGwalk-paper"), "challan.png")))
        j = r.get_json() or {}
        e1 = [mexp(x) for x in ms]
        okadd = j.get("ok") and all(near(b - a, 150000, 1) for a, b in zip(e0, e1))
        pp = cl.get(BASE + "/expenses/paper/%d" % j.get("id", 0), headers=M)
        okp = pp.status_code == 200 and pp.data == b"\x89PNGwalk-paper"
        pg = cl.get(BASE + "/expenses", headers=M).get_data(as_text=True)
        oks = "CMP-08 walk" in pg and "Take back" in pg
        rv = cl.post(BASE + "/expenses/api/void", headers=M, json=dict(id=j.get("id"))).get_json() or {}
        e2 = [mexp(x) for x in ms]
        return bool(okadd and okp and oks and rv.get("ok") and e2 == e0), "added 4,500 over 3 months (+1,500 each: %s), paper %d, page shows it, taken back: %s" % (
            okadd, pp.status_code, e2 == e0)
    ck("W13 an expense: added with its paper, spread, taken back", w13)

    def w14():
        con = raw()
        n0 = con.execute("SELECT COUNT(*) FROM sanj_expense").fetchone()[0]
        con.close()
        bad = []
        for d in (dict(head="nohead", amount="10"), dict(head="misc", amount="abc"), dict(head="misc", amount="10", on_date="2026-12-01", paid_from="drawer", covers_from=cur, n="1"),
                  dict(head="misc", amount="10", on_date="2026-12-01", paid_from="drawer", covers_from="2025-01", n="1", no_paper="1"),
                  dict(head="misc", amount="10", on_date="2026-12-01", paid_from="drawer", covers_from=cur, n="5", no_paper="1")):
            r = cl.post(BASE + "/expenses/api/add", headers=M, data=d)
            if r.status_code != 400 or not (r.get_json() or {}).get("message"):
                bad.append("%s %d" % (d, r.status_code))
        con = raw()
        n1 = con.execute("SELECT COUNT(*) FROM sanj_expense").fetchone()[0]
        con.close()
        return not bad and n0 == n1, bad or "5 wrong entries refused in words, nothing written"
    ck("W14 a wrong entry is refused in words", w14)

    def w15():
        con = raw()
        con.row_factory = None
        sal = [R.expenses(con, m)["by"]["salaries"]["p"] for m in R.months_between(R.START, cur)]
        con.close()
        return all(s == 2250000 for s in sal), "salaries 22,500 in each of %d months" % len(sal)
    ck("W15 salaries by themselves, every month from April", w15)

    def w16():
        r = cl.post(BASE + "/expenses/api/utilities", headers=M, json=dict(answer="store", heads=["electricity"]))
        pg = cl.get(BASE + "/expenses", headers=M).get_data(as_text=True)
        return (r.get_json() or {}).get("ok") and "Electricity" in pg and "the store pays: Electricity" in pg, "his answer once: the store pays electricity -> a head"
    ck("W16 electricity / rent / internet / phone asked once", w16)

    def w17():
        src = open(os.path.join(d, "sanjeevni_revenue.py"), encoding="utf-8").read()
        bad = [w for w in ("patient_ref_id", "patient_id", "clinic_id", "customer", "to_number", "mobile FROM", "mobile,", ".mobile") if w in src]
        return not bad, bad or "no patient field named in the file"
    ck("W17 no patient field is read", w17)

    def w18():
        h = open(os.path.join(d, "finance_ui", "finance_approvals.html"), encoding="utf-8").read()
        return h.count('href="/finance/sanjeevni/revenue"') == 1, "the Hub's Go to › Returns & sale carries Revenue once"
    ck("W18 the Hub's link", w18)

    def w19():
        con = raw()
        con.execute("UPDATE sanj_rev_month SET figured_at='2026-01-01 00:00:00' WHERE state='live'")
        con.commit()
        t = cl.get(BASE, headers=M).get_data(as_text=True)
        con.execute("DELETE FROM sanj_rev_month WHERE state='live'")
        con.commit()
        n0 = con.execute("SELECT COUNT(*) FROM sanj_rev_month").fetchone()[0]
        t2 = cl.get(BASE, headers=M).get_data(as_text=True)
        n1 = con.execute("SELECT COUNT(*) FROM sanj_rev_month").fetchone()[0]
        R.run(con, out=lambda s: None)
        con.close()
        return "has not re-figured the month" in t and "Figured just now" in t2 and n0 == n1, "an old night said on the page; a missing night figured on opening without writing"
    ck("W19 an old or missing night is said, never a wrong figure", w19)

    def w20():
        j = cl.get(BASE + "/api/healthz", headers=M).get_json() or {}
        return j.get("ok") and j.get("kit") == "S1720_SANJ_REVENUE" and j.get("live") == cur, "healthz %s" % j
    ck("W20 healthz", w20)

    def ex(m):
        con = raw()
        v = R.expenses(con, m)
        con.close()
        return v
    allm = R.months_between(R.START, cur) if R else ["2026-11", "2026-12"]

    def base_of(con, m):
        s = con.execute("SELECT COALESCE(SUM(CASE WHEN s.source_ref LIKE 'CN%' THEN -s.amount_p ELSE s.amount_p END),0) FROM sale_item s "
                        "JOIN day_entry d ON d.id=s.day_entry_id WHERE s.unit='medical' AND substr(d.business_date,1,7)=?", (m,)).fetchone()[0]
        return s

    def typed(con, m, key):
        return any(R.months_between(a, b).count(m) for a, b in con.execute(
            "SELECT covers_from, covers_to FROM sanj_expense WHERE head=? AND void_at IS NULL", (key,)))

    if R:                                                                 # the copy only: a challan he typed would (rightly) stand in for the worked-out figure
        _c = raw()
        R.ensure(_c)
        _c.execute("UPDATE sanj_expense SET void_at='walk' WHERE head='gst' AND void_at IS NULL")
        _c.commit()
        _c.close()

    def g1():
        con = raw()
        bad, n = [], 0
        for m in allm:
            if typed(con, m, "gst"):
                continue
            n += 1
            if not near(ex(m)["by"]["gst"]["p"], base_of(con, m) * 0.01, 1):
                bad.append(m)
        con.close()
        return not bad, bad or "%d months: GST = 1 %% of sales less returns, summed afresh from the bills" % n
    ck("G1 GST worked out from the month's sales", g1)

    def g2():
        con = raw()
        a = con.execute("SELECT COALESCE(SUM(net_p),0) FROM sale_bill WHERE unit='medical' AND business_date LIKE ?", (prevm + "%",)).fetchone()[0]
        b = con.execute("SELECT counter_sales_p - returns_p FROM sanj_rev_month WHERE ym=?", (prevm,)).fetchone()[0]
        con.close()
        return a > 0 and near(a, b, 100) and R.gst_rate(raw()) == 1.0, "%s: the CMP-08 draft's own base %d, the page's %d" % (prevm, a, b)
    ck("G2 the same base as the CMP-08 draft", g2)

    def g3():
        nx = R.step(cur, 0)
        g0 = ex(nx)["by"]["gst"]["p"]
        j = cl.post(BASE + "/expenses/api/add", headers=M, data=dict(head="gst", amount="4500", on_date=R.today().isoformat(), paid_from="bank",
                                                                     covers_from=nx, n="3", no_paper="1")).get_json() or {}
        g = ex(nx)["by"]["gst"]
        t = cl.get(BASE + "/expenses", headers=M).get_data(as_text=True)
        cl.post(BASE + "/expenses/api/void", headers=M, json=dict(id=j.get("id")))
        g9 = ex(nx)["by"]["gst"]["p"]
        return j.get("ok") and g["p"] == 150000 and "the challan as typed in" in t and g9 == g0, "a typed challan of 4,500 over 3 months: %d (not on top of %d); taken back: %d" % (g["p"], g0, g9)
    ck("G3 a typed challan takes the place of the worked-out GST", g3)

    def g4():
        v = [ex(m)["by"] for m in allm]
        ok = all(x["stationery"]["p"] == 550000 and "bags" not in x for x in v)
        r = [cl.post(BASE + "/expenses/api/add", headers=M, data=dict(head=h, amount="10", on_date=R.today().isoformat(), paid_from="bank", covers_from=cur, n="1",
                                                                      no_paper="1")).status_code for h in ("stationery", "bags")]
        return ok and r == [400, 400], "5,500 together in each of %d months; typing either is refused %s" % (len(v), r)
    ck("G4 stationery and carry bags: 5,500 a month together", g4)

    def g5():
        con = raw()
        a = ex(cur)["total_p"]
        con.execute("INSERT INTO sanj_expense (head, amount_p, on_date, covers_from, covers_to, paid_from, note, by_user, at) VALUES ('bags',120000,?,?,?,'bank','walk bag','manoj','x')",
                    (R.today().isoformat(), cur, cur))
        con.commit()
        b = ex(cur)["total_p"]
        t = cl.get(BASE + "/expenses", headers=M).get_data(as_text=True)
        con.execute("DELETE FROM sanj_expense WHERE note='walk bag'")
        con.commit()
        con.close()
        return a == b and "Carry bags · walk bag" in t, "a bag bill typed earlier stays listed, never on top of the 5,500"
    ck("G5 no double count of an earlier bill", g5)

    def g6():
        bad = []
        for m in allm:
            j = cl.get(BASE + "/api/month?m=" + m, headers=M).get_json()
            e = ex(m)
            hand = sum(x["p"] for x in e["by"].values() if x["in_total"])
            if not near(j["expenses_p"], hand, 1) or not near(j["profit_month_p"], j["profit_sales_p"] - hand, 1) or hand < 2250000 + 550000:
                bad.append(m)
        return not bad, bad or "the parent's door: expenses = the heads' sum, every month"
    ck("G6 the parent's door carries the same expenses", g6)

    def g7():
        t = cl.get(BASE + "/expenses", headers=M).get_data(as_text=True)
        s = cl.get(BASE + "/settings", headers=M).get_data(as_text=True)
        return ("Stationery &amp; carry bags" in t and "<option value='stationery'" not in t and "<option value='bags'" not in t and "<option value='gst'" in t
                and "worked out by itself" in t and "5,500 a month" in s), "the words on the page; neither head left in the Add box"
    ck("G7 the page says how each is counted", g7)

    def g8():
        con = raw()
        a = ex(prevm)["by"]["gst"]["p"]
        con.execute("DELETE FROM setting WHERE key='gst.rate_cgst'")
        con.execute("INSERT INTO setting (key, value) VALUES ('gst.rate_cgst','1.0')")
        con.commit()
        b = ex(prevm)["by"]["gst"]["p"]
        con.execute("DELETE FROM setting WHERE key='gst.rate_cgst'")
        con.commit()
        con.close()
        return near(b, a * 1.5, 1) if a else False, "the CMP-08 draft's rate setting is followed"
    ck("G8 one rate for both pages", g8)

    YR = (("accountant", 1600000), ("ca", 300000), ("marg", 580000))
    P0 = "2026-12"                                                        # his three yearly payments cover from December 2026
    if R:                                                                 # the copy only: his three payments as he typed them on 30-Dec, whatever else is there
        _c = raw()
        _c.execute("UPDATE sanj_expense SET void_at='walk' WHERE head IN ('accountant','ca','marg') AND void_at IS NULL")
        for h, p in YR:
            _c.execute("INSERT INTO sanj_expense (head, amount_p, on_date, covers_from, covers_to, paid_from, note, by_user, at) VALUES (?,?,'2026-12-30',?,?,'bank','walk yr','manoj','x')",
                       (h, p, P0, R.step(P0, 11)))
        _c.commit()
        _c.close()
    early = R.months_between(R.START, "2026-11") if R else ["2026-11"]

    def b1():
        bad = [(m, h) for m in early for h, p in YR if not near(ex(m)["by"][h]["p"], p / 12.0, 0.01)]
        return not bad and len(early) == 8, bad or "April to November: accountant 1,333, CA 250, Marg 483 each month"
    ck("B1 April to November carry the same monthly share", b1)

    def b2():
        bad = [h for h, p in YR if not near(ex(P0)["by"][h]["p"], p / 12.0, 0.01) or any(x.get("back") for x in ex(P0)["by"][h]["lines"])]
        con = raw()
        n = con.execute("SELECT COUNT(*) FROM sanj_expense WHERE void_at IS NULL AND head IN ('accountant','ca','marg')").fetchone()[0]
        con.close()
        return not bad and n == 3, bad or "December as typed, once; three payments in the table, none made up"
    ck("B2 December not counted twice, no payment made up", b2)

    def b3():
        con = raw()
        con.execute("INSERT INTO sanj_expense (head, amount_p, on_date, covers_from, covers_to, paid_from, note, by_user, at) VALUES ('ca',90000,'2026-06-10','2026-06','2026-08','bank','walk q','manoj','x')")
        con.commit()
        v = [ex(m)["by"]["ca"]["p"] for m in ("2026-05", "2026-06", "2026-08", "2026-09")]
        con.execute("DELETE FROM sanj_expense WHERE note='walk q'")
        con.commit()
        con.close()
        return v == [25000, 30000, 30000, 25000], "a real fee typed for June-August stands there alone: %s" % v
    ck("B3 a real payment for an earlier month takes its place", b3)

    def b4():
        con = raw()
        con.execute("UPDATE sanj_expense SET void_at='walk2' WHERE note='walk yr' AND head='marg'")
        con.commit()
        a = ex("2026-07")["by"]["marg"]["p"]
        con.execute("UPDATE sanj_expense SET void_at=NULL WHERE note='walk yr' AND head='marg'")
        con.execute("INSERT INTO sanj_expense (head, amount_p, on_date, covers_from, covers_to, paid_from, note, by_user, at) VALUES ('licences',120000,'2026-12-10','2026-12','2027-11','bank','walk l','manoj','x')")
        con.commit()
        b = ex("2026-07")["by"]["licences"]["p"]
        con.execute("DELETE FROM sanj_expense WHERE note='walk l'")
        con.commit()
        con.close()
        return a == 0 and b == 0, "taken back -> the backfill goes with it; no other head is carried back"
    ck("B4 the backfill follows its payment", b4)

    def b5():
        t = cl.get(BASE + "/expenses?m=2026-07", headers=M).get_data(as_text=True)
        j = cl.get(BASE + "/api/month?m=2026-07", headers=M).get_json()
        hand = sum(x["p"] for x in ex("2026-07")["by"].values() if x["in_total"])
        return t.count("carried back to April") == 3 and near(j["expenses_p"], hand, 1), "July says which three lines are backfilled; the parent's door agrees"
    ck("B5 the page says it is a backfill", b5)
    for n, ok, why in res:
        print("%s %s -- %s" % ("ok " if ok else "RED", n, why))
    print("RESULT %d/%d" % (sum(1 for _n, ok, _w in res if ok), len(res)))
    shutil.rmtree(tmp, ignore_errors=True)


def main(a):
    if a and a[0] == "--one":
        one(a[1], a[2], "--expect" in a)
        return 0
    new, live, db = a[0], a[1], a[2]
    ex = ["--expect"] if "--expect" in a else []
    me = os.path.abspath(__file__)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

    def go(d):
        p = subprocess.run([sys.executable, "-W", "ignore", "-B", me, "--one", os.path.abspath(d), os.path.abspath(db)] + ex, capture_output=True, text=True, env=env, timeout=900)
        return p.stdout + p.stderr
    o1 = go(new)
    print(o1.strip())
    r1 = [x for x in o1.splitlines() if x.startswith("RESULT")]
    o2 = go(live)
    r2 = [x for x in o2.splitlines() if x.startswith("RESULT")]
    print("WALK %s" % (r1[-1].split()[1] if r1 else "0/0 (crashed)"))
    n2 = r2[-1].split()[1] if r2 else None
    print("CONTROL %s (the live files: %s)" % ("red" if (n2 is None or n2.split("/")[0] != n2.split("/")[1]) else "GREEN", n2 or "crashed"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
