#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1720.py -- S1720_SANJ_REVENUE's proof. Usage: walk_s1720.py NEWDIR LIVEDIR DB [--expect]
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
EXPECT = {"2026-12": dict(counter_sales_p=48224000, returns_p=748200, home_p=89700, proc_p=196100, losses_p=405500, net_sale_p=46784500,
                          cost_sold_p=31424500, profit_sales_p=15360000, est_cost_p=326200), "fy_net": 515800400, "writeoff": 4485000}


def near(a, b, tol):
    return abs((a or 0) - (b or 0)) <= tol


def one(d, dbsrc, expect):
    sys.path.insert(0, d)
    os.chdir(d)
    tmp = tempfile.mkdtemp(prefix="s1720w_")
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
        said = R.run(con, out=lambda s: None)
        st = dict(con.execute("SELECT ym, state FROM sanj_rev_month").fetchall())
        want = R.months_between(R.START, cur)
        ok = sorted(st) == want and all(st[m] == ("live" if m == cur else "frozen") for m in want) and len(said) == len(want)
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
                    data=dict(head="gst", amount="4,500", on_date=R.today().isoformat(), paid_from="bank", covers_from=cur, n="3", note="CMP-08 walk",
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
    if expect:
        def w21():
            con = raw()
            con.row_factory = None
            f = R.month_row(con, "2026-12")
            fy = sum(R.month_row(con, m)["net_sale_p"] for m in R.months_between("2026-04", "2026-12"))
            con.close()
            bad = [k for k, v in EXPECT["2026-12"].items() if not near(f[k], v, 50)]
            return not bad and near(fy, EXPECT["fy_net"], 100), bad or "December to the rupee (net 4,67,845 · cost 3,14,245 · profit 1,53,600 · estimated 3,262); FY net 51,58,004"
        ck("W21 the 29-Dec copy: December and the year to the rupee", w21)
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
